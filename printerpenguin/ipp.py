"""Read printer attributes (IPP 1.1) and test the printer's HTTP endpoints."""
import asyncio
import re
import ssl
import struct
from urllib.parse import quote

from .model import Supply, clean, color_name

ATTRIBUTES = (
    "printer-name", "printer-info", "printer-location", "printer-make-and-model",
    "printer-device-id", "printer-state", "printer-state-message", "printer-state-reasons",
    "marker-names", "marker-types", "marker-levels", "marker-colors",
)
REASONS = {
    "media-empty": "Papier op", "media-needed": "Papier nodig", "media-low": "Papier bijna op",
    "media-jam": "Papier vastgelopen", "door-open": "Klep open", "cover-open": "Klep open",
    "toner-low": "Toner of inkt bijna op", "toner-empty": "Toner of inkt op",
    "marker-supply-low": "Toner of inkt bijna op", "marker-supply-empty": "Toner of inkt op",
    "marker-waste-almost-full": "Afvalbak bijna vol", "marker-waste-full": "Afvalbak vol",
    "paused": "Onderbroken", "output-area-full": "Uitvoerlade vol", "offline": "Printer offline",
    "input-tray-missing": "Invoerlade ontbreekt", "output-tray-missing": "Uitvoerlade ontbreekt",
    "connecting-to-device": "Verbinding maken", "shutdown": "Uitgeschakeld",
    "printer-stopped": "Printer gestopt", "cups-pki-invalid": "Ongeldig certificaat",
}


def ipp_request(uri, language="nl"):
    def field(tag, name, value):
        name, value = name.encode(), value.encode()
        return struct.pack(">BH", tag, len(name)) + name + struct.pack(">H", len(value)) + value

    body = struct.pack(">BBHIB", 1, 1, 11, 1, 1)
    body += field(0x47, "attributes-charset", "utf-8")
    body += field(0x48, "attributes-natural-language", language)
    body += field(0x45, "printer-uri", uri)
    for i, attr in enumerate(ATTRIBUTES):
        body += field(0x44, "" if i else "requested-attributes", attr)
    return body + b"\x03"


def parse_ipp(body):
    if len(body) < 9:
        return {}
    major, _, status, request_id = struct.unpack_from(">BBHI", body)
    if major not in (1, 2) or status > 0xff or request_id != 1:
        return {}
    values, pos, name, group = {}, 8, "", 0

    def part():
        nonlocal pos
        size = int.from_bytes(body[pos:pos+2], "big")
        pos += 2 + size
        return body[pos-size:pos]

    while pos < len(body):
        tag = body[pos]
        pos += 1
        if tag == 3:
            return values
        if tag < 16:
            group, name = tag, ""
            continue
        name = part().decode("ascii", "ignore") or name
        raw = part()
        if group != 4 or name not in ATTRIBUTES or tag < 0x20:
            continue
        if tag in (0x21, 0x23) and len(raw) == 4:
            value = int.from_bytes(raw, "big", signed=True)
        else:
            value = clean(raw)
        if len(values.setdefault(name, [])) < 64:
            values[name].append(value)
    return {}


async def response_body(reader):
    # Some printers (including Canon G600) send 100 Continue even without
    # an Expect header. Only the final response describes the IPP body.
    for _ in range(5):
        headers = (await reader.readuntil(b"\r\n\r\n")).lower()
        if not re.match(rb"http/1\.[01] 100\b", headers):
            break
    if not re.match(rb"http/1\.[01] 200\b", headers):
        return b""
    if b"application/ipp" not in headers:
        return b""
    limit = 512 * 1024
    if b"transfer-encoding: chunked" in headers:
        buf = bytearray()
        while len(buf) < limit:
            n = int((await reader.readline()).split(b";", 1)[0], 16)
            if n == 0:
                return bytes(buf)
            if n < 0 or n + len(buf) > limit:
                return b""
            buf.extend(await reader.readexactly(n))
            await reader.readexactly(2)
        return b""
    length = re.search(rb"content-length:\s*(\d+)", headers)
    if length:
        n = int(length[1])
        return await reader.readexactly(n) if n <= limit else b""
    try:
        return await reader.readexactly(limit)
    except asyncio.IncompleteReadError as exc:
        return exc.partial


def tls_context():
    # Status probes only. Never send credentials or bypass checks in the user's browser.
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE
    return context


async def query(ip, path="ipp/print", secure=False, port=631, language="nl"):
    connected = False
    result = {}
    resource = path
    path = "/" + quote(resource.lstrip("/"), safe="/-._~")
    scheme = "ipps" if secure else "ipp"
    data = ipp_request(f"{scheme}://{ip}:{port}{path}", language)
    headers = (f"POST {path} HTTP/1.1\r\nHost: {ip}:{port}\r\nConnection: close\r\n"
               f"Content-Type: application/ipp\r\nContent-Length: {len(data)}\r\n\r\n")
    try:
        async with asyncio.timeout(2.5):
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(ip, port, ssl=tls_context() if secure else None), 1.1)
            try:
                connected = True
                writer.write(headers.encode() + data)
                await writer.drain()
                result = parse_ipp(await response_body(reader))
            finally:
                writer.close()
    except (OSError, EOFError, ValueError, asyncio.LimitOverrunError):
        pass
    if connected and not result and not secure:
        return await query(ip, resource, True, port, language)
    return result, secure


async def web_available(ip, port, secure):
    try:
        async with asyncio.timeout(2.5):
            reader, writer = await asyncio.open_connection(ip, port, ssl=tls_context() if secure else None)
            try:
                writer.write(f"HEAD / HTTP/1.1\r\nHost: {ip}\r\nConnection: close\r\n\r\n".encode())
                await writer.drain()
                # Auth challenges, redirects and 405 (HEAD unsupported) also indicate a web UI.
                return bool(re.match(rb"HTTP/1\.[01] [1-5]\d\d\b", await reader.readline()))
            finally:
                writer.close()
    except (OSError, EOFError, ValueError):
        return False


async def web_protocols(ip, https=443, http=80):
    results = await asyncio.gather(web_available(ip, https, True), web_available(ip, http, False))
    return tuple(s for s, available in zip(("https", "http"), results) if available)


def merge(p, attrs, secure=False):
    def item(name, i=0, default=""):
        values = attrs.get(name, [])
        return values[i] if i < len(values) else default

    p.sources.append("IPPS" if secure else "IPP")
    device = {}
    for pair in clean(item("printer-device-id")).split(";"):
        key, _, val = pair.partition(":")
        device[key.strip().upper()] = val.strip()
    p.brand = device.get("MFG") or device.get("MANUFACTURER") or p.brand
    p.serial = p.serial or device.get("SN") or device.get("SERN") or ""
    p.name = p.name or clean(item("printer-info")) or clean(item("printer-name"))
    p.model = clean(item("printer-make-and-model")) or device.get("MDL") or p.model
    p.location = p.location or clean(item("printer-location"))
    state = {3: "Gereed", 4: "Afdrukken", 5: "Gestopt"}.get(item("printer-state"))
    if state and (p.state == "Onbekend" or state == "Gestopt"):
        p.state = state
    for reason in attrs.get("printer-state-reasons", []):
        if not isinstance(reason, str) or reason in ("", "none"):
            continue
        base = re.sub("-(report|warning|error)$", "", reason)
        severity = 0 if reason.endswith("-report") else 1 if reason.endswith(("-warning", "-low")) else 2
        p.alert(severity, REASONS.get(base, base))
    if state == "Gestopt" and not p.severity:
        p.alert(2, clean(item("printer-state-message")) or "Printer gestopt")
    original = list(p.supplies)
    for i, level in enumerate(attrs.get("marker-levels", [])):
        if not isinstance(level, int):
            continue
        kind = clean(item("marker-types", i))
        label = clean(item("marker-names", i)) or kind or "Cartridge"
        kind = {"toner": "Toner", "toner-cartridge": "Toner", "ink": "Inkt",
                "ink-cartridge": "Inkt", "opc": "Drum", "waste-toner": "Afvaltoner",
                "waste-ink": "Afvalinkt"}.get(kind, kind or "Cartridge")
        color = {"#000000": "Zwart", "#00ffff": "Cyaan", "#ff00ff": "Magenta",
                 "#ffff00": "Geel", "#808080": "Grijs", "#ff0000": "Rood",
                 "#d10716": "Rood"}.get(clean(item("marker-colors", i)).lower(), color_name(label))
        waste = kind.startswith("Afval")
        if waste and 0 <= level <= 100:
            level = 100 - level
        # Prefer the MIB reading. Some devices report -2 over SNMP and a
        # usable percentage over IPP. Only fill unambiguous matches.
        matches = [s for s in original if s.kind == kind and s.color == color]
        if not matches and kind in ("Inkt", "Toner", "Cartridge"):
            matches = [s for s in original if s in p.inks and s.color == color]
        if matches:
            if len(matches) == 1 and matches[0].percent is None and 0 <= level <= 100:
                matches[0].level, matches[0].maximum, matches[0].unit = level, 100, 19
            continue
        if kind in ("Inkt", "Toner", "Cartridge") and p.inks and not color and original:
            continue
        p.supplies.append(Supply(label, kind, color, level, waste=waste))
