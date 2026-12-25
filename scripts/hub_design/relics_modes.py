"""Relic values for packs and each event fight -> relics_modes.json. Bosses run again too, as a control: they must equal the site's relic values.
Packs: up to 6 groups of 2+ monsters from the island's own dungeons. Events: that event's real monsters at the island's level, judged on damage only (their rewards go by damage)."""
import released
import json, os, subprocess, sys, tempfile, sqlite3
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..')); sys.path[:0] = [os.path.join(ROOT, 'scripts'), HERE]; os.chdir(ROOT)
import engine_data, page_data, region_characters, relic_values, tier_page as tp
con = sqlite3.connect('file:' + released.path('data/sxs.db') + '?mode=ro', uri=True)
EVENTS = {'starfrost': [21153], 'conquest': [4101, 4102, 4103, 4104], 'tyrant': [4800], 'invasion': [4801, 4805, 4806, 4807]}      # Crucible of Hieromon: one boss per island, 7000-7006
modes, extra, ROWS14 = {}, set(), []
ONLY = os.environ.get('ONLY')      # rerun one mode and keep the rest


def ADD14(game):
    R = game['role_prop_group']
    for g, sr, cid in ROWS14:
        if isinstance(R, dict): R.setdefault(f'{g}|{sr}', cid)
        elif [g, sr, cid] not in R: R.append([g, sr, cid])



for i in range(8):
    packs, seen = [], set()
    for sid, w in con.execute("select Id,WaveMonsterIds from TbStageInfo where Type='DailyDungeon' and SubRank in (?,?,?) order by Id", tp.ISLANDS[i][2]):
        m = (json.loads(w or '[]') or [[]])[0]; k = tuple(sorted(m))
        if len(m) > 1 and k not in seen: seen.add(k); packs.append(sid)
    n = min(6, len(packs)); assert n, i
    modes[i] = {'packs': dict(stages=[packs[j * len(packs) // n] for j in range(n)]), 'crucible': dict(stages=[7000 + min(i, 6)], dps=1), **{k: dict(stages=v, dps=1) for k, v in EVENTS.items()}}
    extra |= {s for m in modes[i].values() for s in m['stages']}
old = engine_data.boss_stage_ids; engine_data.boss_stage_ids = lambda: old() | extra
page = relic_values._strip(page_data.build()); new = json.loads(json.dumps(engine_data.bundle())); game = json.load(open('engine/data/game.json', encoding='utf-8'))
for k in ('stages', 'monster_groups', 'monster_names', 'skills', 'entities', 'skill_element'):      # add the new monsters, keep every number the engine already has
    if isinstance(game.get(k), dict): game[k] = {**new.get(k, {}), **game[k]}
regs = region_characters.build()
# Crucible bosses use stat group 14, which the engine's own export leaves out: add it at each island's level and rank
need = {}
for i in range(8):
    g_ = regs[str(i)] if str(i) in regs else regs[i]; sr, lv = g_['subrank'], int(g_['level']); cid = con.execute('select LevelPropID from TbRolePropGroupInfo where ID=14 and SubRank=?', (sr,)).fetchone()[0]; need.setdefault(str(cid), set()).add(str(lv)); ROWS14.append([14, sr, cid])
raw = {}
for l in open(released.path('data/level_props.csv'), encoding='utf-8'):
    c0, lv, pr, v = l.split(',')[:4]
    if c0 in need and lv in need[c0]: raw.setdefault(c0, {}).setdefault(lv, {})[pr] = int(v)
for c0, L in raw.items():
    cur = game['curves'].setdefault(c0, dict(props=sorted({p for d in L.values() for p in d}), levels={}))
    for lv, d in L.items(): cur['levels'].setdefault(lv, [d.get(p, 0) for p in cur['props']])
assert set(raw) == set(need), (need, set(raw))
ADD14(game)
for i in range(8): modes[i]['bosses'] = dict(stages=page['islands'][str(i)]['bosses'] if isinstance(page['islands'], dict) else page['islands'][i]['bosses'])
print('missing', [s for s in extra if str(s) not in game['stages']], {i: {k: len(m['stages']) for k, m in x.items()} for i, x in modes.items() if i in (0, 7)})
if isinstance(page['islands'], list): page['islands'] = dict(enumerate(page['islands']))
t = tempfile.mkdtemp(); a, b = os.path.join(t, 'in.json'), os.path.join(HERE, 'relics_modes.json')
old_out = json.load(open(b)) if ONLY else None
if ONLY: modes = {i: {ONLY: x[ONLY], **({'bosses': x['bosses']} if i == 1 else {})} for i, x in modes.items()}
json.dump(dict(page=page, game=game, regions=regs, modes=modes), open(a, 'w')); subprocess.run(['node', os.path.join(HERE, 'relics_modes.mjs'), a, b], check=True)
new = json.load(open(b))
if ONLY:
    for i in old_out: old_out[i][ONLY] = new[i][ONLY]; old_out[i]['bosses'] = new[i].get('bosses', old_out[i]['bosses'])
    new = old_out; json.dump(new, open(b, 'w'))
print('empty values', sum(z is None for i in new for m in new[i] for c in new[i][m].values() for r in c['r'].values() for z in r))
was = relic_values.load()['values']; off = [abs(x - y) for i in new for c, r in new[i]['bosses'].items() for q, v in r['r'].items() if q in was[i]['PvE'].get(c, {}) for x, y in zip(v, was[i]['PvE'][c][q])]
print('control: biggest difference with the boss values we had', max(off), 'over', len(off), 'numbers;', os.path.getsize(b) // 1024, 'KB')
