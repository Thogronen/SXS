"""What you see when you click something in your full setup: real values from the tables for the example levels, ranks and stars. -> setup_details.json
Gear: CalcEquipMainProps/SecProps (curve x upgrade x rarity), extra lines from curve 1101 at a middle roll. Techniques: attack share + fixed damage (battle_sim.coef). Charms: CalcSkillProps. Relics: LevelProp x star scale x 1.2 on display. Pets: pets_stats.json."""
import released
import csv, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); sys.path[:0] = [os.path.join(ROOT, 'scripts'), HERE]
import battle_sim as B, p_setup as S, p_pets3 as P3
LV, UP = 70, 48
NAME = {x[1]: x[2] for x in csv.reader(open(released.path('data/game_names.csv'), encoding='utf-8-sig')) if x[0] == 'stat'}
C = {}
rows = B.q("select ClassId,MainPropType,MainPropId,MainRankPropId,SecPropTypes,SecPropId from TbEquipInfo where ClassId in (%s)" % ','.join(map(str, {*S.GEARS['main'].values(), *S.GEARS['off'].values(), *S.GEARS['worn']})))
CH = S.CHARMS; grp = {s: B.q('select PassiveRankPropId,PassiveGroupLevelPropId,PassiveRankFactorId,PassivePropFactors,PassiveStatusIdList from TbSkillInfo where ClassId=?', s)[0] for s in CH}
lpid = {s: (B.q('select LevelPropId from TbEntityPropGroupLevelInfo where GroupId=? and SubRank=?', g[1], B.SUBRANK) or [[0]])[0][0] for s, g in grp.items()}
want = {'2050', '3', '1200', '1214', '1101', '2001', '2051', '1801', '2010', '2011', '2021', '2022', '2023', '1901', '3000', '3012'} | {str(r[2]) for r in rows} | {str(r[5]) for r in rows} | {str(x) for x in lpid.values()}
for l in open(released.path(released.path('data/level_props.csv')), encoding='utf-8'):
    a = l.split(',')
    if a[0] in want: C.setdefault((a[0], a[1]), {})[a[2]] = int(a[3])
fmt = lambda p, raw: f'{raw / 100:.1f}%' if p in B.FLOAT else format(int(raw), ',')
ROLL = [(1.12, ), (.94, ), (1.05, ), (.88, )]
# example extra lines per slot; the game rolls these from its own list for the slot
SUBS = {0: ['BaseAttackPercent', 'CritRatePercent', 'ElementMaster', 'Speed'], 1: ['CritPowerPercent', 'Attack', 'EffectRate', 'BaseMaxHpPercent'], 2: ['BaseMaxHpPercent', 'Defence', 'CritAvoidPercent', 'EffectDodge'], 3: ['BaseDefencePercent', 'MaxHp', 'BlockPercent', 'ElementResistance'], 4: ['BaseSpeedPercent', 'Attack', 'MaxHp', 'KongFuResistance']}
SEC = {0: 'Speed', 1: 'Attack', 2: 'MaxHp', 3: 'MaxHp', 4: 'Attack'}
START = [1, 3, 6, 10, 16, 24]; END = [2, 5, 9, 15, 23, 34]
gear = {}
slot = {g: k for k, l in ((0, S.GEARS['main'].values()), (1, S.GEARS['off'].values())) for g in l} | {g: 2 + i for i, g in enumerate(S.GEARS['worn'])}
for cid, mp, mc, rc, st, sc in rows:
    st = json.loads(st); k = slot[cid]; s = SEC[k] if SEC[k] in st else st[0]; up = lambda p, u: 1 + C[('1200', str(u))].get(p, 0) / 1e4
    v = lambda cur, p, u: int(C[(str(cur), str(LV))][p] * up(p, u) * (1 + C[(str(rc), '1')].get(p, 0) / 1e4))
    gear[cid] = dict(main=[NAME[mp], fmt(mp, v(mc, mp, UP))], sec=[NAME[s], fmt(s, v(sc, s, UP))], subs=[[NAME[p], fmt(p, C[('1101', str(LV))][p] * r[0])] for p, r in zip(SUBS[k], ROLL)], next=['At +50', fmt(mp, v(mc, mp, 50))])
tech = {}


def hit(sid, lv, rk):
    """Damage, heal or nothing: [(what, share of what, fixed)]"""
    e, ve = B.q('select EcEntityId,ViewPropEntities from TbSkillInfo where ClassId=?', sid)[0]; q = lambda x: B.q('select PropFactors,RankPropId from TbEntityProp where EntityId=?', x)
    f = next((r for r in map(q, [e, *json.loads(ve or '[]')]) if r and ('SkillAttack1' in r[0][0] or 'SkillCure' in r[0][0] or 'Shield' in r[0][0])), None)
    if not f and sid == 10036: f = [(json.dumps(dict(SkillAttack1=1e4 * B.WIND_WAVE, SkillFixedAttack1=1e4 * B.WIND_WAVE)), 2010)]      # share measured in the game's own text
    if not f: return []
    f, rp = json.loads(f[0][0]), f[0][1]; rank = C.get((str(rp), str(rk)), {}); lp = C.get(('1801' if rp in (2010, 3000) else '1901', str(lv)), {}); o = []
    for a, fx, w, by in [(f'SkillAttack{i}', f'SkillFixedAttack{i}', 'Damage per hit' if i == 1 else 'Last hit', 'ATK') for i in (1, 2)] + [('SkillCureByHp', 'SkillFixedCure', 'Heals', 'HP'), ('SkillCureByAttack', 'SkillFixedCure', 'Heals', 'ATK'), ('ShieldByDefence', 'SkillFixedShield', 'Shield', 'DEF')]:
        if a in f: o.append([w, f[a] * rank.get(a, 1e4) / 1e6, by, round(lp.get(fx, 0) * rank.get(fx, 1e4) / 1e4 * f.get(fx, 0) / 1e4)])
    return o


def skill(sid, q, n, lv):
    say = lambda h: (f'{h[1]:.1f}' if h[1] < 10 else f'{h[1]:.0f}') + f'% of {h[2]}' + (f' + {h[3]:,}' if h[3] else ''); r = START[q] + n; now = hit(sid, lv, r)
    if not now: return dict(now=[], up=[])
    names = lambda x: next((S.RARITY[i], x - START[i]) for i in range(5, -1, -1) if x >= START[i]); up = []
    if r < 34 and say(hit(sid, lv, r + 1)[0]) != say(now[0]): a, k = names(r + 1); up.append([f'{a}, {k} star' + ('s' if k != 1 else '') if k else a, say(hit(sid, lv, r + 1)[0])])
    for i in range(q + 1, 6):
        if START[i] != r + 1 and say(hit(sid, lv, START[i])[0]) != say(now[0]): up.append([S.RARITY[i], say(hit(sid, lv, START[i])[0])])
    cd = json.loads((B.q('select PropFactors from TbEntityProp where EntityId=(select EcEntityId from TbSkillInfo where ClassId=?)', sid) or [['{}']])[0][0]).get('CD', 0) // 10000
    return dict(now=[[h[0], say(h)] for h in now] + ([['Cooldown', f'{cd} turn' + ('s' if cd != 1 else '')]] if cd > 0 else []), up=up)


for s, (q, n, lv) in S.XT.items(): tech[s] = skill(s, q, n, lv)
charm = {}
for s, (q, n, lv) in S.XCH.items():
    rp, g, rf, fac, stat = grp[s]; fac = json.loads(fac or '{}'); r = START[q] + n
    def cv(rk, l=lv): return {p: C[(str(lpid[s]), str(l))].get(p, 0) * C.get((str(rp), str(rk)), {}).get(p, 1e4) / 1e4 * f / 1e4 * C.get((str(rf), str(rk)), {}).get(p, 1e4) / 1e4 for p, f in fac.items()}
    if not fac: charm[s] = skill(s, q, n, lv); continue
    p = next(iter(fac)); pv = p + 'Value'
    if pv in fac:      # Crit Rate and Block Rate: points, turned into a share by the base of an Elite of your level (facts CS004)
        cv0 = cv; cv = lambda rk, l=lv: {p: cv0(rk, l)[pv] / C[('3', str(LV))]['Base' + pv] * 1e4}
    names = lambda x: next((S.RARITY[i], x - START[i]) for i in range(5, -1, -1) if x >= START[i]); a, k = names(r + 1)
    charm[s] = dict(now=[[NAME[p], '+' + fmt(p, cv(r)[p])]], up=[[f'{a}, {k} star' + ('s' if k != 1 else '') if k else a, '+' + fmt(p, cv(r + 1)[p])]] + [[S.RARITY[i], '+' + fmt(p, cv(START[i])[p])] for i in range(q + 1, 6) if START[i] != r + 1])
rel = {}
for r in S.RELICS:
    lp, a, b, sc = B.q('select LevelPropId,LevelPropTypes,StarPropTypes,StarScalePropId from TbTreasureInfo where ClassId=?', r)[0]; lv, st = S.STARS_OF[r]; ids = json.loads(lp)
    cur, star = (lambda l: B.CURVES[(ids.get('0', 0), l)]), (lambda k: B.CURVES.get((sc, k), {})); ps = json.loads(a) + json.loads(b)
    v = lambda l, k: [[NAME[p], '+' + fmt(p, cur(l)[p] * star(k).get(p, 1e4) / 1e4 * 1.2)] for p in ps if p in cur(l)]
    rel[r] = dict(now=v(lv, st), up=([['Next level', v(lv + 1, st)[0][1]]] if lv < 25 and v(lv + 1, st)[0] != v(lv, st)[0] else []) + ([[f'{st + 1} star' + ('s' if st else ''), v(lv, st + 1)[0][1]]] if st < 6 else []))
import pet_model as pm
PST = json.load(open(os.path.join(HERE, 'pets_stats.json'), encoding='utf-8')); base = PST['base']; pet = {}
for n in S.OWN:
    p = P3.PETS[n]; x = next(y for y in P3.data()['pets'] if y['n'] == n); st, lv = S.XP[n]
    pts = [0] * 14      # the first aptitude page done: as far as an Elite can go (facts PT050)
    for nd, v0 in pm.tree(x['t'] + 1 + 3 * x['q'], range(1, 2)).items():
        pts = [y0 + z0 * (1, 1.1, 1.2)[x['q']] for y0, z0 in zip(pts, PST['pats'][PST['idx'][str(x['t'])][str(nd)]][-1])]
    pet[p['id']] = dict(now=[[w, format(round(z * (1 + pts[4 + i]) + pts[i]), ',')] for i, (w, z) in enumerate(zip(('HP', 'ATK', 'DEF', 'SPD'), base[x['q']][lv - 1]))] + [[NAME[e], f'{pts[8 + i] * 100:.1f}%'] for i, e in enumerate(PST['ex']) if pts[8 + i]], sk=skill(16000 + p['id'] - 1600, S.OWN[n], st, lv))
json.dump(dict(gear=gear, tech=tech, charm=charm, rel=rel, pet=pet), open(os.path.join(HERE, 'setup_details.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
for k, v in dict(gear=gear, tech=tech, charm=charm, rel=rel, pet=pet).items(): print(k, len(v), json.dumps(list(v.items())[:4], ensure_ascii=False)[:1500])
