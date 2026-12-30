"""What ranking up asks for and where it comes from, for the map's Gather side: flowers and what monsters drop. python map_hunt.py -> map_hunt.json, sprites/map_hunt.webp
Which monsters: the game's own item locator (TbItemEntityLocationInfo: stage, TbStageInfo: monster). Where: the fixed places on the island (data/entities placements), those close together count as one spot.
Chances: the reward rules (0.3 to 0.35 a fight). A flower gives 2, the big one 4. All of them are back within about ten seconds (TbMapAreaInfo.RefreshIntervals 8 to 10, seen in game LD003). Released data only."""
import csv, json, math, os, re, sqlite3, zlib, struct, base64
from PIL import Image, ImageFilter
import newstart, released
from mapart import M, ISLES
H = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(H, '..', '..', 'data'); C = 96; COLS = 12
FLOWER = {40500: 8031, 40501: 8041, 40502: 8051, 40503: 8061}


def places(mp):
    """The island's squares: a game square -> [x, y on our map, area]."""
    w, h = mp['w'], mp['h']; raw = zlib.decompress(base64.b64decode(mp['grid'])); g = struct.unpack('<%dH' % (len(raw) // 2), raw); ids = {int(i): r['id'] for i, r in mp['regions'].items()}; y0 = mp['gh'] - mp['y0'] - h
    def at(x, y):
        cx, cy = x - mp['x0'], mp['gh'] - y - 1 - y0
        for d in range(7):
            for dx in range(-d, d + 1):
                for dy in range(-d, d + 1):
                    a, b = cx + dx, cy + dy
                    if 0 <= a < w and 0 <= b < h and g[b * w + a]: return [cx + .5 + M, cy + .5 + M, ids[g[b * w + a]]]
        raise SystemExit(('off the map', x, y))
    return at


def source(i):
    """In a few words, for the day plan: who drops it and on which island (the first where you find it)."""
    d = json.load(open(os.path.join(H, 'map_hunt.json'), encoding='utf-8')); k = d['item'][str(i)]['isl'][0]; who = {d['mon'][str(s[3])][0] for s in d['spot'][k][str(i)] if s[3]}
    ISLE_NAMES = ('Verdantglade', 'Cinder Ridge', 'Aqualis', 'Loong Haven', 'Aethyris', 'Harpadia', 'Ignis', 'Aeperis')
    return (f'{who.pop()}, ' if len(who) == 1 else '') + ISLE_NAMES[k]


def main():
    ro = lambda p: sqlite3.connect('file:' + p.replace('\\', '/') + '?mode=ro', uri=True); db, ent = ro(released.path('data/sxs_public.db')), ro(os.path.join(D, 'entities', 'entities.db')); MAPS = json.load(open(os.path.join(H, 'out', 'mapref', 'MAPS.json'), encoding='utf-8'))
    AR = [I['areas'] for I in json.load(open(os.path.join(H, 'map_data.json'), encoding='utf-8'))['isl']]; J = lambda t: json.loads(t or '[]'); sheet = []; cell = lambda p: sheet.index(p) if p in sheet else sheet.append(p) or len(sheet) - 1
    ranks = [dict(n=r['n'], it=[[int(i), q] for i, q in r['it'].items() if i != '1']) for r in newstart.ladder()[1:]]; item, mon, spot = {}, {}, [{} for _ in ISLES]; far = 0
    for i in sorted({i for r in ranks for i, _ in r['it']}):
        E, S = db.execute('select EntityIds, EntityStageIds from TbItemEntityLocationInfo where ItemId=?', (i,)).fetchone(); S = set(J(S)); who = {}
        for st in S: who[st] = J(db.execute('select WaveMonsterIds from TbStageInfo where Id=?', (st,)).fetchone()[0])[0][0]
        item[i] = dict(n=newstart.item_name(i), c=cell(f'items/{i}.png'), f=int(i in FLOWER), isl=[])
        for k, m in enumerate(ISLES):
            at = places(MAPS[str(m)]); rows = ent.execute('select x, y, stage_ids from placement where map=? and class=? order by x, y', (m, FLOWER.get(i, 5011))).fetchall(); P = []
            for x, y, st in rows:
                hit = [who[q] for q in J(st) if q in S]
                if i in FLOWER or hit: px, py, a = at(x, y); str(a) in AR[k] and P.append([px, py, a, 0 if i in FLOWER else hit[0]])
            G = []      # places a few steps apart are one spot
            for p in P:
                near = [g for g in G if any(q[2:] == p[2:] and math.dist(q[:2], p[:2]) <= 7 for q in g)]
                for g in near: G.remove(g)
                G.append(sum(near, []) + [p])
            if not G: continue
            item[i]['isl'].append(k); out = []
            for g in G: mx, my = sum(q[0] for q in g) / len(g), sum(q[1] for q in g) / len(g); b = min(g, key=lambda q: math.dist(q[:2], (mx, my))); out.append(b)
            spot[k][i] = out
            for *_, m in out:
                if m and m not in mon: mon[m] = [db.execute('select Memo_en from TbMonsterInfo where Id=?', (m,)).fetchone()[0], cell(f'monsters/{m}.png')]
        if not item[i]['isl']: raise SystemExit(('no place for', i))
    # chance per fight, from the monsters' reward rules
    for i in item: item[i]['p'] = 2.18 if item[i]['f'] else .301 if i < 43072 else .35
    # what the monsters you beat to open an area drop on average, all of them together (data/entities/region_supply.csv): per island, thing and area
    once = [{} for _ in ISLES]
    for r in csv.DictReader(open(os.path.join(D, 'entities', 'region_supply.csv'), encoding='utf-8-sig')):
        if int(r['map']) not in ISLES or r['kind'] not in ('minion', 'camp', 'elite', 'boss'): continue
        k = ISLES.index(int(r['map']))
        for d in r['drops'].split(';'):
            m = re.match(r'\s*(\d+) .* ([\d.]+)$', d)
            if m and int(m[1]) in item and r['region'] in AR[k]: o = once[k].setdefault(int(m[1]), {}); o[r['region']] = round(o.get(r['region'], 0) + int(r['n']) * float(m[2]), 1)
    # the same monsters one by one, so the map can show their faces in the areas still covered: per island and thing [x, y, area, monster]
    RU, MR = {}, {}; osp = [{} for _ in ISLES]
    for r, l, c, q in db.execute('select Id, IdList, CountList, Percent from TbRewardRuleInfo'): RU.setdefault(r, set()).update(i for i, n in zip(J(l), J(c)) if i in item and n and q)
    for g, m, r in db.execute('select GroupId, MonsterId, RuleIds from TbMonsterRewardInfo'): MR.setdefault((g, m), []).extend(J(r))
    ST = {i: (J(a), g, J(w)) for i, a, g, w in db.execute('select Id, Awards, MonsterAwardGroupId, WaveMonsterIds from TbStageInfo')}
    for k, m in enumerate(ISLES):
        at = places(MAPS[str(m)]); got = {}
        for x, y, st in ent.execute('select x, y, stage_ids from placement where map=? and class in (5001, 5003, 5005, 8600, 8601, 8606) order by x, y', (m,)):
            s = ST.get((J(st) or [0])[0])
            if not s: continue
            who = list(dict.fromkeys(q for w in s[2] for q in w)); by = {}
            for r in s[0]:
                for i in RU.get(r, ()): by.setdefault(i, who[0])
            for q in who:
                for r in MR.get((s[1], q), ()):
                    for i in RU.get(r, ()): by.setdefault(i, q)
            for i, q in by.items():
                px, py, a = at(x, y)
                if str(a) in AR[k] and str(a) in once[k].get(i, {}): got.setdefault((i, a, q), []).append([px, py])
        for (i, a, q), P in got.items():      # one face per kind of monster and area, at the place nearest their middle
            mx, my = sum(p[0] for p in P) / len(P), sum(p[1] for p in P) / len(P); b = min(P, key=lambda p: math.dist(p, (mx, my))); osp[k].setdefault(i, []).append([*b, a, q])
            if q not in mon: mon[q] = [db.execute('select Memo_en from TbMonsterInfo where Id=?', (q,)).fetchone()[0], cell(f'monsters/{q}.png')]
    lost = [(k, i, a) for k in range(len(ISLES)) for i in once[k] for a in once[k][i] if not any(str(p[2]) == a for p in osp[k].get(i, []))]; print('areas without a face:', lost)
    stick = {f'items/{i}.png' for i in FLOWER} | {f for f in sheet if f[0] == 'm'}      # these stand on the map itself: tight crop and a light rim, like a sticker
    rows = -(-len(sheet) // COLS); im = Image.new('RGBA', (COLS * C, rows * C))
    for n, f in enumerate(sheet):
        a = Image.open(os.path.join(D, 'icons', f)).convert('RGBA'); st = f in stick; a = a.crop(a.getchannel('A').point(lambda v: 255 * (v > 60)).getbbox() if st else a.getbbox()); z = 84 if st else 90; q = min(z / a.width, z / a.height); a = a.resize((max(1, round(a.width * q)), max(1, round(a.height * q))), Image.LANCZOS); b = Image.new('RGBA', (C, C)); b.paste(a, ((C - a.width) // 2, (C - a.height) // 2))
        if st: rim = Image.new('RGBA', (C, C), (250, 247, 236, 0)); rim.putalpha(b.getchannel('A').filter(ImageFilter.MaxFilter(9 if f[0] == 'm' else 5)).filter(ImageFilter.GaussianBlur(1))); rim.alpha_composite(b); b = rim
        im.paste(b, (n % COLS * C, n // COLS * C))
    im.save(os.path.join(H, 'sprites', 'map_hunt.webp'), quality=88, method=5)
    for w in (spot, osp):      # whole squares in the file, map.js puts them back in the middle of the square
        for isl in w:
            for L in isl.values():
                for p in L: assert p[0] % 1 == p[1] % 1 == .5; p[0], p[1] = int(p[0]), int(p[1])
    json.dump(dict(ranks=ranks, item=item, mon=mon, spot=spot, once=once, osp=osp, rows=rows), open(os.path.join(H, 'map_hunt.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    for i, v in item.items(): print(i, v['n'], v['isl'], {k: len(spot[k][i]) for k in v['isl']}, sorted({mon[s[3]][0] for k in v['isl'] for s in spot[k][i] if s[3]})[:9])
    print(len(sheet), 'pictures', os.path.getsize(os.path.join(H, 'map_hunt.json')) // 1024, 'KB', os.path.getsize(os.path.join(H, 'sprites', 'map_hunt.webp')) // 1024, 'KB')


if __name__ == '__main__': main()
