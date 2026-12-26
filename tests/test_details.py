import json
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch

from PySide6.QtCore import QPoint, QSettings, Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QLabel, QPushButton

from printpenguin import explain, i18n, ipp, mib, window, wsd
from printpenguin.__main__ import application
from printpenguin.demo import examples
from printpenguin.details import AlertDialog
from printpenguin.model import Printer, Supply
from printpenguin.window import Window


def photo_printer():
    """Six inks, a maintenance cartridge and many facts: the widest panel."""
    p = Printer("192.0.2.40", "Canon G600 series", "G600 series", "Canon", "Atelier", "DEMO-600", "Gereed",
                sources=["Bonjour", "IPP", "WSD", "eSCL"], web=("https", "http"), firmware="4.031", jobs=0, duplex=False)
    p.extra = {"Tijd sinds opstarten": "7 d 02:00", "Pagina’s/min": "1", "Resoluties": "600 × 600 dpi"}
    p.supplies = [Supply(c, "Inkt", c, 90) for c in ("Grijs", "Zwart", "Rood", "Cyaan", "Magenta", "Geel")]
    p.supplies.append(Supply("Onderhoudscartridge (MC)", "Afvalinkt", "", 90, waste=True))
    return p


def long_names():
    p = photo_printer()
    p.ip = "192.0.2.41"
    p.name = "Multifunctional printer next to the coffee machine on the second floor of the main building"
    p.supplies = [Supply("Extra high capacity black toner cartridge for printers with a very long description",
                         "Toner", "", 50)]
    p.alert(2, "Papier vastgelopen", "media-jam-error")
    p.location = "Second floor, room 2.14, next door"
    return p


class DetailsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or application()

    def setUp(self):
        self.temp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.preferences = QSettings(str(self.temp / "prefs.ini"), QSettings.Format.IniFormat)
        style, font = self.app.style().objectName(), self.app.font()
        self.addCleanup(self.app.setFont, font)
        self.addCleanup(self.app.setStyle, style)
        self.w = self.open([*examples(), photo_printer(), long_names()])

    def open(self, printers):
        w = Window(printers, self.preferences)
        self.addCleanup(w.close)
        # The size of the test must not depend on the size of the screen.
        w.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
        w.show()
        self.app.processEvents()
        return w

    def select(self, ip, tab=0):
        self.w.tabs.setCurrentIndex(tab)
        view = self.w.views[tab]
        row = next(view.topLevelItem(i) for i in range(view.topLevelItemCount()) if view.topLevelItem(i).ip == ip)
        view.setCurrentItem(row)
        self.app.processEvents()
        return row

    def resize(self, width, height=715):
        self.w.resize(width, height)
        self.app.processEvents()

    def shown(self):
        return set(self.w.details.shown)

    def assert_complete(self, context):
        details = self.w.details
        self.assertLessEqual(details.panel.width(), details.area.viewport().width(), context)
        for label in details.panel.findChildren(QLabel):
            if label.isVisible() and label.text():
                if label.wordWrap():
                    self.assertGreaterEqual(label.height(), label.heightForWidth(label.width()), (context, label.text()))
                else:
                    self.assertGreaterEqual(label.width(), label.sizeHint().width(), (context, label.text()))

    def test_nothing_is_clipped_at_any_width(self):
        self.check_widths("nl")

    def test_nothing_is_clipped_in_english(self):
        self.check_widths("en")

    def test_nothing_is_clipped_with_another_style_and_font(self):
        self.app.setStyle("Fusion")
        for size in (8, 13):
            font = self.app.font()
            font.setPointSize(size)
            self.app.setFont(font)
            self.check_widths("nl")

    def check_widths(self, *languages):
        for language in languages:
            self.w.lang = i18n.Language(language)
            self.w.retranslate()
            self.w.render()
            for ip in ("192.0.2.10", "192.0.2.12", "192.0.2.16", "192.0.2.40", "192.0.2.41"):
                self.select(ip)
                for width in range(1700, 719, -45):
                    self.resize(width)
                    self.assertEqual(self.w.width(), width)
                    self.assert_complete((language, ip, width))
                # Each section also fits on its own in the narrowest window.
                for key in ("printer", "facts", "supplies"):
                    if key not in self.w.details.shown:
                        self.w.details.toggles[key].trigger()
                    self.app.processEvents()
                    self.assertIn(key, self.shown())
                    self.assert_complete((language, ip, key))

    def test_sections_collapse_and_return_with_the_width(self):
        self.select("192.0.2.40")
        self.resize(1800)
        self.assertEqual(self.shown(), {"printer", "facts", "supplies"})
        self.resize(1100)
        self.assertEqual(self.shown(), {"printer", "supplies"})
        self.assertFalse(self.w.details.toggles["facts"].isChecked())
        self.assertIn("te smal", self.w.details.toggles["facts"].toolTip())
        # A section that the user opens gets priority over the others.
        QTest.mouseClick(self.w.details.buttons["facts"], Qt.MouseButton.LeftButton)
        self.assertIn("facts", self.shown())
        self.resize(1800)
        self.assertEqual(self.shown(), {"printer", "facts", "supplies"})
        # Shrinking and growing alone does not store anything.
        self.assertEqual(self.preferences.value("collapsed_sections"), "")

    def test_collapsed_sections_are_remembered(self):
        self.select("192.0.2.40")
        self.resize(1800)
        toggles = self.w.details.toggles
        toggles["printer"].trigger()
        self.assertEqual(self.shown(), {"facts", "supplies"})
        self.select("192.0.2.10")
        self.assertEqual(self.shown(), {"facts", "supplies"})
        other = self.open(examples())
        self.assertNotIn("printer", other.details.shown)
        toggles["facts"].trigger()
        toggles["supplies"].trigger()
        self.assertFalse(self.shown())
        self.assertTrue(self.w.details.empty.isVisible())
        toggles["supplies"].trigger()
        self.assertEqual(self.shown(), {"supplies"})
        self.w.views[0].deselect()
        self.assertFalse(toggles["supplies"].isEnabled())

    def test_table_columns_fit_the_window(self):
        for width in (1400, 979, 720):
            self.resize(width)
            for tab, view in enumerate(self.w.views):
                self.w.tabs.setCurrentIndex(tab)
                self.app.processEvents()
                self.assertEqual(view.horizontalScrollBar().maximum(), 0, (width, tab))
                visible = [i for i in range(view.columnCount()) if not view.isColumnHidden(i)]
                self.assertIn(0, visible)
                for i in visible:
                    if i not in view.flexible:
                        self.assertGreaterEqual(view.columnWidth(i), view.sizeHintForColumn(i), (width, tab, i))
        alerts = self.w.views[2]
        self.assertFalse(alerts.isColumnHidden(4))
        self.resize(1400)
        self.assertFalse(any(alerts.isColumnHidden(i) for i in range(5)))
        # A width chosen by the user stays.
        alerts.header().resizeSection(1, 222)
        self.resize(1300)
        self.assertEqual(alerts.columnWidth(1), 222)

    def dialog_texts(self, action):
        found = []

        def capture():
            dialog = self.app.activeModalWidget()
            if isinstance(dialog, AlertDialog):
                found.extend(label.text() for label in dialog.findChildren(QLabel))
                for label in dialog.findChildren(QLabel):
                    if label.text() and label.wordWrap():
                        self.assertGreaterEqual(label.height(), label.heightForWidth(label.width()), label.text())
            if dialog:
                dialog.close()

        QTimer.singleShot(50, capture)
        action()
        return found

    def test_alert_details_from_every_route(self):
        row = self.select("192.0.2.41", 2)
        view = self.w.views[2]
        point = view.visualItemRect(row).center()

        def menu():
            def choose():
                popup = self.app.activePopupWidget()
                action = next(a for a in popup.actions() if a.text() == "Details tonen")
                popup.setActiveAction(action)
                QTest.keyClick(popup, Qt.Key.Key_Return)
            QTimer.singleShot(0, choose)
            self.w.context(view, point)

        explain_button = next(b for b in self.w.details.panel.findChildren(QPushButton) if b.text() == "Uitleg…")
        for visible in (True, False):
            self.w.dock.setVisible(visible)
            for route in (menu, lambda: view.itemDoubleClicked.emit(row, 0), explain_button.click):
                texts = self.dialog_texts(route)
                self.assertIn("Papier vastgelopen", texts)
                self.assertTrue(any("trek het papier" in text for text in texts))
                self.assertIn("media-jam-error", texts)

    def test_context_menu_of_a_printer_has_the_panel_and_properties(self):
        row = self.select("192.0.2.10")
        names = []

        def look():
            popup = self.app.activePopupWidget()
            names.extend(a.text() for a in popup.actions())
            popup.close()

        QTimer.singleShot(0, look)
        self.w.context(self.w.views[0], self.w.views[0].visualItemRect(row).center() + QPoint(1, 0))
        self.assertIn("Eigenschappen…", names)
        self.assertIn("Printerdetails", names)


class AlertTests(unittest.TestCase):
    def test_placeholder_is_not_an_alert(self):
        # Literal reply of a Canon G600 that is ready.
        p = Printer("192.0.2.1")
        ipp.merge(p, {"printer-state": [3], "printer-state-reasons": ["none"],
                      "printer-alert-description": ["Non-alert"]})
        self.assertEqual((p.status, p.alerts), ("Gereed", []))
        p.alert(0, "Tray 2: load A4")
        self.assertEqual(p.alerts, [(0, "Tray 2: load A4")])

    def test_placeholder_with_a_severity_stays_visible(self):
        p = Printer("192.0.2.1")
        p.alert(2, "OK")
        self.assertEqual(p.alerts, [(2, "Printer meldt een waarschuwing")])
        self.assertEqual(p.alert_origin, {"Printer meldt een waarschuwing": "OK"})
        p = Printer("192.0.2.1")
        p.alert(2, "Klep open")
        p.alert(1, "No alerts")
        self.assertEqual(p.alerts, [(2, "Klep open")])

    def test_every_known_alert_is_explained_in_both_languages(self):
        known = {*ipp.REASONS.values(), *(message for _, message in mib.ERRORS), *wsd.CONDITIONS.values(),
                 "Toner bijna op", "Printer buiten gebruik", "Printer meldt een waarschuwing",
                 "Een deel van de SNMP-gegevens ontbreekt", "Geen reactie bij de laatste scan"}
        for message in known:
            self.assertIn(i18n.EN[message], explain.EXPLANATIONS, message)
        for texts in (*explain.EXPLANATIONS.values(), explain.UNKNOWN):
            for text in texts:
                self.assertIn(text, i18n.NL)
        self.assertEqual(explain.explain(i18n.Language("en"), "E-1234"), explain.UNKNOWN)

    def test_translations_are_used(self):
        source = "".join(path.read_text(encoding="utf-8")
                         for path in Path(i18n.__file__).parent.glob("*.py"))
        source = re.sub(r'"\s*\n\s*"', "", source)
        raw = Path(i18n.__file__).with_name("nl.json").read_text(encoding="utf-8")
        for text in json.loads(raw):
            self.assertIn(f'"{text}"', source)


class PreferencesTests(unittest.TestCase):
    def test_settings_of_the_old_name_are_taken_over(self):
        temp = self.enterContext(tempfile.TemporaryDirectory())

        def settings(_, name):
            return QSettings(f"{temp}/{name}.ini", QSettings.Format.IniFormat)

        old = settings("", "PrinterPenguin")
        old.setValue("language", "en")
        old.sync()
        with patch.object(window, "QSettings", settings):
            new = window.load_preferences()
            self.assertEqual(new.value("language"), "en")
            new.setValue("language", "nl")
            new.sync()
            self.assertEqual(window.load_preferences().value("language"), "nl")
        self.assertEqual(old.value("language"), "en")
