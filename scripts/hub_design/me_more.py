"""Everything the profile needs about relics and pets that are not in its example, loaded only when it is needed (me_more.js -> sprites/).
Relics: how each grows (growth_all.py's own rules, run over all of them). Pets: the same, and what each does as main or sub in every kind of fight (p_pets3 data), so Best follows what you really own.
What a relic is worth comes from the Relics page's own file (relic_data.js). Run after growth_all.py or p_pets3's data changes: python me_more.py"""
import json, os, re
HERE = os.path.dirname(os.path.abspath(__file__)); import p_setup as S, p_pets3 as P3
R = open(os.path.join(HERE, 'sprites', 'relic_data.js'), encoding='utf-8').read(); RD = json.loads(R[R.index('{'):R.index(';\nwindow.RELIC_PULL')]); D = P3.data()
S.RELICS = [p['id'] for p in RD['relics']]; full = {p['n']: p for p in D['pets']}; OWN0 = dict(S.OWN)
S.OWN = {**OWN0, **{n: p['c0'] for n, p in full.items() if n not in OWN0}}; S.XP = {**S.XP, **{n: (0, 60) for n in full if n not in S.XP}}
src = open(os.path.join(HERE, 'growth_all.py'), encoding='utf-8').read().replace("    e, ve = q('select EcEntityId,ViewPropEntities from TbSkillInfo where ClassId=?', sid)[0]", "    rw = q('select EcEntityId,ViewPropEntities from TbSkillInfo where ClassId=?', sid)\n    if not rw: return []\n    e, ve = rw[0]").replace("for p in json.loads(a) + json.loads(b) if p in C", "for p in json.loads(a) + json.loads(b) if p in NAME and p in C"); a = src.index('# the same numbers as the cards had so far'); g = {'__file__': os.path.join(HERE, 'growth_all.py'), '__name__': 'x'}
exec(compile(src[:a], 'growth_all.py', 'exec'), g)
P = []; ix = {}
def keep(i): return ix.setdefault(i, len(ix))
rel = {r: [[v[0], v[1], keep(v[2]), keep(v[3])] for v in l] for r, l in g['rel'].items()}
new = [full[n]['id'] for n in full if n not in OWN0]
sk = {16000 + i - 1600: [[h[0], h[1], h[2], keep(h[3]), h[4], keep(h[5]), keep(h[6])] for h in g['sk'][16000 + i - 1600]] for i in new}
P = [g['P'][i] for i in ix]; pg = {k: v for k, v in g['pg'].items()}; lv = {k: v for k, v in g['lv'].items()}
ids = [p['id'] for p in D['pets']]
def grid(T, n): return None if not T else [[[[None if x is None else x[:n] for x in T[str(i)][c][str(p)]] for p in ids] for c, _ in P3.CL] if str(i) in T else None for i in range(8)]
res = [grid(D['res'][0], 3), grid(D['res'][1], 3), None, grid(D['res'][3], 3)]; evr = [grid(t, 1) for t in D['evr']]
out = dict(P=P, rel=rel, pets=[[p['id'], p['n'], p['q'], p['t'], p['c0'], p['skill'], p['text'], p['late'], p['id'] in new] for p in D['pets']], gpet={i: g['pet'][i] for i in new}, sk=sk, lv=lv, pg=pg, res=res, evr=evr, swap=D['swap'], types=['Attack', 'Tank', 'Support'])
txt = 'window.ME_MORE = ' + json.dumps(out, ensure_ascii=False, separators=(',', ':')) + ';\n'; open(os.path.join(HERE, 'sprites', 'me_more.js'), 'w', encoding='utf-8').write(txt)
import math; e = [math.log((1 + x[2] / 100) / (1 + x[0] / 100)) / math.log(1 + x[1] / 100) for i in ('1', '2', '5') for c, _ in P3.CL for v in D['res'][0][i][c].values() for x in v if x and x[1] > 5]
print(len(txt), len(rel), len(P), new, 'exponent', min(e), max(e), [bool(x) for x in D['res']]); x = json.load(open('growth_all.json')); print(all([[q[0], q[1], x['P'][q[2]], x['P'][q[3]]] for q in v] == [[q[0], q[1], P[q[2]], P[q[3]]] for q in rel[int(r)]] for r, v in x['rel'].items()), lv.keys(), x['lv'].keys())
