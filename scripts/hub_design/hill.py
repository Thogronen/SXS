"""One grassy hillside for the Pets page. field(): sky, mountains, the whole meadow and the tree. bank(): a low mossy step that grows out of the field (transparent, laid over it, one per tier). Colours are measured from the game's painted field; bushes, rocks, fences, trees and mountains are the game's own pieces (extract_land.py). Drawn at double size."""
import json, math, os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from p_tree import HS, LAYOUT, SKY_DAY, SPRITES, url
HERE = os.path.dirname(os.path.abspath(__file__)); K = 2; W, H = 2600, 900
smooth = lambda t: max(0, min(1, t)) ** 2 * (3 - 2 * max(0, min(1, t)))


def sp(n, w, flip=False):
    im = Image.open(os.path.join(HERE, 'land', n + '.png')).convert('RGBA'); im = im.crop(im.getbbox()); im = im.resize((round(w * K), round(im.height * w * K / im.width)), Image.LANCZOS)
    return im.transpose(Image.FLIP_LEFT_RIGHT) if flip else im


def put(bg, im, x, base):      # x = left, base = where it stands
    x, y = round(x * K), round(base * K) - im.height
    if x < bg.width and x + im.width > 0: bg.alpha_composite(im.crop((max(0, -x), max(0, -y), im.width, im.height)), (max(0, x), max(0, y)))


def strokes(size, R, n, cols, wid, hei, a, blur):
    """Long flat brush strokes, the way the game paints grass."""
    im = Image.new('RGBA', size, cols[0] + (0,)); d = ImageDraw.Draw(im)      # clear, but already the right green, so the blur leaves no dark rim
    for _ in range(n):
        y = R.uniform(0, size[1]); near = .45 + .75 * y / size[1]; w, h = R.uniform(*wid) * K * near, R.uniform(*hei) * K * near; x = R.uniform(-w, size[0]); c = R.choice(cols) + (R.randint(*a),); top, bot = [], []
        for i in range(13): t = i / 12; b = math.sin(math.pi * t) ** .45; top.append((x + w * t, y - h * b * R.uniform(.75, 1))); bot.append((x + w * t, y + h * b * R.uniform(.5, 1)))
        d.polygon(top + bot[::-1], fill=c)
    return im.filter(ImageFilter.GaussianBlur(blur * K))


def lip(d, pts, R, t=lambda x: 1, big=1):
    """The leafy edge: clumps of short blades hanging over the bank."""
    for cols, off, ln, st in (([(84, 150, 104)], 5.5, (6, 9.5), 3.2), ([(103, 176, 116), (96, 168, 112)], 2.2, (5.5, 9), 2.9), ([(122, 194, 127), (131, 201, 133)], -2.2, (4.5, 8), 3.1)):
        x = pts[0][0]; f = dict(); xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
        while x < pts[-1][0]:
            y = float(np.interp(x, xs, ys)); s = t(x) * big
            if s > .05:
                L = R.uniform(*ln) * s; w = R.uniform(3.2, 5.2) * (.5 + .5 * s); le = R.uniform(-2.4, .8) * s; o = off * s
                d.polygon([((x + a) * K, (y + o + b) * K) for a, b in ((-w, -4.5 * s), (-w * .8, L * .3), (le, L), (w * .6, L * .35), (w, -4.5 * s))], fill=R.choice(cols) + (255,))
            x += R.uniform(.6, 1.25) * st


def face(size, pts, hgt, R, a=255):
    """The mossy side under the lip: upright strokes, lighter where the light falls, an uneven foot."""
    m = Image.new('L', size, 0); foot = []; x = pts[-1][0]; xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    while x > pts[0][0]: y = float(np.interp(x, xs, ys)); h = hgt(x); e = R.choice((0, 0, 1.5, 4, 7)) * min(1, h / 24); foot += [(x, y + h + e * .3), (x - 3, y + h + e), (x - 7, y + h + e * .5)]; x -= R.uniform(9, 17)
    ImageDraw.Draw(m).polygon([(p[0] * K, p[1] * K) for p in pts + foot], fill=255); c = Image.new('RGBA', size, (74, 131, 103, 255)); d = ImageDraw.Draw(c, 'RGBA'); g = Image.new('RGBA', size, (74, 131, 103, 0)); gd = ImageDraw.Draw(g)
    for _ in range(int(size[0] / K / 26)): x = R.uniform(0, size[0]); w = R.uniform(50, 190) * K; gd.polygon([(x, 0), (x + w, 0), (x + w * .8, size[1]), (x + w * .15, size[1])], fill=R.choice([(90, 153, 113), (83, 144, 109), (67, 120, 100), (64, 115, 99)]) + (130,))
    c.alpha_composite(g.filter(ImageFilter.GaussianBlur(9 * K))); return c, m.filter(ImageFilter.GaussianBlur(.5 * K))


def bank(seed, w=2100, h=130):
    """A fold in the grass, not a wall: only light and shade (see-through), so it takes the colour of the field wherever it lies. Crest at y 48; it swells, thins out and breaks up along the way."""
    n = f'pets_bank_{seed}.png'; out = os.path.join(SPRITES, n)
    if not os.path.exists(out):
        R = random.Random(seed * 7); a = [R.uniform(0, 6.3) for _ in range(5)]; X = np.arange(w * K) / K; Y = (np.arange(h * K) / K)[:, None]
        sm = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1)); y = lambda x: 48 + 4 * np.sin(x / 150 + a[0]) + 2 * np.sin(x / 53 + a[1]) - 9 * (1 - sm((x - 6) / 150))
        st = sm((X - 8) / 120) * np.clip(.74 + .24 * np.sin(X / 128 + a[2]) + .17 * np.sin(X / 61 + a[3]), .3, 1); cr = y(X); D = Y - cr
        g = np.random.default_rng(seed); vs = np.interp(X, np.arange(0, w + 9, 9), np.convolve(g.uniform(-1, 1, w // 9 + 4), [.25, .5, .25], 'same')[:len(np.arange(0, w + 9, 9))]); dep = (17 + 9 * st) * (1 + .3 * vs)      # uneven, like upright brush strokes
        dark = np.where(D > 0, np.clip(1 - D / dep, 0, 1) ** 1.25, np.clip(1 + D / 2, 0, 1)) * st * (.6 + .1 * vs); lite = np.where(D <= 0, np.clip(1 + D / 17, 0, 1) ** 1.8, 0) * st * .42
        L = lambda c, al: Image.fromarray(np.dstack([np.full(al.shape, v, np.uint8) for v in c] + [(np.clip(al, 0, 1) * 255).astype(np.uint8)]))
        im = L((44, 112, 86), dark); im.alpha_composite(L((168, 222, 150), lite)); d = Image.new('RGBA', im.size, (150, 212, 140, 0)); dd = ImageDraw.Draw(d); x = 12
        while x < w:      # blades on the crest: thick here, hardly any there
            q = float(np.interp(x, X, st)); b = float(y(np.array(x)))
            if R.random() < q * .95: ln = R.uniform(4, 9.5) * (.5 + .5 * q); u = R.uniform(-2.6, 2.6); dd.polygon([((x - 2.1) * K, (b - 1.5) * K), ((x + 2.1) * K, (b - 1.5) * K), ((x + u) * K, (b + ln) * K)], fill=R.choice([(134, 202, 132), (124, 194, 126), (146, 210, 138), (113, 184, 119)]) + (R.randint(170, 245),))
            x += R.uniform(1.5, 3.1)
        im.alpha_composite(d); im.save(out, optimize=True)
    return url(n)


def sign(wide=0):
    """A signpost in the wood of the home's fences: a log with a cut end, two planks, dark outline. The letter is painted on by the page."""
    n = f'pets_sign_{wide}.png'; out = os.path.join(SPRITES, n)
    if not os.path.exists(out):
        R = random.Random(4 + wide); z = 8; W_, H_ = 72, 84; im = Image.new('RGBA', (W_ * z, H_ * z), (60, 45, 42, 0)); d = ImageDraw.Draw(im); P = lambda *p: [(x * z, y * z) for x, y in p]; ink = (61, 47, 45, 255)
        def shape(pts, fill, o=1.5): d.polygon(P(*pts), fill=fill); d.line(P(*pts, pts[0], pts[1]), fill=ink, width=round(o * z), joint='curve')
        shape([(31.5, 8), (40.5, 6), (41, 76), (31, 77)], (118, 105, 101, 255)); d.polygon(P((37.5, 9), (39.8, 8.500), (40.2, 75), (37.8, 75)), fill=(93, 82, 81, 255)); d.line(P((34, 14), (33.6, 74)), fill=(141, 127, 120, 255), width=z)
        d.ellipse([31 * z, 3.4 * z, 41 * z, 10.4 * z], fill=(196, 164, 135, 255), outline=ink, width=round(1.4 * z)); d.ellipse([33.6 * z, 5.2 * z, 38.4 * z, 8.6 * z], outline=(150, 118, 96, 255), width=round(.8 * z))
        x0, x1 = (4, 68) if wide else (10, 62)
        for y0, y1, l, r, c in ((15, 32, 0, -2, (150, 116, 96)), (31, 47.5, 2.5, 1, (139, 106, 88))):
            pts = [(x0 + l, y0 + .8), (x0 + l + 14, y0), (x1 + r - 12, y0 + .6), (x1 + r, y0 - .2), (x1 + r + 1.8, y0 + 5), (x1 + r - .4, y0 + 9), (x1 + r + 1, y1 - .6), (x1 + r - 18, y1), (x0 + l + 9, y1 - .5), (x0 + l - .8, y1), (x0 + l - 1.6, y0 + 10), (x0 + l + .6, y0 + 6)]; shape(pts, c + (255,))
            d.line(P((x0 + l + 2.2, y0 + 2.2), (x1 + r - 2, y0 + 1.900)), fill=tuple(v + 26 for v in c) + (255,), width=round(1.5 * z))
            for _ in range(5): u = R.uniform(x0 + 5, x1 - 22); v = R.uniform(y0 + 5, y1 - 3); d.line(P((u, v), (u + R.uniform(5, 9), v + R.uniform(-.6, .6)), (u + R.uniform(10, 18), v)), fill=tuple(q - 24 for q in c) + (255,), width=round(.8 * z), joint='curve')
            for u in (x0 + l + 4.5, x1 + r - 4.5): d.ellipse([(u - 1.1) * z, ((y0 + y1) / 2 - 1.1) * z, (u + 1.1) * z, ((y0 + y1) / 2 + 1.1) * z], fill=ink)
        im = im.resize((W_ * 2, H_ * 2), Image.LANCZOS); t = sp('Front_Grass01', 24); im.alpha_composite(t, (22, H_ * 2 - t.height - 1)); im.alpha_composite(sp('Front_Grass01', 17, True), (82, H_ * 2 - 22)); im.save(out, optimize=True)
    return url(n)


def field():
    n = 'pets_hill_day.jpg'; out = os.path.join(SPRITES, n)
    if not os.path.exists(out):
        R = random.Random(8); bg = Image.new('RGBA', (W * K, H * K)); d = ImageDraw.Draw(bg); a, b = SKY_DAY
        for y in range(H * K): t = min(1, y / (330 * K)); d.line([(0, y), (W * K, y)], fill=tuple(int(p + (q - p) * t) for p, q in zip(a, b)) + (255,))
        hz = lambda x: 222 - 14 * smooth((x - 250) / 900) + 5 * math.sin(x / 210 + 1) + 2 * math.sin(x / 71)
        for s, w, x, y in (('Back_Noon_Cloud02', 330, 480, 215), ('Back_Noon_Cloud03', 480, 900, 200), ('Back_Noon_Cloud01', 420, 1700, 220)): c = sp(s, w); c.putalpha(c.getchannel('A').point(lambda v: int(v * .8))); put(bg, c, x, y)
        for s, w, x in (('Back_Mountain03', 760, 330), ('Back_Mountain02', 420, 60), ('Back_Mountain03', 900, 1250)): put(bg, sp(s, w), x, 236)
        for s, w, x, f in (('Mid_Tree04', 200, 1010, 0), ('Mid_Tree02', 170, 1165, 0), ('Mid_Tree03', 260, 1270, 1), ('Mid_Tree05', 220, 1560, 0), ('Mid_Tree04', 260, 1850, 1)):      # far trees, a little hazy
            im = sp(s, w, f); z = Image.new('RGBA', im.size, (170, 208, 205, 255)); z = Image.blend(im, z, .22); z.putalpha(im.getchannel('A')); put(bg, z, x, hz(x + w / 2) + 7)
        x = -20
        while x < W: s, w = R.choice((('Mid_Bush02', 120), ('Mid_Bush01', 90), ('Front_Bush01', 150), ('Mid_Gras01', 90), ('Mid_Gras02', 90))); put(bg, sp(s, w, R.random() < .5), x, hz(x + w / 2) + 5); x += w * R.uniform(.55, 1.5)
        g = np.zeros((H * K, W * K, 3), np.uint8); yy = np.linspace(0, 1, H * K)[:, None]; stops = ((.21, (150, 206, 142)), (.36, (134, 199, 134)), (.62, (122, 191, 126)), (1, (109, 181, 119)))
        for c in range(3): g[:, :, c] = np.interp(yy, [s[0] for s in stops], [s[1][c] for s in stops]).astype(np.uint8)
        g = Image.fromarray(g).convert('RGBA')
        g.alpha_composite(strokes(g.size, R, 150, [(150, 210, 142), (142, 206, 138), (160, 214, 148)], (120, 420), (4, 15), (50, 120), 1.6)); g.alpha_composite(strokes(g.size, R, 150, [(100, 174, 114), (106, 179, 117)], (110, 400), (4, 13), (50, 110), 1.8)); g.alpha_composite(strokes(g.size, R, 260, [(156, 214, 146), (101, 175, 114)], (30, 120), (1, 3), (60, 130), .5))
        sand = Image.new('RGBA', g.size, (200, 211, 168, 0)); sd = ImageDraw.Draw(sand)      # the worn patch by the tree
        for cx, cy, rx, ry, c in ((255, 716, 190, 24, (192, 210, 160, 190)), (225, 712, 130, 15, (214, 214, 180, 200)), (330, 728, 90, 9, (221, 216, 186, 170)), (150, 726, 60, 7, (205, 212, 172, 170))): sd.ellipse([(cx - rx) * K, (cy - ry) * K, (cx + rx) * K, (cy + ry) * K], fill=c)
        g.alpha_composite(sand.filter(ImageFilter.GaussianBlur(5 * K))); gd = ImageDraw.Draw(g)
        for _ in range(620):      # the little marks in the painted grass
            x, y = R.uniform(0, W), R.uniform(240, 880); s = .55 + .6 * y / 900; c = R.choice([(98, 171, 112), (98, 171, 112), (158, 214, 148)])
            for k in range(R.randint(2, 5)): u = x + k * 4 * s; gd.line([(u * K, y * K), ((u + R.uniform(-1, 1.6)) * K, (y - R.uniform(2.5, 5.5) * s) * K)], fill=c + (230,), width=round(1.5 * s * K))
        m = Image.new('L', g.size, 0); ImageDraw.Draw(m).polygon([(x * K, (hz(x) + R.uniform(-1.3, .8)) * K) for x in range(0, W + 6, 4)] + [(W * K, H * K), (0, H * K)], fill=255); bg.paste(g, (0, 0), m.filter(ImageFilter.GaussianBlur(.5 * K)))
        x = 10
        while x < W:      # the fence at the back
            if not 455 < x < 560: s = R.choice(('Mid_Fence01', 'Mid_Fence03', 'Mid_Fence01', 'Mid_Fence04')); im = sp(s, 104 if s == 'Mid_Fence01' else 50); put(bg, im, x, hz(x + 40) + 13); x += im.width / K + R.choice((2, 4, 40, 90))
            else: x += 20
        tx0, ty0, tx1, ty1 = LAYOUT['pieces']['FruitTree']['box']; tree = Image.open(os.path.join(HS, 'pieces', 'FruitTree.png')).convert('RGBA'); tw, th = (tx1 - tx0) * .8, (ty1 - ty0) * .8; tree = tree.resize((round(tw * K), round(th * K)), Image.LANCZOS); tl = 240 - tw / 2
        s = Image.new('L', bg.size, 0); ImageDraw.Draw(s).ellipse([50 * K, 676 * K, 450 * K, 738 * K], fill=105); bg.paste((50, 112, 86, 255), (0, 0), s.filter(ImageFilter.GaussianBlur(12 * K)))
        put(bg, tree, tl, 710)
        for s, w, x, y, f in (('Mid_Bush02', 96, -26, 640, 0), ('Front_Flower02', 38, 116, 812, 0), ('Front_Bush05', 40, 12, 800, 0), ('Front_Grass01', 26, 236, 752, 0), ('Front_Grass01', 26, 452, 800, 0), ('Mid_Gras03', 38, 60, 322, 0), ('Mid_Gras03', 36, 446, 372, 1)): put(bg, sp(s, w, f), x, y)
        e = lambda x: 888 - 15 * smooth((x - 420) / 160) + 2.4 * math.sin(x / 118 + 2) + 1.4 * math.sin(x / 45); pts = [(x, e(x)) for x in range(-10, W + 10, 5)]      # the front edge of the island
        c, m = face(bg.size, pts, lambda x: 90, R); bg.paste(c, (0, 0), m); lip(ImageDraw.Draw(bg), pts, R, big=.85)
        bg.convert('RGB').save(out, quality=88, optimize=True)
    return url(n)


def piece(n):
    out = 'land_' + n + '.png'; f = os.path.join(SPRITES, out)
    if not os.path.exists(f): im = Image.open(os.path.join(HERE, 'land', n + '.png')).convert('RGBA'); im.crop(im.getbbox()).save(f)
    return url(out)
