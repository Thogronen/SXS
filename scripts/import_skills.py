r"""Read the Skill screen (Technique or Charm tab) of a player's screenshot: which skill is in each slot and its rank.
Runs locally; nothing leaves this machine. Read-only.

  python scripts\\import_skills.py shot1.jpg shot2.jpg [--json out.json]
  python scripts\\import_skills.py profile.jpg --layout profile

Layouts (coordinates for a 900-wide screenshot, scaled to the real width):
  skills  : the Skill page: 4 equipped Techniques on the left, 4 Charms on the right, owned list below the tabs
  profile : the Profile card: 4 Techniques then 4 Charms in one row
What it reads: the icon (matched against data\\icons\\items), the border colour (rank group) and the star marks.
What it does not read yet: the "Lv." number (no OCR installed) - pass --level T=41,C=40 or fill it in by hand.
Rank rule (inferred from facts B006): blue 1-2, purple 3-5, orange 6-9; each star = one rank above the colour's first.
Stars: pale-blob count on the rim (see stars() below), not fixed-point probes.
"""
import argparse, colorsys, csv, json, os, sys
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
N = 64
_yy, _xx = np.mgrid[:N, :N]
MASK = ((_xx - 31.5) ** 2 + (_yy - 31.5) ** 2 < 25 ** 2)

LAYOUTS = {
    "skills": dict(r=66, equipped=[("equipped Technique", 118, y) for y in (420, 565, 710, 855)]
                                  + [("equipped Charm", 785, y) for y in (420, 565, 710, 855)],
                   grid=[("owned", x, y) for y in (1210, 1362, 1514) for x in (128, 288.5, 449, 609.5, 770)]),
    "profile": dict(r=40, equipped=[("equipped Technique", x, 1325) for x in (121, 214, 307, 400)]
                                   + [("equipped Charm", x, 1325) for x in (502, 594, 687, 779)], grid=[]),
}
FIRST_RANK = {"blue": 1, "purple": 3, "orange": 6}

def vec(im):
    a = np.asarray(im.resize((N, N), Image.LANCZOS), float)[MASK]
    a = a - a.mean(0)
    n = np.linalg.norm(a)
    return a.ravel() / n if n else a.ravel()

def load_icons():
    icons = {}
    for r in csv.DictReader(open(os.path.join(ROOT, "data/icons/items/index.csv"), encoding="utf-8")):
        if r["status"] == "ok" and r["id"].isdigit() and 10000 <= int(r["id"]) < 11000:
            im = Image.open(os.path.join(ROOT, "data/icons/items/%s.png" % r["id"])).convert("RGBA")
            bg = Image.new("RGBA", im.size, (60, 45, 40, 255))
            bg.alpha_composite(im)
            bg = bg.convert("RGB")
            icons[int(r["id"])] = (r["name"], [vec(bg.crop((z, z, bg.width - z, bg.height - z))) for z in (0, 16)])
    return icons

def hsv_at(img, x, y):
    r, g, b = img.getpixel((int(x), int(y)))[:3]
    return colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)

def border(img, cx, cy, R):
    """Border colour from the ring just inside the rim, skipping the star corner (upper left)."""
    import math
    hs = []
    for k in range(36):
        a = k * 10
        if 150 <= a <= 260:                       # star corner (angles measured with y pointing down)
            continue
        h, s, v = hsv_at(img, cx + .93 * R * math.cos(math.radians(a)), cy + .93 * R * math.sin(math.radians(a)))
        if s > .35 and v > .35:
            hs.append(h * 360)
    if not hs:
        return "none"
    h = float(np.median(hs))
    return "orange" if h < 50 or h > 340 else "purple" if 240 <= h <= 330 else "blue" if 180 <= h < 240 else "other(%d)" % h

STAR_MAX = {"blue": 1, "purple": 2, "orange": 3}
STAR_ANGLE0, STAR_STEP, STAR_TOL = 19.0, 15.5, 8.0      # centre of star j on the rim: degrees above the horizontal, to the left
STAR_AREA = (.013, .014, .0215)                         # min blob area / R^2 for star j = 0, 1, 2+ (the later ones sit near the rim's diamond mark, which also makes a blob)

def star_fill(r, g, b, col):
    """True for the pale fill of a star sprite (light orange on orange/blue frames, lavender on purple), by hue/saturation/value."""
    mx, mn = max(r, g, b), min(r, g, b)
    if mx < .88 * 255 or mx == mn:
        return False
    s, d = (mx - mn) / mx, mx - mn
    h = ((g - b) / d % 6 if mx == r else (b - r) / d + 2 if mx == g else (r - g) / d + 4) * 60
    if col == "purple":
        return 240 < h < 320 and .15 < s < .55
    if col == "blue":
        return 180 < h < 250 and .2 < s < .6
    return 20 < h < 55 and .3 < s < .62

def stars(img, cx, cy, R, col="orange"):
    """Count the star marks on the rim at the left. The pale fill of each star is a separate blob (the dark outline
    cuts stacked stars apart), so: threshold the fill colour in a window left of the icon, label 4-connected blobs, and
    count how many of the expected positions (angle 19, 3.5, -12 degrees above the horizontal) hold a star-sized blob.
    No fixed-point saturation probes: shifts of a few pixels and JPEG/PNG decode differences do not change the blobs.
    Unverified: 3-star stacks, blue/green frames, other phones."""
    import math
    x0, x1 = int(cx - 1.3 * R), int(cx - .62 * R)
    y0, y1 = int(cy - .5 * R), int(cy + .8 * R)
    W, H = x1 - x0, y1 - y0
    px = img.crop((x0, y0, x1, y1)).convert("RGB").load()
    m = [[star_fill(*px[x, y], col) for x in range(W)] for y in range(H)]
    seen = [[False] * W for _ in range(H)]
    blobs = []
    for y in range(H):
        for x in range(W):
            if not m[y][x] or seen[y][x]:
                continue
            q, area, sx, sy, edge = [(x, y)], 0, 0, 0, False
            seen[y][x] = True
            while q:
                u, v = q.pop()
                area += 1; sx += u; sy += v
                if u == W - 1:
                    edge = True
                for du, dv in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    a, b = u + du, v + dv
                    if 0 <= a < W and 0 <= b < H and m[b][a] and not seen[b][a]:
                        seen[b][a] = True
                        q.append((a, b))
            if not edge:                       # touching the icon side of the window = icon art, not a star
                blobs.append((area, math.degrees(math.atan2(-(y0 + sy / area - cy), -(x0 + sx / area - cx)))))
    n = 0
    for j in range(STAR_MAX.get(col, 0)):
        ang = STAR_ANGLE0 - STAR_STEP * j
        need = STAR_AREA[min(j, 2)] * R * R
        if any(abs(a - ang) <= (STAR_TOL if j == 0 else 6) and ar >= need for ar, a in blobs):
            n += 1
        else:
            break
    return n

def read(path, layout, icons):
    img = Image.open(path).convert("RGB")
    k = img.width / 900
    L = LAYOUTS[layout]
    R = L["r"] * k
    out = []
    for kind, x, y in L["equipped"] + L["grid"]:
        cx, cy = x * k, y * k
        best, score, off = None, -1, (0, 0)
        for dx in range(-4, 5, 2):
            for dy in range(-4, 5, 2):
                for rad in (.75, .85, .92):
                    c = vec(img.crop((int(cx + dx - R * rad), int(cy + dy - R * rad), int(cx + dx + R * rad), int(cy + dy + R * rad))))
                    for sid, (nm, vs) in icons.items():
                        s = max(float(c @ v) for v in vs)
                        if s > score:
                            best, score, off = sid, s, (dx, dy)
        if score < .45:
            continue                              # empty slot
        cx, cy = cx + off[0], cy + off[1]         # centre as found by the icon match
        col = border(img, cx, cy, R)
        st = stars(img, cx, cy, R, col)
        rank = FIRST_RANK.get(col, 0) + st if col in FIRST_RANK else None
        out.append(dict(where=kind, id=best, name=icons[best][0], match=round(score, 2), border=col, stars=st, rank=rank))
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--layout", default="skills", choices=list(LAYOUTS))
    ap.add_argument("--json")
    a = ap.parse_args()
    icons = load_icons()
    result = {}
    for f in a.files:
        rows = read(f, a.layout, icons)
        print("\n" + os.path.basename(f))
        for r in rows:
            print("  %-18s %-20s id %-6d match %.2f  %-6s %d star(s) -> rank %s" % (
                r["where"], r["name"], r["id"], r["match"], r["border"], r["stars"], r["rank"]))
        result[f] = rows
    if a.json:
        json.dump(result, open(a.json, "w", encoding="utf-8"), indent=1)

if __name__ == "__main__":
    main()
