"""Read-only eSCL (AirScan) scanner capabilities."""
import asyncio
from io import BytesIO
from xml.etree import ElementTree as ET

from . import ipp
from .model import clean

def xml(data):
    # No DTDs or entity expansion. All transports have a response size limit.
    if len(data) > 512*1024 or b"\0" in data or b"<!DOCTYPE" in data or b"<!ENTITY" in data:
        raise ValueError("Invalid printer XML")
    namespaces = {}
    parser = ET.iterparse(BytesIO(data), events=("start-ns", "end"))
    for event, node in parser:
        if event == "start-ns":
            prefix, uri = node
            namespaces[prefix] = uri
    return parser.root, namespaces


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
    for title, names in (("Scankleuren", ("ColorMode",)), ("Scanformaten", ("DocumentFormat", "DocumentFormatExt"))):
        found = dict.fromkeys(clean(n.text) for n in root.iter() if n.tag.rsplit("}", 1)[-1] in names)
        if any(found):
            p.extra[title] = ", ".join(filter(None, found))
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
