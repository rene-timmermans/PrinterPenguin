"""Fictional printers for offline UI preview and tests."""
from .model import Printer, Supply, Tray


def examples():
    result = []
    for i, (name, brand, model, location, state, levels, warning) in enumerate((
        ("Administratie", "Epson", "ET-4850", "Eerste verdieping", "Gereed", [79, 63, 42, 91], None),
        ("Balie", "Brother", "HL-L2370DN", "Ontvangst", "Gereed", [9], (1, "Toner bijna op")),
        ("Expeditie", "HP", "LaserJet Pro M404dn", "Magazijn", "Gestopt", [74], (2, "Papier vastgelopen")),
        ("Kantoor", "Canon", "iR-ADV C3530", "Kamer 1.12", "Afdrukken", [50, 84, 37, 45], None),
        ("Kopieerruimte", "Kyocera", "ECOSYS P2040dn", "Begane grond", "Gereed", [79], None),
        ("Studio", "Epson", "ET-8550", "Atelier", "Gereed", [40, 50, 35, 29], None),
        ("Vergaderzaal", "Xerox", "VersaLink B400", "Zaal 2", "Gereed", [81], None),
    )):
        p = Printer(f"192.0.2.{10+i}", name, model, brand, location, f"DEMO-{291+i}",
                    state, f"{18+i}.432 afdrukken", sources=["SNMP", "IPP"],
                    web=("https", "http") if i != 1 else ("http",))
        if warning:
            p.alert(*warning)
        for color, level in zip(("Zwart", "Cyaan", "Magenta", "Geel"), levels):
            kind = "Inkt" if brand == "Epson" else "Toner"
            p.supplies.append(Supply(f"{kind} · {color}", kind, color, level))
        if i == 1:
            p.supplies.append(Supply("Drumeenheid", "Drum", "", 60))
        if i in (0, 5):
            p.jobs, p.accepting, p.color_supported, p.duplex = 0, True, True, i == 0
            p.trays = [Tray("", "A4", 68, 100, True)]
            p.firmware = "1.20"
        if i == 6:
            p.missing = True
        result.append(p)
    return result
