"""Relics at the Goddess Statues. Every big statue has its own three (Rare, Epic, Legendary), TbMapRegionInfo.DropItems: Destiny Fruit used in that area can give them, and opening the statue adds them to the island's Aeonic Gacha.
Writes map_relics.json (per island: area -> three [id, name, quality]) and sprites/map_relics.webp (18 statues x 8 islands, three in a row). Chances per fruit: data/map_relic_drops.json. Released data only."""
import json, os, sqlite3
from PIL import Image
from mapart import ISLES
H = os.path.dirname(os.path.abspath(__file__)); C = 64; COLS = 27

def main():
    db = sqlite3.connect('file:' + os.path.join(H, '..', '..', 'data', 'sxs_public.db').replace('\\', '/') + '?mode=ro', uri=True)
    R = {r['id']: r for r in json.load(open(os.path.join(H, 'relics_cab.json'), encoding='utf-8'))['relics']}
    big = Image.open(os.path.join(H, 'sprites', 'relic_sheet2.webp')).convert('RGBA'); cw = big.width // 24
    out, miss, n = [], [], 0; sh = Image.new('RGBA', (COLS * C, 16 * C)); W = json.load(open(os.path.join(H, 'map_data.json'), encoding='utf-8'))['isl']
    for m, I in zip(ISLES, W):
        o = {}; st = {int(k) for k, a in I['areas'].items() if a['s'].get('statue')}
        for reg, d in db.execute('select Region, DropItems from TbMapRegionInfo where ClassId=? and length(DropItems)>2 order by Region', (m,)):
            l = sorted((R[x] for x in json.loads(d) if x in R), key=lambda r: r['q']); miss += [x for x in json.loads(d) if x not in R]
            assert reg in st and [r['q'] for r in l] == [0, 1, 2], (m, reg, [r['q'] for r in l])
            for r in l:
                s = r['s']; a = big.crop((s % 24 * cw, s // 24 * cw, s % 24 * cw + cw, s // 24 * cw + cw)).resize((C, C), Image.LANCZOS); sh.paste(a, (n % COLS * C, n // COLS * C)); r['at'] = n; n += 1
            o[reg] = [[r['id'], r['n'], r['at']] for r in l]
        assert set(o) == st, (m, st ^ set(o)); out.append(o)
    json.dump(out, open(os.path.join(H, 'map_relics.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')); f = os.path.join(H, 'sprites', 'map_relics.webp'); sh.save(f, quality=84, method=6)
    print(n, 'relics', 'missing', miss, sh.size, os.path.getsize(f) // 1024, 'KB', os.path.getsize(os.path.join(H, 'map_relics.json')) // 1024, 'KB')
if __name__ == '__main__': main()
