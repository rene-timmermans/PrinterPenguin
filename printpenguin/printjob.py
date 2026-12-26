"""Submit one test page to the endpoint that answered Get-Printer-Attributes."""
import asyncio
import re
import secrets
import ssl
import struct
from urllib.parse import urlsplit

from . import ipp


async def submit(p, document, title, language):
    url = urlsplit(p.print_uri)
    if (p.missing or p.accepting is False or url.scheme not in ("ipp", "ipps")
            or p.print_format not in ("application/pdf", "image/jpeg") or not document
            or url.hostname != p.ip or url.netloc != f"{p.ip}:{url.port}"
            or not re.fullmatch(r"/[A-Za-z0-9._~%/-]*", url.path) or url.query or url.fragment):
        raise ValueError("Invalid print destination")
    request_id = secrets.randbelow(0x7fffffff) + 1
    data = ipp.operation(p.print_uri, language, p.ipp_version, 2, request_id)
    data += ipp.field(0x42, "job-name", title) + ipp.field(0x49, "document-format", p.print_format)
    data += b"\x02" + ipp.field(0x21, "copies", struct.pack(">I", 1))
    if p.a4:
        data += ipp.field(0x44, "media", "iso_a4_210x297mm")
    data += b"\x03" + document
    headers = (f"POST {url.path} HTTP/1.1\r\nHost: {url.netloc}\r\nConnection: close\r\n"
               f"Content-Type: application/ipp\r\nContent-Length: {len(data)}\r\n\r\n")
    # Do not use the permissive status-probe TLS context, follow redirects or
    # retry on failure. A printer might have queued the document already.
    tls = ssl.create_default_context() if url.scheme == "ipps" else None
    async with asyncio.timeout(18):
        reader, writer = await asyncio.open_connection(p.ip, url.port, ssl=tls)
        try:
            writer.write(headers.encode() + data)
            await writer.drain()
            reply = await ipp.response_body(reader)
        finally:
            writer.close()
    if len(reply) < 9 or reply[0] not in (1, 2) or reply[-1] != 3:
        raise ValueError("Invalid IPP response")
    status, received = struct.unpack_from(">HI", reply, 2)
    if received != request_id:
        raise ValueError("Wrong IPP request ID")
    return status
