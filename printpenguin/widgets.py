from html import escape
from ipaddress import IPv4Address

from PySide6.QtCore import Qt, QRectF, QSize, Signal
from PySide6.QtGui import QIcon, QPainter, QColor, QPalette
from PySide6.QtWidgets import (
    QAbstractItemView, QApplication, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFormLayout,
    QHBoxLayout, QLabel, QLineEdit, QProgressBar, QSizePolicy,
    QSpinBox, QStyledItemDelegate, QStyle, QStyleOptionViewItem, QTreeWidget, QTreeWidgetItem,
    QVBoxLayout,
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


class RowDelegate(QStyledItemDelegate):
    """Comfortable row height that leaves the width of the text available for fitting the columns."""
    def __init__(self, parent, height):
        super().__init__(parent)
        self.height = height

    def sizeHint(self, option, index):
        size = super().sizeHint(option, index)
        size.setHeight(max(self.height, size.height()))
        return size


class InkDelegate(RowDelegate):
    """Keep the text for accessibility, wrap photo inks onto a second line."""
    def sizeHint(self, option, index):
        size = super().sizeHint(option, index)
        readings = index.data(Qt.ItemDataRole.UserRole)
        if readings:
            lines, columns, step = self.grid(readings, option.fontMetrics)
            size.setWidth(columns * step + 12)
            if lines > 1:
                size.setHeight(2 * option.fontMetrics.height() + 10)
        return size

    @staticmethod
    def grid(readings, metrics):
        lines = 2 if len(readings) > 4 else 1
        return (lines, (len(readings) + lines - 1) // lines,
                metrics.horizontalAdvance("100%") + (37 if lines > 1 else 23))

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
        lines, columns, step = self.grid(readings, opt.fontMetrics)
        height = opt.rect.height() // lines
        step = min(step, opt.rect.width() // columns)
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
    """Fits its columns to the window.

    Each column has a title and a comfortable width. `flexible` gives the smallest width of columns
    with free text; the last of them takes the remaining space. `optional` lists the columns that
    disappear first when space runs out. The details panel shows the same values.
    """
    openRequested = Signal(str)

    def __init__(self, columns, flexible, optional):
        super().__init__()
        self.headers = [name for name, _ in columns]
        self.comfortable = [width for _, width in columns]
        self.flexible, self.optional = flexible, optional
        self.setItemDelegate(RowDelegate(self, 28))
        self.chosen = {}  # Widths set by the user.
        self.fitting = False
        self.setHeaderLabels(self.headers)
        self.setRootIsDecorated(False)
        self.setAlternatingRowColors(True)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.header().setSectionsMovable(True)
        self.header().setStretchLastSection(False)
        self.header().sectionResized.connect(self._resized)
        self.setSortingEnabled(True)
        self.sortByColumn(0, Qt.SortOrder.AscendingOrder)
        self.auto_select = True
        self.itemSelectionChanged.connect(self._selection_changed)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)

    def _resized(self, column, _, width):
        if not self.fitting and width:
            self.chosen[column] = width

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.fit()

    def fit(self):
        if self.fitting:
            return
        self.fitting = True
        try:
            self._fit(self.viewport().width())
        finally:
            self.fitting = False

    def _fit(self, room):
        count = self.columnCount()
        for i in range(count):
            self.setColumnHidden(i, False)
        full = [self.chosen.get(i, max(self.sizeHintForColumn(i), self.header().sectionSizeHint(i)))
                for i in range(count)]
        flexible = {i: low for i, low in self.flexible.items() if i not in self.chosen}
        widths = {i: min(full[i], self.comfortable[i]) if i in flexible else full[i] for i in range(count)}
        for i in self.optional:
            if sum(widths.values()) <= room:
                break
            # Keep the column that shows the sort order.
            if i != self.sortColumn():
                del widths[i]
                self.setColumnHidden(i, True)
        for i in reversed(flexible):
            if i in widths:
                shortage = max(0, sum(widths.values()) - room)
                widths[i] = max(min(widths[i], flexible[i]), widths[i] - shortage)
        # Spare room goes to clipped text first, then to comfortable widths, then to the last flexible column.
        for target in (full, self.comfortable):
            for i in widths:
                if i not in self.chosen:
                    widths[i] += max(0, min(target[i] - widths[i], room - sum(widths.values())))
        last = next((i for i in reversed(flexible) if i in widths), None)
        if last is not None:
            widths[last] += max(0, room - sum(widths.values()))
        for i, width in widths.items():
            self.header().resizeSection(i, width)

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
                      ("IP-adres", 125), ("Toner / inkt", 242), ("Web", 76), ("Meldingen", 168)],
                     {0: 110, 3: 90, 7: 110}, (6, 2, 3, 4))
    overview.setItemDelegateForColumn(5, InkDelegate(overview, 30))
    return [
        overview,
        Table([("Printer", 218), ("IP-adres", 132), ("Type", 115), ("Kleur", 105),
               ("Niveau", 196), ("Resterend", 122), ("Omschrijving", 245)],
              {0: 110, 4: 80, 6: 110}, (1, 2)),
        Table([("Printer", 225), ("IP-adres", 140), ("Ernst", 165), ("Melding", 430),
               ("Laatst gezien", 132)], {0: 110, 3: 160}, (1,)),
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
    views[0].add(p, row)
    for s in p.supplies:
        level = s.percent if s.percent is not None else -1
        entry = Row(p, [p.name, p.ip, t(s.kind), t(s.color), "", s.format_reading(t), t.label(s)],
                    {1: addr, 4: level, 5: level})
        views[1].add(p, entry)
        if level >= 0:
            entry.setText(4, "")
            views[1].setItemWidget(entry, 4, Meter(s, t))
    for severity, msg in ([(1, "Geen reactie bij de laatste scan")] if p.missing else p.alerts):
        entry = Row(p, [p.name, p.ip, t(LEVEL_NAMES[severity]), t.alert(msg), time],
                    {1: addr, 2: severity, 4: p.seen})
        entry.alert = (severity, msg)
        entry.setIcon(2, icon(LEVEL_ICONS[severity]))
        views[2].add(p, entry)


class Settings(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        t = parent.lang
        self.setWindowTitle(t("PrintPenguin instellen"))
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
