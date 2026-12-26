"""Optional read-only extensions. Sources and model limitations in docs/printers.md."""
import re

from .model import clean
from .snmp import oid

ENTERPRISE = oid("1.3.6.1.4.1")
# Fields in different counter families need not have the same accounting rules.
# In particular, never infer a total by adding scans, copies and print jobs.
PROFILES = {
    "HP": (11, {
        "firmware": "2.3.9.4.2.1.1.3.6.0", "counter": "2.3.9.4.2.1.4.1.2.5.0",
        "Zwart-witafdrukken": "2.3.9.4.2.1.4.1.2.6.0", "Kleurafdrukken": "2.3.9.4.2.1.4.1.2.7.0",
        "Dubbelzijdige afdrukken": "2.3.9.4.2.1.4.1.2.22.0",
    }),
    "Brother": (2435, {"serial": "2.3.9.4.2.1.5.5.1.0", "firmware": "2.3.9.4.2.1.5.5.17.0"}),
    "Canon": (1602, {"counter": "1.11.1.3.1.4.301", "Scans": "1.11.1.3.1.4.501",
                     "Kopieën": "1.11.1.3.1.4.101"}),
    "Epson": (1248, {"serial": "1.2.2.1.1.1.5.1", "model": "1.1.3.1.3.8.0", "counter": "1.2.2.27.1.1.3.1.1"}),
    "Konica Minolta": (18334, {
        "Kopieën zwart-wit": "1.1.1.5.7.2.2.1.5.1.1", "Kopieën kleur": "1.1.1.5.7.2.2.1.5.2.1",
        "Zwart-witafdrukken": "1.1.1.5.7.2.2.1.5.1.2", "Kleurafdrukken": "1.1.1.5.7.2.2.1.5.2.2",
    }),
    "Kyocera": (1347, {"counter": "43.10.1.1.12.1.1", "Scans": "46.10.1.1.5.3"}),
    "Lexmark": (641, {}),  # deviceTable uses its own index, mapped below
    "Ricoh": (367, {"counter": "3.2.1.2.19.2.0"}),
    "Samsung": (236, {"model": "11.5.11.55.5.1.1.0", "firmware": "11.5.11.55.5.1.2.0",
                      "serial": "11.5.11.55.5.1.4.0"}),
    "Xerox": (253, {"serial": "8.53.3.2.1.3.{index}"}),
    "Zebra": (10642, {"model": "1.1.0", "firmware": "1.2.0"}),
}


def vendor_for(object_id, description):
    if isinstance(object_id, tuple) and object_id[:6] == ENTERPRISE and len(object_id) > 6:
        for brand, (enterprise, _) in PROFILES.items():
            if object_id[6] == enterprise:
                return brand
    for brand in PROFILES:
        if re.search(r"\b" + brand + r"\b", description, re.I):
            return brand
    if re.search(r"\bHewlett[ -]Packard\b", description, re.I):
        return "HP"
    return ""


async def extras(client, p, brand, index):
    enterprise, profile = PROFILES[brand]
    if brand == "Lexmark" and not (p.model and p.serial):
        rows = await client.columns(ENTERPRISE + (enterprise, 6, 2, 3, 1), (3, 4, 5), 16)
        for row in rows.values():
            if row.get(3) == index:
                p.model = p.model or clean(row.get(4))
                p.serial = p.serial or clean(row.get(5))
                break
        return
    keys = {ENTERPRISE + (enterprise,) + oid(suffix.format(index=index)): name
            for name, suffix in profile.items()
            if not getattr(p, name, None)}
    if not keys:
        return
    results = await client.query(keys, next_entry=False)
    for key, (_, value) in results.items():
        name = keys[key]
        if name in ("model", "firmware", "serial"):
            text = clean(value)
            if text and "�" not in text and all(c.isprintable() for c in text):
                setattr(p, name, text)
        elif type(value) is int and value >= 0:
            if name == "counter":
                p.counter = f"{value:,} afdrukken".replace(",", ".")
            else:
                p.extra[name] = str(value)
