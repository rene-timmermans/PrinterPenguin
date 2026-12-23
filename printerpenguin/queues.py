"""Commands and driver selection for adding a printer to CUPS."""
from dataclasses import dataclass
import os
import posixpath
import re
import shutil
from urllib.parse import urlsplit

DRIVERLESS, RAW = "everywhere", "raw"


@dataclass(frozen=True)
class Driver:
    model: str
    label: str


def tool(name):
    # Debian keeps the administration commands outside the PATH of normal users.
    return shutil.which(name, path=os.environ.get("PATH", "") + ":/usr/sbin:/sbin")


def queue_name(text, existing=()):
    """A valid CUPS name that is not in use. lpadmin -p would change an existing queue."""
    base = re.sub(r"[^A-Za-z0-9_.-]+", "-", text).strip("-.")[:100] or "Printer"
    used = {name.lower() for name in existing}
    name, n = base, 2
    while name.lower() in used:
        name, n = f"{base}-{n}", n + 1
    return name


def valid_name(name):
    return bool(re.fullmatch(r"[A-Za-z0-9_.][A-Za-z0-9_.-]{0,126}", name))


def ipp_uri(p):
    """The endpoint that answered during the scan, if it accepts a driverless queue."""
    url = urlsplit(p.print_uri)
    valid = (url.scheme in ("ipp", "ipps") and url.hostname == p.ip and url.netloc == f"{p.ip}:{url.port}"
             and re.fullmatch(r"/[A-Za-z0-9._~%/-]*", url.path) and not url.query and not url.fragment)
    return p.print_uri if valid else ""


def device_uri(p):
    return ipp_uri(p) or f"socket://{p.ip}:9100"


def parse_queues(output):
    """Name and URI of each queue in the output of lpstat -v with LC_ALL=C."""
    found = {}
    for line in output.splitlines():
        match = re.match(r"device for ([^:]+): (\S+)", line)
        if match:
            found[match[1]] = match[2]
    return found


def queues_for(p, queues):
    def host(uri):
        try:
            return urlsplit(uri).hostname
        except ValueError:
            return None
    return [name for name, uri in queues.items() if host(uri) == p.ip]


def numbers(text):
    """M5526cdw and M5526cdn are variants with the same number."""
    return set(re.findall(r"[a-z]*\d{2,}", text.lower()))


def matching_drivers(p, output, limit=12):
    """Installed drivers for this brand and model number, best match first."""
    brand, model = p.brand.lower(), p.model.lower()
    wanted = numbers(model)
    if not brand or not wanted:
        return []
    found = []
    for line in output.splitlines():
        name, _, label = line.strip().partition(" ")
        text = label.lower()
        if name in ("", RAW, DRIVERLESS) or not re.search(rf"\b{re.escape(brand)}\b", text) or not wanted & numbers(text):
            continue
        exact = re.search(rf"(?<![a-z0-9]){re.escape(model)}(?![a-z0-9])", text) is not None
        found.append((not exact, len(label), label, Driver(name, label)))
    return [driver for *_, driver in sorted(found, key=lambda item: item[:3])[:limit]]


def install_command(p, name, driver="", ppd="", location=""):
    """Arguments for lpadmin. Raises ValueError instead of passing on doubtful values."""
    if not valid_name(name) or bool(driver) == bool(ppd):
        raise ValueError("Invalid queue")
    if driver == DRIVERLESS and not ipp_uri(p):
        raise ValueError("Driverless printing needs IPP")
    if driver.startswith("-") or ppd and not posixpath.isabs(ppd):
        raise ValueError("Invalid driver")
    description = " ".join(filter(None, (p.brand, p.model))) or p.name
    command = ["-p", name, "-E", "-v", device_uri(p), *(("-P", ppd) if ppd else ("-m", driver)), "-D", description]
    return command + (["-L", location] if location else [])
