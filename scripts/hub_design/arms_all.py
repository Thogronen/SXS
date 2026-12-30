"""Every weapon and off-hand that has been released, as the game draws it: held in the hand (sprites/arms/<look>.webp) and on the rack at home (sprites/arms/r_<look>.webp). python arms_all.py -> arms.json
Which look a piece has: TbEquipInfo.AppendAppearanceItemId -> TbAppendAppearanceInfo.SkinDict -> TbSpineSkinInfo.SkinName. Sizes and turns: weapons_home.py."""
import json, math, os, sqlite3, sys
from multiprocessing import Pool
import numpy as np
from PIL import Image
import newstart, released, weapons_home as H
KIND = {'pWeapon_100': 'sword', 'pWeapon_200': 'staff', 'sWeapon_11': 'shield', 'sWeapon_12': 'fist', 'sWeapon_21': 'orb', 'sWeapon_22': 'book'}
Z = 1.23; BX, BY, BW, BH = 3350, 2540, 180, 210; K = H.S * 4; CX, CY = 3373 + 72 + 3.2, 2596 + 48.5


KEEP = None


def one(skin):
    """draws one look, held and on the rack; what is drawn already is only measured again when asked for (python arms_all.py all)"""
    global KEEP
    if KEEP is None:
        chest = Image.open('out/chest.png').convert('RGBA'); hole = Image.new('L', (BW, BH)); hole.paste(chest.getchannel('A'), (3361 - BX, 2631 - BY)); hole = hole.resize((round(BW * K), round(BH * K)), Image.LANCZOS); KEEP = 1 - np.asarray(hole, np.float32) / 255
    keep, look, size = KEEP, {}, KEEP.shape[::-1]
    n = KIND['_'.join(skin.split('_')[:2])]; b, _, clip, rack, on, turn, off = H.W[n]
    im, l, t = H.picture(b, skin, clip, Z); r, d = l + im.width / Z, t - im.height / Z; c, s = math.cos(math.radians(turn)) * .5, math.sin(math.radians(turn)) * .5
    im.save(f'sprites/arms/{skin}.webp', quality=86, alpha_quality=92, method=6); look[skin] = dict(on=on, v=[round(q, 2) for px, py in ((l, t), (r, t), (r, d), (l, d)) for q in (c * px - s * py + off, s * px + c * py)])
    im, l, t = H.picture(b, skin, rack, 1); sx, sy = (CX + 32.4, CY + 50) if b == 'pweapon' else (CX - 28.2, CY - 27.8); z = .2 * K
    if n == 'sword': sy -= 101.2
    elif n == 'staff': sy -= 175 - 101.2
    if n in ('sword', 'fist'): im = im.rotate(180); l, t = -(l + im.width), -(t - im.height)
    im = im.resize((round(im.width * z), round(im.height * z)), Image.LANCZOS); cell = Image.new('RGBA', size); cell.paste(im, (round((sx - BX) * K + l * z), round((sy - BY) * K - t * z))); a = np.asarray(cell).copy(); a[..., 3] = (a[..., 3] * keep).astype(np.uint8)
    Image.fromarray(a).save(f'sprites/arms/r_{skin}.webp', quality=88, alpha_quality=92, method=6)
    return skin, look[skin]


def main():
    os.makedirs('sprites/arms', exist_ok=True); con = sqlite3.connect('file:' + released.path('data/sxs_public.db').replace('\\', '/') + '?mode=ro', uri=True); ids = {}
    for i in sorted(newstart.gear_ids()):
        r = con.execute("select s.SkinName from TbEquipInfo e join TbAppendAppearanceInfo a on a.ClassId=e.AppendAppearanceItemId join TbSpineSkinInfo s on s.Id=json_extract(a.SkinDict,'$.Male') where e.ClassId=?", (i,)).fetchone()
        if r and 'Weapon_' in r[0]: ids[i] = r[0]
    old = json.load(open('arms.json'))['look'] if os.path.exists('arms.json') and 'all' not in sys.argv else {}; look = {k: old[k] for k in set(ids.values()) if k in old and os.path.exists(f'sprites/arms/r_{k}.webp')}; todo = sorted(set(ids.values()) - set(look))
    with Pool(4) as p: look.update(p.imap_unordered(one, todo, 4))
    json.dump(dict(id=ids, look=look), open('arms.json', 'w'), separators=(',', ':')); print(len(ids), 'pieces,', len(look), 'looks,', sum(os.path.getsize('sprites/arms/' + f) for f in os.listdir('sprites/arms')) // 1024, 'KB')


if __name__ == '__main__': main()
