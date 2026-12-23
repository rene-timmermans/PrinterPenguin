"""Printers and scanners that use Web Services for Devices: discovery, WS-Print and WS-Scan.

Everything here only reads. The element names come from Microsoft's WSD Print
Service and WSD Scan Service schemas. Links in docs/printers.md.
"""
import asyncio
from dataclasses import dataclass
from html import escape
from ipaddress import IPv4Address
import re
import socket
from urllib.parse import urlsplit
from uuid import uuid4
from xml.etree import ElementTree as ET

from . import ipp
from .model import Supply, Tray, clean, color_name, device_id, known_serial
from .multifunction import xml

SOAP = "http://www.w3.org/2003/05/soap-envelope"
ADDRESSING = "http://schemas.xmlsoap.org/ws/2004/08/addressing"
DISCOVERY = "http://schemas.xmlsoap.org/ws/2005/04/discovery"
TRANSFER = "http://schemas.xmlsoap.org/ws/2004/09/transfer"
PRINT = "http://schemas.microsoft.com/windows/2006/08/wdp/print"
SCAN = "http://schemas.microsoft.com/windows/2006/08/wdp/scan"
MULTICAST = "239.255.255.250"
PORT = 3702

CONDITIONS = {
    "CoverOpen": "Klep open", "DoorOpen": "Klep open", "InterlockOpen": "Klep open",
    "Jam": "Papier vastgelopen", "InputTrayMissing": "Invoerlade ontbreekt",
    "InputTraySupplyLow": "Papier bijna op", "InputTraySupplyEmpty": "Papier op",
    "OutputTrayMissing": "Uitvoerlade ontbreekt", "OutputTrayAlmostFull": "Uitvoerlade bijna vol",
    "OutputTrayFull": "Uitvoerlade vol", "ConsumableLow": "Toner of inkt bijna op",
    "ConsumableEmpty": "Toner of inkt op", "WasteReceptacleAlmostFull": "Afvalbak bijna vol",
    "WasteReceptacleFull": "Afvalbak vol",
}
SEVERITIES = {"Warning": 1, "Critical": 2}


@dataclass(frozen=True)
class Endpoint:
    """Identity of a device. Empty URLs mean that it did not supply a usable one."""
    address: str
    urls: tuple[str, ...] = ()


def local(node):
    return node.tag.rsplit("}", 1)[-1]


def find(node, name):
    """All descendants with this name, whatever version of the namespace is used."""
    return [n for n in node.iter() if local(n) == name] if node is not None else []


def first(node, name):
    return next(iter(find(node, name)), None)


def text(node, name):
    found = first(node, name)
    return clean(found.text) if found is not None else ""


def attribute(node, name):
    return next((clean(v) for k, v in node.attrib.items() if k.rsplit("}", 1)[-1] == name), "")


def boolean(value):
    return {"1": True, "true": True, "0": False, "false": False}.get(value.lower())


def envelope(action, to, body, message=None):
    return (f'<?xml version="1.0" encoding="utf-8"?>'
            f'<s:Envelope xmlns:s="{SOAP}" xmlns:a="{ADDRESSING}" xmlns:d="{DISCOVERY}" '
            f'xmlns:wprt="{PRINT}" xmlns:wscn="{SCAN}">'
            f'<s:Header><a:Action>{action}</a:Action><a:MessageID>{message or uuid4().urn}</a:MessageID>'
            f'<a:To>{escape(to)}</a:To><a:ReplyTo><a:Address>{ADDRESSING}/role/anonymous</a:Address></a:ReplyTo>'
            f'</s:Header><s:Body>{body}</s:Body></s:Envelope>').encode()


def probe(message):
    return envelope(DISCOVERY + "/Probe", "urn:schemas-xmlsoap-org:ws:2005:04:discovery",
                    "<d:Probe><d:Types>wprt:PrintDeviceType</d:Types></d:Probe>", message)


def resolve(address, message):
    return envelope(DISCOVERY + "/Resolve", "urn:schemas-xmlsoap-org:ws:2005:04:discovery",
                    f"<d:Resolve><a:EndpointReference><a:Address>{escape(address)}</a:Address>"
                    "</a:EndpointReference></d:Resolve>", message)


def own_url(ip, value):
    """Accept a device-supplied URL only if it is an endpoint on that same device."""
    try:
        url = urlsplit(value)
        port = url.port or (443 if url.scheme == "https" else 80)
    except ValueError:
        return ""
    path = (url.path or "/") + (f"?{url.query}" if url.query else "")
    if (url.scheme not in ("http", "https") or url.hostname != ip or url.username is not None
            or len(path) > 500 or not re.fullmatch(r"[!-~]+", path)):
        return ""
    return f"{url.scheme}://{ip}:{port}{path}"


def parse_match(data, message, ip):
    """Endpoint of a printer that replied to a Probe or Resolve, otherwise None."""
    try:
        root, ns = xml(data)
    except (ET.ParseError, ValueError, LookupError):
        return None
    if root.tag != f"{{{SOAP}}}Envelope" or clean(root.findtext(f".//{{{ADDRESSING}}}RelatesTo")) != message:
        return None
    for match in root.iter():
        if match.tag not in (f"{{{DISCOVERY}}}ProbeMatch", f"{{{DISCOVERY}}}ResolveMatch"):
            continue
        for qname in (match.findtext(f"{{{DISCOVERY}}}Types") or "").split():
            prefix, _, kind = qname.rpartition(":")
            if kind == "PrintDeviceType" and ns.get(prefix) == PRINT:
                urls = (own_url(ip, url) for url in (match.findtext(f"{{{DISCOVERY}}}XAddrs") or "").split())
                return Endpoint(text(match, "Address"), tuple(dict.fromkeys(filter(None, urls))))
    return None


async def discover(source, scope):
    """Ask all devices on the selected network. Returns endpoints by IPv4 address."""
    found = {}
    message = uuid4().urn
    loop = asyncio.get_running_loop()
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.bind((source, 0))
            sock.setblocking(False)
            sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_IF, socket.inet_aton(source))
            sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 1)
            async with asyncio.timeout(1.2):
                await loop.sock_sendto(sock, probe(message), (MULTICAST, PORT))
                while True:
                    data, (addr, _) = await loop.sock_recvfrom(sock, 65535)
                    if addr != source and IPv4Address(addr) in scope:
                        match = parse_match(data, message, addr)
                        if match:
                            found[addr] = match
    except OSError:
        pass
    return found


async def ask(ip, build, port=PORT):
    """Send a discovery message to one address.

    A firewall usually drops replies to multicast, because they come from an
    address that was not contacted. A direct question also crosses routers.
    """
    message = uuid4().urn
    loop = asyncio.get_running_loop()
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.bind(("", 0))
            sock.setblocking(False)
            for timeout in (0.4, 0.6):  # UDP may lose the first packet
                await loop.sock_sendto(sock, build(message), (ip, port))
                try:
                    async with asyncio.timeout(timeout):
                        while True:
                            data, (addr, _) = await loop.sock_recvfrom(sock, 65535)
                            match = parse_match(data, message, ip) if addr == ip else None
                            if match:
                                return match
                except TimeoutError:
                    continue
    except OSError:
        pass
    return None


async def post(ip, url, action, to, body=""):
    """One SOAP request. Returns the Body of a valid reply, otherwise None."""
    parts = urlsplit(url)
    secure = parts.scheme == "https"
    data = envelope(action, to, body)
    path = parts.path + (f"?{parts.query}" if parts.query else "")
    try:
        async with asyncio.timeout(2.5):
            reader, writer = await asyncio.open_connection(
                ip, parts.port, ssl=ipp.tls_context() if secure else None)
            try:
                writer.write((f"POST {path} HTTP/1.1\r\nHost: {ip}:{parts.port}\r\nConnection: close\r\n"
                              "Content-Type: application/soap+xml; charset=utf-8\r\n"
                              f"Content-Length: {len(data)}\r\n\r\n").encode() + data)
                await writer.drain()
                root, _ = xml(await ipp.response_body(reader, mime=b"application/soap+xml"))
            finally:
                writer.close()
    except (OSError, EOFError, ValueError, ET.ParseError, LookupError, asyncio.LimitOverrunError):
        return None
    result = root.find(f"{{{SOAP}}}Body")
    return None if result is None or first(result, "Fault") is not None else result


async def elements(ip, url, to, namespace, service, names):
    """Read elements of a WS-Print or WS-Scan service, by name."""
    prefix = "wprt" if namespace == PRINT else "wscn"

    async def request(wanted):
        tags = "".join(f"<{prefix}:Name>{prefix}:{name}</{prefix}:Name>" for name in wanted)
        operation = f"Get{service}Elements"
        body = (f"<{prefix}:{operation}Request><{prefix}:RequestedElements>{tags}"
                f"</{prefix}:RequestedElements></{prefix}:{operation}Request>")
        reply = await post(ip, url, f"{namespace}/{operation}", to, body)
        for data in find(reply, "ElementData"):
            if boolean(attribute(data, "Valid")) is not False:
                for child in data:
                    if local(child) in names:
                        found[local(child)] = child
    found = {}
    await request(names)
    if not found:
        # Simple devices may reject a request for more than one element.
        for name in names:
            await request([name])
            if not found:
                break
    return found


@dataclass
class Device:
    metadata: ET.Element | None = None
    printer: dict | None = None
    scanner: dict | None = None


async def read(ip, endpoint, device):
    for url in endpoint.urls[:3]:
        device.metadata = await post(ip, url, TRANSFER + "/Get", endpoint.address)
        if device.metadata is not None:
            break
    else:
        return
    services = {}
    for hosted in find(device.metadata, "Hosted"):
        address = text(hosted, "Address")
        # A service without its own URL is reached through the device.
        target = own_url(ip, address) if address.lower().startswith(("http:", "https:")) else url
        for kind in text(hosted, "Types").split():
            if target:
                services.setdefault(kind.rpartition(":")[2], (target, address))

    async def printer():
        if "PrinterServiceType" in services:
            device.printer = await elements(
                ip, *services["PrinterServiceType"], PRINT, "Printer",
                ("PrinterDescription", "PrinterConfiguration", "PrinterStatus", "PrinterCapabilities"))

    async def scanner():
        if "ScannerServiceType" in services:
            device.scanner = await elements(
                ip, *services["ScannerServiceType"], SCAN, "Scanner",
                ("ScannerDescription", "ScannerConfiguration", "ScannerStatus"))
    await asyncio.gather(printer(), scanner())


async def query(ip, endpoint=None, port=PORT):
    """Everything a WSD printer reports, or None if this address is not one."""
    endpoint = endpoint or await ask(ip, probe, port)
    if not endpoint:
        return None
    if not endpoint.urls and endpoint.address:
        endpoint = await ask(ip, lambda message: resolve(endpoint.address, message), port) or endpoint
    device = Device()
    try:
        async with asyncio.timeout(6):
            await read(ip, endpoint, device)
    except TimeoutError:
        pass  # Keep what has been received
    return device


def number(node, name):
    return ipp.number(text(node, name))


def values(node, name):
    """Allowed values of a capability."""
    return list(dict.fromkeys(clean(n.text) for n in find(first(node, name), "AllowedValue") if clean(n.text)))


def words(value):
    """PhotoBlack -> Photo Black"""
    return re.sub(r"(?<=[a-z])(?=[A-Z])", " ", value)


def alert(p, severity, message):
    if message not in [known for _, known in p.alerts]:
        p.alert(severity, message)


def merge_status(p, status):
    state = {"Idle": "Gereed", "Processing": "Afdrukken", "Stopped": "Gestopt"}.get(text(status, "PrinterState"))
    if state and (p.state == "Onbekend" or state == "Gestopt"):
        p.state = state
    # The history also contains conditions that have been solved.
    active = [n for n in status if local(n) in ("ActiveCondition", "ActiveConditions")]
    for condition in (c for n in active for c in find(n, "DeviceCondition")):
        name = next((clean(n.text) for n in condition if local(n) == "Name"), "")
        severity = SEVERITIES.get(text(condition, "Severity"), 0)
        if name in CONDITIONS or severity:
            alert(p, severity, CONDITIONS.get(name) or ("Printer meldt een waarschuwing" if name in ("", "Unknown")
                                                       else words(name)))
    reasons = [n for key in ("PrinterPrimaryStateReason", "PrinterStateReason") for n in find(status, key)]
    for reason in dict.fromkeys(clean(n.text) for n in reasons):
        key = words(reason).replace(" ", "-").lower()
        if key in ipp.REASONS:
            alert(p, 1 if key.endswith(("-low", "-almost-full")) else 2, ipp.REASONS[key])
        elif reason == "AttentionRequired" and not p.severity:
            p.alert(1, "Printer meldt een waarschuwing")
    if state == "Gestopt" and not p.severity:
        p.alert(2, "Printer gestopt")
    jobs = number(status, "QueuedJobCount")
    if p.jobs is None and jobs is not None and jobs >= 0:
        p.jobs = jobs


def merge_configuration(p, config):
    readings = []
    for entry in find(config, "ConsumableEntry"):
        kind = ipp.supply_kind(text(entry, "Type"))
        color = color_name(words(text(entry, "Color")))
        waste = kind.startswith("Afval")
        # The specification does not say if a waste level is the used or the free part.
        level = None if waste else number(entry, "Level")
        label = text(entry, "Model") or attribute(entry, "Name") or kind
        readings.append(Supply(label, kind, color, level, waste=waste))
    ipp.add_supplies(p, readings)
    trays = []
    for entry in find(config, "InputBinEntry"):
        media = [text(entry, key) for key in ("MediaSize", "MediaType")]
        level, capacity = number(entry, "Level"), number(entry, "Capacity")
        trays.append(Tray(words(attribute(entry, "Name")),
                          ", ".join(m for m in media if m and m.lower() != "unknown"),
                          level, capacity, True, percent=True))
    if trays and (not p.trays or (all(t.level in (-1, -2, None) for t in p.trays)
                                 and any(t.level not in (-1, None) for t in trays))):
        p.trays = trays
    bins = [words(attribute(entry, "Name")) for entry in find(config, "OutputBinEntry")]
    if any(bins):
        p.extra.setdefault("Uitvoerlades", ", ".join(filter(None, bins)))
    memory = [number(entry, "Size") or 0 for entry in find(config, "StorageEntry") if text(entry, "Type") == "RAM"]
    if sum(memory) >= 1024:
        p.extra.setdefault("Geheugen", f"{sum(memory) // 1024} MB")
    if p.duplex is None:
        p.duplex = boolean(text(config, "DuplexerInstalled"))
    finishing = [name for key, name in (("StaplerInstalled", "staple"), ("HolePunchInstalled", "punch"))
                 if boolean(text(config, key))]
    if finishing:
        p.extra.setdefault("Afwerking", ", ".join(finishing))


def merge_description(p, description):
    device = device_id(getattr(first(description, "DeviceId"), "text", ""))
    p.brand = p.brand or device.get("MFG") or device.get("MANUFACTURER") or ""
    p.model = p.model or device.get("MDL") or device.get("MODEL") or ""
    p.serial = p.serial or known_serial(device.get("SN") or device.get("SERN") or "")
    p.name = p.name or text(description, "PrinterName")
    p.location = p.location or text(description, "PrinterLocation")
    if p.color_supported is None:
        p.color_supported = boolean(text(description, "ColorSupported"))
    languages = device.get("CMD") or device.get("COMMAND SET")
    if languages:
        p.extra.setdefault("Printertalen", languages)
    for key, title in (("PagesPerMinute", "Pagina’s/min"), ("PagesPerMinuteColor", "Kleurenpagina’s/min")):
        speed = number(description, key)
        if speed and speed > 0:
            p.extra.setdefault(title, str(speed))


def merge_capabilities(p, capabilities):
    for key, title in (("MediaSizeName", "Papierformaten"), ("MediaType", "Papiersoorten"),
                       ("Format", "Bestandsformaten")):
        allowed = values(capabilities, key)
        if allowed:
            p.extra.setdefault(title, ", ".join(allowed[:64]))
    sides = values(capabilities, "Sides")
    if p.duplex is None and sides:
        p.duplex = any(side.startswith("TwoSided") for side in sides)
    sizes = []
    for entry in find(first(capabilities, "Resolution"), "AllowedValue"):
        x = number(entry, "Width")
        y = number(entry, "Height") or x
        if x and y and x > 0 and y > 0:
            sizes.append(f"{x} × {y} dpi")
    if sizes:
        p.extra.setdefault("Resoluties", ", ".join(dict.fromkeys(sizes)))


def merge_scanner(p, scanner):
    p.extra.setdefault("Scanner", text(scanner.get("ScannerDescription"), "ScannerName") or "WS-Scan")
    p.extra.setdefault("Scannerversie", "WS-Scan")
    config = scanner.get("ScannerConfiguration")
    inputs = [name for key, name in (("Platen", "Platen"), ("ADF", "Adf"), ("Film", "Film"))
              if first(config, key) is not None]
    if boolean(text(config, "ADFSupportsDuplex")):
        inputs.append("AdfDuplex")
    sizes = set()
    for key in ("PlatenResolutions", "ADFResolutions"):
        for node in find(config, key):
            # Widths and heights are independent. List the usual square resolutions.
            x, y = ({ipp.number(clean(n.text)) for n in find(node, name)} for name in ("Width", "Height"))
            sizes |= {n for n in x & y if n and n > 0}
    colors = dict.fromkeys(clean(n.text) for n in find(config, "ColorEntry"))
    formats = dict.fromkeys(clean(n.text) for n in find(config, "FormatValue"))
    state = {"Idle": "Gereed", "Processing": "Scannen", "Stopped": "Gestopt"}.get(
        text(scanner.get("ScannerStatus"), "ScannerState"), "")
    for title, value in (("Scannertypen", ", ".join(inputs)), ("Scannerstatus", state),
                         ("Scanresoluties", ", ".join(f"{n} × {n} dpi" for n in sorted(sizes)[:24])),
                         ("Scankleuren", ", ".join(filter(None, colors))),
                         ("Scanformaten", ", ".join(filter(None, formats)))):
        if value:
            p.extra.setdefault(title, value)


def merge(p, device):
    """Fill the gaps left by SNMP and IPP, which report more precise levels."""
    p.sources.append("WSD")
    printer = device.printer or {}
    for key, function in (("PrinterDescription", merge_description), ("PrinterConfiguration", merge_configuration),
                          ("PrinterStatus", merge_status), ("PrinterCapabilities", merge_capabilities)):
        if key in printer:
            function(p, printer[key])
    info = device.metadata
    p.brand = p.brand or text(info, "Manufacturer")
    p.model = p.model or text(info, "ModelName")
    p.name = p.name or text(info, "FriendlyName")
    p.firmware = p.firmware or text(info, "FirmwareVersion")
    p.serial = p.serial or known_serial(text(info, "SerialNumber"))
    if device.scanner:
        merge_scanner(p, device.scanner)
