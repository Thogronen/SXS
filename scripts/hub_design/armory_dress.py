"""Armor worn on a body (Gear page). The game has no worn version of helmets, armor and boots, only their item pictures, so those are fitted here onto the game's own character rig.
A mannequin is the same rig without face and hair, in linen. Staffs, swords and off-hands are the game's own held looks (TbEquipInfo.AppendAppearanceItemId).
figure(pieces, who) -> picture; feet stand at AT (share of width / height). python armory_dress.py = test sheet in out/."""
import released
import os, sys, csv, json, sqlite3
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import chardraw as C, spine, home_life as HL
Z = 2.0; STAFF = .41; BOX = (-190, -26, 190, 404); HERE = os.path.dirname(os.path.abspath(__file__)); SXS = os.path.dirname(os.path.dirname(HERE))
AT = (.5, 1 - 26 / 430)
# the front boot of each pair, cut out by hand along its outline (picture of 256)
BOOT = {131: [(130,44),(250,40),(250,230),(60,230),(64,200),(72,184),(94,168),(118,148),(118,135),(112,122),(112,106),(120,96),(126,80),(122,66)],
        132: [(125,42),(240,40),(250,230),(60,230),(62,196),(72,182),(95,168),(116,152),(120,140),(119,115),(112,95),(109,70),(118,66),(118,54)],
        133: [(125,46),(250,40),(250,230),(56,230),(58,194),(74,182),(95,162),(112,146),(120,128),(122,112),(111,92),(112,80),(120,84),(119,60)],
        134: [(130,44),(250,40),(250,230),(60,230),(64,196),(84,178),(102,164),(116,148),(127,140),(130,118),(124,102),(119,88),(121,62)],
        135: [(124,38),(250,40),(250,230),(60,230),(64,210),(72,180),(88,162),(112,146),(118,138),(124,112),(118,100),(110,88),(120,76),(118,56)],
        137: [(126,44),(250,40),(250,230),(60,230),(63,190),(74,176),(96,158),(110,142),(120,130),(122,116),(114,102),(112,70),(116,56)]}
# armor: where the collar sits in the picture, and how big it is worn; helmet: centre of the ring, size, and whether it is a cap
ARMOR = {131: (120, 84, .60), 132: (124, 90, .60), 133: (122, 84, .62), 134: (118, 90, .60), 135: (128, 84, .62), 137: (112, 86, .60)}
HELM = {131: (128, 130, .74), 132: (130, 128, .78), 133: (128, 130, .76), 134: (126, 128, .76), 135: (134, 128, .74), 137: (128, 118, .82, 'cap')}
_w = {}


def icon(i): return Image.open(os.path.join(SXS, 'data', 'icons', 'equipment', f'{i}.png')).convert('RGBA')
def px(x, y): return (x - BOX[0]) * Z, (BOX[3] - y) * Z


def put(im, pic, cx, cy, s, x, y, rot=0, mask=None, flat=1):
    """the point (cx, cy) of a picture on the point (x, y) of the body, s = body units a pixel"""
    if mask is not None: pic = pic.copy(); pic.putalpha(Image.fromarray((np.asarray(pic.getchannel('A'), np.float32) * mask).astype(np.uint8)))
    k = s * Z; X, Y = px(x, y); a = np.radians(rot); c, q = np.cos(a) / k, np.sin(a) / k
    im.alpha_composite(pic.transform(im.size, Image.AFFINE, (c, -q, cx - c * X + q * Y, q / flat, c / flat, cy - (q * X + c * Y) / flat), Image.BICUBIC))


def behind(pic, line):
    """a ring round the head: what lies above its hole goes behind the head, the front with its whole ornament goes over it"""
    a = np.asarray(pic.getchannel('A')) > 60; o = np.zeros((256, 256), np.float32); y = np.arange(256)
    for x in range(256):
        c = np.flatnonzero(a[:, x])
        if not len(c): continue
        d = np.diff(c); k = int(d.argmax()) if len(d) else 0; cut = c[k] + d[k] / 2 if len(d) and d[k] > 14 else line[0, x]; o[:, x] = np.clip((cut - y) / 2 + .5, 0, 1)
    return o


def held(i):
    """the held look of a weapon, tip up"""
    if i in _w: return _w[i]
    import weapons_home as W
    con = sqlite3.connect('file:' + released.path('data/sxs_public.db') + '?mode=ro', uri=True); a = str(con.execute('select AppendAppearanceItemId from TbEquipInfo where ClassId=?', (i,)).fetchone()[0])
    s = next(r['skin'].split('/')[0] for r in csv.DictReader(open(released.path(released.path('data/cosmetics.csv')), encoding='utf-8-sig')) if r['item_id'] == a); main = s.startswith('p')
    kind = s.split('_')[1]; clip = ('100/100_loop' if kind == '100' else '200/200_loop') if main else {'11': '100_11_loop_A', '12': '100_12_loop_A', '21': '200_21_loop_A', '22': '200_22_loop_A'}[kind]
    _w[i] = W.picture('pweapon' if main else 'sweapon', s, clip, 1.6); return _w[i]


def body(names, keep, linen):
    L = HL.load(); D = L['D']; a = D['anims']['100-idle_01']; w = spine.pose(D, a, 0); g = [x for x in spine.geometry(D, C.skins(D, names), a, 0, w) if keep(x[0]) and 'shadow' not in x[0] and 'buff' not in x[0]]
    b = (-BOX[2], BOX[1], -BOX[0], BOX[3]); im = spine.draw(g, L['R'], L['X'], b, Z).transpose(Image.FLIP_LEFT_RIGHT)
    if not linen: return im
    q = np.asarray(im).astype(np.float32); l = (q[..., :3] @ [.3, .59, .11]) / 255; t = np.clip((l - .12) / .12, 0, 1)[..., None]; v = (.62 + .38 * np.clip(l / .82, 0, 1))[..., None]
    q[..., :3] = np.array([26, 24, 26]) * (1 - t) + np.array(linen) * v * t; return Image.fromarray(q.clip(0, 255).astype(np.uint8))


def figure(p, who=None):
    """p: ids of staff, off-hand, helmet, armor, boots; who: names of a look (None = mannequin)"""
    lin = None if who else (205, 190, 164); names = who or ['faceShape_M_01', 'body_0_M_01']; im = Image.new('RGBA', (round((BOX[2] - BOX[0]) * Z), round((BOX[3] - BOX[1]) * Z))); part = lambda f: body(names, f, lin)
    head = lambda s: any(k in s for k in ('_tou', 'hair', 'ethnicity', 'headOrn', 'face')); st, off, h, ar, bo = [i % 100 + 100 for i in p]
    R = HELM[h]; hi = icon(p[2]); yy = np.mgrid[0:256, 0:256]; ring = len(R) == 3; line = R[1] + (yy[1] - R[0]) * -.16; back = behind(hi, line) if ring else None; hx, hy = 5, 278 if lin else 284
    if ring: put(im, hi, R[0], R[1], R[2], hx, hy, 0, back, .62 if lin else .7)
    # legs, boots
    im.alpha_composite(part(lambda s: '_shouL' in s and not s.endswith('A01S')))
    q, l, t = held(p[0]); put(im, q, -l * 1.6, q.height, STAFF / 1.6, -82, -8, -3); im.alpha_composite(part(lambda s: '_shouL3_A01S' in s))
    im.alpha_composite(part(lambda s: '_tuiL' in s or '_tuiR' in s or s.endswith(('_shenti1', '_shenti2'))))
    m = Image.new('L', (1024, 1024)); ImageDraw.Draw(m).polygon([(x * 4, y * 4) for x, y in BOOT[bo]], fill=255); m = np.asarray(m.resize((256, 256), Image.LANCZOS), np.float32) / 255; b = icon(p[4])
    put(im, b, 160, 48, .40, -26, 68, 0, m); put(im, b, 160, 48, .42, 62, 68, 0, m)
    # near arm, staff behind the fist, armor over the shoulders
    im.alpha_composite(part(lambda s: '_shouR' in s)); a = ARMOR[ar]; put(im, icon(p[3]), a[0], a[1], a[2] * 1.08, 1, 203)
    im.alpha_composite(part(head))
    if lin:      # the seam down the middle of a cloth head
        d = ImageDraw.Draw(im); P = [px(-1 - 27 * np.sin(np.pi * k / 24), 310 - 113 * k / 24) for k in range(25)]; d.line(P, fill=(134, 120, 100, 255), width=3, joint='curve')
        for k in range(9, 24, 2): x, y = P[k]; d.line((x - 6, y - 2, x + 6, y + 2), fill=(134, 120, 100, 255), width=3)
    if ring: put(im, hi, R[0], R[1], R[2], hx, hy, 0, 1 - back, .62 if lin else .7)
    else: put(im, hi, R[0], R[1], R[2], hx, hy + 2)
    q, l, t = held(p[1]); put(im, q, q.width / 2, q.height / 2, .28 / 1.6, 88, 122, 6)
    return im


def run(j): return figure(*j)


if __name__ == '__main__':
    from multiprocessing import Pool
    J = [([20500 + f, 24400 + f, 22000 + f, 22500 + f, 23000 + f],) for f in BOOT] + [([20637, 24537, 22132, 22632, 23135], C.look('male'))]
    with Pool(4) as p: M = p.map(run, J)
    w, h = M[0].size; S = Image.new('RGBA', (w * 4, h * 2), (112, 118, 126, 255))
    for i, m in enumerate(M): S.alpha_composite(m, (i % 4 * w, i // 4 * h))
    for f, m in zip([*BOOT, 'you'], M): m.save(f'sprites/arm_fig_{f}.webp', quality=88, alpha_quality=92, method=6)
    S.convert('RGB').resize((w * 2, h), Image.LANCZOS).save('out/armory_dress.jpg', quality=92)
