r"""Offline schema-aware decoder for a saved capture of the game's KCP stream. READ-ONLY on files.

  python scripts\sxs_decode.py captures\run1.pcap --summary            # lists, classes, components decoded / failed
  python scripts\sxs_decode.py captures\run1.pcap --timeline TYPE      # timed record list for a msg type name
  python scripts\sxs_decode.py captures\run1.pcap --entities           # entity-list summary by ClassId
  python scripts\sxs_decode.py captures\run1.pcap --events             # map add/remove/modification events, timed

Never touches a network, the game or a server. Do not paste output that contains ids from login messages.
Builds on sxs_stream.py (KCP reassembly, record framing). Layout facts (code-verified against
decompiled\src_Console, measured on run1 2026-12-21; see notes\live_data.md section 8):

  record body = u16 LE opcode + MessagePack of that class                       (sections 6/7)
  EcEntity    = msgpack [ClassId, [ContainerId, EntityId], <array header N>, N x component]
  component   = RAW u16 LE opcode (GetOpCode of the component class) + msgpack body ([Key] array)
  MsgPackage  = MapMsgPackageMsg: [Datas] with Datas = [[MsgType, <polymorphic Msg>]...]

Field types come from the generated formatters (MessagePack.Formatters*\*Formatter.cs, Deserialize order),
names from the class files. Anything the schema cannot read is reported, never guessed.
"""
import argparse, collections, glob, os, re, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sxs_stream as S
import pcap_probe as P

DEC = os.path.join(HERE, "..", "decompiled", "src_Console")


# ------------------------------------------------------------------ schema from decompiled code
class Schema:
    def __init__(self):
        self.ops = {}        # opcode -> class name
        self.cls_op = {}
        self.fields = {}     # class -> {idx: type string}
        self.names = {}      # class -> {idx: field name}
        self.enums = set()
        self.has_sub = set()
        self.load()

    def load(self):
        # the original decompile, then the code from the latest patch update on top (it wins)
        newer = sorted(glob.glob(os.path.join(HERE, "..", "data", "update_pull", "[0-9]*_*", "src")), key=os.path.getmtime)[-1:]
        first = {}
        for f in [f for d in newer + [DEC] for f in glob.glob(os.path.join(d, "**", "*.cs"), recursive=True)]:
            key = os.path.basename(f) + "|" + os.path.basename(os.path.dirname(f))
            if first.setdefault(key, f) != f:
                continue
            if "MessagePack.Resolvers" in f:
                continue
            t = open(f, encoding="utf8", errors="ignore").read()
            base = os.path.basename(f)[:-3]
            if "MessagePack.Formatters" in f and f.endswith("Formatter.cs"):
                m = re.search(r"IMessagePackFormatter<(\w+)>", t)
                if m:
                    self.fields[m.group(1)] = self.parse_formatter(t)
                continue
            for m in re.finditer(r"public (?:override|virtual) ushort GetOpCode\(\)\s*\{\s*return (\d+);", t):
                self.ops.setdefault(int(m.group(1)), base)
                self.cls_op[base] = int(m.group(1))
            for m in re.finditer(r"class \w+(?:<[^>]*>)?\s*:\s*(\w+)", t):
                self.has_sub.add(m.group(1))
            for m in re.finditer(r"public enum (\w+)", t):
                self.enums.add(m.group(1))
            for m in re.finditer(r"\[Key\((\d+)\)\]\s*(?:\[[^\]]*\]\s*)*public ([\w<>,\[\]\? ()]+?) (\w+)(?:;| =|\s*\{)", t):
                self.names.setdefault(base, {})[int(m.group(1))] = m.group(3)

    @staticmethod
    def parse_formatter(t):
        d = t.split("Deserialize(", 1)[-1]
        out = {}
        pat = re.compile(r"(?:case (\d+):|if \(i == (\d+)\))\s*\{?\s*[\w\.]+ = (?:MessagePackBinary\.Read(\w+)\(|FormatterResolverExtensions\.GetFormatterWithVerify<(.+?)>\(formatterResolver\)\.Deserialize)")
        for m in pat.finditer(d):
            idx = int(m.group(1) or m.group(2))
            out[idx] = m.group(3) or m.group(4)
        return out


SC = None


class Fail(Exception):
    pass


# ------------------------------------------------------------------ msgpack token reader
class Rd:
    def __init__(s, b, p=0): s.b, s.p = b, p

    def take(s, n):
        if s.p + n > len(s.b): raise Fail("eof")
        v = s.b[s.p:s.p + n]; s.p += n; return v

    def hdr(s):
        """read an array header -> n, or None for nil"""
        c = s.take(1)[0]
        if 0x90 <= c <= 0x9f: return c & 15
        if c == 0xdc: return struct.unpack(">H", s.take(2))[0]
        if c == 0xdd: return struct.unpack(">I", s.take(4))[0]
        if c == 0xc0: return None
        raise Fail("array header expected, got %02x" % c)

    def mhdr(s):
        c = s.take(1)[0]
        if 0x80 <= c <= 0x8f: return c & 15
        if c == 0xde: return struct.unpack(">H", s.take(2))[0]
        if c == 0xdf: return struct.unpack(">I", s.take(4))[0]
        if c == 0xc0: return None
        raise Fail("map header expected, got %02x" % c)

    def num(s):
        c = s.take(1)[0]
        if c <= 0x7f: return c
        if c >= 0xe0: return c - 256
        if c in (0xcc, 0xcd, 0xce, 0xcf): return int.from_bytes(s.take({0xcc: 1, 0xcd: 2, 0xce: 4, 0xcf: 8}[c]), "big")
        if c in (0xd0, 0xd1, 0xd2, 0xd3): return int.from_bytes(s.take({0xd0: 1, 0xd1: 2, 0xd2: 4, 0xd3: 8}[c]), "big", signed=True)
        if c == 0xca: return struct.unpack(">f", s.take(4))[0]
        if c == 0xcb: return struct.unpack(">d", s.take(8))[0]
        if c == 0xc0: return None
        raise Fail("number expected, got %02x" % c)

    def boolean(s):
        c = s.take(1)[0]
        if c in (0xc2, 0xc3): return c == 0xc3
        raise Fail("bool expected, got %02x" % c)

    def string(s):
        c = s.take(1)[0]
        if 0xa0 <= c <= 0xbf: n = c & 31
        elif c == 0xd9: n = s.take(1)[0]
        elif c == 0xda: n = struct.unpack(">H", s.take(2))[0]
        elif c == 0xdb: n = struct.unpack(">I", s.take(4))[0]
        elif c == 0xc0: return None
        else: raise Fail("string expected, got %02x" % c)
        return s.take(n).decode("utf8", "replace")

    def skip(s):
        """generic skip of one value (only valid when floats carry the 0xca marker)"""
        c = s.take(1)[0]
        if c <= 0x7f or c >= 0xe0 or c in (0xc0, 0xc2, 0xc3): return
        if 0x80 <= c <= 0x8f:
            for _ in range((c & 15) * 2): s.skip()
            return
        if 0x90 <= c <= 0x9f:
            for _ in range(c & 15): s.skip()
            return
        if 0xa0 <= c <= 0xbf: s.take(c & 31); return
        fixed = {0xcc: 1, 0xcd: 2, 0xce: 4, 0xcf: 8, 0xd0: 1, 0xd1: 2, 0xd2: 4, 0xd3: 8, 0xca: 4, 0xcb: 8,
                 0xd4: 2, 0xd5: 3, 0xd6: 5, 0xd7: 9, 0xd8: 17}
        if c in fixed: s.take(fixed[c]); return
        if c in (0xd9, 0xc4): s.take(s.take(1)[0]); return
        if c in (0xda, 0xc5): s.take(struct.unpack(">H", s.take(2))[0]); return
        if c in (0xdb, 0xc6): s.take(struct.unpack(">I", s.take(4))[0]); return
        if c in (0xdc, 0xdd):
            for _ in range(struct.unpack(">H" if c == 0xdc else ">I", s.take(2 if c == 0xdc else 4))[0]): s.skip()
            return
        if c in (0xde, 0xdf):
            for _ in range(2 * struct.unpack(">H" if c == 0xde else ">I", s.take(2 if c == 0xde else 4))[0]): s.skip()
            return
        raise Fail("skip: bad byte %02x" % c)

    def float_(s, w):
        # measured: this build writes floats as raw big-endian bytes with NO 0xca/0xcb marker (e.g. scale 3f800000)
        if s.b[s.p] == (0xca if w == 4 else 0xcb):  # login data writes the marker after all
            s.p += 1
        return struct.unpack(">f" if w == 4 else ">d", s.take(w))[0]


RAWVEC = {"Vector2": 2, "Vector3": 3, "Vector4": 4, "Quaternion": 4, "Color": 4, "Vector2Int": 0}


def read_type(r, t, depth=0):
    """Read one value of C# type t (string) with reader r."""
    t = t.strip()
    if depth > 60: raise Fail("depth")
    if t in ("Int32", "int", "Int64", "long", "UInt64", "UInt32", "ulong", "uint", "Byte", "byte", "short", "ushort", "sbyte", "UInt16", "Int16"):
        return r.num()
    if t in ("Boolean", "bool"): return r.boolean()
    if t in ("Single", "float"): return r.float_(4)
    if t in ("Double", "double"): return r.float_(8)
    if t in RAWVEC: return [r.float_(4) for _ in range(RAWVEC[t])]
    if t in ("string",): return r.string()
    if t.endswith("?"):
        if r.b[r.p] == 0xc0:
            r.p += 1; return None
        return read_type(r, t[:-1], depth + 1)
    if t in ("DateTime", "TimeSpan", "DateTimeOffset"):
        if r.b[r.p] in (0xd6, 0xd7, 0xc7):      # msgpack timestamp-style ext
            c = r.take(1)[0]
            n = {0xd6: 4, 0xd7: 8}.get(c) or r.take(1)[0]
            et = r.take(1)[0]
            return ("ts", et, int.from_bytes(r.take(n), "big"))
        return r.num()
    if t.endswith("[]"):
        el = t[:-2]
        if el in ("byte", "Byte"):
            c = r.take(1)[0]
            if c == 0xc0: return None
            n = {0xc4: 1, 0xc5: 2, 0xc6: 4}.get(c)
            if n is None: raise Fail("bin expected %02x" % c)
            return ("bin", len(r.take(int.from_bytes(r.take(n), "big"))))
        n = r.hdr()
        return None if n is None else [read_type(r, el, depth + 1) for _ in range(n)]
    m = re.match(r"(?:List|HashSet|Queue|Stack|IList|IReadOnlyList)<(.+)>$", t)
    if m:
        n = r.hdr()
        return None if n is None else [read_type(r, m.group(1), depth + 1) for _ in range(n)]
    m = re.match(r"(?:Dictionary|SortedDictionary|IDictionary)<(.+)>$", t)
    if m:
        kt, vt = split_generic(m.group(1))
        n = r.mhdr()
        if n is None: return None
        return [(read_type(r, kt, depth + 1), read_type(r, vt, depth + 1)) for _ in range(n)]
    m = re.match(r"Tuple<(.+)>$", t)
    if m:
        parts = split_generic(m.group(1))
        n = r.hdr()
        return [read_type(r, p, depth + 1) for p in parts]
    if t.startswith("(") and t.endswith(")"):  # tuple written as (int, SomeEnum): an array of its parts
        r.hdr()
        return tuple(read_type(r, p.split()[0], depth + 1) for p in split_generic(t[1:-1]))
    if t.endswith(".DataKey"):  # composite dictionary key: an array of numbers
        n = r.hdr()
        return tuple(r.num() for _ in range(n))
    if t == "EcEntity": return read_entity(r)
    if t == "EcEntityIdentifier":
        n = r.hdr(); return [r.num(), r.num()] + [skip1(r) for _ in range(n - 2)]
    if t in SC.enums: return r.num()
    if t in SC.fields and t not in SC.has_sub: return read_obj(r, t, depth + 1)
    if t.endswith("DataWrap") and r.b[r.p] == 0x91 and t[:-4] in SC.fields:  # storage wrapper: a one-item list around the data
        r.p += 1
        return read_obj(r, t[:-4], depth + 1)
    return read_poly(r, t, depth)


def read_poly(r, t, depth=0):
    """Polymorphic field (abstract class / interface / MySerializable): nil, or RAW u16 LE opcode + msgpack body of the concrete class."""
    op = struct.unpack("<H", r.take(2))[0]
    if op == 0:
        return None
    cls = SC.ops.get(op)
    if cls is None or cls not in SC.fields:
        raise Fail("poly %s: unknown opcode %d (%s)" % (t, op, cls))
    return (cls, read_obj(r, cls, depth + 1))


def skip1(r): r.skip()


def split_generic(s):
    out, d, cur = [], 0, ""
    for ch in s:
        if ch in "<(": d += 1
        if ch in ">)": d -= 1
        if ch == "," and d == 0: out.append(cur); cur = ""
        else: cur += ch
    out.append(cur)
    return [x.strip() for x in out]


def read_obj(r, cls, depth=0):
    """Read a [Key]-array object by its formatter schema."""
    fl = SC.fields.get(cls)
    n = r.hdr()
    if n is None: return None
    out = {}
    for i in range(n):
        t = fl.get(i) if fl else None
        nm = SC.names.get(cls, {}).get(i, "k%d" % i)
        if t is None:
            r.skip(); continue
        out[nm] = read_type(r, t, depth + 1)
    return out


# ------------------------------------------------------------------ entity / component reading
def read_entity(r):
    n = r.hdr()
    if n is None: return None
    cid = r.num()
    ident = read_type(r, "EcEntityIdentifier")
    ncomp = r.hdr()
    comps = []
    for _ in range(ncomp):
        op = struct.unpack("<H", r.take(2))[0]
        cls = SC.ops.get(op, "?%d" % op)
        p0 = r.p
        try:
            if cls.startswith("?") or cls not in SC.fields:
                r.skip()  # a component newer than the schema: one MessagePack value, stepped over
                comps.append((cls, {}))
                continue
            body = read_obj(r, cls)
        except Fail:
            r.p = p0; r.skip()  # unreadable inside (newer than the schema): step over the whole component
            body = {}
        comps.append((cls, body))
    for _ in range(n - 3): r.skip()
    return {"class": cid, "id": ident, "comps": comps}


def read_entity_list(body):
    r = Rd(body, 2)
    assert r.hdr() >= 2
    mapid = r.num()
    n = r.hdr()
    ents, err = [], None
    for i in range(n):
        try:
            ents.append(read_entity(r))
        except Fail as e:
            err = (i, str(e)); break
    return mapid, n, ents, err


def read_package(body):
    """MAP_MSG_PACKAGE body (opcode + MapMsgPackageMsg) -> list of (MsgType number, class name, decoded body) or raises Fail."""
    r = Rd(body, 2)
    r.hdr()
    n = r.hdr()
    out = []
    for _ in range(n):
        k = r.hdr()
        mtv = r.num()
        # Msg is polymorphic: RAW u16 opcode + msgpack body
        op = struct.unpack("<H", r.take(2))[0]
        cls = SC.ops.get(op, "?%d" % op)
        if cls not in SC.fields:
            out.append((mtv, cls, ("undecoded",))); raise Fail("package item %s: no schema (%d items decoded)" % (cls, len(out)))
        try:
            out.append((mtv, cls, read_obj(r, cls)))
        except Fail as e:
            out.append((mtv, cls, ("fail", str(e)))); raise Fail("package item %s: %s" % (cls, e)) from None
        for _ in range(k - 2): r.skip()
    return out


# ------------------------------------------------------------------ timed stream
def timed_records(path, latest=False):
    """Like sxs_stream.kcp_streams but keeps the capture time of each KCP segment: yields (t, msgtype, body)."""
    cand = collections.Counter()
    for t, l, rr in P.read_capture(path):
        d = P.ip_payload(l, rr)
        if d and d[0] == "UDP" and len(d[5]) >= 24 and d[5][4] in (0x51, 0x52, 0x53, 0x54):
            cand[(d[1], d[3]) if d[3] < d[4] else (d[2], d[4])] += len(d[5])
    server = cand.most_common(1)[0][0]
    if latest:   # live watching: the server of the newest game packet
        for t, l, rr in P.read_capture(path):
            d = P.ip_payload(l, rr)
            if d and d[0] == "UDP" and len(d[5]) >= 24 and d[5][4] in (0x51, 0x52, 0x53, 0x54):
                server = (d[1], d[3]) if d[3] < d[4] else (d[2], d[4])
    segs = {"up": {}, "down": {}}
    tm = {"up": {}, "down": {}}
    # a game restart during the capture opens a new KCP conversation: read the one that carries the most data
    size = collections.Counter(); last = None
    for t, l, rr in P.read_capture(path):
        d = P.ip_payload(l, rr)
        if d and d[0] == "UDP" and (d[1], d[3]) == server and len(d[5]) >= 24 and d[5][4] in (0x51, 0x52, 0x53, 0x54):
            last = struct.unpack("<I", d[5][:4])[0]
            size[last] += len(d[5])
    conv = last if latest else size.most_common(1)[0][0]; t0 = None
    for t, l, rr in P.read_capture(path):
        d = P.ip_payload(l, rr)
        if not d or d[0] != "UDP": continue
        proto, s, dd, sp, dp, pl = d
        dr = "down" if (s, sp) == server else "up" if (dd, dp) == server else None
        if not dr: continue
        t0 = t0 or t
        o = 0
        while o + 24 <= len(pl):
            cv, cmd, frg, wnd, ts, sn, una, ln = struct.unpack("<IBBHIIII", pl[o:o + 24])
            if cmd not in (0x51, 0x52, 0x53, 0x54) or ln > 20000 or o + 24 + ln > len(pl): break
            if cmd == 0x51 and cv == conv and sn not in segs[dr]:
                segs[dr][sn] = pl[o + 24:o + 24 + ln]; tm[dr][sn] = t - t0
            o += 24 + ln
    out = {}
    for dr in ("up", "down"):
        buf = b""; marks = []
        for sn in sorted(segs[dr]):
            marks.append((len(buf), tm[dr][sn])); buf += segs[dr][sn]
        out[dr] = (buf, marks)
    return out


def stamped(buf, marks):
    import bisect
    offs = [m[0] for m in marks]
    for pos, mt, body in S.frames(buf):
        i = bisect.bisect_right(offs, pos) - 1
        yield marks[i][1], mt, body


def stamped_up(buf, marks):
    """Client-to-server stream: 16-byte header  F0 F0 | len u16 | MsgType u16 | 00 00 | 8 more bytes (request handle?) ; then len body bytes."""
    import bisect
    offs = [m[0] for m in marks]
    pos = 0
    while pos + 16 <= len(buf) and buf[pos:pos + 2] == b"\xf0\xf0":
        ln, mtp = struct.unpack("<HH", buf[pos + 2:pos + 6])
        i = bisect.bisect_right(offs, pos) - 1
        yield marks[i][1], mtp, buf[pos + 8:pos + 16], buf[pos + 16:pos + 16 + ln]
        pos += 16 + ln


def build_events(recs, mt):
    """Walk all map records in time order. Returns (registry, events).
    registry: (container, entity) -> (ClassId, {component: body}) as last seen
    events: (t, kind, ident, classid, detail) kind in LIST/ADD/REMOVE/MOD:<Modification class>"""
    reg, ev = {}, []
    for t, m, b in recs:
        nm = mt.get(m)
        if nm == "MAP_ENTITY_LIST":
            mapid, n, ents, err = read_entity_list(b)
            for e in ents:
                reg[tuple(e["id"])] = (e["class"], {c: v for c, v in e["comps"]}); ev.append((t, "LIST", tuple(e["id"]), e["class"], mapid))
        elif nm == "MAP_MSG_PACKAGE":
            try: items = read_package(b)
            except Fail: continue
            for mtv, cls, v in items:
                if cls == "MapEntityAddMsg":
                    e = v["Entity"]; reg[tuple(e["id"])] = (e["class"], {c: x for c, x in e["comps"]}); ev.append((t, "ADD", tuple(e["id"]), e["class"], v["LoEntityId"]))
                elif cls == "MapEntityRemoveMsg":
                    i = tuple(v["EntityId"]); ev.append((t, "REMOVE", i, reg.get(i, (None,))[0], v["UserData"]))
                elif cls == "MapModificationMsg":
                    mod = v["Modifaction"]; i = tuple(mod[1]["k0"])
                    ev.append((t, "MOD:" + mod[0], i, reg.get(i, (None,))[0], {k: x for k, x in mod[1].items() if k != "k0"}))
    return reg, ev


def entity_pos(reg, i):
    c = reg.get(i)
    g = c and c[1].get("GridTransformComponent")
    return (g["MyPos"]["X"], g["MyPos"]["Y"]) if g else None


def own_player_id(reg):
    for i, (cls, comps) in reg.items():
        if cls == 3001 and "CharacterComponent" in comps:
            return comps["CharacterComponent"]["TargetData"][1]["k1"]


def node_report(ev, reg, classes):
    """Per gather-node class: ADD/REMOVE pairs by grid position. REMOVE with LongData = taken by that player id (reported only as self/other)."""
    own = own_player_id(reg)
    last_add, taken_at = {}, {}
    rows = collections.defaultdict(list)
    for t, kind, i, cls, det in ev:
        if cls not in classes and not (kind in ("ADD", "LIST") and cls in classes): continue
        p = entity_pos(reg, i)
        if kind in ("ADD", "LIST"):
            if (cls, p) in taken_at:
                rows[cls].append(("respawn", p, t - taken_at.pop((cls, p))))
            last_add[(cls, p)] = t
        elif kind == "REMOVE":
            if det and det[0] == "LongData":
                who = "self" if det[1]["Val"] == own else "other"
                taken_at[(cls, p)] = t
                rows[cls].append(("taken", p, t, who, t - last_add.get((cls, p), t)))
            else:
                rows[cls].append(("left-view", p, t))
    return rows


def decode_record(body):
    """Decode any server record body (opcode + msgpack) by its class schema -> (class, value) ; Fail if unsupported."""
    op = struct.unpack("<H", body[:2])[0]
    cls = SC.ops.get(op, "?%d" % op)
    if cls not in SC.fields:
        raise Fail("no schema for %s" % cls)
    r = Rd(body, 2)
    return cls, read_obj(r, cls)


def main():
    global SC
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--summary", action="store_true")
    ap.add_argument("--timeline")
    ap.add_argument("--entities", action="store_true")
    ap.add_argument("--events", action="store_true")
    ap.add_argument("--dump", help="decode records of this MsgType name (or number) with the schema")
    ap.add_argument("--up", help="client-to-server stream: 'all' for counts, or a request class name (e.g. PlayerStageTouchRequest) to time against own takes")
    ap.add_argument("--n", type=int, default=5)
    ap.add_argument("--width", type=int, default=600)
    ap.add_argument("--nodes", help="comma list of entity ClassIds, e.g. 8011,8021,8031: taken / respawn report")
    a = ap.parse_args()
    SC = Schema()
    ops, mt = S.load_names()
    st = timed_records(a.file)
    recs = list(stamped(*st["down"]))
    print("schemas: %d component/message formatters, %d opcodes; %d down records over %.0f s" % (len(SC.fields), len(SC.ops), len(recs), recs[-1][0]))
    if a.timeline:
        for t, m, b in recs:
            if mt.get(m, str(m)) == a.timeline:
                print("%7.1fs %5d bytes %s" % (t, len(b), SC.ops.get(struct.unpack("<H", b[:2])[0], "?") if len(b) >= 2 else ""))
    if a.summary or a.entities:
        cc = collections.Counter(); fails = collections.Counter(); nent = 0
        for t, m, b in recs:
            if mt.get(m) == "MAP_ENTITY_LIST":
                mapid, n, ents, err = read_entity_list(b)
                print("%7.1fs MAP_ENTITY_LIST map %d: %d entities declared, %d decoded%s" % (t, mapid, n, len(ents), "  ERR %s" % (err,) if err else ""))
                for e in ents:
                    cc[e["class"]] += 1
                nent += len(ents)
        print("entity classes in lists:", dict(cc.most_common(40)))
    if a.dump:
        n = 0
        for t, m, b in recs:
            if mt.get(m, str(m)) == a.dump and len(b) > 2 and n < a.n:
                n += 1
                try:
                    cls, v = decode_record(b)
                    print("%7.1fs %s %s" % (t, cls, str(v)[:a.width]))
                except Fail as e:
                    print("%7.1fs decode failed: %s" % (t, e))
    if a.up:
        up = list(stamped_up(*st["up"]))
        cc = collections.Counter()
        for t, m, hx, b in up:
            cls = SC.ops.get(struct.unpack("<H", b[:2])[0], "?") if len(b) >= 2 else "(empty)"
            cc[(mt.get(m, m), cls)] += 1
        print("up records %d; by (MsgType, request class):" % len(up))
        for k, n in cc.most_common(25): print("  %5d %s" % (n, k))
        if a.up != "all":
            reg, ev = build_events(recs, mt); own = own_player_id(reg)
            tr = [t for t, m, hx, b in up if len(b) >= 2 and SC.ops.get(struct.unpack("<H", b[:2])[0]) == a.up]
            takes = [e[0] for e in ev if e[1] == "REMOVE" and e[4] and e[4][0] == "LongData" and e[4][1]["Val"] == own]
            import bisect
            ds = []
            for t in tr:
                j = bisect.bisect_left(takes, t)
                if j < len(takes): ds.append(takes[j] - t)
            ds.sort()
            print("%s requests: %d; own-take REMOVE follows after: median %.2fs, p10 %.2fs, p90 %.2fs (n=%d of %d takes)" % (
                a.up, len(tr), ds[len(ds) // 2], ds[len(ds) // 10], ds[9 * len(ds) // 10], len(ds), len(takes)) if ds else "none")
    if a.nodes:
        reg, ev = build_events(recs, mt)
        rows = node_report(ev, reg, set(int(x) for x in a.nodes.split(",")))
        for cls, rr in sorted(rows.items()):
            tk = [r for r in rr if r[0] == "taken"]; rs = [r[2] for r in rr if r[0] == "respawn"]
            print("class %d: taken %d (self %d, other %d), left-view %d, respawn after take: %s" % (
                cls, len(tk), sum(r[3] == "self" for r in tk), sum(r[3] == "other" for r in tk), sum(r[0] == "left-view" for r in rr),
                ("n=%d min %.0fs median %.0fs max %.0fs" % (len(rs), min(rs), sorted(rs)[len(rs) // 2], max(rs))) if rs else "none seen"))
            for r in rr:
                if r[0] == "respawn": print("   respawn %s after %.0f s" % (r[1], r[2]))
    if a.summary or a.events:
        cnt = collections.Counter(); bad = collections.Counter(); first = {}
        for t, m, b in recs:
            if mt.get(m) == "MAP_MSG_PACKAGE":
                try:
                    items = read_package(b)
                    for mtv, cls, v in items: cnt[(mt.get(mtv, mtv), cls)] += 1
                except Fail as e:
                    bad[str(e)[:90]] += 1
        print("MAP_MSG_PACKAGE items:", dict(cnt.most_common(30)))
        print("package failures:", dict(bad.most_common(10)))


if __name__ == "__main__":
    main()
