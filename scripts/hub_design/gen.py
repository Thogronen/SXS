"""Build all hub design boards.
python scripts\\hub_design\\gen.py            -> preview copies in out/project (local sprite paths)
python scripts\\hub_design\\gen.py --canvas   -> canvas copies in out_canvas/project (/_blob urls from blobs.json)
"""
import hashlib, json, os, re, sys, importlib
import core
from core import board

CANVAS = '--canvas' in sys.argv
core.MODE['canvas'] = CANVAS
OUT = os.path.join(core.ROOT, 'out_canvas' if CANVAS else 'out', 'project')
os.makedirs(OUT, exist_ok=True)

import ds, pages, links

# dropped designs: no longer built; their old boards are in old_2026-12-24
RETIRED = set('''Home_Airship Home_AirshipCards Home_Headers Home_Landing Home_One Home_Path Home_Scene Home_Screen Home_ScreenHouse Home_SideBySide Pets_Hill Pets_Meadow_A Pets_Meadow_B Pets_Tiers Profile_Overview Relics_Cards Relics_CaseA Relics_CaseB Relics_Case_Sets Relics_Case_Tickets Relics_Phone Relics_Sets Relics_Shelf Relics_Tiers Shell Shell_M Skills_Shrine Wardrobe_B Wardrobe_C Wardrobe_Profile'''.split())
L, D = '', 'dk'
# rows: (row title, [(file, board title, fn, theme, w, h)])
def rows():
    R = []
    R.append(('Design system', [
        ('DS_Foundations_L.dc.html', 'Design system: the basics · day', lambda: ds.foundations(L), 1440, 900),
        ('DS_Foundations_D.dc.html', 'Design system: the basics · night', lambda: ds.foundations(D), 1440, 900),
        ('DS_Components_L.dc.html', 'Design system: the parts · day', lambda: ds.components(L), 1440, 1210),
        ('DS_Components_D.dc.html', 'Design system: the parts · night', lambda: ds.components(D), 1440, 1210)]))
    for title, items in pages.ROWS:
        items = [i for i in items if i[0][:-10] not in RETIRED]
        if items: R.append((title, items))
    return R

# the canvas silently drops any board over 2 MiB
LIMIT = 2 * 1024 * 1024
def lighten(html):
    """Canvas only: the figures' and pets' animations go in one uploaded data file that the board loads, so the board itself stays small."""
    m = re.search(r"^const PETRIG = (\{.*\});$", html, re.M)
    if not m: return html
    n = re.search(r"^(const LIVEAT = '[^']*', LIVEPACK = )(\{.*\});$", html, re.M)
    js = f'window.SXRIGS={{pets:{m[1]},you:{n[2]}}};'; name = f'rigs_{hashlib.sha256(js.encode()).hexdigest()[:10]}.js'
    d = os.path.join(core.ROOT, 'out_canvas', 'assets'); os.makedirs(d, exist_ok=True); open(os.path.join(d, name), 'w', encoding='utf-8', newline='').write(js)
    url = json.load(open(core.BLOBS_FILE)).get(name)
    if not url: raise KeyError(f'not uploaded: out_canvas/assets/{name}')
    html = html.replace(m[0], 'const PETRIG = window.SXRIGS.pets;').replace(n[0], n[1] + 'window.SXRIGS.you;')
    return html.replace('<script src="./support.js"></script>', f'<script src="./support.js"></script>\n<script src="{url}"></script>', 1)

def main(only=None):
    written = []
    for title, items in rows():
        for f, t, fn, w, h in items:
            if only and only not in f:
                continue
            html = links.connect(f, board(t, fn(), w, h))
            if CANVAS:
                html = lighten(html); size = len(html.encode())
                if size > LIMIT: raise ValueError(f'{f} is {size} bytes: the canvas drops boards over {LIMIT}')
            open(os.path.join(OUT, f), 'w', encoding='utf-8').write(html)
            written.append((f, len(html)))
    json.dump([[f, w, h] for _, items in rows() for f, _, _, w, h in items], open(os.path.join(core.ROOT, 'boards.json'), 'w'))
    if not only:
        json.dump(sorted(core.NEEDED), open(os.path.join(core.ROOT, 'needed.json'), 'w'), indent=0)
    for f, n in written:
        print(f'{f:40s} {n // 1024:4d} KB')
    print(len(written), 'boards,', len(core.NEEDED), 'sprites')

if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    main(args[0] if args else None)
