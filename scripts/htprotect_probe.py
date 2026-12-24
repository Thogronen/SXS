r"""Offline probe of libNetHTProtect.so (the NetEase anti-cheat / network library).

READ-ONLY on the file. Never opens a socket, never touches the game or any server.
Pure standard library: no capstone, no frida, no emulator, no root.

  python scripts\htprotect_probe.py captures\sxs_20260817_135459.pcapng --so libNetHTProtect.so
  python scripts\htprotect_probe.py ... --dump 3            hex of the first packets of flow rank N
  python scripts\htprotect_probe.py ... --strings           every printable run in the .so, with offsets

What it does:
  * reads the ELF header / program headers of the .so (arm64) and reports what is there;
  * pulls every printable string out of it and groups them by kind (JNI names, class names,
    URLs/hosts, format strings, log tags), so the "hidden text" can be read without a disassembler;
  * walks the .dynsym export table to list the symbols it hands back to the game;
  * optionally re-reads a capture and reports which flows look like this library's traffic.

Stop rule from notes\live_data.md: if the busy game flows are all random-looking, say so and stop;
do not go on to certificates, decrypting proxies or key extraction without asking the user again.
"""
import argparse
import collections
import math
import os
import re
import struct
import sys
import zipfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
from pcap_probe import read_capture, ip_payload, entropy  # noqa: E402


# ------------------------------------------------------------------ ELF (arm64)
def elf_sections(data):
    """Return [(name, vaddr, offset, size)] for the section headers."""
    if data[:4] != b"\x7fELF":
        raise ValueError("not an ELF file")
    ei_class = data[4]                      # 1 = 32-bit, 2 = 64-bit
    le = "<" if data[5] == 1 else ">"
    if ei_class != 2:
        raise ValueError("only 64-bit ELF supported (got class %d)" % ei_class)
    e_shoff, = struct.unpack(le + "Q", data[0x28:0x30])
    e_shentsize, e_shnum, e_shstrndx = struct.unpack(le + "HHH", data[0x3A:0x40])
    if e_shoff == 0 or e_shnum == 0:
        return []
    raw = [data[e_shoff + i * e_shentsize: e_shoff + (i + 1) * e_shentsize] for i in range(e_shnum)]
    shstr_off, = struct.unpack(le + "Q", raw[e_shstrndx][0x18:0x20])

    def nm(off):
        end = data.index(b"\0", shstr_off + off)
        return data[shstr_off + off:end].decode("utf-8", "replace")

    out = []
    for s in raw:
        nameoff, _typ, _flags, addr, off, size = struct.unpack(le + "IIQQQQ", s[:0x30])
        out.append((nm(nameoff), addr, off, size))
    return out


def elf_segments(data):
    le = "<" if data[5] == 1 else ">"
    e_phoff, = struct.unpack(le + "Q", data[0x20:0x28])
    e_phentsize, e_phnum = struct.unpack(le + "HH", data[0x38:0x3A])
    out = []
    for i in range(e_phnum):
        s = data[e_phoff + i * e_phentsize: e_phoff + (i + 1) * e_phentsize]
        p_type, p_flags, p_vaddr, p_offset, _pp, p_filesz, p_memsz, _al = struct.unpack(le + "IIQQQQQQ", s[:0x38])
        out.append((p_type, p_flags, p_vaddr, p_offset, p_filesz, p_memsz))
    return out


def dynsym_exports(data, sections):
    """Names of the symbols in .dynsym that are defined (non-ABS, non-UNDEF)."""
    syms = []
    for name, _addr, off, size in sections:
        if name != ".dynsym":
            continue
        n = size // 24
        strtab_off = None
        for nm2, _a, o2, s2 in sections:
            if nm2 == ".dynstr":
                strtab_off = o2
        for i in range(n):
            e = data[off + i * 24: off + (i + 1) * 24]
            st_name, _info, _other, _shndx, value, ssz = struct.unpack("<IBBHQQ", e[:24])
            if strtab_off is None or not value:
                continue
            end = data.index(b"\0", strtab_off + st_name)
            syms.append(data[strtab_off + st_name:end].decode("utf-8", "replace"))
    return syms


# --------------------------------------------------------------------- strings
STR_RE = re.compile(rb"[ -~]{5,}")

KINDS = [
    ("JNI method name", re.compile(r"^\(?[A-Za-z\[).;/]+$")),
    ("class descriptor", re.compile(r"^L[a-zA-Z0-9_$/]+;$|^[a-zA-Z0-9_$/]+/[a-zA-Z0-9_/$]*$")),
    ("URL / host", re.compile(r"(?i)^(https?://|wss?://)|\.(com|net|cn|org|io)([/:.]|$)|^\d{1,3}(\.\d{1,3}){3}$")),
    ("log tag", re.compile(r"^(htprotect|HTProtect|NetHT|netease|hastings)", re.I)),
    ("format string", re.compile(r"%[-+ #0]*\d*(\.\d+)?[diouxXeEfgGcs%]|\{\}")),
]


def classify(s):
    for kind, rx in KINDS:
        if rx.search(s):
            return kind
    return "other"


# ------------------------------------------------------------------ apk lookup
def find_so(apk_glob, wanted="libNetHTProtect.so", extract_to=None):
    """Look inside split_config.arm64_v8a.apk (or any *.apk nearby) for lib/<wanted>.

    With extract_to given, the entry is written there once (never overwriting an existing file).
    Returns the path of the extracted copy, or None.
    """
    import glob
    here = os.path.dirname(os.path.abspath(__file__))
    roots = [os.path.join(here, "..", "apk_pull"), os.path.join(here, "..", "captures"),
             here, os.path.join(here, "..")]
    cands = []
    for r in roots:
        if apk_glob:
            cands += glob.glob(apk_glob) + glob.glob(os.path.join(r, apk_glob))
        else:
            cands += glob.glob(os.path.join(r, "*.apk"))
    for path in sorted(set(cands)):
        try:
            with zipfile.ZipFile(path) as z:
                names = [n for n in z.namelist() if n.endswith("/" + wanted) or n == wanted]
        except (zipfile.BadZipFile, OSError):
            continue
        for n in sorted(names):
            info = z.getinfo(n)
            print("  %s :: %s (%d bytes)" % (path, n, info.file_size))
            if not extract_to:
                continue
            out = os.path.join(extract_to, wanted)
            if os.path.exists(out):
                print("     already extracted: %s" % out)
                return out
            with z.open(n) as src, open(out, "wb") as dst:
                while True:
                    chunk = src.read(1 << 20)
                    if not chunk:
                        break
                    dst.write(chunk)
            print("     extracted -> %s" % out)
            return out
    return None


# ----------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description="Offline probe of libNetHTProtect.so")
    ap.add_argument("--so", default=None, help="path to an extracted libNetHTProtect.so")
    ap.add_argument("--apk", default=None, help="glob for the apk holding it (default: any *.apk nearby)")
    ap.add_argument("--extract", metavar="DIR", default=None,
                    help="pull libNetHTProtect.so out of the apk in DIR (default: ..\\apk_pull)")
    ap.add_argument("--strings", action="store_true", help="dump every printable run with its offset")
    ap.add_argument("--minlen", type=int, default=6)
    ap.add_argument("--capture", default=None, help="pcap/pcapng to cross-check flows against")
    ap.add_argument("--top", type=int, default=5)
    a = ap.parse_args()

    global STR_RE
    STR_RE = re.compile(rb"[ -~]{%d,}" % max(4, a.minlen))

    path = a.so
    if not path:
        dest = a.extract or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "apk_pull")
        print("no --so given; looking for the library inside nearby .apk files:")
        path = find_so(a.apk, "libNetHTProtect.so", extract_to=dest)
        if not path:
            print("  not found. Extract it by hand (unzip -p split_config.arm64_v8a.apk"
                  " lib/arm64-v8a/libNetHTProtect.so > captures\\libNetHTProtect.so) and pass --so.")
            return 1
    data = open(path, "rb").read()
    print("file: %s  (%d bytes)" % (path, len(data)))

    secs = elf_sections(data)
    segs = elf_segments(data)
    if not secs:
        print("no section headers (stripped); falling back to program headers")
    for t, fl, va, off, fsz, msz in segs:
        kind = {1: "LOAD", 2: "DYNAMIC", 4: "NOTE", 6: "PHDR", 7: "TLS"}.get(t, hex(t))
        print("  %-8s flags=%d vaddr=0x%08x off=0x%08x filesz=%d memsz=%d" % (kind, fl, va, off, fsz, msz))
    if secs:
        print("\nsections:")
        for name, addr, off, size in secs:
            if size:
                print("  %-22s vaddr=0x%08x off=0x%08x size=%d" % (name, addr, off, size))

    exp = dynsym_exports(data, secs)
    if exp:
        print("\nexported symbols (%d):" % len(exp))
        for s in sorted(exp)[:60]:
            print("   ", s)

    # ---- strings
    runs = [(m.start(), m.group().decode()) for m in STR_RE.finditer(data)]
    groups = collections.defaultdict(list)
    for off, s in runs:
        groups[classify(s)].append((off, s))
    print("\nprintable runs of >= %d chars: %d" % (max(4, a.minlen), len(runs)))
    order = [k for k, _ in KINDS] + ["other"]
    for kind in order:
        g = groups.get(kind) or []
        if not g:
            continue
        print("\n== %s (%d)" % (kind, len(g)))
        shown = g if a.strings else g[:40]
        for off, s in shown:
            print("  0x%08x  %s" % (off, s[:120]))

    # ---- capture cross-check
    if a.capture:
        flows = collections.defaultdict(list)
        npk = 0
        for t, link, raw in read_capture(a.capture):
            npk += 1
            d = ip_payload(link, raw)
            if not d or not d[5]:
                continue
            proto, src, dst, sp, dp, pl = d
            a_, b_ = (src, sp), (dst, dp)
            key = (proto,) + (a_ + b_ if a_ <= b_ else b_ + a_)
            flows[key].append((t, pl))
        print("\ncapture %s: %d packets, %d flows" % (a.capture, npk, len(flows)))
        ranked = sorted(flows.items(), key=lambda kv: -sum(len(p) for _, p in kv[1]))[:a.top]
        for i, (k, ps) in enumerate(ranked, 1):
            proto, h1, p1, h2, p2 = k
            by = sum(len(p) for _, p in ps)
            sample = b"".join(p[:600] for _, p in ps[:40])
            hits = [s for _o, s in runs if len(s) >= 8 and s.encode() in sample]
            print("  #%d %s %s:%d <-> %s:%d  %d pkts, %d bytes, entropy %.2f" % (
                i, proto, h1, p1, h2, p2, len(ps), by, entropy(sample)))
            if hits:
                print("      strings from the .so seen in this flow:", "; ".join(hits[:6]))

    return 0


if __name__ == "__main__":
    sys.exit(main())