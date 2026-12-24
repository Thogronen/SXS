"""Build all hub design boards.
python scripts\\hub_design\\gen.py            -> preview copies in out/project (local sprite paths)
python scripts\\hub_design\\gen.py --canvas   -> canvas copies in out_canvas/project (/_blob urls from blobs.json)
"""
import json, os, sys, importlib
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

def main(only=None):
    written = []
    for title, items in rows():
        for f, t, fn, w, h in items:
            if only and only not in f:
                continue
            html = links.connect(f, board(t, fn(), w, h))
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
