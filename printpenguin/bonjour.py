"""Local DNS-SD discovery without a running Avahi daemon."""
import asyncio
from dataclasses import dataclass
from ipaddress import IPv4Address
import socket
import struct
import sys
import time

from .model import clean

SERVICES = ("_ipp", "_ipps", "_printer", "_pdl-datastream")


@dataclass
class Hint:
    name: str
    model: str = ""
    location: str = ""
    resource: str = "ipp/print"
    secure: bool = False
    brand: str = ""
    color: bool | None = None
    duplex: bool | None = None
    port: int = 631


def question(service, multicast=False):
    labels = [service.encode(), b"_tcp", b"local"]
    key = b"".join(bytes([len(s)]) + s for s in labels)
    return struct.pack(">6H", 0 if multicast else 1, 0, 1, 0, 0, 0) + key + b"\0\0\x0c\0\x01"


def dns_name(buf, offset):
    labels = []
    end = None
    for _ in range(64):
        n = buf[offset]
        offset += 1
        if n == 0:
            return tuple(labels), end or offset
        if n >= 192:
            end = end or offset + 1
            offset = ((n & 63) << 8) | buf[offset]
        elif n <= 63:
            labels.append(buf[offset:offset+n].decode("utf-8", "replace"))
            offset += n
        else:
            raise ValueError("invalid DNS label")
    raise ValueError("overlong DNS name")


def parse(buf):
    _, flags, questions, answers, servers, extra = struct.unpack_from(">6H", buf)
    if not flags & 0x8000 or questions > 16 or answers + servers + extra > 256:
        return None
    pos = 12
    for _ in range(questions):
        _, pos = dns_name(buf, pos)
        pos += 4
    records = {}
    for _ in range(answers + servers + extra):
        owner, pos = dns_name(buf, pos)
        kind, _, ttl, size = struct.unpack_from(">HHIH", buf, pos)
        pos += 10
        end = pos + size
        if end > len(buf):
            raise ValueError("truncated DNS record")
        if ttl and kind in (12, 16, 33):
            name = dns_name(buf, pos)[0] if kind == 12 else owner
            if (len(name) == 4 and name[1].lower() in SERVICES
                    and name[2].lower() == "_tcp" and name[3].lower() == "local"):
                attrs = records.setdefault(name, {})
                if kind == 33 and size >= 6 and name[1].lower() in ("_ipp", "_ipps"):
                    port = struct.unpack_from(">H", buf, pos+4)[0]
                    # Never send an IPP request to a raw print socket.
                    if port in (80, 443, 631, 8631):
                        attrs[None] = port
                while kind == 16 and pos < end:
                    length = buf[pos]
                    pos += 1
                    k, _, v = buf[pos:min(end, pos+length)].partition(b"=")
                    attrs[clean(k).lower()] = clean(v)
                    pos += length
        pos = end
    if not records:
        return None
    name = min(records, key=lambda x: SERVICES.index(x[1].lower()))
    txt = records[name]

    def flag(key):
        return {"t": True, "f": False, "true": True, "false": False}.get(txt.get(key, "").lower())

    return Hint(clean(name[0]), txt.get("ty") or txt.get("usb_mdl", ""), txt.get("note", ""),
                txt.get("rp") or "ipp/print", name[1].lower() == "_ipps",
                txt.get("usb_mfg", ""), flag("color"), flag("duplex"), txt.get(None, 631))


def listener(local):
    group = "224.0.0.251"
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind(("", 5353) if sys.platform == "win32" else (group, 5353))
        sock.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP,
                        socket.inet_aton(group) + socket.inet_aton(local))
        return sock, True
    except OSError:
        # A local mDNS daemon may already own this port. Request unicast replies instead.
        sock.close()
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            sock.bind((local, 0))
        except OSError:
            sock.close()
            raise
        return sock, False


async def discover(local, scope):
    found = {}
    loop = asyncio.get_running_loop()
    try:
        sock, multicast = listener(local)
        with sock:
            sock.setblocking(False)
            sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_IF, socket.inet_aton(local))
            sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 255)
            for service in SERVICES:
                await loop.sock_sendto(sock, question(service, multicast), ("224.0.0.251", 5353))
            end = time.monotonic() + 1.2
            while time.monotonic() < end:
                data, (addr, _) = await asyncio.wait_for(loop.sock_recvfrom(sock, 16384),
                                                        end - time.monotonic())
                if IPv4Address(addr) not in scope or addr == local:
                    continue
                try:
                    hint = parse(data)
                except (IndexError, ValueError, struct.error):
                    continue
                if hint and (addr not in found or hint.model and not found[addr].model):
                    found[addr] = hint
    except OSError:
        pass
    return found
