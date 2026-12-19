"""Printer-MIB (RFC 3805) and Host Resources MIB (RFC 2790)."""
import asyncio
from .model import Printer, Supply, clean, color_name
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
        yield Supply(label or kind, kind, color_name(color) or color_name(label),
                     level if isinstance(level, int) else None,
                     cap if isinstance(cap, int) else None, row.get(7),
                     row.get(4) == 4 or kind.startswith("Afval"))


async def details(client, p, idx):
    keys = [MIB + (1, n, 0) for n in (1, 5, 6)]
    keys += [GENERAL + (n, idx) for n in (16, 17)]
    keys += [DEVICE + (n, idx) for n in (3, 5)]
    keys += [STATUS + (n, idx) for n in (1, 2)]
    data = await client.query(keys, next_entry=False)
    sys, host, loc, name, serial, model, health, status, errors = [
        data.get(k, (None, None))[1] for k in keys]
    p.name = clean(name) or clean(host) or p.name
    p.location, p.serial = clean(loc), clean(serial)
    p.model = clean(model) or clean(sys).split(",")[0]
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
    for row in (await client.columns(MARKER, (3, 4), 8)).values():
        if isinstance(row.get(4), int) and row.get(3) in (7, 8):
            unit = "afdrukken" if row[3] == 7 else "vellen"
            p.counter = f"{row[4]:,} {unit}".replace(",", ".")
            break


async def probe(address, community, version, port=161):
    if not community:
        return None
    try:
        client = Client(address, community, version, port)
    except OSError:
        return None
    try:
        # Identify a printer from a printer-specific table, never from sysDescr.
        roots = [STATUS + (1,), GENERAL + (16,), SUPPLIES + (6,)]
        data = await client.query(roots)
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
        return None
    finally:
        client.sock.close()
