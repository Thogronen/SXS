r"""Layout-following decoder for fight-entity component blobs.
Reads the field layout ([Key(n)] members, base classes included) from the decompiled client classes in decompiled\src_Console\Common,
then decodes a blob by type. The blob format: MessagePack arrays for classes/lists, MessagePack ints/bools/strings, but floats are 4 raw
bytes (no marker) and Vector2/3/4/Quaternion are 8/12/16 raw bytes. Every decode must consume the blob exactly, else it raises: that is the check.
    python sim_port\rules\layout.py <entity> <ComponentName>      e.g.  layout.py 10821 FightHitChainedComponent
Read-only."""
import os, re, struct, sys, glob
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import graph as g
SRC = os.path.join(g.ROOT, "decompiled", "src_Console")
_files = {}
_DEF = re.compile(r"\b(class|struct|enum)\s+([A-Za-z0-9_]+)")
_all = sorted(glob.glob(os.path.join(SRC, "**", "*.cs"), recursive=True), key=lambda p: (os.sep + "Common" + os.sep not in p, p))   # Common\ first
for p in _all:
    stem = os.path.splitext(os.path.basename(p))[0]
    _files.setdefault(stem, p)
    t = open(p, encoding="utf-8", errors="ignore").read()
    for m in _DEF.finditer(t): _files.setdefault(m.group(2), p)
_cls = {}
def _own_body(t, start):
    """text of the class body starting after `start`, with nested class/struct bodies blanked out"""
    i = t.find("{", start)
    if i < 0: return ""
    depth, j, out, blank_from = 0, i, [], None
    nested = re.compile(r"\b(?:class|struct)\s+[A-Za-z0-9_]+[^{;]*\{")
    k = i + 1; depth = 1; seg = k
    while k < len(t) and depth:
        mm = nested.match(t, k) if t[k:k+5] in ("class", "struc") or t[k:k+6] == "struct" else None
        if mm:                                        # skip a nested type entirely (brace-balanced)
            out.append(t[seg:k]); d = 1; k = mm.end()
            while k < len(t) and d:
                d += (t[k] == "{") - (t[k] == "}"); k += 1
            seg = k; continue
        c = t[k]
        if c == "{": depth += 1
        elif c == "}":
            depth -= 1
            if not depth: break
        k += 1
    out.append(t[seg:k]); return "".join(out)
def parse(name):
    if name in _cls: return _cls[name]
    p = _files.get(name)
    if not p: _cls[name] = None; return None
    t = open(p, encoding="utf-8", errors="ignore").read()
    if re.search(r"\benum\s+%s\b" % re.escape(name), t): _cls[name] = ("enum",); return _cls[name]
    m = re.search(r"(?:class|struct)\s+%s\b\s*(?:<[^>]*>)?\s*(?::\s*([A-Za-z0-9_]+))?" % re.escape(name), t)
    if not m: _cls[name] = None; return None
    base = m.group(1)
    fields = {}
    t = _own_body(t, m.end())            # only this class's members: a nested class in the same file must not leak its keys into the outer class (or the reverse)
    for km in re.finditer(r"\[Key\((\d+)\)\]((?:\s*\[[^\]]*\])*)\s*public\s+([A-Za-z0-9_<>\[\], ]+?)\s+([A-Za-z0-9_]+)\s*(?:=[^;]*)?;", t):
        fields[int(km.group(1))] = (km.group(4), km.group(3).strip())
    _cls[name] = ("class", base, fields); return _cls[name]
def _abstract(name):
    p = _files.get(name)
    return bool(p) and bool(re.search(r"abstract\s+class\s+%s\b" % re.escape(name), open(p, encoding="utf-8", errors="ignore").read()))
_OPS = None
def opcodes():
    """opcode -> concrete class, from 'public override ushort GetOpCode() { return N; }' in the decompiled classes"""
    global _OPS
    if _OPS is None:
        _OPS = {}
        for p in set(_files.values()):
            t = open(p, encoding="utf-8", errors="ignore").read()
            for m in re.finditer(r"public override ushort GetOpCode\(\)\s*\{\s*return (\d+);", t):
                cm = list(re.finditer(r"\bclass\s+([A-Za-z0-9_]+)", t[:m.start()]))
                if cm: _OPS[int(m.group(1))] = cm[-1].group(1)
    return _OPS
import os as _os
GUESS_MODE = _os.environ.get("LAYOUT_GUESS", "unique")     # off: decompiled opcodes only | unique: + subclasses with a unique field count | all: + first clean decode of several
# opcodes of the data that the decompiled client does not list, resolved by meaning (the summon id is a grid-item entity, e.g. the burn zone unit 3320 of Raging Wildfire)
RESOLVED = {15374: "FightHitSummonGridItemCfg", 11195: "FightHitSummonGridItemCfg"}
GUESSES = {}      # opcode -> (chosen class, candidates) for opcodes the decompiled client does not list
_SUBS = None
def concrete_subclasses(base):
    """concrete classes (with an opcode) that derive, directly or not, from `base` in the decompiled client"""
    global _SUBS
    if _SUBS is None:
        _SUBS = {}
        for name in list(_files):
            c = parse(name)
            if c and c[0] == "class" and c[1]: _SUBS.setdefault(c[1], []).append(name)
    out, st = [], [base]
    ocl = set(opcodes().values())
    while st:
        b = st.pop()
        for s in sorted(_SUBS.get(b, [])):
            st.append(s)
            if s in ocl: out.append(s)
    return out
def all_fields(name):
    c = parse(name); out = {}
    if not c or c[0] != "class": return out
    if c[1]:
        b = all_fields(c[1])
        if b: out.update(b)
    out.update(c[2]); return out
class Err(Exception): pass
RAW = {"float": 4, "Vector2": 8, "Vector3": 12, "Vector4": 16, "Quaternion": 16, "double": 8}
def rd_int(b, i):
    c = b[i]
    if c < 0x80: return c, i + 1
    if c >= 0xe0: return c - 256, i + 1
    for m, n, s in ((0xcc, 1, 0), (0xcd, 2, 0), (0xce, 4, 0), (0xcf, 8, 0), (0xd0, 1, 1), (0xd1, 2, 1), (0xd2, 4, 1), (0xd3, 8, 1)):
        if c == m: return int.from_bytes(b[i + 1:i + 1 + n], "big", signed=bool(s)), i + 1 + n
    raise Err("int expected at %d, got %02x" % (i, c))
def rd_len(b, i, lo, base16, base32):
    c = b[i]
    if lo <= c < lo + 16: return c - lo, i + 1
    if c == base16: return int.from_bytes(b[i + 1:i + 3], "big"), i + 3
    if c == base32: return int.from_bytes(b[i + 1:i + 5], "big"), i + 5
    raise Err("container header expected at %d, got %02x" % (i, c))
def dec(t, b, i):
    t = t.strip()
    if t in ("int", "uint", "long", "ulong", "short", "ushort", "byte", "sbyte"): return rd_int(b, i)
    if t == "bool":
        if b[i] in (0xc2, 0xc3): return b[i] == 0xc3, i + 1
        raise Err("bool at %d got %02x" % (i, b[i]))
    if t in RAW:
        n = RAW[t]; f = struct.unpack(">" + "f" * (n // 4), b[i:i + n]) if t != "double" else struct.unpack(">d", b[i:i + 8])
        return (round(f[0], 6) if len(f) == 1 else [round(x, 6) for x in f]), i + n
    if t == "string":
        c = b[i]
        if c == 0xc0: return None, i + 1
        if 0xa0 <= c <= 0xbf: n, j = c - 0xa0, i + 1
        elif c == 0xd9: n, j = b[i + 1], i + 2
        elif c == 0xda: n, j = int.from_bytes(b[i + 1:i + 3], "big"), i + 3
        else: raise Err("string at %d got %02x" % (i, c))
        return b[j:j + n].decode("utf-8", "replace"), j + n
    m = re.match(r"(?:List|IList|IReadOnlyList)<(.+)>$", t) or re.match(r"(.+)\[\]$", t)
    if m:
        if b[i] == 0xc0: return None, i + 1
        n, i = rd_len(b, i, 0x90, 0xdc, 0xdd); out = []
        for _ in range(n): v, i = dec(m.group(1), b, i); out.append(v)
        return out, i
    m = re.match(r"(?:Dictionary|IDictionary)<([^,]+),\s*(.+)>$", t)
    if m:
        if b[i] == 0xc0: return None, i + 1
        n, i = rd_len(b, i, 0x80, 0xde, 0xdf); out = {}
        for _ in range(n): k, i = dec(m.group(1), b, i); v, i = dec(m.group(2), b, i); out[k] = v
        return out, i
    c = parse(t.split(".")[-1])
    if c is None: raise Err("unknown type " + t)
    if c[0] == "enum": return rd_int(b, i)
    if b[i] == 0xc0: return None, i + 1
    if _abstract(t.split(".")[-1]):                     # polymorphic field: 2 raw bytes = class opcode (ushort, 0 = none), then the concrete class as an array
        op = int.from_bytes(b[i:i + 2], "big")
        if op == 0: return None, i + 2
        sub = opcodes().get(op)
        n, j0 = rd_len(b, i + 2, 0x90, 0xdc, 0xdd)
        if sub: cands = [sub]
        else:
            # the opcode is not one of the decompiled classes' (client and data differ): guess the concrete subclass by field count, then by a clean decode
            cands = [c for c in concrete_subclasses(t.split(".")[-1]) if (max(all_fields(c)) + 1 if all_fields(c) else 0) == n]
            if op in RESOLVED and RESOLVED[op] in cands: cands = [RESOLVED[op]]
            if not cands: raise Err("polymorphic %s: unknown opcode %d (no subclass with %d fields)" % (t, op, n))
            if GUESS_MODE == "off" or (GUESS_MODE == "unique" and len(cands) > 1): raise Err("polymorphic %s: unknown opcode %d (%d candidates by field count)" % (t, op, len(cands)))
        last = None
        for sub in cands:
            F = all_fields(sub); out = {"_class": sub}; j = j0
            try:
                for k in range(n):
                    if k not in F: raise Err("%s has no Key(%d)" % (sub, k))
                    nm, ft = F[k]; out[nm], j = dec(ft, b, j)
            except Err as e: last = e; continue
            if len(cands) > 1 or opcodes().get(op) is None: out["_guess"] = "opcode %d -> %s (%d candidates by field count)" % (op, sub, len(cands)); GUESSES[op] = (sub, tuple(cands))
            return out, j
        raise last
    n, i = rd_len(b, i, 0x90, 0xdc, 0xdd); F = all_fields(t.split(".")[-1]); out = {}
    for k in range(n):
        if k not in F:                                   # gap in the client class (removed field): accept only a plain scalar
            c = b[i]
            if c == 0xc0 or c < 0x80 or c in (0xc2, 0xc3): out["_key%d" % k] = None if c == 0xc0 else c; i += 1; continue
            raise Err("%s has no Key(%d)" % (t, k))
        nm, ft = F[k]
        try: out[nm], i = dec(ft, b, i)
        except Err as e:
            if not str(e).startswith("@"): e = Err("@%s.%s(%s): %s" % (t, nm, ft, e))
            raise e
    return out, i
def decode(entity, comp):
    cname = comp if comp.endswith("Component") else comp + "Component"
    b = g.raw(entity, cname)
    if b is None: return None
    v, i = dec(cname + "Info", b, 0)
    if i != len(b): raise Err("%s of %s: consumed %d of %d bytes" % (cname, entity, i, len(b)))
    return v
if __name__ == "__main__":
    import json
    print(json.dumps(decode(int(sys.argv[1]), sys.argv[2]), indent=1, ensure_ascii=False)[:3000])
