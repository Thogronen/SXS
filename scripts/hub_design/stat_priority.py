"""One ranking per class and island: what a step of each stat is worth (stat_worth.json, mean of boss, packs and arena) beside the island's target for it
(stat_data\\profiles.json, the island's region bosses). -> notes\\stat_priority_by_island.md
  python scripts\\hub_design\\stat_priority.py"""
import json, os, statistics
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
W = json.load(open(os.path.join(HERE, 'stat_worth.json'), encoding='utf-8'))
P = json.load(open(os.path.join(HERE, 'stat_data', 'profiles.json'), encoding='utf-8'))['islands']
NAME = dict(ATK='Attack', HP='HP', DEF='DEF', SPD='Speed', dmgAdd='Damage bonus', dmgRed='Damage reduction', crit='Crit Rate', critPow='Crit DMG', critRes='Crit RES', block='Block Rate',
            pierce='Accuracy', blockPow='Block strength', cure='Healing bonus', EM='Elemental Mastery', KM='Physical Mastery', ER='Elemental resistance', KR='Physical resistance', effRate='Effect Rate', effRes='Effect RES')
CLS = dict(Shushi='Sorcerer', Xianzhe='Sage', Huwei='Knight', Doushi='Duelist')
out = ['# Stat priority per class and island (made by scripts\\hub_design\\stat_priority.py)', '',
       'Each number: how much better fights go (%) from one step: 10% more Attack, HP, DEF or Speed, or 5 points of a rate. Model results, not checked in game.', '']
for i, p in enumerate(P):
    q = p['pct']
    out += [f"## {p['name']}", '', f"Targets from this island's bosses: Crit Rate useful up to {100 + 100 * q['CritAvoidPercent']:.0f}%, Block Rate up to {100 + 100 * q['BlockAvoidPercent']:.0f}%, "
            f"Accuracy to cover {100 * q['BlockPercent']:.0f}%, Damage bonus to keep pace {100 * q['DmgReducePercent']:.0f}%.", '', '| Class | Order (worth of one step) |', '|---|---|']
    for c, n in CLS.items():
        t = {}
        for k, v in W.items():
            if k.startswith(f'{i}|{c}|'):
                for s, x in v.items():
                    if isinstance(x, list): t.setdefault(s, []).append(x[0])
        top = sorted(((statistics.mean(v), s) for s, v in t.items()), reverse=True)[:6]
        out.append(f"| {n} | " + ', '.join(f'{NAME[s]} {v:.1f}' for v, s in top) + ' |')
    out.append('')
open(os.path.join(ROOT, 'notes', 'stat_priority_by_island.md'), 'w', encoding='utf-8').write('\n'.join(out))
print('\n'.join(x for x in out if x.startswith(('## ', 'Targets', '| Sorcerer'))))
