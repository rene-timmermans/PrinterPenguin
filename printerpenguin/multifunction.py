"""WS-Discovery printer announcements and read-only eSCL capabilities."""
import asyncio
from io import BytesIO
from ipaddress import IPv4Address
import socket
from uuid import uuid4
from xml.etree import ElementTree as ET

from . import ipp
from .model import clean

SOAP = "http://www.w3.org/2003/05/soap-envelope"
ADDRESSING = "http://schemas.xmlsoap.org/ws/2004/08/addressing"
DISCOVERY = "http://schemas.xmlsoap.org/ws/2005/04/discovery"
PRINT = "http://schemas.microsoft.com/windows/2006/08/wdp/print"


def xml(data):
    # No DTDs or entity expansion. Both transports have a response size limit.
    if len(data) > 512*1024 or b"\0" in data or b"<!DOCTYPE" in data or b"<!ENTITY" in data:
        raise ValueError("Invalid printer XML")
    namespaces = {}
    parser = ET.iterparse(BytesIO(data), events=("start-ns", "end"))
    for event, node in parser:
        if event == "start-ns":
            prefix, uri = node
            namespaces[prefix] = uri
    return parser.root, namespaces


def probe(message):
    return (f'<s:Envelope xmlns:s="{SOAP}" xmlns:a="{ADDRESSING}" xmlns:d="{DISCOVERY}" xmlns:p="{PRINT}">'
            f'<s:Header><a:Action>{DISCOVERY}/Probe</a:Action><a:MessageID>{message}</a:MessageID>'
            '<a:To>urn:schemas-xmlsoap-org:ws:2005:04:discovery</a:To></s:Header>'
            '<s:Body><d:Probe><d:Types>p:PrintDeviceType</d:Types></d:Probe></s:Body></s:Envelope>').encode()


def is_printer(data, message):
    # Only use the source address. Never connect to URLs supplied in XAddrs.
    try:
        root, ns = xml(data)
    except (ET.ParseError, ValueError, LookupError):
        return False
    if root.tag != f"{{{SOAP}}}Envelope" or clean(root.findtext(f".//{{{ADDRESSING}}}RelatesTo")) != message:
        return False
    for node in root.findall(f".//{{{DISCOVERY}}}ProbeMatch/{{{DISCOVERY}}}Types"):
        for qname in (node.text or "").split():
            prefix, _, kind = qname.rpartition(":")
            if kind == "PrintDeviceType" and ns.get(prefix) == PRINT:
                return True
    return False


async def discover(local, scope):
    found = set()
    message = "urn:uuid:" + str(uuid4())
    loop = asyncio.get_running_loop()
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.bind((local, 0))
            sock.setblocking(False)
            sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_IF, socket.inet_aton(local))
            sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 1)
            async with asyncio.timeout(1.2):
                await loop.sock_sendto(sock, probe(message), ("239.255.255.250", 3702))
                while True:
                    data, (addr, _) = await loop.sock_recvfrom(sock, 65535)
                    if addr != local and IPv4Address(addr) in scope and is_printer(data, message):
                        found.add(addr)
    except OSError:
        pass
    return found


def capabilities(p, data):
    root, _ = xml(data)
    if root.tag.rsplit("}", 1)[-1] != "ScannerCapabilities":
        return False
    items = {node.tag.rsplit("}", 1)[-1]: clean(node.text) for node in root}
    inputs = []
    resolutions = set()
    for node in root.iter():
        key = node.tag.rsplit("}", 1)[-1]
        if key in ("Platen", "Adf", "AdfSimplexInputCaps", "AdfDuplexInputCaps"):
            inputs.append(key.removesuffix("InputCaps"))
        if key == "DiscreteResolution":
            values = {n.tag.rsplit("}", 1)[-1]: ipp.number(clean(n.text)) for n in node}
            x, y = values.get("XResolution"), values.get("YResolution")
            if x and y and x > 0 and y > 0:
                resolutions.add((x, y))
    if not inputs and not items.get("MakeAndModel"):
        return False
    p.sources.append("eSCL")
    p.extra["Scanner"] = items.get("MakeAndModel") or "eSCL"
    p.model = p.model or items.get("MakeAndModel", "")
    p.serial = p.serial or items.get("SerialNumber", "")
    if items.get("UUID") and not p.extra.get("UUID"):
        p.extra["UUID"] = items["UUID"]
    if items.get("Version"):
        p.extra["Scannerversie"] = "eSCL " + items["Version"]
    if inputs:
        p.extra["Scannertypen"] = ", ".join(dict.fromkeys(inputs))
    if resolutions:
        p.extra["Scanresoluties"] = ", ".join(f"{x} × {y} dpi" for x, y in sorted(resolutions)[:24])
    return True


async def scanner(p):
    for protocol in p.web:
        secure = protocol == "https"
        try:
            async with asyncio.timeout(1.6):
                reader, writer = await asyncio.open_connection(
                    p.ip, 443 if secure else 80, ssl=ipp.tls_context() if secure else None)
                try:
                    writer.write((f"GET /eSCL/ScannerCapabilities HTTP/1.1\r\nHost: {p.ip}\r\n"
                                  "Connection: close\r\nAccept: text/xml, application/xml\r\n\r\n").encode())
                    await writer.drain()
                    data = await ipp.response_body(reader, mime=b"xml")
                    if data and capabilities(p, data):
                        return
                finally:
                    writer.close()
        except (OSError, EOFError, ValueError, ET.ParseError, LookupError, asyncio.LimitOverrunError):
            continue
