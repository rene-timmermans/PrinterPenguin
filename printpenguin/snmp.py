"""Small read-only SNMPv1/v2c client for numeric printer OIDs."""
import asyncio
import secrets
import socket
import time


def oid(s):
    return tuple(map(int, s.split(".")))


def tlv(tag, data):
    n = len(data)
    if n < 128:
        size = bytes([n])
    elif n < 256:
        size = bytes([129, n])
    else:
        size = b"\x82" + n.to_bytes(2, "big")
    return bytes([tag]) + size + data


def integer(value):
    return tlv(2, value.to_bytes((value.bit_length() + 8) // 8, "big", signed=True))


def identifier(key):
    # All requested OIDs are in the iso.org subtree.
    raw = bytearray([43])
    for n in key[2:]:
        digits = [n & 127]
        while n >= 128:
            n >>= 7
            digits.append(128 | (n & 127))
        raw.extend(reversed(digits))
    return tlv(6, bytes(raw))


def request(version, community, ident, keys, next_entry):
    bindings = b"".join(tlv(48, identifier(k) + b"\x05\x00") for k in keys)
    pdu = integer(ident) + integer(0) * 2 + tlv(48, bindings)
    return tlv(48, integer(version) + tlv(4, community) + tlv(0xa1 if next_entry else 0xa0, pdu))


class Reader:
    def __init__(self, data):
        self.data = memoryview(data)
        self.pos = 0

    def take(self, n):
        i = self.pos
        self.pos += n
        if self.pos > len(self.data):
            raise ValueError("truncated BER")
        return self.data[i:self.pos]

    def read(self, expected=None):
        tag, n = self.take(2)
        if expected is not None and tag != expected:
            raise ValueError("unexpected BER tag")
        if n >= 128:
            if not 129 <= n <= 132:
                raise ValueError("invalid length")
            n = int.from_bytes(self.take(n & 127), "big")
        return tag, self.take(n)

    def group(self, tag=48):
        return Reader(self.read(tag)[1])

    def number(self):
        return int.from_bytes(self.read(2)[1], "big", signed=True)

    def key(self):
        return self.decode_key(self.read(6)[1])

    @staticmethod
    def decode_key(raw):
        if not raw or raw[0] != 43 or raw[-1] & 128:
            raise ValueError("invalid OID")
        result = [1, 3]
        n = 0
        for b in raw[1:]:
            n = (n << 7) + (b & 127)
            if n > 0xffffffff or len(result) > 127:
                raise ValueError("oversized OID")
            if not b & 128:
                result.append(n)
                n = 0
        return tuple(result)


def response(data, version, community, ident, count):
    msg = Reader(data).group()
    if msg.number() != version or msg.read(4)[1] != community:
        raise ValueError("different agent")
    pdu = msg.group(0xa2)
    if pdu.number() != ident:
        raise ValueError("different response")
    error, index = pdu.number(), pdu.number()
    if error:
        return error, index, []
    bindings = pdu.group()
    result = []
    for _ in range(count):
        pair = bindings.group()
        key = pair.key()
        tag, raw = pair.read()
        if tag in (2, 65, 66, 67, 70) and 1 <= len(raw) <= 9:
            val = int.from_bytes(raw, "big", signed=tag == 2)
        elif tag == 4:
            val = bytes(raw[:1024])
        elif tag == 6:
            val = Reader.decode_key(raw)
        else:
            val = None  # NULL, noSuchObject, endOfMibView, etc.
        result.append((key, val))
    return 0, 0, result


class Client:
    def __init__(self, address, community, version, port=161):
        self.version = version
        self.responded = False
        self.community = community.encode()
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.setblocking(False)
        try:
            self.sock.connect((address, port))
        except OSError:
            self.sock.close()
            raise

    async def query(self, keys, next_entry=True, timeout=0.85):
        """Keep valid columns when a v1 printer rejects one missing column."""
        keys = list(keys)
        # Keep requests small enough for embedded agents.
        if len(keys) > 4:
            results = {}
            for i in range(0, len(keys), 4):
                results.update(await self.query(keys[i:i+4], next_entry, timeout))
            return results
        end = time.monotonic() + timeout
        loop = asyncio.get_running_loop()
        while keys:
            ident = secrets.randbelow(0x7ffffffe) + 1
            packet = request(self.version, self.community, ident, keys, next_entry)
            try:
                await loop.sock_sendall(self.sock, packet)
                while True:
                    data = await asyncio.wait_for(loop.sock_recv(self.sock, 65535),
                                                  end - time.monotonic())
                    try:
                        err, index, values = response(data, self.version, self.community,
                                                      ident, len(keys))
                        break
                    except ValueError:
                        continue
            except OSError:
                return {}
            self.responded = True
            if not err:
                return {k: (name, value) for k, (name, value) in zip(keys, values)
                        if value is not None and (name > k if next_entry else name == k)}
            if err == 1 and len(keys) > 1:  # tooBig on older agents
                middle = len(keys) // 2
                results = await self.query(keys[:middle], next_entry, timeout)
                results.update(await self.query(keys[middle:], next_entry, timeout))
                return results
            if err != 2 or not 1 <= index <= len(keys):
                return {}
            keys.pop(index - 1)
        return {}

    async def columns(self, base, cols, limit=48):
        """Walk related columns together, retaining the full row index."""
        active = {base + (col,): col for col in cols}
        rows = {}
        for _ in range(limit):
            if not active:
                break
            values = await self.query(active)
            remaining = {}
            for prev, (key, value) in values.items():
                col = active[prev]
                if key[:len(base)+1] != base + (col,):
                    continue
                rows.setdefault(key[len(base)+1:], {})[col] = value
                remaining[key] = col
            active = remaining
        return rows
