r"""Rank-dependent shop numbers. Reads data\sxs.db, writes data\shop_by_rank.csv and notes\shop_value_charts.svg.
Everything table-only. S = stamina point = 240 x rank multiplier Rolla (taps/kills at shop prices, E008).
"""
import sqlite3, json, csv, random, os, collections
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
db = sqlite3.connect(os.path.join(ROOT, 'data', 'sxs.db')); db.row_factory = sqlite3.Row
RANKS = ['Norank','Blackiron1','Blackiron2','Blackiron3','Bronze1','Bronze2','Bronze3','Silver1','Silver2','Silver3',
         'Gold1','Gold2','Gold3','Saint1','Saint2','Saint3','Legend1','Legend2','Legend3','Angel1','Angel2','Angel3',
         'Godtouched1_1','Godtouched1_2','Godtouched1_3']
NUMS = json.loads(db.execute('select Nums from TbLevelNumber where Id=6').fetchone()[0])
mult = lambda r: NUMS[RANKS.index(r) + 1]
J = lambda s, d=None: json.loads(s) if s not in (None, '', 'null') else d
goods = {r['Id']: dict(r) for r in db.execute('select * from TbShopGoodsInfo')}
groups = {r['GroupId']: dict(r) for r in db.execute('select * from TbShopGoodsGroupInfo')}
shop = dict(db.execute('select * from TbShopInfo where Id=1').fetchone())
off = {r['Id']: J(r['PriceOffList']) for r in db.execute('select * from TbShopGoodsPriceOffInfo')}
mean_off = lambda gid: (sum(off[gid]) / len(off[gid])) if gid in off else 1.0
REFRESH = J(shop['RefreshPriceBase'])
KINDS = {41300: 'ore', 41400: 'sand', 41401: 'rare_sand', 42200: 'be', 1500: 'treats', 42001: 'wood', 42000: 'stone', 110: 'stellatie', 301: 'badge', 107: 'trinket'}

def elig(g, rank):
    c = J(g['Condition'], {}) or {}
    if 'From' in c and 'To' in c and not (RANKS.index(c['From']) <= RANKS.index(rank) <= RANKS.index(c['To'])): return False
    return not ('Day' in c and False)

def wpick(items, ws, k):
    out = []; items = list(items); ws = list(ws)
    for _ in range(min(k, len(items))):
        t = random.choices(range(len(items)), ws)[0]; out.append(items.pop(t)); ws.pop(t)
    return out

def sim(rank, n=3000):
    random.seed(7); cnt = collections.Counter()
    gl, cn = J(shop['GroupIdList']), J(shop['GroupRandomCounts'])
    for _ in range(n):
        seen = set()
        for gid, k in zip(gl, cn):
            g = groups[gid]; lst = [goods[x] for x in J(g['ShopGoodsList'], [])]
            if lst:
                el = [x for x in lst if elig(x, rank)]
                for x in wpick(el, [x['Weight'] for x in el], k): seen.add(x['Id'])
            else:
                cw = J(g['ComplexGroupWeight'], {})
                for _k in range(k):
                    subs, sw = [], []
                    for sub, w in cw.items():
                        el = [goods[x] for x in J(groups[int(sub)]['ShopGoodsList'], []) if elig(goods[x], rank)]
                        if el: subs.append(el); sw.append(w)
                    if subs:
                        el = random.choices(subs, sw)[0]; seen.add(wpick(el, [x['Weight'] for x in el], 1)[0]['Id'])
        for x in seen: cnt[x] += 1
    return {k: v / n for k, v in cnt.items()}

rows = []
for rank in RANKS[1:]:
    m = mult(rank); S_R = 240 * m
    p = sim(rank)
    el = [g for gid, g in goods.items() if gid in p]
    by = collections.defaultdict(list)
    for g in el: by[KINDS.get(g['ItemId'], 'other')].append(g)
    # eligible entries of each kind at this rank (all goods in shop-1 groups, not only simulated ones)
    allg = []
    for gid in groups:
        for x in J(groups[gid]['ShopGoodsList'], []):
            g = goods[x]
            if g['Inventory'] == 1 and elig(g, rank) and g['ItemId'] in KINDS and x in p or False: pass
    kinds = collections.defaultdict(list)
    for gid_, g in groups.items():
        if not (10101 <= gid_ <= 10801 or gid_ in (10201, 10301, 10401, 10501, 10601, 10801)): continue
        for x in J(g['ShopGoodsList'], []):
            gg = goods[x]
            if elig(gg, rank) and gg['ItemId'] in KINDS: kinds[KINDS[gg['ItemId']]].append(gg)
    def rng(k):
        v = kinds.get(k, [])
        return (min(x['Count'] for x in v), max(x['Count'] for x in v), min(x['OriginalPrice'] for x in v), max(x['OriginalPrice'] for x in v)) if v else ('', '', '', '')
    prob = lambda k: sum(p.get(g['Id'], 0) for g in kinds.get(k, []))
    st = kinds.get('stellatie', [])
    L = st[0]['OriginalPrice'] if st else None            # Stellatie Rolla list price at this rank
    par = L / 100 if L else None                          # R per sticker D
    # expected saving per refresh (R): Stellatie vs buying it at 100 D (=L R); other bundles only the discount
    sav = 0.0
    if L:
        for g in st: sav += p.get(g['Id'], 0) * (L - g['OriginalPrice'] * mean_off(g['Id']))
    disc = 0.0; core = 0.0
    for k in ('ore', 'sand', 'rare_sand', 'be'):
        for g in kinds.get(k, []):
            v = p.get(g['Id'], 0) * g['OriginalPrice'] * (1 - mean_off(g['Id'])); disc += v
            if k in ('ore', 'rare_sand'): core += v
    r = {'rank': rank, 'multiplier': m, 'stamina_R': round(S_R), 'D_par_R': par if par else '', 'S_per_D_at_par': round(par / S_R, 3) if par else '',
         'stellatie_R_list': L or '', 'stellatie_R_mean_discount': round(L * 0.4) if L else '', 'stellatie_S_at_mean_discount': round(L * 0.4 / S_R, 1) if L else '',
         'P_stellatie_per_roll': round(prob('stellatie'), 3), 'P_rare_sand_per_roll': round(prob('rare_sand'), 3)}
    for k, a in (('ore', 'ore'), ('sand', 'sand'), ('rare_sand', 'rare_sand'), ('be', 'be')):
        lo, hi, plo, phi = rng(k)
        r[f'{a}_count_range'] = f'{lo}-{hi}' if lo != '' else ''
        r[f'{a}_list_R_range'] = f'{plo}-{phi}' if plo != '' else ''
        r[f'{a}_bundle_S_equiv_max'] = round(phi / S_R, 1) if phi != '' else ''
    r['refresh1_R'] = REFRESH[0]; r['refresh1_S'] = round(REFRESH[0] / S_R, 2)
    r['exp_saving_per_refresh_R'] = round(sav + disc); r['exp_saving_per_refresh_S'] = round((sav + disc) / S_R, 2)
    r['stellatie_part_R'] = round(sav); r['bundle_discount_part_R'] = round(disc)
    r['refresh_cost_covered_by_saving'] = 'yes' if sav + disc >= REFRESH[0] else 'no'
    r['core_saving_S'] = round((sav + core) / S_R, 2)
    r['refreshes_worth_all_bundles'] = sum(1 for c in REFRESH if c / S_R <= (sav + disc) / S_R)
    r['refreshes_worth_stellatie_ore_rarsand_only'] = sum(1 for c in REFRESH if c / S_R <= (sav + core) / S_R)
    r['refresh_costs_S'] = ' '.join(f'{c / S_R:.1f}' for c in REFRESH)
    rows.append(r)

out = os.path.join(ROOT, 'data', 'shop_by_rank.csv')
with open(out, 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
for r in rows: print(r['rank'], r['multiplier'], r['stamina_R'], r['D_par_R'], r['S_per_D_at_par'], r['stellatie_R_list'], r['P_stellatie_per_roll'], r['P_rare_sand_per_roll'], r['ore_count_range'], r['ore_bundle_S_equiv_max'], r['refresh1_S'], r['exp_saving_per_refresh_S'], r['refresh_cost_covered_by_saving'])

# ---------- SVG charts ----------
W, H = 980, 720
sv = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" font-family="Segoe UI,Arial,sans-serif" font-size="12">',
      '<rect width="100%" height="100%" fill="#fff"/>']
def T(x, y, s, size=12, anchor='start', fill='#222', weight='normal'): sv.append(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" fill="{fill}" font-weight="{weight}">{s}</text>')
# panel 1: swings needed vs pack price
x0, y0, pw, ph = 70, 60, 420, 250
T(x0, 28, 'Tool packs: swings per hit you need for a pack to be worth its Dawnium price', 14, weight='bold')
T(x0, 46, 'worth it if swings per hit >= price / 8 (4.8 D per stamina, about 270 R per swing; same at every rank)', 11, fill='#555')
sx = lambda d: x0 + d / 320 * pw
sy = lambda k: y0 + ph - k / 40 * ph
sv.append(f'<polygon points="{sx(0)},{sy(0)} {sx(320)},{sy(40)} {sx(320)},{sy(40)} {sx(0)},{sy(40)}" fill="#e3f1e3"/>')
sv.append(f'<polygon points="{sx(0)},{sy(0)} {sx(320)},{sy(40)} {sx(320)},{sy(0)}" fill="#f6e1de"/>')
sv.append(f'<line x1="{sx(0)}" y1="{sy(0)}" x2="{sx(320)}" y2="{sy(40)}" stroke="#333" stroke-width="2"/>')
for d in range(0, 321, 40): T(sx(d), y0 + ph + 16, str(d), 11, 'middle'); sv.append(f'<line x1="{sx(d)}" y1="{y0}" x2="{sx(d)}" y2="{y0+ph}" stroke="#ddd"/>')
for k in range(0, 41, 5): T(x0 - 8, sy(k) + 4, str(k), 11, 'end'); sv.append(f'<line x1="{x0}" y1="{sy(k)}" x2="{x0+pw}" y2="{sy(k)}" stroke="#ddd"/>')
T(x0 + pw / 2, y0 + ph + 34, 'pack price in Dawnium (5 tools)', 12, 'middle'); T(18, y0 + ph / 2, 'swings/hit', 12, 'middle')
sv[-1] = sv[-1].replace('<text ', f'<text transform="rotate(-90 18 {y0+ph/2})" ')
T(sx(60), sy(33), 'WORTH IT (above the line)', 13, 'middle', '#2a7a2a', 'bold'); T(sx(235), sy(9), 'NOT WORTH IT', 13, 'middle', '#b03a2e', 'bold')
for d, lab, col in ((40, 'Vault best', '#1f77b4'), (50, 'Vault mean', '#1f77b4'), (60, 'Vault worst / QB t1', '#1f77b4'), (100, 'QB t2', '#ff7f0e'), (150, 'QB t3', '#ff7f0e'), (200, 'QB t4', '#ff7f0e'), (250, 'QB t5', '#ff7f0e'), (300, 'QB t6', '#ff7f0e')):
    sv.append(f'<circle cx="{sx(d)}" cy="{sy(d/8)}" r="4" fill="{col}"/>'); T(sx(d), sy(d / 8) - 8, f'{d/8:.1f}', 10, 'middle', col)
T(x0 + 8, y0 + ph + 52, 'blue = Vault packs (40/50/60 D)   orange = quick-buy tiers (60,100,150,200,250,300 D)', 11, fill='#555')
# panel 2: by rank, refresh cost vs expected saving (S)
x1, y1, w2, h2 = 560, 60, 380, 250
T(x1, 28, 'General shop refresh #1: cost vs expected saving, in stamina', 14, weight='bold')
sel = [r for r in rows if r['rank'] in ('Bronze1','Bronze3','Silver1','Gold1','Saint1','Legend1','Angel1')]
mx = 12.0
sy2 = lambda v: y1 + h2 - v / mx * h2
for v in range(0, 13, 2): T(x1 - 8, sy2(v) + 4, str(v), 11, 'end'); sv.append(f'<line x1="{x1}" y1="{sy2(v)}" x2="{x1+w2}" y2="{sy2(v)}" stroke="#ddd"/>')
bw = w2 / len(sel)
for i, r in enumerate(sel):
    cx = x1 + i * bw + bw / 2
    c, g = r['refresh1_S'], r['exp_saving_per_refresh_S']
    sv.append(f'<rect x="{cx-22}" y="{sy2(c)}" width="20" height="{y1+h2-sy2(c)}" fill="#b03a2e"/><rect x="{cx+2}" y="{sy2(g)}" width="20" height="{y1+h2-sy2(g)}" fill="#2a7a2a"/>')
    T(cx - 12, sy2(c) - 4, f'{c:.1f}', 10, 'middle'); T(cx + 12, sy2(g) - 4, f'{g:.1f}', 10, 'middle'); T(cx, y1 + h2 + 16, r['rank'], 10, 'middle')
T(x1 + w2 / 2, y1 + h2 + 34, 'red = 4,000 R refresh in stamina, green = expected saving of one new roll', 11, 'middle', '#555')
# panel 3: bundle size in stamina by rank
x2, y2, w3, h3 = 70, 430, 860, 220
T(x2, 408, 'Rolla shop daily bundle (largest size at the rank) in stamina-equivalents, and the Stellatie price there', 14, weight='bold')
sel2 = [r for r in rows if r['rank'] in ('Blackiron1','Blackiron3','Bronze1','Bronze2','Bronze3','Silver1','Silver3','Gold1','Gold3','Saint1','Legend1','Angel1')]
mx3 = 40.0; sy3 = lambda v: y2 + h3 - v / mx3 * h3
for v in range(0, 41, 10): T(x2 - 8, sy3(v) + 4, str(v), 11, 'end'); sv.append(f'<line x1="{x2}" y1="{sy3(v)}" x2="{x2+w3}" y2="{sy3(v)}" stroke="#ddd"/>')
bw3 = w3 / len(sel2)
for i, r in enumerate(sel2):
    cx = x2 + i * bw3 + bw3 / 2
    o = r['ore_bundle_S_equiv_max'] or 0; s_ = r['stellatie_S_at_mean_discount'] or 0
    sv.append(f'<rect x="{cx-26}" y="{sy3(o)}" width="24" height="{y2+h3-sy3(o)}" fill="#1f77b4"/><rect x="{cx+2}" y="{sy3(min(s_,mx3))}" width="24" height="{y2+h3-sy3(min(s_,mx3))}" fill="#9467bd"/>')
    T(cx - 14, sy3(o) - 4, f'{o:.0f}', 10, 'middle'); T(cx + 14, sy3(min(s_, mx3)) - 4, f'{s_:.0f}', 10, 'middle'); T(cx, y2 + h3 + 16, r['rank'], 10, 'middle')
T(x2 + w3 / 2, y2 + h3 + 36, 'blue = Raw Ore bundle (largest size), purple = Stellatie at the mean Rolla discount (0.4), both in stamina-equivalents (stamina = 240 x multiplier R)', 11, 'middle', '#555')
sv.append('</svg>')
open(os.path.join(ROOT, 'notes', 'shop_value_charts.svg'), 'w', encoding='utf-8').write('\n'.join(sv))
print('wrote', out)
