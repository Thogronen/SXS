"""Your main weapon and off-hand: in your hands in the profile, and on the rack behind the Storage Chest at home. python weapons_home.py (before rig_export.py)
-> sprites/rg_wp.webp + weapons.json (one picture each, with its corners on the bone that holds it), sprites/wr_rack.webp + rack.json (what hangs on the rack, per class, behind the chest)
Looks: the appearance each piece of gear on the board brings along (TbEquipInfo.AppendAppearanceItemId), the Lavaborn set.
Numbers from the game's own prefabs (homeweapon_*, playerpart_integrated_*): weapon rig at half size, turned a quarter, 253 units up the bone; at home once more at .4; rack slots PSlot (.324, -.5), SSlot (-.282, .278)."""
import json, math, pickle, os
import numpy as np
from PIL import Image
import charlib, spine
S = 1440 / 4300; PY0 = round(2720 - 505 / S); HS = '../../data/icons/home_scene'
# name: rig, skin, clip in hand, clip on the rack, held at, turn on the bone, shift along the bone
W = {'sword': ('pweapon', 'pWeapon_100_G_006', '100/100_loop', '100/100_loop', 'main', 90, 253), 'staff': ('pweapon', 'pWeapon_200_G_006', '200/200_loop', '200/200_loop', 'main', 90, 253),
     'shield': ('sweapon', 'sWeapon_11_006', '100_11_loop_A', '100_11_loop_home', 'shield', -60, 0), 'fist': ('sweapon', 'sWeapon_12_006', '100_12_loop_A', '100_12_loop_A', 'fist', 180, 0),
     'book': ('sweapon', 'sWeapon_22_006', '200_22_loop_A', '200_22_loop_home', 'orb', 0, 0), 'orb': ('sweapon', 'sWeapon_21_006', '200_21_loop_A', '200_21_loop_home', 'orb', 0, 0)}
CLASS = {'Shushi': ('staff', 'book'), 'Xianzhe': ('staff', 'orb'), 'Huwei': ('sword', 'shield'), 'Doushi': ('sword', 'fist'), 'Fashi': ('staff',), 'Zhanshi': ('sword',)}
PRE = dict(pweapon='primaryWeapon', sweapon='secondaryWeapon'); X = charlib.Textures(); X.index('male'); D = {b: pickle.load(open(f'out/{b}.pkl', 'rb')) for b in PRE}; R = {b: spine.atlas(charlib.texts(b + '.bundle')[PRE[b] + '.atlas'].decode('utf-8-sig')) for b in PRE}


def picture(b, skin, clip, z):
    """(picture, left, top) in weapon units, cut to what is drawn"""
    d = D[b]; a = d['anims'][clip]; g = spine.geometry(d, [s for s in d['skins'] if s['name'] in ('default', skin)], a, 0, spine.pose(d, a, 0)); P = np.concatenate([x[2] for x in g]); lo, hi = np.floor(P.min(0)) - 6, np.ceil(P.max(0)) + 6
    im = spine.draw(g, R[b], X, (*lo, *hi), z); x0, y0, x1, y1 = im.getbbox(); return im.crop((x0, y0, x1, y1)), lo[0] + x0 / z, hi[1] - y0 / z


def hands():
    Z = 1.23; pics = {k: picture(b, s, c, Z) for k, (b, s, c, *_) in W.items()}; w = sum(p[0].width + 6 for p in pics.values()); h = max(p[0].height for p in pics.values()) + 6; sh = Image.new('RGBA', (w, h)); x = 3; J = {}
    for k, (im, l, t) in pics.items():
        sh.paste(im, (x, 3)); r, b = l + im.width / Z, t - im.height / Z; turn, off = W[k][5:]; c, s = math.cos(math.radians(turn)) * .5, math.sin(math.radians(turn)) * .5
        J[k] = dict(on=W[k][4], v=[round(q, 2) for px, py in ((l, t), (r, t), (r, b), (l, b)) for q in (c * px - s * py + off, s * px + c * py)], uv=[round(q, 5) for px, py in ((x, 3), (x + im.width, 3), (x + im.width, 3 + im.height), (x, 3 + im.height)) for q in (px / w, py / h)]); x += im.width + 6
    sh.save('sprites/rg_wp.webp', quality=86, alpha_quality=92, method=6); json.dump(J, open('weapons.json', 'w')); print('hands', sh.size, os.path.getsize('sprites/rg_wp.webp') // 1024, 'KB')


def rack():
    """The part of the home picture around the rack, per class: the weapons with the chest cut out of them."""
    q = 4; bx, by, bw, bh = 3350, 2540, 180, 210; k = S * q      # home picture pixels; q: sharper than the screen
    chest = Image.open('out/chest.png').convert('RGBA'); hole = Image.new('L', (bw, bh)); hole.paste(chest.getchannel('A'), (3361 - bx, 2631 - by)); hole = hole.resize((round(bw * k), round(bh * k)), Image.LANCZOS)
    cx, cy = 3373 + 72 + 3.2, 2596 + 48.5; sh = Image.new('RGBA', (hole.width * 6, hole.height))
    for i, ws in enumerate(CLASS.values()):
        cell = Image.new('RGBA', hole.size)
        for n in ws:
            b, s, _, c, *_ = W[n]; m = b == 'pweapon'; z = .2 * k; im, l, t = picture(b, s, c, 1)      # .4 x .5 x .01 world a unit, 100 home pixels a world unit
            sx, sy = (cx + 32.4, cy + 50) if m else (cx - 28.2, cy - 27.8)
            if n == 'sword': sy -= 101.2; im = im.rotate(180); l, t = -(l + im.width), -(t - im.height)
            elif n == 'staff': sy -= 175 - 101.2
            elif n == 'fist': im = im.rotate(180); l, t = -(l + im.width), -(t - im.height)
            im = im.resize((round(im.width * z), round(im.height * z)), Image.LANCZOS); at = ((sx - bx) * k + l * z, (sy - by) * k - t * z); cell.alpha_composite(im, (max(0, round(at[0])), max(0, round(at[1])))); print(list(CLASS)[i], n, [round(v, 1) for v in at], im.size, cell.size)
        a = np.asarray(cell).copy(); a[..., 3] = (a[..., 3] * (1 - np.asarray(hole, np.float32) / 255)).astype(np.uint8); sh.paste(Image.fromarray(a), (i * hole.width, 0))
    sh.save('sprites/wr_rack.webp', quality=90, alpha_quality=95, method=6); json.dump([round(v, 2) for v in (bx * S, (by - PY0) * S, bw * S, bh * S)], open('rack.json', 'w')); print('rack', sh.size, json.load(open('rack.json')))


def chest():
    import sys, csv; a = sys.argv; sys.argv = a[:1]; sys.path.insert(0, '..'); import extract_home_scene as H
    env = H.load('defaultpackage_assets_prefabs_home_dynamic_furniture_storagebox.bundle'); L = H.layers(env, H.prefab_root(env, 'StorageBox'), H.Tree(env), (0, 0), 'StorageBox')
    next(l for l in L if l['sprite'] == 'treasureBox')['im'].resize((113, 76), Image.LANCZOS).save('out/chest.png')


if __name__ == '__main__':
    if not os.path.exists('out/chest.png'): chest()
    hands(); rack()
