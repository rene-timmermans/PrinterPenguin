from html import escape
from ipaddress import IPv4Address

from PySide6.QtCore import Qt, QRectF, QSize, Signal
from PySide6.QtGui import QIcon, QPainter, QColor, QPalette, QFont
from PySide6.QtWidgets import (
    QAbstractItemView, QApplication, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFormLayout, QGridLayout,
    QHBoxLayout, QLabel, QLineEdit, QProgressBar, QPushButton, QScrollArea, QSizePolicy,
    QSpinBox, QStyledItemDelegate, QStyle, QStyleOptionViewItem, QTreeWidget, QTreeWidgetItem,
    QVBoxLayout, QWidget,
)

from .model import COLORS


def icon(name):
    themed = QIcon.fromTheme(name)
    if not themed.isNull():
        return themed
    if name in ("printer", "help-about"):
        return QApplication.windowIcon()
    # Windows and minimal Linux desktops may not have a freedesktop icon theme.
    sp = QStyle.StandardPixmap
    fallback = {
        "view-refresh": sp.SP_BrowserReload,
        "media-playback-stop": sp.SP_MediaStop,
        "internet-web-browser": sp.SP_DriveNetIcon,
        "external-link": sp.SP_ArrowForward,
        "view-split-top-bottom": sp.SP_FileDialogDetailedView,
        "list-add": sp.SP_FileDialogNewFolder,
        "document-export": sp.SP_DialogSaveButton,
        "data-success": sp.SP_DialogApplyButton,
        "data-information": sp.SP_MessageBoxInformation,
        "data-warning": sp.SP_MessageBoxWarning,
        "dialog-warning": sp.SP_MessageBoxWarning,
        "data-error": sp.SP_MessageBoxCritical,
        "network-disconnect": sp.SP_DialogCancelButton,
        "help-contents": sp.SP_DialogHelpButton,
        "application-exit": sp.SP_DialogCloseButton,
    }
    return QApplication.style().standardIcon(fallback[name]) if name in fallback else themed


LEVEL_ICONS = ["data-information", "data-warning", "data-error"]
LEVEL_NAMES = ["Informatie", "Waarschuwing", "Storing"]


def plain(value=""):
    label = QLabel()
    label.setTextFormat(Qt.TextFormat.PlainText)
    label.setText(value)
    label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    return label


def status_icon(p):
    if p.missing or p.state == "Offline":
        return icon("network-disconnect")
    if p.severity or p.state == "Onbekend":
        return icon(LEVEL_ICONS[p.severity])
    return icon("data-success")


class Meter(QProgressBar):
    """Accessible numeric value with a palette-aware ink bar."""
    def __init__(self, supply, t):
        super().__init__()
        self.setRange(0, 100)
        self.setValue(supply.percent or 0)
        self.setAccessibleName(t(supply.color) or t.label(supply))
        self.setToolTip(f"<qt>{escape(t.label(supply))}  ·  {supply.format_reading(t)}</qt>")
        self.color = supply.color
        self.setMinimumWidth(55)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def sizeHint(self):
        return QSize(156, 16)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(1, (self.height() - 9) / 2, self.width() - 2, 9)
        painter.setPen(Qt.PenStyle.NoPen)
        bg = self.palette().color(QPalette.ColorRole.Text)
        bg.setAlpha(32)
        painter.setBrush(bg)
        painter.drawRoundedRect(r, 2, 2)
        if self.value():
            color = (QColor(COLORS[self.color][0]) if self.color in COLORS
                     else self.palette().color(QPalette.ColorRole.Highlight))
            if self.color == "Zwart" and self.palette().base().color().lightness() < 120:
                painter.setPen(self.palette().mid().color())
            r.setWidth(max(2, r.width() * self.value() / 100))
            painter.setBrush(color)
            painter.drawRoundedRect(r, 2, 2)
        painter.end()


class InkDelegate(QStyledItemDelegate):
    """Keep the text for accessibility, wrap photo inks onto a second line."""
    def sizeHint(self, option, index):
        size = super().sizeHint(option, index)
        readings = index.data(Qt.ItemDataRole.UserRole)
        if readings and len(readings) > 4:
            size.setHeight(2 * option.fontMetrics.height() + 10)
        return size

    def paint(self, painter, option, index):
        readings = index.data(Qt.ItemDataRole.UserRole)
        if not readings:
            super().paint(painter, option, index)
            return
        opt = QStyleOptionViewItem(option)
        self.initStyleOption(opt, index)
        opt.text = ""
        opt.widget.style().drawControl(QStyle.ControlElement.CE_ItemViewItem, opt, painter, opt.widget)
        painter.save()
        painter.setClipRect(opt.rect)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        selected = opt.state & QStyle.StateFlag.State_Selected
        text = opt.palette.highlightedText() if selected else opt.palette.text()
        lines = 2 if len(readings) > 4 else 1
        columns = (len(readings) + lines - 1) // lines
        height = opt.rect.height() // lines
        step = min(opt.fontMetrics.horizontalAdvance("100%") + (37 if lines > 1 else 23),
                   opt.rect.width() // columns)
        for i, (color, value) in enumerate(readings):
            line, column = divmod(i, columns)
            x = opt.rect.left() + 6 + step * column
            y = opt.rect.top() + height * line
            painter.setBrush(QColor(COLORS[color][0]))
            painter.setPen(opt.palette.base().color())
            painter.drawEllipse(QRectF(x, y + (height - 11) / 2, 11, 11))
            painter.setPen(text.color())
            painter.drawText(x+14, y, step-14, height,
                             Qt.AlignmentFlag.AlignVCenter, value)
        painter.restore()


class Row(QTreeWidgetItem):
    def __init__(self, printer, cells, numeric=None):
        super().__init__([value or "—" for value in cells])
        self.ip = printer.ip
        self.numeric = numeric or {}
        self.setIcon(0, icon("printer"))
        for col, value in enumerate(cells):
            if value:
                self.setToolTip(col, f"<qt>{escape(value)}</qt>")

    def __lt__(self, other):
        col = self.treeWidget().sortColumn()
        if col in self.numeric and col in other.numeric:
            return self.numeric[col] < other.numeric[col]
        return self.text(col).casefold() < other.text(col).casefold()


class Table(QTreeWidget):
    openRequested = Signal(str)

    def __init__(self, columns):
        super().__init__()
        self.headers = [name for name, _ in columns]
        self.setHeaderLabels(self.headers)
        self.setRootIsDecorated(False)
        self.setAlternatingRowColors(True)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.header().setSectionsMovable(True)
        for i, (_, size) in enumerate(columns):
            self.setColumnWidth(i, size)
        self.setSortingEnabled(True)
        self.sortByColumn(0, Qt.SortOrder.AscendingOrder)
        self.auto_select = True
        self.itemSelectionChanged.connect(self._selection_changed)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)

    def _selection_changed(self):
        # Signals are blocked while rebuilding the rows. Remember a user's
        # empty selection even if a filter temporarily hides all the rows.
        self.auto_select = bool(self.selectedItems())

    def deselect(self):
        self.auto_select = False
        self.selectionModel().clear()

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter) and self.selected_ip:
            self.openRequested.emit(self.selected_ip)
            return
        super().keyPressEvent(event)

    def add(self, p, row):
        if p.missing:
            for i in range(row.columnCount()):
                row.setForeground(i, self.palette().brush(QPalette.ColorGroup.Disabled,
                                                          QPalette.ColorRole.Text))
        self.addTopLevelItem(row)

    @property
    def selected_ip(self):
        rows = self.selectedItems()
        return rows[0].ip if rows else ""


def tables():
    overview = Table([("Printer", 192), ("Status", 147), ("Merk", 89), ("Model", 149),
                      ("IP-adres", 125), ("Toner / inkt", 242), ("Web", 76), ("Meldingen", 168)])
    overview.setItemDelegateForColumn(5, InkDelegate(overview))
    return [
        overview,
        Table([("Printer", 218), ("IP-adres", 132), ("Type", 115), ("Kleur", 105),
               ("Niveau", 196), ("Resterend", 122), ("Omschrijving", 245)]),
        Table([("Printer", 225), ("IP-adres", 140), ("Ernst", 165), ("Melding", 430),
               ("Laatst gezien", 132)]),
    ]


def add_rows(views, p, t):
    addr = int(IPv4Address(p.ip))
    time = p.seen.strftime("%H:%M:%S")
    web = p.web[0].upper() if p.url else ""
    minimum = min((s.percent for s in p.inks if s.percent is not None), default=-1)
    row = Row(p, [p.name, t(p.status), p.brand, p.model, p.ip, t.ink_text(p), web,
                  t.summary(p)], {4: addr, 5: minimum})
    if not p.missing and 0 < len(p.inks) <= 8 and all(
            s.color in COLORS and s.percent is not None for s in p.inks):
        row.setData(5, Qt.ItemDataRole.UserRole, [(s.color, s.reading) for s in p.inks])
    row.setIcon(1, status_icon(p))
    row.setSizeHint(0, QSize(0, 30))
    views[0].add(p, row)
    for s in p.supplies:
        level = s.percent if s.percent is not None else -1
        entry = Row(p, [p.name, p.ip, t(s.kind), t(s.color), "", s.format_reading(t), t.label(s)],
                    {1: addr, 4: level, 5: level})
        entry.setSizeHint(0, QSize(0, 28))
        views[1].add(p, entry)
        if level >= 0:
            entry.setText(4, "")
            views[1].setItemWidget(entry, 4, Meter(s, t))
    for severity, msg in ([(1, t.summary(p))] if p.missing else p.alerts):
        entry = Row(p, [p.name, p.ip, t(LEVEL_NAMES[severity]), t.alert(msg), time],
                    {1: addr, 2: severity, 4: p.seen})
        entry.setIcon(2, icon(LEVEL_ICONS[severity]))
        entry.setSizeHint(0, QSize(0, 28))
        views[2].add(p, entry)


class Details(QScrollArea):
    visit = Signal(str, str)

    def __init__(self):
        super().__init__()
        self.setWidgetResizable(True)
        self.setMinimumHeight(134)
        self.last = object()

    def sizeHint(self):
        return QSize(800, 212)

    def show_properties(self, p, t):
        dialog = QDialog(self)
        dialog.setWindowTitle(t("Eigenschappen van {}", p.name))
        layout = QVBoxLayout(dialog)
        header = QHBoxLayout()
        logo = QLabel()
        logo.setPixmap(icon("printer").pixmap(32, 32))
        header.addWidget(logo)
        title = plain(f"{p.name}  ·  {p.ip}")
        title.setWordWrap(True)
        font = title.font()
        font.setBold(True)
        title.setFont(font)
        header.addWidget(title, 1)
        layout.addLayout(header)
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
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.button(QDialogButtonBox.StandardButton.Close).setText(t("Sluiten"))
        buttons.rejected.connect(dialog.close)
        layout.addWidget(buttons)
        dialog.resize(700, min(600, 145 + form.rowCount() * 33))
        dialog.exec()
        dialog.deleteLater()

    def display(self, p, t):
        if self.last is p and self.language == t.code:
            return
        self.last = p
        self.language = t.code
        panel = QWidget()
        layout = QHBoxLayout(panel)
        layout.setContentsMargins(16, 8, 16, 10)
        layout.setSpacing(22)
        if not p:
            msg = plain(t("Selecteer een printer om de details te bekijken."))
            msg.setAlignment(Qt.AlignmentFlag.AlignCenter)
            layout.addWidget(msg)
            self.setWidget(panel)
            return
        identity = QGridLayout()
        identity.setVerticalSpacing(5)
        identity.setHorizontalSpacing(12)
        identity.setAlignment(Qt.AlignmentFlag.AlignVCenter)
        logo = QLabel()
        logo.setPixmap(icon("printer").pixmap(56, 56))
        identity.addWidget(logo, 0, 0, 3, 1)
        title = plain(p.name)
        font = QFont(title.font())
        font.setBold(True)
        font.setPointSizeF(max(11., font.pointSizeF() + 2))
        title.setFont(font)
        identity.addWidget(title, 0, 1)
        identity.addWidget(plain(" ".join(filter(None, (p.brand, p.model))) or p.ip), 1, 1)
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
        identity.addLayout(status, 2, 1)
        if p.url:
            actions = QGridLayout()
            actions.setHorizontalSpacing(6)
            actions.setVerticalSpacing(3)
            caption = plain(t("Printerpagina openen"))
            caption.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
            actions.addWidget(caption, 0, 0, 1, len(p.web))
            for col, protocol in enumerate(p.web):
                btn = QPushButton(icon("external-link"), protocol.upper())
                btn.clicked.connect(lambda _, s=protocol: self.visit.emit(p.ip, s))
                actions.addWidget(btn, 1, col)
                actions.setColumnStretch(col, 1)
            identity.addLayout(actions, 3, 1)
        else:
            message = t("Geen verbinding" if p.missing else "Geen webpagina gevonden")
            identity.addWidget(plain(message), 3, 1)
        identity.setColumnStretch(1, 1)
        layout.addLayout(identity, 3)
        info = QGridLayout()
        info.setAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
        info.setHorizontalSpacing(14)
        info.setVerticalSpacing(4)
        facts = p.highlights(t)
        rows = (len(facts) + 1) // 2 if len(facts) > 6 else len(facts)
        for i, (key, value) in enumerate(facts):
            group, row = divmod(i, rows)
            label = plain(t(key))
            info.addWidget(label, row, 2 * group, Qt.AlignmentFlag.AlignRight)
            info.addWidget(plain(value), row, 2 * group + 1)
        if any(p.properties(t).values()):
            properties = QPushButton(icon("document-properties"), t("Eigenschappen…"))
            properties.clicked.connect(lambda: self.show_properties(p, t))
            info.addWidget(properties, rows, 1, Qt.AlignmentFlag.AlignLeft)
        layout.addLayout(info, 3)
        levels = QGridLayout()
        levels.setHorizontalSpacing(10)
        levels.setVerticalSpacing(6)
        levels.setAlignment(Qt.AlignmentFlag.AlignVCenter)
        inks = p.inks
        supplies = inks or p.supplies
        waste = [s for s in p.supplies if s.waste] if inks else []
        # Two groups of inks leave room for the maintenance cartridge below.
        split = len(inks) > 4
        rows = (len(inks) + 1) // 2 if split else len(supplies)
        columns = 6 if split else 3
        levels.setColumnStretch(1, 1)
        if split:
            levels.setColumnStretch(4, 1)
        heading = plain(t("Toner en inkt" if inks and not waste else "Verbruiksartikelen")
                        + ("  ·  " + t("Laatste meting") if p.missing else ""))
        header_font = QFont(heading.font())
        header_font.setBold(True)
        heading.setFont(header_font)
        levels.addWidget(heading, 0, 0, 1, columns)
        if not supplies:
            levels.addWidget(plain(t("Geen niveaus gemeld")), 1, 0, 1, 3)
        for i, s in enumerate(supplies):
            group, row = divmod(i, rows)
            col = 3 * group
            levels.addWidget(plain((t(s.color) if s in inks else "") or t.label(s)), row + 1, col)
            if s.percent is not None:
                levels.addWidget(Meter(s, t), row + 1, col + 1)
            levels.addWidget(plain(s.format_reading(t)), row + 1, col + 2, Qt.AlignmentFlag.AlignRight)
        for row, s in enumerate(waste, rows + 1):
            span = 3 if split else 1
            levels.addWidget(plain(t.label(s)), row, 0, 1, span)
            if s.percent is not None:
                levels.addWidget(Meter(s, t), row, span, 1, columns - span - 1)
            levels.addWidget(plain(s.format_reading(t)), row, columns - 1, Qt.AlignmentFlag.AlignRight)
        if p.alerts and not p.missing:
            message = plain(t.alert(p.alerts[0][1]))
            message.setWordWrap(True)
            levels.addWidget(message, rows + len(waste) + 1, 0, 1, columns)
        layout.addLayout(levels, 4)
        self.setWidget(panel)


class Settings(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        t = parent.lang
        self.setWindowTitle(t("PrinterPenguin instellen"))
        self.setMinimumWidth(440)
        layout = QVBoxLayout(self)
        form = QFormLayout()
        layout.addLayout(form)
        self.language = QComboBox()
        self.language.addItem("Nederlands", "nl")
        self.language.addItem("English", "en")
        self.language.setCurrentIndex(self.language.findData(t.code))
        form.addRow(t("Taal / Language"), self.language)
        if not parent.demo:
            self.network_fields(form, layout, parent)
        self.error = plain()
        self.error.setWordWrap(True)
        layout.addWidget(self.error)
        buttons = QDialogButtonBox()
        buttons.addButton(t("Annuleren"), QDialogButtonBox.ButtonRole.RejectRole)
        buttons.addButton(t("Toepassen"), QDialogButtonBox.ButtonRole.AcceptRole)
        buttons.accepted.connect(self.validate)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def network_fields(self, form, layout, parent):
        t = parent.lang
        net = parent.network.currentData()
        self.scope = QLineEdit(parent.custom)
        self.scope.setPlaceholderText(str(net.scope()) if net else t("Actief lokaal netwerk"))
        form.addRow(t("IPv4-adressen of subnetten"), self.scope)
        self.version = QComboBox()
        self.version.addItems(["SNMPv1", "SNMPv2c", t("Uit")])
        self.version.setCurrentIndex(parent.version)
        form.addRow("SNMP", self.version)
        self.community = QLineEdit(parent.community)
        self.community.setEchoMode(QLineEdit.EchoMode.Password)
        self.community.setMaxLength(64)
        self.community.setEnabled(parent.version != 2)
        self.version.currentIndexChanged.connect(lambda i: self.community.setEnabled(i != 2))
        form.addRow(t("Leescommunity"), self.community)
        self.interval = QSpinBox()
        self.interval.setRange(1, 60)
        self.interval.setSuffix(" min")
        self.interval.setValue(parent.minutes)
        form.addRow(t("Automatische scan elke"), self.interval)
        self.scan_at_start = QCheckBox(t("Scannen bij het starten"))
        self.scan_at_start.setChecked(parent.scan_at_start)
        form.addRow("", self.scan_at_start)
        note = plain(t("Laat het bereik leeg voor het gekozen netwerk. Scheid meerdere bereiken met een "
                       "komma. Printers uit de printerwachtrijen van het systeem worden ook gecontroleerd. "
                       "De community blijft alleen in het geheugen. SNMPv1 en v2c versturen die als "
                       "leesbare tekst. Gebruik alleen een leescommunity op een vertrouwd netwerk."))
        note.setWordWrap(True)
        layout.addWidget(note)

    def validate(self):
        if self.parent().demo:
            self.accept()
            return
        t = self.parent().lang
        try:
            net = self.parent().network.currentData()
            if net:
                net.scope(self.scope.text().strip(), translate=t)
            if self.version.currentIndex() != 2 and not self.community.text():
                raise ValueError(t("Vul de leescommunity in of zet SNMP uit."))
        except ValueError as exc:
            self.error.setText(str(exc))
            return
        self.accept()
