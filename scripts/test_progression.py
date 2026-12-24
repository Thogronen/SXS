"""Checks for scripts\\progression (state handoff, plan, notices, names). Usage: python scripts\\test_progression.py  (about 30 s, one 30-day run)"""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import planner
import unlocks as U
from progression import State, build_plan, generate_notices
from progression.forecast import run_days
from progression.notices import load_events
from progression.resolver import ShortfallResolver
from progression.words import ERAS

bad = []
def check(name, ok, info=''):
    print(('ok   ' if ok else 'FAIL ') + name, info if not ok else '')
    if not ok: bad.append(name)

runs = run_days(30)
plain = {r['day']: r for r in planner.Planner().run(5)}
plans = {r['day']: build_plan(r['state'], forecast=r['forecast']) for r in runs}
st = {r['day']: r['state'] for r in runs}

check('recording does not change the run', all(r['forecast'].level_end == plain[r['day']]['level'] for r in runs[:5]))
check('level, rank and Bed reach the plan', st[12].level == 70 and st[12].rank == 'Bronze3' and st[12].bed_xp > 1000 and st[12].lost_statues >= 0, st[12])
check('cap known', st[12].level_cap == 70 and st[12].at_level_cap)
check('a push is named on every day that clears a region', all(p['today'].endswith(f"{r['forecast'].push}") for r in runs for p in [plans[r['day']]] if r['forecast'].push))
check('main islands win the headline over side areas', not re.search('Ruins|Vault|Puzzle', ''.join(plans[d]['today'] for d in (5, 6, 7, 8, 9, 10, 12, 13, 14))), [plans[d]['today'] for d in range(5, 15)])
check('every day has a headline, a how and a step', all(p['today'] and p['today_how'] and p['steps'] for p in plans.values()), [d for d, p in plans.items() if not p['steps']])
check('every step and notice says how', all(x['how'] for p in plans.values() for x in p['steps'] + p['notices']))
check('steps are numbered in time order', all([s['n'] for s in p['steps']] == list(range(1, len(p['steps']) + 1)) and [s['by'] for s in p['steps'] if s['by']] == sorted(s['by'] for s in p['steps'] if s['by']) for p in plans.values()))
lists = {d: {x['id'] for x in p['today_list']} for d, p in plans.items()}
check('dailies appear only once unlocked', not lists[1] and 'arena' not in lists[3] and 'arena' in lists[7] and all('ascent' not in l for l in lists.values()), lists)
check('Fantasia Ascent from day 114', 'ascent' in {x['id'] for x in build_plan(State(day=114, level=110, rank='Gold1'))['today_list']})

ev = {(e['name'], i): e for n in ('Lucky Scratch',) for i, e in enumerate(x for x in load_events() if x['name'] == n)}
e = ev[('Lucky Scratch', 0)]
check('Lucky Scratch runs day 22 08:00 to day 29 07:00', (e['start'], e['end']) == (21 * 24 + 8, 28 * 24 + 7), e)
texts = lambda **k: [n.text for n in generate_notices(State(**k))]
check('end notice within a day of the end only', any('Lucky Scratch ends' in t for t in texts(day=28, hour=8)) and any('Lucky Scratch ends' in t for t in texts(day=29, hour=6))
      and not any('Lucky Scratch ends' in t for t in texts(day=27, hour=8) + texts(day=29, hour=7)))
check('Bed notice only when claiming helps', any('Bed' in t for t in texts(level=50, level_cap=60, bed_xp=90, bed_cap_xp=100)) and not any('Bed' in t for t in texts(level=60, level_cap=60, bed_xp=90, bed_cap_xp=100)))
check('no notice repeats a step', not any(n['tone'] != 'red' and n['text'].startswith('Bed') and any(s['id'] == 'bed' for s in p['steps']) for p in plans.values() for n in p['notices']))
eras = {v for k, v in U.db().era_start.items()}
check('era days match the table', all(d in eras for d, n in ERAS if n.endswith('Era')), eras)

res = ShortfallResolver(); s = State(level=70, rank='Bronze3', day=12, cart_stored_hours=3, inv={1: 5e6, 2: 5000}, tools={'Iron Hammer': 2, 'Gold Pickaxe': 2, 'Sand Shovel': 2})
opts = [o for i in (1, 2, 41300, 41301, 42200, 41400, 57) for o in res.resolve(s, i, 1e5)]
check('every way to get an item has a line', len(opts) > 10 and all(o.how and '{' not in o.how for o in opts))
check('no forecast still gives steps', bool(build_plan(s)['steps']))
prof = os.path.join(HERE, '..', 'data', 'megane_lv66_profile.json')
if os.path.exists(prof):
    pp = build_plan(State.from_profile(json.load(open(prof, encoding='utf-8')), server_day=12)); check('works from a profile file', bool(pp['today']) and pp['level'] == 66, pp['today'])

shown = json.dumps([[p[k] for k in ('today', 'today_how', 'steps', 'today_list', 'notices', 'goals')] for p in plans.values()] + [o.how for o in opts])
leak = re.findall(r'(?:Blackiron|Bronze|Silver|Gold|Saint|Legend|Angel)\d|ScratchCard|BingoActivity|ActivePay|Fashi|#\d+|item \d+|\bNone\b', re.sub(r'"(?:id|source)": "[^"]*"', '', shown))
check('no file names or ids in player text', not leak, set(leak))
print('\n' + (f'{len(bad)} FAILED: {bad}' if bad else 'all passed'))
sys.exit(bool(bad))
