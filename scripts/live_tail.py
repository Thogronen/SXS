"""Follow a capture while it is being written: each poll decodes only what is new. Reads only.

    t = Tail(types); present, whole = t.poll(path)
"""
import collections, os, struct

import pcap_probe as P
import sxs_decode as D

KCP = (0x51, 0x52, 0x53, 0x54)
QUIET = 10   # seconds the followed conversation must be silent before another one takes over
GAP = 5      # seconds to wait for a missing segment before skipping it


class Stream:
    """One conversation between a device and a game server: its own buffer and map."""
    def __init__(self, types):
        self.types, self.seen_at = types, 0
        self.buf, self.pending, self.next, self.gap = bytearray(), {}, None, None
        self.reg, self.present, self.listed_at = {}, {}, {}
        self.maps, self.list_map = collections.Counter(), None

    def drain(self, t):
        while True:
            while self.next in self.pending:
                self.buf += self.pending.pop(self.next)
                self.next += 1
            self.frames(t)
            if not self.pending:
                self.gap = None
                return
            self.gap = self.gap or t
            if t - self.gap < GAP:
                return
            self.next, self.gap = min(self.pending), None   # lost for good: skip and find the next message
            del self.buf[:]

    def frames(self, t):
        b = self.buf
        while len(b) >= 14:
            if b[:2] == b"\xf0\xf0":
                head, (size, kind) = 12, struct.unpack("<HH", b[2:6])
            elif b[:2] == b"\xa5\xa5" and struct.unpack("<I", b[2:6])[0] < 5000000:
                head, (size, kind) = 14, struct.unpack("<IH", b[2:8])
            else:   # joined part-way through a message: move to the next header
                found = [i for i in (b.find(b"\xf0\xf0", 1), b.find(b"\xa5\xa5", 1)) if i > 0]
                del b[:min(found) if found else len(b) - 1]
                continue
            if len(b) < head + size:
                return
            body = bytes(b[head:head + size])
            del b[:head + size]
            try:
                self.apply(t, kind, body)
            except Exception as e:   # one unreadable message must not stop the watcher
                print("skipped a message (%s)" % type(e).__name__)

    def apply(self, t, kind, body):
        reg, events = D.build_events([(t, kind, body)], self.types)
        self.reg.update(reg)
        for _, what, ident, cls, extra in events:
            node = cls and 8000 <= cls < 8100
            if what in ("LIST", "ADD"):
                if not node:
                    continue
                pos = D.entity_pos(self.reg, ident)
                if what == "LIST":
                    self.list_map = ident[0]
                    if t - self.listed_at.get(ident[0], -999) > 5:   # a fresh list replaces what was known
                        self.present = {k: v for k, v in self.present.items() if k[0] != ident[0]}
                    self.listed_at[ident[0]] = t
                self.maps[ident[0]] += 1
                if pos:
                    self.present[ident] = (cls, tuple(pos))
            elif what == "REMOVE":
                self.present.pop(ident, None)


class Tail:
    def __init__(self, types):
        self.types, self.path, self.offset, self.head = types, None, 0, b""
        # every conversation is decoded, so nothing is lost while another one is being shown
        self.streams, self.shown, self.restarts = {}, None, 0

    def packets(self, path):
        """(time, linktype, raw) added to the file since the last call; a half-written block waits."""
        if path != self.path:
            self.path, self.offset, self.head = path, 0, b""
        if not os.path.exists(path):
            return
        with open(path, "rb") as f:
            start = f.read(12)
            if len(start) < 12:
                return
            if start[:4] != b"\x0a\x0d\x0d\x0a":   # classic pcap: a finished file, read once
                if not self.offset:
                    self.offset = os.path.getsize(path)
                    yield from P.read_capture(path)
                return
            end = "<" if start[8:12] == b"\x4d\x3c\x2b\x1a" else ">"
            f.seek(self.offset)
            data = f.read()
        pos, blocks = 0, []
        while pos + 12 <= len(data):
            kind, size = struct.unpack(end + "II", data[pos:pos + 8])
            if size < 12 or pos + size > len(data):
                break
            if kind in (0x0A0D0D0A, 1):   # section and adapter headers: needed to read later blocks
                self.head += data[pos:pos + size]
            else:
                blocks.append(data[pos:pos + size])
            pos += size
        self.offset += pos
        if blocks:
            yield from P.read_pcapng(self.head + b"".join(blocks))

    def packet(self, t, link, raw):
        d = P.ip_payload(link, raw)
        if not d or d[0] != "UDP":
            return
        _, src, _, sport, dport, pl = d
        if not (8000 <= sport < 8100 and sport < dport) or len(pl) < 24 or pl[4] not in KCP:
            return
        key = (src, sport, dport, pl[:4])   # server, device port, KCP conversation
        s = self.streams.get(key)
        if s is None:
            s = self.streams[key] = Stream(self.types)
        s.seen_at = t
        cur = self.streams.get(self.shown)
        # move to another conversation when the shown one has gone quiet, or at once for a new login
        if cur is not s and (cur is None or t - cur.seen_at >= QUIET or (s.next is None and pl[4] == 0x51 and pl[12:16] == bytes(4))):
            self.shown, self.restarts = key, self.restarts + 1
        o = 0
        while o + 24 <= len(pl):
            conv, cmd, _, _, _, sn, _, size = struct.unpack("<IBBHIIII", pl[o:o + 24])
            if cmd not in KCP or size > 20000 or o + 24 + size > len(pl):
                break
            if cmd == 0x51:
                if s.next is None:
                    s.next = sn
                if sn >= s.next:
                    s.pending[sn] = pl[o + 24:o + 24 + size]
            o += 24 + size
        s.drain(t)

    def poll(self, path):
        """({instance: (class, tile)} on the current map, whole list seen?)"""
        for packet in self.packets(path):
            self.packet(*packet)
        s = self.streams.get(self.shown)
        if s is None:
            return {}, False
        here = s.list_map
        if here is None:
            here = s.maps.most_common(1)[0][0] if s.maps else None
        return {i: v for i, v in s.present.items() if i[0] == here}, s.list_map is not None
