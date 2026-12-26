"""Printer-MIB (RFC 3805) and Host Resources MIB (RFC 2790)."""
import asyncio
import re

from . import vendors
from .model import Printer, Supply, Tray, clean, color_name, device_id, known_serial, uptime
from .snmp import Client, oid

MIB = oid("1.3.6.1.2.1")
PRT = MIB + (43,)
GENERAL = PRT + (5, 1, 1)
HR = MIB + (25, 3)
STATUS = HR + (5, 1)
DEVICE = HR + (2, 1)
SUPPLIES = PRT + (11, 1, 1)
COLORANTS = PRT + (12, 1, 1)
ALERTS = PRT + (18, 1, 1)
MARKER = PRT + (10, 2, 1)
INPUT = PRT + (8, 2, 1)
ENTITY = MIB + (47, 1, 1, 1, 1)
MEDIA_PATH = PRT + (13, 4, 1)
INTERPRETER = PRT + (15, 1, 1)
OUTPUT = PRT + (9, 2, 1)
DISPLAY = PRT + (16, 5, 1)
PRINTER_TYPE = HR + (1, 5)
UPTIME, CONTACT = MIB + (1, 3, 0), MIB + (1, 4, 0)
MEMORY = MIB + (25, 2, 2, 0)
INTERFACE = MIB + (2, 2, 1)
# IEEE 1284 device ID. Defined by HP, also answered by print servers of other brands.
DEVICE_ID = vendors.ENTERPRISE + oid("11.2.3.9.1.1.7.0")

# PrtMediaPathMaxSpeedPrintUnitTC: length units per hour, converted to mm/s.
SPEEDS = {3: 0.00254 / 3600, 4: 0.001 / 3600, 16: 304.8 / 3600, 17: 1000 / 3600}
# One millimetre in the length units of a supply (0.0001 inch and micrometres).
MILLIMETRE = {3: 40, 4: 1000}

ERRORS = [
    (1, "Papier bijna op"), (2, "Papier op"), (1, "Toner of inkt bijna op"),
    (2, "Toner of inkt op"), (2, "Klep open"), (2, "Papier vastgelopen"),
    (2, "Printer offline"), (2, "Service nodig"), (2, "Invoerlade ontbreekt"),
    (2, "Uitvoerlade ontbreekt"), (2, "Verbruiksartikel ontbreekt"),
    (1, "Uitvoerlade bijna vol"), (2, "Uitvoerlade vol"), (1, "Invoerlade leeg"),
    (1, "Onderhoud achterstallig"),
]
KINDS = {3: "Toner", 4: "Afvaltoner", 5: "Inkt", 6: "Inkt", 7: "Inktlint", 8: "Afvalinkt",
         9: "Drum", 10: "Ontwikkelaar", 11: "Fuserolie", 12: "Was", 13: "Waslint",
         14: "Afvalwas", 15: "Fuser", 16: "Coronadraad", 17: "Olielont",
         18: "Reiniging", 19: "Reinigingskussen", 20: "Transferunit", 21: "Toner",
         22: "Olie-eenheid", 23: "Water", 24: "Afvalwater", 25: "Lijmtoevoeging",
         26: "Afvalpapier", 27: "Bindmateriaal", 28: "Band", 29: "Hechtdraad",
         30: "Krimpfolie", 31: "Inpakpapier", 32: "Nietjes", 33: "Inlegvellen", 34: "Omslagen"}


def read_errors(printer, bits):
    if isinstance(bits, bytes):
        for i, (severity, message) in enumerate(ERRORS):
            if i // 8 < len(bits) and bits[i // 8] & (128 >> (i % 8)):
                printer.alert(severity, message)
                if i == 6:
                    printer.state = "Offline"


def read_supplies(rows, colors):
    for key, row in rows.items():
        if len(key) != 2:
            continue
        label = clean(row.get(6))
        kind = KINDS.get(row.get(5), "Overig")
        if kind == "Overig":
            if "toner" in label.lower():
                kind = "Toner"
            elif "ink" in label.lower():
                kind = "Inkt"
        color = clean(colors.get((key[0], row.get(3)), {}).get(4))
        level = row.get(9)
        cap = row.get(8)
        # Label printers can report a fixed 40 micrometres of a 300 metre ribbon.
        # Less than a millimetre is not a measurement, so do not show it as 0%.
        if isinstance(level, int) and 0 < level < MILLIMETRE.get(row.get(7), 0):
            level = -2
        yield Supply(label or kind, kind, color_name(color) or color_name(label),
                     level if isinstance(level, int) else None,
                     cap if isinstance(cap, int) else None, row.get(7),
                     row.get(4) == 4 or kind.startswith("Afval"))


async def details(client, p, idx):
    keys = [MIB + (1, n, 0) for n in (1, 5, 6, 2)]
    keys += [GENERAL + (n, idx) for n in (16, 17)]
    keys += [DEVICE + (n, idx) for n in (3, 5)]
    keys += [STATUS + (n, idx) for n in (1, 2)]
    data = await client.query(keys, next_entry=False)
    sys, host, loc, object_id, name, serial, model, health, status, errors = [
        data.get(k, (None, None))[1] for k in keys]
    p.name = clean(name) or clean(host) or p.name
    p.location, p.serial = clean(loc), known_serial(clean(serial))
    p.model = clean(model)
    # Some label printers append the firmware to the model: "X1 A2.11 EZ".
    version = re.search(r"\bVersion:\s*(\S+)", clean(sys))
    if version and f" {version[1]}" in p.model:
        p.firmware = version[1]
        p.model = p.model.partition(f" {version[1]}")[0]
    if clean(host):
        p.extra["Hostnaam"] = clean(host)
    p.state = {3: "Gereed", 4: "Afdrukken", 5: "Opwarmen"}.get(status, p.state)
    read_errors(p, errors)
    if health == 5:
        p.state = "Gestopt"
        if not p.severity:
            p.alert(2, "Printer buiten gebruik")
    if health == 3 and not p.severity:
        p.alert(1, "Printer meldt een waarschuwing")
    rows = await client.columns(SUPPLIES, (3, 4, 5, 6, 7, 8, 9))
    colors = await client.columns(COLORANTS, (4,)) if rows else {}
    p.supplies = list(read_supplies(rows, colors))
    alerts = await client.columns(ALERTS, (2, 7, 8))
    for row in alerts.values():
        level = {3: 2, 4: 1, 5: 1}.get(row.get(2), 0)
        desc = clean(row.get(8))
        if desc or isinstance(row.get(7), int):
            p.alert(level, desc or f"Printermelding {row[7]}")
    markers = (await client.columns(MARKER, (3, 4, 6), 8)).values()
    process_colors = [row[6] for row in markers if isinstance(row.get(6), int)]
    if any(n >= 3 for n in process_colors):
        p.color_supported = True
    elif process_colors == [1] and all(s.color in ("", "Zwart") for s in p.supplies):
        p.color_supported = False
    for row in markers:
        if isinstance(row.get(4), int) and row.get(3) in (7, 8):
            unit = "afdrukken" if row[3] == 7 else "vellen"
            p.counter = f"{row[4]:,} {unit}".replace(",", ".")
            break
    for key, row in sorted((await client.columns(INPUT, (8, 9, 10, 12, 13, 21), 16)).items()):
        if len(key) != 2 or not any(k in row for k in (10, 12, 13)):
            continue
        media = clean(row.get(12)) or clean(row.get(21))
        p.trays.append(Tray(clean(row.get(13)), "" if media.lower() == "unknown" else media,
                            row.get(10) if isinstance(row.get(10), int) else None,
                            row.get(9) if isinstance(row.get(9), int) else None, row.get(8) == 8))
    # ENTITY-MIB: identify the chassis rather than a network card or accessory.
    classes = await client.columns(ENTITY, (5,), 12)
    for key, row in classes.items():
        if row.get(5) == 3 and len(key) == 1:
            ids = [ENTITY + (n,) + key for n in (9, 11, 12, 13)]
            data = await client.query(ids, next_entry=False)
            firmware, serial, brand, model = [clean(data.get(k, (None, None))[1]) for k in ids]
            p.firmware = firmware or p.firmware
            p.serial = p.serial or serial
            p.model = p.model or model
            p.brand = brand
            break
    vendor = vendors.vendor_for(object_id, " ".join((p.brand, p.model, clean(sys))))
    fallback = clean(sys).split(",")[0]
    if vendor:
        p.brand = p.brand or vendor
        try:
            await vendors.extras(client, p, vendor, idx)
        finally:
            p.model = p.model or fallback
    else:
        p.model = p.model or fallback
    lines = await client.columns(DISPLAY, (2,), 6)
    panel = [clean(row.get(2)) for _, row in sorted(lines.items())]
    if any(panel):
        p.extra["Bedieningspaneel"] = "\n".join(filter(None, panel))


async def capabilities(client, p):
    """Optional properties, mainly for printers that do not support IPP."""
    data = await client.query([DEVICE_ID, UPTIME, CONTACT, MEMORY], next_entry=False)
    identity, ticks, contact, memory = [data.get(k, (None, None))[1] for k in (DEVICE_ID, UPTIME, CONTACT, MEMORY)]
    device = device_id(identity)
    if clean(contact):
        p.extra["Contactpersoon"] = clean(contact)
    if isinstance(ticks, int) and uptime(ticks // 100):
        p.extra["Tijd sinds opstarten"] = uptime(ticks // 100)
    if isinstance(memory, int) and memory >= 1024:
        p.extra["Geheugen"] = f"{memory // 1024} MB"
    p.brand = p.brand or device.get("MFG") or device.get("MANUFACTURER") or ""
    p.model = p.model or device.get("MDL") or device.get("MODEL") or ""
    paths = (await client.columns(MEDIA_PATH, (2, 4, 9), 8)).values()
    kinds = {row.get(9) for row in paths}
    if kinds & {3, 4}:
        p.duplex = True
    elif kinds == {5}:
        p.duplex = False
    speeds = [(row.get(2), row[4]) for row in paths if isinstance(row.get(4), int) and row[4] > 0]
    pages = max((round(n / 60) for unit, n in speeds if unit in (7, 8)), default=0)
    length = max((round(n * SPEEDS[unit]) for unit, n in speeds if unit in SPEEDS), default=0)
    if pages:
        p.extra["Pagina’s/min"] = str(pages)
    if length:
        p.extra["Maximale snelheid"] = f"{length} mm/s"
    languages = device.get("CMD") or device.get("COMMAND SET")
    if not languages:
        rows = await client.columns(INTERPRETER, (5,), 16)
        names = [clean(row.get(5)) for _, row in sorted(rows.items())]
        languages = ", ".join(dict.fromkeys(filter(None, names)))
    if languages:
        p.extra["Printertalen"] = languages
    interfaces = sorted((await client.columns(INTERFACE, (3, 6, 8), 8)).items())
    # Ethernet (6) or Wi-Fi (71). Prefer the interface that is in use.
    cards = [row for _, row in interfaces if row.get(3) in (6, 71)
             and isinstance(row.get(6), bytes) and len(row[6]) == 6 and any(row[6])]
    if cards:
        p.extra["MAC-adres"] = min(cards, key=lambda row: row.get(8) != 1)[6].hex(":").upper()
    sizes = []
    for row in (await client.columns(MARKER, (8, 9, 10), 8)).values():
        unit = {3: "dpi", 4: "dpcm"}.get(row.get(8))
        feed, cross = row.get(9), row.get(10)
        if unit and isinstance(feed, int) and isinstance(cross, int) and feed > 0 and cross > 0:
            sizes.append(f"{cross} × {feed} {unit}")
    if sizes:
        p.extra["Resoluties"] = ", ".join(dict.fromkeys(sizes))
    bins = [clean(row.get(7)) for _, row in sorted((await client.columns(OUTPUT, (7,), 8)).items())]
    if any(bins):
        p.extra["Uitvoerlades"] = ", ".join(dict.fromkeys(filter(None, bins)))


async def probe(address, community, version, port=161):
    if not community:
        return None
    try:
        client = Client(address, community, version, port)
    except OSError:
        return None
    try:
        # Identify a printer from a printer-specific table, never from sysDescr.
        roots = [STATUS + (1,), GENERAL + (16,), SUPPLIES + (6,), GENERAL + (17,)]
        data = await client.query(roots)
        # A partial Printer MIB may implement only counters or supply levels.
        # Only send an extra request to an agent that has already responded.
        if client.responded and not any(key[:len(root)] == root for root, (key, _) in data.items()):
            data = await client.query([MARKER + (4,), SUPPLIES + (9,), INPUT + (10,), STATUS + (2,)])
            if not any(key[:len(root)] == root for root, (key, _) in data.items()):
                devices = await client.columns(DEVICE, (2,), 16)
                root = DEVICE + (2,)
                data = {root: (root + key, PRINTER_TYPE) for key, row in devices.items()
                        if len(key) == 1 and row.get(2) == PRINTER_TYPE}
        for root, (key, value) in data.items():
            if key[:len(root)] != root or len(key) <= len(root):
                continue
            idx = key[len(root)]
            p = Printer(address, sources=["SNMP"])
            if root == roots[0]:
                p.state = {3: "Gereed", 4: "Afdrukken", 5: "Opwarmen"}.get(value, p.state)
            if roots[1] in data:
                name_key, name = data[roots[1]]
                if name_key == roots[1] + (idx,):
                    p.name = clean(name)
            try:
                await asyncio.wait_for(details(client, p, idx), 7)
            except TimeoutError:
                p.alert(0, "Een deel van de SNMP-gegevens ontbreekt")
                return p
            try:
                await asyncio.wait_for(capabilities(client, p), 3)
            except TimeoutError:
                pass  # Status and supplies are complete
            return p
        return None
    finally:
        client.sock.close()
