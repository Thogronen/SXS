r"""Read a player's Skill page and profile card screenshots: Technique/Charm icons, ranks, Lv numbers, Power, level and stats.
Reference implementation for the site's browser importer (engine\importer.js): change this first, re-run, then make the JS match.
Local only: nothing leaves this machine. Read-only.

  python scripts\import_screens.py skills.jpg --kind skills            # prints what it read
  python scripts\import_screens.py --export                             # engine\data\import.json (glyphs + icon descriptors)
  python scripts\import_screens.py --record                             # engine\test\import_cases.json from data\screens\

Layouts are for a phone screenshot about 9:20 (1080x2400), coordinates in a 900-wide frame (scaled by width/900).
Digits are matched to glyphs rendered from the game's own fonts (data\fonts: Asap Condensed and MPLUS Rounded 1c, several weights),
not to a screenshot library. Icons: same matcher as import_skills.py at 32x32 (coarse offsets), border colour and stars give the rank.
"""
import argparse, base64, csv, json, math, os, re, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import import_skills as imp

# ---------------------------------------------------------------- glyph templates
GLYPHS = "0123456789.,KM%Lv"
FONTS = ["data/fonts/AsapCondensed-Medium.ttf", "data/fonts/MPLUSRounded1c-Medium.ttf"]
WEIGHTS = (0, 1, 2, 3, 4, 6)
TW, TH = 12, 20                                  # template grid

def render(ch, stroke, fi):
    f = ImageFont.truetype(os.path.join(ROOT, FONTS[fi]), 80)
    im = Image.new("L", (140, 140), 0)
    ImageDraw.Draw(im).text((20, 10), ch, font=f, fill=255, stroke_width=stroke)
    return np.array(im) > 127

def norm(m):
    """Crop a boolean mask to its ink, return (TH x TW grid in 0..1, width/height, height) or None."""
    ys, xs = np.where(m)
    if not len(ys):
        return None
    m = m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    h, w = m.shape
    r = np.array(Image.fromarray((m * 255).astype("uint8")).resize((TW, TH), Image.BOX)) / 255.
    return r, w / h, h

def templates():
    out = []
    for ch in GLYPHS:
        for fi in range(len(FONTS)):
            for sw in WEIGHTS:
                r, ar, _ = norm(render(ch, sw, fi))
                out.append((ch, r, ar))
    return out

_TPL = None
def tpl():
    global _TPL
    if _TPL is None:
        _TPL = templates()
    return _TPL

# ---------------------------------------------------------------- text reading
def long_rows(mask, frac=.5):
    W = mask.shape[1]
    out = np.zeros(mask.shape[0], bool)
    for i, r in enumerate(mask):
        best = run = 0
        for v in r:
            run = run + 1 if v else 0
            best = max(best, run)
        out[i] = best >= frac * W
    return out

def segments(mask):
    cols = mask.any(axis=0)
    out, x, W = [], 0, len(cols)
    while x < W:
        if cols[x]:
            s = x
            while x < W and cols[x]:
                x += 1
            ys = np.where(mask[:, s:x].any(axis=1))[0]
            out.append((s, x, int(ys.min()), int(ys.max()) + 1))
        else:
            x += 1
    return out

def split_touching(mask, gs):
    """Glyphs that touch (bold digits) are cut at the thinnest column near each expected boundary."""
    H = max((g[3] - g[2] for g in gs), default=0)
    out = []
    for s, e, y0, y1 in gs:
        w = e - s
        k = round(w / (.62 * H)) if (y1 - y0) >= .6 * H else 1
        if k < 2:
            out.append((s, e, y0, y1))
            continue
        col = mask[:, s:e].sum(axis=0)
        cuts = [s]
        for j in range(1, k):
            c = int(round(j * w / k))
            lo, hi = max(1, c - int(.18 * w)), min(w - 1, c + int(.18 * w) + 1)
            cuts.append(s + lo + int(np.argmin(col[lo:hi])))
        cuts.append(e)
        for a, b in zip(cuts, cuts[1:]):
            ys = np.where(mask[:, a:b].any(axis=1))[0]
            if len(ys):
                out.append((a, b, int(ys.min()), int(ys.max()) + 1))
    return out

def read_text(img, box, scale, light=True, thr=170, chars="0123456789.,KM"):
    """Characters in a box (900-wide frame coordinates). light = pale text on a dark ground, else dark on pale."""
    c = np.asarray(img.crop(tuple(int(v * scale) for v in box)).convert("RGB")).astype(float)
    lum, sat = c.mean(axis=2), c.max(axis=2) - c.min(axis=2)
    mask = ((lum > thr) & (sat < 60)) if light else ((lum < 110) & (sat < 70))
    mask = mask & ~long_rows(mask)[:, None]
    gs = split_touching(mask, segments(mask))
    if not gs:
        return ""
    H = max(g[3] - g[2] for g in gs)
    txt = ""
    for s, e, y0, y1 in gs:
        h = y1 - y0
        if h < .4 * H:
            if "." in chars and h >= 2:
                txt += "."
            continue
        if e - s < 3:
            continue
        n = norm(mask[:, s:e])
        best = min((np.mean((n[0] - t) ** 2) + .5 * abs(math.log(n[1] / ta)), ch) for ch, t, ta in tpl() if ch in chars)
        txt += best[1]
    return txt

def number(txt):
    """'128K' -> 128000, '9.28K' -> 9280, '33.3K' -> 33300, '1.2M' -> 1200000, '50' -> 50."""
    m = re.fullmatch(r"(\d+(?:\.\d+)?)([KM]?)", txt)
    if not m:
        return None
    return round(float(m[1]) * {"": 1, "K": 1e3, "M": 1e6}[m[2]])

def lv_number(txt):
    t = txt.split(".")[-1] if "." in txt else txt
    d = re.sub(r"[^0-9]", "", t)
    return int(d) if d else None

# ---------------------------------------------------------------- layouts (900-wide frame)
SKILLS_Y = (420, 565, 710, 855)
def skills_slots():
    out = [("equipped Technique", 118, y, "lv") for y in SKILLS_Y] + [("equipped Charm", 785, y, "lv") for y in SKILLS_Y]
    out += [("owned", 128 + 160.5 * k, 1210 + 152 * r, "lv") for r in range(3) for k in range(5)]
    return out

PROFILE_X = (121, 214, 307, 400, 502, 594, 687, 779)
def lv_box(kind, cx, cy):
    return (cx - 20, cy + 25, cx + 52, cy + 55)

N = 32
OFFSETS = (-4, 0, 4)
RADII = (.75, .85, .92)
MIN_MATCH = .45

def vec_box(im):
    a = np.asarray(im.resize((N, N), Image.BOX), float)[imp.MASK]
    a = a - a.mean(0)
    n = np.linalg.norm(a)
    return a.ravel() / n if n else a.ravel()

def setup_icons():
    imp.N = N
    imp.vec = vec_box
    yy, xx = np.mgrid[:N, :N]
    imp.MASK = ((xx - (N - 1) / 2) ** 2 + (yy - (N - 1) / 2) ** 2 < (.39 * N) ** 2)
    return imp.load_icons()

def match_icon(img, cx, cy, R, icons):
    best, score, off = None, -1, (0, 0)
    for dx in OFFSETS:
        for dy in OFFSETS:
            for rad in RADII:
                c = imp.vec(img.crop((int(cx + dx - R * rad), int(cy + dy - R * rad), int(cx + dx + R * rad), int(cy + dy + R * rad))))
                for sid, (nm, vs) in icons.items():
                    sc = max(float(c @ v) for v in vs)
                    if sc > score:
                        best, score, off = sid, sc, (dx, dy)
    return best, score, off

def read_screen(path, kind, icons, thr=190):
    """-> dict(kind, level, power, stats?, slots=[dict(where, id, name, rank, border, stars, lv)])"""
    img = Image.open(path).convert("RGB")
    k = img.width / 900
    res = dict(kind=kind, size=[img.width, img.height])
    if kind == "skills":
        res["level"] = lv_number(read_text(img, (35, 197, 105, 225), k, thr=170, chars="0123456789.Lv"))
        res["power"] = number(read_text(img, (193, 180, 288, 213), k, thr=170))
        coords = [(w, x, y) for w, x, y, _ in skills_slots()]
        L = imp.LAYOUTS["skills"]
    else:
        res["power"] = number(read_text(img, (88, 470, 200, 520), k, thr=170))
        res["level"] = number(read_text(img, (775, 652, 825, 690), k, light=False, chars="0123456789"))
        res["stats"] = {key: number(read_text(img, b, k, light=False)) for key, b in
                        (("Attack", (330, 950, 410, 985)), ("Defence", (730, 950, 810, 985)),
                         ("MaxHp", (330, 985, 410, 1020)), ("Speed", (730, 985, 810, 1020)))}
        res["slots"] = []                                 # the profile card gives numbers only: its small icons match worse
        return res
    R = L["r"] * k
    slots = []
    for i, (where, x, y) in enumerate(coords):
        cx, cy = x * k, y * k
        sid, score, off = match_icon(img, cx, cy, R, icons)
        if score < MIN_MATCH:
            continue
        cx, cy = cx + off[0], cy + off[1]
        col = imp.border(img, cx, cy, R)
        st = imp.stars(img, cx, cy, R, col)
        rank = imp.FIRST_RANK[col] + st if col in imp.FIRST_RANK else None
        box = lv_box("skills", x, y)
        lv = lv_number(read_text(img, box, k, thr=thr, chars="0123456789.Lv"))
        slots.append(dict(i=i, where=where, id=sid, name=icons[sid][0], match=round(score, 2), border=col, stars=st, rank=rank, lv=lv))
    res["slots"] = slots
    return res

def dump_raw():
    """Decoded pixels of the test screenshots (RGBA bytes) so the Node test needs no image decoder."""
    for kind, f in SCREENS:
        im = Image.open(os.path.join(ROOT, f)).convert("RGBA")
        open(os.path.join(ROOT, "engine", "test", kind + ".rgba"), "wb").write(im.tobytes())
        print("raw", kind, im.size)

def export():
    """engine\\data\\import.json: glyph templates and icon descriptors (derived numbers, not images)."""
    icons = setup_icons()
    glyphs = [dict(c=ch, ar=round(ar, 4), g="".join("%d" % min(9, int(v * 9.999)) for v in r.ravel())) for ch, r, ar in tpl()]
    ic = []
    for sid, (nm, vs) in icons.items():
        ic.append(dict(id=sid, name=nm, v=[base64.b64encode(np.round(v * 127 / max(1e-9, np.abs(v).max())).astype(np.int8).tobytes()).decode() for v in vs]))
    out = dict(version=1, N=N, tw=TW, th=TH, glyphs=glyphs, icons=ic, offsets=OFFSETS, radii=RADII, min_match=MIN_MATCH)
    path = os.path.join(ROOT, "engine", "data", "import.json")
    json.dump(out, open(path, "w"), separators=(",", ":"))
    print("wrote", path, round(os.path.getsize(path) / 1e6, 2), "MB;", len(glyphs), "glyphs,", len(ic), "icons")

SCREENS = (("skills", "data/screens/skills.jpg"), ("profile", "data/screens/profile.jpg"))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="*")
    ap.add_argument("--kind", default="skills", choices=("skills", "profile"))
    ap.add_argument("--export", action="store_true")
    ap.add_argument("--record", action="store_true")
    ap.add_argument("--raw", action="store_true")
    a = ap.parse_args()
    if a.export:
        export()
        return
    if a.raw:
        dump_raw()
        return
    icons = setup_icons()
    jobs = list(SCREENS) if a.record else [(a.kind, f) for f in a.files]
    out = {}
    for kind, f in jobs:
        r = read_screen(os.path.join(ROOT, f) if a.record else f, kind, icons)
        out[kind] = r
        print(kind, {k: v for k, v in r.items() if k != "slots"})
        for s in r["slots"]:
            print("  %-18s %-22s id %d match %.2f %-6s %d* rank %s Lv %s" % (s["where"], s["name"], s["id"], s["match"], s["border"], s["stars"], s["rank"], s["lv"]))
    if a.record:
        path = os.path.join(ROOT, "engine", "test", "import_cases.json")
        json.dump(out, open(path, "w"), indent=1)
        print("wrote", path)

if __name__ == "__main__":
    main()
