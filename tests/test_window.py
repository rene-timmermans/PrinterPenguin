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

from PySide6.QtCore import Qt, QPoint, QTimer, QSettings, QUrl
from PySide6.QtGui import QAction, QColor, QPalette
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialogButtonBox, QLabel, QPushButton

from printerpenguin import discovery, testpage, __version__
from printerpenguin.__main__ import application
from printerpenguin.about import AboutDialog, WEBSITE
from printerpenguin.demo import examples
from printerpenguin.model import Supply
from printerpenguin.testpage import PrintPage, direct_document
from printerpenguin.window import Window, export_csv
from printerpenguin.widgets import Meter, Settings


async def fake_scan(network, scope, community, version, found, progress, previous, language):
    progress(0, 7)
    for i, p in enumerate(examples()):
        p.missing = False
        found(p)
        progress(i+1, 7)


class WindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or application()

    def setUp(self):
        net = discovery.Network("test", "192.168.10.2", IPv4Network("192.168.10.0/24"))
        self.enterContext(patch.object(discovery, "interfaces", return_value=[net]))
        self.enterContext(patch.object(discovery, "scan", fake_scan))
        self.temp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.preferences = QSettings(str(self.temp / "prefs.ini"), QSettings.Format.IniFormat)
        self.w = Window(preferences=self.preferences)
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

    def test_click_selects_only_on_all_tabs(self):
        with patch("printerpenguin.window.QDesktopServices.openUrl", return_value=True) as launch:
            self.click(1, 0)
            self.assertEqual(self.w.current.name, "Balie")
            self.assertEqual(self.w.details.last.name, "Balie")
            self.click(0, 6)
            self.assertEqual(self.w.current.name, "Administratie")
            for tab in (1, 2):
                self.w.tabs.setCurrentIndex(tab)
                self.app.processEvents()
                self.click(1, 0)
                self.assertIs(self.w.current, self.w.details.last)
            launch.assert_not_called()

    def test_deselect_single_row_on_each_tab(self):
        w = self.w
        w.search.setText("Expeditie")
        with patch("printerpenguin.window.QDesktopServices.openUrl") as launch:
            for tab, table in enumerate(w.views):
                w.tabs.setCurrentIndex(tab)
                self.app.processEvents()
                self.assertEqual(table.topLevelItemCount(), 1)
                self.click(0, 0)
                self.assertEqual(w.current.name, "Expeditie")
                blank = QPoint(10, table.viewport().height() - 5)
                self.assertIsNone(table.itemAt(blank))
                QTest.mouseClick(table.viewport(), Qt.MouseButton.LeftButton, pos=blank)
                self.assertFalse(any(v.selectedItems() for v in w.views))
                self.assertIsNone(w.current)
                self.assertIsNone(w.details.last)
                self.assertFalse(w.visit.isEnabled())
                QTest.keyClick(table, Qt.Key.Key_Return)
                self.click(0, 1)
                self.assertEqual(w.current.name, "Expeditie")
                QTest.mouseClick(w.search, Qt.MouseButton.LeftButton)
                self.assertIsNone(w.current)
                self.assertFalse(table.selectedItems())
                w.search.setText("geen resultaat")
                w.search.setText("Expeditie")
                self.assertIsNone(w.current)
            launch.assert_not_called()
        w.refresh.trigger()
        self.wait_finished()
        self.assertFalse(any(v.selectedItems() for v in w.views))
        self.click(0, 0)
        w.render()
        self.assertEqual(w.current.name, "Expeditie")

    def test_printer_page_caption_and_menus(self):
        w = self.w
        for code, text in (("nl", "Printerpagina openen"), ("en", "Open printer page")):
            self.choose_language(code)
            self.assertNotIn(w.visit, w.toolbar.actions())
            for menu in w.menuBar().actions():
                self.assertNotIn(w.visit, menu.menu().actions())
            for row, count in ((0, 2), (1, 1)):
                self.click(row, 0)
                self.app.processEvents()
                panel = w.details.widget()
                caption, = [l for l in panel.findChildren(QLabel) if l.text() == text]
                buttons = [b for b in panel.findChildren(QPushButton) if b.text() in ("HTTP", "HTTPS")]
                self.assertEqual(len(buttons), count)
                area = buttons[0].geometry().united(buttons[-1].geometry())
                self.assertLess(caption.geometry().bottom(), area.top())
                model = next(l for l in panel.findChildren(QLabel) if w.current.model in l.text())
                self.assertEqual(caption.x(), model.x())
                self.assertEqual(caption.x(), area.left())
                self.assertTrue(caption.alignment() & Qt.AlignmentFlag.AlignLeft)

    def test_explicit_browser_actions(self):
        with patch("printerpenguin.window.QDesktopServices.openUrl", return_value=True) as launch:
            self.w.visit.trigger()
            self.assertEqual(launch.call_args.args[0].toString(), "https://192.0.2.10/")
            buttons = {b.text(): b for b in self.w.details.widget().findChildren(QPushButton)}
            buttons["HTTP"].click()
            self.assertEqual(launch.call_args.args[0].toString(), "http://192.0.2.10/")
            buttons["HTTPS"].click()
            self.assertEqual(launch.call_args.args[0].toString(), "https://192.0.2.10/")
            QTest.keyClick(self.w.views[0], Qt.Key.Key_Return)
            self.assertEqual(launch.call_args.args[0].toString(), "https://192.0.2.10/")
            self.assertEqual(launch.call_count, 4)

    def test_print_preview_save_and_cancel(self):
        w = self.w
        self.assertEqual(w.print_action.shortcut().toString(), "Ctrl+P")
        p = w.current
        p.print_uri, p.print_format = f"ipp://{p.ip}:631/ipp/print", "image/jpeg"
        p.a4 = True
        dialog = PrintPage(w)
        path = self.temp / "test.pdf"
        with patch("printerpenguin.testpage.QFileDialog.getSaveFileName", return_value=(str(path), "")):
            dialog.save()
        self.assertTrue(path.read_bytes().startswith(b"%PDF-"))
        from PySide6.QtGui import QImage
        image = QImage.fromData(direct_document(p, w.lang))
        self.assertEqual((image.width(), image.height()), (2480, 3508))
        # Logo in the upper left and a black patch in the colour strip.
        self.assertLess(image.pixelColor(220, 220).green(), 210)
        self.assertLess(image.pixelColor(1110, 2120).red(), 20)
        with patch("printerpenguin.testpage.QMessageBox.question", return_value=0), \
                patch("printerpenguin.testpage.SendJob") as send:
            dialog.direct()
            send.assert_not_called()
        # The sheet names the driver and protocol of the queue chosen in the system dialog.
        with patch.object(testpage, "QPrinter") as printer, patch.object(testpage, "QPrintDialog"), \
                patch.object(testpage, "QPrinterInfo") as info, patch.object(testpage, "draw_page") as draw, \
                patch.object(testpage.queues, "queue_uri", return_value="socket://192.0.2.10"):
            info.availablePrinterNames.return_value = []
            info.printerInfo.return_value.makeAndModel.return_value = "Office KPDL"
            printer.return_value.printerName.return_value = "Office"
            printer.return_value.outputFileName.return_value = ""
            dialog.system()
            self.assertEqual(draw.call_args.args[3:6], ("Office", "Office KPDL", "RAW · 192.0.2.10:9100"))
            printer.return_value.outputFileName.return_value = "/tmp/x.pdf"
            dialog.system()
            self.assertEqual(draw.call_args.args[3:6], ("PDF", "—", "—"))
        with patch.object(testpage, "draw_page", return_value=False) as draw:
            direct_document(p, w.lang)
            self.assertEqual(draw.call_args.args[3:6], (p.print_uri, "Geen, rechtstreeks verzonden",
                                                        f"IPP {p.ipp_version[0]}.{p.ipp_version[1]}"))
        dialog.close()
        demo = Window(examples(), self.preferences)
        self.addCleanup(demo.close)
        d = PrintPage(demo)
        self.assertEqual([b.text() for b in d.findChildren(QPushButton)], ["PDF opslaan…", "Sluiten"])
        d.close()
        w.views[0].deselect()
        self.assertFalse(w.print_action.isEnabled())

    def test_properties_and_csv(self):
        labels = []

        def capture():
            dialog = self.app.activeModalWidget()
            labels.extend(l.text() for l in dialog.findChildren(QLabel))
            dialog.accept()

        button = next(b for b in self.w.details.widget().findChildren(QPushButton)
                      if b.text() == "Eigenschappen…")
        QTimer.singleShot(0, capture)
        button.click()
        self.assertIn("0", labels)
        self.assertIn("Lade 1 · A4 · 68 / 100 vellen", labels)
        path = self.temp / "properties.csv"
        export_csv(path, [self.w.current], "en")
        with path.open(encoding="utf-8-sig") as file:
            row = next(csv.DictReader(file, delimiter=";"))
        self.assertEqual(row["Queued jobs"], "0")
        self.assertEqual(row["Two-sided printing"], "Yes")
        self.assertIn("68 / 100 sheets", row["Paper trays"])

    def test_manual_topics_search_and_language(self):
        w = self.w
        action = next(a for a in w.findChildren(QAction) if a.text() == "Handleiding")
        self.assertEqual(action.shortcut().toString(), "F1")
        action.trigger()
        self.app.processEvents()
        m = w.manual
        self.assertTrue(m.isVisible())
        self.assertFalse(m.isModal())
        self.assertEqual(m.index, -1)
        self.assertGreaterEqual(len(m.positions), 9)
        for i in range(len(m.positions)):
            m.next.click()
            self.assertEqual(m.index, i)
        self.assertFalse(m.next.isEnabled())
        m.previous.click()
        self.assertEqual(m.index, len(m.positions) - 2)
        m.contents.click()
        self.assertEqual(m.index, -1)
        self.assertEqual(m.browser.verticalScrollBar().value(), 0)
        m.browser.anchorClicked.emit(QUrl("#topic-3"))
        self.assertEqual(m.index, 3)
        m.search.setText("snmp")
        count = len(m.browser.extraSelections())
        self.assertGreater(count, 1)
        QTest.keyClick(m.search, Qt.Key.Key_Return)
        self.assertEqual(m.browser.textCursor().selectedText().lower(), "snmp")
        m.find(-1)
        self.assertEqual(m.match, count - 1)
        m.find()
        self.assertEqual(m.match, 0)
        m.search.setText("geen-enkele-treffer")
        self.assertEqual(m.status.text(), "Geen treffers")
        self.choose_language("en")
        self.assertEqual(m.contents.text(), "Contents")
        self.assertEqual(m.status.text(), "No matches")
        m.search.clear()
        self.assertIn("Shift+F3", m.status.text())
        m.close()
        w.help()
        self.assertIs(w.manual, m)
        w.close()
        self.assertFalse(m.isVisible())

    def choose_language(self, code, cancel=False, window=None):
        w = window or self.w

        def choose():
            dialog = self.app.activeModalWidget()
            dialog.language.setCurrentIndex(dialog.language.findData(code))
            if cancel:
                dialog.reject()
            else:
                dialog.validate()

        QTimer.singleShot(0, choose)
        w.configure.trigger()
        self.app.processEvents()

    def test_language_switch_preserves_results_and_selection(self):
        w = self.w
        self.click(1, 0)
        before = w.current
        w.search.setText("Balie")
        w.filter.setCurrentIndex(1)
        w.tabs.setCurrentIndex(2)
        self.choose_language("en")
        self.assertIsNone(w.worker)
        self.assertIs(w.current, before)
        self.assertEqual(w.filter.currentText(), "With alerts")
        self.assertEqual(w.search.text(), "Balie")
        self.assertEqual(w.tabs.currentIndex(), 2)
        self.assertEqual(w.tabs.tabText(2), "Alerts (1)")
        self.assertEqual(w.views[2].topLevelItem(0).text(3), "Low toner")
        self.assertEqual(w.views[0].headerItem().text(4), "IP address")
        self.assertEqual(w.views[0].currentItem().text(1), "Warning")
        self.assertEqual(w.visit.text(), "Open printer page")
        self.assertEqual(w.dock.windowTitle(), "Printer details")
        self.assertEqual(w.dock.toggleViewAction().text(), "Printer details")
        self.assertIn("&Settings", [a.text() for a in w.menuBar().actions()])
        self.assertIn("Last scan at", w.statusBar().currentMessage())
        self.assertIn("Black", [l.text() for l in w.details.widget().findChildren(QLabel)])
        self.assertEqual(AboutDialog(w).windowTitle(), "About PrinterPenguin")
        w.help()
        self.assertIn("Open printer page", w.manual.browser.toPlainText())
        w.manual.close()
        w.search.setText("black warning")
        self.assertEqual(w.views[0].topLevelItemCount(), 1)
        w.search.clear()
        self.choose_language("nl")
        self.assertEqual(w.tabs.tabText(2), "Meldingen (2)")
        self.assertEqual(w.dock.windowTitle(), "Printerdetails")
        self.assertEqual(w.visit.text(), "Printerpagina openen")
        self.assertIn("Laatste scan om", w.statusBar().currentMessage())

    def test_language_persisted_without_network_data(self):
        self.choose_language("en", cancel=True)
        self.assertEqual(self.w.lang.code, "nl")
        self.assertFalse(self.preferences.contains("language"))
        self.w.community = "do-not-store"
        self.choose_language("en")
        saved = QSettings(self.preferences.fileName(), QSettings.Format.IniFormat)
        self.assertEqual(saved.allKeys(), ["language"])
        self.assertEqual(saved.value("language"), "en")
        demo = Window(examples(), preferences=saved)
        self.addCleanup(demo.close)
        demo.show()
        self.assertEqual(demo.refresh.text(), "Scan now")
        self.assertIn("Sample data", demo.windowTitle())
        self.assertTrue(demo.configure.isEnabled())
        self.choose_language("nl", window=demo)
        self.assertEqual(demo.network.currentText(), "Voorbeeldnetwerk")
        self.assertFalse(demo.refresh.isEnabled())
        self.assertIsNone(demo.worker)

    def test_english_validation_and_csv(self):
        self.choose_language("en")
        dialog = Settings(self.w)
        self.assertEqual(dialog.language.currentText(), "English")
        dialog.scope.setText("10.0.0.0/8")
        dialog.validate()
        self.assertIn("Choose up to 4096 addresses", dialog.error.text())
        path = self.temp / "output.csv"
        with patch("printerpenguin.window.QFileDialog.getSaveFileName", return_value=(str(path), "")):
            self.w.save()
        with path.open(encoding="utf-8-sig") as file:
            rows = list(csv.reader(file, delimiter=";"))
        self.assertIn("Serial number", rows[0])
        self.assertEqual(rows[1][1], "Ready")
        self.assertIn("Black 79%", rows[1][8])
        self.assertEqual(rows[1][7], "18,432 impressions")

    def test_language_and_network_settings_together(self):
        seen = []

        async def scan(*args):
            seen.append((str(args[1]), args[-1]))
            await fake_scan(*args)

        def apply_settings():
            dialog = self.app.activeModalWidget()
            dialog.language.setCurrentIndex(dialog.language.findData("en"))
            dialog.scope.setText("192.168.10.3")
            dialog.validate()

        with patch.object(discovery, "scan", scan):
            QTimer.singleShot(0, apply_settings)
            self.w.configure.trigger()
            self.wait_finished()
        self.assertEqual(seen, [("192.168.10.3/32", "en")])
        self.assertEqual(self.w.views[0].currentItem().text(1), "Ready")
        self.assertEqual(self.w.current.name, "Administratie")
        self.assertEqual(self.preferences.allKeys(), ["language"])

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

    def test_scan_at_start_can_be_switched_off(self):
        def switch_off():
            dialog = self.app.activeModalWidget()
            self.assertTrue(dialog.scan_at_start.isChecked())
            dialog.scan_at_start.setChecked(False)
            dialog.validate()
        QTimer.singleShot(0, switch_off)
        self.w.configure.trigger()
        self.assertIsNone(self.w.worker)  # This setting alone does not start a scan.
        saved = QSettings(self.preferences.fileName(), QSettings.Format.IniFormat)
        w = Window(preferences=saved)
        self.addCleanup(w.close)
        w.show()
        self.app.processEvents()
        self.assertIsNone(w.worker)
        self.assertFalse(w.printers)
        self.assertIn("F5", w.messages[0].text())
        w.refresh.trigger()
        self.assertIsNotNone(w.worker)
        deadline = time.monotonic() + 3
        while w.worker and time.monotonic() < deadline:
            self.app.processEvents()
            time.sleep(0.01)
        self.assertEqual(len(w.printers), 7)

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
        for meter in details.findChildren(Meter):
            if meter.color not in ("Zwart", "Grijs"):
                continue
            for base in ("black", "white"):
                palette = meter.palette()
                palette.setColor(QPalette.ColorRole.Base, QColor(base))
                meter.setPalette(palette)
                image = meter.grab().toImage()
                pixel = image.pixelColor(image.rect().center())
                self.assertEqual(pixel.name(), "#000000" if meter.color == "Zwart" else "#86919b")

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
