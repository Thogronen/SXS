"""The saved day-by-day plan and the Rust search that improves it (sim_port/rust, bin year_plan).

`write_model` puts everything the playback reads into one file, `Search` runs plans through it. frame.py `play` stays the
reference: planner/yplay.rs gives the same Power on every day (scripts/year_parity.py checks it)."""
import json, os, random, subprocess, sys, tempfile
from . import strength as S
from .systems import region as R
from .tables import DAWN, GEM_T1, M, PACT, SHARD_VOUCHER, STAND_IN, WORTH, late_pools, pact

EXE = os.path.join(os.path.dirname(S.EXE), "year_plan.exe")
SMALL = 5e-4                # 0.05% average Power: a step that gains less is the last (SMALL in year_plan.rs)
PERIODS = ("daily", "weekly", "monthly", "season")


def write_model(c, path):
    names, uses = list(c.ladders), list(c.uses)
    L, U = {n: i for i, n in enumerate(names)}, {n: i for i, n in enumerate(uses)}
    awards = [(day, pays.table()) for day, pays in c.awards if c.first <= day <= c.last]
    items = set(c.base) | set(c.have) | {i for _, i in c.once} | set(c.hold) | {DAWN, SHARD_VOUCHER, "TP_GROSS", "COUNT_premium"}
    for l in c.ladders.values():
        for s in l.steps:
            items |= set(s.cost) | set(s.gives) | set(s.flow)
    for u in c.uses.values():
        items |= set(u.cost).union(*u.most())
    for _day, w in awards:
        for _need, got in w["grades"]:
            items |= set(got)
    items = sorted(items, key=str)
    I = {i: k for k, i in enumerate(items)}
    amounts = lambda d: [[I[i], float(v)] for i, v in d.items()]
    needs = lambda ns: [[L[a], int(b)] for a, b in ns if a in L]
    zero = {n: 0 for n in names}

    def table(f):
        """f(levels) as a sum of one column per ladder it reads; checked at random levels."""
        base, out = f(zero), []
        for n in ["region", *R.SIDE, *[x for x in names if x.startswith("cart ")]]:
            if n in c.ladders:
                col = [f({**zero, n: k}) - base for k in range(len(c.ladders[n].steps) + 1)]
                if any(abs(x) > 1e-12 for x in col):
                    out.append([L[n], col])
        rnd = random.Random(1)
        for _ in range(30):
            lv = {n: rnd.randint(0, len(c.ladders[n].steps)) for n in names}
            got = base + sum(col[lv[names[i]]] for i, col in out)
            if abs(got - f(lv)) > 1e-9 * max(1.0, abs(got)):
                raise ValueError("a factor reads a ladder write_model does not know")
        return [base, out]

    ladders = []
    for n, l in c.ladders.items():
        ladders.append(dict(
            name=n, start=int(l.start), free=bool(l.free), within=L.get(l.within, -1) if l.within else -1, s0=l.season_start, s1=l.season_end,
            alone=bool(c._alone(n)), factor=table(l.factor) if l.factor else None, pool=[L[q] for q in c.pools.get(n, [])],
            slots=S.slots_of(n), steps=[[amounts(s.cost), amounts(s.gives), amounts(s.flow), needs(s.needs), min(int(s.day), 10 ** 6), float(s.power)] for s in l.steps]))
    group, rows = {}, []
    for n, u in c.uses.items():
        period = u.group_period or c.group_caps.get(u.group_cap, ("monthly", 0.0))[0]
        limit = u.group_limit if u.group_limit > 0 else c.group_caps.get(u.group_cap, ("monthly", 0.0))[1]
        rows.append(dict(
            name=n, cost=amounts(u.cost), scaled=amounts(u.scaled), flat=amounts(u.flat), needs=needs(u.needs),
            caps=[u.cap_daily, u.cap_weekly, u.cap_monthly, u.cap_season, u.cap_once], d0=int(u.start_day), d1=min(int(u.end_day), 10 ** 6),
            group=group.setdefault(u.group_cap, len(group)) if u.group_cap else -1, gper=PERIODS.index(period) if period in PERIODS else 4,
            glim=float(limit), gw=float(u.group_weight), gown=bool(u.group_limit > 0), sid=int(u.season_id), ur=int(u.until_region), uk=int(u.until_rank), power=float(u.power), outrank=int(u.outrank),
            versions=[U[v] for v in c.versions.get(n, [])], pact=[[list(PACT).index(name), amounts(sc), amounts(fl)] for name, (sc, fl) in u.pact.items()]))
    if not set(c.flow_factor) <= {"XP", GEM_T1} or c.max_stock:
        raise ValueError("yplay.rs knows two flow factors (XP and gems) and no reserve caps")
    # the side areas' share of the Bed: what the first of them is worth at each region level gives the rest
    f, regions = c.flow_factor["XP"], len(c.ladders["region"].steps)
    side = next(iter(R.SIDE))
    whole, full = R.SIDE[side][-1][0], len(R.SIDE[side]) - 1
    lost = [(whole / (f({**zero, "region": r, side: full}) - 1.0) - 1.0) * 100 for r in range(regions + 1)]
    gate = lambda n: L.get(n, -1)
    # a plan that goes on from an earlier day: what the caps have taken so far, what is still owed, how the relics were drawn
    wk, mo = (c.first - 1) // 7, (c.first - 1) // 30
    past = dict(came=amounts({i: v for i, v in c.carry.items() if i in I}) if c.carry else None, wk=wk, mo=mo,
                day=[[U[n], v] for n, v in c.u0.get("d", {}).items()],
                week=[[U[n], v] for (n, w), v in c.u0["w"].items() if w == wk], month=[[U[n], v] for (n, m), v in c.u0["m"].items() if m == mo],
                season=[[U[n], v] for (n, _s), v in c.u0["s"].items()], once=[[U[n], v] for n, v in c.u0["o"].items()],
                group=[[group[g], int(k), v] for (g, k), v in c.u0["g"].items()], late=[[U[n], v] for (n, _r), v in c.owed0.items()],
                tutors=[[int(i), int(c.carry[f"TUTOR_{i}"])] for i in sorted(c.tutors) if f"TUTOR_{i}" in c.carry],
                drawn=[[r, l, [int(x) for x in maps.split(",")], pulls] for r, l, maps, pulls in c.strength.trail()])
    out = dict(
        first=c.first, last=c.last, exact=int(c.exact), own=int(c.own), power0=c.power0, past=past, items=[str(i) for i in items], ladders=ladders, uses=rows, have=amounts(c.have), base=amounts(c.base),
        once=[[int(d), I[i], float(v)] for (d, i), v in c.once.items() if c.first <= d <= c.last],
        hold=[[I[i], [float(v)] * len(c.mult) if isinstance(v, (int, float)) else [float(x) for x in v]] for i, v in c.hold.items()],
        materials=[I[i] for i in c.materials if i in I], counted=[I[i] for i in sorted(c.counted, key=str)], mult=[float(x) for x in c.mult],
        tutors=[[int(k), int(v)] for k, v in sorted(c.tutors.items())], xp=I["XP"], worth=list(WORTH), pact=pact("AddFinallyAwardExpPercent"), lost=lost,
        pacts=list(PACT.values()), gems=[I[GEM_T1], list(PACT).index("gems")] if GEM_T1 in c.flow_factor and GEM_T1 in I else [],
        awards=[dict(day=day, ranks=w["ranks"], fixed=w["fixed"], demon=w["demon"], grades=[[need, amounts(got)] for need, got in w["grades"]],
                     dungeons=[[r, gate(hard), a, gate(g), free, b] for r, hard, a, g, free, b in w["dungeons"]]) for day, w in awards],
        side=[[L[n], [x[0] for x in steps]] for n, steps in R.SIDE.items()], tp=I["TP_GROSS"], premium=I["COUNT_premium"], comm=[[int(m), I[f"COMM_{m}"]] for m, _k in c.strength.maps if f"COMM_{m}" in I], voucher=I[SHARD_VOUCHER],
        maps=[[int(a), int(b)] for a, b in c.strength.maps], late_pools=[list(x) for x in late_pools()], class_start=c.class_start, class_line=c.strength.class_line,
        badges=[f"badge_{i}" for i, _ in c.strength.badges], core=S.P2_CORE, sockets=S.GEM_LADDERS, prizes=S.PRIZE_LADDERS, trees=S.TREE_LADDERS, dungeons=S.DUNGEON_LADDERS,
        seasons=[[int(n), int(a), int(b)] for n, (a, b) in S.SEASONS.items()],
        again=[STAND_IN["end"], STAND_IN["shift"]] if STAND_IN else [10 ** 6, 0])
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(json.dumps(out))               # in one piece: five times as fast as json.dump
    return items, names, uses, list(group)


def run(c, plan):
    """`plan` played by year_plan.exe, every day as frame.py `Calc.play` gives it back: path, when, came, spent, used, states."""
    end = min(c.last, c.stop_day)
    with tempfile.TemporaryDirectory(prefix="year_run_") as folder:
        file = lambda name: os.path.join(folder, name)
        items, names, uses, groups = write_model(c, file("model.json"))
        nd, t = c.last - c.first + 1, end - c.first + 1
        wide = lambda v: [float(x) for x in v[:nd]] + [float(v[-1])] * (nd - len(v))
        with open(file("plan.json"), "w", encoding="utf-8") as f:
            f.write(json.dumps(dict(levels=[wide(plan["levels"][n]) for n in names], uses=[[n, k, float(x)] for (n, _r, k), x in plan["uses"].items() if x and k < t])))
        got = subprocess.run([EXE, "run", file("model.json"), file("plan.json"), file("run.json"), str(end), ",".join(map(str, sorted(c.snap_at))) or "-", str(int(c.checking))], capture_output=True, text=True)
        if got.returncode == 3:
            raise AssertionError(got.stderr.strip())
        if got.returncode:
            raise RuntimeError(f"year_plan ended with code {got.returncode:#x}: {got.stderr[-2000:]}")
        with open(file("run.json"), encoding="utf-8") as f:
            j = json.load(f)
    st = c.strength
    st.reset()
    lv, have, came = {}, {}, {}
    path, states, used = {}, {}, {}
    when = {n: {} for n in names}
    before = {n: l.start for n, l in c.ladders.items()}
    for day, power, levels, stocks, had, did, tutors, draws, worth in j["days"]:
        for n, v in levels:
            lv[names[n]] = int(v)
        for n, v in levels:
            n = names[n]
            for k in range(before[n] + 1, lv[n] + 1):
                when[n][k] = day
            before[n] = lv[n]
        have.update((items[i], v) for i, v in stocks)
        came.update((items[i], v) for i, v in had)
        came.update((f"TUTOR_{int(i)}", int(v)) for i, v in tutors)
        for u, k in did:
            row = used.setdefault(uses[int(u)], {})
            row[day] = row.get(day, 0.0) + k
        for rank, level, maps, pulls in draws:  # the same states of relics as the fights' engine knows them by
            key = (",".join(map(str, maps)), *pulls[:len(st.badges)])
            if key != st.key:
                st.held, st.key = S._state(st.who, st.held, rank, level, key), key
        path[day] = {"levels": dict(lv), "passive": dict(came), "have": dict(have), "power": power, "worth": worth}
        x = j["states"].get(str(day))
        if x:
            named = lambda rows: {uses[int(u)]: v for u, v in rows}
            waits = {}
            for u, v in x["late"] + x["owed"]:
                if abs(v) > 1e-9:
                    waits[uses[int(u)], None] = waits.get((uses[int(u)], None), 0.0) + v
            states[day] = dict(lv=dict(lv), have=dict(have), carry=dict(came), owed=waits, h=(st.held, st.key), power=power,
                               u0=dict(w={(n, x["wk"]): v for n, v in named(x["w"]).items()}, m={(n, x["mo"]): v for n, v in named(x["m"]).items()},
                                       s={(n, c.uses[n].season_id): v for n, v in named(x["s"]).items()}, o=named(x["o"]), g={(groups[int(g)], int(k)): v for g, k, v in x["g"]}))
    lost = {items[i]: v for i, v in j["lost"]}
    spent = {i: came[i] - c.carry.get(i, c.have.get(i, 0.0)) - (have[i] - c.have.get(i, 0.0)) - lost.get(i, 0.0) for i in items}
    return {"path": path, "when": when, "came": came, "spent": {i: v for i, v in spent.items() if v > 1e-9}, "used": used, "states": states}


def from_run(c, run):
    """A finished run as a plan of its own: the levels held each evening and what was used each day."""
    days = sorted(run["path"])
    at = {d: k for k, d in enumerate(days)}
    uses = {(n, None, at[d]): x for n, v in run["used"].items() if n in c.uses for d, x in v.items() if x and d in at}
    return dict(days=days, levels={n: [run["path"][d]["levels"][n] for d in days] for n in c.ladders}, uses=uses, budget={})


def save(plan, path, **more):
    """By name and server day, so it can be carried on from any later day."""
    uses = {}
    for (n, _r, k), x in plan["uses"].items():
        if x > 1e-9:
            uses.setdefault(str(plan["days"][k]), []).append([n, x])
    with open(path, "w", encoding="utf-8") as f:
        json.dump(dict(days=plan["days"], slots=1, nodes=1, pieces=1, levels={n: list(v) for n, v in plan["levels"].items()}, uses=uses, **more), f)


def read(f):
    """A saved plan. One from before gear, skills and relics went slot by slot (no `slots`) is turned into slots, and one from
    before the Fantomon Ability Trees went node by node (no `nodes`) into nodes."""
    j = json.load(f)
    if not j.get("slots"):
        j["levels"] = {n: [x * S.slots_of(n) for x in v] for n, v in j["levels"].items()}
        for news in j.get("news", []):
            news["levels"] = {n: v * S.slots_of(n) for n, v in news["levels"].items()}
            news["marks"] = [[d, n, k * S.slots_of(n)] for d, n, k in news.get("marks", [])]
        j["slots"] = 1
    if not j.get("nodes"):
        ten = lambda n: 10 if n in S.TREE_LADDERS else 1
        j["levels"] = {n: [x * ten(n) for x in v] for n, v in j["levels"].items()}
        for news in j.get("news", []):
            news["levels"] = {n: v * ten(n) for n, v in news["levels"].items()}
            news["marks"] = [[d, n, k * ten(n)] for d, n, k in news.get("marks", [])]
        j["nodes"] = 1
    if not j.get("pieces"):
        # from before the Off-Hand had Season Levels, and every socket a gem, of its own, and dungeon pieces broke into shards
        for v in [j["levels"], *(news["levels"] for news in j.get("news", []))]:
            each = lambda f, x: [f(a) for a in x] if isinstance(x, list) else f(x)
            for n in [n for n in v if n.startswith("season ") and n.endswith(" gear")]:
                v[n[:-4] + "offhand"] = each(lambda a: int(a) // S.slots_of(n), v[n])
            if "gem" in v:                                      # eight gems of one tier: five in the first sockets, three in the second
                old = v.pop("gem")
                v["gem 1"], v["gem 2"] = each(lambda a: 5 * int(a), old), each(lambda a: max(0, 5 * int(a) - 2), old)
        for d in j["uses"]:                                     # all shards were melted the day they came
            j["uses"][d] += [[f"shard melt {s}", 1e5] for s in {int(x["shard"]) for x in M["gear_sources"]["dungeons"]}]
        j["pieces"] = 1
    return j


def carry(j, c):
    """A saved plan from `c.first` on; days it does not reach keep its last levels."""
    at = {d: k for k, d in enumerate(j["days"])}
    days = list(range(c.first, c.last + 1))
    near = [at[min(max(d, j["days"][0]), j["days"][-1])] for d in days]
    levels = {}
    for n, l in c.ladders.items():
        v = j["levels"].get(n)
        levels[n] = [v[k] for k in near] if v else [l.start] * len(days)       # as wanted: some ladders share what is wanted
    # the repeated season (stand_in.py) of a plan that ends before it: bought and used as the first time
    again = getattr(c, "again", {}) if j["days"][-1] == STAND_IN.get("end") else {}
    for n, m in again.items():
        if m in levels and n in j["levels"]:
            levels[m] = [j["levels"][n][at[max(d - STAND_IN["shift"], j["days"][0])]] if d > STAND_IN["end"] else c.ladders[m].start for d in days]
    uses = {}
    for k, d in enumerate(days):
        late = again and d > STAND_IN["end"]
        for n, x in j["uses"].get(str(d - STAND_IN["shift"] if late else d), []):
            n = again.get(n, n) if late else n
            if n in c.uses:
                uses[n, None, k] = uses.get((n, None, k), 0.0) + x
    return dict(days=days, levels=levels, uses=uses, budget={})


def solve_from(c, plan, cut):
    """Play `plan` up to the evening of `cut`, then let the solver plan what comes after it. The whole as one plan."""
    import copy
    days = [d for d in plan["days"] if d <= cut]
    start, have, checking = {n: l.start for n, l in c.ladders.items()}, c.have, c.checking
    first, c.checking, c.snap_at, c.stop_day = c.first, False, frozenset([cut]), cut
    head = dict(days=days + [c.last], levels={n: [*plan["levels"][n][:len(days)], plan["levels"][n][len(days) - 1]] if n in plan["levels"] else [start[n]] * (len(days) + 1) for n in c.ladders},
                uses={k: x for k, x in plan["uses"].items() if k[2] < len(days)}, budget={})
    c.exact = c.own = True                      # the days so far as they were planned, then a rough draft
    a = c.play(head)
    c.exact = c.own = False
    c.stop_day, c.snap_at = 10 ** 6, frozenset()
    fresh = dict(u0=c.u0, carry=c.carry, owed0=c.owed0, power0=c.power0, prefix=c.strength.prefix)
    try:
        c.start_from(cut + 1, copy.deepcopy(a["states"][cut]))
        b = c.play(c.solve(c.play(c.spree())["path"]))
    finally:
        c.first, c.have, c.checking, c.strength.prefix = first, have, checking, fresh.pop("prefix")
        for k, v in fresh.items():
            setattr(c, k, v)
        for n, v in start.items():
            c.ladders[n].start = v
        c.strength.reset()
    used = {n: {**{d: x for d, x in a["used"].get(n, {}).items() if d <= cut}, **b["used"].get(n, {})} for n in {*a["used"], *b["used"]}}
    return from_run(c, dict(path={**a["path"], **b["path"]}, used=used))


class Search:
    """The Rust playback of one account, in a folder of its own."""

    def __init__(self, c):
        if not os.path.exists(EXE):
            raise SystemExit("build first: cargo build --release --bin year_plan  (in sim_port/rust)")
        self.c, self.dir = c, tempfile.TemporaryDirectory(prefix="year_plan_")
        self.model = os.path.join(self.dir.name, "model.json")
        write_model(c, self.model)

    def close(self):
        self.dir.cleanup()

    def _write(self, plan, name):
        path = os.path.join(self.dir.name, name)
        if len(plan["days"]) != self.c.last - self.c.first + 1:
            raise ValueError("the search needs a plan with every day in it")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(dict(levels=[[float(x) for x in plan["levels"][n]] for n in self.c.ladders],
                           uses=[[n, k, float(x)] for (n, _r, k), x in sorted(plan["uses"].items(), key=lambda e: e[0][2]) if x]), f)
        return path

    def _run(self, *args):
        got = subprocess.run([EXE, *map(str, args)], capture_output=True, text=True)
        if got.returncode:                      # once in hours it broke down for no reason found (facts.md FG106): say so, try again
            print(f"year_plan broke down and is run again: {got.stderr[-600:]}", file=sys.stderr, flush=True)
            got = subprocess.run([EXE, *map(str, args)], capture_output=True, text=True)
        if got.returncode:
            raise RuntimeError(f"year_plan ended with code {got.returncode:#x}: {got.stderr[-2000:]}")
        return got.stderr

    def play(self, plan):
        """[(Power, levels)] per day, and what the program said."""
        out = os.path.join(self.dir.name, "played.json")
        said = self._run("play", self.model, self._write(plan, "play.json"), out)
        with open(out, encoding="utf-8") as f:
            return [(p, dict(zip(self.c.ladders, lv))) for p, lv in json.load(f)], said

    def better(self, plan, seconds, threads, seed=1, undo=0.0, items=()):
        """The best plan found by editing `plan` for so many seconds; with `undo`, edits that gain nothing are taken back.
        With `items`, only what they pay for is edited."""
        out = os.path.join(self.dir.name, "better.json")
        said = self._run("search", self.model, self._write(plan, "start.json"), out, seconds, threads, seed, undo, ",".join(map(str, items)))
        return self._read(out, plan["days"]), said

    def one(self, plan, threads, seconds, say, rounds=40, known=None, least=SMALL):
        """The plan worked out as one whole (planner/yplay/lp.rs), again and again from what was really played, until it gets no
        better. `known` keeps what one call found worth looking at for the next."""
        S.Strength.rest()                       # the fights are over for now, and the memory is needed
        out, kept = (os.path.join(self.dir.name, n) for n in ("whole.json", "known.json"))
        if known:
            with open(kept, "w", encoding="utf-8") as f:
                f.write(known["text"])
        args = [EXE, "whole", self.model, self._write(plan, "start.json"), out, threads, min(seconds, 1e9), rounds, kept, least]
        with subprocess.Popen([*map(str, args)], stderr=subprocess.PIPE, text=True) as run:
            said = []
            for x in run.stderr:
                said = said[-19:] + [x]
                say(x.rstrip())
        if run.returncode:
            raise RuntimeError(f"year_plan ended with code {run.returncode:#x}: {''.join(said)}")
        if known is not None:
            with open(kept, encoding="utf-8") as f:
                known["text"] = f.read()
        return self._read(out, plan["days"])

    def _read(self, path, days):
        with open(path, encoding="utf-8") as f:
            j = json.load(f)
        uses = {}
        for n, k, x in j["uses"]:
            uses[n, None, k] = uses.get((n, None, k), 0.0) + x
        return dict(days=list(days), levels=dict(zip(self.c.ladders, j["levels"])), uses=uses, budget={})
