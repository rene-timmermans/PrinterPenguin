"""Read IPP attributes and check the printer's HTTP endpoints."""
import asyncio
import re
import ssl
import struct
from urllib.parse import quote

from .model import Supply, Tray, clean, device_id, color_name, known_serial, uptime

CORE = (
    "printer-name", "printer-info", "printer-location", "printer-make-and-model",
    "printer-device-id", "printer-state", "printer-state-message", "printer-state-reasons",
    "marker-names", "marker-types", "marker-levels", "marker-colors",
)
DETAILS = {
    "printer-resolution-supported": "Resoluties", "pages-per-minute": "Pagina’s/min",
    "pages-per-minute-color": "Kleurenpagina’s/min", "media-default": "Standaardpapier",
    "media-ready": "Beschikbaar papier", "media-source-supported": "Papierbronnen",
    "media-supported": "Papierformaten", "media-type-supported": "Papiersoorten",
    "document-format-supported": "Bestandsformaten", "ipp-versions-supported": "IPP-versies",
    "printer-organization": "Organisatie", "printer-organizational-unit": "Afdeling",
    "print-color-mode-supported": "Afdrukstanden", "printer-uuid": "UUID",
    "finishing-template-supported": "Afwerking",
}
ATTRIBUTES = CORE + (
    "printer-supply", "printer-supply-description", "printer-input-tray",
    "printer-impressions-completed", "printer-media-sheets-completed",
    "printer-serial-number", "printer-firmware-string-version",
    "queued-job-count", "printer-is-accepting-jobs", "color-supported", "sides-supported",
    "printer-alert-description", "printer-dns-sd-name", "operations-supported",
    "printer-output-tray", "printer-up-time", "ipp-features-supported", "mopria-certified",
    "printer-firmware-version",
) + tuple(DETAILS)
REASONS = {
    "media-empty": "Papier op", "media-needed": "Papier nodig", "media-low": "Papier bijna op",
    "media-jam": "Papier vastgelopen", "door-open": "Klep open", "cover-open": "Klep open",
    "toner-low": "Toner of inkt bijna op", "toner-empty": "Toner of inkt op",
    "marker-supply-low": "Toner of inkt bijna op", "marker-supply-empty": "Toner of inkt op",
    "marker-waste-almost-full": "Afvalbak bijna vol", "marker-waste-full": "Afvalbak vol",
    "paused": "Onderbroken", "output-area-full": "Uitvoerlade vol",
    "output-area-almost-full": "Uitvoerlade bijna vol", "offline": "Printer offline",
    "input-tray-missing": "Invoerlade ontbreekt", "output-tray-missing": "Uitvoerlade ontbreekt",
    "connecting-to-device": "Verbinding maken", "shutdown": "Uitgeschakeld",
    "printer-stopped": "Printer gestopt", "cups-pki-invalid": "Ongeldig certificaat",
}


def field(tag, name, value):
    name = name.encode()
    if isinstance(value, str):
        value = value.encode()
    return struct.pack(">BH", tag, len(name)) + name + struct.pack(">H", len(value)) + value


def operation(uri, language, version, code, request_id):
    body = struct.pack(">BBHIB", *version, code, request_id, 1)
    body += field(0x47, "attributes-charset", "utf-8")
    body += field(0x48, "attributes-natural-language", language)
    return body + field(0x45, "printer-uri", uri)


def ipp_request(uri, language="nl", attributes=ATTRIBUTES, version=(1, 1)):
    body = operation(uri, language, version, 11, 1)
    for i, attr in enumerate(attributes):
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
        if tag == 0x22 and raw in (b"\x00", b"\x01"):
            value = bool(raw[0])
        elif tag in (0x21, 0x23) and len(raw) == 4:
            value = int.from_bytes(raw, "big", signed=True)
        elif tag == 0x32 and len(raw) == 9:
            x, y, unit = struct.unpack(">IIB", raw)
            if not x or not y or unit not in (3, 4):
                continue
            value = f"{x} × {y} " + ("dpi" if unit == 3 else "dpcm")
        elif tag in (0x35, 0x36):  # textWithLanguage / nameWithLanguage
            start = 2 + int.from_bytes(raw[:2], "big")
            length = int.from_bytes(raw[start:start+2], "big")
            if start + 2 + length != len(raw):
                continue
            value = clean(raw[start+2:])
        elif tag == 0x30 and name in ("printer-supply", "printer-input-tray", "printer-output-tray"):
            value = raw[:2048].decode("utf-8", "replace")
        else:
            value = clean(raw)
        if len(values.setdefault(name, [])) < 64:
            values[name].append(value)
    return {}


class MissingPath(ValueError):
    pass


async def response_body(reader, mime=b"application/ipp"):
    # Some printers (including Canon G600) send 100 Continue even without
    # an Expect header. Only the final response describes the IPP body.
    for _ in range(5):
        headers = (await reader.readuntil(b"\r\n\r\n")).lower()
        if not re.match(rb"http/1\.[01] 100\b", headers):
            break
    if re.match(rb"http/1\.[01] 404\b", headers):
        raise MissingPath
    if not re.match(rb"http/1\.[01] 200\b", headers):
        return b""
    if not re.search(rb"\r\ncontent-type:[^\r\n]*" + re.escape(mime), headers):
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


async def _get_attributes(ip, port, path, secure, language, attributes, version):
    scheme = "ipps" if secure else "ipp"
    data = ipp_request(f"{scheme}://{ip}:{port}{path}", language, attributes, version)
    headers = (f"POST {path} HTTP/1.1\r\nHost: {ip}:{port}\r\nConnection: close\r\n"
               f"Content-Type: application/ipp\r\nContent-Length: {len(data)}\r\n\r\n")
    reader, writer = await asyncio.wait_for(
        asyncio.open_connection(ip, port, ssl=tls_context() if secure else None), 1.1)
    try:
        writer.write(headers.encode() + data)
        await writer.drain()
        return await response_body(reader)
    except MissingPath:
        raise
    except (OSError, EOFError, ValueError, asyncio.LimitOverrunError):
        return b""
    finally:
        writer.close()


class Attributes(dict):
    """Keep the successful local endpoint separate from device-supplied values."""

    def __init__(self, values, path, port, version):
        super().__init__(values)
        self.path, self.port, self.version = path, port, version


async def extend(result, ip, port, resource, secure, language, version):
    # Some embedded implementations reject long attribute lists.
    extra = ATTRIBUTES[len(CORE):]
    for start in range(0, len(extra), 10):
        part = await _get_attributes(ip, port, resource, secure, language, extra[start:start+10], version)
        result.update(parse_ipp(part))


async def query(ip, path="ipp/print", secure=False, port=631, language="nl"):
    paths = dict.fromkeys(("/" + quote(path.lstrip("/"), safe="/-._~"), "/ipp/print", "/ipp/printer", "/ipp"))
    result = {}
    try:
        async with asyncio.timeout(5):
            for resource in paths:
                try:
                    version = (1, 1)
                    for attributes in (ATTRIBUTES, CORE):
                        body = await _get_attributes(ip, port, resource, secure, language, attributes, version)
                        if not body and not secure and attributes is ATTRIBUTES:
                            secure = True
                            body = await _get_attributes(ip, port, resource, secure, language, attributes, version)
                        if body[2:4] == b"\x05\x03":  # server-error-version-not-supported
                            version = (2, 0)
                            body = await _get_attributes(ip, port, resource, secure, language, attributes, version)
                        if body[2:4] == b"\x04\x06":  # client-error-not-found
                            raise MissingPath
                        result = parse_ipp(body)
                        if result:
                            if attributes is CORE:
                                # Keep the basic reply even if the optional queries time out.
                                try:
                                    async with asyncio.timeout(1.5):
                                        await extend(result, ip, port, resource, secure, language, version)
                                except (MissingPath, OSError):
                                    pass
                            return Attributes(result, resource, port, version), secure
                    break
                except MissingPath:
                    continue
    except OSError:
        if result:
            return Attributes(result, resource, port, version), secure
    return {}, secure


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


def fields(raw):
    """PWG 5100.13 supply and tray records. Accept unit:percent as well."""
    if not isinstance(raw, str):
        return {}
    values = {}
    for pair in raw.split(";"):
        parts = re.split("[=:]", pair, maxsplit=1)
        if len(parts) == 2:
            values[parts[0].strip().lower()] = clean(parts[1])
    return values


def number(value):
    if type(value) is int or (isinstance(value, str) and re.fullmatch(r"-?[0-9]{1,10}", value)):
        return int(value)
    return None


def supply_kind(value):
    key = value.lower().replace("-", "")
    return {"toner": "Toner", "tonercartridge": "Toner", "ink": "Inkt",
            "inkcartridge": "Inkt", "inkribbon": "Inktlint", "opc": "Drum",
            "developer": "Ontwikkelaar", "fuser": "Fuser", "transferunit": "Transferunit",
            "wastetoner": "Afvaltoner", "wasteink": "Afvalinkt",
            "fuseroil": "Fuserolie", "wax": "Was", "wastewax": "Afvalwas", "staples": "Nietjes"}.get(key, value or "Cartridge")


def add_supplies(p, readings):
    # Keep known MIB readings and only fill unambiguous gaps. Two cartridges
    # of the same colour in one response are distinct physical supplies.
    original = list(p.supplies)
    for supply in readings:
        kind, color = supply.kind, supply.color
        ink = kind in ("Inkt", "Toner", "Cartridge") and not supply.waste
        matches = [s for s in original if s.kind == kind and s.color == color]
        if not matches and ink:
            matches = [s for s in original if s in p.inks and s.color == color]
        if matches:
            if len(matches) == 1 and matches[0].percent is None and supply.percent is not None:
                matches[0].level, matches[0].maximum, matches[0].unit = supply.level, supply.maximum, supply.unit
        elif not (ink and not color and any(s in p.inks for s in original)):
            p.supplies.append(supply)


def merge(p, attrs, secure=False):
    def item(name, i=0, default=""):
        values = attrs.get(name, [])
        return values[i] if i < len(values) else default

    p.sources.append("IPPS" if secure else "IPP")
    device = device_id(item("printer-device-id"))
    p.brand = device.get("MFG") or device.get("MANUFACTURER") or p.brand
    p.serial = p.serial or known_serial(clean(item("printer-serial-number")) or device.get("SN")
                                        or device.get("SERN") or device.get("SERIALNUMBER") or "")
    p.name = p.name or clean(item("printer-info")) or clean(item("printer-name")) or clean(item("printer-dns-sd-name"))
    p.model = clean(item("printer-make-and-model")) or device.get("MDL") or device.get("MODEL") or p.model
    p.location = p.location or clean(item("printer-location"))
    p.firmware = (clean(item("printer-firmware-string-version")) or p.firmware
                  or clean(item("printer-firmware-version")))
    for key, title in DETAILS.items():
        values = [str(v) for v in attrs.get(key, []) if isinstance(v, (str, int)) and v != ""]
        if values:
            p.extra[title] = ", ".join(dict.fromkeys(values))
    commands = device.get("CMD") or device.get("COMMAND SET")
    if commands:
        p.extra["Printertalen"] = commands
    bins = [fields(raw).get("name", "") for raw in attrs.get("printer-output-tray", [])]
    if any(bins):
        p.extra["Uitvoerlades"] = ", ".join(dict.fromkeys(filter(None, bins)))
    if uptime(item("printer-up-time")):
        p.extra.setdefault("Tijd sinds opstarten", uptime(item("printer-up-time")))
    mobile = [f"AirPrint {f.partition('-')[2]}" for f in attrs.get("ipp-features-supported", [])
              if isinstance(f, str) and re.fullmatch(r"airprint-[0-9.]+", f)]
    if clean(item("mopria-certified")):
        mobile.append("Mopria " + clean(item("mopria-certified")))
    if mobile:
        p.extra["Mobiel afdrukken"] = ", ".join(mobile)
    media = attrs.get("media-supported", [])
    p.a4 = any("iso_a4_210x297mm" in attrs.get(k, []) for k in ("media-supported", "media-default", "media-ready"))
    formats = attrs.get("document-format-supported", [])
    supported = next((f for f in ("application/pdf", "image/jpeg") if f in formats), "")
    if (isinstance(attrs, Attributes) and supported and 2 in attrs.get("operations-supported", [])
            and (p.a4 or not media and supported == "application/pdf")):
        p.print_uri = f"{'ipps' if secure else 'ipp'}://{p.ip}:{attrs.port}{attrs.path}"
        p.print_format = supported
        p.ipp_version = attrs.version
    jobs = number(item("queued-job-count"))
    if jobs is not None and jobs >= 0:
        p.jobs = jobs
    if isinstance(item("printer-is-accepting-jobs"), bool):
        p.accepting = item("printer-is-accepting-jobs")
    if isinstance(item("color-supported"), bool):
        p.color_supported = item("color-supported")
    sides = set(attrs.get("sides-supported", []))
    if sides.intersection({"two-sided-long-edge", "two-sided-short-edge"}):
        p.duplex = True
    elif "one-sided" in sides:
        p.duplex = False
    for key, unit in (("printer-impressions-completed", "afdrukken"), ("printer-media-sheets-completed", "vellen")):
        count = number(item(key))
        if not p.counter and count is not None and count >= 0:
            p.counter = f"{count:,} {unit}".replace(",", ".")
    trays = []
    for raw in attrs.get("printer-input-tray", []):
        row = fields(raw)
        if any(key in row for key in ("name", "medianame", "level")):
            trays.append(Tray(row.get("name", ""), row.get("medianame", ""), number(row.get("level")),
                              number(row.get("maxcapacity")), row.get("unit", "").lower() == "sheets"))
    if trays and (not p.trays or (all(tray.level in (-1, -2, None) for tray in p.trays)
                                 and any(tray.level not in (-1, -2, None) for tray in trays))):
        p.trays = trays
    state = {3: "Gereed", 4: "Afdrukken", 5: "Gestopt"}.get(item("printer-state"))
    if state and (p.state == "Onbekend" or state == "Gestopt"):
        p.state = state
    for reason in attrs.get("printer-state-reasons", []):
        if not isinstance(reason, str) or reason in ("", "none"):
            continue
        base = re.sub("-(report|warning|error)$", "", reason)
        severity = 0 if reason.endswith("-report") else 1 if reason.endswith(("-warning", "-low")) else 2
        p.alert(severity, REASONS.get(base, base), reason)
    for line in attrs.get("printer-alert-description", []):
        if clean(line) and not any(message == clean(line) for _, message in p.alerts):
            p.alert(0, clean(line))
    if state == "Gestopt" and not p.severity:
        p.alert(2, clean(item("printer-state-message")) or "Printer gestopt")
    readings = []
    for i, raw in enumerate(attrs.get("printer-supply", [])):
        row = fields(raw)
        if not ("type" in row or "level" in row):
            continue
        label = clean(item("printer-supply-description", i))
        kind = supply_kind(row.get("type", ""))
        color = color_name(row.get("colorantname", "")) or color_name(label)
        waste = kind.startswith("Afval") or row.get("class", "").lower() == "receptaclethatisfilled"
        # Unlike CUPS marker-levels, PWG uses Printer MIB space remaining for waste.
        readings.append(Supply(label or kind, kind, color, number(row.get("level")),
                               number(row.get("maxcapacity")), 19 if row.get("unit") == "percent" else None, waste))
    add_supplies(p, readings)
    readings = []
    for i, level in enumerate(attrs.get("marker-levels", [])):
        if type(level) is not int:
            continue
        kind = clean(item("marker-types", i))
        label = clean(item("marker-names", i)) or kind or "Cartridge"
        kind = supply_kind(kind)
        color = {"#000000": "Zwart", "#00ffff": "Cyaan", "#ff00ff": "Magenta",
                 "#ffff00": "Geel", "#808080": "Grijs", "#ff0000": "Rood",
                 "#d10716": "Rood"}.get(clean(item("marker-colors", i)).lower(), color_name(label))
        waste = kind.startswith("Afval")
        if waste and 0 <= level <= 100:
            level = 100 - level
        readings.append(Supply(label, kind, color, level, waste=waste))
    add_supplies(p, readings)
