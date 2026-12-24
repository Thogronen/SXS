r"""Saved capture -> list of gather nodes and their tiles. Reads a file only; never touches the game or network.

  python scripts\map_scan.py --phone --near 137,98       fetch the phone's newest capture, list and draw it
  python scripts\map_scan.py captures\file.pcap             nodes present at the end of the capture
  python scripts\map_scan.py --phone --changes             also what appeared or vanished, and when (works mid-capture)
  python scripts\map_scan.py captures\file.pcap --near 137,98   sort by distance from your tile

The capture holds the map's entry list only if it was running BEFORE you entered the map (or restarted
the game); otherwise it holds just the changes made while it ran. The first line says which you have.
Node names are the item each node gives (data\entities\entities.db). Lists no players.
"""
import argparse, collections, datetime, json, os, sqlite3, struct, subprocess, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import sxs_decode as D
import sxs_stream as S

KNOWN = {8006: "Gem node", 8011: "Rolla tap", 8021: "Raw Ore tap", 8024: "Refined Ore node", 8026: "Sand pile"}


def names():
    out = dict(KNOWN)
    db = sqlite3.connect(os.path.join(ROOT, "data", "entities", "entities.db"))
    for cid, item in db.execute("select class_id, item_name from entity_rewards where class_id between 8000 and 8099 "
                                "and item_name is not null order by class_id, prob desc"):
        out.setdefault(cid, item + " node")
    # plants carry their ingredient's Chinese name in the placement name: look up the in-game item name
    items = sqlite3.connect(os.path.join(ROOT, "data", "sxs.db"))
    english = dict((zh, en) for zh, en in items.execute("select name_zh, name from items") if zh and en)
    for cid, label in db.execute("select distinct class, name from placement where class between 8000 and 8099"):
        for part in (label or "").split("_"):
            if part in english:
                out.setdefault(cid, english[part])
    # a node that shares its spawn group with a named one is the rarer kind of that node
    for (ents,) in items.execute("select Entitys from TbMapEntityGroupInfo"):
        ids = json.loads(ents or "[]")
        known = [out[c] for c in ids if c in out and not out[c].endswith("(rare kind)")]
        for c in ids:
            if 8000 <= c < 8100 and c not in out and known:
                out[c] = known[0].replace(" node", "") + " (rare kind)"
    return out


PHONE_DIR = "/sdcard/Download/PCAPdroid"


def fetch():
    """Copy the newest PCAPdroid capture off the phone (USB) into captures\\."""
    out = subprocess.run(["adb", "shell", "ls -t %s/*.pcap" % PHONE_DIR], capture_output=True, text=True, timeout=30)
    files = out.stdout.split()
    if out.returncode or not files:
        sys.exit("no capture found on the phone (is it plugged in?) " + out.stderr.strip())
    dest = os.path.join(ROOT, "captures", os.path.basename(files[0]))
    subprocess.run(["adb", "pull", files[0], dest], check=True, capture_output=True, timeout=120)
    return dest


def started(path):
    """Clock time of the first packet."""
    with open(path, "rb") as f:
        head = f.read(32)
    return datetime.datetime.fromtimestamp(struct.unpack("<I", head[24:28])[0])


def changes(ev, reg, shared, name, path):
    """Every node that appeared or vanished after the entry list, with its clock time."""
    for t, l, r in D.P.read_capture(path):
        d = D.P.ip_payload(l, r)
        if d and d[0] == "UDP" and len(d[5]) >= 24 and d[5][4] in (0x51, 0x52, 0x53, 0x54):
            first = t   # record times are counted from the first game packet
            break
    rows = []
    for t, kind, i, cls, _ in ev:
        if i[0] == shared and kind in ("ADD", "REMOVE") and cls and 8000 <= cls < 8100:
            p = D.entity_pos(reg, i)
            rows.append("%s  %-8s %-24s %s" % (datetime.datetime.fromtimestamp(first + t).strftime("%H:%M:%S"),
                        "appeared" if kind == "ADD" else "gone", name.get(cls, "node %d" % cls),
                        "(%d,%d)" % tuple(p) if p else "?"))
    print("changes while capturing: %d" % len(rows))
    for row in rows:
        print("  " + row)


def draw(found, me, path):
    """Picture of the map, north up: one coloured dot per node and a legend."""
    from PIL import Image, ImageDraw
    tiles = [p for v in found.values() for p in v] + ([me] if me else [])
    x0, x1 = min(x for x, _ in tiles) - 3, max(x for x, _ in tiles) + 3
    y0, y1 = min(y for _, y in tiles) - 3, max(y for _, y in tiles) + 3
    k, legend = 7, 210
    im = Image.new("RGB", ((x1 - x0) * k + legend, max((y1 - y0) * k, 24 * len(found) + 40)), (34, 44, 34))
    g = ImageDraw.Draw(im)
    for v in range(x0 - x0 % 20 + 20, x1, 20):
        g.line([((v - x0) * k, 0), ((v - x0) * k, (y1 - y0) * k)], fill=(58, 70, 58))
        g.text(((v - x0) * k + 2, 2), str(v), fill=(150, 160, 150))
    for v in range(y0 - y0 % 20 + 20, y1, 20):
        g.line([(0, (y1 - v) * k), ((x1 - x0) * k, (y1 - v) * k)], fill=(58, 70, 58))
        g.text((2, (y1 - v) * k - 12), str(v), fill=(150, 160, 150))
    colours = [(255, 140, 0), (90, 200, 255), (255, 90, 160), (170, 255, 90), (255, 230, 80), (190, 140, 255),
               (255, 255, 255), (80, 255, 210), (255, 110, 90), (200, 170, 120), (130, 160, 255), (160, 160, 160)]
    for i, (n, pts) in enumerate(sorted(found.items())):
        c = (255, 40, 40) if n.startswith("Refined") else colours[i % len(colours)]
        r = 7 if n.startswith("Refined") else 3
        for x, y in pts:
            px, py = (x - x0) * k, (y1 - y) * k
            g.ellipse([px - r, py - r, px + r, py + r], fill=c)
        g.ellipse([im.width - legend + 8, 14 + 24 * i, im.width - legend + 18, 24 + 24 * i], fill=c)
        g.text((im.width - legend + 26, 13 + 24 * i), "%s (%d)" % (n, len(pts)), fill=(235, 235, 235))
    if me:
        px, py = (me[0] - x0) * k, (y1 - me[1]) * k
        g.ellipse([px - 7, py - 7, px + 7, py + 7], outline=(255, 255, 255), width=3)
        g.text((px + 10, py - 6), "you", fill=(255, 255, 255))
    im.save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pcap", nargs="?")
    ap.add_argument("--phone", action="store_true", help="fetch the newest capture from the phone")
    ap.add_argument("--near", help="your tile as x,y")
    ap.add_argument("--changes", action="store_true", help="also list nodes that appeared or vanished, with times")
    a = ap.parse_args()
    if a.phone:
        a.pcap = fetch()
    if not a.pcap:
        ap.error("give a capture file or --phone")
    D.SC = D.Schema()
    _, mt = S.load_names()
    recs = list(D.stamped(*D.timed_records(a.pcap)["down"]))
    reg, ev = D.build_events(recs, mt)
    if not ev:
        print("no map entities in this capture")
        return
    shared = collections.Counter(i[0] for _, k, i, _, _ in ev if k in ("ADD", "LIST")).most_common(1)[0][0]
    present, listed = {}, 0
    for t, kind, i, cls, det in ev:
        if i[0] != shared:
            continue
        if kind in ("ADD", "LIST"):
            listed += kind == "LIST"
            present[i] = (cls, D.entity_pos(reg, i), t)
        elif kind == "REMOVE":
            present.pop(i, None)
    pts = [p for _, p, _ in present.values() if p]
    span = "x %d-%d, y %d-%d" % (min(x for x, _ in pts), max(x for x, _ in pts),
                                 min(y for _, y in pts), max(y for _, y in pts)) if pts else "none"
    print("%s. %.0f s of capture, %d things present at the end, %s." % (
        "Map entry list: %d entries" % listed if listed else "NO map entry list (changes only)",
        recs[-1][0], len(present), span))
    print("capture %s started %s" % (os.path.basename(a.pcap), started(a.pcap).strftime("%H:%M:%S on %Y-%m-%d")))
    name = names()
    me = tuple(map(int, a.near.split(","))) if a.near else None
    found = collections.defaultdict(list)
    for cls, p, _ in present.values():
        if cls and 8000 <= cls < 8100 and p:
            found[name.get(cls, "node %d" % cls)].append(tuple(p))
    if a.changes:
        changes(ev, reg, shared, name, a.pcap)
    for n, tiles in sorted(found.items()):
        if me:
            tiles.sort(key=lambda p: max(abs(p[0] - me[0]), abs(p[1] - me[1])))
        else:
            tiles.sort()
        print("%-24s %3d  %s" % (n, len(tiles), " ".join("(%d,%d)" % p for p in tiles[:12]) + (" ..." if len(tiles) > 12 else "")))
    if not found:
        print("no gather nodes")
        return
    out = os.path.splitext(a.pcap)[0] + "_map.png"
    draw(found, me, out)
    print("picture: " + out)


if __name__ == "__main__":
    main()
