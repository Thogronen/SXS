"""How everything you wear on the profile grows: every relic, Technique, Charm, piece of gear and pet (with its skill) at every level up to the released top. -> growth_all.json
Same rules as growth.py (one example each); curves that many things share are stored once. Checked against setup_details.json at the example levels."""
import released
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); sys.path[:0] = [os.path.join(ROOT, 'scripts'), HERE]
import battle_sim as B, p_setup as S, p_pets3 as P3, pet_model as pm
q = B.q; TOP = 250; LV = 70; EX = json.load(open(os.path.join(HERE, 'growth.json'), encoding='utf-8')); DT = json.load(open(os.path.join(HERE, 'setup_details.json'), encoding='utf-8'))
import csv
NAME = {x[1]: x[2] for x in csv.reader(open(released.path('data/game_names.csv'), encoding='utf-8-sig')) if x[0] == 'stat'}
CAP = q('select SubRank,max(SkillLevel) from TbSystemLevelLimitInfo group by SubRank order by 2'); RANK = [next(r for r, s in CAP if s >= l) for l in range(1, TOP + 1)]
grp = lambda g: dict(q('select SubRank,LevelPropId from TbEntityPropGroupLevelInfo where GroupId=?', g))
CH = {s: q('select PassiveRankPropId,PassiveGroupLevelPropId,PassiveRankFactorId,PassivePropFactors from TbSkillInfo where ClassId=?', s)[0] for s in S.CHARMS}; GR = {g: grp(g) for g in {1, 31, *(c[1] for c in CH.values())}}
REL = {r: q('select LevelPropId,LevelPropTypes,StarPropTypes,StarScalePropId from TbTreasureInfo where ClassId=?', r)[0] for r in S.RELICS}
GEAR = {r[0]: r for r in q('select ClassId,MainPropType,MainPropId,MainRankPropId,SecPropTypes,SecPropId from TbEquipInfo where ClassId in (%s)' % ','.join(DT['gear']))}
MAJ = dict(Silver='4', Gold='5', Saint='6', Legend='7', Angel='8', Godtouched='9'); foe = lambda l: ('3', LV) if l <= LV else (next(v for k, v in MAJ.items() if RANK[l - 1].startswith(k)), l)      # an enemy of your level, by the rank that level belongs to
ids = {'1200', '3', *MAJ.values(), '2001', '2010', '2011', '2021', '2022', '2023', '2050', '2051', '3000', '3012'} | {str(v) for g in GR.values() for v in g.values()} | {str(x) for c in CH.values() for x in (c[0], c[2])} | {str(json.loads(r[0]).get('0', 0)) for r in REL.values()} | {str(r[3]) for r in REL.values()} | {str(x) for r in GEAR.values() for x in (r[2], r[3], r[5])}
def hits(sid):
    e, ve = q('select EcEntityId,ViewPropEntities from TbSkillInfo where ClassId=?', sid)[0]
    f = next((r for r in (q('select PropFactors,RankPropId from TbEntityProp where EntityId=?', x) for x in [e, *json.loads(ve or '[]')]) if r and ('SkillAttack1' in r[0][0] or 'SkillCure' in r[0][0] or 'Shield' in r[0][0])), None)
    if not f and sid == 10036: f = [(json.dumps(dict(SkillAttack1=1e4 * B.WIND_WAVE, SkillFixedAttack1=1e4 * B.WIND_WAVE)), 2010)]
    if not f: return []
    f, rp = json.loads(f[0][0]), f[0][1]
    return [(w, by, f[a], a, f.get(x, 0), x, rp) for a, x, w, by in [('SkillAttack1', 'SkillFixedAttack1', 'Damage', 'ATK'), ('SkillAttack2', 'SkillFixedAttack2', 'Last hit', 'ATK'), ('SkillCureByHp', 'SkillFixedCure', 'Heals', 'HP'), ('SkillCureByAttack', 'SkillFixedCure', 'Heals', 'ATK'), ('ShieldByDefence', 'SkillFixedShield', 'Shield', 'DEF')] if a in f]
PETS = {P3.PETS[n]['id']: n for n in S.OWN}; HIT = {s: hits(s) for s in [*S.XT, *(s for s, c in CH.items() if not json.loads(c[3] or '{}')), *(16000 + i - 1600 for i in PETS)]}
ids |= {str(h[6]) for v in HIT.values() for h in v}; C = {}
for l in open(released.path(released.path('data/level_props.csv')), encoding='utf-8'):
    a = l.split(',')
    if a[0] in ids and int(a[1]) <= TOP: C.setdefault((a[0], int(a[1])), {})[a[2]] = int(a[3])
P = []; IX = {}      # shared curves
def curve(v):
    v = [round(x, 4) if x % 1 else int(x) for x in v]; k = json.dumps(v)
    if k not in IX: IX[k] = len(P); P.append(v)
    return IX[k]
sk = {}
for s, hs in HIT.items():
    sk[s] = [[w, by, A / 1e4, curve([C.get((str(rp), k), {}).get(a, 1e4) / 1e4 for k in range(1, 35)]), F / 1e4, curve([C.get((str(rp), k), {}).get(x, 1e4) / 1e4 for k in range(1, 35)]), curve([C.get((str(GR[1 if rp in (2010, 3000) else 31][r]), l), {}).get(x, 0) for l, r in enumerate(RANK, 1)])] for w, by, A, a, F, x, rp in hs]
ch = {}
for s, (rp, g, rf, fac) in CH.items():
    fac = json.loads(fac or '{}')
    if not fac: continue
    p = next(iter(fac)); pv = p + 'Value'; u = pv if pv in fac else p; k_ = fac[u] / 1e4 * (100 if u == pv else 1 / 100 if p in B.FLOAT else 1)
    ch[s] = [NAME[p], int(u == pv or p in B.FLOAT), round(k_, 8), curve([C.get((str(GR[g][r]), l), {}).get(u, 0) for l, r in enumerate(RANK, 1)]), curve([C.get((str(rp), k), {}).get(u, 1e4) / 1e4 * C.get((str(rf), k), {}).get(u, 1e4) / 1e4 for k in range(1, 35)])]
    # Crit Rate and Block Rate are points: a share against an Elite of your level, and further up against one of that level (facts CS004)
    if u == pv: ch[s].append(curve([C[foe(l)]['Base' + pv] for l in range(1, TOP + 1)]))
rel = {r: [[NAME[p], int(p in B.FLOAT), curve([C[(str(json.loads(lp)['0']), l)][p] * 1.2 / (100 if p in B.FLOAT else 1) for l in range(1, 26)]), curve([C.get((str(sc), k), {}).get(p, 1e4) / 1e4 for k in range(7)])] for p in json.loads(a) + json.loads(b) if p in C[(str(json.loads(lp)['0']), 1)]] for r, (lp, a, b, sc) in REL.items()}
gear = {}
for cid, mp, mc, rc, st, sc in GEAR.values():
    v = DT['gear'][str(cid)]; s = next(p for p in json.loads(st) if NAME[p] == v['sec'][0]); gear[cid] = [[NAME[p], C[(str(cur), LV)][p], 1 + C.get((str(rc), 1), {}).get(p, 0) / 1e4, curve([1 + C[('1200', l)].get(p, 0) / 1e4 for l in range(1, TOP + 1)])] for p, cur in ((mp, mc), (s, sc))]
pt = json.load(open(os.path.join(HERE, 'pets_stats.json'), encoding='utf-8')); PD = {y['n']: y for y in P3.data()['pets']}; pet = {}; lv = {}; pg = {}
for i, n in PETS.items():
    q0, t = PD[n]['q'], PD[n]['t']; lv[q0] = [[round(x, 1) for x in r] for r in pt['base'][q0][:TOP]]; key = f'{t}{q0}'
    if key not in pg:
        tree = pm.tree(t + 1 + 3 * q0, range(1, 11)); pg[key] = []
        for g in range(11):
            a = [0] * 14
            for nd, d in tree.items():
                if d['page'] <= g: a = [x + y * [1, 1.1, 1.2][q0] for x, y in zip(a, pt['pats'][pt['idx'][str(t)][str(nd)]][-1])]
            pg[key].append([round(v, 5) for v in a])
    pet[i] = [q0, key]
# the same numbers as the cards had so far, at the example levels
num = lambda t: float(t.replace(',', '').strip('+%')); bad = []; dp = {'ATK': 2, 'HP': 2, 'DEF': 2}
def chk(w, got, say):
    t = num(say); r = .06 if '%' in say else 1.1
    if abs(got - t) > r: bad.append((w, got, say))
START = [1, 3, 6, 10, 16, 24]
for s, (Q, n, l) in S.XT.items():
    for h, o in zip(sk[s], DT['tech'][str(s)]['now']): x = o[1].split('% of '); chk(('tech', s), round(h[4] * P[h[5]][START[Q] + n - 1] * P[h[6]][l - 1]), x[1].split('+ ')[1] if '+' in x[1] else '0'); assert abs(h[2] * P[h[3]][START[Q] + n - 1] * 100 - float(x[0])) < .51, (s, h, o)
for s, v in ch.items(): Q, n, l = S.XCH[s]; chk(('charm', s), v[2] / (P[v[5]][l - 1] if len(v) > 5 else 1) * P[v[3]][l - 1] * P[v[4]][START[Q] + n - 1], DT['charm'][str(s)]['now'][0][1])
for r, v in rel.items():
    for (n, f, c, st), o in zip(v, DT['rel'][str(r)]['now']): assert n == o[0]; l, k = S.STARS_OF[r]; chk(('relic', r), P[c][l - 1] * P[st][k], o[1])
for g, v in gear.items():
    for x, o in zip(v, (DT['gear'][str(g)]['main'], DT['gear'][str(g)]['sec'])): chk(('gear', g), int(int(x[1]) * P[x[3]][47] * x[2]), o[1])
for i, n in PETS.items():
    a = pg[pet[i][1]][1]
    for t in range(4): chk(('pet', n), lv[pet[i][0]][S.XP[n][1] - 1][t] * (1 + a[4 + t]) + a[t], DT['pet'][str(i)]['now'][t][1])
print('different from the old cards', bad[:12], len(bad)); assert len(bad) == 0
print('no numbers:', [S.item_name(s) for s, v in sk.items() if not v], 'columns', {len(v) for v in sk.values()}, {len(v) for v in rel.values()})
out = dict(P=P, sk=sk, ch=ch, rel=rel, gear=gear, pet=pet, lv=lv, pg=pg, ex=pt['ex'], skp=EX['skp'], caps=EX['caps'])
json.dump(out, open(os.path.join(HERE, 'growth_all.json'), 'w', encoding='utf-8'), separators=(',', ':')); print(os.path.getsize(os.path.join(HERE, 'growth_all.json')), len(P))
