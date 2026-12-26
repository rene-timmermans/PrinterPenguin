from dataclasses import dataclass, field
from datetime import datetime
import re


def clean(raw):
    if isinstance(raw, bytes):
        try:
            raw = raw.decode("utf-8")
        except UnicodeDecodeError:
            raw = raw.decode("latin-1")
    if not isinstance(raw, str):
        return ""
    return " ".join(raw.replace("\0", "").split())[:240]


def device_id(raw):
    """Fields of an IEEE 1284 device ID, with upper case keys."""
    if isinstance(raw, bytes):
        raw = raw.decode("utf-8", "replace")
    fields = {}
    for pair in (raw if isinstance(raw, str) else "").split(";"):
        key, _, value = pair.partition(":")
        fields[clean(key).upper()] = clean(value)
    return fields


def known_serial(value):
    """Printers without a programmed serial number report only zeros."""
    return value if value.strip("0") else ""


COLORS = {
    "Zwart": ("#000000", "black", "zwart", "schwarz", "noir", "nero", "negro", "bk"),
    "Cyaan": ("#009ec9", "cyan", "cyaan", "cian"),
    "Magenta": ("#d63384", "magenta"),
    "Geel": ("#eab912", "yellow", "geel", "gelb", "jaune", "giallo", "amarillo"),
    "Grijs": ("#86919b", "grey", "gray", "grijs"),
    "Rood": ("#d10716", "red", "rood", "rot", "rouge", "rosso", "rojo"),
}


def color_name(value):
    words = re.findall(r"[a-z]+", value.lower())
    for name, (_, *aliases) in COLORS.items():
        if any(w in aliases for w in words):
            return name
    return ""


@dataclass
class Supply:
    label: str
    kind: str
    color: str
    level: int | None
    maximum: int | None = 100
    unit: int = 19
    waste: bool = False

    def __post_init__(self):
        if self.kind == "Afvalinkt" and self.label.casefold() in ("mc", "maintenance cartridge"):
            self.label = "Onderhoudscartridge (MC)"

    @property
    def percent(self):
        if self.level is None or self.level < 0:
            return None
        maximum = 100 if self.unit == 19 else self.maximum
        if not maximum or maximum < self.level or maximum <= 0:
            return None
        return round(100 * self.level / maximum)

    @property
    def reading(self):
        return self.format_reading(str)

    def format_reading(self, translate):
        suffix = " " + translate("vrij") if self.waste else ""
        if self.percent is not None:
            return f"{self.percent}%" + suffix
        if self.level == -3:
            return translate("Ruimte vrij" if self.waste else "Aanwezig")
        if self.level is None or self.level < 0:
            return translate("Onbekend")
        return f"{self.level} " + translate("eenheden") + suffix


def uptime(seconds):
    """Days and hh:mm. Ignore clocks that report a date instead of a duration."""
    if type(seconds) is not int or not 0 < seconds < 20 * 365 * 86400:
        return ""
    minutes = seconds // 60
    days, clock = divmod(minutes, 1440)
    return (f"{days} d " if days else "") + f"{clock // 60:02}:{clock % 60:02}"


@dataclass
class Tray:
    name: str
    media: str
    level: int | None
    maximum: int | None
    sheets: bool
    percent: bool = False

    def reading(self, t):
        value = t("Aanwezig" if self.level == -3 else "Onbekend")
        if self.percent:
            if self.level is not None and self.level >= 0:
                value = f"{self.level}%"
            if self.maximum and self.maximum > 0:
                value += " · max. {} ".format(self.maximum) + t("vellen" if self.sheets else "eenheden")
        elif self.level is not None and self.level >= 0:
            maximum = f" / {self.maximum}" if self.maximum and self.maximum > 0 else ""
            value = f"{self.level}{maximum} " + t("vellen" if self.sheets else "eenheden")
        return " · ".join(filter(None, (self.media, value)))


# Texts that devices put in their alert list when there is nothing to report.
# The Canon G600, for example, sends "Non-alert" while it is ready.
NO_ALERT = {"non alert", "no alert", "no alerts", "no active alerts", "none", "ok", "normal", "no error", "no errors",
            "no warning", "no warnings", "ready", "idle", "online"}


@dataclass
class Printer:
    ip: str
    name: str = ""
    model: str = ""
    brand: str = ""
    location: str = ""
    serial: str = ""
    state: str = "Onbekend"
    counter: str = ""
    supplies: list[Supply] = field(default_factory=list)
    alerts: list[tuple[int, str]] = field(default_factory=list)
    alert_origin: dict[str, str] = field(default_factory=dict)
    sources: list[str] = field(default_factory=list)
    web: tuple[str, ...] = ()
    seen: datetime = field(default_factory=datetime.now)
    missing: bool = False
    firmware: str = ""
    jobs: int | None = None
    accepting: bool | None = None
    color_supported: bool | None = None
    duplex: bool | None = None
    trays: list[Tray] = field(default_factory=list)
    extra: dict[str, str] = field(default_factory=dict)
    print_uri: str = ""
    print_format: str = ""
    a4: bool = False
    ipp_version: tuple[int, int] = (1, 1)

    PROPERTY_LABELS = ("Firmware", "Opdrachten in wachtrij", "Neemt opdrachten aan",
                       "Afdrukken in kleur", "Dubbelzijdig", "Papierladen",
                       "Resoluties", "Pagina’s/min", "Kleurenpagina’s/min", "Maximale snelheid",
                       "Ingestelde snelheid", "Zwarting", "Afdrukmethode", "Labelformaat", "Tussenruimte", "Sensortype",
                       "Na het afdrukken", "Standaardpapier",
                       "Beschikbaar papier", "Papierbronnen", "Uitvoerlades", "Papierformaten", "Papiersoorten",
                       "Bestandsformaten", "Printertalen",
                       "Afwerking", "Afdrukstanden", "IPP-versies", "Mobiel afdrukken", "Organisatie", "Afdeling",
                       "Hostnaam", "MAC-adres", "Netwerkinstellingen", "UUID", "Contactpersoon", "Tijd sinds opstarten", "Geheugen",
                       "Zwart-witafdrukken", "Kleurafdrukken", "Dubbelzijdige afdrukken",
                       "Kopieën", "Kopieën zwart-wit", "Kopieën kleur", "Scans", "Bedieningspaneel", "Scanner",
                       "Scannerversie", "Scannerstatus", "Scannertypen", "Scanresoluties",
                       "Scankleuren", "Scanformaten")

    def properties(self, t):
        flags = [None if flag is None else t("Ja" if flag else "Nee")
                 for flag in (self.accepting, self.color_supported, self.duplex)]
        trays = "\n".join(
            (tray.name or t("Lade {}").format(i)) + " · " + tray.reading(t)
            for i, tray in enumerate(self.trays, 1))
        values = [self.firmware, self.jobs, *flags, trays]
        values.extend(t(self.extra[key]) if key in ("Scannerstatus", "Na het afdrukken") and key in self.extra else self.extra.get(key)
                      for key in self.PROPERTY_LABELS[len(values):])
        return {t(key): "" if value is None else str(value)
                for key, value in zip(self.PROPERTY_LABELS, values, strict=True)}

    def highlights(self, t):
        """The most useful known values for the details panel, without empty rows."""
        known = self.properties(t)
        rows = [("Locatie", self.location), ("Serienummer", self.serial), ("Teller", t.counter(self.counter))]
        rows += [(key, known[t(key)]) for key in (
            "Firmware", "MAC-adres", "Tijd sinds opstarten", "Labelformaat", "Afdrukmethode", "Maximale snelheid",
            "Pagina’s/min", "Opdrachten in wachtrij", "Dubbelzijdig", "Resoluties", "Geheugen")]
        rows = [(key, value) for key, value in rows if value and len(value) <= 40][:7]
        return [("IP-adres", self.ip), *rows, ("Bron", " · ".join(self.sources)),
                ("Laatst gezien", self.seen.strftime("%H:%M:%S"))]

    def identify(self):
        if not self.brand:
            for brand in ("HP", "Hewlett-Packard", "Hewlett Packard", "Brother", "Epson",
                          "Canon", "Samsung", "Kyocera", "Lexmark", "Ricoh", "Xerox", "OKI",
                          "Konica Minolta", "Zebra", "Sharp", "Fujifilm", "Toshiba", "Dell",
                          "Pantum", "Dymo", "Seiko", "Riso", "Kodak", "Utax", "Bixolon", "TSC",
                          "SATO", "Citizen", "Star Micronics", "Intermec", "Honeywell", "Lanier",
                          "Savin", "Olivetti", "Sindoh", "Triumph-Adler", "Develop"):
                if re.search(r"\b" + brand + r"\b", self.model + " " + self.name, re.I):
                    self.brand = "HP" if brand.startswith("Hewlett") else brand
                    break
        if self.brand and self.model.lower().startswith(self.brand.lower() + " "):
            self.model = self.model[len(self.brand):].strip()
        self.name = self.name or " ".join(filter(None, (self.brand, self.model))) or self.ip
        self.seen = datetime.now()

    def alert(self, severity, msg, origin=""):
        """Add an alert. `origin` is the literal text or code from the device."""
        msg = clean(msg)
        if re.sub("[^a-z]+", " ", msg.lower()).strip() in NO_ALERT:
            if severity <= self.severity:
                return
            origin, msg = origin or msg, "Printer meldt een waarschuwing"
        if msg and origin:
            self.alert_origin.setdefault(msg, clean(origin))
        if msg and (severity, msg) not in self.alerts:
            self.alerts.append((severity, msg))
            self.alerts.sort(key=lambda a: -a[0])

    @property
    def severity(self):
        return max((a[0] for a in self.alerts), default=0)

    @property
    def status(self):
        if self.missing:
            return "Geen reactie"
        if self.state in ("Offline", "Gestopt"):
            return self.state
        return {2: "Storing", 1: "Waarschuwing"}.get(self.severity, self.state)

    @property
    def url(self):
        return f"{self.web[0]}://{self.ip}/" if self.web and not self.missing else ""

    @property
    def inks(self):
        return [s for s in self.supplies if not s.waste and s.kind in ("Toner", "Inkt", "Cartridge")]
