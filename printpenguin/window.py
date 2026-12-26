import asyncio
import csv
import sys
from dataclasses import replace
from datetime import datetime
import traceback

from PySide6.QtCore import Qt, QEvent, QThread, QTimer, QSize, QUrl, Signal, QProcess, QSettings
from PySide6.QtGui import QAction, QDesktopServices, QKeySequence
from PySide6.QtWidgets import (
    QApplication, QComboBox, QDockWidget, QFileDialog, QHBoxLayout, QLabel, QLineEdit,
    QMainWindow, QMenu, QMessageBox, QProgressBar, QStackedWidget, QTabWidget, QToolBar,
    QToolButton, QVBoxLayout, QWidget,
)

from . import discovery
from .about import AboutDialog
from .i18n import Language
from .manual import Manual
from .model import Printer
from .testpage import PrintPage
from .installer import InstallPrinter
from .details import AlertDialog, Details
from .widgets import Settings, add_rows, icon, plain, tables


class ScanThread(QThread):
    found = Signal(object)
    progress = Signal(int, int)

    def __init__(self, *args, previous, language):
        super().__init__()
        self.args = args
        self.previous = previous
        self.language = language
        self.error = ""
        self.cancelled = False

    def stop(self):
        self.cancelled = True
        self.requestInterruption()

    async def work(self):
        if self.cancelled:
            return
        job = asyncio.create_task(discovery.scan(
            *self.args, self.found.emit, self.progress.emit, self.previous, self.language))
        # Check Qt's interruption flag in the worker's own event loop.
        while not job.done():
            if self.isInterruptionRequested():
                job.cancel()
                break
            await asyncio.wait({job}, timeout=0.08)
        await job

    def run(self):
        try:
            asyncio.run(self.work())
        except asyncio.CancelledError:
            pass
        except Exception as exc:
            traceback.print_exc()
            self.error = str(exc)


def export_csv(path, printers, language="nl"):
    t = Language(language)
    with open(path, "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file, delimiter=";")
        headers = ["Printer", "Status", "Merk", "Model", "IP-adres", "Locatie", "Serienummer",
                   "Teller", "Toner / inkt", "Meldingen", "Webpagina", "Bron", "Laatst gezien"]
        writer.writerow(map(t, [*headers, *Printer.PROPERTY_LABELS]))
        for p in printers:
            fields = (p.name, t(p.status), p.brand, p.model, p.ip, p.location, p.serial, t.counter(p.counter),
                      t.ink_text(p), t.summary(p), p.url, ", ".join(p.sources), p.seen.isoformat(timespec="seconds"),
                      *p.properties(t).values())
            writer.writerow("'" + f if f.lstrip().startswith(("=", "+", "-", "@")) else f for f in fields)


def load_preferences():
    preferences = QSettings("Infodatek", "PrintPenguin")
    preferences.setFallbacksEnabled(False)
    if not preferences.allKeys():
        # Take over the settings from before 0.7.0, when the app was called PrinterPenguin.
        old = QSettings("Infodatek", "PrinterPenguin")
        old.setFallbacksEnabled(False)
        for key in old.allKeys():
            preferences.setValue(key, old.value(key))
    return preferences


class Window(QMainWindow):
    def __init__(self, demo=None, preferences=None):
        super().__init__()
        self.preferences = preferences if preferences is not None else load_preferences()
        self.lang = Language(self.preferences.value("language", "nl"))
        self.manual = None
        self.status_message = ("", ())
        self.demo = demo is not None
        self.samples = demo
        self.resize(1240, 715)
        self.setMinimumSize(720, 480)
        self.printers = {}
        self.worker = None
        self.custom = ""
        self.minutes, self.version, self.community = 2, 1, "public"
        self.scan_at_start = self.preferences.value("scan_at_start", True, type=bool)
        self.started = False
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.start)
        self.redraw = QTimer(self)
        self.redraw.setSingleShot(True)
        self.redraw.timeout.connect(self.render)
        self.network = QComboBox()
        self.network.setMinimumContentsLength(18)
        self.build_views()
        self.build_actions()
        self.progress = QProgressBar()
        self.progress.setFixedWidth(145)
        self.progress.hide()
        self.statusBar().addPermanentWidget(self.progress)
        self.count = plain()
        self.count.setContentsMargins(0, 0, 8, 0)
        self.statusBar().addPermanentWidget(self.count)
        self.statusBar().setSizeGripEnabled(False)
        self.retranslate()
        if self.demo:
            self.network.addItem(self.lang("Voorbeeldnetwerk"))
            self.busy(False)
            self.show_status("Voorbeeldgegevens · Netwerk en weblinks zijn uitgeschakeld")
            self.render()
        else:
            self.reload_networks()
            self.network.currentIndexChanged.connect(self.network_changed)
            self.busy(False)
            if self.scan_at_start:
                QTimer.singleShot(0, self.start)
            else:
                self.show_status("Nog niet gescand")
                self.render()

    def build_views(self):
        self.views = tables()
        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)
        self.tabs.setIconSize(QSize(16, 16))
        self.search = QLineEdit()
        self.search.setClearButtonEnabled(True)
        self.filter = QComboBox()
        self.filter_labels = ["Alle printers", "Met melding", "Met storing", "Geen reactie"]
        self.filter.addItems(self.filter_labels)
        self.stacks, self.messages = [], []
        self.tabspec = [("printer", "Printers"), ("color-management", "Verbruiksartikelen"),
                        ("dialog-warning", "Meldingen")]
        for view, (symbol, text) in zip(self.views, self.tabspec):
            page = QWidget()
            layout = QVBoxLayout(page)
            layout.setContentsMargins(0, 0, 0, 0)
            layout.setSpacing(0)
            stack = QStackedWidget()
            stack.addWidget(view)
            msg = plain()
            msg.setAlignment(Qt.AlignmentFlag.AlignCenter)
            msg.setWordWrap(True)
            msg.setMargin(18)
            stack.addWidget(msg)
            self.stacks.append(stack)
            self.messages.append(msg)
            layout.addWidget(stack)
            self.tabs.addTab(page, icon(symbol), text)
            view.itemSelectionChanged.connect(self.selection)
            view.viewport().installEventFilter(self)
            view.openRequested.connect(self.open_page)
            view.customContextMenuRequested.connect(lambda pt, v=view: self.context(v, pt))
        self.filterbar = QWidget()
        filters = QHBoxLayout(self.filterbar)
        filters.setContentsMargins(6, 5, 6, 5)
        filters.addWidget(self.search, 1)
        filters.addWidget(self.filter)
        self.filter_widgets = (self.filterbar, self.search, self.filter, *self.search.findChildren(QToolButton))
        for widget in self.filter_widgets:
            widget.installEventFilter(self)
        self.tabs.widget(0).layout().insertWidget(0, self.filterbar)
        self.tabs.currentChanged.connect(self.switch_tab)
        self.search.textChanged.connect(self.render)
        self.filter.currentIndexChanged.connect(self.render)
        self.setCentralWidget(self.tabs)
        self.views[2].itemDoubleClicked.connect(self.show_row_alert)
        self.details = Details(self.preferences)
        self.details.visit.connect(self.open_page)
        self.details.alertRequested.connect(self.show_alert)
        self.dock = QDockWidget("Printerdetails", self)
        self.dock.setObjectName("details")
        self.dock.setAllowedAreas(Qt.DockWidgetArea.BottomDockWidgetArea | Qt.DockWidgetArea.TopDockWidgetArea)
        self.dock.setWidget(self.details)
        self.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, self.dock)

    def build_actions(self):
        self.action_labels = {}

        def action(symbol, label, slot, shortcut="", toggle=False):
            a = QAction(icon(symbol), label, self)
            self.action_labels[a] = label
            a.setCheckable(toggle)
            if shortcut:
                a.setShortcut(QKeySequence(shortcut))
            a.triggered.connect(slot)
            return a

        self.refresh = action("view-refresh", "Nu scannen", self.start, "F5")
        self.cancel = action("media-playback-stop", "Stoppen", self.stop, "Esc")
        self.auto = action("chronometer", "Automatisch scannen", self.schedule, "Ctrl+R", True)
        self.visit = action("internet-web-browser", "Printerpagina openen", self.open_current, "Ctrl+O")
        self.addAction(self.visit)
        self.print_action = action("document-print", "Testpagina…", self.test_page, "Ctrl+P")
        self.install = action("list-add", "Printer installeren…", self.install_printer, "Ctrl+I")
        self.export = action("document-export", "Exporteren…", self.save, "Ctrl+Shift+S")
        self.configure = action("configure", "Instellingen…", self.settings, "Ctrl+,")
        self.read_networks = action("network-connect", "Netwerken vernieuwen", self.reload_and_scan)
        panel = self.dock.toggleViewAction()
        panel.setIcon(icon("view-split-top-bottom"))
        panel.setShortcut(QKeySequence("F8"))

        def menu(title):
            item = self.menuBar().addMenu(title)
            self.action_labels[item.menuAction()] = title
            return item

        file = menu("&Bestand")
        file.addAction(self.print_action)
        file.addAction(self.install)
        file.addAction(self.export)
        file.addSeparator()
        file.addAction(action("application-exit", "Afsluiten", self.close, "Ctrl+Q"))
        view = menu("Beel&d")
        view.addAction(action("edit-find", "Filteren", self.search.setFocus, "Ctrl+F"))
        view.addAction(panel)
        view.addSeparator()
        view.addActions(list(self.details.toggles.values()))
        view.addSeparator()
        for i, (symbol, text) in enumerate(self.tabspec):
            view.addAction(action(symbol, text, lambda _, n=i: self.tabs.setCurrentIndex(n), f"Ctrl+{i+1}"))
        net = menu("&Netwerk")
        net.addActions([self.refresh, self.cancel, self.auto, self.read_networks])
        config = menu("&Instellingen")
        config.addAction(self.configure)
        help_menu = menu("&Help")
        help_menu.addAction(action("help-contents", "Handleiding", self.help, "F1"))
        help_menu.addAction(action("help-about", "Over PrintPenguin", self.about))
        toolbar = QToolBar("Hoofdwerkbalk", self)
        self.toolbar = toolbar
        toolbar.setObjectName("mainToolBar")
        toolbar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        toolbar.setIconSize(QSize(18, 18))
        self.addToolBar(toolbar)
        toolbar.addActions([self.refresh, self.cancel, self.auto])
        toolbar.addSeparator()
        toolbar.addWidget(self.network)
        toolbar.addSeparator()
        toolbar.addActions([panel, self.print_action, self.install, self.export])
        toolbar.addSeparator()
        toolbar.addAction(self.configure)
        config.addAction(toolbar.toggleViewAction())

    def show_status(self, template, *values):
        self.status_message = (template, values)
        self.statusBar().showMessage(self.lang(template, *values))

    def retranslate(self):
        t = self.lang
        if self.manual:
            self.manual.reload(t)
        if self.demo:
            self.printers = {p.ip: replace(p, name=t(p.name), location=t(p.location)) for p in self.samples}
        self.setWindowTitle("PrintPenguin" + (" — " + t("Voorbeeldgegevens") if self.demo else ""))
        self.network.setToolTip(t("Actieve netwerkverbinding"))
        self.network.setAccessibleName(t("Netwerk"))
        if self.network.count() and self.network.currentData() is None:
            self.network.setItemText(0, t("Voorbeeldnetwerk" if self.demo else "Geen netwerk"))
        self.search.setPlaceholderText(t("Filter op printer, merk, model, locatie, IP-adres of melding…"))
        self.filter.setAccessibleName(t("Statusfilter"))
        for i, label in enumerate(self.filter_labels):
            self.filter.setItemText(i, t(label))
        for table in self.views:
            table.setHeaderLabels([t(label) for label in table.headers])
        for action, label in self.action_labels.items():
            action.setText(t(label))
        self.dock.setWindowTitle(t("Printerdetails"))
        self.toolbar.setWindowTitle(t("Hoofdwerkbalk"))
        template, values = self.status_message
        self.show_status(template, *values)

    def reload_networks(self):
        previous = self.network.currentData()
        self.network.blockSignals(True)
        self.network.clear()
        for net in discovery.interfaces():
            self.network.addItem(f"{net.device}  ({net.scope()})", net)
            if net == previous:
                self.network.setCurrentIndex(self.network.count() - 1)
        if not self.network.count():
            self.network.addItem(self.lang("Geen netwerk"))
        self.network.blockSignals(False)
        if previous != self.network.currentData():
            self.printers.clear()
            self.custom = ""

    def reload_and_scan(self):
        self.reload_networks()
        self.start()

    def network_changed(self):
        self.printers.clear()
        self.custom = ""
        self.start()

    def settings(self):
        dialog = Settings(self)
        remaining = self.timer.remainingTime()
        self.timer.stop()
        accepted = dialog.exec()
        if remaining >= 0:
            self.timer.start(remaining)
        dialog.deleteLater()
        if not accepted:
            return
        language = dialog.language.currentData()
        if language != self.lang.code:
            self.lang = Language(language)
            self.preferences.setValue("language", language)
            self.preferences.sync()
            self.retranslate()
            self.auto.setToolTip(self.lang("Elke {} min opnieuw scannen", self.minutes))
            self.render()
        if self.demo:
            return
        new = dialog.scope.text().strip()
        if dialog.scan_at_start.isChecked() != self.scan_at_start:
            self.scan_at_start = dialog.scan_at_start.isChecked()
            self.preferences.setValue("scan_at_start", self.scan_at_start)
            self.preferences.sync()
        settings = (new, dialog.community.text(), dialog.version.currentIndex(), dialog.interval.value())
        if settings != (self.custom, self.community, self.version, self.minutes):
            if self.custom != new:
                self.printers.clear()
            self.custom, self.community, self.version, self.minutes = settings
            self.start()

    def busy(self, active):
        for a in (self.refresh, self.network, self.read_networks):
            a.setEnabled(not active and not self.demo)
        self.configure.setEnabled(not active)
        self.auto.setEnabled(not self.demo)
        self.cancel.setEnabled(active)
        self.auto.setToolTip(self.lang("Elke {} min opnieuw scannen", self.minutes))
        self.selection()

    def start(self):
        if self.demo or self.worker:
            return
        self.timer.stop()
        self.started = True
        self.reload_networks()
        net = self.network.currentData()
        if not net:
            self.show_status("Geen actieve lokale IPv4-verbinding")
            self.render()
            self.schedule()
            return
        self.scope = net.scope(self.custom)
        self.scanned = set()
        self.worker = ScanThread(net, self.scope, self.community if self.version != 2 else "",
                                 self.version, previous=set(self.printers), language=self.lang.code)
        self.worker.progress.connect(self.tick)
        self.worker.found.connect(self.received)
        self.worker.finished.connect(self.finished)
        self.busy(True)
        self.render()
        self.worker.start()

    def tick(self, n, total):
        self.progress.setRange(0, total)
        self.progress.setValue(n)
        self.progress.show()
        self.show_status("Printers zoeken op {}  ·  {} van {} adressen", self.scope, n, total)

    def received(self, p):
        self.scanned.add(p.ip)
        self.printers[p.ip] = p
        if not self.redraw.isActive():
            self.redraw.start(120)

    def stop(self):
        if self.worker:
            self.worker.stop()
            self.cancel.setEnabled(False)

    def finished(self):
        thread = self.worker
        self.worker = None
        self.redraw.stop()
        self.progress.hide()
        if thread.error:
            self.show_status("Scannen mislukt  ·  {}", self.lang(thread.error))
        elif thread.cancelled:
            self.show_status("Scan gestopt")
        else:
            for ip in self.printers.keys() - self.scanned:
                self.printers[ip] = replace(self.printers[ip], missing=True)
            now = datetime.now().strftime("%H:%M:%S")
            self.show_status("{}  ·  Laatste scan om {}", self.scope, now)
        thread.deleteLater()
        self.busy(False)
        self.render()
        self.schedule()

    def schedule(self):
        self.timer.stop()
        if self.auto.isChecked() and not self.worker:
            self.timer.start(self.minutes * 60_000)

    def closeEvent(self, event):
        if self.manual:
            self.manual.close()
        self.timer.stop()
        if self.worker:
            self.stop()
            self.worker.wait()
        event.accept()

    def eventFilter(self, watched, event):
        if event.type() == QEvent.Type.MouseButtonPress and event.button() == Qt.MouseButton.LeftButton:
            table = self.views[self.tabs.currentIndex()]
            blank = watched is table.viewport() and not table.itemAt(event.position().toPoint())
            if blank or watched in self.filter_widgets:
                for view in self.views:
                    view.deselect()
                if blank:
                    return True
        return super().eventFilter(watched, event)

    def switch_tab(self, index):
        self.tabs.widget(index).layout().insertWidget(0, self.filterbar)
        self.filterbar.show()
        self.selection()

    @property
    def current(self):
        return self.printers.get(self.views[self.tabs.currentIndex()].selected_ip)

    def selection(self):
        p = self.current
        self.visit.setEnabled(bool(p and p.url and not self.demo))
        self.print_action.setEnabled(p is not None)
        self.install.setEnabled(bool(p and not p.missing and not self.demo))
        self.export.setEnabled(bool(self.printers))
        self.details.display(p, self.lang)

    def matches(self, p):
        query = self.search.text().casefold().split()
        t = self.lang
        text = " ".join((p.name, p.brand, p.model, p.ip, p.location, p.serial, t(p.status),
                         t.summary(p), t.ink_text(p), *(t.label(s) for s in p.supplies))).casefold()
        state = (True, bool(p.alerts or p.missing), p.severity >= 2 and not p.missing, p.missing)
        return state[self.filter.currentIndex()] and all(word in text for word in query)

    def render(self):
        selected, scroll = [], []
        for view in self.views:
            selected.append(view.selected_ip)
            scroll.append((view.verticalScrollBar().value(), view.horizontalScrollBar().value()))
            view.blockSignals(True)
            view.setUpdatesEnabled(False)
            view.setSortingEnabled(False)
            view.clear()
        visible = [p for p in self.printers.values() if self.matches(p)]
        for p in visible:
            add_rows(self.views, p, self.lang)
        for i, view in enumerate(self.views):
            view.setSortingEnabled(True)
            n = view.topLevelItemCount()
            if n and view.auto_select:
                row = next((view.topLevelItem(j) for j in range(n)
                            if view.topLevelItem(j).ip == selected[i]), view.topLevelItem(0))
                view.setCurrentItem(row)
            view.verticalScrollBar().setValue(scroll[i][0])
            view.horizontalScrollBar().setValue(scroll[i][1])
            view.fit()
            view.blockSignals(False)
            view.setUpdatesEnabled(True)
            self.stacks[i].setCurrentIndex(0 if n else 1)
            self.tabs.setTabText(i, f"{self.lang(self.tabspec[i][1])} ({n})")
            if not self.printers:
                if self.worker:
                    message = "Printers zoeken…"
                elif not self.network.currentData() and not self.demo:
                    message = "Verbind met je lokale netwerk en druk op F5 om te scannen."
                elif not self.started and not self.demo:
                    message = "Kies een netwerk en druk op F5 om te scannen."
                else:
                    message = ("Geen printers gevonden.\nControleer het gekozen netwerk en de "
                               "SNMP-instellingen of vul het IP-adres van de printer in.")
            elif not visible:
                message = "Geen printers die aan het filter voldoen."
            else:
                message = ("", "Deze printers melden geen verbruiksniveaus.", "Geen meldingen.")[i]
            self.messages[i].setText(self.lang(message))
        n = len(visible)
        label = "1 printer" if n == 1 else f"{n} printers"
        if n != len(self.printers):
            label = self.lang("{} van {} printers", n, len(self.printers))
        problems = sum(bool(p.severity or p.missing) for p in visible)
        self.count.setText(label + "  ·  " + self.lang("{} met aandachtspunt", problems) if problems else label)
        self.selection()

    def open_current(self):
        if self.current:
            self.open_page(self.current.ip)

    def open_page(self, address, protocol=None):
        p = self.printers.get(address)
        if self.demo:
            self.show_status("Voorbeeldgegevens · Weblinks zijn uitgeschakeld")
            return
        if not p or not p.url:
            self.show_status("Geen bereikbare printerpagina op poort 443 of 80.")
            return
        url = f"{protocol}://{p.ip}/" if protocol in p.web else p.url
        launched = QDesktopServices.openUrl(QUrl(url))
        if not launched and sys.platform != "win32":
            launched, _ = QProcess.startDetached("xdg-open", [url])
        if not launched:
            self.show_status("Kon de standaardbrowser niet openen.")
        else:
            self.show_status("Geopend in de standaardbrowser  ·  {}", url)

    def context(self, view, point):
        row = view.itemAt(point)
        if not row:
            return
        view.setCurrentItem(row)
        p = self.printers[row.ip]
        menu = QMenu(self)
        if p.url and not self.demo:
            for protocol in p.web:
                a = menu.addAction(icon("external-link"), self.lang("Openen via {}", protocol.upper()))
                a.triggered.connect(lambda _, s=protocol: self.open_page(p.ip, s))
            menu.addSeparator()
        menu.addAction(icon("edit-copy"), self.lang("IP-adres kopiëren"),
                       lambda: QApplication.clipboard().setText(p.ip))
        if hasattr(row, "alert"):
            details = menu.addAction(icon("data-information"), self.lang("Details tonen"), lambda: self.show_row_alert(row))
            menu.setDefaultAction(details)
        elif any(p.properties(self.lang).values()):
            menu.addAction(icon("document-properties"), self.lang("Eigenschappen…"),
                           lambda: self.details.show_properties(p, self.lang))
        menu.addAction(self.dock.toggleViewAction())
        menu.addAction(self.print_action)
        menu.addAction(self.install)
        menu.exec(view.viewport().mapToGlobal(point))
        menu.deleteLater()

    def show_row_alert(self, row, _=0):
        self.show_alert(self.printers[row.ip], *row.alert)

    def show_alert(self, p, severity, message):
        open_page = (lambda: self.open_page(p.ip)) if p.url and not self.demo else None
        dialog = AlertDialog(self, p, severity, message, self.lang, open_page)
        dialog.exec()
        dialog.deleteLater()

    def test_page(self):
        if self.current:
            dialog = PrintPage(self)
            dialog.exec()
            dialog.deleteLater()

    def install_printer(self):
        p = self.current
        if not p or p.missing or self.demo:
            return
        if sys.platform == "win32":
            # Windows chooses and downloads the driver in its own wizard.
            QApplication.clipboard().setText(p.ip)
            started, _ = QProcess.startDetached("rundll32.exe", ["printui.dll,PrintUIEntry", "/il"])
            self.show_status("IP-adres {} gekopieerd. Kies in het Windows-venster voor een TCP/IP-adres." if started
                             else "Kon het Windows-venster niet openen. IP-adres {} is gekopieerd.", p.ip)
            return
        dialog = InstallPrinter(self, p)
        if dialog.exec():
            self.show_status("{} is geïnstalleerd als {}", p.name, dialog.installed)
        dialog.deleteLater()

    def save(self):
        path, _ = QFileDialog.getSaveFileName(self, self.lang("Printeroverzicht exporteren"),
                                              "printers.csv", self.lang("CSV-bestand (*.csv)"))
        if path:
            try:
                export_csv(path, [p for p in self.printers.values() if self.matches(p)], self.lang.code)
                self.show_status("Overzicht opgeslagen in {}", path)
            except OSError as exc:
                QMessageBox.warning(self, self.lang("Exporteren mislukt"), str(exc))

    def help(self):
        if self.manual is None:
            self.manual = Manual(self.lang)
            self.destroyed.connect(self.manual.deleteLater)
        if self.manual.isMinimized():
            self.manual.showNormal()
        self.manual.show()
        self.manual.raise_()
        self.manual.activateWindow()

    def about(self):
        dialog = AboutDialog(self)
        dialog.exec()
        dialog.deleteLater()
