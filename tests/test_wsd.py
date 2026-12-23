"""A simulated WSD multifunction printer on the loopback interface."""
import asyncio
import re
import unittest
from unittest.mock import AsyncMock, patch

from printerpenguin import discovery, ipp, mib, wsd
from printerpenguin.i18n import Language
from printerpenguin.model import Printer, Supply, uptime

IP = "127.0.0.1"
UUID = "urn:uuid:11111111-2222-3333-4444-555555555555"
DEVPROF = "http://schemas.xmlsoap.org/ws/2006/02/devprof"

ELEMENTS = {
    "PrinterDescription": """<w:ColorSupported>true</w:ColorSupported>
        <w:DeviceId>MFG:Contoso;CMD:PCL,PS;MDL:Office 500;</w:DeviceId><w:PagesPerMinute>30</w:PagesPerMinute>
        <w:PagesPerMinuteColor>25</w:PagesPerMinuteColor><w:PrinterName>Office printer</w:PrinterName>
        <w:PrinterLocation>First floor</w:PrinterLocation>""",
    "PrinterConfiguration": """<w:Storage><w:StorageEntry Name="Base"><w:Type>RAM</w:Type><w:Size>524288</w:Size>
        <w:Free>80</w:Free></w:StorageEntry></w:Storage>
        <w:Consumables><w:ConsumableEntry Name="Slot1"><w:Type>Toner</w:Type><w:Color>Black</w:Color>
        <w:Level>40</w:Level><w:Model>TK-1</w:Model></w:ConsumableEntry>
        <w:ConsumableEntry Name="Slot2"><w:Type>Toner</w:Type><w:Color>PhotoCyan</w:Color><w:Level>-1</w:Level>
        </w:ConsumableEntry><w:ConsumableEntry Name="Waste"><w:Type>WasteToner</w:Type><w:Level>30</w:Level>
        </w:ConsumableEntry></w:Consumables>
        <w:InputBins><w:InputBinEntry Name="LargeCapacity"><w:FeedDirection>LongEdgeFirst</w:FeedDirection>
        <w:MediaSize>iso_a4_210x297mm</w:MediaSize><w:Capacity>500</w:Capacity><w:Level>70</w:Level></w:InputBinEntry>
        </w:InputBins><w:Finishings><w:DuplexerInstalled>1</w:DuplexerInstalled>
        <w:StaplerInstalled>true</w:StaplerInstalled></w:Finishings>
        <w:OutputBins><w:OutputBinEntry Name="Top"/></w:OutputBins>""",
    "PrinterStatus": """<w:PrinterState>Idle</w:PrinterState>
        <w:PrinterStateReasons><w:PrinterStateReason>MediaLow</w:PrinterStateReason></w:PrinterStateReasons>
        <w:QueuedJobCount>2</w:QueuedJobCount>
        <w:ActiveCondition><w:DeviceCondition Id="1"><w:Name>DoorOpen</w:Name><w:Component>
        <w:Group>CoverDoor</w:Group><w:Name>Front</w:Name></w:Component><w:Severity>Critical</w:Severity>
        </w:DeviceCondition></w:ActiveCondition>
        <w:ConditionHistory><w:ConditionHistoryEntry Id="2"><w:Name>Jam</w:Name><w:Severity>Critical</w:Severity>
        </w:ConditionHistoryEntry></w:ConditionHistory>""",
    "PrinterCapabilities": """<w:JobValues><w:DocumentProcessing><w:MediaSizeName>
        <w:AllowedValue>iso_a4_210x297mm</w:AllowedValue></w:MediaSizeName><w:Resolution><w:AllowedValue>
        <w:Width>600</w:Width><w:Height>1200</w:Height></w:AllowedValue></w:Resolution></w:DocumentProcessing>
        </w:JobValues><w:DocumentValues><w:DocumentDescription><w:Format><w:AllowedValue>image/jpeg</w:AllowedValue>
        </w:Format></w:DocumentDescription></w:DocumentValues>""",
    "ScannerDescription": "<w:ScannerName>Office scanner</w:ScannerName>",
    "ScannerConfiguration": """<w:DeviceSettings><w:FormatsSupported><w:FormatValue>jfif</w:FormatValue>
        </w:FormatsSupported></w:DeviceSettings><w:Platen><w:PlatenResolutions><w:Widths><w:Width>300</w:Width>
        <w:Width>600</w:Width></w:Widths><w:Heights><w:Height>96</w:Height><w:Height>300</w:Height>
        <w:Height>600</w:Height></w:Heights></w:PlatenResolutions><w:PlatenColor><w:ColorEntry>RGB24</w:ColorEntry>
        </w:PlatenColor></w:Platen><w:ADF><w:ADFSupportsDuplex>true</w:ADFSupportsDuplex></w:ADF>""",
    "ScannerStatus": "<w:ScannerState>Idle</w:ScannerState>",
}


def soap(body, relates=""):
    return (f'<s:Envelope xmlns:s="{wsd.SOAP}" xmlns:a="{wsd.ADDRESSING}" xmlns:d="{wsd.DISCOVERY}" '
            f'xmlns:p="{wsd.PRINT}" xmlns:v="{DEVPROF}"><s:Header><a:RelatesTo>{relates}</a:RelatesTo></s:Header>'
            f'<s:Body>{body}</s:Body></s:Envelope>').encode()


class SimulatedPrinter(asyncio.DatagramProtocol):
    def __init__(self, announce_url=True, single=False, broken=False):
        self.announce_url, self.single, self.broken = announce_url, single, broken
        self.requests, self.messages = [], []

    async def __aenter__(self):
        loop = asyncio.get_running_loop()
        self.udp, _ = await loop.create_datagram_endpoint(lambda: self, (IP, 0))
        self.port = self.udp.get_extra_info("sockname")[1]
        self.server = await asyncio.start_server(self.serve, IP, 0)
        self.http = f"http://{IP}:{self.server.sockets[0].getsockname()[1]}"
        return self

    async def __aexit__(self, *args):
        self.udp.close()
        self.server.close()
        await self.server.wait_closed()

    def datagram_received(self, data, address):
        text = data.decode()
        message = re.search("MessageID>(.*?)<", text)[1]
        kind = "Resolve" if "<d:Resolve>" in text else "Probe"
        self.messages.append(kind)
        urls = ""
        if self.announce_url or kind == "Resolve":
            urls = f"<d:XAddrs>http://192.0.2.99:80/other {self.http}/device</d:XAddrs>"
        self.udp.sendto(soap(
            f"<d:{kind}Matches><d:{kind}Match><a:EndpointReference><a:Address>{UUID}</a:Address></a:EndpointReference>"
            f"<d:Types>v:Device p:PrintDeviceType</d:Types>{urls}</d:{kind}Match></d:{kind}Matches>", message), address)

    def answer(self, path, body):
        if path == "/device":
            return (
                "<v:FriendlyName>Friendly</v:FriendlyName><v:FirmwareVersion>1.2</v:FirmwareVersion>"
                "<v:SerialNumber>ABC1</v:SerialNumber><v:Manufacturer>Contoso Ltd</v:Manufacturer>"
                "<v:ModelName>Office</v:ModelName>"
                f"<v:Hosted><a:EndpointReference><a:Address>{self.http}/print</a:Address></a:EndpointReference>"
                "<v:Types>p:PrinterServiceType</v:Types></v:Hosted>"
                f"<v:Hosted><a:EndpointReference><a:Address>{self.http}/scan</a:Address></a:EndpointReference>"
                "<v:Types>x:ScannerServiceType</v:Types></v:Hosted>")
        names = re.findall(r"Name>w\w+:(\w+)<", body)
        if self.single and len(names) > 1:
            return "<s:Fault/>"
        ns = wsd.PRINT if path == "/print" else wsd.SCAN
        return "".join(f'<w:ElementData xmlns:w="{ns}" Name="w:{n}" Valid="true"><w:{n}>{ELEMENTS[n]}</w:{n}>'
                       "</w:ElementData>" for n in names)

    async def serve(self, reader, writer):
        header = (await reader.readuntil(b"\r\n\r\n")).decode()
        body = (await reader.readexactly(int(re.search(r"Content-Length: (\d+)", header)[1]))).decode()
        path = header.split()[1]
        self.requests.append(path)
        reply = b"<broken" if self.broken else soap(self.answer(path, body))
        writer.write(b"HTTP/1.1 200 OK\r\nContent-Type: application/soap+xml\r\nContent-Length: "
                     + str(len(reply)).encode() + b"\r\n\r\n" + reply)
        await writer.drain()
        writer.close()


class WsdTests(unittest.IsolatedAsyncioTestCase):
    async def inspect(self, printer):
        query = wsd.query
        with patch.object(mib, "probe", AsyncMock(return_value=None)), \
                patch.object(ipp, "query", AsyncMock(return_value=({}, False))), \
                patch.object(ipp, "web_protocols", AsyncMock(return_value=())), \
                patch.object(wsd, "query", lambda ip, endpoint: query(ip, endpoint, printer.port)):
            return await discovery.inspect(IP, "public", 1, None)

    async def test_printer_that_only_supports_wsd(self):
        async with SimulatedPrinter() as printer:
            p = await self.inspect(printer)
        self.assertEqual((p.name, p.brand, p.model), ("Office printer", "Contoso", "Office 500"))
        self.assertEqual((p.location, p.serial, p.firmware), ("First floor", "ABC1", "1.2"))
        self.assertEqual((p.sources, p.state, p.status, p.jobs), (["WSD"], "Gereed", "Storing", 2))
        # A jam in the history has been solved. The name of a component is not a condition.
        self.assertEqual(p.alerts, [(2, "Klep open"), (1, "Papier bijna op")])
        self.assertEqual([(s.label, s.color, s.reading) for s in p.supplies],
                         [("TK-1", "Zwart", "40%"), ("Slot2", "Cyaan", "Onbekend"), ("Waste", "", "Onbekend")])
        shown = {k: v for k, v in p.properties(Language("en")).items() if v}
        self.assertEqual(shown | {
            "Paper trays": "Large Capacity · iso_a4_210x297mm · 70% · max. 500 sheets", "Colour printing": "Yes",
            "Two-sided printing": "Yes", "Pages/min": "30", "Colour pages/min": "25", "Memory": "512 MB",
            "Finishing": "staple", "Output trays": "Top", "Resolutions": "600 × 1200 dpi", "Queued jobs": "2",
            "Paper sizes": "iso_a4_210x297mm", "Document formats": "image/jpeg", "Printer languages": "PCL,PS",
            "Scanner": "Office scanner", "Scanner version": "WS-Scan", "Scanner status": "Ready",
            "Scanner inputs": "Platen, Adf, AdfDuplex", "Scan resolutions": "300 × 300 dpi, 600 × 600 dpi",
            "Scan colours": "RGB24", "Scan formats": "jfif",
        }, shown)

    async def test_resolve_and_single_element_requests(self):
        async with SimulatedPrinter(announce_url=False, single=True) as printer:
            p = await self.inspect(printer)
            self.assertEqual(printer.messages, ["Probe", "Resolve"])
            self.assertEqual(printer.requests.count("/print"), 5)
        self.assertEqual((p.name, p.jobs, p.extra["Scankleuren"]), ("Office printer", 2, "RGB24"))

    async def test_unusable_replies_still_show_the_printer(self):
        async with SimulatedPrinter(broken=True) as printer:
            p = await self.inspect(printer)
        self.assertEqual((p.name, p.sources, p.state), (IP, ["WSD"], "Onbekend"))

    async def test_malformed_service_address(self):
        async with SimulatedPrinter() as printer:
            for address in ("http://[", "http://127.0.0.1:x/", "HTTPS://[::", "http:"):
                with self.subTest(address), patch.object(printer, "http", address):
                    metadata = soap(printer.answer("/device", ""))
                    root, _ = wsd.xml(metadata)
                    device = wsd.Device()
                    with patch.object(wsd, "post", AsyncMock(return_value=root)) as post:
                        await wsd.read(IP, wsd.Endpoint(UUID, ["http://127.0.0.1:80/device"]), device)
                    self.assertEqual(post.await_count, 1)
                    self.assertIsNotNone(device.metadata)

    async def test_no_wsd_printer(self):
        self.assertIsNone(await wsd.query(IP, port=9))

    def test_only_urls_of_the_device_itself(self):
        ip = "192.0.2.5"
        self.assertEqual(wsd.own_url(ip, "http://192.0.2.5:5357/a?b=1"), "http://192.0.2.5:5357/a?b=1")
        self.assertEqual(wsd.own_url(ip, "https://192.0.2.5"), "https://192.0.2.5:443/")
        for url in ("http://192.0.2.6/", "http://printer.example.com/", "file:///etc/passwd", "ftp://192.0.2.5/",
                    "http://192.0.2.5@192.0.2.6/", "http://user@192.0.2.5/", "http://192.0.2.5:99999/",
                    "http://192.0.2.5/a b", "http://[::1]/", "http://[", ""):
            self.assertEqual(wsd.own_url(ip, url), "", url)

    def test_precise_readings_are_kept(self):
        body = f'<r xmlns:w="{wsd.PRINT}">{ELEMENTS["PrinterConfiguration"]}</r>'.encode()
        config, _ = wsd.xml(body)
        p = Printer("192.0.2.5", brand="Known", serial="1", duplex=False, extra={"Geheugen": "1 MB"},
                    supplies=[Supply("K", "Toner", "Zwart", 43)])
        wsd.merge(p, wsd.Device(None, {"PrinterConfiguration": config}))
        self.assertEqual((p.supplies[0].reading, p.duplex, p.extra["Geheugen"]), ("43%", False, "1 MB"))
        self.assertEqual((p.brand, p.serial), ("Known", "1"))

    def test_uptime(self):
        self.assertEqual([uptime(n) for n in (59, 3660, 90061, 1798017124, 0, None, True)],
                         ["00:00", "01:01", "1 d 01:01", "", "", "", ""])


if __name__ == "__main__":
    unittest.main()
