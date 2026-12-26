"""Printer queues of the system: how they connect, and adding one to CUPS."""
from dataclasses import dataclass
import os
import posixpath
import re
import shutil
import subprocess
import sys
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


def queue_uri(name):
    """Connection of an installed queue as a URI, or an empty string if unknown."""
    if sys.platform == "win32":
        return windows_queue_uri(name)
    try:
        out = subprocess.check_output(["lpstat", "-v"], stderr=subprocess.DEVNULL, timeout=3,
                                      env={**os.environ, "LC_ALL": "C"}, text=True)
    except (OSError, subprocess.SubprocessError, UnicodeDecodeError):
        return ""
    # Qt adds the name of a saved set of options after a slash.
    return parse_queues(out).get(name.partition("/")[0], "")


def windows_queue_uri(name):
    import winreg
    root = "SYSTEM\\CurrentControlSet\\Control\\Print\\"

    def read(key, *names):
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, root + key) as opened:
                for item in names:
                    try:
                        value = winreg.QueryValueEx(opened, item)[0]
                    except OSError:
                        continue
                    if value:
                        return value
        except OSError:
            pass
        return ""
    if name.startswith("\\\\"):
        return "smb://" + name[2:].replace("\\", "/")
    port = str(read(f"Printers\\{name}", "Port"))
    if port.lower().startswith(("http://", "https://")):
        return "ipp" + port[4:]  # An Internet port speaks IPP.
    for prefix in ("WSD", "USB"):
        if port.upper().startswith(prefix):
            return prefix.lower() + ":"
    key = f"Monitors\\Standard TCP/IP Port\\Ports\\{port}"
    host = read(key, "HostName", "IPAddress") if port else ""
    if not host:
        return ""
    if read(key, "Protocol") == 2:
        return f"lpd://{host}"
    return f"socket://{host}:{read(key, 'PortNumber') or 9100}"


def protocol(uri):
    """Readable protocol and address. Never includes a user name or password."""
    try:
        url = urlsplit(uri)
        host, port = url.hostname or "", url.port
    except ValueError:
        return ""
    if url.scheme in ("dnssd", "mdns"):
        for service, name in (("_ipps.", "IPPS (TLS)"), ("_ipp.", "IPP"), ("_pdl-datastream.", "RAW"),
                              ("_printer.", "LPD")):
            if service in uri:
                return f"{name} · Bonjour"
        return "Bonjour"
    known = {"ipp": ("IPP", 631), "ipps": ("IPPS (TLS)", 631), "socket": ("RAW", 9100), "lpd": ("LPD", 515),
             "smb": ("SMB", None)}
    if url.scheme not in known:
        return url.scheme.upper()
    name, default = known[url.scheme]
    port = port or default
    return " · ".join(filter(None, (name, f"{host}:{port}" if host and port else host)))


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
