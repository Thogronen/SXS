r"""Offline: name every server message in a saved capture of the game's KCP stream. READ-ONLY on files.

  python scripts\sxs_stream.py captures\run1.pcap            # table of message types seen
  python scripts\sxs_stream.py captures\run1.pcap --grep BAG # only types whose name contains BAG
  python scripts\sxs_stream.py captures\run1.pcap --dump MAP_ENTITY_LIST --n 1   # raw msgpack tree of first records

Never touches a network, the game or a server. Output has no personal data except with --dump
of login messages (do not paste those anywhere). Keep captures\ out of git (it is in .git/info/exclude).

Format (measured on run1, 2026-12-21; see notes\live_data.md section 6/7):
  UDP server port (found automatically: the busiest UDP flow with KCP headers) carries KCP (conv, cmd 0x51 push,
  frg, wnd, ts, sn, una, len). Reassemble pushes by sn. The byte stream is records:
      F0 F0 | len u16 LE | MsgType u16 LE | 0000 | 0000     (12-byte header), then len body bytes
  body = opcode u16 LE (class GetOpCode in decompiled Common) + MessagePack of that class ([Key] arrays).
  MsgType numbers are Common.MsgType; MAP_MSG_PACKAGE (11618) wraps MAP_ENTITY_ADD/REMOVE etc.
"""
import argparse, collections, glob, os, re, struct, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcap_probe as P

DEC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "decompiled")


def load_names():
    ops = {}
    for f in glob.glob(os.path.join(DEC, "src_*", "**", "*.cs"), recursive=True):
        t = open(f, encoding="utf8", errors="ignore").read()
        for m in re.finditer(r"public override ushort GetOpCode\(\)\s*\{\s*return (\d+);", t):
            ops.setdefault(int(m.group(1)), os.path.basename(f)[:-3])
    mt = {}
    txt = open(os.path.join(DEC, "src_Console", "Common", "MsgType.cs"), encoding="utf8").read()
    for m in re.finditer(r"(\w+) = (\d+),", txt):
        mt[int(m.group(2))] = m.group(1)
    return ops, mt


def kcp_streams(path):
    """Return {'up': bytes, 'down': bytes} for the busiest UDP flow whose payloads look like KCP."""
    cand = collections.Counter()
    for t, l, r in P.read_capture(path):
        d = P.ip_payload(l, r)
        if d and d[0] == "UDP" and len(d[5]) >= 24 and d[5][4] in (0x51, 0x52, 0x53, 0x54):
            cand[(d[1], d[3]) if d[3] < d[4] else (d[2], d[4])] += len(d[5])
    if not cand:
        sys.exit("no KCP-looking UDP flow found")
    server = cand.most_common(1)[0][0]
    segs = {"up": {}, "down": {}}
    conv = None
    for t, l, r in P.read_capture(path):
        d = P.ip_payload(l, r)
        if not d or d[0] != "UDP":
            continue
        proto, s, dd, sp, dp, pl = d
        if (s, sp) == server:
            dr = "down"
        elif (dd, dp) == server:
            dr = "up"
        else:
            continue
        o = 0
        while o + 24 <= len(pl):
            cv, cmd, frg, wnd, ts, sn, una, ln = struct.unpack("<IBBHIIII", pl[o:o + 24])
            if cmd not in (0x51, 0x52, 0x53, 0x54) or ln > 20000 or o + 24 + ln > len(pl):
                break
            conv = conv or cv
            if cmd == 0x51 and cv == conv:
                segs[dr].setdefault(sn, pl[o + 24:o + 24 + ln])
            o += 24 + ln
    return {k: b"".join(v[s] for s in sorted(v)) for k, v in segs.items()}, server


def frames(stream):
    """Server-to-client records as (offset, msgtype, body). Two headers, 12 and 14 bytes: F0 F0 | len u16 | type u16 | 6 bytes,
    and for long messages (map entity list, login data) A5 A5 | len u32 | type u16 | 6 bytes."""
    pos = 0
    while pos + 12 <= len(stream):
        if stream[pos:pos + 2] == b"\xf0\xf0":
            head, (ln, mt) = 12, struct.unpack("<HH", stream[pos + 2:pos + 6])
        elif stream[pos:pos + 2] == b"\xa5\xa5":
            head, (ln, mt) = 14, struct.unpack("<IH", stream[pos + 2:pos + 8])
        else:
            return
        yield pos, mt, stream[pos + head:pos + head + ln]
        pos += head + ln


def records(stream):
    for _, mt, body in frames(stream):
        yield mt, body


class R:
    """Minimal MessagePack reader. Maps are returned as ('map', [(k, v)...])."""
    def __init__(s, b): s.b, s.p = b, 0
    def u(s, n): v = int.from_bytes(s.b[s.p:s.p + n], "big"); s.p += n; return v
    def i(s, n): v = int.from_bytes(s.b[s.p:s.p + n], "big", signed=True); s.p += n; return v
    def raw(s, n): v = s.b[s.p:s.p + n]; s.p += n; return v
    def val(s):
        c = s.b[s.p]; s.p += 1
        if c <= 0x7f: return c
        if c >= 0xe0: return c - 256
        if 0x80 <= c <= 0x8f: return ("map", [(s.val(), s.val()) for _ in range(c & 15)])
        if 0x90 <= c <= 0x9f: return [s.val() for _ in range(c & 15)]
        if 0xa0 <= c <= 0xbf: return s.raw(c & 31).decode("utf8", "replace")
        if c == 0xc0: return None
        if c in (0xc2, 0xc3): return c == 0xc3
        if c in (0xc4, 0xc5, 0xc6): return ("bin", len(s.raw(s.u({0xc4: 1, 0xc5: 2, 0xc6: 4}[c]))))
        if c == 0xca: return struct.unpack(">f", s.raw(4))[0]
        if c == 0xcb: return struct.unpack(">d", s.raw(8))[0]
        if c in (0xcc, 0xcd, 0xce, 0xcf): return s.u({0xcc: 1, 0xcd: 2, 0xce: 4, 0xcf: 8}[c])
        if c in (0xd0, 0xd1, 0xd2, 0xd3): return s.i({0xd0: 1, 0xd1: 2, 0xd2: 4, 0xd3: 8}[c])
        if c in (0xd9, 0xda, 0xdb): return s.raw(s.u({0xd9: 1, 0xda: 2, 0xdb: 4}[c])).decode("utf8", "replace")
        if c in (0xdc, 0xdd): return [s.val() for _ in range(s.u(2 if c == 0xdc else 4))]
        if c in (0xde, 0xdf): return ("map", [(s.val(), s.val()) for _ in range(s.u(2 if c == 0xde else 4))])
        if c in (0xd4, 0xd5, 0xd6, 0xd7, 0xd8): n = {0xd4: 1, 0xd5: 2, 0xd6: 4, 0xd7: 8, 0xd8: 16}[c]; t = s.i(1); s.raw(n); return ("ext", t, n)
        if c in (0xc7, 0xc8, 0xc9): n = s.u({0xc7: 1, 0xc8: 2, 0xc9: 4}[c]); t = s.i(1); s.raw(n); return ("ext", t, n)
        raise ValueError("bad msgpack byte %02x" % c)


def show(v, d=0, maxd=5, maxn=8):
    if isinstance(v, list):
        if d >= maxd: return "[..%d]" % len(v)
        return "[" + ", ".join(show(x, d + 1, maxd, maxn) for x in v[:maxn]) + (", ..+%d" % (len(v) - maxn) if len(v) > maxn else "") + "]"
    if isinstance(v, tuple) and v and v[0] == "map": return "{" + ", ".join("%s:%s" % (show(k, d + 1, maxd, maxn), show(x, d + 1, maxd, maxn)) for k, x in v[1][:maxn]) + "}"
    return repr(v)[:60]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--grep")
    ap.add_argument("--dump")
    ap.add_argument("--n", type=int, default=1)
    a = ap.parse_args()
    ops, mt = load_names()
    streams, server = kcp_streams(a.file)
    print("KCP server flow found; down %d bytes, up %d bytes" % (len(streams["down"]), len(streams["up"])))
    rows = collections.defaultdict(lambda: [0, 0, collections.Counter()])
    shown = 0
    for t, body in records(streams["down"]):
        name = mt.get(t, str(t))
        if len(body) >= 2:
            op = struct.unpack("<H", body[:2])[0]
            cls = ops.get(op, "?%d" % op)
        else:
            cls = "(empty)"
        r = rows[name]; r[0] += 1; r[1] += len(body); r[2][cls] += 1
        if a.dump and name == a.dump and shown < a.n and len(body) > 2:
            shown += 1
            try:
                rd = R(body[2:]); v = rd.val()
                print("--", name, cls, len(body), "bytes; msgpack consumed", rd.p, "\n  ", show(v)[:1500])
            except Exception as e:
                print("--", name, cls, "decode error", e)
    if a.dump:
        return
    print("%-48s %6s %9s  body classes" % ("MsgType", "count", "bytes"))
    for name, (n, by, cl) in sorted(rows.items(), key=lambda kv: -kv[1][1]):
        if a.grep and a.grep.lower() not in name.lower():
            continue
        print("%-48s %6d %9d  %s" % (name, n, by, ", ".join("%s x%d" % kv for kv in cl.most_common(3))))


if __name__ == "__main__":
    main()
