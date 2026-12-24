"""Grass ledges in the style of the game's own home (colours measured from its art), drawn as vectors so they stay sharp. ledge(): one strip of land. cliff(): the rock behind the terraces. backdrop(): the tree, with open sky on the right."""
import math, os, random
from urllib.parse import quote
DAY = dict(top='#76b374', far='#84bd7d', tuft='#5fa574', moss='#437c66', moss2='#3a6d60', rock='#5d6173', lit='#69707f', dim='#51566a', line='#464a5c', fl=['#ef9a7d', '#f3d9a0', '#f6f2e6'], bush='#4f8a6c', bush2='#5f9d74', wood='#8a6654', wood2='#6d4f45')
NIGHT = dict(top='#3f6b74', far='#48767b', tuft='#335c6b', moss='#28475a', moss2='#223d51', rock='#33385a', lit='#3d4468', dim='#2b2f4e', line='#22253f', fl=['#a5788c', '#a89d92', '#a9adc0'], bush='#2c5260', bush2='#365f6b', wood='#5a4657', wood2='#453648')
P = lambda pts: 'M' + 'L'.join(f'{x:.1f} {y:.1f}' for x, y in pts)
uri = lambda s: 'url("data:image/svg+xml,' + quote(s, safe=" =:/;,'()#").replace('#', '%23') + '")'


def ledge(w, th, seed=1, rock=0, right=True, deco=True):
    """Grass from y 14 (far edge) to about 52 (front), then moss with drips, then rock down to `rock` for a floating island."""
    c = NIGHT if th else DAY; R = random.Random(seed); H = max(118, rock + 6); end = w - 4 if right else w + 40; q = [R.uniform(0, 6.3) for _ in range(4)]
    cap = lambda x: min(1, max(0, (x - 4) / 46), max(0, (end - x) / 46) if right else 1) ** .5
    back = lambda x: 33 - 17 * cap(x) + 2 * math.sin(x / 70 + q[0]); front = lambda x: 33 + (17 + 3.2 * math.sin(x / 88 + q[1]) + 2 * math.sin(x / 37 + q[2])) * cap(x)
    xs = [4 + i * 6 for i in range(int((end - 4) / 6) + 1)]; o = []
    if rock:      # the underside: a few points, deepest off the middle
        n = max(4, round(w / 75)); low = [(4 + (end - 4) * i / n, 40 + (rock - 40) * (math.sin(math.pi * (i / n) ** .85) ** .55) * R.uniform(.78, 1)) for i in range(1, n)]
        o.append(f'<path d="{P([(6, 40)] + [(20, 62)] + low + [(end - 16, 62), (end - 2, 40)])}Z" fill="{c["rock"]}" stroke="{c["line"]}" stroke-width="1.6" stroke-linejoin="round"/>')
        for i in range(0, len(low) - 1, 2):
            (x1, y1), (x2, y2) = low[i], low[i + 1]; o.append(f'<path d="{P([(x1, y1 - 1.5), (x1 + 16, 50), (x1 + 46, 50), (x2 - 8, y2 - 5)])}Z" fill="{c["lit" if i % 4 else "dim"]}" opacity=".75"/>')
    drip, x = [(end - 3, 40)], end - 8       # moss, right to left
    while x > 14:
        d = R.choice((0, 0, 4, 8, 17)) * (1 if rock == 0 or w > 200 else .6); b = min(front(x) + 25 + R.uniform(-3, 4), (rock or 400) - 14); drip += [(x, b), (x - 2.5, b + d), (x - 6, b + d + 2 if d else b), (x - 8, b + 1)]; x -= R.uniform(13, 27)
    o.append(f'<path d="{P([(5, 34)] + [(x, front(x)) for x in xs] + drip + [(12, 56)])}Z" fill="{c["moss"]}" stroke="{c["moss2"]}" stroke-width="1.2" stroke-linejoin="round"/>')
    x = 50
    while x < end - 80: s = R.uniform(24, 60); o.append(f'<path d="{P([(x, front(x) + 2), (x + s, front(x + s) + 2), (x + s - 5, front(x) + 21), (x + 4, front(x) + 22)])}Z" fill="{c["moss2"]}" opacity=".5"/>'); x += R.uniform(120, 230)
    tuft, x = [], end - 2
    while x > 5: tuft += [(x, front(x) - 1), (x - 2.6, front(x) + R.uniform(3, 6.5))]; x -= 5.2
    o.append(f'<path d="{P([(x, back(x)) for x in xs] + tuft + [(4, 33)])}Z" fill="{c["tuft"]}"/>')
    o.append(f'<path d="{P([(x, back(x)) for x in xs] + [(x, front(x) - 6 * cap(x) + R.uniform(-.8, .8)) for x in xs[::-1]])}Z" fill="{c["top"]}"/>')
    o.append(f'<path d="{P([(x, back(x)) for x in xs] + [(x, back(x) + 7 * cap(x)) for x in xs[::-1]])}Z" fill="{c["far"]}"/>')
    for _ in range(int(w / 46)):
        x = R.uniform(40, min(end, w) - 30); y = R.uniform(back(x) + 9, front(x) - 9); o.append(f'<path d="M{x:.0f} {y:.0f}l2-4 1.500 4 2-4.500 1.500 4.500 2-3.500 1.500 3.500z" fill="{c["tuft"]}"/>')
        if deco and R.random() < .28: o.append(f'<circle cx="{x + 14:.0f}" cy="{y:.0f}" r="2.3" fill="{R.choice(c["fl"])}"/><circle cx="{x + 19:.0f}" cy="{y + 2:.0f}" r="1.9" fill="{R.choice(c["fl"])}"/>')
    return f"<svg xmlns='http://www.w3.org/2000/svg' width='{w}' height='{H}' viewBox='0 0 {w} {H}'>" + ''.join(o).replace('"', "'") + '</svg>'


def cliff(w, h, th, seed=5):
    """Rock with a broken left edge and long, quiet cracks, like the wall under the house."""
    c = NIGHT if th else DAY; R = random.Random(seed); L, y = [], 0
    while y < h: L.append((R.uniform(4, 15), y)); y += R.uniform(34, 78)
    o = [f'<path d="{P(L + [(6, h), (w, h), (w, 0)])}Z" fill="{c["rock"]}" stroke="{c["line"]}" stroke-width="2"/>']
    for _ in range(int(w * h / 26000)):
        x, y, a, b = R.uniform(30, w), R.uniform(-20, h - 60), R.uniform(16, 52), R.uniform(90, 230); o.append(f'<path d="{P([(x, y), (x + a, y + 10), (x + a * .7, y + b), (x + a * .2, y + b * .8)])}Z" fill="{c[R.choice(("lit", "dim", "dim"))]}" opacity=".5"/>')
    return f"<svg xmlns='http://www.w3.org/2000/svg' width='{w}' height='{h}' viewBox='0 0 {w} {h}'>" + ''.join(o).replace('"', "'") + '</svg>'


def sign(th):
    c = NIGHT if th else DAY
    return f"<svg xmlns='http://www.w3.org/2000/svg' width='52' height='78' viewBox='0 0 52 78'><path d='M22 30h8v46h-8z' fill='{c['wood2']}'/><rect x='3' y='4' width='46' height='42' rx='6' fill='{c['wood']}' stroke='{c['wood2']}' stroke-width='2.500'/><path d='M8 13h11M31 40h13M9 38h7' stroke='{c['wood2']}' stroke-width='1.600' stroke-linecap='round'/></svg>"


def fence(th):
    c = NIGHT if th else DAY; post = lambda x: f"<path d='M{x} 12l5-6 5 6v36h-10z' fill='{c['wood']}' stroke='{c['wood2']}' stroke-width='1.500'/>"
    return f"<svg xmlns='http://www.w3.org/2000/svg' width='34' height='50' viewBox='0 0 34 50'><path d='M1 20h32v7H1zM1 33h32v6H1z' fill='{c['wood']}' stroke='{c['wood2']}' stroke-width='1.300'/>{post(3)}{post(21)}</svg>"


def backdrop(th, cut):
    """The tree picture of the Pets page without the house: right of x=cut it is open sky with a few of the home's own clouds."""
    from PIL import Image, ImageChops, ImageDraw, ImageFilter
    from p_tree import HS, SKY_DAY, SKY_NIGHT, SPRITES, url
    from p_pets2 import backdrop2
    n = f'pets_meadow_{cut}_{"night" if th else "day"}.jpg'; out = os.path.join(SPRITES, n)
    if not os.path.exists(out):
        backdrop2(bool(th)); im = Image.open(os.path.join(SPRITES, f'pets_calm2_{"night" if th else "day"}.jpg')).convert('RGBA'); w, h = im.size; W = 2600; bg = Image.new('RGBA', (W, h)); d = ImageDraw.Draw(bg); a, b = SKY_NIGHT if th else SKY_DAY
        for y in range(h): t = min(1, y / (h * .8)); d.line([(0, y), (W, y)], fill=tuple(int(p + (q - p) * t) for p, q in zip(a, b)) + (255,))
        pan = Image.open(os.path.join(HS, 'panorama' + ('_night' if th else '') + '_bare.png')).convert('RGBA'); k = 6046 / 1500
        for box, x, y, s in (((410, 10, 800, 170), 620, 178, .36), ((830, 185, 1170, 262), 1090, 190, .36), ((220, 180, 520, 300), 1560, 220, .4), ((410, 10, 800, 170), 2000, 180, .4)):
            p = pan.crop([round(v * k) for v in box]); p = p.resize((round(p.width * s), round(p.height * s)), Image.LANCZOS); p.putalpha(p.getchannel('A').point(lambda v: int(v * .75))); bg.alpha_composite(p, (x, y))
        R = random.Random(3); m = Image.new('L', (w * 2, h * 2), 0); pts, y = [], 0
        while y < h * 2: pts.append((2 * cut + R.uniform(-16, 16) - max(0, y - 1500) * .05, y)); y += R.uniform(50, 120)
        pts.append((pts[-1][0], h * 2)); ImageDraw.Draw(m).polygon([(0, 0)] + pts + [(0, h * 2)], fill=255); m = m.resize((w, h), Image.LANCZOS)      # above the ground the two skies are the same, so only the land shows the cut
        g = 655; soft = Image.new('L', (w, g)); ImageDraw.Draw(soft)      # above the ground the picture fades into the open sky; the land keeps its edge
        for x in range(w): ImageDraw.Draw(soft).line([(x, 0), (x, g)], fill=max(0, min(255, int(255 * (cut - 4 - x) / 70))))
        r_, g_, _ = im.convert('RGB').crop((0, 0, w, g)).split(); keep = ImageChops.multiply(r_.point(lambda v: 255 if v > 103 else 0), ImageChops.subtract(r_, g_).point(lambda v: 255 if v > 21 else 0))      # the blossom stays whole
        ImageDraw.Draw(keep).rectangle([474, 0, w, g], fill=0); ImageDraw.Draw(keep).rectangle([0, 588, w, g], fill=0)
        keep = keep.filter(ImageFilter.MedianFilter(5)).filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(1)); m.paste(ImageChops.lighter(soft, keep), (0, 0)); bg.paste(im, (0, 0), m); bg.convert('RGB').save(out, quality=88, optimize=True)
    return url(n)
