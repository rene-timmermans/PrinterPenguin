"""Dialog that adds the selected printer to the system."""
import socket

from PySide6.QtCore import QProcess, QProcessEnvironment, QThread, QTimer
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout, QLineEdit,
    QSizePolicy, QVBoxLayout,
)

from . import queues
from .widgets import plain

CHOOSE_PPD = "ppd"


class Connection(QThread):
    def __init__(self, ip, port, parent):
        super().__init__(parent)
        self.ip, self.port, self.reachable = ip, port, False

    def run(self):
        try:
            with socket.create_connection((self.ip, self.port), timeout=3):
                self.reachable = True
        except OSError:
            pass


class InstallPrinter(QDialog):
    # pkexec shows the password window of the desktop. The app itself stays unprivileged.
    elevate = ("pkexec",)

    def __init__(self, parent, p):
        super().__init__(parent)
        self.p, self.t = p, parent.lang
        t = self.t
        self.queues, self.process, self.installed, self.ppd = {}, None, "", ""
        self.connection = None
        self.setWindowTitle(t("Printer installeren"))
        self.setMinimumWidth(520)
        layout = QVBoxLayout(self)
        title = plain("  ·  ".join(filter(None, (" ".join(filter(None, (p.brand, p.model))) or p.name, p.ip))))
        font = title.font()
        font.setBold(True)
        title.setFont(font)
        layout.addWidget(title)
        form = QFormLayout()
        # Breeze keeps fields at their initial size, but the drivers are added later.
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        layout.addLayout(form)
        self.name = QLineEdit()
        self.name.setMaxLength(127)
        form.addRow(t("Naam van de wachtrij"), self.name)
        self.location = QLineEdit(p.location)
        self.location.setMaxLength(127)
        form.addRow(t("Locatie"), self.location)
        self.driver = QComboBox()
        self.driver.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.driver.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.driver.setMinimumContentsLength(40)
        form.addRow("Driver", self.driver)
        form.addRow(t("Verbinding"), plain(queues.device_uri(p)))
        self.default = QCheckBox(t("Instellen als mijn standaardprinter"))
        form.addRow("", self.default)
        self.note = plain()
        self.note.setWordWrap(True)
        layout.addWidget(self.note)
        self.message = plain()
        self.message.setWordWrap(True)
        layout.addWidget(self.message)
        self.buttons = QDialogButtonBox()
        self.close_button = self.buttons.addButton(t("Annuleren"), QDialogButtonBox.ButtonRole.RejectRole)
        self.install = self.buttons.addButton(t("Installeren"), QDialogButtonBox.ButtonRole.AcceptRole)
        self.buttons.accepted.connect(self.start)
        self.buttons.rejected.connect(self.reject)
        layout.addWidget(self.buttons)
        self.name.textChanged.connect(self.check)
        self.driver.activated.connect(self.driver_chosen)
        self.driver.currentIndexChanged.connect(self.check)
        self.set_busy(True, "Printerdrivers zoeken…")
        self.run("lpstat", ["-v"], self.queues_read)

    def run(self, name, arguments, done, elevate=False, timeout=20):
        """Run without a shell. done receives (exit code, output, errors)."""
        program = queues.tool(name)
        prefix = [queues.tool(item) for item in self.elevate] if elevate else []
        if not program or not all(prefix):
            QTimer.singleShot(0, self, lambda: done(-1, "", self.t("{} is niet gevonden.", name if not program else "pkexec")))
            return
        command = [*prefix, program, *arguments]
        process = QProcess(self)
        environment = QProcessEnvironment.systemEnvironment()
        environment.insert("LC_ALL", "C")
        process.setProcessEnvironment(environment)
        self.process = process

        def finished(code, status):
            self.process = None
            output = bytes(process.readAllStandardOutput()).decode("utf-8", "replace")
            errors = bytes(process.readAllStandardError()).decode("utf-8", "replace").strip()
            process.deleteLater()
            done(code if status == QProcess.ExitStatus.NormalExit else -1, output, errors)
        process.finished.connect(finished)
        process.start(command[0], command[1:])
        process.closeWriteChannel()
        if not elevate:  # Leave time to enter a password
            QTimer.singleShot(timeout * 1000, process, process.kill)

    def queues_read(self, code, output, errors):
        self.queues = queues.parse_queues(output)
        self.name.setText(queues.queue_name(self.p.name if self.p.name != self.p.ip else self.p.model or self.p.ip,
                                            self.queues))
        self.run("lpinfo", ["-m"], self.drivers_read)

    def drivers_read(self, code, output, errors):
        t = self.t
        found = queues.matching_drivers(self.p, output)
        self.driver.blockSignals(True)
        if queues.ipp_uri(self.p):
            self.driver.addItem(t("Zonder driver via IPP (aanbevolen)"), queues.DRIVERLESS)
        elif not found:
            self.driver.addItem(t("Kies een driver…"), None)
        for driver in found:
            self.driver.addItem(driver.label, driver.model)
        self.driver.addItem(t("PPD-bestand kiezen…"), CHOOSE_PPD)
        self.driver.addItem(t("Geen driver: gegevens onbewerkt doorsturen"), queues.RAW)
        self.driver.blockSignals(False)
        self.fit_drivers()
        notes = []
        existing = queues.queues_for(self.p, self.queues)
        if existing:
            notes.append(t("Deze printer is al geïnstalleerd als {}. Je voegt een extra wachtrij toe.", ", ".join(existing)))
        if not found and not queues.ipp_uri(self.p):
            notes.append(t("Er is geen passende driver gevonden. Installeer de driver van de fabrikant of kies een "
                           "PPD-bestand. Onbewerkt doorsturen werkt alleen met programma’s die de printertaal zelf "
                           "maken, zoals labelsoftware."))
        self.note.setText("\n\n".join(notes))
        self.set_busy(False, errors if code else "")

    def fit_drivers(self):
        """Show complete names in the list, also if one is wider than the dialog."""
        # Measure the text: the size hint of the list is too small in some styles.
        metrics = self.driver.fontMetrics()
        widest = max(metrics.horizontalAdvance(self.driver.itemText(i)) for i in range(self.driver.count()))
        self.driver.view().setMinimumWidth(min(widest + 60, 900))

    def driver_chosen(self, index):
        if self.driver.itemData(index) != CHOOSE_PPD:
            return
        path, _ = QFileDialog.getOpenFileName(self, self.t("PPD-bestand kiezen…"), "", "PPD (*.ppd *.ppd.gz *.PPD)")
        self.ppd = path
        self.driver.setItemText(index, path or self.t("PPD-bestand kiezen…"))
        self.driver.setToolTip(path)
        self.fit_drivers()
        self.check()

    def set_busy(self, busy, message=""):
        self.busy = busy
        for widget in (self.name, self.location, self.driver, self.default):
            widget.setEnabled(not busy)
        self.message.setText(self.t(message))
        self.check()

    def check(self):
        name = self.name.text()
        problem = ""
        if not self.busy and not queues.valid_name(name):
            problem = "Gebruik letters, cijfers, punten, streepjes en underscores, zonder spaties."
        elif name.lower() in map(str.lower, self.queues):
            problem = "Deze naam is al in gebruik."
        if not self.busy:
            self.message.setText(self.t(problem))
        choice = self.driver.currentData()
        self.install.setEnabled(not self.busy and not problem and bool(choice)
                                and (choice != CHOOSE_PPD or bool(self.ppd)))

    def start(self):
        self.set_busy(True, "Verbinding met de printer controleren…")
        # lpadmin would also accept an address that does not answer.
        port = int(queues.device_uri(self.p).split("/")[2].rpartition(":")[2])
        self.connection = Connection(self.p.ip, port, self)
        self.connection.finished.connect(self.connection_checked)
        self.connection.start()

    def connection_checked(self):
        if self.connection.reachable:
            self.add()
        else:
            self.set_busy(False)
            self.message.setText(self.t("De printer antwoordt niet op poort {}.", self.connection.port))

    def add(self):
        choice = self.driver.currentData()
        name = self.name.text()
        arguments = queues.install_command(
            self.p, name, "" if choice == CHOOSE_PPD else choice, self.ppd if choice == CHOOSE_PPD else "",
            " ".join(self.location.text().split()))
        self.set_busy(True, "Printer toevoegen. Vul zo nodig je wachtwoord in…")
        self.close_button.setEnabled(False)
        self.run("lpadmin", arguments, lambda *result: self.added(name, *result), elevate=True)

    def added(self, name, code, output, errors):
        self.close_button.setEnabled(True)
        if code:
            self.set_busy(False)
            # 126: password window closed, 127: not authorised
            self.message.setText(self.t("Geen toestemming gekregen. Er is niets geïnstalleerd.") if code in (126, 127)
                                 else self.t("Installeren mislukt.") + ("\n" + errors[-600:] if errors else ""))
            return
        self.installed = name
        if self.default.isChecked():
            self.run("lpoptions", ["-d", name], lambda *result: self.accept())
        else:
            self.accept()

    def reject(self):
        if not self.close_button.isEnabled():
            return  # Do not abandon lpadmin halfway
        if self.connection and self.connection.isRunning():
            self.connection.finished.disconnect()
            self.connection.wait()
        if self.process:
            self.process.finished.disconnect()
            self.process.kill()
            self.process.waitForFinished(1000)
        super().reject()
