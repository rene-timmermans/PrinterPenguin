"""About PrinterPenguin, using the same layout as the other desktop apps."""
from html import escape
import platform

import PySide6
from PySide6.QtCore import Qt, qVersion
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QApplication, QDialog, QDialogButtonBox, QHBoxLayout, QLabel, QVBoxLayout

from .i18n import Language

WEBSITE = "https://github.com/rene-timmermans/PrinterPenguin"


class AboutDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        name = QApplication.applicationName()
        version = QApplication.applicationVersion()
        self.setObjectName("aboutDialog")
        t = parent.lang if parent is not None else Language()
        self.setWindowTitle(t("Over {}", name))
        self.setWindowIcon(QApplication.windowIcon())

        layout = QVBoxLayout(self)
        top = QHBoxLayout()
        self.mascot = QLabel(self)
        self.mascot.setObjectName("AboutMascot")
        self.mascot.setPixmap(self.windowIcon().pixmap(96, 96))
        self.mascot.setAlignment(Qt.AlignmentFlag.AlignTop)
        top.addWidget(self.mascot)

        palette = self.palette()
        background = palette.window().color()
        text = palette.windowText().color()
        muted = QColor.fromRgbF(*(0.72 * fg + 0.28 * bg for fg, bg in
                                  zip(text.getRgbF()[:3], background.getRgbF()[:3])))
        link = "#79bfff" if background.lightness() < 128 else "#0057b8"
        components = t("Gebouwd met Python {}, Qt {} en PySide6 {}.",
                       platform.python_version(), qVersion(), PySide6.__version__)
        description = t("Bekijk de status en meldingen van je netwerkprinters en zie hoeveel inkt of toner er nog is.")
        licence = t("Vrije software onder de GNU General Public License, versie 3 of later.")
        self.description = QLabel(self)
        self.description.setObjectName("aboutText")
        self.description.setText(
            f"<h2 style='margin:0'>{escape(name)} {escape(version)}</h2>"
            f"<p>{description}</p>"
            f"<p><b>{t('Gemaakt door')}</b><br>René Timmermans<br>{t('met Codex (OpenAI)')}</p>"
            f"<p><b>{t('Licentie')}</b><br>{licence}</p>"
            f"<p><b>Website</b><br><a style='color:{link}' href='{WEBSITE}'>{WEBSITE}</a></p>"
            f"<p style='color:{muted.name()}'>{escape(components)}</p>")
        self.description.setWordWrap(True)
        self.description.setMinimumWidth(420)
        self.description.setOpenExternalLinks(True)
        self.description.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
        top.addWidget(self.description, 1)
        layout.addLayout(top)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok, self)
        buttons.accepted.connect(self.accept)
        layout.addWidget(buttons)
