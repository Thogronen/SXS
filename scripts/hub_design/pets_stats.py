"""Pet stats for the Upgrades tab: stats per level and rarity (TbPetInfo.LevelPropId curves), and what every level of every aptitude point adds (TbPetAbilityPropInfo). -> pets_stats.json
Pet = (level stats + points) x (1 + points in %) x slot (Main 100%, Support 50%, not in the team 20%: PetUtils.GetPetPropChangeFactor)."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'scripts')); os.chdir(ROOT)
import pet_model as pm
ST = ('MaxHp', 'Attack', 'Defence', 'Speed'); EX = ('DmgAddPercent', 'DmgReducePercent', 'CritRatePercent', 'CritAvoidPercent', 'BlockPercent', 'BlockAvoidPercent')
base = [[[round(pm.lp(c, l).get(s, 0)) for s in ST] for l in range(1, 251)] for c in (5080, 5081, 5082)]
pats, idx, worst = [], {}, 0
for t in range(3):
    trees = [pm.tree(t + 1 + 3 * q, range(1, 11)) for q in range(3)]
    for q in (1, 2): assert {n: (d['next'], d['page'], [x[0] for x in d['levels']]) for n, d in trees[q].items()} == {n: (d['next'], d['page'], [x[0] for x in d['levels']]) for n, d in trees[0].items()}, 'tree shape or cost differs by rarity'
    left = {k for d in trees[0].values() for _, f, p in d['levels'] for k in f} - set(ST) - set(EX); assert not left, left      # no stat may be dropped
    idx[t] = {}
    for n, d in trees[0].items():
        row = [[round(f.get(s, 0), 4) for s in ST] + [round(p.get(s, 0), 5) for s in ST] + [round(f.get(s, 0), 5) for s in EX] for _, f, p in d['levels']]
        assert len(row) == 10
        for q, m in ((1, 1.1), (2, 1.2)):
            for l, (_, f, p) in enumerate(trees[q][n]['levels']):
                for a, b in zip(row[l], [f.get(s, 0) for s in ST] + [p.get(s, 0) for s in ST] + [f.get(s, 0) for s in EX]): worst = max(worst, abs(a * m - b) / max(1, abs(b)))
        if row not in pats: pats.append(row)
        idx[t][n] = pats.index(row)
opener = {d['up'] - 1: n for n, d in pm.tree(4, range(1, 11)).items() if d['up']}
json.dump(dict(base=base, pats=pats, idx=idx, opener=opener, ex=EX), open(os.path.join(HERE, 'pets_stats.json'), 'w'), separators=(',', ':'))
print('patterns', len(pats), 'size', os.path.getsize(os.path.join(HERE, 'pets_stats.json')), 'worst rarity scale error', worst, opener, pats[0][9], [p[9] for p in pats if any(p[9][8:])][:3])
