"""Installing printers. Fake commands make sure that no test changes the system."""
import contextlib
import os
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import MagicMock, patch

from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication, QStyleFactory, QWidget

from printerpenguin import installer, queues
from printerpenguin.__main__ import application
from printerpenguin.i18n import Language
from printerpenguin.model import Printer
from printerpenguin.window import Window

DRIVERS = """drv:///sample.drv/generic.ppd Generic PostScript Printer
kyocera/M5526cdn.ppd Kyocera ECOSYS M5526cdn KPDL
kyocera/M5526cdw.ppd Kyocera ECOSYS M5526cdw KPDL
kyocera/M6630.ppd Kyocera ECOSYS M6630cidn KPDL
other/M5526.ppd Other M5526
raw Raw Queue
everywhere IPP Everywhere
"""


def ipp_printer(**values):
    return Printer("192.0.2.8", "Office / 1st floor", "ECOSYS M5526cdw", "Kyocera", "Room 1",
                   print_uri="ipp://192.0.2.8:631/ipp/print", **values)


class QueueTests(unittest.TestCase):
    def test_names(self):
        self.assertEqual(queues.queue_name("Office / 1st floor"), "Office-1st-floor")
        self.assertEqual(queues.queue_name("-x; rm"), "x-rm")
        self.assertEqual(queues.queue_name("Ü"), "Printer")
        self.assertEqual(queues.queue_name("Label", ["label", "Label-2"]), "Label-3")
        for name in ("", "-p", "a b", "a/b", "a#b", "a\nb", "x" * 128, "é"):
            self.assertFalse(queues.valid_name(name), name)

    def test_existing_queues(self):
        found = queues.parse_queues("device for A: ipp://192.0.2.8/ipp\ndevice for B: socket://192.0.2.9:9100\n"
                                    "device for C: dnssd://Office._ipp._tcp.local/\nother\n")
        self.assertEqual(list(found), ["A", "B", "C"])
        self.assertEqual(queues.queues_for(ipp_printer(), found), ["A"])

    def test_protocol(self):
        for uri, expected in (("socket://192.0.2.8", "RAW · 192.0.2.8:9100"), ("socket://192.0.2.8:9101", "RAW · 192.0.2.8:9101"),
                              ("ipp://192.0.2.8/ipp/print", "IPP · 192.0.2.8:631"),
                              ("ipps://192.0.2.8:443/ipp", "IPPS (TLS) · 192.0.2.8:443"), ("lpd://host/queue", "LPD · host:515"),
                              ("dnssd://Office._ipps._tcp.local/?uuid=1", "IPPS (TLS) · Bonjour"),
                              ("dnssd://Office._ipp._tcp.local/", "IPP · Bonjour"), ("smb://me:secret@server/x", "SMB · server"),
                              ("usb://DYMO/LabelWriter?serial=1", "USB"), ("wsd:", "WSD"), ("", ""), ("ipp://[", "")):
            self.assertEqual(queues.protocol(uri), expected, uri)

    def test_queue_uri(self):
        output = "device for Office: ipp://192.0.2.8/ipp\ndevice for Label: socket://192.0.2.9\n"
        with patch.object(sys, "platform", "linux"), \
                patch.object(queues.subprocess, "check_output", return_value=output) as run:
            self.assertEqual(queues.queue_uri("Label"), "socket://192.0.2.9")
            self.assertEqual(queues.queue_uri("Office/draft"), "ipp://192.0.2.8/ipp")
            self.assertEqual(queues.queue_uri("Other"), "")
            run.side_effect = FileNotFoundError
            self.assertEqual(queues.queue_uri("Label"), "")

    def test_windows_queue_uri(self):
        root = "SYSTEM\\CurrentControlSet\\Control\\Print\\"
        ports = root + "Monitors\\Standard TCP/IP Port\\Ports\\"
        keys = {root + "Printers\\" + name: {"Port": port} for name, port in (
            ("Raw", "P1"), ("Lpr", "P2"), ("Usb", "USB001"), ("Wsd", "WSD-1"), ("Web", "http://192.0.2.8:631/ipp"), ("File", "FILE:"))}
        keys[ports + "P1"] = {"HostName": "", "IPAddress": "192.0.2.8", "PortNumber": 9100, "Protocol": 1}
        keys[ports + "P2"] = {"HostName": "192.0.2.9", "PortNumber": 515, "Protocol": 2}
        reg = MagicMock()

        def open_key(_, path):
            if path not in keys:
                raise FileNotFoundError(path)
            return contextlib.nullcontext(keys[path])

        def query(key, name):
            if name not in key:
                raise FileNotFoundError(name)
            return key[name], 1
        reg.OpenKey, reg.QueryValueEx = open_key, query
        with patch.object(sys, "platform", "win32"), patch.dict(sys.modules, {"winreg": reg}):
            for name, uri in (("Raw", "socket://192.0.2.8:9100"), ("Lpr", "lpd://192.0.2.9"), ("Usb", "usb:"), ("Wsd", "wsd:"),
                              ("Web", "ipp://192.0.2.8:631/ipp"), ("File", ""), ("Gone", ""),
                              ("\\\\server\\office", "smb://server/office")):
                self.assertEqual(queues.queue_uri(name), uri, name)

    def test_drivers(self):
        self.assertEqual([d.model for d in queues.matching_drivers(ipp_printer(), DRIVERS)],
                         ["kyocera/M5526cdw.ppd", "kyocera/M5526cdn.ppd"])
        self.assertEqual(queues.matching_drivers(Printer("192.0.2.5", brand="TSC", model="ATP-600Pro"), DRIVERS), [])
        self.assertEqual(queues.matching_drivers(Printer("192.0.2.5"), DRIVERS), [])

    def test_command(self):
        self.assertEqual(queues.install_command(ipp_printer(), "Office", queues.DRIVERLESS, location="Room 1"), [
            "-p", "Office", "-E", "-v", "ipp://192.0.2.8:631/ipp/print", "-m", "everywhere",
            "-D", "Kyocera ECOSYS M5526cdw", "-L", "Room 1"])
        label = Printer("192.0.2.5", "Label")
        self.assertEqual(queues.install_command(label, "L", ppd="/x.ppd")[3:7],
                         ["-v", "socket://192.0.2.5:9100", "-P", "/x.ppd"])
        for arguments in (("-bad", "raw"), ("L", ""), ("L", queues.DRIVERLESS), ("L", "-x"), ("L", "", "x.ppd"),
                          ("L", "raw", "/x.ppd")):
            with self.assertRaises(ValueError):
                queues.install_command(label, *arguments)

    def test_only_the_address_of_the_printer(self):
        for uri in ("ipp://192.0.2.9:631/ipp", "http://192.0.2.8:631/ipp", "ipp://192.0.2.8:631/ipp?x=1",
                    "ipp://user@192.0.2.8:631/ipp", "ipp://192.0.2.8:631/a b", ""):
            self.assertEqual(queues.device_uri(Printer("192.0.2.8", print_uri=uri)), "socket://192.0.2.8:9100")


class WindowsTests(unittest.TestCase):
    def test_native_wizard(self):
        QApplication.instance() or application()
        temp = self.enterContext(tempfile.TemporaryDirectory())
        window = Window(demo=[], preferences=QSettings(temp + "/prefs.ini", QSettings.Format.IniFormat))
        self.addCleanup(window.close)
        window.demo = False
        with patch.object(Window, "current", ipp_printer()), patch.object(sys, "platform", "win32"), \
                patch("printerpenguin.window.QProcess.startDetached", return_value=(True, 1)) as start:
            window.install_printer()
        start.assert_called_once_with("rundll32.exe", ["printui.dll,PrintUIEntry", "/il"])
        self.assertEqual(QApplication.clipboard().text(), "192.0.2.8")
        window.demo = True


@unittest.skipIf(sys.platform == "win32", "CUPS is not used on Windows")
class DialogTests(unittest.TestCase):
    def setUp(self):
        self.app = QApplication.instance() or application()
        self.temp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.log = self.temp / "log"
        self.command("lpstat", 'echo "device for Old: socket://192.0.2.8"')
        (self.temp / "drivers").write_text(DRIVERS)
        self.command("lpinfo", f'cat "{self.temp}/drivers"')
        self.command("lpoptions", f'echo "lpoptions $*" >> "{self.log}"')
        self.command("pkexec", 'exec "$@"')
        self.lpadmin(0)
        self.enterContext(patch.object(queues, "tool", self.tool))
        self.enterContext(patch.object(installer.socket, "create_connection"))
        self.parent = QWidget()
        self.parent.lang = Language("en")
        self.addCleanup(self.parent.deleteLater)

    def command(self, name, script):
        path = self.temp / name
        path.write_text("#!/bin/sh\n" + script + "\n")
        path.chmod(0o755)

    def lpadmin(self, code, error=""):
        self.command("lpadmin", f'printf "%s|" "$@" >> "{self.log}"\necho >> "{self.log}"\necho "{error}" >&2\nexit {code}')

    def tool(self, name):
        path = self.temp / name
        return str(path) if path.exists() else None

    def wait(self, condition):
        end = time.monotonic() + 8
        while not condition() and time.monotonic() < end:
            self.app.processEvents()
            time.sleep(0.005)
        self.assertTrue(condition())

    def open(self, p):
        dialog = installer.InstallPrinter(self.parent, p)
        self.addCleanup(dialog.reject)
        dialog.show()
        self.wait(lambda: not dialog.busy)
        return dialog

    def test_driverless_and_default(self):
        dialog = self.open(ipp_printer())
        self.assertEqual(dialog.name.text(), "Office-1st-floor")
        self.assertEqual(dialog.driver.currentData(), "everywhere")
        self.assertIn("already installed as Old", dialog.note.text())
        dialog.default.setChecked(True)
        dialog.install.click()
        self.wait(lambda: not dialog.isVisible())
        self.assertEqual(dialog.installed, "Office-1st-floor")
        self.assertEqual(self.log.read_text().splitlines(), [
            "-p|Office-1st-floor|-E|-v|ipp://192.0.2.8:631/ipp/print|-m|everywhere|-D|Kyocera ECOSYS M5526cdw|"
            "-L|Room 1|", "lpoptions -d Office-1st-floor"])

    def test_choice_needed_without_driver(self):
        dialog = self.open(Printer("192.0.2.5", "Label", "ATP-600Pro", "TSC"))
        self.assertFalse(dialog.install.isEnabled())
        self.assertIn("No suitable driver", dialog.note.text())
        with patch.object(installer.QFileDialog, "getOpenFileName", return_value=("/tmp/label.ppd", "")):
            index = dialog.driver.findData(installer.CHOOSE_PPD)
            dialog.driver.setCurrentIndex(index)
            self.assertFalse(dialog.install.isEnabled())
            dialog.driver_chosen(index)
        self.assertTrue(dialog.install.isEnabled())
        dialog.install.click()
        self.wait(lambda: not dialog.isVisible())
        self.assertIn("|-P|/tmp/label.ppd|", self.log.read_text())

    def test_driver_names_are_readable(self):
        # The size must not depend on the style or on the list being empty when the dialog opens.
        original = self.app.style().objectName()
        self.addCleanup(self.app.setStyle, original)
        long_name = "Kyocera ECOSYS M5526cdw " + "with a very long description " * 3
        for style in QStyleFactory.keys():
            for extra in ("", f"\nlong.ppd {long_name}"):
                with self.subTest(style=style, long=bool(extra)):
                    self.app.setStyle(style)
                    (self.temp / "drivers").write_text(DRIVERS + extra)
                    dialog = self.open(ipp_printer())
                    combo = dialog.driver
                    texts = [combo.itemText(i) for i in range(combo.count())]
                    self.assertEqual(long_name.strip() in texts, bool(extra))
                    widest = max(map(combo.fontMetrics().horizontalAdvance, texts))
                    self.assertEqual(combo.width(), dialog.name.width())
                    combo.showPopup()
                    self.app.processEvents()
                    self.assertGreaterEqual(combo.view().viewport().width(), widest)
                    combo.hidePopup()
                    dialog.reject()

    def test_existing_or_invalid_name(self):
        dialog = self.open(ipp_printer())
        for name in ("old", "a b", ""):
            dialog.name.setText(name)
            self.assertFalse(dialog.install.isEnabled())
            self.assertTrue(dialog.message.text())
        dialog.name.setText("New")
        self.assertTrue(dialog.install.isEnabled())

    def test_errors_keep_the_dialog_open(self):
        dialog = self.open(ipp_printer())
        for code, text in ((126, "Permission was not granted"), (1, "Installation failed.\nBad driver")):
            self.lpadmin(code, "Bad driver")
            dialog.install.click()
            self.wait(lambda: not dialog.busy)
            self.assertIn(text, dialog.message.text())
            self.assertTrue(dialog.isVisible() and dialog.install.isEnabled())
            self.assertEqual(dialog.installed, "")
        os.remove(self.temp / "pkexec")
        dialog.install.click()
        self.wait(lambda: not dialog.busy)
        self.assertIn("pkexec was not found", dialog.message.text())

    def test_unreachable_printer(self):
        dialog = self.open(ipp_printer())
        with patch.object(installer.socket, "create_connection", side_effect=OSError):
            dialog.install.click()
            self.wait(lambda: not dialog.busy)
        self.assertIn("port 631", dialog.message.text())
        self.assertFalse(self.log.exists())


if __name__ == "__main__":
    unittest.main()
