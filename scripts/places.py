r"""Tile -> in-game area name and where in that area; writes data\private\ingredient_spots.csv when run.

  python scripts\places.py

Areas come from the client's region tile files (<map>.g.bin); names are the client's region_<map>_<n> strings.
North is +y.
"""
import collections, csv, functools, os, sqlite3, sys
import msgpack

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


@functools.lru_cache(None)
def strings():
    out = {}
    with open(os.path.join(ROOT, "data", "strings_en_zh.csv"), encoding="utf-8-sig", newline="") as f:
        for r in csv.reader(f):
            if len(r) > 3 and r[1].startswith(("region_", "Mainland_")):
                out[r[1]] = r[3]
    return out


@functools.lru_cache(None)
def grid(map_id):
    """({tile: region}, {region: (x0, x1, y0, y1)}) or two empty dicts when the map has no tile file."""
    for folder in (("apk_pull", "tables_apk"), ("work", "cfg", "unlock")):
        path = os.path.join(ROOT, *folder, "%d.g.bin" % map_id)
        if os.path.exists(path):
            break
    else:
        return {}, {}
    u = msgpack.Unpacker(raw=False, strict_map_key=False)
    with open(path, "rb") as f:
        u.feed(f.read())
    data = next(u)[1]
    cells = {}
    for region, (inner, border) in data.items():
        for p in border:
            cells.setdefault(tuple(p), int(region))
    for region, (inner, border) in data.items():
        for p in inner:
            cells[tuple(p)] = int(region)
    box = {}
    for (x, y), r in cells.items():
        x0, x1, y0, y1 = box.get(r, (x, x, y, y))
        box[r] = (min(x0, x), max(x1, x), min(y0, y), max(y1, y))
    return cells, box


def where(map_id, tile):
    """(area name, part of the area) for a tile."""
    cells, box = grid(map_id)
    r = cells.get(tuple(tile))
    if r is None:
        return "unknown area", ""
    x0, x1, y0, y1 = box[r]
    third = lambda v, lo, hi: min(2, int(3 * (v - lo) / (hi - lo + 1)))
    ns = ("south", "", "north")[third(tile[1], y0, y1)]
    ew = ("west", "", "east")[third(tile[0], x0, x1)]
    part = "-".join(p for p in (ns, ew) if p)
    return strings().get("region_%d_%d" % (map_id, r), "area %d" % r), (part + " side") if part else "middle"


def map_data(map_id, names):
    """Everything the page needs to draw one map: area tiles, area labels and every placed node spot."""
    cells, _ = grid(map_id)
    by = collections.defaultdict(list)
    for p, r in cells.items():
        by[r].append(p)
    areas = []
    for r, pts in sorted(by.items()):
        cx, cy = sum(x for x, _ in pts) / len(pts), sum(y for _, y in pts) / len(pts)
        x, y = min(pts, key=lambda p: (p[0] - cx) ** 2 + (p[1] - cy) ** 2)
        areas.append({"name": strings().get("region_%d_%d" % (map_id, r), ""), "x": x, "y": y})
    db = sqlite3.connect(os.path.join(ROOT, "data", "entities", "entities.db"))
    spots = [[int(x), int(y), names[c].replace(" node", "")] for c, x, y in
             db.execute("select class, x, y from placement where map=? and class between 8000 and 8099", (map_id,))
             if c in names]
    return {"cells": [[x, y, r] for (x, y), r in cells.items()], "areas": areas, "spots": spots}


def map_of(classes):
    """The map whose placed nodes best cover these node classes."""
    db = sqlite3.connect(os.path.join(ROOT, "data", "entities", "entities.db"))
    on = collections.defaultdict(set)
    for c, m in db.execute("select distinct class, map from placement where class between 8000 and 8099"):
        if m != 99:
            on[c].add(m)
    votes = collections.Counter()
    for c in classes:
        for m in on.get(c, ()):
            votes[m] += 1.0 / len(on[c])
    return votes.most_common(1)[0][0] if votes else None


def main():
    sys.path.insert(0, os.path.join(ROOT, "scripts"))
    import map_scan, spawn_watch
    names = map_scan.names()
    rare = spawn_watch.rare_classes(300)
    db = sqlite3.connect(os.path.join(ROOT, "data", "entities", "entities.db"))
    rows = []
    for m, c, x, y in db.execute("select map, class, x, y from placement where class between 8000 and 8099"):
        if c not in rare or not grid(m)[0]:
            continue
        area, part = where(m, (int(x), int(y)))
        if area != "unknown area":
            rows.append((strings().get("Mainland_%d" % m, m), m, names.get(c, "node %d" % c).replace(" node", ""),
                         rare[c] // 60, area, part, int(x), int(y)))
    out = os.path.join(ROOT, "data", "private", "ingredient_spots.csv")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["island", "map_id", "ingredient", "respawn_minutes", "area", "part", "x", "y"])
        w.writerows(sorted(rows, key=lambda r: (r[1], r[2], r[4])))
    print("%d spots on %d islands -> %s" % (len(rows), len({r[1] for r in rows}), out))
    for name, n in collections.Counter((r[0], r[2]) for r in rows if r[1] == 11).items():
        print("  %s %s: %d spots" % (name[0], name[1], n))


if __name__ == "__main__":
    main()
