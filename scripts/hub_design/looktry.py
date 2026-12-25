# a few obtainable outfits on the walking character: proof that layering works
import released
import csv, sqlite3, chardraw as C, spine
from PIL import Image
rows = [x for x in csv.DictReader(open(released.path('data/cosmetics.csv'), encoding='utf-8')) if not x['hidden'] and x['on_walker'] == '1' and x['obtained'] != 'Character creator']
def first(slot, g, contains):
    for x in rows:
        w = x['who'].split('/'); s = x['skin'].split('/')
        if x['slot'] == slot and g in w and contains in x['obtained']: return s[w.index(g)], x['name']
for g in ('male', 'female'):
    D, R, X = C.load(g); G = g.title(); tiles = []
    for way in ('Shop', 'Paid outfit pack', 'Event draw', 'Companion bond'):
        names = C.look(g); worn = []
        for slot, pre in (('Outfit', 'body_'), ('Hair', 'hair_'), ('Headwear', 'head'), ('Back', 'back'), ('Face', 'faceDec')):
            f = first(slot, G, way)
            if f:
                names = [n for n in names if not n.startswith(pre)] + [f[0]]; worn.append(f'{slot}: {f[1]}')
        print(g, way, worn)
        tiles.append(C.frame(D, R, X, names, 'map/idle_01', 0, box=(-150, -24, 150, 366), scale=.6))
    S = Image.new('RGBA', (tiles[0].width * len(tiles), tiles[0].height), (150, 180, 140, 255))
    for i, t in enumerate(tiles): S.alpha_composite(t, (i * t.width, 0))
    S.save(f'out/looks_{g}.png')
