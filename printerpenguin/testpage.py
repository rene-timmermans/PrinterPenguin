"""One vector test sheet, shared by preview, PDF, IPP and the system spooler."""
import asyncio
from datetime import datetime
import ssl

from PySide6.QtCore import QBuffer, QIODevice, QRectF, QSaveFile, Qt, QThread
from PySide6.QtGui import QColor, QFont, QImage, QPageSize, QPainter, QPdfWriter, QPen
from PySide6.QtPrintSupport import QPrinter, QPrinterInfo, QPrintDialog
from PySide6.QtWidgets import (
    QApplication, QDialog, QFileDialog, QHBoxLayout, QLabel, QMessageBox, QPushButton,
    QSizePolicy, QVBoxLayout,
)

from . import __version__, printjob, queues
from .widgets import icon, plain


def job_title(t):
    return "PrinterPenguin — " + t("Testpagina")


def draw_page(device, p, t, route, driver, protocol, printer=None, jpeg=False):
    portrait = t("Staand")
    if printer is None:
        paper = f"A4 · 210 × 297 mm · {portrait}"
        output = "JPEG · RGB · 300 dpi" if jpeg else "PDF · RGB · " + t("Vectoren")
        copies = "1"
    else:
        layout = printer.pageLayout()
        mm = layout.fullRect(layout.Unit.Millimeter)
        orientation = portrait if mm.height() >= mm.width() else t("Liggend")
        paper = f"{layout.pageSize().name()} · {mm.width():.0f} × {mm.height():.0f} mm · {orientation}"
        mode = t("Kleur") if printer.colorMode() == QPrinter.ColorMode.Color else t("Grijstinten")
        sides = {QPrinter.DuplexMode.DuplexNone: t("Enkelzijdig"),
                 QPrinter.DuplexMode.DuplexLongSide: t("Lange zijde"),
                 QPrinter.DuplexMode.DuplexShortSide: t("Korte zijde")}.get(printer.duplex(), t("Automatisch"))
        output = f"{mode} · {printer.resolution()} dpi · {sides}"
        copies = str(printer.copyCount())
    rows = [
        ("Geselecteerde printer", f"{p.name} · {p.ip}"),
        ("Model", " ".join(filter(None, (p.brand, p.model))) or "—"),
        ("Afdrukdoel", route),
        ("Driver", driver),
        ("Protocol", protocol),
        ("Document", job_title(t)),
        ("Datum en tijd", datetime.now().astimezone().strftime("%Y-%m-%d   %H:%M:%S   %z")),
        ("Papier", paper),
        ("Uitvoer", output),
        ("Pagina’s / exemplaren", "1 / " + copies),
    ]
    painter = QPainter()
    if not painter.begin(device):
        return False
    try:
        painter.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        scale = min(device.width() / 800, device.height() / 1131)
        painter.translate((device.width()-800*scale)/2, (device.height()-1131*scale)/2)
        painter.scale(scale, scale)
        dark, muted, accent = "#172232", "#49596a", "#6a2489"

        def text(x, y, width, value, size=17, color=dark, bold=False, center=False):
            font = QFont(QApplication.font())
            font.setPixelSize(size)
            font.setBold(bold)
            painter.setFont(font)
            painter.setPen(QColor(color))
            align = Qt.AlignmentFlag.AlignHCenter if center else Qt.AlignmentFlag.AlignLeft
            line = painter.fontMetrics().elidedText(value, Qt.TextElideMode.ElideMiddle, width)
            painter.drawText(QRectF(x, y, width, size*1.65), align | Qt.AlignmentFlag.AlignVCenter, line)

        logo = QApplication.windowIcon().pixmap(512, 512)
        painter.drawPixmap(48, 47, 105, 105, logo)
        text(176, 47, 580, "PrinterPenguin", 36, dark, True)
        text(178, 103, 570, t("Testpagina") + "   /   " + __version__, 22, accent, True)
        painter.fillRect(48, 180, 704, 3, QColor(accent))
        text(48, 200, 700, t("Afdrukopdracht"), 23, dark, True)
        for i, (label, value) in enumerate(rows):
            y = 250 + i*33
            if i % 2 == 0:
                painter.fillRect(48, y-3, 704, 33, QColor("#f0f3f6"))
            text(59, y, 227, t(label), 16, muted, True)
            text(295, y, 447, value, 16)

        text(48, 593, 700, t("Kleur en grijstinten"), 23, dark, True)
        colors = ("#00ffff", "#ff00ff", "#ffff00", "#000000", "#ff0000", "#00ff00", "#0000ff", "#808080")
        for i, color in enumerate(colors):
            x = 48 + i*89
            painter.fillRect(x, 653, 81, 65, QColor(color))
            text(x, 720, 81, "CMYKRGB"[i] if i < 7 else t("Grijs"), 16, muted, True, True)
        for i in range(11):
            x = 48 + i*64
            gray = round(255*(10-i)/10)
            painter.fillRect(x, 774, 64, 46, QColor(gray, gray, gray))
            text(x, 823, 64, f"{i*10}%", 14, muted, center=True)
        painter.setPen(QColor("#b2bac2"))
        painter.drawRect(48, 774, 704, 46)
        text(48, 874, 700, t("Lijnen en tekst"), 23, dark, True)
        for i, weight in enumerate((0.4, 0.8, 1.2, 1.6)):
            painter.setPen(QPen(QColor("#000000"), weight))
            x = 48 + i*180
            for n in range(20):
                painter.drawLine(x+n*4, 940, x+n*4, 990)
            for n in range(13):
                painter.drawLine(x+87, 941+n*4, x+163, 941+n*4)
        for y, size in ((1012, 12), (1044, 17)):
            text(48, y, 704, "Aa Bb Cc Dd Ee Ff Gg Hh  ·  0123456789  ·  € & @ % + − =  ·  Å é ñ ü", size, "#000000")
    finally:
        ok = painter.end()
    return ok


def pdf(p, t, route="PDF", driver="—", protocol="—"):
    buffer = QBuffer()
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    writer = QPdfWriter(buffer)
    writer.setTitle(job_title(t))
    writer.setCreator("PrinterPenguin " + __version__)
    writer.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
    writer.setPageMargins(writer.pageLayout().minimumMargins())
    ok = draw_page(writer, p, t, route, driver, protocol)
    del writer
    return bytes(buffer.data()) if ok else b""


def direct_document(p, t):
    # The app sends a finished document, so no driver is involved.
    job = (p.print_uri, t("Geen, rechtstreeks verzonden"),
           f"IPP {p.ipp_version[0]}.{p.ipp_version[1]}" + (" · TLS" if p.print_uri.startswith("ipps:") else ""))
    if p.print_format == "application/pdf":
        return pdf(p, t, *job)
    if p.print_format != "image/jpeg":
        return b""
    image = QImage(2480, 3508, QImage.Format.Format_RGB32)
    image.setDotsPerMeterX(11811)
    image.setDotsPerMeterY(11811)
    image.fill(Qt.GlobalColor.white)
    buffer = QBuffer()
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    if draw_page(image, p, t, *job, jpeg=True) and image.save(buffer, "JPEG", 97):
        return bytes(buffer.data())
    return b""


def queue_job(name, t):
    """Destination, driver and protocol of the queue chosen in the print dialog."""
    unknown = t("Onbekend")
    return (name, QPrinterInfo.printerInfo(name).makeAndModel() or unknown,
            queues.protocol(queues.queue_uri(name)) or unknown)


class Preview(QLabel):
    def __init__(self, p, t):
        super().__init__()
        self.setMinimumSize(260, 360)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.image = QImage(1200, 1697, QImage.Format.Format_RGB32)
        self.image.fill(Qt.GlobalColor.white)
        later = t("Bekend na het kiezen van een wachtrij")
        draw_page(self.image, p, t, t("Afdrukvoorbeeld"), later, later)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        size = self.image.size().scaled(self.size(), Qt.AspectRatioMode.KeepAspectRatio)
        page = self.rect()
        page.setSize(size)
        page.moveCenter(self.rect().center())
        painter.drawImage(page, self.image)
        painter.end()


class SendJob(QThread):
    def __init__(self, p, document, t):
        super().__init__()
        self.p, self.document, self.t = p, document, t
        self.error = t("Geen bevestiging ontvangen. Controleer de wachtrij vóór je opnieuw afdrukt.")

    def run(self):
        try:
            status = asyncio.run(printjob.submit(self.p, self.document, job_title(self.t), self.t.code))
            self.error = "" if status <= 0xff else self.t("Printer weigert de opdracht (IPP {}).", f"0x{status:04x}")
        except ssl.SSLCertVerificationError:
            self.error = self.t("Certificaat niet vertrouwd. Gebruik het afdrukvenster van het systeem.")
        except (OSError, ValueError, EOFError, asyncio.LimitOverrunError):
            pass


class PrintPage(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.p, self.t = p, t = parent.current, parent.lang
        self.job = None
        self.setWindowTitle(job_title(t))
        layout = QVBoxLayout(self)
        self.preview = Preview(p, t)
        layout.addWidget(self.preview, 1)
        self.hint = plain(t("Voorbeeldgegevens") if parent.demo else
                          t("Kies in het afdrukvenster de wachtrij voor {} ({}).", p.name, p.ip))
        self.hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.hint.setWordWrap(True)
        layout.addWidget(self.hint)
        self.actions = QHBoxLayout()
        layout.addLayout(self.actions)

        def button(symbol, title, action):
            btn = QPushButton(icon(symbol), t(title))
            btn.setAutoDefault(False)
            btn.clicked.connect(action)
            self.actions.addWidget(btn)
            return btn

        button("document-save", "PDF opslaan…", self.save)
        self.actions.addStretch()
        if not parent.demo:
            if p.print_uri and not p.missing and p.accepting is not False:
                button("printer", "Rechtstreeks afdrukken…", self.direct)
            button("document-print", "Afdrukken…", self.system)
        button("window-close", "Sluiten", self.reject)
        self.resize(690, min(860, self.screen().availableGeometry().height()-85))

    def save(self):
        path, _ = QFileDialog.getSaveFileName(self, self.t("PDF opslaan…"), "PrinterPenguin.pdf", "PDF (*.pdf)")
        if not path:
            return
        dest = QSaveFile(path)
        data = pdf(self.p, self.t)
        if not data or not dest.open(QIODevice.OpenModeFlag.WriteOnly) or dest.write(data) != len(data) or not dest.commit():
            QMessageBox.warning(self, self.windowTitle(), self.t("PDF opslaan mislukt."))

    def system(self):
        t = self.t
        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        for queue in QPrinterInfo.availablePrinterNames():
            if queue.casefold() == self.p.name.casefold():
                printer.setPrinterName(queue)
                break
        printer.setDocName(job_title(t))
        dialog = QPrintDialog(printer, self)
        dialog.setMinMax(1, 1)
        if dialog.exec():
            job = ("PDF", "—", "—") if printer.outputFileName() else queue_job(printer.printerName(), t)
            if draw_page(printer, self.p, t, *job, printer):
                self.accept()
            else:
                QMessageBox.warning(self, self.windowTitle(), t("Afdrukken mislukt."))

    def direct(self):
        p, t = self.p, self.t
        fmt = "JPEG" if p.print_format == "image/jpeg" else "PDF"
        info = t("Eén A4-testpagina als {} naar {} sturen?", fmt, p.print_uri)
        if p.print_uri.startswith("ipp:"):
            info += "\n" + t("Deze IPP-verbinding is onversleuteld.")
        response = QMessageBox.question(self, self.windowTitle(), info, defaultButton=QMessageBox.StandardButton.No)
        if response != QMessageBox.StandardButton.Yes:
            return
        data = direct_document(p, t)
        if not data:
            QMessageBox.warning(self, self.windowTitle(), t("Afdrukken mislukt."))
            return
        self.hint.setText(t("Testpagina verzenden…"))
        self.setEnabled(False)
        self.job = SendJob(p, data, t)
        self.job.finished.connect(self.finished_job)
        self.job.start()

    def reject(self):
        if not self.job:
            super().reject()

    def finished_job(self):
        error = self.job.error
        self.job.deleteLater()
        self.job = None
        self.setEnabled(True)
        if error:
            self.hint.setText(error)
        else:
            QMessageBox.information(self, self.windowTitle(), self.t("De printer heeft de opdracht aangenomen."))
            self.accept()
