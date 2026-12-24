r"""Build the world map page (single HTML file) from regions.json, the unlock cell files and the entities db.
Usage: python scripts\entity_map_html.py <data_dir> <work_cfg_dir> <out_html>
   e.g. python scripts\entity_map_html.py data work\cfg data\entities\world_map.html
Three views (Explore / Gather / Unlock) in the game's look; the page itself is scripts\world_map_page.html.
Opened regions and key items held are the player's own input on the page, kept in the browser in the shared
profile format (localStorage 'sxs-profile': progress.regionsOpened {map: [region ids]}, inventory {item id: count})."""
import sys, os, re, io, json, base64, struct, zlib, collections, msgpack, sqlite3, csv
from PIL import Image
D, W, out = sys.argv[1:4]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = json.load(open(os.path.join(D, 'entities', 'regions.json'), encoding='utf-8'))
RQ = {}
fp = os.path.join(D, 'entities', 'region_requirements.json')
if os.path.exists(fp): RQ = json.load(open(fp, encoding='utf-8'))['regions']  # from scripts\region_requirements.py
RN = {}
fp = os.path.join(D, 'entities', 'region_names.json')
if os.path.exists(fp): RN = json.load(open(fp, encoding='utf-8'))
MAPS = [11, 12, 13, 14, 17, 19, 21, 23, 10, 16, 42238, 42239]  # the eight islands first
sup = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0.0, '']))
for s in R['supply']:
    sup[(s['map'], s['region'])][s['kind']] = [s['n'], s['avg_base_be'], s['drops']]

# in-game rank names (data\game_names.csv)
RANK, STAT = {}, {}
fp = os.path.join(D, 'game_names.csv')
if os.path.exists(fp):
    for r in csv.DictReader(open(fp, encoding='utf-8-sig')):
        if r['group'] in ('rank', 'rank_tier'): RANK[r['file_name']] = r['game_name']
        if r['group'] == 'stat': STAT[r['file_name']] = r['game_name']

def reqtext(q):
    if not q: return ''
    t = 'Opens: ' + q['open_requirement'][:700] + '\n'
    if q['recommended_cr']: t += f"Recommended Power {q['recommended_cr']:,} (tiers {q['cr_tiers']}); fast clear {(q['fast_clear_cr'] or 0):,}\n"
    t += f"Progress points in region {q['progress_total']} ({q['progress_respawning']} from respawning public mobs/taps)\n"
    for k, lab in (('bosses', 'Bosses'), ('gates', 'Gates'), ('tasks', 'Region tasks')):
        if q[k]: t += f"{lab}: {q[k][:300]}\n"
    return t

def reqparse(q):
    """Open requirement as a list of parts: [lvl,n] [clear,map,region,pct] [story,id] [rank,name,days] [forbid] [adj]."""
    if not q: return [['adj']]
    t = q['open_requirement']; o = []
    for mm, rr, p in re.findall(r'map (\d+) region (\d+) progress >= (\d+)%', t): o.append(['clear', int(mm), int(rr), int(p)])
    for lv in re.findall(r'player level >= (\d+)', t): o.append(['lvl', int(lv)])
    for s in re.findall(r"story '([^']+)'", t): o.append(['story', s])
    for rk, dd in re.findall(r'server rank >= (\w+)(?: \(\+(\d+) days\))?', t): o.append(['rank', RANK.get(rk, rk), int(dd or 0)])
    if 'ForbidExplore' in t: o.append(['forbid'])
    if not o: o.append(['adj'])
    return o

GATE_RE = re.compile(r'([^;()]+?)\((\d+)\) x(\d+) needs ([^;]+)')
def gates_of(q):
    o = []
    for kind, cls, n, need in GATE_RE.findall((q or {}).get('gates') or ''):
        o.append([kind.strip(), int(cls), int(n), [int(i) for _, i in re.findall(r'([^()+]+)\((\d+)\)', need)]])
    return o

# ---- icons (data\entities\icons, shrunk; game art stays in this local file) ----
ICONS = {}
def icon(iid):
    iid = int(iid)
    if iid in ICONS: return
    f = os.path.join(D, 'entities', 'icons', f'{iid}.png')
    if not os.path.exists(f): return
    im = Image.open(f).convert('RGBA'); im.thumbnail((64, 64), Image.LANCZOS)
    b = io.BytesIO(); im.save(b, 'PNG', optimize=True)
    ICONS[iid] = 'data:image/png;base64,' + base64.b64encode(b.getvalue()).decode()

# ---- ingredient gather nodes (TouchCook classes) + Trading Post prices ----
ed = sqlite3.connect(os.path.join(D, 'entities', 'entities.db'))
sx = sqlite3.connect(os.path.join(ROOT, 'data', 'sxs.db'))
RULE_TIER = {'210': 0, '211': 1, '212': 2}
cls_tier = {int(r[0]): RULE_TIER[r[1]] for r in ed.execute("select distinct class_id,rule from entity_rewards where stage_type='TouchCook' and rule in ('210','211','212')")}
ITEMS, ITEMIX = [], {}
def itemix(iid, nm):
    if iid not in ITEMIX:
        ITEMIX[iid] = len(ITEMS); ITEMS.append([nm, None, None, None, iid]); icon(iid)  # name, unit std price, min, max, id
    return ITEMIX[iid]
rew = {}  # (map group, tier) -> {item id: (item idx, prob, count)}
for cid, rule, cond, iid, nm, pr, ct in ed.execute("select class_id,rule,condition,item_id,item_name,prob,count from entity_rewards where stage_type='TouchCook' and rule in ('210','211','212') and item_id!=''"):
    mg = json.loads(cond)['MapGroupId']
    rew.setdefault((mg, RULE_TIER[rule]), {})[int(iid)] = (itemix(int(iid), nm), float(pr), int(ct))
for iid, ix in ITEMIX.items():
    r = sx.execute("select StandardPrice,TradeFixedCount,MinPrice,MaxPrice from TbTradingPostItemInfo where ClassId=?", (iid,)).fetchone()
    if r: ITEMS[ix][1:4] = [r[0] / r[1], r[2] / r[1], r[3] / r[1]]

def item_name(iid):
    r = sx.execute("select name from items where id=?", (iid,)).fetchone()
    return r[0] if r else str(iid)

RECIPES, ING_ID = [], {}
fp = os.path.join(ROOT, 'data', 'dish_values.csv')
if os.path.exists(fp):
    for r in csv.DictReader(open(fp, encoding='utf-8-sig')):
        did = int(r['dish_id']) if r.get('dish_id') else 0
        if did: icon(did)
        RECIPES.append([r['dish'], r['quality'], STAT.get(r['stat'], r['stat']), r['pct_per_use'], r['ingredients'], did])
        for part in r['ingredients'].split(';'):
            m_ = re.match(r'^(\d+)x(.*)$', part)
            if m_ and m_.group(2) not in ING_ID:
                row = sx.execute("select id from items where name=? order by id limit 1", (m_.group(2),)).fetchone()
                ING_ID[m_.group(2)] = row[0] if row else None
                if row: icon(row[0])

# ---- key items: names, shop prices, other sources ----
SRC_WORDS = {'TbBattlePassLevelInfo': 'battle pass', 'TbWheelRewardInfo': 'wheel', 'TbLimitedTimeGiftPayItemInfo': 'paid gift pack',
             'TbAccumulatedPayAwardInfo': 'spending reward', 'TbActivityPrePayInfo': 'pre-pay event', 'TbGeneralActivityShopInfo': 'event shop',
             'TbDigSandSpecialGachaInfo': 'dig event', 'TbLuckySpecialGachaInfo': 'lucky draw', 'TbSeasonSignAwardInfo': 'season sign-in',
             'TbFixedRewardInfo': 'fixed reward', 'TbGameSettings': 'first-clear mail', 'TbRewardRuleInfo': 'reward pools'}
KEYS = {}
def key_item(iid):
    if iid in KEYS: return
    icon(iid)
    shop = [[c, p, item_name(c), n] for c, p, n in sx.execute("select Currency,OriginalPrice,count(*) from TbShopGoodsInfo where ItemId=? group by Currency,OriginalPrice", (iid,))]
    for c in shop: icon(c[0])
    src = [SRC_WORDS[t] for t, in sx.execute("select distinct source_table from item_flows where item_id=? and role in ('reward','drop') ", (iid,)) if t in SRC_WORDS]
    KEYS[iid] = dict(nm=item_name(iid), shop=shop, src=sorted(set(src)))

PICKUP_NAMES = {'万能钥匙': 320}  # private-area pickups named after the key item they hold (placement name)

data = {}
for m in MAPS:
    regs = [r for r in R['regions'] if r['map'] == m]
    if not regs: continue
    f = os.path.join(W, 'unlock', f'{m}.g.bin')
    u = msgpack.Unpacker(raw=False, strict_map_key=False); u.feed(open(f, 'rb').read()); d = next(u)[1]
    cm = {}
    for reg, (inner, border) in d.items():
        for x, y in border: cm.setdefault((x, y), int(reg))
    for reg, (inner, border) in d.items():
        for x, y in inner: cm[(x, y)] = int(reg)
    xs = [k[0] for k in cm]; ys = [k[1] for k in cm]; x0, y0 = min(xs), min(ys); w, h = max(xs) - x0 + 1, max(ys) - y0 + 1
    P = lambda x, y: [round(x - x0, 1), round(h - 1 - (y - y0), 1)]  # page cell (col, row); rows run top-down
    nodes, gpos, picks = [], [], []
    rq = {r['region']: RQ.get(f"{m}:{r['region']}") or {} for r in regs}
    gcls = {}
    for rid, q in rq.items():
        for kind, cls, n, its in gates_of(q):
            gcls.setdefault(cls, its)
            for i in its: key_item(i)
    for cid, x, y, nm in ed.execute("select class,x,y,name from placement where map=?", (m,)):
        cid = int(cid); reg = cm.get((int(x), int(y)), -1)
        if cid in cls_tier:
            t = cls_tier[cid]; its = sorted(rew.get((m, t), {}).values(), key=lambda v: -v[1])
            if len(its) >= 2: nodes.append(P(x, y) + [t, its[0][0], its[1][0], reg])
        if cid in gcls:
            its = next((g[3] for g in gates_of(rq.get(reg)) if g[1] == cid), gcls[cid])
            gpos.append(P(x, y) + [its, reg])
        for k, iid in PICKUP_NAMES.items():
            if k in (nm or ''): key_item(iid); picks.append(P(x, y) + [iid, reg])
    ids = sorted({r['region'] for r in regs}); idx = {r: i + 1 for i, r in enumerate(ids)}
    arr = [0] * (w * h)
    for (x, y), r in cm.items(): arr[(h - 1 - (y - y0)) * w + (x - x0)] = idx.get(r, 0)
    info = {}
    for r in regs:
        q = rq[r['region']]
        info[idx[r['region']]] = dict(id=r['region'], nm=q.get('name', ''), nz=q.get('name_zh', ''), tag=r['tag'], lvl=r['level'],
                                      cx=(r['cx'] - x0) if r['cx'] is not None else None, cy=(h - 1 - (r['cy'] - y0)) if r['cy'] is not None else None,
                                      cr=q.get('recommended_cr'), gates=gates_of(q), req=reqparse(q), raw=reqtext(q),
                                      sup={k: v[0] for k, v in sup.get((m, r['region']), {}).items()})
    tf = os.path.join(D, 'entities', 'terrain', f'{m}.png'); tj = os.path.join(D, 'entities', 'terrain', f'{m}.json')
    data[m] = dict(name=regs[0]['map_name'], en=RN.get(str(m), {}).get('name_en', ''), w=w, h=h,
                   grid=base64.b64encode(zlib.compress(struct.pack('<%dH' % len(arr), *arr), 9)).decode(), regions=info, nodes=nodes,
                   gates=gpos, picks=picks, ter=('data:image/png;base64,' + base64.b64encode(open(tf, 'rb').read()).decode()) if os.path.exists(tf) else None,
                   x0=x0, y0=y0, gh=json.load(open(tj, encoding='utf-8'))['height'] if os.path.exists(tj) else None)
NAME_MAPS = collections.defaultdict(list)  # ingredient name -> islands with a gather node for it
for m, v in data.items():
    for nm in sorted({ITEMS[i][0] for n in v['nodes'] for i in (n[3], n[4])}): NAME_MAPS[nm].append(m)
G = dict(items=ITEMS, recipes=RECIPES, icons=ICONS, keys=KEYS, ingId=ING_ID, nameMaps=NAME_MAPS)
page = open(os.path.join(ROOT, 'scripts', 'world_map_page.html'), encoding='utf-8').read()
html = page.replace('/*MAPS*/null', json.dumps(data, ensure_ascii=False)).replace('/*GAME*/null', json.dumps(G, ensure_ascii=False))
open(out, 'w', encoding='utf-8').write(html); print(len(html) // 1024, 'KB', list(data), len(ICONS), 'icons', len(KEYS), 'key items')
