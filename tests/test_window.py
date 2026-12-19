import asyncio
import csv
from dataclasses import replace
import sys
from ipaddress import IPv4Network
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

from PySide6.QtCore import Qt, QPoint, QTimer
from PySide6.QtGui import QAction
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QDialogButtonBox, QLabel

from printerpenguin import discovery, __version__
from printerpenguin.__main__ import application
from printerpenguin.about import AboutDialog, WEBSITE
from printerpenguin.demo import examples
from printerpenguin.model import Supply
from printerpenguin.window import Window, export_csv
from printerpenguin.widgets import Meter, Settings


async def fake_scan(network, scope, community, version, found, progress, previous):
    progress(0, 7)
    for i, p in enumerate(examples()):
        p.missing = False
        found(p)
        progress(i+1, 7)


class WindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = application()

    def setUp(self):
        net = discovery.Network("test", "192.168.10.2", IPv4Network("192.168.10.0/24"))
        self.enterContext(patch.object(discovery, "interfaces", return_value=[net]))
        self.enterContext(patch.object(discovery, "scan", fake_scan))
        self.w = Window()
        self.w.show()
        self.addCleanup(self.w.close)
        self.wait_finished()
        self.assertEqual(len(self.w.printers), 7)

    def wait_finished(self):
        deadline = time.monotonic() + 3
        self.app.processEvents()
        while self.w.worker and time.monotonic() < deadline:
            time.sleep(0.01)
            self.app.processEvents()
        self.app.processEvents()
        self.assertIsNone(self.w.worker)
        self.assertFalse(self.w.progress.isVisible())

    def click(self, row, col):
        table = self.w.views[self.w.tabs.currentIndex()]
        pos = table.visualRect(table.model().index(row, col)).center()
        self.assertNotEqual(pos, QPoint())
        QTest.mouseClick(table.viewport(), Qt.MouseButton.LeftButton, pos=pos)

    def test_application_icon(self):
        icon = self.w.windowIcon()
        self.assertEqual(icon.cacheKey(), self.app.windowIcon().cacheKey())
        self.assertEqual({s.width() for s in icon.availableSizes()},
                         {16, 22, 24, 32, 48, 64, 128, 256, 512})
        for size in icon.availableSizes():
            image = icon.pixmap(size, 1.0).toImage()
            self.assertEqual(image.size(), size)
            self.assertTrue(image.hasAlphaChannel())

    def test_about_from_help_menu(self):
        action = next(a for a in self.w.findChildren(QAction) if a.text() == "Over PrinterPenguin")
        opened = []

        def close_dialog():
            dialog = self.app.activeModalWidget()
            opened.append(dialog)
            if isinstance(dialog, AboutDialog):
                buttons = dialog.findChild(QDialogButtonBox)
                ok = buttons.button(QDialogButtonBox.StandardButton.Ok) if buttons else None
                if ok:
                    ok.click()
                    return
            if dialog:
                dialog.close()

        QTimer.singleShot(0, close_dialog)
        action.trigger()
        dialog, = opened
        self.assertIsInstance(dialog, AboutDialog)
        self.assertEqual(dialog.result(), AboutDialog.DialogCode.Accepted)
        self.assertEqual(dialog.windowTitle(), "Over PrinterPenguin")
        self.assertEqual(dialog.mascot.pixmap().deviceIndependentSize().width(), 96)
        self.assertLess(dialog.mascot.x(), dialog.description.x())
        self.assertTrue(dialog.description.openExternalLinks())
        self.assertEqual(WEBSITE, "https://github.com/rene-timmermans/PrinterPenguin")
        html = dialog.description.text()
        blocks = [f"PrinterPenguin {__version__}", "Gemaakt door", "René Timmermans",
                  "met Codex (OpenAI)", "Licentie", "versie 3 of later", "Website",
                  f"href='{WEBSITE}'", "Gebouwd met Python", "Qt ", "PySide6"]
        positions = [html.index(block) for block in blocks]
        self.assertEqual(positions, sorted(positions))

    def test_links_and_selection(self):
        with patch("printerpenguin.window.QDesktopServices.openUrl", return_value=True) as launch:
            self.click(1, 1)
            launch.assert_not_called()
            self.assertEqual(self.w.current.name, "Balie")
            self.assertEqual(self.w.details.last.name, "Balie")
            self.click(1, 0)
            self.assertEqual(launch.call_args.args[0].toString(), "http://192.0.2.11/")
            self.click(0, 6)
            self.assertEqual(launch.call_args.args[0].toString(), "https://192.0.2.10/")
            self.w.details.visit.emit(self.w.current.ip, "http")
            self.assertEqual(launch.call_args.args[0].toString(), "http://192.0.2.10/")
            QTest.keyClick(self.w.views[0], Qt.Key.Key_Return)
            self.assertEqual(launch.call_args.args[0].toString(), "https://192.0.2.10/")
            self.assertEqual(launch.call_count, 4)

    def test_search_tabs_filters(self):
        w = self.w
        self.click(2, 1)
        w.search.setText("HP expeditie")
        self.assertEqual([v.topLevelItemCount() for v in w.views], [1, 1, 1])
        self.assertEqual(w.current.name, "Expeditie")
        w.tabs.setCurrentIndex(2)
        self.app.processEvents()
        self.assertTrue(w.search.isVisible())
        self.assertEqual(w.current.name, "Expeditie")
        w.search.clear()
        w.filter.setCurrentIndex(2)
        self.assertEqual(w.views[0].topLevelItemCount(), 1)
        w.search.setText("geen apparaat")
        self.assertIsNone(w.current)
        self.assertFalse(w.visit.isEnabled())
        w.search.clear()
        w.filter.setCurrentIndex(0)
        w.tabs.setCurrentIndex(1)
        self.assertEqual(w.views[1].topLevelItemCount(), 17)

    @unittest.skipUnless(sys.platform.startswith("linux"), "Linux browser fallback")
    def test_browser_fallback(self):
        with patch("printerpenguin.window.QDesktopServices.openUrl", return_value=False), \
                patch("printerpenguin.window.QProcess.startDetached", return_value=(True, 123)) as launch:
            self.w.open_current()
            launch.assert_called_once_with("xdg-open", ["https://192.0.2.10/"])

    def test_refresh_cancel_and_missing(self):
        async def hold(*args):
            await asyncio.sleep(10)

        async def no_response(*args):
            return

        self.click(1, 2)
        self.w.refresh.trigger()
        self.wait_finished()
        self.assertEqual(self.w.current.name, "Balie")
        with patch.object(discovery, "scan", hold):
            self.w.start()
            time.sleep(0.03)
            self.app.processEvents()
            self.w.cancel.trigger()
            self.wait_finished()
        self.assertFalse(self.w.current.missing)
        self.w.auto.trigger()
        with patch.object(discovery, "scan", no_response):
            self.w.start()
            self.wait_finished()
        self.assertTrue(self.w.timer.isActive())
        self.assertEqual(self.w.current.status, "Geen reactie")
        self.assertFalse(self.w.current.url)
        self.assertFalse(self.w.visit.isEnabled())

    def test_settings(self):
        dialog = Settings(self.w)
        dialog.scope.setText("10.0.0.0/8")
        dialog.validate()
        self.assertIn("192.168.10.0", dialog.error.text())
        dialog.scope.setText("192.168.10.3")
        dialog.validate()
        self.assertEqual(dialog.result(), 1)

    def test_six_ink_overview_and_waste_meter(self):
        p = self.w.current
        extra = [Supply("Gray", "Inkt", "Grijs", 100), Supply("Red", "Inkt", "Rood", 80),
                 Supply("MC", "Afvalinkt", "", 90, waste=True)]
        self.w.printers[p.ip] = replace(p, supplies=p.supplies + extra)
        self.w.render()
        self.app.processEvents()
        table = self.w.views[0]
        row = table.currentItem()
        self.assertEqual(len(row.data(5, Qt.ItemDataRole.UserRole)), 6)
        self.assertIn("Rood 80%", row.text(5))
        self.assertNotIn("90% vrij", row.text(5))
        self.assertGreaterEqual(table.visualItemRect(row).height(), 2 * table.fontMetrics().height())
        details = self.w.details.widget()
        self.assertEqual(len(details.findChildren(Meter)), 7)
        labels = {label.text() for label in details.findChildren(QLabel)}
        self.assertTrue({"Grijs", "Rood", "Onderhoudscartridge (MC)", "90% vrij"} <= labels)

    def test_csv(self):
        p = self.w.current
        p.name = "=formula"
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "printers.csv"
            export_csv(path, [p])
            with path.open(encoding="utf-8-sig") as file:
                rows = list(csv.reader(file, delimiter=";"))
            self.assertEqual(rows[1][0], "'=formula")
            self.assertIn("Zwart 79%", rows[1][8])
            self.assertEqual(rows[1][10], "https://192.0.2.10/")
