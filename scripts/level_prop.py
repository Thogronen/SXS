r"""The game's level curves, decoded from Config/Binary/level_prop (format: decompiled LevelPropBinaryReader).
  python scripts\level_prop.py            check against data\level_props.csv
load() -> {(curve id, level): {prop name: raw value}}, every curve and level. The file is a raw file inside the
installed app (apk_pull\split_UnityDataAssetPack.apk, assets/yoo/ConfigRawFile); the newest copy found is used."""
import glob, os, re, struct, sys, zipfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
MAGIC = b"FBPL"


def raw():
    """The file's bytes: a pulled phone copy if there is one (newest), else the one in the app package."""
    pulled = [p for p in glob.glob(os.path.join(ROOT, "data", "update_pull", "*", "ConfigRawFile", "CacheFiles", "*", "*", "__data"))
              if os.path.getsize(p) > 10000]
    for p in sorted(pulled, key=os.path.getmtime, reverse=True):
        with open(p, "rb") as fh:
            if fh.read(4) == MAGIC:
                return MAGIC + fh.read(), p
    apks = [
        p for p in glob.glob(os.path.join(ROOT, "apk_pull", "*", "split_UnityDataAssetPack.apk"))
        + [os.path.join(ROOT, "apk_pull", "split_UnityDataAssetPack.apk")]
        if os.path.exists(p)
    ]
    for apk in sorted(apks, key=os.path.getmtime, reverse=True):
        z = zipfile.ZipFile(apk)
        for n in z.namelist():
            if n.startswith("assets/yoo/ConfigRawFile/") and z.getinfo(n).file_size > 10000:
                with z.open(n) as fh:
                    if fh.read(4) == MAGIC:
                        return MAGIC + fh.read(), f"{os.path.relpath(apk, ROOT)}:{n}"
    raise FileNotFoundError("no level_prop file found")


def load():
    b, _ = raw()
    with open(os.path.join(ROOT, "decompiled", "src_Console", "Common", "PropType.cs"), encoding="utf-8") as fh:
        names = {int(n): k for k, n in re.findall(r"(\w+) = (\d+),", fh.read())}
    version, sections, index = struct.unpack_from("<HII", b, 4)
    if version != 1:
        raise ValueError("unknown level_prop version %d" % version)

    def i32(at):
        return struct.unpack_from("<i", b, at)[0]

    def var(at):
        n = shift = 0
        while True:
            c = b[at]
            at += 1
            n |= (c & 0x7F) << shift
            shift += 7
            if not c & 0x80:
                break
        v = n >> 1
        return (~v if n & 1 else v), at

    cols, at = [], sections + 4
    for _ in range(i32(sections)):
        k = struct.unpack_from("<H", b, at)[0]
        cols.append([names.get(p, str(p)) for p in struct.unpack_from("<%dH" % k, b, at + 2)])
        at += 2 + 2 * k
    out, at = {}, index + 4
    for _ in range(i32(index)):
        cid, lo, hi = struct.unpack_from("<iii", b, at)
        at += 12
        offsets = struct.unpack_from("<%di" % (hi - lo + 1), b, at)
        at += 4 * (hi - lo + 1)
        for level, off in enumerate(offsets, lo):
            if off == -1:
                continue
            sec, p = var(off)
            row = {}
            for name in cols[sec]:
                v, p = var(p)
                if v:
                    row[name] = v
            out[(cid, level)] = row
    return out


if __name__ == "__main__":
    import csv
    new = load()
    src = raw()[1]
    print("from", src)
    if "--write-csv" in sys.argv:
        out_path = os.path.join(ROOT, "data", "level_props.csv")
        rows = 0
        with open(out_path, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["class_id", "level", "prop", "value_raw", "value_scaled_if_float"])
            for (cid, lv) in sorted(new.keys()):
                for prop, v in sorted(new[(cid, lv)].items()):
                    if v:
                        w.writerow([cid, lv, prop, v, v / 10000.0])
                        rows += 1
        print(f"wrote {out_path}: {len({c for c, _ in new})} curves, {len(new)} (curve, level) rows, {rows} csv rows")
        sys.exit(0)
    old = {}
    with open(os.path.join(ROOT, "data", "level_props.csv"), encoding="utf-8") as fh:
        next(fh)
        for line in fh:
            cid, lv, prop, v, _ = line.rstrip("\n").split(",")
            old.setdefault((int(cid), int(lv)), {})[prop] = int(v)
    both = old.keys() & new.keys()
    diff = [k for k in both if {p: v for p, v in old[k].items() if v} != new[k]]
    print("curves", len({c for c, _ in new}), "rows", len(new), "| old file rows", len(old), "shared", len(both), "differ", len(diff),
          "only old", len(old.keys() - new.keys()), diff[:3])
