"""The details panel with three collapsible sections, and the dialogs opened from it."""
from PySide6.QtCore import QEvent, QSize, Qt, Signal
from PySide6.QtGui import QAction, QFont
from PySide6.QtWidgets import (
    QDialog, QDialogButtonBox, QFormLayout, QGridLayout, QHBoxLayout, QLabel, QPushButton, QScrollArea,
    QSizePolicy, QStyle, QToolButton, QVBoxLayout, QWidget,
)

from .explain import explain
from .widgets import LEVEL_ICONS, LEVEL_NAMES, Meter, icon, plain, status_icon

# In the order on screen, with the stretch of each section.
SECTIONS = {"printer": ("Printer", 3), "facts": ("Information", 3), "supplies": ("Verbruiksartikelen", 4)}
MARGIN, SPACING = 16, 18


class Section(QWidget):
    """One part of the panel. Long values only wrap when it is the last section left."""

    def __init__(self, grid):
        super().__init__()
        self.grid = grid
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        # Centred with stretches: an aligned layout ignores the extra height of wrapped text.
        layout.addStretch()
        layout.addLayout(grid)
        layout.addStretch()
        self.long_labels = []
        self.wrap_column = None

    def text(self, value):
        label = plain(value)
        self.long_labels.append(label)
        return label

    def set_wrapped(self, wrapped):
        for label in self.long_labels:
            label.setWordWrap(wrapped)
        if self.wrap_column is not None:
            self.grid.setColumnStretch(self.wrap_column, int(wrapped))


class Facts(Section):
    """Names and values in two columns, or in one where that is all that fits."""

    def __init__(self, facts, t, button):
        grid = QGridLayout()
        grid.setColumnStretch(4, 1)
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(4)
        super().__init__(grid)
        self.rows = [(plain(t(key)), self.text(value)) for key, value in facts]
        self.button = button
        self.columns = 0
        self.arrange(2)

    def set_wrapped(self, wrapped):
        super().set_wrapped(wrapped)
        # Wrapped values use the full width. Otherwise the space stays on the right.
        self.grid.setColumnStretch(1, int(wrapped))
        self.grid.setColumnStretch(4, int(not wrapped))

    def arrange(self, columns):
        if len(self.rows) <= 6:
            columns = 1
        if columns == self.columns:
            return
        self.columns = columns
        grid = self.grid
        while grid.count():
            grid.takeAt(0)
        count = -(-len(self.rows) // columns)
        for i, (key, value) in enumerate(self.rows):
            group, row = divmod(i, count)
            grid.addWidget(key, row, 2 * group, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop)
            grid.addWidget(value, row, 2 * group + 1)
        if self.button:
            grid.addWidget(self.button, count, 1, Qt.AlignmentFlag.AlignLeft)


def printer_section(p, t, visit):
    grid = QGridLayout()
    section = Section(grid)
    grid.setVerticalSpacing(5)
    grid.setHorizontalSpacing(12)
    logo = QLabel()
    logo.setPixmap(icon("printer").pixmap(56, 56))
    grid.addWidget(logo, 0, 0, 3, 1)
    title = section.text(p.name)
    font = QFont(title.font())
    font.setBold(True)
    font.setPointSizeF(max(11., font.pointSizeF() + 2))
    title.setFont(font)
    grid.addWidget(title, 0, 1)
    grid.addWidget(section.text(" ".join(filter(None, (p.brand, p.model))) or p.ip), 1, 1)
    status = QHBoxLayout()
    status.setSpacing(6)
    symbol = QLabel()
    symbol.setPixmap(status_icon(p).pixmap(16, 16))
    status.addWidget(symbol)
    state = t(p.status)
    if p.severity and not p.missing and p.state not in ("Onbekend", p.status):
        state += "  ·  " + t(p.state)
    status.addWidget(plain(state))
    status.addStretch()
    grid.addLayout(status, 2, 1)
    if p.url:
        actions = QGridLayout()
        actions.setHorizontalSpacing(6)
        actions.setVerticalSpacing(3)
        caption = plain(t("Printerpagina openen"))
        caption.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        actions.addWidget(caption, 0, 0, 1, len(p.web) + 1)
        for col, protocol in enumerate(p.web):
            btn = QPushButton(icon("external-link"), protocol.upper())
            btn.clicked.connect(lambda _, s=protocol: visit(p.ip, s))
            actions.addWidget(btn, 1, col)
            btn.setMinimumWidth(110)
        actions.setColumnStretch(len(p.web), 1)
        grid.addLayout(actions, 3, 1)
    else:
        message = t("Geen verbinding" if p.missing else "Geen webpagina gevonden")
        grid.addWidget(plain(message), 3, 1)
    grid.setColumnStretch(1, 1)
    return section


def supplies_section(p, t, show_alert):
    grid = QGridLayout()
    section = Section(grid)
    section.wrap_column = 0
    grid.setHorizontalSpacing(10)
    grid.setVerticalSpacing(6)
    inks = p.inks
    supplies = inks or p.supplies
    waste = [s for s in p.supplies if s.waste] if inks else []
    # Two groups of inks leave room for the maintenance cartridge below.
    split = len(inks) > 4
    rows = (len(inks) + 1) // 2 if split else len(supplies)
    columns = 6 if split else 3
    grid.setColumnStretch(1, 1)
    if split:
        grid.setColumnStretch(4, 1)
    if p.missing and supplies:
        grid.addWidget(plain(t("Laatste meting")), 0, 0, 1, columns)
    if not supplies:
        grid.addWidget(plain(t("Geen niveaus gemeld")), 1, 0, 1, 3)
    for i, s in enumerate(supplies):
        group, row = divmod(i, rows)
        col = 3 * group
        grid.addWidget(section.text((t(s.color) if s in inks else "") or t.label(s)), row + 1, col)
        if s.percent is not None:
            grid.addWidget(Meter(s, t), row + 1, col + 1)
        grid.addWidget(plain(s.format_reading(t)), row + 1, col + 2, Qt.AlignmentFlag.AlignRight)
    for row, s in enumerate(waste, rows + 1):
        span = 3 if split else 1
        grid.addWidget(section.text(t.label(s)), row, 0, 1, span)
        if s.percent is not None:
            grid.addWidget(Meter(s, t), row, span, 1, columns - span - 1)
        grid.addWidget(plain(s.format_reading(t)), row, columns - 1, Qt.AlignmentFlag.AlignRight)
    if p.alerts and not p.missing:
        severity, message = p.alerts[0]
        line = QHBoxLayout()
        line.setSpacing(6)
        symbol = QLabel()
        symbol.setPixmap(icon(LEVEL_ICONS[severity]).pixmap(16, 16))
        line.addWidget(symbol)
        label = plain(t.alert(message))
        label.setMinimumWidth(min(label.sizeHint().width(), 220))
        label.setWordWrap(True)
        line.addWidget(label, 1)
        button = QPushButton(t("Explain…"))
        button.clicked.connect(lambda: show_alert(p, severity, message))
        line.addWidget(button)
        grid.addLayout(line, rows + len(waste) + 1, 0, 1, columns)
    return section


class Details(QWidget):
    """Shows as many sections as fit. The rest collapses to its title until there is room again."""
    visit = Signal(str, str)
    alertRequested = Signal(object, int, str)

    def __init__(self, preferences):
        super().__init__()
        self.preferences = preferences
        stored = str(preferences.value("collapsed_sections", "") or "").split("+")
        self.closed = {key for key in SECTIONS if key in stored}
        # What to keep when space runs out. A section that the user opens moves to the front.
        self.order = ["supplies", "printer", "facts"]
        self.sections = {}
        self.shown = []
        self.last = object()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self.bar = QWidget()
        titles = QHBoxLayout(self.bar)
        titles.setContentsMargins(MARGIN - 6, 4, MARGIN, 0)
        titles.setSpacing(6)
        self.toggles, self.buttons = {}, {}
        for key in SECTIONS:
            action = QAction(self)
            action.setCheckable(True)
            action.triggered.connect(lambda _, k=key: self.toggle(k))
            button = QToolButton()
            button.setAutoRaise(True)
            button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
            button.setDefaultAction(action)
            titles.addWidget(button)
            self.toggles[key], self.buttons[key] = action, button
        titles.addStretch()
        layout.addWidget(self.bar)
        self.area = QScrollArea()
        self.area.setWidgetResizable(True)
        self.area.setFrameShape(QScrollArea.Shape.NoFrame)
        self.area.setMinimumHeight(110)
        layout.addWidget(self.area, 1)

    @property
    def panel(self):
        return self.area.widget()

    def sizeHint(self):
        return QSize(800, 232)

    def toggle(self, key):
        if key in self.shown:
            self.closed.add(key)
        else:
            self.closed.discard(key)
            self.order.remove(key)
            self.order.insert(0, key)
        self.preferences.setValue("collapsed_sections", "+".join(k for k in SECTIONS if k in self.closed))
        self.reflow()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.reflow()

    def showEvent(self, event):
        super().showEvent(event)
        self.reflow()

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() in (QEvent.Type.FontChange, QEvent.Type.StyleChange):
            self.reflow()

    def fits(self, keys):
        # Always reserve the scroll bar, so its appearance cannot start another change.
        width = self.width() - self.style().pixelMetric(QStyle.PixelMetric.PM_ScrollBarExtent)
        need = 2 * MARGIN + SPACING * (len(keys) - 1)
        return need + sum(self.sections[key].minimumSizeHint().width() for key in keys) <= width

    def choose(self):
        """Pick the sections to show, in order of importance, and lay them out."""
        facts = self.sections["facts"]
        for section in self.sections.values():
            section.set_wrapped(False)
        shown = [key for key in self.order if key not in self.closed]
        while shown:
            facts.arrange(2)
            if self.fits(shown):
                break
            if "facts" in shown:
                facts.arrange(1)
                # One column is fine if it does not push values out of view.
                if self.fits(shown) and (len(shown) == 1
                                         or facts.minimumSizeHint().height() + 18 <= self.area.height()):
                    break
            if len(shown) == 1:
                self.sections[shown[0]].set_wrapped(True)
                break
            shown.pop()
        return shown

    def reflow(self):
        if self.sections:
            self.shown = self.choose()
            for key, section in self.sections.items():
                section.setVisible(key in self.shown)
            self.empty.setVisible(not self.shown)
        for key, action in self.toggles.items():
            visible = key in self.shown
            action.setEnabled(bool(self.sections))
            action.setChecked(visible)
            self.buttons[key].setArrowType(Qt.ArrowType.DownArrow if visible else Qt.ArrowType.RightArrow)
            if self.sections:
                action.setToolTip(self.lang(
                    "Collapse this section" if visible else "Show this section" if key in self.closed else
                    "Collapsed because the window is too narrow. Click to show this section first."))

    def display(self, p, t):
        for key, (title, _) in SECTIONS.items():
            self.toggles[key].setText(t(title))
        if self.last is p and self.lang.code == t.code:
            return
        self.last = p
        self.lang = t
        panel = QWidget()
        layout = QHBoxLayout(panel)
        layout.setContentsMargins(MARGIN, 8, MARGIN, 10)
        layout.setSpacing(SPACING)
        self.sections, self.shown = {}, []
        if p:
            button = None
            if any(p.properties(t).values()):
                button = QPushButton(icon("document-properties"), t("Eigenschappen…"))
                button.clicked.connect(lambda: self.show_properties(p, t))
            self.sections = {
                "printer": printer_section(p, t, self.visit.emit),
                "facts": Facts(p.highlights(t), t, button),
                "supplies": supplies_section(p, t, self.alertRequested.emit),
            }
            for key, section in self.sections.items():
                layout.addWidget(section, SECTIONS[key][1])
        self.empty = plain(t("All sections are collapsed. Click a title above to show a section." if p
                             else "Selecteer een printer om de details te bekijken."))
        self.empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty.setWordWrap(True)
        self.empty.setVisible(not p)
        layout.addWidget(self.empty)
        self.area.setWidget(panel)
        self.reflow()

    def show_properties(self, p, t):
        dialog = QDialog(self)
        dialog.setWindowTitle(t("Eigenschappen van {}", p.name))
        layout = QVBoxLayout(dialog)
        layout.addLayout(dialog_header("printer", f"{p.name}  ·  {p.ip}"))
        view = QScrollArea()
        view.setWidgetResizable(True)
        panel = QWidget()
        form = QFormLayout(panel)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        form.setHorizontalSpacing(15)
        form.setVerticalSpacing(9)
        form.setFormAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        for key, value in p.properties(t).items():
            if value:
                label = plain(value)
                label.setWordWrap(len(value) > 40)
                label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
                form.addRow(key, label)
        view.setWidget(panel)
        layout.addWidget(view)
        layout.addWidget(close_box(dialog, t))
        dialog.resize(700, min(600, 145 + form.rowCount() * 33))
        dialog.exec()
        dialog.deleteLater()


def dialog_header(symbol, text):
    header = QHBoxLayout()
    logo = QLabel()
    logo.setPixmap(icon(symbol).pixmap(32, 32))
    header.addWidget(logo)
    title = plain(text)
    title.setWordWrap(True)
    font = title.font()
    font.setBold(True)
    title.setFont(font)
    header.addWidget(title, 1)
    return header


def close_box(dialog, t):
    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
    buttons.button(QDialogButtonBox.StandardButton.Close).setText(t("Sluiten"))
    buttons.rejected.connect(dialog.close)
    return buttons


class AlertDialog(QDialog):
    """What an alert means, what to do about it and what the printer literally sent."""

    def __init__(self, parent, p, severity, message, t, open_page=None):
        super().__init__(parent)
        self.setWindowTitle(t("Alert details"))
        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        text = t.alert(message)
        layout.addLayout(dialog_header(LEVEL_ICONS[severity], text))
        grid = QGridLayout()
        grid.setHorizontalSpacing(15)
        grid.setVerticalSpacing(9)
        grid.setColumnStretch(1, 1)
        meaning, advice = explain(t, message)
        rows = [("Meaning", meaning), ("What you can do", advice), ("Printer", f"{p.name}  ·  {p.ip}"),
                ("Ernst", t(LEVEL_NAMES[severity])), ("Laatst gezien", p.seen.strftime("%H:%M:%S"))]
        original = p.alert_origin.get(message, "")
        if original and original != text:
            rows.append(("Sent by the printer", original))
        for i, (key, value) in enumerate(rows):
            top = Qt.AlignmentFlag.AlignTop
            grid.addWidget(plain(t(key)), i, 0, Qt.AlignmentFlag.AlignRight | top)
            label = plain(value)
            label.setWordWrap(True)
            label.setAlignment(top)
            grid.addWidget(label, i, 1)
        layout.addLayout(grid)
        layout.addStretch()
        buttons = close_box(self, t)
        if open_page:
            button = buttons.addButton(t("Printerpagina openen"), QDialogButtonBox.ButtonRole.ActionRole)
            button.setIcon(icon("external-link"))
            button.clicked.connect(open_page)
        layout.addWidget(buttons)
        self.setMinimumWidth(420)
        self.resize(580, layout.heightForWidth(580))
