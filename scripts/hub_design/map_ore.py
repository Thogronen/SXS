"""Refined Ore (node 8024) -> map_ore.json: how a game tile becomes a square on the map, the most at once per island, the icon. python map_ore.py
It has no spots at all, only areas that list refresh group 11 (facts PL043, PL055); where it is comes from the live reader."""
import released
import base64, io, json, os, sqlite3
from PIL import Image
from mapart import M, ISLES
H = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(H, '..', '..', 'data'); ro = lambda p: sqlite3.connect('file:' + os.path.join(D, p).replace('\\', '/') + '?mode=ro', uri=True)
MAPS = json.load(open(os.path.join(H, 'out', 'mapref', 'MAPS.json'), encoding='utf-8')); W = json.load(open(os.path.join(H, 'map_data.json'), encoding='utf-8')); sxs = sqlite3.connect('file:' + released.path('data/sxs.db') + '?mode=ro', uri=True)


def ore(i, m):
    I = W['isl'][i]; assert I['id'] == m; mp = MAPS[str(m)]; y0 = mp['gh'] - mp['y0'] - mp['h']
    ref = [a for a, g in sxs.execute('select Area,RefreshGroups from TbMapAreaInfo where ClassId=?', (m,)) if 11 in json.loads(g or '[]')]
    top = sxs.execute('select RefreshMaxLimit from TbMapEntityGroupSequentialRefreshInfo where MapClassId=? and GroupId=11', (m,)).fetchone()
    print(I['n'], 'refined areas', len(ref), 'at most', top)
    return dict(at=[.5 - mp['x0'] + M, mp['gh'] - .5 - y0 + M], ref=[int(a) for a in ref if str(a) in I['areas']], top=top[0] if top else 0)


def icon(i):
    im = Image.open(os.path.join(D, 'icons', 'items', f'{i}.png')).convert('RGBA'); im.thumbnail((80, 80), Image.LANCZOS); b = io.BytesIO(); im.save(b, 'WEBP', quality=88); return 'data:image/webp;base64,' + base64.b64encode(b.getvalue()).decode()


json.dump(dict(im=icon(41301), isl=[ore(i, m) for i, m in enumerate(ISLES)]), open(os.path.join(H, 'map_ore.json'), 'w'), separators=(',', ':'))
