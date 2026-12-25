"""Every pet in each event's own fight, per island: that event's real monsters, same setup as pets_modes.py. Only damage counts there, so only kill speed is kept. -> pets_events.json
usage: python pets_events.py (all islands in parallel) | python pets_events.py <island>"""
import released
import json, os, sys, subprocess, concurrent.futures as cf
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..')); OUT = os.path.join(HERE, 'pets_events.json')
EVENTS = {'starfrost': [21153], 'crucible': None, 'conquest': [4101, 4102, 4103, 4104], 'tyrant': [4800], 'invasion': [4801, 4805, 4806, 4807]}      # same order as the event list on Relics
if len(sys.argv) < 2:
    def one(i):
        r = subprocess.run([sys.executable, __file__, str(i)], capture_output=True, text=True, encoding='utf-8'); assert r.returncode == 0, r.stderr[-1500:]; return json.loads(r.stdout.splitlines()[-1])
    with cf.ThreadPoolExecutor(4) as ex: r = dict(zip(range(8), ex.map(one, range(8))))
    json.dump(r, open(OUT, 'w'), separators=(',', ':')); print(os.path.getsize(OUT) // 1024, 'KB; control, worst difference with the boss numbers:', {i: x['off'] for i, x in r.items()}); sys.exit()
src = open(os.path.join(HERE, 'pets_modes.py'), encoding='utf-8').read(); a, b_ = src.index("sys.path.insert(0"), src.index("packs, seen = [], set()"); exec(src[a:b_])
sheet = {c: pm.sheet_at(b.character(c)[0], last) for c in CLS}; BOSS = tp.bosses(i); FC = pm.FIRST; QP = (('Purple', 'Boaro'), ('Orange', 'Armopi'), ('Gold', 'Aegiswing'))
old = json.load(open(released.path('data/pet_bundle.json'), encoding='utf-8'))['model']['by_region'][str(i)]; out = dict(ev={}, base={}, off=0)
for k, ids in EVENTS.items():
    spec = []
    for sid in ids or [7000 + min(i, 6)]:
        w, g = b.q("select WaveMonsterIds,MonsterGroupNo from TbStageInfo where Id=?", sid)[0]; spec.append([(b.monster(m, g, 44), 44) for m in json.loads(w)[0]])
    out['ev'][k], out['base'][k] = {}, {}
    for cls in CLS:
        st = sheet[cls]
        if k == 'starfrost':
            pm.SCN[0] = list(BOSS.values()); b0 = pm.run(cls, st, None)
            for p in ('Terragon', 'Kels'): c = pm.own_col(p); out['off'] = max(out['off'], abs(pm.delta(cls, b0, pm.run_best(cls, st, b0, p, level=level))[2] - old[cls]['res'][p][c][2]))
        pm.SCN[0] = spec; p0 = pm.run(cls, st, None); r = {}
        for p in comp.PETS:
            oc = pm.own_col(p); live = comp.PETS[p].get('on') != 'none'; cols = [c for c in pm.COLS if FC[c] >= FC[oc]] if live else [oc]
            r[p] = {c: pm.delta(cls, p0, pm.run_best(cls, st, p0, p, level=level, rank=None if c == oc else FC[c])) for c in cols}
        out['ev'][k][cls] = r; out['base'][k][cls] = {q: pm.delta(cls, p0, pm.stats_only(cls, st, p, 1.0, 0.0, level))[0] for q, p in QP}
print(json.dumps(out))
