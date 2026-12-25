"""The other fights for the Pets board, per island, same setup as pet_model.region_model (your sheet at the island's last rank, pets and skills at its cap). -> pets_modes.json
Packs: groups of 2+ monsters from the island's own dungeons, 8 spread over the list. Arena: 1v1 against the island's four classes at the same strength, Arena rules on, their pets left out.
Events need no run: the bosses, judged on kill speed alone. usage: python pets_modes.py  (all islands in parallel) | python pets_modes.py <island 1-7>"""
import released
import json, os, sys, subprocess, concurrent.futures as cf
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
OUT = os.path.join(HERE, 'pets_modes.json')
CLS = ('Shushi', 'Xianzhe', 'Huwei', 'Doushi')
if len(sys.argv) < 2:
    one = lambda i: json.loads(subprocess.run([sys.executable, __file__, str(i)], capture_output=True, text=True, encoding='utf-8', ).stdout.splitlines()[-1])
    with cf.ThreadPoolExecutor(8) as ex: r = dict(zip(range(0, 8), ex.map(one, range(0, 8))))
    json.dump(r, open(OUT, 'w'), separators=(',', ':')); print(os.path.getsize(OUT), {i: x['groups'] for i, x in r.items()}, 'worst difference with the boss tiers we had:', {i: x['off'] for i, x in r.items()}); sys.exit()

sys.path.insert(0, os.path.join(ROOT, 'scripts')); os.chdir(ROOT)
import pet_model as pm
b, tp, comp = pm.b, pm.tp, pm.comp
i = int(sys.argv[1]); last = tp.ISLANDS[i][2][2]
CLS = tp.lines_at(i)      # Verdantglade has Mage and Warrior, the Arena opens on Cinder Ridge
level, sk = b.q("select max(PetLevel), max(SkillLevel) from TbSystemLevelLimitInfo where SubRank=?", last)[0]
pm.region_curves(last); pm.SKL[0] = sk; pm.GS[0] = 1.0
packs, seen = [], set()
for sid, w, g in b.q("select Id,WaveMonsterIds,MonsterGroupNo from TbStageInfo where Type='DailyDungeon' and SubRank in (?,?,?) order by Id", *tp.ISLANDS[i][2]):
    if not w or not json.loads(w): continue
    m = json.loads(w)[0]; k = tuple(sorted(m))
    if len(m) > 1 and k not in seen: seen.add(k); packs.append((sid, m, g))
assert packs, i
n = min(8, len(packs)); packs = [packs[j * len(packs) // n] for j in range(n)]
SPEC = [[(b.monster(m, g, 44), 44) for m in ms] for _, ms, g in packs]
sheet = {c: pm.sheet_at(b.character(c)[0], last) for c in CLS}
BOSS = tp.bosses(i)
FC = pm.FIRST; QP = (('Purple', 'Boaro'), ('Orange', 'Armopi'), ('Gold', 'Aegiswing'))


def arena(cls, name, rank=None, mode=None):
    pet = None if not name else dict(name=name, level=level, rank=rank, skl=sk, share=1.0, gs=1.0, flat=comp.FLAT[0], buff=pm.BUFF[0] or 0, subs=[], apt=None, mode=mode or ("stats" if comp.PETS[name].get("on") == "none" else "main"))
    return [tuple(x) for x in pm._ask(dict(op="petrun", cls=cls, stats=sheet[cls], arena=True, fights=[dict(opp=c, stats=sheet[c]) for c in CLS], pet=pet))]


out = dict(groups=len(packs), packs={}, arena={}, base={'packs': {}, 'arena': {}, 'events': {}}, off=0)
old = json.load(open(released.path('data/pet_bundle.json'), encoding='utf-8'))['model']['by_region'][str(i)]
for cls in CLS:
    st = sheet[cls]
    pm.SCN[0] = list(BOSS.values()); b0 = pm.run(cls, st, None)      # control: the boss numbers must come out as in the bundle
    for p in ('Terragon', 'Kels', 'Nyxarchon'):
        c = pm.own_col(p); out['off'] = max(out['off'], abs(pm.delta(cls, b0, pm.run_best(cls, st, b0, p, level=level))[2] - old[cls]['res'][p][c][2]))
    out['base']['events'][cls] = {q: pm.delta(cls, b0, pm.stats_only(cls, st, p, 1.0, 0.0, level))[0] for q, p in QP}      # kill speed %
    pm.SCN[0] = SPEC; p0, a0 = pm.run(cls, st, None), arena(cls, None) if i else None
    rp, ra = {}, {}
    for p in comp.PETS:
        oc = pm.own_col(p); live = comp.PETS[p].get("on") != "none"
        cols = [c for c in pm.COLS if FC[c] >= FC[oc]] if live else [oc]
        rk = lambda c: None if c == oc else FC[c]
        rp[p] = {c: pm.delta(cls, p0, pm.run_best(cls, st, p0, p, level=level, rank=rk(c))) for c in cols}
        if i: ra[p] = {c: pm.delta(cls, a0, arena(cls, p, rk(c))) for c in cols}
    out['packs'][cls], out['arena'][cls] = rp, ra
    out['base']['packs'][cls] = {q: pm.delta(cls, p0, pm.stats_only(cls, st, p, 1.0, 0.0, level))[2] for q, p in QP}
    if i: out['base']['arena'][cls] = {q: pm.delta(cls, a0, arena(cls, p, mode="stats"))[2] for q, p in QP}
print(json.dumps(out))
