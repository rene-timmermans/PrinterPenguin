"""Settings and mileage of TSC label printers, from their own status pages.

These values are not available over SNMP. Only GET requests to four fixed pages
are sent. The printer changes settings with a POST to other URLs.
"""
import asyncio
from html.parser import HTMLParser
import re

from .model import clean

PAGES = ("/title.asp", "/cgi-bin/general.cgi", "/cgi-bin/media.cgi", "/cgi-bin/network.cgi")
AFTER_PRINT = {"OFF": "Uit", "TEAR": "Afscheuren", "PEEL": "Lostrekken", "CUTTER": "Snijden"}


class Form(HTMLParser):
    """Collect "Label : value" rows, using the current value of form controls."""

    def __init__(self):
        super().__init__()
        self.rows, self.cells = {}, []
        self.skip = False  # Text of an option or radio button that is not selected

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        kind = (attrs.get("type") or "text").lower()
        if tag == "tr":
            self.finish()
        elif tag == "td":
            self.cells.append("")
            self.skip = False
        elif tag == "option":
            self.skip = "selected" not in attrs
        elif tag == "input":
            self.skip = kind != "text" and "checked" not in attrs
            if kind == "text":
                self.add(attrs.get("value") or "")

    def handle_endtag(self, tag):
        if tag in ("select", "td"):
            self.skip = False
        elif tag == "tr":
            self.finish()

    def handle_data(self, data):
        if not self.skip:
            self.add(data)

    def add(self, value):
        if self.cells:
            self.cells[-1] += value + " "

    def finish(self):
        if len(self.cells) >= 2:
            key = clean(self.cells[0]).strip("-: ")
            if key:
                self.rows.setdefault(key, clean(self.cells[1]))
        elif self.cells and clean(self.cells[0]):
            self.rows.setdefault(clean(self.cells[0]), "")  # Selected radio button in a nested table
        self.cells = []


def parse(data):
    form = Form()
    form.feed(data.decode("utf-8", "replace"))
    form.close()
    return form.rows


async def page(ip, path, port=80):
    async with asyncio.timeout(2):
        reader, writer = await asyncio.open_connection(ip, port)
        try:
            writer.write(f"GET {path} HTTP/1.0\r\nHost: {ip}\r\n\r\n".encode())
            await writer.drain()
            data = b""
            while len(data) < 65536 and (part := await reader.read(8192)):
                data += part
        finally:
            writer.close()
    # The CGI pages answer without a status line or headers (HTTP/0.9).
    if data.startswith(b"HTTP/"):
        header, _, data = data.partition(b"\r\n\r\n")
        if not re.match(rb"HTTP/1\.[01] 200\b", header):
            return {}
    return parse(data)


def decimal(value):
    match = re.match(r"\d+(\.\d+)?", value or "")
    return float(match[0]) if match else 0.0


def millimetres(value):
    """1.57 inch -> 40"""
    unit = (value or "").rpartition(" ")[2].lower()
    return round(decimal(value) * {"inch": 25.4, "mm": 1}.get(unit, 0))


def merge(p, rows):
    name = rows.get("Printer Name", "")
    if name:
        # The network name identifies the printer, SNMP only says "Barcode Printer".
        p.name = p.extra["Hostnaam"] = name
    distance = decimal(rows.get("Milage") or rows.get("Mileage"))
    if distance and not p.counter:
        p.counter = f"{distance * 1000:.0f} m" if distance < 1 else f"{distance:.1f} km".replace(".", ",")
    width, height = millimetres(rows.get("Paper Width")), millimetres(rows.get("Paper Height"))
    gap = millimetres(rows.get("Gap Size"))
    speed = decimal(rows.get("Speed"))
    addresses = [rows.get("Subnet Mask"), rows.get("Default Gateway") and "gateway " + rows["Default Gateway"]]
    servers = [rows.get(key) for key in ("Primary DNS Server", "Secondary DNS Server")]
    servers = [server for server in servers if server and server != "0.0.0.0"]
    network = ["DHCP" if "DHCP" in rows else "", *addresses,
               "DNS " + ", ".join(servers) if servers else ""]
    action = rows.get("Post-Print Action", "")
    for key, value in (
            ("Labelformaat", f"{width} × {height} mm" if width and height else ""),
            ("Tussenruimte", f"{gap} mm" if gap else ""),
            ("Sensortype", rows.get("Sensor Type")),
            ("Afdrukmethode", (rows.get("Print Method") or "").replace("-", " ")),
            ("Ingestelde snelheid", f"{speed * 25.4:.0f} mm/s" if speed else ""),
            ("Zwarting", rows.get("Density")),
            ("Na het afdrukken", AFTER_PRINT.get(action, action)),
            ("Netwerkinstellingen", " · ".join(filter(None, network)))):
        if value:
            p.extra[key] = value


async def read(p, port=80):
    rows = {}
    for path in PAGES:  # The printer handles one connection at a time
        try:
            for name, value in (await page(p.ip, path, port)).items():
                rows.setdefault(name, value)
        except (OSError, ValueError):
            continue
    if rows:
        p.sources.append("Web")
        merge(p, rows)
