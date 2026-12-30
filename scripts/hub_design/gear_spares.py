"""A few example spare pieces per slot for the level 70 setups, so the profile has something to swap to. -> gear_spares.json
Same arithmetic as setup_details.py and growth_all.py (main and second stat x slot level x rarity, extra lines from curve 1101). Which pieces you own is an example, like everything you wear there.
A spare's id is the real piece's id x 100 + its number, so two copies of one piece can differ."""
import csv, json, os, sqlite3
import released, p_setup as S
HERE = os.path.dirname(os.path.abspath(__file__)); LV, UP = 70, 48
NAME = {x[1]: x[2] for x in csv.reader(open(released.path('data/game_names.csv'), encoding='utf-8-sig')) if x[0] == 'stat'}
DT = json.load(open(os.path.join(HERE, 'setup_details.json'), encoding='utf-8'))['gear']; GR = json.load(open(os.path.join(HERE, 'growth_all.json'), encoding='utf-8'))
con = sqlite3.connect('file:' + released.path('data/sxs_public.db').replace('\\', '/') + '?mode=ro', uri=True)
CURVE = {l[0]: l[3] for g in GR['gear'].values() for l in g}          # stat -> its slot level curve
FLAT = {'Attack', 'MaxHp', 'Defence', 'Speed'}
SECS = {0: ['Attack', 'Speed'], 1: ['MaxHp', 'Defence'], 2: ['Defence', 'MaxHp'], 3: ['Defence', 'MaxHp'], 4: ['Speed', 'MaxHp']}
SUBS = [['CritRatePercent', 'CritPowerPercent', 'BaseAttackPercent', 'BaseSpeedPercent'], ['BaseMaxHpPercent', 'BaseDefencePercent', 'BlockPercent', 'ElementResistance'], ['ElementMaster', 'CritRatePercent', 'Attack', 'MaxHp']]
# steps back from the worn piece, how well its lines rolled
PICK = [(0, (1.18, 1.02, .91, 1.1)), (4, (1.0, .86, 1.07, .95)), (5, (1.12, 1.04, .9))]
slot = {g: k for k, l in ((0, S.GEARS['main'].values()), (1, S.GEARS['off'].values())) for g in l} | {g: 2 + i for i, g in enumerate(S.GEARS['worn'])}
row = lambda g: con.execute('select e.MainPropType,e.MainPropId,e.MainRankPropId,e.SecPropTypes,e.SecPropId,i.name from TbEquipInfo e join items i on i.id=e.ClassId where e.ClassId=?', (g,)).fetchone()
want = {'1101', '1200'} | {str(x) for g in slot for b, _ in PICK for x in row(g - b)[1:5:3] + row(g - b)[2:3]}; C = {}
for l in open(released.path('data/level_props.csv'), encoding='utf-8'):
    a = l.split(',')
    if a[0] in want: C.setdefault((a[0], a[1]), {})[a[2]] = int(a[3])
pct = lambda p: 'Percent' in p
fmt = lambda p, v: f'{v / 100:.1f}%' if pct(p) else format(int(v), ',')
out = {}
for g, k in slot.items():
    for n, (back, roll) in enumerate(PICK, 1):
        mp, mc, rc, st, sc, name = row(g - back); st = json.loads(st); worn = DT[str(g)]['sec'][0]
        pool = [p for p in SECS[k] + st if p in st and p in FLAT and NAME[p] in CURVE and str(p) in C[(str(sc), str(LV))]]
        s = next((p for p in pool if NAME[p] != worn), pool[0]) if n != 3 else pool[-1]
        mult = lambda p: 1 + C.get((str(rc), '1'), {}).get(p, 0) / 1e4; base = lambda c, p: C[(str(c), str(LV))][p]
        val = lambda c, p: int(base(c, p) * (1 + C[('1200', str(UP))].get(p, 0) / 1e4) * mult(p))
        lines = [p for p in SUBS[(k + n) % 3] if p in C[('1101', str(LV))]][:len(roll)]
        out[g * 100 + n] = dict(of=g, art=g - back, n=name, q=rc - 1210 - 1, main=[NAME[mp], fmt(mp, val(mc, mp))], sec=[NAME[s], fmt(s, val(sc, s))],
                                subs=[[NAME[p], fmt(p, C[('1101', str(LV))][p] * r)] for p, r in zip(lines, roll)], gr=[[NAME[p], base(c, p), mult(p), CURVE[NAME[p]]] for p, c in ((mp, mc), (s, sc))])
P = GR['P']
for i, x in out.items():      # the growth card must say the same as the panel
    for l, o in zip(x['gr'], (x['main'], x['sec'])): assert int(l[1] * P[l[3]][UP - 1] * l[2]) == int(o[1].replace(',', '')), (i, l, o)
json.dump(out, open(os.path.join(HERE, 'gear_spares.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
for i, x in list(out.items())[:6]: print(i, x['n'], S.RARITY[x['q']], x['main'], x['sec'], x['subs'])
print(len(out))
