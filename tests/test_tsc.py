"""Status pages of a TSC label printer, including replies without HTTP headers."""
import asyncio
import unittest
from unittest.mock import AsyncMock, patch

from printerpenguin import discovery, ipp, mib, multifunction, tsc, wsd
from printerpenguin.i18n import Language
from printerpenguin.model import Printer

PAGES = {
    "/title.asp": "<TR><TD>Version :</TD><TD>ATP-600Pro</TD></TR><TR><TD>Milage :</TD><TD>0.141602 Km</TD></TR>",
    "/cgi-bin/general.cgi": """<TR><TD>General Setup</TD><TD></TD></TR><FORM><TR><TD>Speed :</TD><TD>
        <INPUT size=4 value='2' name=speed></TD></TR><TR><TD>Density :</TD><TD><SELECT><OPTION >7</OPTION>
        <OPTION SELECTED>8</OPTION><OPTION >9</OPTION></SELECT></TD></TR><TR><TD>Post-Print Action :</TD><TD>
        <SELECT><OPTION >OFF</OPTION><OPTION SELECTED>TEAR</OPTION></SELECT></TD></TR><TR><TD>
        <INPUT type=submit value='Set'></TD><TD><INPUT type=password value='secret'></TD></TR></FORM>""",
    "/cgi-bin/media.cgi": """<TR><TD>Paper Width :</TD><TD><INPUT value='1.57'> inch</TD></TR>
        <TR><TD>Paper Height :</TD><TD><INPUT value='1.63'> inch</TD></TR><TR><TD>Gap Size :</TD><TD>
        <INPUT value='0.21'> inch</TD></TR><TR><TD>Sensor Type :</TD><TD><INPUT type=radio CHECKED value=0>Gap
        <INPUT type=radio value=1>Black Mark</TD></TR><TR><TD>Print Method :</TD><TD><SELECT>
        <OPTION SELECTED>Thermal-Transfer</OPTION></SELECT></TD></TR>""",
    "/cgi-bin/network.cgi": """<TR><TD>Printer Name :</TD><TD><INPUT value='LABEL02'></TD></TR>
        <TR><TD>IP Address :</TD><TD><TABLE><TR><TD><INPUT type=radio CHECKED value='0'>DHCP</TD></TR><TR><TD>
        <INPUT type=radio value='1'>Static IP<TABLE><TR><TD>--- IP Address :</TD><TD><INPUT value='192.0.2.5'></TD></TR>
        <TR><TD>--- Subnet Mask :</TD><TD><INPUT value='255.255.255.0'></TD></TR><TR><TD>--- Default Gateway :</TD>
        <TD><INPUT value='192.0.2.254'></TD></TR></TABLE></TD></TR></TABLE></TD></TR>
        <TR><TD>Primary DNS Server :</TD><TD><INPUT value='192.0.2.53'></TD></TR>
        <TR><TD>Secondary DNS Server :</TD><TD><INPUT value='0.0.0.0'></TD></TR>""",
}


class TscTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.requests, self.status = [], b"200 OK"

        async def serve(reader, writer):
            line = (await reader.readuntil(b"\r\n\r\n")).split(b"\r\n")[0].decode()
            self.requests.append(line)
            path = line.split()[1]
            if path.endswith(".asp"):
                writer.write(b"HTTP/1.0 " + self.status + b"\r\nContent-Type: text/html\r\n\r\n")
            writer.write(b"<HTML><TABLE>" + PAGES[path].encode() + b"</TABLE></HTML>")
            await writer.drain()
            writer.close()
        self.server = await asyncio.start_server(serve, "127.0.0.1", 0)
        self.port = self.server.sockets[0].getsockname()[1]

    async def asyncTearDown(self):
        self.server.close()
        await self.server.wait_closed()

    async def test_status_pages(self):
        p = Printer("127.0.0.1", "Barcode Printer", brand="TSC", extra={"Hostnaam": "ATP-600Pro"})
        await tsc.read(p, self.port)
        self.assertEqual(self.requests, [f"GET {path} HTTP/1.0" for path in PAGES])
        self.assertEqual((p.name, p.counter, p.sources), ("LABEL02", "142 m", ["Web"]))
        shown = {k: v for k, v in p.properties(Language("en")).items() if v}
        self.assertEqual(shown, {
            "Speed setting": "51 mm/s", "Density": "8", "Print method": "Thermal Transfer",
            "Label size": "40 × 41 mm", "Label gap": "5 mm", "Media sensor": "Gap", "After printing": "Tear off",
            "Host name": "LABEL02",
            "Network settings": "DHCP · 255.255.255.0 · gateway 192.0.2.254 · DNS 192.0.2.53"})

    async def test_errors_are_not_values(self):
        self.status = b"401 Unauthorized"
        self.assertEqual(await tsc.page("127.0.0.1", "/title.asp", self.port), {})
        p = Printer("127.0.0.1", "Barcode Printer")
        self.server.close()
        await tsc.read(p, self.port)
        self.assertEqual((p.name, p.sources, p.extra), ("Barcode Printer", [], {}))

    def test_long_distance(self):
        p = Printer("192.0.2.5")
        tsc.merge(p, {"Milage": "12.345 Km", "Paper Width": "100.0 mm", "Paper Height": "50 mm"})
        self.assertEqual((p.counter, Language("en").counter(p.counter)), ("12,3 km", "12.3 km"))
        self.assertEqual(p.extra, {"Labelformaat": "100 × 50 mm"})

    async def test_only_tsc_printers(self):
        for brand, count in (("TSC", 1), ("Kyocera", 0)):
            with patch.object(mib, "probe", AsyncMock(return_value=Printer("192.0.2.5", brand=brand))), \
                    patch.object(ipp, "query", AsyncMock(return_value=({}, False))), \
                    patch.object(ipp, "web_protocols", AsyncMock(return_value=("http",))), \
                    patch.object(wsd, "query", AsyncMock(return_value=None)), \
                    patch.object(multifunction, "scanner", AsyncMock()), \
                    patch.object(tsc, "read", AsyncMock()) as read:
                await discovery.inspect("192.0.2.5", "public", 1, None)
                self.assertEqual(read.await_count, count)

    def test_panel_only_shows_known_values(self):
        p = Printer("192.0.2.5", serial="A1", firmware="1.0", sources=["SNMP"])
        self.assertEqual([key for key, _ in p.highlights(Language())],
                         ["IP-adres", "Serienummer", "Firmware", "Bron", "Laatst gezien"])


if __name__ == "__main__":
    unittest.main()
