"""Protocol fixtures for models that are unavailable during development."""
import asyncio
import struct
import unittest
from unittest.mock import AsyncMock, Mock, patch

from printerpenguin import bonjour, ipp, multifunction as mfp, printjob, snmp, vendors
from printerpenguin.model import Printer


def success(*fields):
    return struct.pack(">BBHI", 1, 1, 0, 1) + b"\x04" + b"".join(ipp.field(*f) for f in fields) + b"\x03"


class DeviceTests(unittest.IsolatedAsyncioTestCase):
    async def test_optional_private_objects(self):
        for brand, suffix, name, value, expected in (
                ("HP", "11.2.3.9.4.2.1.4.1.2.7.0", "Kleurafdrukken", 13, "13"),
                ("Brother", "2435.2.3.9.4.2.1.5.5.17.0", "firmware", b"B2", "B2"),
                ("Canon", "1602.1.11.1.3.1.4.501", "Scans", 0, "0"),
                ("Epson", "1248.1.2.2.1.1.1.5.1", "serial", b"AAA", "AAA"),
                ("Konica Minolta", "18334.1.1.1.5.7.2.2.1.5.2.1", "Kopieën kleur", 2, "2"),
                ("Kyocera", "1347.43.10.1.1.12.1.1", "counter", 1030, "1.030 afdrukken"),
                ("Ricoh", "367.3.2.1.2.19.2.0", "counter", 56, "56 afdrukken"),
                ("Samsung", "236.11.5.11.55.5.1.2.0", "firmware", b"A1", "A1"),
                ("Xerox", "253.8.53.3.2.1.3.9", "serial", b"7A", "7A"),
                ("Zebra", "10642.1.1.0", "model", b"Z1", "Z1")):
            with self.subTest(brand=brand):
                key = snmp.oid("1.3.6.1.4.1." + suffix)
                self.assertEqual(vendors.vendor_for(key, "Printer"), brand)
                p = Printer("192.0.2.1")
                client = AsyncMock()
                client.query.return_value = {key: (key, value)}
                await vendors.extras(client, p, brand, 9)
                self.assertIn(key, client.query.call_args.args[0])
                self.assertFalse(client.query.call_args.kwargs["next_entry"])
                self.assertEqual(getattr(p, name, p.extra.get(name)), expected)
        self.assertEqual(vendors.vendor_for(None, "Hewlett-Packard LaserJet"), "HP")
        self.assertFalse(vendors.vendor_for(None, "Unknown"))

    async def test_lexmark_index_mapping(self):
        client = AsyncMock()
        client.columns.return_value = {(9,): {3: 4, 4: b"Skip"}, (1,): {3: 9, 4: b"MX", 5: b"serial"}}
        p = Printer("192.0.2.3")
        await vendors.extras(client, p, "Lexmark", 9)
        self.assertEqual((p.model, p.serial), ("MX", "serial"))

    def test_supply_tray_and_job_values(self):
        body = success(
            (0x30, "printer-supply", "type=ink;level=25;unit:percent;colorantname=black;"),
            (0x30, "", "type=wasteInk;class=receptacleThatIsFilled;level=32;maxcapacity=40;"),
            (0x35, "printer-supply-description", b"\0\2en\0\5Black"),
            (0x30, "printer-input-tray", "name=Main;unit=sheets;level=0;maxcapacity=250;medianame=A4;"),
            (0x21, "queued-job-count", bytes(4)), (0x22, "color-supported", b"\0"),
            (0x22, "printer-is-accepting-jobs", b"\1"), (0x44, "sides-supported", "two-sided-long-edge"),
            (0x32, "printer-resolution-supported", struct.pack(">IIB", 600, 1200, 3)),
            (0x41, "printer-firmware-string-version", "42A"), (0x21, "printer-impressions-completed", bytes(4)),
            (0x41, "printer-device-id", "MFG:Test;MDL:PX;SN:Z;CMD:PCL;"),
            (0x21, "marker-levels", struct.pack(">I", 24)), (0x41, "marker-names", "Black"))
        p = Printer("192.0.2.7")
        ipp.merge(p, ipp.parse_ipp(body))
        self.assertEqual([s.reading for s in p.supplies], ["25%", "80% vrij"])
        self.assertEqual(p.supplies[0].label, "Black")
        self.assertEqual(p.trays[0].reading(str), "A4 · 0 / 250 vellen")
        self.assertEqual((p.jobs, p.accepting, p.color_supported, p.duplex), (0, True, False, True))
        self.assertEqual((p.brand, p.model, p.firmware, p.serial), ("Test", "PX", "42A", "Z"))
        self.assertEqual(p.counter, "0 afdrukken")
        self.assertEqual(p.extra["Resoluties"], "600 × 1200 dpi")
        self.assertEqual(p.extra["Printertalen"], "PCL")

    async def test_path_version_and_print_formats(self):
        body = success((0x49, "document-format-supported", "image/jpeg"),
                       (0x44, "media-ready", "iso_a4_210x297mm"), (0x23, "operations-supported", b"\0\0\0\2"))
        with patch.object(ipp, "_get_attributes", side_effect=[ipp.MissingPath, b"\1\1\5\3", body]):
            attrs, secure = await ipp.query("192.0.2.3", secure=True)
        p = Printer("192.0.2.3")
        ipp.merge(p, attrs, secure)
        self.assertEqual(p.print_uri, "ipps://192.0.2.3:631/ipp/printer")
        self.assertEqual((p.ipp_version, p.print_format, p.a4), ((2, 0), "image/jpeg", True))
        for formats, ops, expected in ((["image/jpeg"], [2], ""), (["application/pdf"], [11], ""),
                                       (["image/jpeg", "application/pdf"], [2], "application/pdf")):
            p = Printer("192.0.2.3")
            ipp.merge(p, ipp.Attributes({"document-format-supported": formats, "operations-supported": ops},
                                        "/ipp", 631, (1, 1)))
            self.assertEqual(p.print_format, expected)

    async def test_small_attribute_requests(self):
        async def limited(ip, port, path, secure, language, attributes, version):
            if len(attributes) > 12:
                return b"\1\1\4\13"
            if "printer-name" in attributes:
                return success((0x42, "printer-name", "Office"))
            if "queued-job-count" in attributes:
                return success((0x21, "queued-job-count", bytes(4)))
            return b""
        with patch.object(ipp, "_get_attributes", limited):
            attrs, _ = await ipp.query("192.0.2.3")
        self.assertEqual(attrs, {"printer-name": ["Office"], "queued-job-count": [0]})

    def test_bonjour_txt(self):
        name = b"\x06Office\x05_ipps\x04_tcp\x05local\0"
        payload = b"".join(bytes([len(a)])+a for a in (b"Color=T", b"Duplex=F", b"usb_MFG=HP",
                                                        b"usb_MDL=Model", b"rp=ipp/demo"))
        srv = struct.pack(">HHH", 0, 0, 8631) + b"\0"
        data = struct.pack(">6H", 0, 0x8400, 0, 2, 0, 0)
        for tag, raw in ((16, payload), (33, srv)):
            data += name + struct.pack(">HHIH", tag, 1, 60, len(raw)) + raw
        self.assertEqual(bonjour.parse(data), bonjour.Hint("Office", "Model", "", "ipp/demo",
                                                        True, "HP", True, False, 8631))

    def test_wsd_type_and_correlation(self):
        message = "urn:uuid:abc"
        body = (f'<s:Envelope xmlns:s="{mfp.SOAP}" xmlns:a="{mfp.ADDRESSING}" xmlns:d="{mfp.DISCOVERY}" '
                f'xmlns:x="{mfp.PRINT}"><s:Header><a:RelatesTo>{message}</a:RelatesTo></s:Header>'
                '<s:Body><d:ProbeMatches><d:ProbeMatch><d:Types>x:PrintDeviceType</d:Types>'
                '</d:ProbeMatch></d:ProbeMatches></s:Body></s:Envelope>').encode()
        self.assertTrue(mfp.is_printer(body, message))
        self.assertFalse(mfp.is_printer(body, "other"))
        self.assertFalse(mfp.is_printer(body.replace(b"PrintDevice", b"ScanDevice"), message))
        self.assertFalse(mfp.is_printer(b"<!DOCTYPE html>" + body, message))
        self.assertFalse(mfp.is_printer(mfp.probe(message), message))

    def test_escl_without_overwriting_printer(self):
        p = Printer("192.0.2.3", serial="original")
        data = b"""<s:ScannerCapabilities xmlns:s="http://schemas.hp.com/imaging/escl/2011/05/03">
          <s:Version>2.6</s:Version><s:MakeAndModel>Office</s:MakeAndModel><s:SerialNumber>other</s:SerialNumber>
          <s:Platen><s:DiscreteResolution><s:XResolution>300</s:XResolution><s:YResolution>300</s:YResolution>
          </s:DiscreteResolution></s:Platen><s:Adf><s:AdfDuplexInputCaps/></s:Adf></s:ScannerCapabilities>"""
        self.assertTrue(mfp.capabilities(p, data))
        self.assertEqual((p.serial, p.model, p.sources), ("original", "Office", ["eSCL"]))
        self.assertEqual(p.extra["Scanresoluties"], "300 × 300 dpi")
        self.assertIn("AdfDuplex", p.extra["Scannertypen"])
        self.assertFalse(mfp.capabilities(p, b"<html/>"))

    async def test_only_one_explicit_job_no_redirect_or_retry(self):
        p = Printer("192.0.2.3", print_uri="ipp://192.0.2.3:631/ipp/print", print_format="image/jpeg", a4=True)
        for header, req_id, status in (("200 OK", 12, 0), ("200 OK", 12, 0x401),
                                       ("200 OK", 13, 0), ("302 Found", 12, 0)):
            reader = asyncio.StreamReader()
            reply = struct.pack(">BBHIB", 1, 1, status, req_id, 3)
            reader.feed_data(f"HTTP/1.1 {header}\r\nContent-Type: application/ipp\r\nContent-Length: 9\r\n\r\n".encode() + reply)
            reader.feed_eof()
            writer = Mock(drain=AsyncMock())
            with patch.object(asyncio, "open_connection", return_value=(reader, writer)) as connect, \
                    patch.object(printjob.secrets, "randbelow", return_value=11):
                job = printjob.submit(p, b"JPEG bytes", "Test", "nl")
                if req_id == 12 and header.startswith("200"):
                    self.assertEqual(await job, status)
                else:
                    with self.assertRaises(ValueError):
                        await job
                connect.assert_awaited_once_with(p.ip, 631, ssl=None)
                writer.write.assert_called_once()
                wire = writer.write.call_args.args[0].split(b"\r\n\r\n")[1]
                self.assertEqual(wire[:8], struct.pack(">BBHI", 1, 1, 2, 12))
                self.assertIn(b"image/jpeg", wire)
                self.assertIn(b"iso_a4_210x297mm", wire)
                self.assertTrue(wire.endswith(b"\3JPEG bytes"))

    async def test_print_guard(self):
        for ip, missing in (("192.0.2.5", False), ("192.0.2.3", True)):
            p = Printer(ip, missing=missing, print_uri="ipps://192.0.2.3:631/ipp", print_format="application/pdf")
            with patch.object(asyncio, "open_connection") as connect, self.assertRaises(ValueError):
                await printjob.submit(p, b"PDF", "Test", "nl")
            connect.assert_not_called()
