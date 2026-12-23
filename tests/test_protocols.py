import asyncio
import contextlib
import io
from ipaddress import IPv4Network
import struct
import sys
import types
import unittest
from unittest.mock import patch, AsyncMock

from printerpenguin import bonjour, discovery, ipp, mib, snmp, multifunction, wsd
from printerpenguin.i18n import Language
from printerpenguin.model import Printer, Supply


def packet(keys, version, community, ident, next_entry, data):
    pairs = []
    for key in keys:
        match = next((name for name in sorted(data) if name > key), None) if next_entry else key
        value = data.get(match)
        if value is None:
            raw = b"\x82\0"
        elif isinstance(value, bytes):
            raw = snmp.tlv(4, value)
        elif isinstance(value, tuple):
            raw = snmp.identifier(value)
        else:
            raw = snmp.integer(value)
        pairs.append(snmp.tlv(48, snmp.identifier(match or key) + raw))
    pdu = snmp.integer(ident) + snmp.integer(0)*2 + snmp.tlv(48, b"".join(pairs))
    return snmp.tlv(48, snmp.integer(version) + snmp.tlv(4, community) + snmp.tlv(0xa2, pdu))


class MibTests(unittest.IsolatedAsyncioTestCase):
    def test_long_form_lengths(self):
        for size in (0, 127, 128, 164, 255, 256, 511):
            data = bytes([65])*size
            prefix = snmp.tlv(4, data)
            self.assertEqual(bytes(snmp.Reader(prefix).read(4)[1]), data)
            with self.assertRaises(ValueError):
                snmp.Reader(prefix[:-1]).read(4)
        self.assertEqual(snmp.Reader(b"\x04\x81\x80"+bytes(128)).read(4)[1], bytes(128))

    def test_response_checks(self):
        key = mib.STATUS + (1, 13)
        raw = packet([key], 1, b"public", 115, False, {key: 4})
        self.assertEqual(snmp.response(raw, 1, b"public", 115, 1)[2], [(key, 4)])
        with self.assertRaises(ValueError):
            snmp.response(raw, 1, b"public", 116, 1)
        with self.assertRaises(ValueError):
            snmp.response(raw, 0, b"public", 115, 1)
        with self.assertRaises(ValueError):
            snmp.response(raw, 1, b"secret", 115, 1)
        for data in (b"", b"\x30\x80", b"\x30\x81", b"\x30\xff", raw[:-1]):
            with self.assertRaises(ValueError):
                snmp.response(data, 1, b"public", 115, 1)

    def test_levels(self):
        for level, maximum, unit, expected in (
                (0, 340, 7, "0%"), (70, 250, 7, "28%"), (85, -2, 19, "85%"),
                (-1, 100, 19, "Onbekend"), (-2, 100, 19, "Onbekend"),
                (-3, 100, 19, "Aanwezig"), (57, 0, 1, "57 eenheden")):
            s = Supply("Zwart", "Toner", "", level, maximum, unit)
            self.assertEqual(s.reading, expected)
        waste = list(mib.read_supplies({(2, 4): {4: 4, 5: 4, 7: 19, 9: 29}}, {}))[0]
        self.assertEqual(waste.reading, "29% vrij")
        self.assertEqual(waste.kind, "Afvaltoner")

    def test_two_error_octets(self):
        p = Printer("192.0.2.1")
        mib.read_errors(p, b"\x24\x82")
        self.assertEqual(p.status, "Storing")
        self.assertEqual(set(p.alerts), {(2, "Papier vastgelopen"), (1, "Toner of inkt bijna op"),
                                         (2, "Invoerlade ontbreekt"), (1, "Onderhoud achterstallig")})
        mib.read_errors(p, b"\x02")
        self.assertEqual(p.status, "Offline")

    async def test_full_mib_with_nonstandard_indexes(self):
        # Numeric OIDs independent of the production constants.
        base = "1.3.6.1.2.1."
        records = {
            "1.1.0": b"Network print server " * 10, "1.5.0": b"office.local",
            "1.2.0": snmp.oid("1.3.6.1.4.1.2435.123"),
            "47.1.1.1.1.5.8": 3, "47.1.1.1.1.9.8": b"1.0.2",
            "43.16.5.1.2.7.1": b"Open cover",
            "1.6.0": b"Etage 1", "25.3.2.1.3.7": b"Brother Model X",
            "25.3.5.1.1.7": 4, "25.3.5.1.2.7": b"\x20",
            "43.5.1.1.16.7": b"Balie", "43.5.1.1.17.7": b"SN12345",
            "43.8.2.1.8.7.12": 8, "43.8.2.1.9.7.12": 500, "43.8.2.1.10.7.12": 115,
            "43.8.2.1.12.7.12": b"A4", "43.8.2.1.13.7.12": b"Cassette",
            "43.10.2.1.3.7.2": 7, "43.10.2.1.4.7.2": 10402,
            "43.11.1.1.3.7.4": 9, "43.11.1.1.4.7.4": 3, "43.11.1.1.5.7.4": 21,
            "43.11.1.1.6.7.4": b"Standard cartridge", "43.11.1.1.7.7.4": 7,
            "43.11.1.1.8.7.4": 500, "43.11.1.1.9.7.4": 45,
            "43.12.1.1.4.7.9": b"cyan", "43.18.1.1.2.7.93": 3,
            "43.18.1.1.7.7.93": 8, "43.18.1.1.8.7.93": b"Papier vastgelopen",
        }
        data = {snmp.oid(base+k): v for k, v in records.items()}
        replies = []

        async def send(sock, wire):
            msg = snmp.Reader(wire).group()
            version, community = msg.number(), bytes(msg.read(4)[1])
            tag, raw = msg.read()
            self.assertIn(tag, (0xa0, 0xa1))
            pdu = snmp.Reader(raw)
            ident = pdu.number()
            pdu.number()
            pdu.number()
            bindings = pdu.group()
            keys = []
            while bindings.pos < len(bindings.data):
                keys.append(bindings.group().key())
            replies.append(packet(keys, version, community, ident, tag == 0xa1, data))

        async def receive(*args):
            return replies.pop()

        loop = asyncio.get_running_loop()
        with patch.object(loop, "sock_sendall", send), patch.object(loop, "sock_recv", receive), \
                patch.object(snmp.socket, "socket"):
            for version in (0, 1):
                p = await mib.probe("192.0.2.1", "public", version)
                p.identify()
                self.assertEqual((p.name, p.brand, p.model), ("Balie", "Brother", "Model X"))
                self.assertEqual((p.state, p.status), ("Afdrukken", "Storing"))
                self.assertEqual(p.counter, "10.402 afdrukken")
                self.assertEqual(p.firmware, "1.0.2")
                self.assertEqual(p.extra["Bedieningspaneel"], "Open cover")
                self.assertEqual(p.properties(Language())["Papierladen"], "Cassette · A4 · 115 / 500 vellen")
                self.assertEqual((p.serial, p.location), ("SN12345", "Etage 1"))
                self.assertEqual(len(p.supplies), 1)
                self.assertEqual((p.inks[0].color, p.inks[0].reading), ("Cyaan", "9%"))
                self.assertIn((2, "Papier vastgelopen"), p.alerts)
                self.assertIn((1, "Toner of inkt bijna op"), p.alerts)
            data = {snmp.oid(base + "43.10.2.1.3.8.1"): 8, snmp.oid(base + "43.10.2.1.4.8.1"): 243}
            p = await mib.probe("192.0.2.1", "public", 1)
            self.assertEqual(p.counter, "243 vellen")
            data = {snmp.oid(base + "25.3.2.1.2.8"): snmp.oid(base + "25.3.1.5")}
            self.assertIsNotNone(await mib.probe("192.0.2.1", "public", 1))
            data = {snmp.oid(base + "1.1.0"): b"Not a printer"}
            self.assertIsNone(await mib.probe("192.0.2.1", "public", 1))


class NetworkTests(unittest.IsolatedAsyncioTestCase):
    def test_boundaries(self):
        net = discovery.Network("eth0", "192.168.3.6", IPv4Network("192.168.0.0/16"))
        self.assertEqual(str(net.scope()), "192.168.3.0/24")
        self.assertEqual(str(net.scope("192.168.10.1")), "192.168.10.1/32")
        self.assertEqual(str(net.scope("10.0.108.1")), "10.0.108.1/32")
        self.assertEqual(str(net.scope("172.20.4.0/22")), "172.20.4.0/22")
        self.assertEqual(str(net.scope(" 10.0.108.0/24, 192.168.3.20;10.0.108.0/24 ")),
                         "10.0.108.0/24, 192.168.3.20/32")
        self.assertIn("192.168.3.20", net.scope("10.0.108.0/24,192.168.3.20"))
        self.assertEqual(len(net.scope("10.0.108.0/24 10.0.108.0/25").hosts()), 254)
        self.assertFalse(net.scope("10.0.108.1, 10.0.108.2").is_range)
        for invalid in ("192.168.3.6", "192.168.0.0/16", "10.0.0.0/16", "169.254.1.1", "8.8.8.8",
                        "172.32.0.0/24", "0.0.0.0/0", "example.org", "10.0.108.0/24, 8.8.8.8",
                        "10.1.0.0/20, 10.2.0.0/24"):
            with self.assertRaises(ValueError):
                net.scope(invalid)

    def test_queue_hosts_from_cups(self):
        out = ("device for Kyocera: socket://10.0.108.1\n"
               "device for Label: socket://172.17.169.195:9100\n"
               "device for Office: ipps://printer.example.com:631/ipp/print\n"
               "device for Local: dnssd://Office%20Printer._ipp._tcp.local/\n"
               "device for PDF: cups-pdf:/\n")
        with patch.object(sys, "platform", "linux"), \
                patch.object(discovery.subprocess, "check_output", return_value=out):
            self.assertEqual(discovery.queue_hosts(),
                             {"10.0.108.1", "172.17.169.195", "printer.example.com"})
        with patch.object(sys, "platform", "linux"), \
                patch.object(discovery.subprocess, "check_output", side_effect=FileNotFoundError):
            self.assertEqual(discovery.queue_hosts(), set())

    def test_queue_hosts_from_windows_registry(self):
        ports = {"IP_10.0.108.1": {"HostName": "10.0.108.1"}, "Office": {"IPAddress": "printer.example.com"},
                 "Empty": {"HostName": ""}}
        reg = types.SimpleNamespace(HKEY_LOCAL_MACHINE="HKLM")

        class Key:
            def __init__(self, name):
                self.name = name

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

        def open_key(parent, name):
            if parent == "HKLM":
                return Key(None)
            return Key(name)

        def query_value(key, name):
            if name not in ports[key.name]:
                raise OSError
            return ports[key.name][name], 1
        reg.OpenKey = open_key
        reg.QueryInfoKey = lambda key: (len(ports), 0, 0)
        reg.EnumKey = lambda key, i: list(ports)[i]
        reg.QueryValueEx = query_value
        with patch.object(sys, "platform", "win32"), patch.dict(sys.modules, {"winreg": reg}):
            self.assertEqual(discovery.queue_hosts(), {"10.0.108.1", "printer.example.com"})

    async def test_known_printers_filtered(self):
        net = discovery.Network("eth0", "10.0.103.82", IPv4Network("10.0.103.0/24"))
        hosts = {"10.0.108.1", "10.0.103.5", "10.0.103.82", "8.8.8.8", "printer.example.com", "office.local"}
        loop = asyncio.get_running_loop()
        lookup = AsyncMock(return_value=[(2, 1, 6, "", ("172.20.1.9", 0))])
        with patch.object(discovery, "queue_hosts", return_value=hosts), \
                patch.object(loop, "getaddrinfo", lookup):
            found = await discovery.known_printers(net, net.scope())
        self.assertEqual(found, {"10.0.108.1", "172.20.1.9"})
        lookup.assert_awaited_once()

    def test_dns_compression_and_loops(self):
        query = bonjour.question("_ipp")
        name = b"\x06Office\xc0\x0c"
        data = query[:2]+b"\x84\x00\x00\x01\x00\x01"+query[8:]
        data += b"\xc0\x0c" + struct.pack(">HHIH", 12, 1, 120, len(name)) + name
        self.assertEqual(bonjour.parse(data).name, "Office")
        with self.assertRaises(ValueError):
            bonjour.dns_name(b"\xc0\x00", 0)

    def test_ipp_attributes(self):
        def attr(tag, key, val):
            return struct.pack(">BH", tag, len(key)) + key + struct.pack(">H", len(val)) + val

        data = b"\x01\x01\0\0\0\0\0\1\x04"
        data += attr(0x41, b"printer-make-and-model", b"HP OfficeJet")
        data += attr(0x23, b"printer-state", b"\0\0\0\3")
        data += attr(0x44, b"printer-state-reasons", b"media-low-warning")
        data += attr(0x21, b"marker-levels", b"\0\0\0\x36") + attr(0x21, b"", b"\xff"*3+b"\xfd")
        data += attr(0x44, b"marker-types", b"ink") + attr(0x44, b"", b"ink")
        data += attr(0x41, b"marker-colors", b"#FFFF00")
        self.assertEqual(ipp.parse_ipp(data), {})
        attrs = ipp.parse_ipp(data+b"\x03")
        p = Printer("192.0.2.8")
        ipp.merge(p, attrs, True)
        p.identify()
        self.assertEqual(p.brand, "HP")
        self.assertEqual((p.state, p.status), ("Gereed", "Waarschuwing"))
        self.assertEqual([s.reading for s in p.inks], ["54%", "Aanwezig"])
        self.assertEqual(p.inks[0].color, "Geel")
        self.assertEqual(p.sources, ["IPPS"])

    def test_ipp_requests_selected_language(self):
        uri = "ipp://192.0.2.8/ipp/print"
        self.assertIn(b"attributes-natural-language\x00\x02nl", ipp.ipp_request(uri))
        self.assertIn(b"attributes-natural-language\x00\x02en", ipp.ipp_request(uri, "en"))

    async def test_http_chunked(self):
        reader = asyncio.StreamReader()
        reader.feed_data(b"HTTP/1.1 200 OK\r\nContent-Type: application/ipp\r\n"
                         b"Transfer-Encoding: chunked\r\n\r\n3\r\nabc\r\n1\r\nd\r\n0\r\n\r\n")
        reader.feed_eof()
        self.assertEqual(await ipp.response_body(reader), b"abcd")

    async def test_ipp_after_unsolicited_continue(self):
        # The G600 sends the interim response even when Expect wasn't requested.
        body = (b"\x01\x01\0\0\0\0\0\1\x04\x23\x00\x0dprinter-state"
                b"\x00\x04\x00\x00\x00\x03\x03")
        reader = asyncio.StreamReader()
        reader.feed_data(b"HTTP/1.1 100 Continue\r\n\r\nHTTP/1.1 200 OK\r\n"
                         b"Transfer-Encoding: chunked\r\nConnection: Keep-Alive\r\n"
                         b"Content-Type: application/ipp\r\n\r\n"
                         + b"%x\r\n" % len(body) + body + b"\r\n0\r\n\r\n")
        self.assertEqual(ipp.parse_ipp(await ipp.response_body(reader)), {"printer-state": [3]})

    async def test_continue_does_not_bypass_final_response_checks(self):
        for status in (b"403 Forbidden", b"200 OK"):
            reader = asyncio.StreamReader()
            mime = b"application/ipp" if status.startswith(b"403") else b"text/html"
            reader.feed_data(b"HTTP/1.1 100 Continue\r\n\r\nHTTP/1.1 " + status +
                             b"\r\nContent-Type: " + mime + b"\r\nContent-Length: 3\r\n\r\nabc")
            reader.feed_eof()
            self.assertEqual(await ipp.response_body(reader), b"")

    def test_six_inks_and_maintenance_cartridge(self):
        attrs = {
            "printer-state": [3],
            "marker-names": ["Gray", "Black(BK)", "Red", "Cyan", "Magenta", "Yellow", "MC"],
            "marker-types": ["ink-cartridge"] * 6 + ["waste-ink"],
            "marker-colors": ["#808080", "#000000", "#D10716", "#00CFFF", "#F200FF", "#FFDA00", "#008080"],
            "marker-levels": [100, 92, 83, 74, 65, 56, 10],
        }
        p = Printer("192.0.2.9")
        ipp.merge(p, attrs)
        self.assertEqual(p.status, "Gereed")
        self.assertEqual([s.color for s in p.inks], ["Grijs", "Zwart", "Rood", "Cyaan", "Magenta", "Geel"])
        self.assertEqual([s.percent for s in p.inks], [100, 92, 83, 74, 65, 56])
        mc = p.supplies[-1]
        self.assertEqual((mc.kind, mc.label, mc.reading), ("Afvalinkt", "Onderhoudscartridge (MC)", "90% vrij"))
        en = Language("en")
        self.assertEqual((en.label(mc), mc.format_reading(en)), ("Maintenance cartridge (MC)", "90% free"))
        self.assertIn("Red 83%", en.ink_text(p))
        self.assertEqual(mc.reading, "90% vrij")
        # SNMPv1 reports the tanks in a different order with unknown levels.
        rows = {(1, i): {5: 5, 6: name, 9: -2} for i, name in enumerate(
            ("Gray", "Canon Red Ink Tank", "Black", "Cyan", "Magenta", "Yellow"))}
        rows[1, 6] = {4: 4, 5: 8, 6: "Maintenance Cartridge", 9: -2}
        p = Printer("192.0.2.9", supplies=list(mib.read_supplies(rows, {})))
        ipp.merge(p, attrs)
        self.assertEqual([s.percent for s in p.supplies], [100, 83, 92, 74, 65, 56, 90])
        self.assertEqual(p.supplies[-1].label, mc.label)

    def test_partial_ink_information(self):
        p = Printer("192.0.2.9")
        p.supplies = [Supply("K", "Inkt", "Zwart", 36), Supply("M", "Inkt", "Magenta", -2)]
        ipp.merge(p, {"marker-colors": ["#000000", "#FF00FF", "#FFFF00"],
                      "marker-levels": [35, 29, 0], "marker-types": ["ink"] * 3})
        self.assertEqual([s.reading for s in p.inks], ["36%", "29%", "0%"])

    async def test_scan_skips_own_address_and_uses_announcement(self):
        net = discovery.Network("eth0", "192.168.3.1", IPv4Network("192.168.3.0/30"))
        hints = {"192.168.3.2": bonjour.Hint("Office")}
        found, progress = [], []
        with patch.object(discovery, "known_printers", AsyncMock(return_value=set())), \
                patch.object(bonjour, "discover", AsyncMock(return_value=hints)), \
                patch.object(wsd, "discover", AsyncMock(return_value={})), \
                patch.object(mib, "probe", AsyncMock(return_value=None)), \
                patch.object(wsd, "query", AsyncMock(return_value=None)), \
                patch.object(ipp, "query", AsyncMock(return_value=({}, False))), \
                patch.object(ipp, "web_protocols", AsyncMock(return_value=())):
            await discovery.scan(net, net.lan, "public", 1, found.append, lambda *a: progress.append(a))
        self.assertEqual([p.name for p in found], ["Office"])
        self.assertFalse(found[0].url)
        self.assertEqual(progress, [(0, 1), (1, 1)])

    async def test_one_failing_device_does_not_stop_the_scan(self):
        net = discovery.Network("eth0", "10.0.103.1", IPv4Network("10.0.103.0/29"))
        bad = {"10.0.103.3"}
        found, progress = [], []

        async def inspect(ip, *args):
            if ip in bad:
                raise ValueError("unexpected reply")
            return Printer(ip)
        with patch.object(discovery, "known_printers", AsyncMock(return_value=set())), \
                patch.object(bonjour, "discover", AsyncMock(return_value={})), \
                patch.object(wsd, "discover", AsyncMock(return_value={})), \
                patch.object(discovery, "inspect", inspect), \
                contextlib.redirect_stderr(io.StringIO()) as log:
            await discovery.scan(net, net.scope(), "public", 1, found.append, lambda *a: progress.append(a))
            self.assertEqual([p.ip for p in found], ["10.0.103.2", "10.0.103.4", "10.0.103.5", "10.0.103.6"])
            self.assertEqual(progress[-1], (5, 5))
            self.assertIn("10.0.103.3", log.getvalue())
            # The same error everywhere is not the fault of one device.
            bad.update(f"10.0.103.{n}" for n in range(2, 7))
            with self.assertRaisesRegex(ValueError, "unexpected reply"):
                await discovery.scan(net, net.scope(), "public", 1, found.append, lambda *a: None)

    async def test_routed_scan_skips_multicast(self):
        net = discovery.Network("eth0", "10.0.103.82", IPv4Network("10.0.103.0/24"))
        scope = net.scope("10.0.108.0/30")
        with patch.object(discovery, "known_printers", AsyncMock(return_value=set())), \
                patch.object(bonjour, "discover", AsyncMock()) as mdns, \
                patch.object(wsd, "discover", AsyncMock()) as probe, \
                patch.object(mib, "probe", AsyncMock(return_value=None)), \
                patch.object(wsd, "query", AsyncMock(return_value=None)), \
                patch.object(ipp, "query", AsyncMock(return_value=({}, False))) as query:
            await discovery.scan(net, scope, "public", 1, lambda p: None, lambda *a: None)
        mdns.assert_not_called()
        probe.assert_not_called()
        self.assertEqual(sorted(c.args[0] for c in query.call_args_list), ["10.0.108.1", "10.0.108.2"])

    async def test_scan_adds_known_printers_to_ranges_only(self):
        net = discovery.Network("eth0", "10.0.103.1", IPv4Network("10.0.103.0/30"))
        progress = []
        with patch.object(discovery, "known_printers", AsyncMock(return_value={"10.0.108.1"})) as known, \
                patch.object(bonjour, "discover", AsyncMock(return_value={})), \
                patch.object(wsd, "discover", AsyncMock(return_value={})), \
                patch.object(mib, "probe", AsyncMock(return_value=None)), \
                patch.object(wsd, "query", AsyncMock(return_value=None)), \
                patch.object(ipp, "query", AsyncMock(return_value=({}, False))) as query:
            await discovery.scan(net, net.scope(), "public", 1, lambda p: None, lambda *a: progress.append(a))
            self.assertEqual(query.call_args_list[0].args[0], "10.0.108.1")
            self.assertEqual(progress[0], (0, 2))
            known.reset_mock()
            await discovery.scan(net, net.scope("10.0.103.2"), "public", 1, lambda p: None, lambda *a: None)
            known.assert_not_called()

    async def test_web_only_on_printers(self):
        with patch.object(multifunction, "scanner", AsyncMock()), \
                patch.object(mib, "probe", AsyncMock(return_value=None)), \
                patch.object(wsd, "query", AsyncMock(return_value=None)), \
                patch.object(ipp, "query", AsyncMock(return_value=({}, False))), \
                patch.object(ipp, "web_protocols", AsyncMock(return_value=("http",))) as web:
            self.assertIsNone(await discovery.inspect("192.0.2.7", "public", 1, None))
            web.assert_not_called()
            p = await discovery.inspect("192.0.2.7", "public", 1, bonjour.Hint("Office"))
            self.assertEqual(p.url, "http://192.0.2.7/")
            web.assert_awaited_once()

    async def test_web_preference(self):
        for enabled, expected in (((True, True), ("https", "http")), ((False, True), ("http",)),
                                  ((True, False), ("https",)), ((False, False), ())):
            with patch.object(ipp, "web_available", AsyncMock(side_effect=enabled)) as probe:
                self.assertEqual(await ipp.web_protocols("192.0.2.1"), expected)
                self.assertEqual([call.args[1] for call in probe.call_args_list], [443, 80])
