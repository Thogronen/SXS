"""Build search on top of the fast engine.

    from search import recommend
    result = recommend(character, mode="fast")        # character: engine.default_character() format

Scores are exactly the reference's: per stage the mean damage over seeds, then the geometric mean over the stages of
a group (grid4.table).  Search shortcuts, each checked against the exhaustive table (notes\\sim_fast.md):
  1. SCREEN: log-score of a four-skill set is almost additive in its skills (an additive fit from 60 random sets put the true best in its predicted top 20), so
     score a small random sample of sets and fit  log(score) ~ sum of skill effects  per group.
  2. FINALISTS: the best predicted K sets per group get the full evaluation (reference seeds and turns).
  3. ORDER: all 24 slot orders of the winners, a few seeds.
  4. CHARMS: every single charm swap against the winner (as grid5 did), greedy rounds until no gain.
mode "exact" scores every set (the reference's 1,820 sets), still with the fast fight.
"""
import itertools, math, random, time, sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E

POOL = ["Energy Burst", "Blazing Fire Ring", "Fiery Star Trail", "Light of Dawn", "Flame Jet", "Cyclone", "Lightning Chain",
        "Flickering Stars", "Fireball", "Wind's Delight", "Water Assault", "Iron Thorn", "Water Shot", "Ice Spike",
        "Frosty Nova", "Tempest Sphere"]
EQUIPPED_CHARMS = ["Lightning Mystery", "Unstable Aura", "Elemental Mystery", "Mana Surge"]
ALL_CHARMS = EQUIPPED_CHARMS + ["Raging Wildfire", "Void Bubble", "Elemental Harmony", "Wind's Shadow", "Heart of Flame",
                                "Tough Soul", "Elemental Body", "Gale Shield", "Insight", "Curse Resonance"]
GROUPS = {"packs": ("farm wolves", "farm rider pack", "slime boss pack"), "bosses": ("Golem", "Geocrusher")}
GROUP_SEEDS = {"packs": 2, "bosses": 1}       # the reference's exhaustive run
MODES = {   # sample = sets screened per pool skill, keep = finalists per group, seeds = finalist seed multiplier,
            # screen_turns = fight length while screening, order = "all" 24 orders or "swap" neighbour search,
            # charm_screen = stages used to screen swaps (None = all), verify = swaps re-run on all stages
    "quick":    dict(sample=2.0, keep=6,  seeds=1, screen_turns=8, order="swap", order_seeds=1, order_top=1, charm_seeds=1, charm_screen=1, verify=3, rounds=1),
    "fast":     dict(sample=3.5, keep=14, seeds=1, screen_turns=12, order="all", order_seeds=2, order_top=1, charm_seeds=2, charm_screen=None, verify=3, rounds=2),
    "thorough": dict(sample=6,   keep=40, seeds=2, screen_turns=12, order="all", order_seeds=4, order_top=2, charm_seeds=4, charm_screen=None, verify=3, rounds=3),
}


def gmean(xs):
    return math.exp(sum(math.log(max(x, 1e-9)) for x in xs) / len(xs))


def jobs_for(orders, charms, stages, seeds, turns=12, seed0=100):
    return [(o, list(charms), s, seed0 + k, turns) for o in orders for s in stages for k in range(seeds)]


def fold(jobs, res):
    """{(charms, order): score}: mean damage over seeds per stage, geometric mean over stages."""
    acc = {}
    for j, r in zip(jobs, res):
        acc.setdefault((tuple(j[1]), j[0]), {}).setdefault(j[2], []).append(r[0])
    return {k: gmean([sum(v) / len(v) for v in d.values()]) for k, d in acc.items()}


COST = {"slime boss pack": 45, "farm wolves": 22, "Golem": 22, "farm rider pack": 19, "Geocrusher": 12}


def batch(eng, requests):
    """Run several requests in ONE pool call (no idle workers between groups). request = (key, orders, charms, stages, seeds, turns).
    Returns {key: {(charms, order): score}}."""
    jobs, owner = [], []
    for key, orders, charms, stages, seeds, turns in requests:
        js = jobs_for(orders, charms, stages, seeds, turns)
        jobs += js; owner += [key] * len(js)
    idx = sorted(range(len(jobs)), key=lambda i: -COST.get(jobs[i][2], 20) * jobs[i][4])     # big fights first
    res = eng.run([jobs[i] for i in idx], chunksize=3)
    out = {}
    for i, r in zip(idx, res):
        out.setdefault(owner[i], ([], []))[0].append(jobs[i]); out[owner[i]][1].append(r)
    return {k: fold(*v) for k, v in out.items()}


def recommend(character=None, pool=None, charms=None, charm_pool=None, groups=None, mode="fast", engine=None,
              workers=None, seed=1, verbose=False):
    """Best four-skill set, slot order and charms per stage group.

    character  engine.default_character() style dict (stats, ranks, relic delta, monster level)
    pool       names of owned techniques;  charms  the four equipped charms;  charm_pool  all owned charms
    groups     {label: [stage names]} (default: farm packs, bosses)
    mode       quick | fast | thorough | exact
    """
    t0 = time.time(); T = {}
    pool = pool or POOL; charms = list(charms or EQUIPPED_CHARMS); charm_pool = charm_pool or ALL_CHARMS
    groups = groups or GROUPS
    own = engine is None
    eng = engine or E.Engine(character, workers)
    f0 = eng.fights
    ids = eng.ids; rng = random.Random(seed); names = {v: k for k, v in ids.items()}
    P = MODES.get(mode, MODES["fast"]); exact = mode == "exact"
    T["startup"] = time.time() - t0
    def lap(name, t):
        T[name] = T.get(name, 0) + time.time() - t
    gs = {lab: (GROUP_SEEDS.get(lab, 1) * (1 if exact else P["seeds"])) for lab in groups}
    allsets = [tuple(ids[x] for x in c) for c in itertools.combinations(pool, 4)]
    n = len(pool)
    try:
        # 1. screen (or score everything): every group in one pool call
        t = time.time()
        if exact:
            sample = allsets
            res = batch(eng, [(lab, sample, charms, st, gs[lab], 12) for lab, st in groups.items()])
            final = {lab: {o: v for (c, o), v in r.items()} for lab, r in res.items()}
            lap("sets", t)
        else:
            m = min(len(allsets), max(int(P["sample"] * n), n + 8))
            sample = rng.sample(allsets, m)
            res = batch(eng, [(lab, sample, charms, st, 1, P.get("screen_turns", 12)) for lab, st in groups.items()])
            ix = {ids[x]: i for i, x in enumerate(pool)}
            def feat(s):
                v = np.zeros(n + 1); v[0] = 1
                for i in s: v[1 + ix[i]] = 1
                return v
            X = np.array([feat(s) for s in sample]); Xall = np.array([feat(s) for s in allsets])
            tops = {}
            for lab in groups:
                sc = {o: v for (c, o), v in res[lab].items()}
                y = np.log([sc[s] for s in sample])
                w = np.linalg.solve(X.T @ X + 1e-3 * np.eye(n + 1), X.T @ y)
                pr = Xall @ w
                tops[lab] = [allsets[i] for i in np.argsort(-pr)[:P["keep"]]]
            lap("screen", t); t = time.time()
            res = batch(eng, [(lab, tops[lab], charms, st, gs[lab], 12) for lab, st in groups.items()])
            final = {lab: {o: v for (c, o), v in r.items()} for lab, r in res.items()}
            lap("finalists", t)
        ranked = {lab: sorted(final[lab], key=lambda s: -final[lab][s]) for lab in groups}
        # 2. slot order of the best set(s)
        t = time.time()
        osd = 4 if exact else P["order_seeds"]
        order, osc = {}, {}
        if exact or P["order"] == "all":
            res = batch(eng, [((lab, k), list(itertools.permutations(base)), charms, groups[lab], osd, 12)
                              for lab in groups for k, base in enumerate(ranked[lab][:P["order_top"]])])
            for (lab, k), r in res.items():
                o = max(r, key=lambda c: r[c])
                if lab not in order or r[o] > osc[lab]:
                    order[lab], osc[lab] = o[1], r[o]
        else:                                    # neighbour search: all six swaps, keep a gain over 1%, once more
            cur_o = {lab: ranked[lab][0] for lab in groups}
            base = batch(eng, [(lab, [cur_o[lab]], charms, groups[lab], osd, 12) for lab in groups])
            osc = {lab: list(r.values())[0] for lab, r in base.items()}
            seen = {lab: {cur_o[lab]} for lab in groups}
            for rnd in range(2):
                reqs = []
                for lab in groups:
                    nb = []
                    for i, j in itertools.combinations(range(4), 2):
                        o = list(cur_o[lab]); o[i], o[j] = o[j], o[i]; o = tuple(o)
                        if o not in seen[lab]: nb.append(o); seen[lab].add(o)
                    reqs.append((lab, nb, charms, groups[lab], osd, 12))
                res = batch(eng, reqs)
                for lab, r in res.items():
                    o = max(r, key=lambda c: r[c])
                    if r[o] > osc[lab] * 1.01:
                        cur_o[lab], osc[lab] = o[1], r[o]
            order = cur_o
        lap("order", t)
        # 3. charm swaps, greedy rounds (a round only continues for groups that gained more than 1%)
        t = time.time(); cs = P["charm_seeds"]
        cur = {lab: list(charms) for lab in groups}
        ref = batch(eng, [(lab, [order[lab]], charms, groups[lab], cs, 12) for lab in groups])
        ref = {lab: list(r.values())[0] for lab, r in ref.items()}; base_sc = dict(ref); swaps = {}
        active = set(groups)
        for rnd in range(P["rounds"]):
            reqs, alts = [], {}
            for lab in active:
                stg = groups[lab][:P["charm_screen"]] if P["charm_screen"] else groups[lab]
                alts[lab] = [tuple(c if j == i else cur[lab][j] for j in range(4)) for i in range(4) for c in charm_pool if c not in cur[lab]]
                reqs += [((lab, a), [order[lab]], list(a), stg, cs, 12) for a in alts[lab]]
            res = batch(eng, reqs)
            short = {lab: sorted(alts[lab], key=lambda a: -res[(lab, a)][(a, order[lab])])[:P["verify"]] for lab in active}
            if P["charm_screen"] or True:      # verify the leaders on every stage of the group
                v = batch(eng, [((lab, a), [order[lab]], list(a), groups[lab], cs, 12) for lab in active for a in short[lab]])
            nxt = set()
            for lab in active:
                tot = {a: v[(lab, a)][(a, order[lab])] for a in short[lab]}
                bestk = max(tot, key=lambda k: tot[k])
                if rnd == 0:
                    swaps[lab] = sorted(tot.items(), key=lambda kv: -kv[1])[:3]
                if tot[bestk] > ref[lab] * 1.01:
                    cur[lab], ref[lab] = list(bestk), tot[bestk]; nxt.add(lab)
            active = nxt
            if not active: break
        lap("charms", t)
        out = {}
        for lab in groups:
            out[lab] = dict(
                best_set=[names[i] for i in ranked[lab][0]],
                top_sets=[([names[i] for i in s], final[lab][s]) for s in ranked[lab][:5]],
                order=[names[i] for i in order[lab]], order_score=osc[lab],
                charms=cur[lab], charm_gain=ref[lab] / base_sc[lab] - 1,
                first_swaps=[(list(k), v / base_sc[lab] - 1) for k, v in swaps[lab]],
                score=ref[lab])
    finally:
        T["total"] = time.time() - t0
        fights = eng.fights - f0
        if own:
            eng.close()
    return dict(groups=out, timing=T, fights=fights, mode=mode)


def show(r):
    print("mode %s: %.1f s, %d fights   %s" % (r["mode"], r["timing"]["total"], r["fights"],
          "  ".join("%s %.1fs" % (k, v) for k, v in r["timing"].items() if k != "total")))
    for lab, g in r["groups"].items():
        print("== %s: set %s | order %s" % (lab, " + ".join(g["best_set"]), " > ".join(g["order"])))
        print("   charms %s (%+.1f%% vs equipped)  score %.0f" % (" / ".join(g["charms"]), 100 * g["charm_gain"], g["score"]))


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(); ap.add_argument("--mode", default="fast"); ap.add_argument("--workers", type=int, default=None)
    a = ap.parse_args()
    show(recommend(mode=a.mode, workers=a.workers))
