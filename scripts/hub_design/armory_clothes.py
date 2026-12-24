"""Trial (24 Dec): turn the armor pictures into real clothes for the game's character, following how the game's own outfits are drawn: slim torso, coat to the thigh, arms and trousers in the set's own dark colour,
narrow boots over the shin, circlet in the hair without its back half, one thick outline round everything. python armory_clothes.py <out.jpg>"""
import sys, numpy as np
from PIL import Image, ImageFilter
import armory_dress as A, chardraw as C, spine, home_life as HL
Z = 2; BOX = (-150, -26, 150, 424); INK = (22, 19, 26)
# family: sleeve colour, trouser colour, armor (collar x, y, width, height above the belt, belt line y, height below), circlet (x, y, size)
K = {132: dict(hand=112, arm=(86, 74, 132), leg=(66, 56, 104), a=(124, 46, .52, .56, 122, .60), h=(130, 150, .58), b=(.40, .40)),
     134: dict(arm=(92, 66, 92), leg=(72, 50, 72), a=(120, 50, .50, .56, 128, .62), h=(118, 150, .56), b=(.40, .40))}


def body(names, keep, tint=None):
    L = HL.load(); D = L['D']; a = D['anims']['map/idle_01']; g = [x for x in spine.geometry(D, C.skins(D, names), a, 0, spine.pose(D, a, 0)) if keep(x[0]) and 'shadow' not in x[0] and 'buff' not in x[0]]
    im = spine.draw(g, L['R'], L['X'], (-BOX[2], BOX[1], -BOX[0], BOX[3]), Z).transpose(Image.FLIP_LEFT_RIGHT)
    if tint is None: return im
    q = np.asarray(im).astype(np.float32); l = (q[..., :3] @ [.3, .59, .11]) / 255; hi = np.percentile(l[q[..., 3] > 200], 85); t = np.clip((l - .1) / .08, 0, 1)[..., None]; v = (.78 + .34 * np.clip(l / hi, 0, 1.1))[..., None]
    q[..., :3] = np.array(INK) * (1 - t) + np.array(tint) * v * t; return Image.fromarray(q.clip(0, 255).astype(np.uint8))


def outline(im, w=4.4):
    """the game's thick dark line round a piece"""
    a = im.getchannel('A').point(lambda v: 255 if v > 90 else 0); r = int(w) // 2 * 2 + 1; b = a.filter(ImageFilter.MaxFilter(r)).filter(ImageFilter.GaussianBlur(1.1)); o = Image.new('RGBA', im.size, INK + (0,)); o.putalpha(b); o.alpha_composite(im); return o


def warp(pic, X, Y, size):
    """X, Y: for every picture point on the canvas, where it comes from"""
    a = np.asarray(pic).astype(np.float32); a[..., :3] *= a[..., 3:] / 255; h, w = a.shape[:2]; x = np.clip(X, 0, w - 1.01); y = np.clip(Y, 0, h - 1.01); i, j = x.astype(int), y.astype(int); u, v = (x - i)[..., None], (y - j)[..., None]
    o = (a[j, i] * (1 - u) + a[j, i + 1] * u) * (1 - v) + (a[j + 1, i] * (1 - u) + a[j + 1, i + 1] * u) * v; o[(X < 0) | (Y < 0) | (X > w - 1) | (Y > h - 1)] = 0; o[..., :3] /= np.maximum(o[..., 3:], 1) / 255; return Image.fromarray(o.clip(0, 255).astype(np.uint8), 'RGBA')


def figure(f, names=None, staff=None, book=None):
    k = K[f]; names = names or C.look('male'); W, H = (BOX[2] - BOX[0]) * Z, (BOX[3] - BOX[1]) * Z; im = Image.new('RGBA', (W, H)); yy, xx = np.mgrid[0:H, 0:W]; bx, by = xx / Z + BOX[0], BOX[3] - yy / Z
    isH = lambda s: 'shouL3' in s or 'shouR3' in s or s in ('body_shouL2', 'body_shouR2'); arm = lambda sd: (lambda s: f'_shou{sd}' in s); head = lambda s: any(q in s for q in ('_tou', 'hair', 'ethnicity', 'headOrn', 'face'))
    if staff: q, l, t = A.held(staff); X, Y = (-58 - BOX[0]) * Z, (BOX[3] + 14) * Z; z = .4 / 1.6 * Z; p = q.resize((round(q.width * z), round(q.height * z)), Image.LANCZOS); im.alpha_composite(p, (round(X + l * 1.6 * z), Y - p.height))
    im.alpha_composite(body(names, arm('L'))); legs = (body(names, lambda s: '_tuiL' in s or '_tuiR' in s or s.endswith(('_shenti1', '_shenti2')), k['leg'])); q = np.asarray(legs).copy(); q[..., 3] = q[..., 3] * np.clip((by - 40) / 2, 0, 1); im.alpha_composite(Image.fromarray(q))
    # boots: shaft on the shin, shoe squeezed
    from PIL import ImageDraw
    m = Image.new('L', (1024, 1024)); ImageDraw.Draw(m).polygon([(x * 4, y * 4) for x, y in A.BOOT[f]], fill=255); m = np.asarray(m.resize((256, 256), Image.LANCZOS), np.float32) / 255; b = A.icon(23000 + f); b.putalpha(Image.fromarray((np.asarray(b.getchannel('A'), np.float32) * m).astype(np.uint8)))
    for cx, top in ((52, 64), (-25, 64)):
        dy = top - by; sx = np.where(dy < 34, .36, .36 - .10 * np.clip((dy - 34) / 26, 0, 1)); im.alpha_composite(outline(warp(b, 160 + (bx - cx + dy * .05) / sx, 48 + dy / .385, None), 3))
    # near arm under the coat, coat in two halves: chest slim, skirt longer
    im.alpha_composite(body(names, arm('R')))
    cx, cy, sw, up, belt, dn = k['a']; dy = 206 - by; hb = (belt - cy) * up; Y = np.where(dy < hb, cy + dy / up, belt + (dy - hb) / dn); im.alpha_composite(outline(warp(A.icon(22500 + f), cx + (bx - 2 + dy * .02) / sw, Y, None), 4))
    q = np.asarray(body(names, lambda s: s.startswith('body_shouR2') or 'shouR3' in s)).copy(); q[..., 3] = q[..., 3] * np.clip((k.get('hand', 126) - by) / 2, 0, 1); im.alpha_composite(Image.fromarray(q))
    im.alpha_composite(body(names, head))
    hx, hy, hs = k['h']; ic = A.icon(22000 + f); line = np.full((1, 256), 128.) + (np.arange(256) - 128) * -.16; fr = 1 - A.behind(ic, line); ic.putalpha(Image.fromarray((np.asarray(ic.getchannel('A'), np.float32) * fr).astype(np.uint8)))
    bow = ((bx - 6) / 60) ** 2 * 7; im.alpha_composite(outline(warp(ic, hx + (bx + 6) / hs, hy - (by - 268 - bow) / hs, None), 3))
    if book: q, l, t = A.held(book); z = .27 / 1.6 * Z; p = q.resize((round(q.width * z), round(q.height * z)), Image.LANCZOS).rotate(-6, Image.BICUBIC, True); im.alpha_composite(p, (round((72 - BOX[0]) * Z - p.width / 2), round((BOX[3] - 104) * Z - p.height / 2)))
    return im


if __name__ == '__main__':
    L = [C.frame(*(HL.load()[q] for q in 'DRX'), [x for x in C.look('male') if not x.startswith('body')] + ['body_0_M_042'], 'map/idle_01', 0, BOX, Z).transpose(Image.FLIP_LEFT_RIGHT), figure(132, staff=20637, book=24532), figure(134, staff=20634, book=24534)]
    w, h = L[0].size; S = Image.new('RGBA', (w * 3, h), (118, 124, 132, 255))
    for i, m in enumerate(L): S.alpha_composite(m, (i * w, 0))
    S.convert('RGB').save(sys.argv[1], quality=93); L[1].save('sprites/arm_you_132.webp', quality=90, alpha_quality=94, method=6)
