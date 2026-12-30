"""The day-by-day plan for a new account, cut down to what the home shows: one row per day -> plan_days.json. Run again when the plan is renewed.
Reads captures/new_account_plan.json (scripts/year.py; an invented new account, nobody's own) and stops at the first day that needs something not released.
Row: level, rank (0 = No Rank), how many numbered areas are open after the first, gear level, skill slot level, Fantomon level, Fantomons summoned, prayers."""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); sys.path[:0] = [HERE, os.path.join(ROOT, 'scripts')]
import newstart
from year_calc.tables import M, SUB


def rows():
    j = json.load(open(os.path.join(ROOT, 'captures', 'new_account_plan.json'), encoding='utf-8')); L = j['levels']; top = newstart.ladder()
    if j['base'].get('day') != 1: raise SystemExit('this is not the plan of a new account')
    isl = json.load(open(os.path.join(HERE, 'map_data.json'), encoding='utf-8'))['isl']; at = {a['n']: k for k, a in enumerate([a for x in isl for a in x['areas'].values() if re.fullmatch(re.escape(x['n']) + ' [IVX]+', a['n'])])}
    # the plan's own order of regions (year_calc/systems/region.py)
    order = sorted((r for r in M['regions'] if r['sub'] in SUB), key=lambda r: (SUB[r['sub']], M['maps'].index(r['map']), r['rcmd'] or 0, r['limit'], r['r'])); far, m = [0], 0
    for r in order: m = max(m, at.get(r['name'], 0)); far.append(m)
    out = []
    for d in range(len(j['days'])):
        v = lambda n: L[n][d]
        if v('rank') > len(top) or v('level') > top[-1]['lv']: break
        out.append([v('level'), v('rank') - 1, far[v('region')], v('gear'), v('skill'), v('pet'), v('pet_gacha') * 10, v('prayer') * 10])
    return out


if __name__ == '__main__':
    r = rows(); json.dump(r, open(os.path.join(HERE, 'plan_days.json'), 'w'), separators=(',', ':')); print(len(r), 'days'); print(*[(i + 1, r[i]) for i in (0, 1, 3, 6, 11, 20, 60, 113, 213) if i < len(r)], sep='\n')
