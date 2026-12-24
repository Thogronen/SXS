r"""Offline probe of a saved packet capture (.pcap / .pcapng). READ-ONLY on a file.

Never opens a socket, never touches the game or any server. Pure standard library.

  python scripts\pcap_probe.py captures\session1.pcapng
  python scripts\pcap_probe.py captures\session1.pcapng --top 8
  python scripts\pcap_probe.py captures\session1.pcapng --timeline 3 --bucket 5
  python scripts\pcap_probe.py captures\session1.pcapng --dump 3 --packets 6

Per flow (proto, endpoints): packets, bytes, duration, packet size spread, payload entropy,
share of printable bytes, plain strings found, hints (TLS, QUIC, MessagePack-like starts).
Verdict per flow: random-looking payload (encrypted or compressed) vs structured.
Stop rule from notes\\live_data.md: if the busy game flows are all random-looking, say so and stop;
do not go on to certificates, decrypting proxies or key extraction without asking the user again.
"""
import argparse
import mmap
import collections
import math
import re
import struct
import sys
from datetime import datetime, timezone


# ---------------------------------------------------------------- file readers
def read_pcap(data):
    magic = bytes(data[:4])
    if magic in (b"\xd4\xc3\xb2\xa1", b"\x4d\x3c\xb2\xa1"):
        end = "<"
    elif magic in (b"\xa1\xb2\xc3\xd4", b"\xa1\xb2\x3c\x4d"):
        end = ">"
    else:
        raise ValueError("not pcap")
    nano = magic in (b"\x4d\x3c\xb2\xa1", b"\xa1\xb2\x3c\x4d")
    _, _, _, _, _, link = struct.unpack(end + "HHiIII", data[4:24])
    pos = 24
    while pos + 16 <= len(data):
        sec, frac, incl, _orig = struct.unpack(end + "IIII", data[pos:pos + 16])
        pos += 16
        yield sec + frac / (1e9 if nano else 1e6), link, data[pos:pos + incl]
        pos += incl


def read_pcapng(data):
    end = "<" if data[8:12] == b"\x4d\x3c\x2b\x1a" else ">"
    ifaces = []  # (linktype, tsresol_divisor)
    pos = 0
    while pos + 12 <= len(data):
        btype, blen = struct.unpack(end + "II", data[pos:pos + 8])
        if blen < 12:
            break
        body = data[pos + 8:pos + blen - 4]
        if btype == 0x0A0D0D0A:
            ifaces = []
        elif btype == 1:  # interface description
            link = struct.unpack(end + "H", body[0:2])[0]
            div = 1e6
            o = 8
            while o + 4 <= len(body):
                code, ln = struct.unpack(end + "HH", body[o:o + 4])
                if code == 0:
                    break
                if code == 9 and ln >= 1:
                    v = body[o + 4]
                    div = float(2 ** (v & 0x7F)) if v & 0x80 else float(10 ** v)
                o += 4 + ((ln + 3) & ~3)
            ifaces.append((link, div))
        elif btype == 6 and ifaces:  # enhanced packet
            iid, th, tl, cap, _orig = struct.unpack(end + "IIIII", body[:20])
            link, div = ifaces[iid] if iid < len(ifaces) else ifaces[0]
            yield (((th << 32) | tl) / div, link, body[20:20 + cap])
        elif btype == 3 and ifaces:  # simple packet
            link, _ = ifaces[0]
            orig = struct.unpack(end + "I", body[:4])[0]
            yield (0.0, link, body[4:4 + orig])
        pos += blen


def read_capture(path):
    """Generator over (time, linktype, raw) without loading the file into memory."""
    f = open(path, "rb")
    data = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
    head = bytes(data[:4])
    if head == b"\x0a\x0d\x0d\x0a":
        yield from read_pcapng(data)
    elif head in (b"\xd4\xc3\xb2\xa1", b"\x4d\x3c\xb2\xa1", b"\xa1\xb2\xc3\xd4", b"\xa1\xb2\x3c\x4d"):
        yield from read_pcap(data)
    else:
        sys.exit("Not a pcap or pcapng file: " + path)


# ------------------------------------------------------------- packet decoding
def ip_payload(link, raw):
    """Return (proto, src, dst, sport, dport, payload) or None."""
    if link == 1:  # Ethernet
        if len(raw) < 14:
            return None
        et = struct.unpack(">H", raw[12:14])[0]
        off = 14
        while et in (0x8100, 0x88A8) and len(raw) >= off + 4:
            et = struct.unpack(">H", raw[off + 2:off + 4])[0]
            off += 4
        raw = raw[off:]
        ver = et
    elif link == 113:  # Linux cooked
        if len(raw) < 16:
            return None
        ver = struct.unpack(">H", raw[14:16])[0]
        raw = raw[16:]
    elif link in (101, 12, 14):  # raw IP
        if not raw:
            return None
        ver = 0x0800 if raw[0] >> 4 == 4 else 0x86DD
    else:
        return None
    if ver == 0x0800 and len(raw) >= 20:
        ihl = (raw[0] & 15) * 4
        proto = raw[9]
        src = ".".join(map(str, raw[12:16]))
        dst = ".".join(map(str, raw[16:20]))
        total = struct.unpack(">H", raw[2:4])[0]
        body = raw[ihl:total if total else len(raw)]
    elif ver == 0x86DD and len(raw) >= 40:
        proto = raw[6]
        src = ":".join("%x" % x for x in struct.unpack(">8H", raw[8:24]))
        dst = ":".join("%x" % x for x in struct.unpack(">8H", raw[24:40]))
        body = raw[40:]
    else:
        return None
    if proto == 6 and len(body) >= 20:
        sp, dp = struct.unpack(">HH", body[:4])
        doff = (body[12] >> 4) * 4
        return "TCP", src, dst, sp, dp, body[doff:]
    if proto == 17 and len(body) >= 8:
        sp, dp = struct.unpack(">HH", body[:4])
        return "UDP", src, dst, sp, dp, body[8:]
    return None


# --------------------------------------------------------------------- stats
def entropy(b):
    if not b:
        return 0.0
    c = collections.Counter(b)
    n = len(b)
    return -sum(v / n * math.log2(v / n) for v in c.values())


STR_RE = re.compile(rb"[ -~]{6,}")


def hints(proto, payload):
    h = set()
    if len(payload) >= 5 and payload[0] in (0x14, 0x15, 0x16, 0x17) and payload[1] == 3 and payload[2] in (1, 3, 4):
        h.add("tls-record")
        if payload[0] == 0x16 and payload[5:6] == b"\x01":
            m = re.search(rb"[a-z0-9\-]+(\.[a-z0-9\-]+)+", payload[43:300])
            if m:
                h.add("sni:" + m.group(0).decode())
    if proto == "UDP" and len(payload) >= 5 and payload[0] & 0xC0 == 0xC0:
        ver = struct.unpack(">I", payload[1:5])[0]
        if ver in (1, 0x6B3343CF, 0xFF00001D, 0xFF000020):
            h.add("quic-long-header v=%x" % ver)
    if payload[:1] and (0x90 <= payload[0] <= 0x9F or payload[0] in (0xDC, 0xDD)):
        h.add("msgpack-array-like-start")
    return h


class Flow:
    def __init__(self):
        self.pk = 0
        self.by = 0
        self.t0 = None
        self.t1 = None
        self.sizes = []
        self.sample = bytearray()
        self.strings = collections.Counter()
        self.hints = set()
        self.dirs = collections.Counter()
        self.times = []

    def add(self, t, payload, proto, direction):
        self.pk += 1
        self.by += len(payload)
        self.t0 = t if self.t0 is None else min(self.t0, t)
        self.t1 = t if self.t1 is None else max(self.t1, t)
        self.sizes.append(len(payload))
        self.dirs[direction] += len(payload)
        self.times.append((t, len(payload), direction))
        if len(self.sample) < 200000:
            self.sample += payload[:600]
        for s in STR_RE.findall(payload[:600])[:3]:
            self.strings[s.decode()] += 1
        self.hints |= hints(proto, payload)


def verdict(f):
    if f.by < 2000:
        return "too little data"
    e = entropy(bytes(f.sample))
    pr = sum(1 for x in f.sample if 32 <= x < 127 or x in (9, 10, 13)) / max(1, len(f.sample))
    if e > 7.5 and pr < 0.45:
        return "RANDOM-LOOKING (entropy %.2f): encrypted or compressed" % e
    if e > 6.5:
        return "mixed (entropy %.2f): partly structured or compressed" % e
    return "STRUCTURED (entropy %.2f): worth decoding" % e


def fmt_t(t):
    if t > 1e8:
        return datetime.fromtimestamp(t, timezone.utc).strftime("%H:%M:%S.%f")[:-3] + "Z"
    return "%.3f" % t


# ----------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description="Offline probe of a saved pcap/pcapng file")
    ap.add_argument("file")
    ap.add_argument("--top", type=int, default=6, help="flows to show (by bytes)")
    ap.add_argument("--timeline", type=int, metavar="N", help="bytes per bucket for flow rank N (1 = busiest)")
    ap.add_argument("--bucket", type=float, default=5.0, help="timeline bucket seconds")
    ap.add_argument("--dump", type=int, metavar="N", help="hex of first packets of flow rank N")
    ap.add_argument("--packets", type=int, default=5)
    a = ap.parse_args()

    flows = collections.defaultdict(Flow)
    skipped = 0
    npk = 0
    for t, link, raw in read_capture(a.file):
        npk += 1
        d = ip_payload(link, raw)
        if d is None:
            skipped += 1
            continue
        proto, src, dst, sp, dp, pl = d
        if not pl:
            continue
        a_, b_ = (src, sp), (dst, dp)
        key = (proto,) + (a_ + b_ if a_ <= b_ else b_ + a_)
        flows[key].add(t, pl, proto, "a>b" if a_ <= b_ else "b>a")

    ranked = sorted(flows.items(), key=lambda kv: -kv[1].by)
    print("packets read: %d, not decoded (non-IP etc.): %d, flows with payload: %d" % (npk, skipped, len(flows)))
    for i, (k, f) in enumerate(ranked[:a.top], 1):
        proto, h1, p1, h2, p2 = k
        sz = sorted(f.sizes)
        print("\n#%d %s %s:%d <-> %s:%d" % (i, proto, h1, p1, h2, p2))
        print("   %d packets, %d bytes, %s .. %s (%.1f s)" % (f.pk, f.by, fmt_t(f.t0), fmt_t(f.t1), f.t1 - f.t0))
        print("   payload size min/median/max: %d / %d / %d; bytes a>b %d, b>a %d" % (
            sz[0], sz[len(sz) // 2], sz[-1], f.dirs["a>b"], f.dirs["b>a"]))
        print("   verdict:", verdict(f))
        if f.hints:
            print("   hints:", ", ".join(sorted(f.hints)))
        if f.strings:
            print("   plain strings:", "; ".join(s[:40] for s, _ in f.strings.most_common(5)))
        if a.timeline == i:
            buckets = collections.Counter()
            for t, n, _ in f.times:
                buckets[int((t - f.t0) // a.bucket)] += n
            print("   timeline (%gs buckets, bytes):" % a.bucket)
            for b in range(max(buckets) + 1):
                print("     +%6.0fs %s %d" % (b * a.bucket, "#" * min(60, buckets[b] // 200), buckets[b]))
        if a.dump == i:
            n = 0
            print("   first packets (hex, 48 bytes each):")
            shown = 0
            for t, link, raw in read_capture(a.file):
                d = ip_payload(link, raw)
                if not d or not d[5]:
                    continue
                proto2, s, dd, sp2, dp2, pl = d
                k2 = (proto2,) + ((s, sp2, dd, dp2) if (s, sp2) <= (dd, dp2) else (dd, dp2, s, sp2))
                if k2 == k:
                    print("     %s %4d  %s" % (fmt_t(t), len(pl), pl[:48].hex(" ")))
                    shown += 1
                    if shown >= a.packets:
                        break

    # bulk downloads (almost all bytes one way, e.g. asset files over TLS) say nothing about the game stream
    def _bulk(f):
        lo = min(f.dirs.values()) if len(f.dirs) > 1 else 0
        return lo < 0.02 * f.by
    random_big = [f for _, f in ranked[:3] if f.by >= 20000 and not _bulk(f) and verdict(f).startswith("RANDOM")]
    print()
    if random_big:
        print("STOP RULE: the busiest flow(s) are random-looking. The stream is opaque from the outside.")
        print("Report this to the user. Do not go further (certificates, decrypting proxy, key extraction)")
        print("without asking them again.")


if __name__ == "__main__":
    main()
