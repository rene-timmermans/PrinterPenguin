import asyncio
from dataclasses import dataclass
from ipaddress import IPv4Network, IPv4Interface, IPv4Address
import json
import os
import re
import socket
import subprocess
import sys
import traceback
from urllib.parse import urlsplit

from . import bonjour, ipp, mib, multifunction, tsc, wsd
from .model import Printer

PRIVATE = tuple(map(IPv4Network, ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")))
LOCAL = PRIVATE + (IPv4Network("169.254.0.0/16"),)
MAX_ADDRESSES = 4096


@dataclass(frozen=True)
class Scope:
    """One or more IPv4 ranges that are scanned together."""
    networks: tuple

    def __str__(self):
        return ", ".join(map(str, self.networks))

    def __contains__(self, address):
        return any(IPv4Address(address) in net for net in self.networks)

    @property
    def num_addresses(self):
        return sum(net.num_addresses for net in self.networks)

    def hosts(self):
        return sorted({ip for net in self.networks for ip in net.hosts()})

    @property
    def is_range(self):
        """False when only single addresses were entered."""
        return any(net.num_addresses > 1 for net in self.networks)

    def touches(self, other):
        return any(net.subnet_of(other) for net in self.networks)


@dataclass(frozen=True)
class Network:
    device: str
    local: str
    lan: IPv4Network

    def scope(self, custom="", translate=str):
        if not custom.strip():
            if self.lan.prefixlen < 20:
                return Scope((IPv4Network(f"{self.local}/24", strict=False),))
            return Scope((self.lan,))
        networks = []
        for part in re.split(r"[\s,;]+", custom.strip()):
            if part:
                networks.append(self.range(part, translate))
        networks = tuple(dict.fromkeys(networks))
        if Scope(networks).num_addresses > MAX_ADDRESSES:
            raise ValueError(translate("Kies in totaal maximaal 4096 adressen."))
        return Scope(networks)

    def range(self, text, translate=str):
        try:
            net = IPv4Network(text, strict=False)
        except ValueError:
            raise ValueError(translate("Vul een IPv4-adres of subnet in, bijvoorbeeld 192.168.1.0/24.")) from None
        # Routed private subnets are allowed: SNMP and IPP are unicast, only the
        # multicast discovery stays limited to the directly connected network.
        allowed = net.subnet_of(self.lan) or any(net.subnet_of(n) for n in PRIVATE)
        if not allowed or net.prefixlen < 20:
            raise ValueError(translate("Kies maximaal 4096 adressen binnen {} of een ander privé IPv4-netwerk.")
                             .format(self.lan))
        if net.prefixlen == 32 and net.network_address == IPv4Address(self.local):
            raise ValueError(translate("Kies het IP-adres van de printer."))
        return net

    def accepts(self, address):
        """True for a printer queue address that may be added to a scan."""
        ip = IPv4Address(address)
        return str(ip) != self.local and (ip in self.lan or any(ip in n for n in PRIVATE))


def queue_hosts():
    """Host names and addresses of the printer queues the system already knows."""
    if sys.platform == "win32":
        return windows_queue_hosts()
    try:
        out = subprocess.check_output(["lpstat", "-v"], stderr=subprocess.DEVNULL, timeout=3,
                                      env={**os.environ, "LC_ALL": "C"}, text=True)
    except (OSError, subprocess.SubprocessError, UnicodeDecodeError):
        return set()
    hosts = set()
    for line in out.splitlines():
        _, _, uri = line.partition(": ")
        try:
            parts = urlsplit(uri.strip())
            host = parts.hostname
        except ValueError:
            continue
        # dnssd:// holds a Bonjour service name, not a host.
        if host and parts.scheme not in ("dnssd", "mdns"):
            hosts.add(host)
    return hosts


def windows_queue_hosts():
    """Read Standard TCP/IP printer ports from the registry instead of running PowerShell."""
    import winreg
    key = r"SYSTEM\CurrentControlSet\Control\Print\Monitors\Standard TCP/IP Port\Ports"
    hosts = set()
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key) as ports:
            for i in range(winreg.QueryInfoKey(ports)[0]):
                with winreg.OpenKey(ports, winreg.EnumKey(ports, i)) as port:
                    for name in ("HostName", "IPAddress"):
                        try:
                            value = winreg.QueryValueEx(port, name)[0]
                        except OSError:
                            continue
                        if isinstance(value, str) and value.strip():
                            hosts.add(value.strip())
    except OSError:
        pass
    return hosts


async def known_printers(network, scope):
    """IPv4 addresses of system printer queues outside the scope, within private networks."""
    loop = asyncio.get_running_loop()
    hosts = await loop.run_in_executor(None, queue_hosts)
    found, names = set(), []
    for host in hosts:
        try:
            found.add(str(IPv4Address(host)))
        except ValueError:
            # Bonjour already covers .local names on the selected network.
            if not host.lower().endswith(".local"):
                names.append(host)

    async def resolve(name):
        try:
            info = await asyncio.wait_for(loop.getaddrinfo(name, None, family=socket.AF_INET), 1.5)
            found.update(entry[4][0] for entry in info)
        except (OSError, asyncio.TimeoutError, UnicodeError):
            pass
    await asyncio.gather(*(resolve(n) for n in names))
    return {ip for ip in found if network.accepts(ip) and ip not in scope}


def windows_interfaces():
    """Use Qt's native adapter information without shelling out to ipconfig."""
    from PySide6.QtNetwork import QAbstractSocket, QNetworkInterface

    flags = QNetworkInterface.InterfaceFlag
    found = []
    for device in QNetworkInterface.allInterfaces():
        state = device.flags()
        if (not state & flags.IsUp or not state & flags.IsRunning or state & flags.IsLoopBack):
            continue
        for entry in device.addressEntries():
            ip = entry.ip()
            if ip.protocol() != QAbstractSocket.NetworkLayerProtocol.IPv4Protocol:
                continue
            prefix = entry.prefixLength()
            if not 0 <= prefix < 32:
                continue
            address = IPv4Address(ip.toIPv4Address())
            lan = IPv4Network((address, prefix), strict=False)
            if any(lan.subnet_of(n) for n in LOCAL):
                name = device.humanReadableName() or device.name()
                found.append(Network(name, str(address), lan))
    return sorted(found, key=lambda n: n.lan.is_link_local)


def interfaces():
    if sys.platform == "win32":
        return windows_interfaces()

    def ip(*args):
        return json.loads(subprocess.check_output(["ip", "-j", "-4", *args],
                                                  stderr=subprocess.DEVNULL, timeout=2))
    try:
        routes = ip("route", "show", "default")
        default = routes[0].get("dev") if routes else None
        devices = ip("address", "show", "up")
    except (OSError, ValueError, subprocess.SubprocessError):
        return []
    found = []
    for dev in devices:
        if "LOWER_UP" not in dev["flags"] or "LOOPBACK" in dev["flags"]:
            continue
        for info in dev.get("addr_info", []):
            iface = IPv4Interface(f"{info['local']}/{info['prefixlen']}")
            if iface.network.prefixlen < 32 and any(iface.network.subnet_of(n) for n in LOCAL):
                found.append(Network(dev["ifname"], str(iface.ip), iface.network))
    return sorted(found, key=lambda n: n.device != default)


async def inspect(ip, community, version, hint, language="nl", endpoint=None):
    secure = hint and hint.secure
    snmp, (attrs, secure), device = await asyncio.gather(
        mib.probe(ip, community, version),
        ipp.query(ip, hint.resource if hint else "ipp/print", bool(secure),
                  port=hint.port if hint else 631, language=language),
        wsd.query(ip, endpoint))
    if not snmp and not hint and not attrs and not device:
        return None
    p = snmp or Printer(ip)
    if hint:
        p.sources.append("Bonjour")
        p.name = p.name or hint.name
        p.location = p.location or hint.location
        p.brand = p.brand or hint.brand
        # Keep what SNMP reported when the announcement leaves it out.
        p.color_supported = p.color_supported if hint.color is None else hint.color
        p.duplex = p.duplex if hint.duplex is None else hint.duplex
    if attrs:
        ipp.merge(p, attrs, secure)
    if device:
        wsd.merge(p, device)
    if hint:
        p.model = p.model or hint.model
    p.web = await ipp.web_protocols(ip)
    if p.web:
        await multifunction.scanner(p)
    if p.brand == "TSC" and "http" in p.web:
        await tsc.read(p)
    p.identify()
    return p


async def scan(network, scope, community, version, on_printer, on_progress, previous=(), language="nl"):
    try:
        scope = network.scope(str(scope))
    except ValueError:
        raise ValueError("Ongeldig netwerk") from None
    addresses = {str(ip) for ip in scope.hosts() if str(ip) != network.local}
    hints, endpoints, known = {}, {}, set()
    if scope.is_range:
        # Ranges also include the printers the system already prints to.
        known = await known_printers(network, scope)
        addresses |= known
    on_progress(0, len(addresses))
    if scope.is_range and scope.touches(network.lan):
        hints, endpoints = await asyncio.gather(bonjour.discover(network.local, scope),
                                               wsd.discover(network.local, scope))
    likely = hints.keys() | set(previous) | endpoints.keys() | known
    ordered = sorted(addresses, key=lambda ip: (ip not in likely, IPv4Address(ip)))
    pending = iter(ordered)
    done = 0
    failures = []

    async def worker():
        nonlocal done
        for addr in pending:
            try:
                printer = await inspect(addr, community, version, hints.get(addr), language, endpoints.get(addr))
            except Exception as exc:
                # An unexpected reply costs one device, not the scan.
                print(f"{addr}: could not read this device", file=sys.stderr)
                traceback.print_exception(exc)
                failures.append(exc)
                printer = None
            if printer:
                on_printer(printer)
            done += 1
            on_progress(done, len(ordered))

    async with asyncio.TaskGroup() as group:
        for _ in range(min(len(ordered), 32)):
            group.create_task(worker())
    if failures and len(failures) == len(ordered):
        raise failures[0]  # Not one bad device but a general problem
