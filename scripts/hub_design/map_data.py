"""Data and icon sheet for the map page, all eight islands. python map_data.py -> map_data.json, sprites/map_icons.webp
Areas, level, suggested Power, what is in them and how they open: data/entities. Dishes: data/dish_values.csv. Shop: data/region_shop_ingredients.csv.
Squares count from the top left of the picture mapart.py makes: the island plus M empty squares around it."""
import released
import csv, json, os, re, sqlite3, zlib, struct, base64, collections, sys
from PIL import Image
from mapart import M, ISLES, cells as squares
import numpy as np
from scipy import ndimage as nd
from scipy.spatial import cKDTree
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, '..', '..', 'data'); E = os.path.join(D, 'entities'); IC = os.path.join(D, 'icons')
rd = lambda *p: json.load(open(os.path.join(*p), encoding='utf-8')); cs = lambda p: list(csv.DictReader(open(os.path.join(D, p), encoding='utf-8-sig')))
MAPS = rd(HERE, 'out', 'mapref', 'MAPS.json'); REQ = rd(E, 'region_requirements.json')['regions']
ent = sqlite3.connect(f'file:{E}/entities.db?mode=ro'.replace('\\', '/'), uri=True); sxs = sqlite3.connect('file:' + released.path('data/sxs.db') + '?mode=ro', uri=True)
NAMES = dict(zip(ISLES, ('Verdantglade', 'Cinder Ridge', 'Aqualis', 'Loong Haven', 'Aethyris', 'Harpadia', 'Ignis', 'Aeperis')))
# what blocks a side area, by the object in the way: [item it takes]. Golden Beetles (325) start a puzzle inside an area, they block nothing
# 317 and 318 have no English name in the client yet: translated here
GATE = {320: 'Gateway Key', 321: 'Withering Potion', 322: 'Magic Drill', 323: 'Water Mine', 324: 'Cloud Jade', 326: 'Purifying Hammer', 327: 'Brick Switch', 328: 'Flame Hammer', 329: 'Frost Hammer', 317: 'Fantasia Horn', 318: 'Gem Hammer', 2230: 'Giant Clockwork'}
MINE = {8010: 'gold', 8020: 'iron', 8025: 'sand'}


def walking(m, W, H, portals):
    """where a character can go. The user's rule: the minimap shows it, so anything that is not a wall, a plant (trees) or water.
    Portals join pieces of land. Pieces still apart (water: the game has puzzle platforms there) get the shortest hop (assumed)."""
    col, kind, gr, land = squares(m); walk = (kind == 'f') & (gr != 'T'); assert walk.shape == (H, W)
    lab, n = nd.label(walk, structure=np.ones((3, 3))); ys, xs = np.nonzero(walk); pts = np.stack([xs, ys], 1); tree = cKDTree(pts + .5)
    ports = [pts[tree.query(p[:2])[1]].tolist() for p in portals]
    par = list(range(n + 1))
    def f(x):
        while par[x] != x: par[x] = par[par[x]]; x = par[x]
        return x
    def join(a, b): par[f(a)] = f(b)
    pl = [int(lab[y, x]) for x, y in ports]
    for c in pl[1:]: join(c, pl[0])
    size = np.bincount(lab.ravel()); size[0] = 0; home = pl[0] if pl else int(size.argmax()); jumps = []
    while True:
        roots = np.array([f(i) for i in range(n + 1)]); r = roots[lab[ys, xs]]; inside = r == f(home)
        rest = ~inside & (size[lab[ys, xs]] >= 4)
        if not rest.any(): break
        d, j = cKDTree(pts[inside]).query(pts[rest]); k = int(d.argmin()); a = pts[inside][j[k]]; b = pts[rest][k]
        jumps.append([a.tolist(), b.tolist()]); join(int(lab[b[1], b[0]]), home)
    return walk, ports, jumps


def isle(m):
    mp = MAPS[str(m)]; w, h = mp['w'], mp['h']; W, H = w + 2 * M, h + 2 * M; raw = zlib.decompress(base64.b64decode(mp['grid'])); g = struct.unpack('<%dH' % (len(raw) // 2), raw)
    cell = [[-1] * W for _ in range(H)]; idof = {int(i): r['id'] for i, r in mp['regions'].items()}
    for r in range(h):
        for c in range(w):
            if g[r * w + c]: cell[r + M][c + M] = idof[g[r * w + c]]
    rle = []
    for row in cell:
        for v in row:
            if rle and rle[-2] == v: rle[-1] += 1
            else: rle += [v, 1]
    at = lambda x, y: cell[int(y)][int(x)] if 0 <= y < H and 0 <= x < W else -1
    def near(x, y):
        for d in range(0, 7):
            for dx in range(-d, d + 1):
                for dy in range(-d, d + 1):
                    if at(x + dx, y + dy) >= 0: return at(x + dx, y + dy)
        return -1
    pins = collections.defaultdict(list); y0 = mp['gh'] - mp['y0'] - h
    def pin(k, cls):
        for x, y in ent.execute(f'select distinct x,y from placement where map=? and class in ({",".join(map(str, cls))}) order by x,y', (m,)): px, py = x + .5 - mp['x0'] + M, mp['gh'] - y - .5 - y0 + M; pins[k].append([px, py, near(px, py)])
    pin('portal', [6000]); pin('statue', [6010]); pin('small', [6011])
    for c, k in MINE.items(): pin(k, [c])
    nodes = [[n[0] + .5 + M, n[1] + .5 + M, n[2], n[5]] for n in mp['nodes']]; nodes = [[n[0], n[1], n[2], near(n[0], n[1])] for n in nodes]
    gates = [[x[0] + .5 + M, x[1] + .5 + M, x[2][0], x[3]] for x in mp['gates'] if x[2][0] in GATE]; info = {r['id']: r for r in mp['regions'].values()}; req = {v['region']: v for v in REQ.values() if v['map'] == m}
    cells = collections.defaultdict(list)
    for y, row in enumerate(cell):
        for x, v in enumerate(row):
            if v >= 0: cells[v].append((x, y))
    A = {}; nm = lambda r: (req.get(r) or {}).get('name') or info[r].get('nm') or f'Area {r}'
    for rid, inf in info.items():
        q = req.get(rid)
        if not q or not cells[rid]: print('skip', m, rid); continue
        s = inf['sup']; C = cells[rid]; mx, my = sum(c[0] for c in C) / len(C), sum(c[1] for c in C) / len(C); S = set(C)
        def depth(x, y):
            d = 1
            while d < 9 and all((x + a, y + b) in S for a, b in ((d, 0), (-d, 0), (0, d), (0, -d), (d, d), (-d, -d), (d, -d), (-d, d))): d += 1
            return d
        cx, cy = max(C, key=lambda c: min(depth(*c), 7) * 3 - ((c[0] - mx) ** 2 + (c[1] - my) ** 2) ** .5 * .5); rq = []; t = q['open_requirement'] or ''
        for r2, p in re.findall(r'map %d region (\d+) progress >= (\d+)%%' % m, t):
            if ['clear', int(r2)] not in rq: rq.append(['clear', int(r2)])
        lv = re.findall(r'player level >= (\d+)', t); rq += [['lv', max(map(int, lv))]] if lv else []
        if 'story' in t: w2 = [int(x) for x in re.findall(r'in region (\d+)', t) if int(x) in info]; rq.append(['say', 'Continue the story' + (' in ' + nm(w2[0]) if w2 and w2[0] != rid else '')])
        if 'ForbidExplore' in t + str(q['access_cond']): rq.append(['say', 'Opens when its puzzle is solved'])
        it = sorted({x[2] for x in gates if x[3] == rid}); boss = re.search(r'stage \d+ ([^;]+)', q['bosses'] or '')
        A[rid] = dict(n=nm(rid), lv=q['level'], pw=q['recommended_cr'] or 0, x=cx + .5, y=cy + .5, adj=[b for b in q['adjacent'] if b in info], rq=rq, main=q['tag'] == 'Main', it=it, boss=boss and boss.group(1).strip() or '',
                      s=dict(boss=s.get('boss', 0), elite=s.get('elite', 0), camp=s.get('camp', 0), chest=sum(s.get('chest_' + k, 0) for k in ('S', 'M', 'L', 'XL')), cave=s.get('cave', 0), beetle=sum(325 in x[2] and x[3] == rid for x in mp['gates']), **{k: sum(p[2] == rid for p in pins[k]) for k in ('portal', 'statue', 'small', 'gold', 'iron', 'sand')}))
    for a in A.values(): a['adj'] = [b for b in a['adj'] if b in A]; a['rq'] = [r for r in a['rq'] if r[0] != 'clear' or r[1] in A]
    # some islands are separate pieces of land; the story takes you from one to the next, so a piece hangs on the main area before it (assumed)
    main = sorted((r for r, a in A.items() if a['main']), key=lambda r: (A[r]['lv'], r)); first = main[0]
    def reach():
        seen = {first}; st = [first]
        while st:
            for b in A[st.pop()]['adj']:
                if b not in seen: seen.add(b); st.append(b)
        return seen
    for a, b in zip(main, main[1:]):
        if b not in reach(): A[a]['adj'].append(b); A[b]['adj'].append(a); print('  joined', NAMES[m], A[a]['n'], '-', A[b]['n'])
    while True:      # anything still apart hangs on the nearest area (assumed)
        got = reach(); lost = set(A) - got
        if not lost: break
        a, b = min(((a, b) for a in got for b in lost), key=lambda t: (A[t[0]]['x'] - A[t[1]]['x']) ** 2 + (A[t[0]]['y'] - A[t[1]]['y']) ** 2 + max(0, A[t[0]]['lv'] - A[t[1]]['lv']) * 40); A[a]['adj'].append(b); A[b]['adj'].append(a); print('  hung', NAMES[m], A[a]['n'], '-', A[b]['n'], len(lost))
    walk, ports, jumps = walking(m, W, H, pins.get('portal', []))
    print(' ', NAMES[m], 'walkable', int(walk.sum()), 'hops over water', len(jumps), 'longest', max((round(((a[0]-b[0])**2+(a[1]-b[1])**2)**.5) for a, b in jumps), default=0))
    wr = []
    for v in walk.ravel().astype(int).tolist():
        if wr and wr[-2] == v: wr[-1] += 1
        else: wr += [v, 1]
    return dict(walk=wr, ports=ports, jumps=jumps, id=m, n=NAMES[m], w=W, h=H, rle=rle, areas=A, first=first, pins=dict(pins), nodes=nodes, gates=gates)


ISLE = [isle(m) for m in ISLES]
# dishes and what goes in them
ST = dict(BaseAttackPercent='ATK', BaseDefencePercent='DEF', BaseMaxHpPercent='HP', BaseSpeedPercent='SPD'); FIX = {'琥珀酱': 'Amber Sauce', '月石果': 'Moonstone Fruit'}      # not translated in the client yet
item = lambda n: sxs.execute('select ClassId,RawIcon,Quality from TbItemInfo where ClassId=?', (TWIN[n],)).fetchone() if n in TWIN else sxs.execute("select ClassId,RawIcon,Quality from TbItemInfo where (Name_en=? or Name=?) and RawIcon like 'ItemIcon/%' and (ClassId between 7000 and 8999 or ClassId between 43000 and 43099) limit 1", (n, n)).fetchone()
icons = {os.path.basename(f)[:-4]: os.path.join(IC, 'items', f) for f in os.listdir(os.path.join(IC, 'items'))}
def art(cid, rawi):
    for k in (rawi.split('_')[-1], str(cid)):
        if k in icons: return icons[k]
    raise KeyError((cid, rawi))
SHOP = collections.defaultdict(dict)
for r in cs('region_shop_ingredients.csv'):
    if int(r['map_group']) in ISLES: SHOP[r['name']][ISLES.index(int(r['map_group']))] = [int(r['price']), int(r['shop_level'])]
KIND = [[[] for _ in range(3)] for _ in ISLES]; GROW = {}      # per island and kind of spot: the usual one and the better one
TWIN = {'Bounceberry 2': 8225}      # two rarities with one English name
for r in cs('ingredient_nodes_by_map.csv'):
    i, t, g = ISLES.index(int(r['map'])), 'ABC'.index(r['tier']), r['ingredient']
    if g in GROW: g += ' 2'; assert g in TWIN, g
    KIND[i][t].append(g); GROW[g] = [i, t, float(r['chance']), int(r['units_per_harvest'])]
sheet = {}; order = []
def cellof(key, path):
    if key not in sheet: sheet[key] = len(order); order.append(path)
    return sheet[key]
ING, DISH = {}, []
def flows(n):      # item_flows: 3150-3157 are the commission rewards, one per island; 170 and 171 are picked up on the map
    i = item(n)[0]; f = ' '.join(f'{a}:{b}' for a, b in sxs.execute("select source_table, note from item_flows where item_id=? and role in ('reward','drop','shop_good')", (i,)))
    c, sh = 'rule 315' in f, 'TbShopGoodsInfo' in f; return 'Commissions and shops' if c and sh else 'Commissions' if c else 'Picked up on the map' if 'rule 170' in f else 'Sold in shops' if sh else 'Events'
src = lambda n, e: 'Drops from monsters' if n.endswith(' Meat') or n == 'Slime Gel' else flows(n)
def ing(n):
    e = FIX.get(n, n)
    if e not in ING: c = item(n) or print('no item', n) or (0, '', 'Blue'); ING[e] = dict(q=c[2], c=cellof('i%d' % c[0], art(*c[:2])) if c[0] else 0, node=GROW.get(e), shop=SHOP.get(e), src=src(n, e))
    return e
for r in cs('dish_values.csv'):
    c = item(r['dish']); DISH.append(dict(id=int(r['dish_id']), n=r['dish'], q=c[2], c=cellof('d' + r['dish_id'], art(*c[:2])), v={ST[r['stat']]: round(float(r['pct_per_use']), 1)}, ing=[[ing(b), int(a)] for a, b in (x.split('x', 1) for x in r['ingredients'].split(';'))]))
for x in DISH:      # which of the two rarities a dish takes
    if '"8225"' in sxs.execute('select Materials from TbCookingInfo where Id=?', (x['id'],)).fetchone()[0]: x['ing'] = [[ing('Bounceberry 2') if a == 'Bounceberry' else a, k] for a, k in x['ing']]
# dishes that only help for a short time in fights: b is what they raise. 7950 and up belong to an island that is not out yet
BUFF = dict(AttackScale='ATK', DefenceScale='DEF', MaxHpScale='HP', SpeedScale='SPD', CritPowerPercent='crit damage', CureAddPercent='healing', BlockPercent='block', CookFinalDmgAddPercent='damage')
for i, n, m, p in sxs.execute("select c.Id,i.name,c.Materials,p.PropFactors from TbCookingInfo c join items i on i.id=c.Id join TbEntityProp p on p.EntityId=20000+c.Id where c.Type='Buff' and i.quality='Blue' and c.Id<7950 order by c.Id").fetchall():
    c = item(n) or sxs.execute('select ClassId,RawIcon,Quality from TbItemInfo where ClassId=?', (i,)).fetchone()
    DISH.append(dict(id=i, n=n, q=c[2], c=cellof(f'd{i}', art(*c[:2])), v={}, b=BUFF[next(iter(json.loads(p)))], ing=[[ing(sxs.execute('select name from items where id=?', (int(k),)).fetchone()[0]), a] for k, a in json.loads(m).items()]))
for i, n, v in ((7520, 'Stir-Fried Cabbage', dict(ATK=1)), (7521, "Adventurer's Special Platter", dict(ATK=1.5)), (7525, 'Anniversary Feast', dict(ATK=2, DEF=2, HP=2, SPD=2)), (7526, 'Imperial Green Zongzi', dict(HP=3)), (7527, 'Gilded Mooncake', dict(ATK=3))):
    c = sxs.execute('select ClassId,RawIcon,Quality from TbItemInfo where ClassId=?', (i,)).fetchone(); DISH.append(dict(id=i, n=n, q=c[2], c=cellof(f'd{i}', art(*c[:2])), v=v, ing=[]))
for n in GROW: ing(n)      # some are in no recipe, but they still grow somewhere
# where to get an ingredient (w), as islands and prices: m monsters and g picked up (the game's own item locator, TbItemMapLocationInfo), c commissions, t Trading Post [usual price, for how many], mi the first of those monsters [icon, name], mm the Mysterious Merchant's price, s island shop [island, price, shop level or 0], r the Shop, in Rolla, e event shop
SLEVEL = {50: 1, 150: 2, 450: 3, 1350: 4}      # the same on every island in region_shop_ingredients.csv; the last two islands are not in it
def where(n):
    i = item(next((k for k, v in FIX.items() if v == n), n))[0]; o = {}; q = lambda s: sxs.execute(s, (i,)).fetchall(); loc = q('select Data from TbItemMapLocationInfo where ItemId=?')
    if loc and (l := json.loads(loc[0][0]))['StageType'] in ('NormalMonster', 'TapHpGrass'): o['m' if l['StageType'] == 'NormalMonster' else 'g'] = [ISLES.index(a['MapClassId']) for a in l['AreaDatas'] if a['MapClassId'] in ISLES]
    if 'g' not in o and (ru := q("select distinct note from item_flows where item_id=? and source_table='TbMonsterRewardInfo'")):
        # the monsters themselves; the locator leaves out the very rare Exquisite Meat, but it drops by the same rule as the other meat
        rule = min(int(re.search(r'rule (\d+)', a)[1]) for a, in ru); ids = sorted({m for m, r in sxs.execute('select MonsterId, RuleIds from TbMonsterRewardInfo') if rule in json.loads(r)})
        if 'm' not in o: o['m'] = next([ISLES.index(a['MapClassId']) for a in l['AreaDatas'] if a['MapClassId'] in ISLES] for d, in sxs.execute('select Data from TbItemMapLocationInfo') if rule in ((l := json.loads(d)).get('RuleIds') or []))
        o['mi'] = [cellof(f'mo{ids[0]}', os.path.join(IC, 'monsters', f'{ids[0]}.png')), sxs.execute('select Memo_en from TbMonsterInfo where Id=?', (ids[0],)).fetchone()[0].split()[-1] + 's']
    c = sorted({int(m[1]) for a, in q("select distinct note from item_flows where item_id=? and role='reward' and note like '%rule 315%'") if (m := re.search(r'rule 315(\d)', a))})
    if c: o['c'] = c
    t = q('select StandardPrice, TradeFixedCount from TbTradingPostItemInfo where ClassId=? and IsObsolete=0')
    if t: o['t'] = list(t[0])
    for cur, p in q('select Currency, min(OriginalPrice) from TbShopGoodsInfo where ItemId=? group by Currency'):
        if cur == 1: o['r'] = p
        elif cur == 3020: o['e'] = 1
        elif cur == 2: o['mm'] = p      # the Mysterious Merchant (shop 58), in Dawnium
        elif cur in (11, 12, 13, 14, 18, 19, 21, 22): k = (11, 12, 13, 14, 18, 19, 21, 22).index(cur); o['s'] = [k, p, SLEVEL[p] if k < 6 else 0]
    return o
for n in ING: ING[n]['w'] = where(n); ING[n]['w'] or print('no source', n)
MM = {'portal': 'C_MiniMap_Entry', 'statue': 'C_MiniMap_Goddess', 'small': 'S_MiniMap_Goddess', 'chest': 'C_MiniMap_Box', 'boss': 'S_MiniMap_Monster5', 'elite': 'C_MiniMap_Monster3', 'camp': 'S_MiniMap_Monster2', 'cave': 'S_MiniMap_Cave', 'gold': 'S_MiniMap_TapGold', 'iron': 'S_MiniMap_TapIron', 'sand': 'S_MiniMap_TapSand'}
MM.update(grass='S_MiniMap_TapHpgrass1')
mm = {k: cellof('m' + k, os.path.join(IC, 'minimap', v + '.png')) for k, v in MM.items()}
# the notice boards as they stand in the world (extract_notice_boards.py), one per island; Harpadia and later have none, they get the first
mm.update({f'b{i}': cellof(f'b{i}', os.path.join(HERE, 'out', 'places', f'board_{i}.png')) for i in range(5)}, map=cellof('mmap', os.path.join(HERE, 'out', 'places', 'map.png')), merchant=cellof('mmer', os.path.join(IC, 'companions', 'partners', '8416.png')))
for i in list(GATE) + [325]: mm['g%d' % i] = cellof('g%d' % i, icons.get(str(i)) or art(i, sxs.execute('select RawIcon from TbItemInfo where ClassId=?', (i,)).fetchone()[0]))
COIN = dict(enumerate((11, 12, 13, 14, 18, 19, 21, 22)))
coin = [dict(n=sxs.execute('select Name_en from TbItemInfo where ClassId=?', (COIN[i],)).fetchone()[0] or 'coins', c=cellof('c%d' % i, art(COIN[i], 'Money_%d' % COIN[i]))) for i in range(8)]
# where the gate items are sold: price and coin
sale = {}
for i in GATE:
    for cur, p in sxs.execute('select distinct Currency, OriginalPrice from TbShopGoodsInfo where ItemId=? order by OriginalPrice', (i,)):
        for k in COIN:
            if COIN[k] == cur: sale.setdefault(i, {})[k] = p
gate = {i: dict(n=n, c=mm['g%d' % i], sale=sale.get(i, {})) for i, n in GATE.items()}
# recipes: where each comes from and what it costs. b shop [price, shop level], c commissions, m Traveling Merchant, a Auction House start price, e events; t: what the dish itself trades for [usual, lowest, highest]
MER = set(json.loads(sxs.execute('select ShopGoodsList from TbShopGoodsGroupInfo where GroupId=4300').fetchone()[0]))
KSH = {g: lv for fx, lv in sxs.execute('select s.FixedGoodsList, l.Level from TbShopInfo s join TbShopLevelGroupInfo l on l.ShopId=s.Id where s.Id between 111 and 166') for g in json.loads(fx or '[]')}
# chance in percent that one commission pays this recipe: share of the island's orders that pay one (series 56) x this recipe's share
SH56 = dict(sxs.execute('select region, 1.0 * sum(case when series=56 then weight else 0 end) / sum(weight) from commission_groups group by region')); COM = {int(r['recipe_id']): float(f"{SH56[int(r['commission_group']) - 5600] * float(r['odds_per_commission_pct']):.1g}") for r in cs('recipe_sources.csv') if r['commission_group']}
# chance in percent that a visit of the merchant has this recipe, once its island is open: 1 of his 3 shops (weight 10 of 100), one slot, drawn from the dishes and recipes of the open islands
GATES = [None, 12, 13, 14, 17, 19, 21, 23]; MG = [(it, w, json.loads(cond or '{}').get('MapClassId')) for it, w, cond in (sxs.execute('select ItemId, Weight, Condition from TbShopGoodsInfo where Id=?', (g,)).fetchone() for g in MER)]
def merchant(k, i): L = {it: w for it, w, m in MG if m in GATES[:i + 1]}; return float(f'{10 * L[k] / sum(L.values()):.1g}')
for x in DISH:
    m = re.search(r'"ClassId":(\d+)', sxs.execute('select Condition from TbCookingInfo where Id=?', (x['id'],)).fetchone()[0] or '') if x['ing'] else None
    if not m: continue
    k = int(m[1]); r = x['rc'] = dict(i=(k - 7050) // 50 if k >= 7050 else -1)
    for g, cur, p in sxs.execute('select Id, Currency, OriginalPrice from TbShopGoodsInfo where ItemId=?', (k,)):
        if g in MER: r['m'] = p
        elif g in KSH: r['b'] = [p, KSH[g]]; assert COIN[r['i']] == cur
    if k in COM: r['c'] = COM[k]
    if 'm' in r: r['mp'] = merchant(k, r['i'])
    r['ic'] = cellof(f'r{k}', art(*sxs.execute('select ClassId, RawIcon from TbItemInfo where ClassId=?', (k,)).fetchone()))
    a = sxs.execute('select Price from TbAuctionGoodsInfo where ClassId=?', (k,)).fetchone(); t = sxs.execute('select StandardPrice, MinPrice, MaxPrice from TbTradingPostItemInfo where ClassId=?', (x['id'],)).fetchone()
    if a: r['a'] = a[0]
    if t: r['t'] = list(t)
    if len(r) == 2: r['e'] = 1
# what eating one does in a fight: f [[stat, percent], ..], where it works and for how many fights (run: one dungeon run)
FX = dict(AttackScale='ATK', DefenceScale='DEF', MaxHpScale='HP', SpeedScale='SPD', CritPowerPercent='crit damage', CritRatePercent='crit rate', CureAddPercent='healing', BlockPercent='block', BlockAvoidPercent='Accuracy', CookFinalDmgAddPercent='damage', CookFinalDmgReducePercent='damage taken')
WHERE = {2: 'Terrain Quest', 3: 'Fantasia Ascent', 4: 'Daily Dungeon', 5: 'Crucible of Hieromon', 6: 'Raid: Chaos Tyrant', 7: 'Split Mirage', 8: 'Bond Odyssey'}
# what a recipe is worth, our estimate: the item's own Dawnium price, moved by what the dish raises. WORTH: gain in fights per same share of each base stat (line_worth.json, boss and monster fights).
# Epic dishes cannot be sold, so only the stat counts. Legendary and Mythic dishes also sell, whatever they raise, so half of the price stays
LW = {k: v for k, v in rd(HERE, 'line_worth.json').items() if not k.endswith('arena')}; WORTH = {s: sum(v['b' + s][0] for v in LW.values()) / len(LW) for s in ST.values()}; MEAN = sum(WORTH.values()) / 4; print('worth', WORTH)
for x in DISH:
    sc, n, run = sxs.execute('select Scopes, MaxActivateTimes, IsReduceOncePerPlay from TbStatusEffectInfo where ClassId=?', (x['id'],)).fetchone(); p = json.loads(sxs.execute('select PropFactors from TbEntityProp where EntityId=?', (20000 + x['id'],)).fetchone()[0])
    x['f'] = [[FX[k], v // 100 * (-1 if FX[k] == 'damage taken' else 1)] for k, v in p.items()]; x['at'] = [' or '.join(WHERE[i] for i in json.loads(sc)), n, run]
    r = x.get('rc')
    if r and 'a' in r:
        k = json.loads(re.search(r'"ClassId":(\d+)', sxs.execute('select Condition from TbCookingInfo where Id=?', (x['id'],)).fetchone()[0])[1]); base = json.loads(sxs.execute('select Price from TbItemInfo where ClassId=?', (k,)).fetchone()[0])['2']
        g = sum(WORTH[s] for s in x['v']) / MEAN; w = base * (g if x['q'] == 'Purple' else .5 + .5 * g); u = 10 if w < 300 else 50 if w < 1000 else 100; r['w'] = max(r['a'], round(w / u) * u)
money = dict(r=cellof('cr', art(1, 'Money_1')), d=cellof('cd', art(2, 'Money_2')), l=cellof('cl', art(15, 'Money_15')), e=cellof('ce', art(*sxs.execute('select ClassId, RawIcon from TbItemInfo where ClassId=3020').fetchone())))
# one sheet, 12 across
N, S = 12, 104; rows = -(-len(order) // N); sh = Image.new('RGBA', (N * S, rows * S))
for i, p in enumerate(order):
    im = Image.open(p).convert('RGBA'); im = im.crop(im.getbbox()); k = min(96 / im.width, 96 / im.height); im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS); sh.paste(im, (i % N * S + (S - im.width) // 2, i // N * S + (S - im.height) // 2))
sh.save(os.path.join(HERE, 'sprites', 'map_icons.webp'), quality=90, method=5)
out = dict(isl=ISLE, kind=[[[FIX.get(n, n) for n in t] for t in i] for i in KIND], back=['5 min', '12 min', '1 hour'], ing=ING, dish=DISH, mm=mm, coin=coin, money=money, gate=gate, n=N, rows=rows)
json.dump(out, open(os.path.join(HERE, 'map_data.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
for i in ISLE: print(i['n'], i['w'], i['h'], len(i['areas']), 'areas', {k: len(v) for k, v in i['pins'].items()}, [sum(n[2] == t for n in i['nodes']) for t in range(3)], 'gates', dict(collections.Counter(GATE[g[2]] for g in i['gates'])), 'first', i['areas'][i['first']]['n'])
print(len(ING), 'ingredients', len(DISH), 'dishes', len(order), 'icons', os.path.getsize(os.path.join(HERE, 'map_data.json')) // 1024, 'KB', os.path.getsize(os.path.join(HERE, 'sprites', 'map_icons.webp')) // 1024, 'KB sheet', KIND[5], sale)
