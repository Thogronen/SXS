"""Scaling for the wiki's cards: what a relic, Technique, Charm, piece of gear or pet gives at each level, star and rarity.
The same sums as growth_all.py (which covers only the example setup), for everything, from released tables. Not compared with the running game.
Curves are stored once and the page does the multiplying."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(HERE)]
import released, wiki_links as W, pet_model as pm, p_setup as S, p_pets3 as P3, battle_sim as B

TOP = 250
LV = [1, 50, 100, 150, 200, 250]; RLV = list(range(1, 26)); START = [1, 3, 6, 10, 16, 24, 35]
FOE = dict(Silver='4', Gold='5', Saint='6', Legend='7', Angel='8', Godtouched='9')


def build(relics, skills, gear, pets, words):
    """relics {item: thing}, skills {item: thing}, gear {thing: ([(quality, item)], level)}, pets {name: thing} -> dict(lv, cv, by)"""
    con = W.con
    q = lambda s, *a: con.execute(s, a).fetchall()
    stat = {}
    import csv
    for x in csv.reader(open(released.path('data/game_names.csv'), encoding='utf-8-sig')):
        if x[0] == 'stat': stat[x[1]] = words(x[2])
    cap = q('select SubRank, max(SkillLevel) from TbSystemLevelLimitInfo group by SubRank order by 2')
    rank = [next((r for r, s in cap if s >= l), cap[-1][0]) for l in range(1, TOP + 1)]
    grp = {}
    for g, r, p in q('select GroupId, SubRank, LevelPropId from TbEntityPropGroupLevelInfo'): grp.setdefault(g, {})[r] = p

    REL = {r[0]: r[1:] for r in q('select ClassId, LevelPropId, LevelPropTypes, StarPropTypes, StarScalePropId from TbTreasureInfo') if r[0] in relics}
    SKI = {r[0]: r[1:] for r in q('select ClassId, EcEntityId, ViewPropEntities, PassiveRankPropId, PassiveGroupLevelPropId, PassiveRankFactorId, PassivePropFactors from TbSkillInfo')}
    PROP = {e: (f, r) for e, f, r in q('select EntityId, PropFactors, RankPropId from TbEntityProp')}
    gi = [i for l, _ in gear.values() for _, i in l]
    GEAR = {r[0]: r[1:] for r in q('select ClassId, MainPropType, MainPropId, MainRankPropId from TbEquipInfo') if r[0] in set(gi)}

    def hits(sid):
        if sid not in SKI: return []
        e, ve = SKI[sid][:2]
        f = next((PROP[x] for x in [e, *json.loads(ve or '[]')] if x in PROP and any(k in (PROP[x][0] or '') for k in ('SkillAttack1', 'SkillCure', 'Shield'))), None)
        if not f and sid == 10036: f = (json.dumps(dict(SkillAttack1=1e4 * B.WIND_WAVE, SkillFixedAttack1=1e4 * B.WIND_WAVE)), 2010)
        if not f: return []
        f, rp = json.loads(f[0]), f[1]
        return [(w, by, f[a], a, f.get(x, 0), x, rp) for a, x, w, by in [('SkillAttack1', 'SkillFixedAttack1', 'Damage', 'ATK'), ('SkillAttack2', 'SkillFixedAttack2', 'Last hit', 'ATK'), ('SkillCureByHp', 'SkillFixedCure', 'Heals', 'HP'), ('SkillCureByAttack', 'SkillFixedCure', 'Heals', 'ATK'), ('ShieldByDefence', 'SkillFixedShield', 'Shield', 'DEF')] if a in f]

    petid = {n: P3.PETS[n]['id'] for n in pets if n in P3.PETS}
    HIT = {s: hits(s) for s in skills}
    PHIT = {n: hits(16000 + i - 1600) for n, i in petid.items()}
    CH = {s: SKI[s][2:] for s in skills if s in SKI and json.loads(SKI[s][5] or '{}')}

    ids = {'1200', '3', *FOE.values()} | {str(v) for g in grp.values() for v in g.values()} | {str(x) for c in CH.values() for x in (c[0], c[2])} | {str(json.loads(r[0]).get('0', 0)) for r in REL.values()} | {str(r[3]) for r in REL.values()} | {str(x) for r in GEAR.values() for x in r[1:]} | {str(h[6]) for v in [*HIT.values(), *PHIT.values()] for h in v}
    C = {}
    for l in open(released.path('data/level_props.csv'), encoding='utf-8'):
        a = l.split(',')
        if a[0] in ids and int(a[1]) <= TOP: C.setdefault((a[0], int(a[1])), {})[a[2]] = int(a[3])

    cv, ix = [], {}
    def curve(v):
        v = [round(x, 5) if x % 1 else int(x) for x in v]; k = json.dumps(v)
        if k not in ix: ix[k] = len(cv); cv.append(v)
        return ix[k]
    by = {}

    for r, (lp, a, b, sc) in REL.items():
        lp = str(json.loads(lp).get('0', 0)); l = []
        for p in json.loads(a or '[]') + json.loads(b or '[]'):
            if p not in C.get((lp, 1), {}): continue
            pct = p in B.FLOAT
            l.append([stat.get(p, p), int(pct), curve([C.get((lp, n), {}).get(p, 0) * 1.2 / (100 if pct else 1) for n in RLV]), curve([C.get((str(sc), k), {}).get(p, 1e4) / 1e4 for k in range(7)])])
        if l: by[relics[r]] = ['r', l]

    def lines(hs):
        out = []
        for w, src, A, a, F, x, rp in hs:
            g = grp.get(1 if rp in (2010, 3000) else 31, {})
            out.append([w, src, curve([A / 1e4 * C.get((str(rp), k), {}).get(a, 1e4) / 1e4 for k in range(1, 35)]), curve([F / 1e4 * C.get((str(rp), k), {}).get(x, 1e4) / 1e4 for k in range(1, 35)]), curve([C.get((str(g.get(rank[n - 1])), n), {}).get(x, 0) for n in LV])])
        return out
    for s, t in skills.items():
        if HIT[s]: by[t] = ['s', lines(HIT[s])]
    for s, (rp, g, rf, fac) in CH.items():
        fac = json.loads(fac); p = next(iter(fac)); pv = p + 'Value'; u = pv if pv in fac else p; k_ = fac[u] / 1e4 * (100 if u == pv else 1 / 100 if p in B.FLOAT else 1)
        base = [C.get((str(grp.get(g, {}).get(rank[n - 1])), n), {}).get(u, 0) for n in LV]
        ranks = [C.get((str(rp), k), {}).get(u, 1e4) / 1e4 * C.get((str(rf), k), {}).get(u, 1e4) / 1e4 for k in range(1, 35)]
        foe = []
        if u == pv:      # points that turn into a share against an Elite of your level (facts CS004)
            for n in LV:
                fid, fl = ('3', n) if n <= 70 else (next((v for k, v in FOE.items() if rank[n - 1].startswith(k)), '3'), n)
                foe.append(C.get((fid, fl), {}).get('Base' + pv, 0))
            if not all(foe): continue
        if not any(base): continue
        spec = ['c', stat.get(p, p), int(u == pv or p in B.FLOAT), curve([k_ * b / (foe[i] if foe else 1) for i, b in enumerate(base)]), curve(ranks)]
        t = skills[s]
        if t in by: by[t].append(spec)      # a skill can hit and also raise a stat
        else: by[t] = spec

    up = {}
    for t, (l, level) in gear.items():
        rows = []
        for quality, i in l:
            if i not in GEAR or not level: continue
            mp, mc, rc = GEAR[i]; base = C.get((str(mc), level), {}).get(mp)
            if base is None: continue
            rows.append([quality, int(base * (1 + C.get((str(rc), 1), {}).get(mp, 0) / 1e4))])
            up[t] = (mp, level)
        if rows:
            mp, level = up[t]
            by[t] = ['g', stat.get(mp, mp), int('Percent' in mp), level, rows, curve([1] + [1 + C.get(('1200', n), {}).get(mp, 0) / 1e4 for n in LV[1:]])]

    pt = json.load(open(os.path.join(HERE, 'pets_stats.json'), encoding='utf-8')); PD = {y['n']: y for y in P3.data()['pets']}
    seen = {}
    for n, i in petid.items():
        if n not in PD: continue
        q0, kind = PD[n]['q'], PD[n]['t']; key = f'{kind}{q0}'
        if key not in seen:
            tree = pm.tree(kind + 1 + 3 * q0, range(1, 11)); pages = []
            for g in (0, 5, 10):
                a = [0] * 14
                for nd, d in tree.items():
                    if d['page'] <= g: a = [x + y * [1, 1.1, 1.2][q0] for x, y in zip(a, pt['pats'][pt['idx'][str(kind)][str(nd)]][-1])]
                pages.append(a)
            # stats in the order of the base table: HP, ATK, DEF, SPD
            seen[key] = [[curve([pt['base'][q0][lv - 1][s] * (1 + p[4 + s]) + p[s] for lv in LV]) for p in pages] for s in range(4)]
        by[pets[n]] = ['p', seen[key], lines(PHIT[n])]
    return dict(lv=LV, cv=cv, by=by)
