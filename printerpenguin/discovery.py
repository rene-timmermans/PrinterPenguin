import asyncio
from dataclasses import dataclass
from ipaddress import IPv4Network, IPv4Interface, IPv4Address
import json
import subprocess
import sys

from . import bonjour, ipp, mib, multifunction
from .model import Printer

PRIVATE = tuple(map(IPv4Network, ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")))
LOCAL = PRIVATE + (IPv4Network("169.254.0.0/16"),)


@dataclass(frozen=True)
class Network:
    device: str
    local: str
    lan: IPv4Network

    def scope(self, custom="", translate=str):
        if not custom:
            if self.lan.prefixlen < 20:
                return IPv4Network(f"{self.local}/24", strict=False)
            return self.lan
        try:
            net = IPv4Network(custom.strip(), strict=False)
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


async def inspect(ip, community, version, hint, language="nl", wsd=False):
    secure = hint and hint.secure
    snmp, (attrs, secure) = await asyncio.gather(
        mib.probe(ip, community, version),
        ipp.query(ip, hint.resource if hint else "ipp/print", bool(secure),
                  port=hint.port if hint else 631, language=language))
    if not snmp and not hint and not attrs and not wsd:
        return None
    p = snmp or Printer(ip)
    if wsd:
        p.sources.append("WSD")
    if hint:
        p.sources.append("Bonjour")
        p.name = p.name or hint.name
        p.location = p.location or hint.location
        p.brand = p.brand or hint.brand
        p.color_supported = hint.color
        p.duplex = hint.duplex
    if attrs:
        ipp.merge(p, attrs, secure)
    if hint:
        p.model = p.model or hint.model
    p.web = await ipp.web_protocols(ip)
    if p.web:
        await multifunction.scanner(p)
    p.identify()
    return p


async def scan(network, scope, community, version, on_printer, on_progress, previous=(), language="nl"):
    if scope != network.scope(str(scope)):
        raise ValueError("Ongeldig netwerk")
    addresses = {str(ip) for ip in scope.hosts() if str(ip) != network.local}
    on_progress(0, len(addresses))
    hints, wsd = {}, set()
    if scope.num_addresses > 1 and scope.subnet_of(network.lan):
        hints, wsd = await asyncio.gather(bonjour.discover(network.local, scope),
                                         multifunction.discover(network.local, scope))
    ordered = sorted(addresses, key=lambda ip: (ip not in hints and ip not in previous and ip not in wsd,
                                               IPv4Address(ip)))
    pending = iter(ordered)
    done = 0

    async def worker():
        nonlocal done
        for addr in pending:
            printer = await inspect(addr, community, version, hints.get(addr), language, addr in wsd)
            if printer:
                on_printer(printer)
            done += 1
            on_progress(done, len(ordered))

    async with asyncio.TaskGroup() as group:
        for _ in range(min(len(ordered), 32)):
            group.create_task(worker())
