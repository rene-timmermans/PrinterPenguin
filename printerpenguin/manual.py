"""Searchable offline reader for the same guides as the project page."""
from bisect import bisect_right
from pathlib import Path
import re
import sys

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QColor, QDesktopServices, QKeySequence, QShortcut, QTextCursor
from PySide6.QtWidgets import (
    QDialog, QDialogButtonBox, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QTextBrowser, QTextEdit, QVBoxLayout,
)


def manual_path(code):
    if getattr(sys, "frozen", False):
        name = "Guide.md" if code == "en" else "Handleiding.md"
        return Path(sys.executable).parent / name
    name = "guide.md" if code == "en" else "handleiding.md"
    return Path(__file__).resolve().parents[1] / "docs" / name


class Manual(QDialog):
    def __init__(self, language):
        super().__init__(None, Qt.WindowType.Window)
        self.setAttribute(Qt.WidgetAttribute.WA_QuitOnClose, False)
        self.resize(850, 680)
        self.setMinimumSize(520, 360)
        layout = QVBoxLayout(self)
        bar = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setClearButtonEnabled(True)
        bar.addWidget(self.search, 1)
        self.contents, self.previous, self.next = QPushButton(), QPushButton(), QPushButton()
        for button in (self.contents, self.previous, self.next):
            button.setAutoDefault(False)
            bar.addWidget(button)
        layout.addLayout(bar)
        self.browser = QTextBrowser()
        self.browser.setOpenLinks(False)
        self.browser.document().setDocumentMargin(16)
        layout.addWidget(self.browser, 1)
        self.status = QLabel()
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        box = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        self.close_button = box.button(QDialogButtonBox.StandardButton.Close)
        self.close_button.setAutoDefault(False)
        box.rejected.connect(self.close)
        layout.addWidget(box)

        self.index = -1
        self.contents.clicked.connect(lambda: self.go(-1))
        self.previous.clicked.connect(lambda: self.go(self.index - 1))
        self.next.clicked.connect(lambda: self.go(self.index + 1))
        self.search.textChanged.connect(self.highlight)
        self.search.returnPressed.connect(self.find)
        self.browser.anchorClicked.connect(self.open_link)
        self.reload(language)
        self.browser.verticalScrollBar().valueChanged.connect(self.track)
        for key, slot in (("Ctrl+F", self.focus_search), ("F3", self.find),
                          ("Shift+F3", lambda: self.find(-1))):
            QShortcut(QKeySequence(key), self, activated=slot)

    def reload(self, t):
        index = self.index
        self.t = t
        self.setWindowTitle(t("Handleiding") + " — PrinterPenguin")
        self.search.setPlaceholderText(t("Zoeken in de handleiding…"))
        self.search.setAccessibleName(self.search.placeholderText())
        self.contents.setText(t("Inhoud"))
        self.contents.setToolTip(t("Terug naar de inhoudsopgave"))
        self.previous.setText(t("Vorige"))
        self.previous.setToolTip(t("Vorig onderwerp"))
        self.next.setText(t("Volgende"))
        self.next.setToolTip(t("Volgend onderwerp"))
        self.close_button.setText(t("Sluiten"))
        markdown = manual_path(t.code).read_text(encoding="utf-8")
        # Replace GitHub navigation with a local index. Keep prose readable offline.
        body = markdown[markdown.index("\n## "):]
        body = re.sub(r"\[([^]]+)\]\((?!https?://)[^)]+\)", r"\1", body)
        topics = re.findall(r"^## (.+)$", body, re.MULTILINE)
        links = "\n".join(f"{i+1}. [{title}](#topic-{i})" for i, title in enumerate(topics))
        self.positions = []
        self.browser.setMarkdown(f"{markdown.splitlines()[0]}\n\n**{t('Inhoud')}**\n\n{links}\n\n{body}")
        block = self.browser.document().begin()
        while block.isValid():
            if block.blockFormat().headingLevel() == 2:
                self.positions.append(block.position())
            block = block.next()
        self.go(min(index, len(self.positions) - 1))
        self.highlight()

    def open_link(self, url):
        match = re.fullmatch(r"topic-([0-9]+)", url.fragment())
        if url.isRelative() and match:
            self.go(int(match[1]))
        elif url.scheme() in ("http", "https"):
            QDesktopServices.openUrl(url)

    def set_topic(self, index):
        self.index = index
        self.previous.setEnabled(index > 0)
        self.next.setEnabled(index + 1 < len(self.positions))

    def track(self):
        top = self.browser.cursorForPosition(QPoint(0, 0)).position()
        bar = self.browser.verticalScrollBar()
        if bar.maximum() and bar.value() == bar.maximum():
            self.set_topic(len(self.positions) - 1)
        else:
            self.set_topic(bisect_right(self.positions, top) - 1)

    def go(self, index):
        if not -1 <= index < len(self.positions):
            return
        cursor = QTextCursor(self.browser.document())
        cursor.setPosition(0 if index < 0 else self.positions[index])
        self.browser.setTextCursor(cursor)
        bar = self.browser.verticalScrollBar()
        bar.setValue(0 if index < 0 else bar.value() + self.browser.cursorRect(cursor).top() - 12)
        self.set_topic(index)
        self.match = None

    def focus_search(self):
        self.search.setFocus()
        self.search.selectAll()

    def highlight(self):
        term = self.search.text().strip()
        self.match = None
        self.matches = []
        cursor = self.browser.textCursor()
        cursor.clearSelection()
        self.browser.setTextCursor(cursor)
        if term:
            doc = self.browser.document()
            cursor = doc.find(term)
            while not cursor.isNull():
                selection = QTextEdit.ExtraSelection()
                selection.cursor = cursor
                selection.format.setBackground(QColor(246, 180, 0, 105))
                self.matches.append(selection)
                cursor = doc.find(term, cursor)
        self.browser.setExtraSelections(self.matches)
        if not term:
            self.status.setText(self.t("Ctrl+F zoeken · F3 volgende treffer · Shift+F3 vorige treffer"))
        elif self.matches:
            self.status.setText(self.t("Aantal treffers: {}", len(self.matches)))
        else:
            self.status.setText(self.t("Geen treffers"))

    def find(self, direction=1):
        if not self.matches:
            self.focus_search()
            return
        count = len(self.matches)
        if self.match is None:
            self.match = 0 if direction == 1 else count - 1
        else:
            self.match = (self.match + direction) % count
        cursor = self.matches[self.match].cursor
        self.browser.setTextCursor(cursor)
        self.set_topic(bisect_right(self.positions, cursor.selectionStart()) - 1)
        self.status.setText(self.t("Treffer {} van {}", self.match + 1, count))
