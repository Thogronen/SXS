"""What one relic draw is worth per region, with the game's own odds, guarantees, shard counts and duplicate rule. Prints tables. Values: relic_pulls.pw (Power) and relics_modes.json (bosses).
TbRewardRuleInfo 20101-20104 (weights, IndexMininum = guarantee after n draws), TbRandomRewardInfo 512xx (shards per draw), game text (duplicates)."""
import json, random, statistics as st, sys
src = open('relic_pulls.py', encoding='utf-8').read().split('cost={q:')[0]; exec(src)
cost = {q: C['cost'][n] for n, q in enumerate(Q)}; M = json.load(open('relics_modes.json')); LINE = {0: 'Fashi'}
RULE = {'Rare': (['Blue', 'Purple', 'Orange'], [500, 90, 10], [8000, 1200, 200], [10, 250, 2000], 3), 'Epic': (['Purple', 'Orange', 'Gold'], [500, 90, 10], [7600, 1500, 300], [10, 250, 2000], 5),
        'Legendary': (['Orange', 'Gold'], [1200, 100], [7200, 1500], [10, 250], 5), 'Mythic': (['Gold'], [1500], [8500], [10], 5)}
def drawer(badge, by, rng):
    qs, wt, wp, pity, S = RULE[badge]; since = [0] * len(qs); kinds = [('T', k) for k in range(len(qs))] + [('P', k) for k in range(len(qs))]; W = wt + wp; first = True
    while True:
        since = [s + 1 for s in since]; hit = [k for k in range(len(qs)) if since[k] >= pity[k]]
        t, k = ('T', 0) if first else ('T', max(hit)) if hit else rng.choices(kinds, W)[0]; first = False
        if t == 'T': since[k] = 0
        x = rng.choice(by[qs[k]]); yield x, cost[qs[k]][0] if t == 'T' else S
def table(p, i, cls):
    v = M[str(i)]['bosses'][cls]['r']; return {x: ([pw(x, i, k) for k in range(6)], (v.get(str(x)) or [0] * 7)[:6]) for x in G['pools'][p]['relic_ids']}
def run(p, T, badge, N, rng):
    ids = list(T); by = {q: [x for x in ids if A[str(x)]['quality'] == q] for q in Q}; sh = dict.fromkeys(ids, 0); a = b = own = 0; out = [(0, 0, 0)]; seen = {}
    d = drawer(badge, by, rng)
    for n in range(N):
        x, s = next(d); c = cost[A[str(x)]['quality']]; k0 = sum(sh[x] >= z for z in c) - 1; sh[x] += s; k = sum(sh[x] >= z for z in c) - 1
        if k != k0: a += T[x][0][k] - (T[x][0][k0] if k0 >= 0 else 0); b += T[x][1][k] - (T[x][1][k0] if k0 >= 0 else 0)
        if k0 < 0 <= k: own += 1; seen[x] = n + 1
        out.append((a, b, own))
    return out, seen
if __name__ == '__main__':
    N, R = 620, 200; name = [(p['island'], p['name']) for p in G['pools']]
    for i, cls, ps in ((1, 'Shushi', (0, 1)), (3, 'Shushi', (0, 1, 2, 3, 4))):
        for badge in ('Rare', 'Epic', 'Legendary') if i == 3 else ('Rare', 'Epic'):
            print(f'\nlevel cap of {name[(1, 3)[i == 3]][0]}, {badge} badges: Power per pull | boss strength per 10 pulls | relics owned')
            for p in ps:
                T = table(p, i, cls); rng = random.Random(p * 7 + i); r = [run(p, T, badge, N, rng) for _ in range(R)]; f = lambda n, z, w: st.mean(x[0][n + w][z] - x[0][n][z] for x in r) / w
                print('  ', name[p][1].ljust(17), {n: f'{f(n, 0, 20):.0f} | {f(n, 1, 20) * 10:.0f} | {st.mean(x[0][n][2] for x in r):.0f}' for n in (0, 30, 100, 200, 300, 600)})
                if badge == 'Epic':
                    E = [x for x in T if A[str(x)]['quality'] == 'Purple']; got = sorted(x[1].get(e, 9999) for x in r for e in E); print('        one chosen Epic relic: half have it after', got[len(got) // 2], 'pulls, 90% after', got[int(len(got) * .9)], '| best Epic is worth', round(max(T[e][0][0] for e in E)), 'Power, average', round(st.mean(T[e][0][0] for e in E)), '| bosses best', max(T[e][1][0] for e in E), 'avg', round(st.mean(T[e][1][0] for e in E)))
