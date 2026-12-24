r"""Offline look at NetEase HTProtect inside the pulled app. READ-ONLY on apk_pull\ and captures\.

Never opens a socket, never runs the library, never touches the game or a server. Pure standard
library (capstone is used for disassembly only if it happens to be installed).

  python scripts\htprotect.py                       # extract libNetHTProtect.so + ELF report
  python scripts\htprotect.py --disasm              # ... and disassemble .text -> work\htprotect\*.txt
  python scripts\htprotect.py --strings             # ... and probe the hidden (encrypted) strings
  python scripts\htprotect.py --dex apk_pull\base.apk            # Java side: NetEase/JoyBox classes + natives
  python scripts\htprotect.py --pcap captures\entry_23dec.pcap   # which hosts does it talk to (SNI/Host only)

What each mode can and cannot answer:
  ELF report      sections, segments, exported symbols (JNI_OnLoad, Java_*), where the entropy is.
  disasm          ARM64 listing; needs capstone (`pip install capstone`), else says so.
  strings         HTProtect hides its literals. Single-byte / short repeating-key XOR is tried on the
                  high-entropy blocks and scored for printability. A hit is a CANDIDATE, not proof:
                  real string encryption (per-call key derivation, AES) will simply show nothing.
  dex             class names, method signatures and which methods are native (the Java<->so seam).
                  Full decompilation still needs jadx/apktool; this only unscrambles the shape.
  pcap            TLS SNI + plain Host headers only. Bodies stay encrypted unless a key is supplied;
                  no certificate/key work without asking again (notes\live_data.md stop rule).

Output goes to work\htprotect\. Nothing under apk_pull\ or captures\ is modified.
"""
import argparse
import collections
import hashlib
import math
import os
import re
import struct
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "work", "htprotect")

PRINTABLE = set(range(0x20, 0x7F)) | {9, 10, 13}


def out_path(name):
    if not os.path.isdir(OUT):
        os.makedirs(OUT)
    return os.path.join(OUT, name)


def entropy(b):
    if not b:
        return 0.0
    c = collections.Counter(b)
    n = len(b)
    return -sum(v / n * math.log(v / n, 2) for v in c.values())


def printable_frac(b):
    return sum(1 for x in b if x in PRINTABLE) / max(1, len(b))


# ------------------------------------------------------------------ extraction
def find_entry(zf, needle):
    hits = [n for n in zf.namelist() if os.path.basename(n).lower() == needle.lower()]
    if not hits:
        hits = [n for n in zf.namelist() if needle.lower().lstrip("lib") in os.path.basename(n).lower()]
    return hits


def extract(apk, needle):
    with zipfile.ZipFile(apk) as zf:
        hits = find_entry(zf, needle)
        if not hits:
            print("%s: no entry matching %r" % (apk, needle))
            print("  native libs present:", ", ".join(n for n in zf.namelist() if "/lib/" in n)[:400])
            return None
        name = hits[0]
        info = zf.getinfo(name)
        data = zf.read(name)
    dst = out_path(os.path.basename(name))
    with open(dst, "wb") as f:
        f.write(data)
    print("entry      : %s" % name)
    print("stored     : %s (%d bytes in apk), uncompressed size %d" % (
        info.compress_type and "deflate" or "STORED", info.compress_size, info.file_size))
    print("extracted  : %s" % dst)
    print("sha256     : %s" % hashlib.sha256(data).hexdigest())
    return data


# ------------------------------------------------------------------ ELF report
SHT = {1: "PROGBITS", 2: "SYMTAB", 3: "STRTAB", 6: "DYNSYM", 7: "NOTE", 8: "NOBITS",
       9: "REL", 11: "DYNTAB", 14: "INIT_ARRAY", 15: "FINI_ARRAY", 0x6FFFFFF4: "ARM_ATTR"}


def elf_report(data):
    if data[:4] != b"\x7fELF":
        print("not an ELF file")
        return None
    cls = data[4]                      # 1 = 32-bit, 2 = 64-bit
    le = data[5] == 1
    e = "<" if le else ">"
    print("ELF        : %s, %-8s, type %d, machine %d" % (
        "64-bit" if cls == 2 else "32-bit", "little-endian" if le else "big-endian",
        struct.unpack(e + "H", data[16:18])[0], struct.unpack(e + "H", data[18:20])[0]))
    if cls != 2:
        print("           (only ELF64 is parsed here)")
        return None

    (e_type, e_machine, _ver, e_entry, e_phoff, e_shoff, _flags, e_ehsize, e_phentsize,
     e_phnum, e_shentsize, e_shnum, e_shstrndx) = struct.unpack(e + "HHIQQQIHHHHHH", data[16:64])

    shs = []
    for i in range(e_shnum):
        o = e_shoff + i * e_shentsize
        nm, ty, fl, addr, off, size, link, info, align, entsize = struct.unpack(
            e + "IIQQQQIIQQ", data[o:o + 64])
        shs.append(dict(i=i, name=nm, type=ty, flags=fl, addr=addr, off=off, size=size,
                        link=link, info=info, align=align, entsize=entsize))
    strtab = data[shs[e_shstrndx]["off"]: shs[e_shstrndx]["off"] + shs[e_shstrndx]["size"]] if e_shstrndx else b""

    def cstr(buf, off):
        end = buf.find(b"\0", off)
        return buf[off: end if end >= 0 else len(buf)].decode("utf-8", "replace")

    for s in shs:
        s["nm"] = cstr(strtab, s["name"]) if strtab else ""

    print("\nsegments:")
    for i in range(e_phnum):
        o = e_phoff + i * e_phentsize
        p_type, p_flags, p_off, p_va, p_pa, p_filesz, p_memsz, p_al = struct.unpack(
            e + "IIQQQQQQ", data[o:o + 56])
        print("  %-11s off %#08x vaddr %#09x filesz %7d memsz %7d flags %s%s" % (
            {1: "PT_LOAD", 2: "PT_DYNAMIC", 4: "PT_NOTE", 6: "PT_PHDR", 0x6474E550: "PT_GNU_EH_FRAME",
             0x6474E551: "PT_GNU_STACK", 0x6474E552: "PT_GNU_RELRO", 0x6474E553: "PT_GNU_PROPERTY"}.get(p_type, hex(p_type)),
            p_off, p_va, p_filesz, p_memsz,
            "".join(c for c, f in (("R", 4), ("W", 2), ("X", 1)) if p_flags & f) or "-"))

    print("\nsections (executable / high-entropy ones marked):")
    for s in shs:
        body = data[s["off"]: s["off"] + s["size"]] if SHT.get(s["type"]) == "PROGBITS" else b""
        ent = entropy(body) if len(body) > 64 else 0.0
        pr = printable_frac(body) if len(body) > 64 else 0.0
        mark = "EXEC " if s["flags"] & 0x4 else ""
        if s["type"] == 8 and s["size"]:         # NOBITS -> .bss, zero-filled at load
            mark = "bss"
        elif ent > 7.2:
            mark = "HIGH ENTROPY (encrypted/compressed?)"
        elif body and pr > 0.9 and len(body) > 64:
            mark = "readable text"
        print("  %-18s %-9s addr %#09x off %#08x size %8d flags %#4x ent %.2f pr %.2f %s" % (
            s["nm"] or ("[%d]" % s["i"]), SHT.get(s["type"], hex(s["type"])), s["addr"], s["off"],
            s["size"], s["flags"], ent, pr, mark))

    syms = []
    for s in shs:
        if s["type"] == 2 and s["entsize"]:      # SYMTAB
            st = shs[s["link"]]
            strb = data[st["off"]: st["off"] + st["size"]]
            n = s["size"] // s["entsize"]
            for i in range(n):
                o = s["off"] + i * s["entsize"]
                nmoff, info, other, shndx, value, size = struct.unpack(e + "IBBHQQ", data[o:o + 24])
                if nmoff:
                    syms.append((cstr(strb, nmoff), value, size, info & 0xF, shndx))
    print("\nexported symbols: %d" % len(syms))
    interesting = [x for x in syms if re.match(r"(Java_|JNI_)|register|native", x[0], re.I)]
    for nm, val, size, typ, shndx in sorted(interesting)[:60]:
        print("  %-52s %#09x size %d" % (nm[:52], val, size))
    if not interesting:
        print("  no Java_*/JNI_* symbols exported -> the JNI entry points are resolved at runtime "
              "(RegisterNatives from JNI_OnLoad); expect a stripped library.")
    return shs


# ------------------------------------------------------------------ disassembly
def disasm(data, shs):
    try:
        import capstone
    except ImportError:
        print("\ndisasm: capstone is not installed (`pip install capstone`). Skipping.")
        return
    secs = [s for s in shs if (s["flags"] & 0x4) or (s["type"] == 1 and s["size"] > 4096 and entropy(data[s["off"]:s["off"] + min(s["size"], 8192)]) < 7.0)]
    secs = [s for s in shs if s["nm"].startswith(".text")] or secs
    dst = out_path("disasm.txt")
    md = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_LITTLE_ENDIAN)
    md.detail = False
    n = 0
    with open(dst, "w", encoding="utf-8") as f:
        for s in secs:
            body = data[s["off"]: s["off"] + s["size"]]
            f.write("\n# section %s addr %#x size %d\n" % (s["nm"], s["addr"], s["size"]))
            for ins in md.disasm(body, s["addr"]):
                f.write("%09x  %-8s %s\n" % (ins.address, ins.mnemonic, ins.op_str))
                n += 1
    print("\ndisasm: %d instructions -> %s (%.1f MB)" % (n, dst, os.path.getsize(dst) / 1e6))


# ------------------------------------------------------------------ hidden strings
def xor_keyed(block):
    """Best repeating-key XOR guess for a block: per position take the byte that makes it printable."""
    best = None
    for klen in range(1, 17):
        key = bytearray()
        ok = True
        for i in range(klen):
            col = block[i::klen]
            votes = collections.Counter((b ^ v) & 0xFF for b in col[:64] for v in (0x20, 0x41, 0x30))
            if not votes:
                ok = False
                break
            key.append(votes.most_common(1)[0][1])
        if not ok:
            continue
        dec = bytes(b ^ key[i % klen] for i, b in enumerate(block))
        pr = printable_frac(dec)
        if best is None or pr > best[0]:
            best = (pr, bytes(key), dec)
    return best


def strings_probe(data, shs):
    known = [b"dun.163.com", b"dun.netease", b"netease", b"NetEase", b"http://", b"https://",
             b"yidun", b"/data/", b"proc/", b"wlan0", b"getprop"]
    print("\nknown-plaintext search over the whole file:")
    for k in known:
        hits = []
        start = 0
        while True:
            i = data.find(k, start)
            if i < 0:
                break
            hits.append(i)
            start = i + 1
        if not hits:
            # single-byte XOR variants
            for v in range(1, 256):
                xk = bytes(b ^ v for b in k)
                if data.find(xk) >= 0:
                    hits.append(("xor %#04x" % v, data.find(xk)))
        print("  %-14s %s" % (k.decode(), ("%d hit(s) at %s" % (len(hits), [h for h in hits[:3]])) if hits else "absent"))

    print("\nhigh-entropy blocks and XOR guesses:")
    shown = 0
    for s in shs:
        if s["type"] not in (1, 8) or s["size"] < 64:
            continue
        body = data[s["off"]: s["off"] + s["size"]]
        if len(body) != s["size"]:
            continue
        # split into runs of non-printable-dense bytes >= 32
        run = bytearray()
        for i, b in enumerate(body):
            if b in PRINTABLE:
                if len(run) >= 32:
                    yield_block(s, run, shown)
                    shown += 1
                run = bytearray()
            else:
                run.append(b)
        if len(run) >= 32:
            yield_block(s, run, shown)
            shown += 1
        if shown > 40:
            break
    if not shown:
        print("  no long non-printable runs found (the literals may be short or built at runtime)")


def yield_block(sec, run, idx):
    if entropy(run) < 6.5:
        return
    g = xor_keyed(bytes(run))
    tag = ""
    if g and g[0] > 0.9 and len(g[2]) >= 8:
        tag = " -> XOR key %s gives: %r" % (g[1].hex(), g[2][:64])
    print("  [%2d] %-14s off %#08x len %5d ent %.2f%s" % (idx, sec["nm"], sec["off"], len(run), entropy(run), tag))


# ------------------------------------------------------------------ dex side
def uleb(d, p):
    r = s = 0
    while True:
        b = d[p]
        p += 1
        r |= (b & 0x7F) << s
        if not b & 0x80:
            return r, p
        s += 7


class Dex(object):
    def __init__(self, blob):
        d = self.d = blob
        u32 = lambda o: struct.unpack("<I", d[o:o + 4])[0]
        (self.string_ids_size, self.string_ids_off) = u32(56), u32(60)
        (self.type_ids_size, self.type_ids_off) = u32(64), u32(68)
        (self.method_ids_size, self.method_ids_off) = u32(88), u32(92)
        (self.class_defs_size, self.class_defs_off) = u32(96), u32(100)

    def string(self, idx):
        off = struct.unpack("<I", self.d[self.string_ids_off + 4 * idx: self.string_ids_off + 4 * idx + 4])[0]
        n, p = uleb(self.d, off)
        raw = self.d[p: p + n]
        return raw.decode("utf-8", "replace")

    def type_name(self, idx):
        desc_idx = struct.unpack("<I", self.d[self.type_ids_off + 4 * idx: self.type_ids_off + 4 * idx + 4])[0]
        return self.string(desc_idx)

    def method_name(self, midx):
        cls, proto, name = struct.unpack("<HHI", self.d[self.method_ids_off + 8 * midx: self.method_ids_off + 8 * midx + 8])
        return self.type_name(cls), self.string(name)


def dex_scan(apk, patterns):
    rx = re.compile("|".join(patterns), re.I)
    with zipfile.ZipFile(apk) as zf:
        for name in sorted(n for n in zf.namelist() if re.match(r"classes\d*\.dex$", n)):
            dx = Dex(zf.read(name))
            rows = []
            natives = collections.Counter()
            methods = 0
            for i in range(dx.class_defs_size):
                o = dx.class_defs_off + 32 * i
                cls_idx, access, sup, ifaces, src, ann, cd, sv = struct.unpack("<IIIIIII I", dx.d[o:o + 32])
                cname = dx.type_name(cls_idx)
                methods += 1
                if not rx.search(cname):
                    continue
                nat = []
                cnt_d = cnt_v = 0
                if cd:
                    p = cd
                    n_sf, p = uleb(dx.d, p)
                    n_if, p = uleb(dx.d, p)
                    n_dm, p = uleb(dx.d, p)
                    n_vm, p = uleb(dx.d, p)
                    for _ in range(n_sf):
                        _, p = uleb(dx.d, p); a, p = uleb(dx.d, p)
                    for _ in range(n_if):
                        _, p = uleb(dx.d, p); a, p = uleb(dx.d, p)
                    midx = 0
                    for _ in range(n_dm + n_vm):
                        diff, p = uleb(dx.d, p)
                        midx += diff
                        acc, p = uleb(dx.d, p)
                        if acc & 0x0100:
                            nat.append(dx.method_name(midx)[1])
                    cnt_d, cnt_v = n_dm, n_vm
                rows.append((cname, methods_of(cnt_d, cnt_v), nat))
            print("\n%s: %d class defs" % (name, methods))
            for cname, nm_, nat in sorted(rows):
                print("  %-58s %4d methods   native: %s" % (cname, nm_, ", ".join(sorted(set(nat))) or "-"))
            if not rows:
                print("  no class matched", patterns)


def methods_of(d, v):
    return d + v


# ------------------------------------------------------------------ pcap side
def pcap_scan(path, needle):
    sys.path.insert(0, HERE)
    from pcap_probe import read_capture, ip_payload
    rx = re.compile(needle, re.I)
    hosts = collections.Counter()
    flows = collections.defaultdict(lambda: [0, 0])
    npk = 0
    for t, link, raw in read_capture(path):
        npk += 1
        d = ip_payload(link, raw)
        if not d or not d[5]:
            continue
        proto, src, dst, sp, dp, pl = d
        host = None
        if pl[0] == 0x16 and len(pl) > 45:                     # TLS handshake record
            try:
                hs = pl[5:]
                if hs[0] == 1:                                  # ClientHello
                    p = 5 + 2 + 32 + 2                          # rec, ver, random(32), sess id len
                    p += 2 + struct.unpack(">H", hs[p:p + 2])[0]   # cipher suites
                    p += 1 + hs[p]                                  # compression methods
                    q = p + 2
                    ext_end = q + struct.unpack(">H", hs[q:q + 2])[0]
                    r = q + 2
                    while r + 4 <= ext_end:
                        ety, elen = struct.unpack(">HH", hs[r:r + 4])
                        body = hs[r + 4: r + 4 + elen]
                        if ety == 0 and len(body) > 5:            # server_name
                            ln = struct.unpack(">H", body[3:5])[0]
                            host = body[5:5 + ln].decode("ascii", "replace")
                        r += 4 + elen
            except Exception:
                pass
        if host is None:
            m = re.search(rb"(?i)\r?\n[Hh]ost:\s*([^\r\n]+)", pl[:200])
            if m:
                host = m.group(1).decode("ascii", "replace")
        key = "%s %s:%d -> %s:%d" % (proto, src, sp, dst, dp)
        flows[key][0] += 1
        flows[key][1] += len(pl)
        if host:
            hosts[host] += 1
    print("packets read: %d" % npk)
    print("\nTLS SNI / HTTP Host values seen:")
    for h, c in hosts.most_common(40):
        print("  %-52s %5d ClientHello(s)%s" % (h, c, "   <== match" if rx.search(h) else ""))
    if not hosts:
        print("  none (all TLS resumed/sessionless, or the capture holds no handshakes)")
    print("\nflows matching %r:" % needle)
    for k, (pk, by) in sorted(flows.items(), key=lambda kv: -kv[1][1])[:20]:
        if rx.search(k):
            print("  %-46s %5d pkts %9d bytes" % (k, pk, by))


# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser(description="Offline HTProtect look at the pulled app")
    ap.add_argument("--apk", default=os.path.join(ROOT, "apk_pull", "split_config.arm64_v8a.apk"))
    ap.add_argument("--lib", default="libNetHTProtect.so")
    ap.add_argument("--disasm", action="store_true")
    ap.add_argument("--strings", action="store_true")
    ap.add_argument("--dex", metavar="APK", help="scan a dex-bearing apk (base.apk) for NetEase classes")
    ap.add_argument("--pattern", default=r"htprotect|yidun|joybox\.sdk\.plug|dun163|netease\.ntes")
    ap.add_argument("--pcap", metavar="FILE")
    ap.add_argument("--sni", default=r"163\.com|yidun|netease")
    a = ap.parse_args()

    if a.dex:
        dex_scan(a.dex, [a.pattern])
        return
    if a.pcap:
        pcap_scan(a.pcap, a.sni)
        return

    data = extract(a.apk, a.lib)
    if data is None:
        return
    shs = elf_report(data)
    if shs and a.disasm:
        disasm(data, shs)
    if shs and a.strings:
        strings_probe(data, shs)


if __name__ == "__main__":
    main()