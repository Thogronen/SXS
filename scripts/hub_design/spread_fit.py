"""Ideal stat spread for the Archmage on Aqualis: a smooth model of 'how much stronger' fitted on spread.mjs samples, then the best mix that good but realistic pieces can have.
python spread_fit.py <folder with spread_samples.json and forge_data.json>  -> spread.json
Assumed pieces: five Divine, level 100, slots at +100; the best second stat; on each piece two wanted lines (all different) and two that are the average of everything; average rolls."""
import json, sys, itertools, os
import numpy as np
W = sys.argv[1]; HERE = os.path.dirname(os.path.abspath(__file__)); J = json.load(open(W + '/spread_samples.json')); D = json.load(open(W + '/forge_data.json')); KS = J['cols']; ix = {k: i for i, k in enumerate(KS)}; mb = J['mb']; ref = np.array([J['ref'][k] for k in KS], float)
LOG = ['Attack', 'MaxHp', 'Defence', 'Speed']; MAS = ['ElementMaster', 'ElementResistance', 'KongFuResistance']; PC = ['CritRatePercent', 'CritPowerPercent', 'BlockPercent', 'BlockAvoidPercent', 'DmgAddPercent', 'DmgReducePercent']
def base(X):
    X = np.atleast_2d(X); c = lambda k: X[:, ix[k]]
    f = [np.log(c(k) / ref[ix[k]]) for k in LOG] + [np.log((1 + c(k) / mb) / (1 + ref[ix[k]] / mb)) for k in MAS] + [(c(k) - ref[ix[k]]) / 1e4 for k in PC]
    crit = lambda r, p: np.log(1 + np.minimum(1, .05 + r / 1e4) * p / 1e4); f.append(crit(c('CritRatePercent'), c('CritPowerPercent')) - crit(ref[ix['CritRatePercent']], ref[ix['CritPowerPercent']])); return np.array(f).T
# more of a stat never hurts, and it may flatten out: per main stat the log of it, once whole and once up to the middle of the samples; only positive weights (coordinate descent), pulled a little to zero
MID = None
def feats(X):
    b = base(X); return np.hstack([b, np.minimum(b[:, :7], MID)])
def fit(X, y, lam=.3):
    F = np.hstack([feats(X), np.ones((len(y), 1))]); s = F.std(0); s[-1] = 1; A = F / s; H = A.T @ A + lam * np.eye(A.shape[1]); q = A.T @ y; w = np.zeros(len(q))
    for _ in range(300):
        for i in range(len(q)): w[i] += (q[i] - H[i] @ w) / H[i, i]; w[i] = w[i] if i == len(q) - 1 else max(0, w[i])
    return (w / s)[:-1], w[-1]
add = lambda o, k, v: o.__setitem__(ix[D['basep'].get(k, k)], o[ix[D['basep'].get(k, k)]] + (D['base'][D['basep'][k]] * v / 1e4 if k in D['basep'] else v)) if D['basep'].get(k, k) in ix else None
U = 1 + D['up'][100]; line = {**D['av2'], **D['avb'], **D['avg']}; MAIN = [('Attack', '1006'), ('Attack', '1506'), ('Defence', '1006'), ('MaxHp', '1006'), ('Speed', '1006')]
SEC = [['Attack', 'Speed', 'ElementMaster'], ['Attack', 'Speed', 'ElementMaster', 'ElementResistance', 'KongFuResistance'], ['MaxHp', 'Defence', 'ElementResistance', 'KongFuResistance'], ['MaxHp', 'Defence', 'ElementResistance', 'KongFuResistance'], ['Attack', 'Speed', 'ElementMaster']]
def sheet(sec, lines, sets, rnd=10):
    o = np.array([D['rest'][k] for k in KS], float)
    for (k, c), z in zip(MAIN, sec): o[ix[k]] += D['cv'][c][k][-1] * 1.8 * U; o[ix[z]] += D['cv'][str(int(c) + 50)][z][-1] * 1.62 * U
    for k in lines: add(o, k, line[k])
    for k in D['kinds']: add(o, k, line[k] * rnd / 20)      # 20 kinds of line, 15 of them count here
    for s in sets:
        for k, v in D['sets'][str(s)][1].items(): add(o, k, v)
    for l, k, v in D['res']: add(o, k, v)
    return o
def best(w, sets):
    val = lambda o: float((feats(o) @ w)[0]); sec = [z[0] for z in SEC]; ls = ['Attack', 'BaseAttackPercent'] * 5
    v = val(sheet(sec, ls, sets))
    while True:
        c = [(sec[:i] + [z] + sec[i + 1:], ls) for i in range(5) for z in SEC[i]] + [(sec, ls[:i] + [k] + ls[i + 1:]) for i in range(10) for k in D['kinds'] if ls.count(k) < 5]
        c += [(a, b) for (a, b1) in c[:19] for b in (ls[:j] + [k] + ls[j + 1:] for j in range(0, 10, 3) for k in D['kinds'] if ls.count(k) < 5)]
        n = max(((val(sheet(a, b, sets)), a, b) for a, b in c), key=lambda t: t[0])
        if n[0] <= v + 1e-6: return v, sec, sorted(ls), sheet(sec, ls, sets)
        v, sec, ls = n
HA = [('MaxHp', 'KongFuResistance'), ('MaxHp', 'MaxHp'), ('KongFuResistance', 'KongFuResistance'), ('ElementResistance', 'ElementResistance')]; NAME = ['HP+KR', 'EM+ATK, HP', 'EM+ATK, KR', 'EM+ATK, ER']      # second stats of helmet and armor, as fought in spread.mjs
if __name__ == '__main__':
    BLD = json.load(open(W + '/spread_builds.json')); out = {}; rng = np.random.default_rng(1); MID = np.median(np.vstack([base(np.array(r, float)[:, :len(KS)])[:, :7] for r in J['A'].values()]), 0)
    for g, rows in J['A'].items():
        R = np.array(rows, float); X, y = R[:, :len(KS)], R[:, -2]; n = len(y); p = rng.permutation(n); pr = np.zeros(n)
        for f in np.array_split(p, 5): m = np.ones(n, bool); m[f] = False; w, c = fit(X[m], y[m]); pr[f] = feats(X[f]) @ w + c
        r2 = 1 - ((y - pr) ** 2).sum() / ((y - y.mean()) ** 2).sum(); w, _ = fit(X, y)
        # damage half: the same everywhere (three Elemental Mastery second stats, Elemental Mastery and ATK lines); helmet and armor: HP + Physical RES unless another pair won clearly
        b = BLD[g]; top = 0
        for a in range(1, 4):
            if b[NAME[a]][0] - b[NAME[top]][0] > 1.5 * max(b[NAME[a]][1] + b[NAME[top]][1], .5): top = a
        h, a = HA[top]; E = 'ElementMaster'; o = sheet([E, E, h, a, E], [E] * 5 + ['Attack'] * 5, (3, 4)); v = float((feats(o) @ w)[0]); one = {k: round(100 * (np.exp(float((feats((lambda q: (add(q, k, line[k]), q)[1])(o.copy())) @ w)[0]) - v) - 1), 1) for k in D['kinds']}
        out[g] = dict(r2=round(r2, 2), sec=[E, E, h, a, E], sheet=[round(x) for x in o], w=[round(float(x), 5) for x in w], line=one); print(g.ljust(10), f'fit {r2:.2f}', h, a, sorted(one.items(), key=lambda x: -x[1])[:8])
    json.dump(dict(cols=KS, ref=[round(x, 1) for x in ref], mid=[round(float(x), 4) for x in MID], fights=out), open(HERE + '/spread.json', 'w')); print(dict(zip(KS, out['packs']['sheet'])))
