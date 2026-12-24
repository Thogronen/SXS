"""Inputs for stat_worth.mjs -> scripts\\hub_design\\stat_data\\ (profiles.json + rules_surv.json). Read-only: database, level curves and sim_port\\data\\sxs_sim_scen.json.

Per island: the secondary stats (crit, block, Accuracy, crit resist, damage cuts, masteries, effect hit / resist) of the monsters that are really on that island
(its region bosses, at the region's level and rank), written as ratios so they can be put on the fight engine's test monsters. Per class line and island: class bonuses.
  python scripts\\hub_design\\stat_data.py            (also re-extracts the fight rules, every skill at Legendary)"""
import csv, json, os, re, sqlite3, statistics, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..')); OUT = os.path.join(HERE, 'stat_data'); os.makedirs(OUT, exist_ok=True)
sys.dont_write_bytecode = True; sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import battle_sim as bs
con = sqlite3.connect('file:' + os.path.join(ROOT, 'data', 'sxs.db') + '?mode=ro', uri=True)
ISL = json.load(open(os.path.join(ROOT, 'data', 'region_characters.json')))['islands']
REGIONS = list(csv.DictReader(open(os.path.join(ROOT, 'data', 'entities', 'region_requirements.csv'), encoding='utf-8-sig')))
PCT = ['CritRatePercent', 'CritAvoidPercent', 'CritPowerPercent', 'BlockPercent', 'BlockAvoidPercent', 'BlockValuePercent', 'DmgAddPercent', 'DmgReducePercent', 'PlayerDmgAddScale',
       'PlayerDmgReduceScale', 'MonsterDmgAddScale', 'MonsterDmgReduceScale', 'PlayerSkillDmgReduceScale', 'ProSkillDmgReduceScale']
RATIO = {'ElementMaster': 'BaseElementMaster', 'ElementResistance': 'BaseElementResistance', 'KongFuMaster': 'BaseKongFuMaster', 'KongFuResistance': 'BaseKongFuResistance',
         'EffectRate': 'BaseEffectRate', 'EffectDodge': 'BaseEffectDodge'}
for e in ('Wind', 'Water', 'Fire', 'Light', 'Dark'):
    RATIO[e + 'DamageAdd'] = 'BaseElementReduce'; RATIO[e + 'DamageReduce'] = 'BaseElementAdd'

def monster_stats(mid, group, level, sub):
    g = con.execute('select PropCfg from TbMonsterGroupInfo where MonsterId=? order by abs(GroupNo-?)', (mid, group)).fetchone()
    if not g: return None
    cfg = json.loads(g[0]); lp = con.execute('select LevelPropID from TbRolePropGroupInfo where ID=? and SubRank=?', (cfg['PropGroupId'], sub)).fetchone()
    if not lp: return None
    return {p: v * cfg['PropFactors'].get(p, 0) / 10000 for p, v in bs.curve(lp[0], level).items()}

def profile(i):
    x = ISL[str(i)]; seen, rows = set(), []
    for r in REGIONS:
        if r['map'] != x['map'] or not r['bosses']: continue
        for kind, sid in re.findall(r'(\w+Monster)\d+ stage (\d+)', r['bosses']):
            if kind == 'GodMonster' or sid in seen: continue
            seen.add(sid); st = con.execute('select WaveMonsterIds, MonsterGroupNo from TbStageInfo where Id=?', (int(sid),)).fetchone()
            for mid in set(json.loads(st[0])[0]):
                s = monster_stats(mid, st[1], x['level'], x['subrank'])
                if s and s.get('MaxHp'): rows.append(s)
    med = lambda f: round(statistics.median(f(s) for s in rows), 4)
    out = dict(n=len(rows), level=x['level'], subrank=x['subrank'], name=x['island_name'], pct={k: med(lambda s: s.get(k, 0)) for k in PCT}, ratio={k: med(lambda s: s.get(k, 0) / max(1, s.get(b, 0))) for k, b in RATIO.items()})
    out['raw'] = {k: med(lambda s: s.get(k, 0)) for k in ('MaxHp', 'Attack', 'Defence', 'Speed')}; out['player'] = x['stats']; out['cr'] = x['cr']
    return out

def classes():
    P = {p: (r, pre) for p, r, pre in con.execute('select Profession,Rank,PrePro from TbProfessionBaseInfo')}
    ST = {r[0]: [float(v or 0) for v in r[1:]] for r in con.execute('select internal_name, base_hp_pct, base_atk_pct, base_def_pct, base_spd_pct, block_pct, crit_pct, block_pierce_pct, crit_res_pct, cure_add_pct from decoded_class_stats')}
    def line(c):
        o = []
        while c in P and c != 'None': o.append(c); c = P[c][1]
        return o[::-1]
    ends = {b: line(t) for t in P if P[t][0] == max(v[0] for v in P.values()) for b in line(t)[1:2]}
    out = {}
    for i in range(8):
        for c in ('Shushi', 'Xianzhe', 'Huwei', 'Doushi'):
            name = ends[c][i] if i else ('Fashi' if c in ('Shushi', 'Xianzhe') else 'Zhanshi'); st = ST[name]
            out[f'{i}|{c}'] = dict(cls=name, job=f'{i}|{name if not i else c}', main=dict(zip(('MaxHp', 'Attack', 'Defence', 'Speed'), [v / 100 for v in st[:4]])),
                                   add=dict(zip(('BlockPercent', 'CritRatePercent', 'BlockAvoidPercent', 'CritAvoidPercent', 'CureAddPercent'), [v / 100 for v in st[4:]])))
    return out

if __name__ == '__main__':
    C = classes(); json.dump(dict(islands=[profile(i) for i in range(8)], classes=C), open(os.path.join(OUT, 'profiles.json'), 'w'), indent=0)
    env = dict(os.environ, SXS_RANK='6', SXS_SIM_DATA=os.path.join(ROOT, 'sim_port', 'data', 'sxs_sim_scen.json'), RULES_OUT=OUT, PYTHONDONTWRITEBYTECODE='1')
    subprocess.run([sys.executable, os.path.join(ROOT, 'sim_port', 'rules', 'extract_rules.py')], env=env, check=True, stdout=subprocess.DEVNULL)
    # each class's Techniques and Charms (its own and those of the classes before it) that the engine can play, for the play-style search
    R = json.load(open(os.path.join(OUT, 'rules_surv.json'), encoding='utf-8')); P = {p: (json.loads(s or '[]'), pre) for p, s, pre in con.execute('select Profession, Skills, PrePro from TbProfessionBaseInfo')}
    def up(c): return (up(P[c][1]) if P[c][1] in P and P[c][1] not in (c, 'None') else []) + P[c][0]
    ids = {c: list(dict.fromkeys(str(s) for s in up(c))) for c in {v['cls'] for v in C.values()}}
    json.dump({c: dict(skills=[s for s in v if s in R['skills'] and not R['skills'][s].get('noop')], charms=[s for s in v if s in R['charms'] and not R['charms'][s].get('noop')]) for c, v in ids.items()}, open(os.path.join(OUT, 'pools.json'), 'w'))
    for p in json.load(open(os.path.join(OUT, 'profiles.json')))['islands']:
        q, r = p['pct'], p['ratio']
        print('%-12s lv%-4d n=%-3d crit %.3f critRes %.3f block %.3f acc %.3f dmgRed %.3f+%.3f EM %.2f ERes %.2f KRes %.2f effRate %.2f effRes %.2f' % (
            p['name'], p['level'], p['n'], q['CritRatePercent'], q['CritAvoidPercent'], q['BlockPercent'], q['BlockAvoidPercent'], q['DmgReducePercent'], q['PlayerDmgReduceScale'],
            r['ElementMaster'], r['ElementResistance'], r['KongFuResistance'], r['EffectRate'], r['EffectDodge']))
