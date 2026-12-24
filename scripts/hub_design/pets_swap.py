"""What a pet's stats alone are worth in the main slot, a support slot (50%) and on the bench (20%), per fight, island, class and rarity: [kills faster %, lasts longer %].
Same fights and sheet as pets_modes.py. Used for 'what changes if I make this my main'. -> pets_swap.json   usage: python pets_swap.py"""
import json, os, sys, subprocess, concurrent.futures as cf
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
if len(sys.argv) < 2:
    def one(i):
        r = subprocess.run([sys.executable, __file__, str(i)], capture_output=True, text=True, encoding='utf-8')
        if r.returncode: raise SystemExit(r.stderr[-1500:])
        return json.loads(r.stdout.splitlines()[-1])
    with cf.ThreadPoolExecutor(8) as ex: r = dict(zip(range(0, 8), ex.map(one, range(0, 8))))
    json.dump(r, open(os.path.join(HERE, 'pets_swap.json'), 'w'), separators=(',', ':')); print({i: x['off'] for i, x in r.items()}, r[1]['boss']['Shushi']); sys.exit()
sys.path.insert(0, os.path.join(ROOT, 'scripts')); os.chdir(ROOT)
import pet_model as pm
b, tp, comp = pm.b, pm.tp, pm.comp
i = int(sys.argv[1]); last = tp.ISLANDS[i][2][2]; CLS = ('Shushi', 'Xianzhe', 'Huwei', 'Doushi')
CLS = tp.lines_at(i)
level, sk = b.q("select max(PetLevel), max(SkillLevel) from TbSystemLevelLimitInfo where SubRank=?", last)[0]
pm.region_curves(last); pm.SKL[0] = sk; pm.GS[0] = 1.0
packs, seen = [], set()
for sid, w, g in b.q("select Id,WaveMonsterIds,MonsterGroupNo from TbStageInfo where Type='DailyDungeon' and SubRank in (?,?,?) order by Id", *tp.ISLANDS[i][2]):
    if not w or not json.loads(w): continue
    m = json.loads(w)[0]; k = tuple(sorted(m))
    if len(m) > 1 and k not in seen: seen.add(k); packs.append((sid, m, g))
n = min(8, len(packs)); packs = [packs[j * len(packs) // n] for j in range(n)]
SPEC = [[(b.monster(m, g, 44), 44) for m in ms] for _, ms, g in packs]; BOSS = list(tp.bosses(i).values())
sheet = {c: pm.sheet_at(b.character(c)[0], last) for c in CLS}
ref = json.load(open(os.path.join(HERE, 'pets_modes.json')))[str(i)]['base']
def arena(cls, name, share=1.0):
    pet = None if not name else dict(name=name, level=level, rank=None, skl=sk, share=share, gs=1.0, flat=comp.FLAT[0], buff=pm.BUFF[0] or 0, subs=[], apt=None, mode="stats")
    return [tuple(x) for x in pm._ask(dict(op="petrun", cls=cls, stats=sheet[cls], arena=True, fights=[dict(opp=c, stats=sheet[c]) for c in CLS], pet=pet))]
out = dict(off=0, boss={}, pack={}, arena={})
QP = ('Boaro', 'Armopi', 'Aegiswing')
for c in CLS:
    for key, scn in (('boss', BOSS), ('pack', SPEC)):
        pm.SCN[0] = scn; p0 = pm.run(c, sheet[c], None)
        out[key][c] = [[pm.delta(c, p0, pm.stats_only(c, sheet[c], p, s, 0.0, level)) for s in (1.0, .5, .2)] for p in QP]
    if i: a0 = arena(c, None); out['arena'][c] = [[pm.delta(c, a0, arena(c, p, s)) for s in (1.0, .5, .2)] for p in QP]
    for q, name in enumerate(('Purple', 'Orange', 'Gold')):       # control: main-slot numbers must match the ones already in use
        out['off'] = max(out['off'], abs(out['boss'][c][q][0][0] - ref['events'][c][name]), abs(out['pack'][c][q][0][2] - ref['packs'][c][name]), *([abs(out['arena'][c][q][0][2] - ref['arena'][c][name])] if i else []))
print(json.dumps(out))
