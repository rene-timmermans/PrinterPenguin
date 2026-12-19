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
    sources: list[str] = field(default_factory=list)
    web: tuple[str, ...] = ()
    seen: datetime = field(default_factory=datetime.now)
    missing: bool = False

    def identify(self):
        if not self.brand:
            for brand in ("HP", "Hewlett-Packard", "Hewlett Packard", "Brother", "Epson",
                          "Canon", "Samsung", "Kyocera", "Lexmark", "Ricoh", "Xerox", "OKI",
                          "Konica Minolta", "Zebra", "Sharp", "Fujifilm", "Toshiba", "Dell",
                          "Pantum", "Dymo", "Seiko", "Riso", "Kodak", "Utax"):
                if re.search(r"\b" + brand + r"\b", self.model + " " + self.name, re.I):
                    self.brand = "HP" if brand.startswith("Hewlett") else brand
                    break
        if self.brand and self.model.lower().startswith(self.brand.lower() + " "):
            self.model = self.model[len(self.brand):].strip()
        self.name = self.name or " ".join(filter(None, (self.brand, self.model))) or self.ip
        self.seen = datetime.now()

    def alert(self, severity, msg):
        msg = clean(msg)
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
