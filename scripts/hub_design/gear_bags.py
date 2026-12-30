"""The gear bag of every class that is not the Archmage on Aqualis, in the form gear_store.js keeps, so the profile and the Gear page work from the same bag. -> gear_bags.json
Level 70 pieces: what the profile wears (setup_details.json) and its example spares (gear_spares.json). Also what the Gear page needs to work them out: base stats, day income, pieces you can add,
and what each stat is worth per island, class and kind of fight (stat_worth.json, run on the fight engine; within one test error of zero counts as zero)."""
import csv, json, os, re, sqlite3
import released, p_setup as S
HERE = os.path.dirname(os.path.abspath(__file__)); LV, PLUS, CAP, MINLV = 70, 48, 70, 61; J = lambda f: json.load(open(os.path.join(HERE, f), encoding='utf-8'))
FLAT = {'ATK': 'Attack', 'HP': 'MaxHp', 'DEF': 'Defence', 'SPD': 'Speed'}
KEY = {**FLAT, 'Elemental Mastery': 'ElementMaster', 'Elemental RES': 'ElementResistance', 'Physical RES': 'KongFuResistance', 'Crit Rate': 'CritRatePercent', 'Crit DMG': 'CritPowerPercent', 'Block Rate': 'BlockPercent', 'Accuracy': 'BlockAvoidPercent', 'DMG Boost': 'DmgAddPercent', 'DMG RES': 'DmgReducePercent'}
MORE = {'Effect Hit Rate': 'EffectRate', 'Effect RES': 'EffectDodge', 'Physical Mastery': 'KongFuMaster', 'Crit RES': 'CritAvoidPercent', 'Healing Boost': 'CureAddPercent', **KEY}
CLS = [('Shushi', 20500, 24400), ('Xianzhe', 20500, 24900), ('Huwei', 20000, 23400), ('Doushi', 20000, 23900)]
con = sqlite3.connect('file:' + released.path('data/sxs_public.db').replace('\\', '/') + '?mode=ro', uri=True)
MULT = [0, 1000, 2500, 4200, 6200, 8000, 9000]; mu = lambda r: 1 + MULT[r - 1210] / 1e4
row = lambda i: con.execute('select e.MainPropType,e.MainPropId,e.MainRankPropId,e.SecPropTypes,e.SecPropId,e.SecRankPropId,i.name from TbEquipInfo e join items i on i.id=e.ClassId where e.ClassId=?', (i,)).fetchone()
cur, base = {}, {}
for r in csv.DictReader(open(released.path('data/level_props.csv'), encoding='utf-8-sig')):
    c, l, p = r['class_id'], int(r['level']), r['prop']
    if re.fullmatch(r'1[05][05][3456]', c) and MINLV <= l <= 100: cur[(int(c), l, p)] = float(r['value_raw'])
    if c == '451' and l == LV and p == 'BaseElementMaster': mb = float(r['value_raw'])
val = lambda t: float(t.replace(',', '').strip('%+'))
def line(k, t): return [('Base' + KEY[k] + 'Percent') if '%' in t and k in FLAT else MORE[k], round(val(t) * (100 if '%' in t else 1))]
def item(i, s, sec, subs):
    mp, mc, mr, st, sc, sr, n = row(i); k = KEY[sec]
    return dict(id=i, s=s, n=n, q=mr - 1210, lv=LV, set=0, mu=mu(mr), mu2=mu(sr), mc=mc, cc=sc, m=[mp, cur[mc, LV, mp] * mu(mr)], c=[k, cur[sc, LV, k] * mu(sr)], l=[line(*x) for x in subs])
DT, SP = J('setup_details.json')['gear'], J('gear_spares.json'); bags, pool = [], []
for c, w, o in CLS:
    ids = [S.GEARS['main'][c], S.GEARS['off'][c], *S.GEARS['worn']]; items = []
    for s, g in enumerate(ids):
        d = DT[str(g)]; items.append(item(g, s, d['sec'][0], d['subs'])); items += [item(x['art'], s, x['sec'][0], x['subs']) for x in SP.values() if x['of'] == g]
    worn = [next(i for i, t in enumerate(items) if t['s'] == s) for s in range(5)]; bags.append(dict(items=items, worn=worn, plus=[PLUS] * 5, gems=[None] * 5, weeks={}, mine=False))
    pool.append([[dict(id=i, n=r[6], q=r[2] - 1210, mu=mu(r[2]), mu2=mu(r[5]), mc=r[1], cc=r[4], m=r[0], c=[x for x in json.loads(r[3]) if x in KEY.values()], sets=[], k=[0, 2, 3, 4, 4][r[2] - 1210]) for i in range(b + 31, b + 19, -1) if (r := row(i))] for b in (w, o, 22000, 22500, 23000)])
W = J('stat_worth.json'); ORD = dict(Attack='ATK', MaxHp='HP', Defence='DEF', Speed='SPD', ElementMaster='EM', ElementResistance='ER', KongFuResistance='KR', CritRatePercent='crit', CritPowerPercent='critPow', BlockPercent='block', BlockAvoidPercent='pierce', DmgAddPercent='dmgAdd', DmgReducePercent='dmgRed')
worth = {f'{i}|{n}|{f}': [(lambda v: v[0] if v[0] > v[1] else 0)(W[f'{i}|{c}|{f}'][k]) for k in ORD.values()] for i in range(8) for n, (c, *_) in enumerate(CLS) for f in ('boss', 'packs', 'arena')}
b4 = {FLAT[k]: v for k, v in S.features()[0].items() if k in FLAT}
rest = {k: b4[k] * m for k, m in (('Attack', 2.0), ('MaxHp', 1.75), ('Defence', 1.6), ('Speed', 1.7))}; rest.update(ElementMaster=1500, ElementResistance=1200, KongFuResistance=1100, CritRatePercent=1200, CritPowerPercent=5600, BlockPercent=800, BlockAvoidPercent=1200, DmgAddPercent=400, DmgReducePercent=300)
cv = {c: {p: [round(cur[c, l, p], 2) for l in range(MINLV, 101)] for (c1, l1, p) in cur if c1 == c and l1 == 100 and p in KEY.values()} for c in sorted({c for c, *_ in cur})}
out = dict(bags=bags, pool=pool, worth=worth, base=b4, rest=rest, mb=mb, inc=J('gear_income.json')['ranks']['Elite'], cap=CAP, cv=cv)
json.dump(out, open(os.path.join(HERE, 'gear_bags.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
for b in bags: print([(b['items'][i]['n'], b['items'][i]['m'], b['items'][i]['c']) for i in b['worn']][:2], len(b['items']))
print(mb, b4, [len(x) for p in pool for x in p], worth['1|0|boss'], worth['1|2|boss'], os.path.getsize(os.path.join(HERE, 'gear_bags.json')))
