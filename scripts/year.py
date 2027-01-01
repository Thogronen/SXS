"""The unified year calculator: one saved day-by-day plan, judged by the exact playback and the real grid fights.

python scripts/year.py captures/day1_input.json --plan captures/my_plan.json [--days 618] [--seconds 120] [--json out.json]

No plan file yet: a plan is made and saved, the running season first, then on through every season after it. The file can
be used as soon as the first season is in it. With a plan file: the plan goes on from the inventory given. It stays as it
is when nothing differs from what it expected, and otherwise only moves where the playback gets better.
"""
import argparse, copy, hashlib, json, math, os, sys, threading, time
from collections import defaultdict
from year_calc.frame import Calc
from year_calc.strength import Strength, whole
from year_calc.slots import by_slot
from year_calc import search, stand_in, tables
from year_calc.systems import INSIDE, OUTSIDE
from year_calc.systems.region import FIGHTS, FIRST, ORDER

GOAL_DAY = max(
    (tables.era_day(r["era"] + 1) - 1 for r in tables.RANKS if tables.era_day(r["era"] + 1) < 10 ** 6),
    default=618,
)
REAL_LAST = GOAL_DAY                            # the last day the tables can plan; what comes after it only judges the days before
GOAL_DAY = tables.STAND_IN.get("last", GOAL_DAY)
CHECKPOINTS = (12, 15, *[e for _s, e in sorted(tables.season_bounds().values()) if e <= REAL_LAST])

# In-game item IDs to highlight in the actionable Buy / Max Walk-Away / Sell-Above price guide.
PRICE_GUIDE_ITEMS = [
    tables.STELLATIE,
    tables.COVENITE,
    tables.FRUIT,
    301, 302, 303, 304, 311,
    tables.REFINED,
    tables.ORE,
    tables.SAND,
    tables.ESSENCE,
    tables.BASIC_TREATS,
    1501, 1502,
    tables.BOND_TRINKET,
]


def _region_lookup():
    return {(int(r["map"]), int(r["r"])): r for r in tables.M["regions"]}


def _combat_gates():
    """Representative entrance fight for each island map in ORDER (fast, covers all 15+ islands through Nova)."""
    by_key = _region_lookup()
    gates = []
    for mp, step_idx in sorted(FIRST.items(), key=lambda x: x[1]):
        if step_idx >= len(ORDER):
            continue
        r = by_key.get(ORDER[step_idx])
        if r and int(r.get("ent", 0)) > 0:
            gates.append((step_idx, mp, int(r["ent"]), float(r["level"]), r["sub"], float(r.get("rcmd", 0.0))))
    return gates


def _marginal_tax_rate(monthly_gross, privilege=False):
    for src, money, lo, hi, norm, priv in tables.M.get("trade_tax", []):
        if src == "TradingPost" and int(money) == 2:
            if monthly_gross >= float(lo) and (float(hi) < 0 or monthly_gross <= float(hi)):
                return (float(priv) if privilege else float(norm)) / 100.0
    return 0.05 if privilege else 0.10


def _next_tax_bracket(monthly_gross, privilege=False):
    for src, money, lo, hi, norm, priv in tables.M.get("trade_tax", []):
        if src == "TradingPost" and int(money) == 2 and float(lo) > monthly_gross:
            return float(lo), (float(priv) if privilege else float(norm)) / 100.0
    return None, _marginal_tax_rate(monthly_gross, privilege)


_CART_NAMES = ["Wood", "Stone", "Rolla", "Raw Ore", "Chrono Sand", "Battle Essence", "Treats"]
_LADDER_ALIASES = {
    "slot": "skill",
    "astral_level": "astral",
    "gem_tier": "gem 1",
    "gem": "gem 1",
    "pet_lv": "pet",
    "relic_level": "relic",
    "prayers": "prayer",
    "library_level": "library",
}
for _cn in _CART_NAMES:
    _LADDER_ALIASES[f"cart_{_cn.lower().replace(' ', '_')}"] = f"cart {_cn}"
    _LADDER_ALIASES[f"cart {_cn.lower()}"] = f"cart {_cn}"


def _resolve_ladder_name(c, raw_name):
    key = str(raw_name).strip()
    if key in c.ladders:
        return key
    low = key.lower()
    if low in _LADDER_ALIASES and _LADDER_ALIASES[low] in c.ladders:
        return _LADDER_ALIASES[low]
    for ln in c.ladders:
        if ln.lower() == low:
            return ln
    valid = ", ".join(sorted(c.ladders)[:20])
    raise SystemExit(f"unknown upgrade ladder '{raw_name}' (valid examples: {valid}, ...)")


def _apply_one_upgrade(c, raw_name, target_lv):
    name = _resolve_ladder_name(c, raw_name)
    lad = c.ladders[name]
    old_lv = lad.start
    new_lv = min(max(int(target_lv), old_lv), len(lad.steps))
    if new_lv <= old_lv:
        return
    costs = defaultdict(float)
    gives = defaultdict(float)
    for s in lad.steps[old_lv:new_lv]:
        for i, v in s.cost.items():
            costs[i] += float(v)
        for i, v in s.gives.items():
            gives[i] += float(v)
    shortfalls = []
    for i, v in costs.items():
        if v <= 0:
            continue
        if i == "PRAYER":
            rem = v
            for p_item in (tables.STELLATIE, tables.COVENITE):
                if rem <= 0:
                    break
                take = min(max(c.have.get(p_item, 0.0), 0.0), rem)
                if take > 0:
                    c.have[p_item] -= take
                    rem -= take
            if rem > 1e-6:
                shortfalls.append(f"{rem:,.0f} PRAYER")
            continue
        c.have[i] -= v
        if c.have[i] < -1e-6:
            shortfalls.append(f"{-c.have[i]:,.0f} {tables.M['items'].get(str(i), str(i))}")
            c.have[i] = 0.0
    for i, v in gives.items():
        if v:
            c.have[i] += v
    lad.start = new_lv
    if shortfalls:
        msg = f"personal upgrade {name} {old_lv}->{new_lv}: bag short {', '.join(shortfalls)}, clamped to 0"
        print(msg, file=sys.stderr)
        c.limit(msg, "inventory snapshot")


def apply_personal_upgrades(c, given, cli_upgrades):
    """Apply upgrades made since the inventory snapshot, subtracting exact table costs from c.have."""
    inv_at = given.get("inventory_at") or {}
    targets = []
    # 1) Differences where top-level `given` exceeds `inventory_at`
    if inv_at:
        for k, base_v in inv_at.items():
            if k == "carts" and isinstance(base_v, list):
                cur_carts = given.get("carts") or []
                for idx_c, old_c in enumerate(base_v):
                    if idx_c < len(cur_carts) and int(cur_carts[idx_c]) > int(old_c):
                        targets.append((f"cart {_CART_NAMES[idx_c]}", int(cur_carts[idx_c])))
            elif k in given and isinstance(given[k], (int, float)) and isinstance(base_v, (int, float)):
                if int(given[k]) > int(base_v):
                    targets.append((k, int(given[k])))
    # 2) Explicit `"personal_upgrades": {ladder: level}` in input JSON
    for k, v in (given.get("personal_upgrades") or {}).items():
        if k == "carts" and isinstance(v, list):
            for idx_c, new_c in enumerate(v):
                if idx_c < len(_CART_NAMES):
                    targets.append((f"cart {_CART_NAMES[idx_c]}", int(new_c)))
        else:
            targets.append((k, int(v)))
    # 3) Repeatable CLI `--upgrade LADDER=LEVEL`
    for spec in (cli_upgrades or []):
        if "=" not in spec:
            raise SystemExit(f"invalid --upgrade '{spec}' (expected LADDER=LEVEL)")
        k, v_str = spec.split("=", 1)
        targets.append((k.strip(), int(v_str.strip())))
    for raw_name, target_lv in targets:
        _apply_one_upgrade(c, raw_name, target_lv)


def build(given, cfg):
    first = int(given.get("day", 1))
    span_days = int(cfg["days"]) if cfg.get("days") is not None else int(given.get("days", GOAL_DAY))
    last = min(first + span_days - 1, GOAL_DAY)
    c = Calc(first, last)
    c.config = dict(cfg)
    c.min_season_score = float(cfg.get("min_season_score", 0.0))

    start = dict(given)
    # If `inventory_at` is supplied, build initial ladders at the snapshot levels so diffs subtract from c.have
    inv_at = given.get("inventory_at") or {}
    if inv_at:
        for k, v in inv_at.items():
            start[k] = v
    if float(cfg.get("monthly_budget", 0.0) or 0.0) >= 4.99:
        start["monthly_pass"] = True
    if start.get("rank") and not isinstance(start["rank"], int):
        start["rank"] = next(
            (i for i, r in enumerate(tables.RANKS) if start["rank"] in (r["sub"], r["name"])),
            1,
        )
    real = start.get("real") or {}
    if real.get("relic_level") and "relic" not in inv_at:
        start["relic"] = int(real["relic_level"])
    if start.get("level", 1) > 1 and "region" not in start:
        start["region"] = sum(
            1 for r in tables.M["regions"]
            if r["sub"] in tables.SUB and tables.RANKS[tables.SUB[r["sub"]]]["level_limit"] <= start["level"]
        )

    # Objective: Power on every day, each day counting the same. What a season's end takes away is worth the days it lasts
    # and the Primostars its score pays; what stays is worth every day after it. No day or season has a weight of its own.
    c.targets = {}
    c.every_day = 1.0

    for i, v in tables.bag(given.get("inventory")).items():
        c.have[i] += v
    # Preserve raw Membership Badge (330) presence check for economy.py
    if (given.get("inventory") or {}).get("330", 0) >= 1:
        start["trade_privilege"] = True

    for s in INSIDE:
        s.add(c, start)
    stand_in.add(c)
    apply_personal_upgrades(c, given, cfg.get("upgrades"))
    by_slot(c)
    c.strength = Strength(
        sorted(((m, k) for m, k in FIRST.items() if m >= 11), key=lambda x: x[1]),
        objective=cfg.get("objective", "cp"),
        class_line=cfg.get("class_line", "Shushi"),
        class_start=c.class_start,
        tutors=c.tutors,
    )
    if first > 1:
        reached = c.ladders["power reached"]
        has = max(float(given.get("power") or 0.0), c.strength.power({n: l.start for n, l in c.ladders.items()}, {}, first))
        reached.start = sum(s.power <= has for s in reached.steps)
        c.ladders["odyssey"].start = sum(s.power <= has and s.day < first for s in c.ladders["odyssey"].steps)
    return c


FIGHTERS = max(1, (os.cpu_count() or 2) // 2)   # fight engines at once (--threads)


def walked(engine, path, days):
    """{day: the relics held}, drawn in the order of `days`."""
    engine.reset()
    out = {}
    for d in days:
        engine.relics(path[d]["levels"], path[d]["passive"], d)
        out[d] = engine.held, engine.key
    return out


def verify_fights(c, run, calibrate=True):
    """Every fight of every area the run enters, on the day it is entered, on the grid engine; won = half the tries.
    `calibrate`: an area whose way in is lost asks for the Power of the first later day of the run that wins it, or if none does for
    what the engine works out; any other lost fight is left for later: its loot
    comes with the first area entered on a day it is won, or with the next one after the run. Returns ({area or "area:fight":
    Power or the area it waits for}, [(area, fight, day, share won)] of the lost ones, how many were fought)."""
    c.strength.reset()
    path, when, steps = run["path"], run["when"].get("region", {}), c.ladders["region"].steps
    by_key, moved = _region_lookup(), getattr(c, "moved", {})
    entered = [(when[n + 1], n) for n in range(len(steps)) if when.get(n + 1) in path]
    todo = defaultdict(list)            # area -> what is fought there: its own, and what was left for it
    for n, fights in enumerate(FIGHTS[:len(steps)]):
        for sid, (way, _pays) in fights.items():
            todo[moved.get(f"{n}:{sid}", n)].append((n, sid, way))
    asks, lost, waiting, fought, behind = {}, [], [], 0, []

    known, held = {}, walked(c.strength, path, sorted({d for d, _n in entered}))

    def fight(n, sid, day, engine):
        engine.held, engine.key = held[day]
        r, st = by_key[ORDER[n]], path[day]
        if engine.wins(st["levels"], st["passive"], sid, float(r["level"]), r["sub"], float(r.get("rcmd") or 0.0), day): return 1.0, 0.0
        got = engine.combat(st["levels"], st["passive"], sid, float(r["level"]), r["sub"], float(r.get("rcmd") or 0.0), day, duel=False)
        return got[3], got[0] * got[4]

    first = [(k, sid, day) for day, n in sorted(entered) for k, sid, _way in todo[n]]
    known.update(zip(first, c.strength.side_by_side([lambda e, x=x: fight(*x, e) for x in first], FIGHTERS)))

    def won(n, sid, day):
        return known[n, sid, day] if (n, sid, day) in known else fight(n, sid, day, c.strength)

    for day, n in sorted(entered):      # days in order: relics only grow
        again = [x for x in waiting if x[3] < day]
        waiting = [x for x in waiting if x[3] >= day]
        for k, sid, way, _day in again + [(*x, 0) for x in todo[n]]:
            share, needs = won(k, sid, day)
            fought += 1
            if share >= 0.5:
                if moved.get(f"{k}:{sid}", k) != n: asks[f"{k}:{sid}"] = n
                continue
            if (k, sid) not in {x[:2] for x in lost}: lost.append((k, sid, day, share))
            if way: behind.append((k, sid, day, needs))
            elif not way: waiting.append((k, sid, way, day))
    for k, sid, day, needs in behind:   # in order of days again, for the relics
        c.strength.reset()
        r = by_key[ORDER[k]]
        for d in sorted(path):
            st = path[d]
            c.strength.relics(st["levels"], st["passive"], d)
            if d > day and st["power"] > steps[k].power and c.strength.wins(st["levels"], st["passive"], sid, float(r["level"]), r["sub"], float(r.get("rcmd") or 0.0), d):
                needs = st["power"]
                break
        if needs > steps[k].power: asks[k] = max(asks.get(k, 0.0), needs)
    after = max((n for _d, n in entered), default=-1) + 1
    for k, sid, _way, _day in waiting:
        if after < len(steps) and moved.get(f"{k}:{sid}", k) != after: asks[f"{k}:{sid}"] = after
    if calibrate: raise_gates(c, asks)
    return asks, lost, fought


def open_areas(c, run):
    """When the fights let the account into each area, with the build of every evening of the run. An area opens at the least Power
    seen to win everything in the way in: what the game recommends is advice, no entry condition (facts FG125). Another build that
    won it with less keeps the area open at that; only a lost fight (verify_fights) makes an area ask for more. A camp, elite, boss or cave pays with the first area entered on a day it is won, its own if it can.
    Returns {area: Power, "area:fight": the area it is paid with} where that differs from now. The rest stays: an area whose way in
    is not won in the run, fights nobody comes to."""
    region, path, when = c.ladders["region"], run["path"], run["when"].get("region", {})
    by_key, moved, days = _region_lookup(), getattr(c, "moved", {}), sorted(run["path"])
    relics, known = walked(c.strength, path, days), {}

    def won(engine, n, sid, d):
        if (n, sid, d) not in known:
            r, st = by_key[ORDER[n]], path[d]
            engine.held, engine.key = relics[d]
            known[n, sid, d] = engine.wins(st["levels"], st["passive"], sid, float(r["level"]), r["sub"], float(r.get("rcmd") or 0.0), d)
        return known[n, sid, d]

    def first(good, rows, at=0):
        """Place of the first of `rows` from `at` on that is good, looking ever further ahead and then back; None if there is none."""
        if at >= len(rows): return None
        if good(rows[at]): return at
        lost, step = at, 1
        while True:
            to = min(lost + step, len(rows) - 1)
            if to == lost: return None
            if good(rows[to]): break
            lost, step = to, step * 2
        while to - lost > 1:
            mid = (lost + to) // 2
            if good(rows[mid]): to = mid
            else: lost = mid
        return to

    entered = [(when[n + 1], n) for n in range(region.start, len(region.steps)) if when.get(n + 1) in path]

    def area(n, ready, engine):
        s, asks = region.steps[n], {}
        way = [sid for sid, (w, _pays) in FIGHTS[n].items() if w]
        good = lambda d: all(won(engine, n, sid, d) for sid in way)
        k = first(good, days, ready) if way else ready
        if k == ready and way:          # won as soon as rank and level are there: how much weaker could the account be? The evenings before
            back = days[ready::-1]
            k = ready - ((first(lambda d: not good(d), back) or len(back)) - 1)
        if k is not None:
            power = max(min(path[d]["power"] for d in {days[k], days[max(k, ready)]}) if way and by_key[ORDER[n]].get("rcmd") else 0.0, by_key[ORDER[n]].get("door", 0.0))
            if power < s.power * (1 - 1e-6): asks[n] = power
        if when.get(n + 1) not in path:
            return asks
        later = [x for x in entered if x[1] >= n]
        for sid, (w, _pays) in FIGHTS[n].items():
            if w: continue
            k = first(lambda x: won(engine, n, sid, x[0]), later)
            if k is not None and later[k][1] != moved.get(f"{n}:{sid}", n): asks[f"{n}:{sid}"] = later[k][1]
        return asks

    work = []
    for n in range(region.start, min(len(region.steps), len(FIGHTS))):
        s = region.steps[n]
        ready = next((k for k, d in enumerate(days) if d >= s.day and all(path[d]["levels"].get(q, 0) >= x for q, x in s.needs)), None)
        if ready is None:
            break                       # neither rank nor level is ever lost: none after it either
        work.append(lambda engine, n=n, ready=ready: area(n, ready, engine))
    return {k: x for got in c.strength.side_by_side(work, FIGHTERS) for k, x in got.items()}


DUNGEON = "dungeon run "         # the uses that are a Daily Dungeon run
ANY_RANK = "any rank: "                        # + a dungeon run: its Power is needed whatever the rank


def dungeon_asks(c, run, every=""):
    """The Power each Daily Dungeon asks so that a team of four like the account clears it (`Strength.clears`: whole runs, room after
    room), found along the run: halfway between the highest Power seen to fail and the least above it seen to clear it, and never
    less than the tables ask. A planned run nobody has proven yet is fought (`every`), so a bar too low is found out. One that no evening of the run
    clears asks for more than the run has. A rank past the dungeon's is not asked for Power by the game; those runs are only looked at
    with `every`: "new" plays each planned run no weaker build of the same rank has cleared yet, "all" plays every one. Returns ({"dungeon run ...": Power} where that differs from now,
    [(dungeon, day)] of the planned runs that fail, how many were played)."""
    path, seen = run["path"], c.__dict__.setdefault("cleared", {})          # dungeon -> {(rank, Power): cleared}; Hard is fought like Normal (`grid_gate.play_dungeon`)
    fight = lambda n: n[len(DUNGEON):].split(" ")[0]
    names = [n for n in c.uses if n.startswith(DUNGEON)]
    floor = c.entry_power           # what the tables ask
    days = sorted(path)
    relics, fought = walked(c.strength, path, days), []

    def clears(engine, n, d):
        st, facts = path[d], seen.setdefault(fight(n), {})
        key = st["levels"]["rank"], round(st["power"])
        if key not in facts:
            engine.held, engine.key = relics[d]
            facts[key] = engine.clears(st["levels"], st["passive"], n[len(DUNGEON):], d)
            fought.append((n, d))
        return facts[key]

    def sure(n, d):
        rank, power = path[d]["levels"]["rank"], path[d]["power"]
        same = [(p, won) for (r, p), won in seen.get(fight(n), {}).items() if r == rank]
        return any(won and p <= power for p, won in same) and not any(not won and p >= power for p, won in same)

    def asked(d, u):
        return not (u.outrank and path[d]["levels"]["rank"] >= u.outrank)

    def one(n, engine):
        """First evening it is cleared, among those on which the tables let the account in; and the planned runs that fail."""
        u, new = c.uses[n], []
        rows = [d for d in days if asked(d, u) and path[d]["power"] >= floor[n] and all(path[d]["levels"].get(a, 0) >= b for a, b in u.needs)]
        rows.sort(key=lambda d: path[d]["power"])
        if rows: _first(lambda d: clears(engine, n, d), rows)
        if every:
            new = [d for d, x in run["used"].get(n, {}).items() if x > 1e-9 and d in path and not (every == "new" and sure(n, d)) and not clears(engine, n, d)]
        return new

    failed = [(n, d) for n, new in zip(names, c.strength.side_by_side([lambda e, n=n: one(n, e) for n in names], FIGHTERS)) for d in new]
    out = {}
    for n in names:
        facts = {p: won for (rank, p), won in seen.get(fight(n), {}).items() if not (c.uses[n].outrank and rank >= c.uses[n].outrank)}
        lost = max((p for p, won in facts.items() if not won), default=0.0)
        need = min((p for p, won in facts.items() if won and p > lost), default=lost * 1.01)
        need = max(math.sqrt(lost * need), floor[n])    # halfway between the two; what was never lost asks only what the tables ask
        if facts and abs(need - c.uses[n].power) > 1: out[n] = need
    for n, d in failed:                         # the game lets a high rank in at any Power, but the run is lost: from now on it needs the Power too
        if not asked(d, c.uses[n]): out[ANY_RANK + n] = 1
    return out, failed, len(fought)


def _first(good, rows):
    """Place of the first of `rows` that is good, looking ever further ahead and then back; None if there is none."""
    if good(rows[0]): return 0
    lost, step = 0, 1
    while True:
        to = min(lost + step, len(rows) - 1)
        if to == lost: return None
        if good(rows[to]): break
        lost, step = to, step * 2
    while to - lost > 1:
        mid = (lost + to) // 2
        if good(rows[mid]): to = mid
        else: lost = mid
    return to


def up_to(run, day):
    """The run as the fights see it, without the days after `day`."""
    return run if day is None else {**run, "path": {d: p for d, p in run["path"].items() if d <= day}}


def settle(c, plan, until=None):
    """Lets the fights say when areas open, along `plan`: what opens sooner makes the account stronger sooner, so again until the
    plan gets no better by it. Only fights to day `until`. Returns (the plan played, {what the fights ask})."""
    checking, c.checking = c.checking, False
    asks, run = {}, c.play(plan)
    before, moved = [s.power for s in c.ladders["region"].steps], dict(getattr(c, "moved", {}))
    first = score = c.score(run)
    while True:
        seen = up_to(run, until)
        more = {**open_areas(c, seen), **dungeon_asks(c, seen)[0]}
        if not more: break
        raise_gates(c, more)
        run = c.play(plan)
        asks.update(more)
        if c.score(run) <= score + 1e-6: break
        score = c.score(run)
    ahead = sum(s.power < b * (1 - 1e-6) for s, b in zip(c.ladders["region"].steps, before))
    say(f"  the fights open {ahead} areas at less Power, {sum(1 for x in getattr(c, 'moved', {}).items() if x not in moved.items())} fights moved: {first:.4f} to {c.score(run):.4f}")
    c.checking = checking
    return run, asks


def entrance_fights(c, run, gates):
    """The first fight of every island with the numbers for the report: [(island, day, fight, Power, EHP, damage, won, needs, duel)]."""
    c.strength.reset()
    path, when = run["path"], run["when"].get("region", {})
    out = []
    for step, mp, sid, mlevel, msub, rcmd in sorted((g for g in gates if when.get(g[0] + 1) in path), key=lambda g: (when[g[0] + 1], g[0])):
        day = when[step + 1]
        out.append((mp, day, sid, *c.strength.combat(path[day]["levels"], path[day]["passive"], sid, mlevel, msub, rcmd, day)))
    return out


def checkpoint_combat(c, run, gates):
    """Compute real grid combat metrics (CP, EHP, DPS, PvE %, 1v1 PvP %) at all 9 checkpoints."""
    c.strength.reset()
    path = run["path"]
    rows = []
    for d in CHECKPOINTS:
        if d not in path:
            continue
        st = path[d]
        lv = st["levels"]
        # Pick the highest-entered island's gate <= current region progress
        g = None
        for cand in reversed(gates):
            if lv.get("region", 0) > cand[0]:       # step n is entered at level n + 1
                g = cand
                break
        if g is None and gates:
            g = gates[0]
        if g:
            _, _mp, sid, mlevel, msub, rcmd = g
            power, ehp, dps, win_rate, _req_mult, pvp_win = c.strength.combat(
                lv, st["passive"], sid, mlevel, msub, rcmd, d,
            )
        else:
            power, ehp, dps, win_rate, pvp_win = st["power"], 0.0, 0.0, 1.0, 0.5
        rows.append((d, power, ehp, dps, win_rate, pvp_win))
    return rows


def print_price_guide(c, plan, run, given):
    shadow = plan.get("shadow") or {}
    dawn_shadow = shadow.get((tables.DAWN, 0), 0.0)
    real = given.get("real") or {}
    privilege = bool(real.get("trade_privilege") or (given.get("inventory") or {}).get("330", 0) >= 1)
    monthly_gross = float(real.get("monthly_gross", 0.0))
    cur_tax = _marginal_tax_rate(monthly_gross, privilege)
    nxt_lo, nxt_tax = _next_tax_bracket(monthly_gross, privilege)
    names = tables.M["items"]

    # Gather best available discount price per item from dawnium_offers
    best_offer = defaultdict(list)
    for o in tables.M.get("dawnium_offers", []):
        it = int(o["item"])
        cnt = max(float(o["count"]), 1e-9)
        if o["kind"] in ("daily", "visit", "merchant"):
            best_offer[it].append((float(o["price"]) / cnt, o["kind"], float(o.get("chance", 1.0))))
        elif o["kind"] == "quick" and o.get("ladder"):
            best_offer[it].append((float(o["ladder"][0][0]) / cnt, "quick", 1.0))

    # Next binding era gate for holding explanation
    cur_rank = run["path"][c.first]["levels"]["rank"]
    next_rank_step = c.ladders["rank"].steps[cur_rank] if cur_rank < len(c.ladders["rank"].steps) else None
    gate_reason = (
        f"next rank {tables.RANKS[cur_rank + 1]['name']} (day {next_rank_step.day})"
        if next_rank_step and cur_rank + 1 < len(tables.RANKS)
        else f"horizon day {c.last}"
    )

    print("\n## Actionable Buy / Max Walk-Away / Sell-Above Price Guide (Day {})\n".format(c.first))
    print(
        f"Tax tier: {'Membership Badge' if privilege else 'Normal'} "
        f"(current marginal **{cur_tax * 100:.0f}%** at {monthly_gross:,.0f} D monthly gross"
        + (f"; next bracket **{nxt_tax * 100:.0f}%** above {nxt_lo:,.0f} D" if nxt_lo is not None else "")
        + ")."
    )
    print(f"LP Dawnium shadow price (t=0): `{dawn_shadow:.6g}`.\n")
    print("| Item | Optimal Target Buy (D/u) | Max Walk-Away (D/u) | Sell-Above Gross (D/u) | Next Bracket Gross (D/u) | Driver |")
    print("|---|---:|---:|---:|---:|---|")
    for it in PRICE_GUIDE_ITEMS:
        nm = names.get(str(it), f"item {it}")
        sh = shadow.get((it, 0), 0.0)
        max_buy = (sh / dawn_shadow) if dawn_shadow > 1e-12 else 0.0
        offers = sorted(best_offer.get(it, []), key=lambda x: x[0])
        opt_offers = [p for p, _k, _ch in offers if p <= max_buy] if max_buy > 0 else []
        opt_buy = f"{opt_offers[0]:.1f}" if opt_offers else (f"{offers[0][0]:.1f} (skip)" if offers else "-")
        sell_now = (max_buy / max(1.0 - cur_tax, 0.1)) if max_buy > 0 else 0.0
        sell_nxt = (max_buy / max(1.0 - nxt_tax, 0.1)) if max_buy > 0 else 0.0
        print(
            f"| {nm} | {opt_buy} | {max_buy:.2f} | {sell_now:.2f} | {sell_nxt:.2f} | {gate_reason} |"
        )


def shop_list(c, plan, run):
    """What the General Shop is worth to the plan, per period: a highest price per item and how many refreshes pay.
    A refresh replaces the whole stock, so what is on the shelf does not change whether the next one is worth its price:
    it is, while what a new shelf is expected to save (its good lots, at the discounts that pay) exceeds the price."""
    shop = tables.M.get("general_shop", {})
    lots, prices, shadow = shop.get("lots"), shop.get("refresh", []), plan.get("shadow") or {}
    out, first = [], c.first
    if not lots:
        return out
    for t, last in enumerate(plan["days"]):
        rank = run["path"][first]["levels"]["rank"]
        rolla = shadow.get((tables.ROLLA, t), 0.0)        # what one Rolla is worth here; 0: Rolla is left over
        items, saved = {}, 0.0
        for item, count, price, chance, offs in lots[min(rank, len(lots) - 1)]:
            if price <= 0:
                continue
            value = count * shadow.get((int(item), t), 0.0)
            # the most this lot is worth, in Rolla
            worth = 0.0 if value <= 0.0 else value / rolla if rolla > 0.0 else math.inf
            paid = [d for d in offs if price * d <= worth * (1 + 1e-9)]
            if rolla > 0.0:
                saved += chance * sum(worth - price * d for d in paid) / len(offs)
            # pay: the highest share of the full price worth paying; dearest: the highest the shop asks
            row = items.setdefault(int(item), {"worth": worth / count, "full": price / count, "pay": None, "dearest": 0.0})
            row["dearest"] = max(row["dearest"], max(offs))
            if paid:
                row["pay"] = max(paid + ([row["pay"]] if row["pay"] else []))
        times = len(prices) if rolla <= 0.0 and any(r["pay"] for r in items.values()) else sum(1 for p in prices if p <= saved)
        out.append({"from": first, "to": last, "rank": rank, "refreshes": times, "saved": saved, "items": items})
        first = last + 1
    return out


def print_shop_list(c, plan, run):
    periods = shop_list(c, plan, run)
    if not periods:
        return
    names, now = tables.M["items"], periods[0]
    print(f"\n## General Shop buy list (day {now['from']}, {tables.RANKS[now['rank']]['name']})\n")
    print(f"Refresh up to **{now['refreshes']}** times today.\n")
    print("| Item | Full price each | Pay up to, each | Buy when |\n|---|---:|---:|---|")
    skip = [names.get(str(i), str(i)) for i, r in now["items"].items() if not r["pay"]]
    for item, r in sorted(now["items"].items(), key=lambda kv: -kv[1]["worth"] / kv[1]["full"]):
        if not r["pay"]:
            continue
        when = "any price" if r["pay"] >= r["dearest"] - 1e-9 else f"at least {1 - r['pay']:.0%} off"
        top = "any" if math.isinf(r["worth"]) else f"{r['worth']:,.1f}"
        print(f"| {names.get(str(item), item)} | {r['full']:,.1f} | {top} | {when} |")
    if skip:
        print(f"\nDo not buy today: {', '.join(skip)}.")
    print("\nRefreshes a day later on: " + ", ".join(f"days {p['from']}-{p['to']}: {p['refreshes']}" for p in periods[1:]))


def report(c, plan, run, cp_rows, gate_results, given, show_price_guide=False):
    path, names = run["path"], tables.M["items"]
    name = lambda i: names.get(str(i), str(i))
    cp_map = {r[0]: r for r in cp_rows}
    L = ["rank", "level", "region", "gear", "skill", "relic"] + [n for n in c.ladders if n.startswith("cart")]
    extra = [n for n in ("pet", "affinity", "astral", "library", "gem 1", "dish") if n in c.ladders]

    print("# Unified Progression Plan (Days {}-{})\n".format(c.first, min(c.last, REAL_LAST)))
    print("| Day | Rank | Level | Regions | Gear | Skill | Relic | " + " | ".join(extra) + " | Server CP | EHP | DPS | PvE % | 1v1 PvP % |")
    print("|" + "---|" * (12 + len(extra)))
    show_days = sorted({
        c.first, *CHECKPOINTS, *c.targets,
        *[d for d in run["when"].get("rank", {}).values()],
    })
    for d in show_days:
        if d not in path or d > REAL_LAST:
            continue
        lv = path[d]["levels"]
        cp_s = cp_map.get(d)
        p = path[d]["power"]
        if cp_s:
            _, p, ehp, dps, pve, pvp = cp_s
            c_cols = f"{p:,.0f} | {ehp:,.0f} | {dps:,.0f} | {pve*100:.0f}% | {pvp*100:.0f}%"
        else:
            c_cols = f"{p:,.0f} | - | - | - | -"
        print(
            f"| {d} | {tables.RANKS[lv['rank']]['name']} | {lv['level']} | {lv['region']} | "
            f"{whole('gear', lv['gear'])} | {whole('skill', lv['skill'])} | {whole('relic', lv['relic'])} | "
            + " | ".join(str(lv.get(n, 0)) for n in extra)
            + f" | {c_cols} |"
        )

    print("\n## Ranks\n")
    for r, d in sorted(run["when"].get("rank", {}).items()):
        if r < len(tables.RANKS):
            print(f"- day {d}: {tables.RANKS[r]['name']} (opens day {tables.era_day(tables.RANKS[r]['era'])})")

    if gate_results:
        passed = sum(1 for r in gate_results if r[6] >= 0.5)
        print(f"\n## Grid Combat Gates ({passed}/{len(gate_results)} passed >=50% on arrival)\n")
        print("| Map | Day | Stage | CP | EHP | DPS | Win % | Req Mult | PvP % |")
        print("|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
        for mp, day, sid, pwr, ehp, dps, wr, rm, pvp in gate_results:
            print(f"| {mp} | {day} | {sid} | {pwr:,.0f} | {ehp:,.0f} | {dps:,.0f} | {wr*100:.0f}% | {rm:.2f}x | {pvp*100:.0f}% |")

    print("\n## In and Out (Core Currencies)\n\n| Item | Came in | Spent | Left |\n|---|---:|---:|---:|")
    for i in (1, 2, 3, 5, 7, 17, 31, 57, 61, 107, 110, 115, 118, 301, 302, 303, 304, 311, 1500, 41300, 41301, 41400, 42000, 42001, 42200):
        if i in run["came"] or i in run["spent"]:
            print(f"| {name(i)} | {run['came'].get(i, 0.0):,.0f} | {run['spent'].get(i, 0.0):,.0f} | {path[min(c.last, REAL_LAST)]['have'].get(i, 0.0):,.0f} |")

    print_shop_list(c, plan, run)
    if show_price_guide:
        print_price_guide(c, plan, run, given)

    print("\n## Limits, and the table each comes from\n")
    for what, table in c.limits:
        print(f"- {what}: {table}")
    print("\n## Not inside yet\n")
    for x in OUTSIDE:
        print(f"- {x}")


def tables_mark():
    """Which game tables a plan was made with."""
    h = hashlib.sha256()
    for name in ("planner_model.json", "planner_tables.json"):
        with open(os.path.join(tables.ROOT, "sim_port", "data", name), "rb") as f:
            h.update(f.read())
    return h.hexdigest()[:16]


T0 = time.time()


def say(*words):
    print(f"[{time.time() - T0:.0f} s]", *words, file=sys.stderr, flush=True)


def reported(given, cfg, c):
    """What an update says: {"levels": {ladder: level}, "have": {item: amount}}. A level counts as said when it differs from
    a new account's; with `inventory_exact` an item that is not listed is not held."""
    first = int(given["day"])
    said = build(given, {**cfg, "days": 1})
    said.strength.close()
    blank = build({"day": first}, {**cfg, "days": 1, "upgrades": []})
    blank.strength.close()
    levels = {n: l.start for n, l in said.ladders.items() if n in c.ladders and l.start != blank.ladders[n].start}
    held = tables.bag(given.get("inventory"))
    have = {i: said.have[i] for i in held}
    none = [i for i, v in (given.get("inventory") or {}).items() if not v]
    have.update({i: 0.0 for i in tables.bag({i: 1 for i in none}) if i not in have})
    if given.get("inventory_exact"):
        have.update({i: 0.0 for i in c.have if isinstance(i, int) and i not in have})
    if given.get("pet_xp") or "affinity" in levels:       # kept as points towards the next level
        have.update({i: v for i, v in said.have.items() if not isinstance(i, int) and v != blank.have.get(i, 0.0)})
    return {"day": first, "levels": levels, "have": {str(i): v for i, v in have.items()}}


def key(i):
    return int(i) if str(i).isdigit() else i


def differs(c, news):
    """The part of an update that is not what the plan expected, stocks to the last whole piece."""
    return {"day": news["day"], "levels": {n: v for n, v in news["levels"].items() if v != c.ladders[n].start},
            "have": {i: v for i, v in news["have"].items() if abs(v - c.have.get(key(i), 0.0)) >= 1.0}}


def limited(u):
    """Is there only so much of it to do or buy?"""
    return bool(u.cost) and "TP_GROSS" not in u.cost and bool(u.cap_daily or u.cap_weekly or u.cap_monthly or u.cap_season or u.cap_once or u.group_cap)


def todo(c, run=None):
    """What the plan asks to be done each day and to be checked off: {day: {what: times}}. Limited purchases and runs, in
    whole ones (the plan counts in parts: one is due when its parts add up), and upgrades in levels. Counted from the
    last update on, so that a later look at the same plan gives the same list."""
    out = {}
    log = [list(x) for x in getattr(c, "log", [[]])]
    if run:
        log[-1].append(({n: l.start for n, l in c.ladders.items()}, run))
    upgrades = [n for n, l in c.ladders.items() if not l.free and any(s.cost for s in l.steps)]
    for part in log:
        parts = {}
        for start, r in part:
            held = start
            for d in sorted(r["path"]):
                now = r["path"][d]["levels"]
                for n in upgrades:
                    if now[n] > held[n]:
                        out.setdefault(d, {})[n] = now[n] - held[n]
                held = now
            for n, days in r["used"].items():
                if n in c.uses and limited(c.uses[n]):
                    for d, x in days.items():
                        parts.setdefault(n, {})[d] = x
        for n, days in parts.items():
            total = 0.0
            for d in sorted(days):
                k = math.floor(total + days[d] + 0.02) - math.floor(total + 0.02)
                total += days[d]
                if k > 0:
                    out.setdefault(d, {})[n] = k
    return out


def marks(c, old, done):
    """How the checked list `done` {day: {what: times}} differs from what the account `c` has been taken to have done:
    [[day, what, times more or fewer]]. What is not checked was not done; today only counts what is checked. The whole list
    comes with every update, so a mark of an earlier day can be set or taken back at any time."""
    known = {(d, n): k for d, x in todo(c).items() if d < c.first for n, k in x.items()}
    for news in old["news"]:
        for d, n, k in news.get("marks", []):
            known[d, n] = known.get((d, n), 0) + k
    said = {(int(d), n): k for d, x in done.items() for n, k in x.items() if int(d) <= c.first}
    wrong = sorted({n for _d, n in said if n not in c.uses and n not in c.ladders})
    if wrong:
        raise SystemExit(f"not something the plan knows: {', '.join(wrong)}")
    return [[d, n, said.get((d, n), 0) - known.get((d, n), 0)] for d, n in sorted({*known, *said}) if said.get((d, n), 0) != known.get((d, n), 0)]


def remark(c, day, name, more):
    """Put a purchase, a run or an upgrade of an earlier `day` right: what was paid and got, and what its limits have left."""
    def stock(d, k):
        for i, v in d.items():
            c.have[i] = c.have.get(i, 0.0) + v * k          # may be short until all marks are in (`put`)

    if name in c.ladders:
        l = c.ladders[name]
        to = min(max(l.start + more, 0), len(l.steps))
        for s in l.steps[min(l.start, to):max(l.start, to)]:
            stock(s.cost, -1 if to > l.start else 1)
            stock(s.gives, 1 if to > l.start else -1)
        l.start = to
        return
    u = c.uses[name]
    stock(u.cost, -more)
    rank = next((r["path"][day]["levels"]["rank"] for part in reversed(getattr(c, "log", [[]])) for _s, r in part if day in r["path"]),
                c.ladders["rank"].start)            # what it gave went by the rank of that day
    stock(u.scaled, more * c.mult[rank])
    stock(u.flat, more)

    def count(box, k, by):
        box[k] = max(0.0, box.get(k, 0.0) + by)

    wk, mo = (day - 1) // 7, (day - 1) // 30
    if u.cap_daily and day == c.first:
        count(c.u0.setdefault("d", {}), name, more)
    if u.cap_weekly:
        count(c.u0["w"], (name, wk), more)
    if u.cap_monthly:
        count(c.u0["m"], (name, mo), more)
    if u.cap_season:
        count(c.u0["s"], (name, u.season_id), more)
    if u.cap_once:
        count(c.u0["o"], name, more)
    if u.group_cap:
        per = u.group_period or c.group_caps.get(u.group_cap, ("monthly", 0.0))[0]
        count(c.u0["g"], (u.group_cap, {"daily": day, "weekly": wk, "monthly": mo, "season": u.season_id}.get(per, 0)), more * u.group_weight)


def due(c, plan, changes):
    """A carried plan after `marks`: what was not bought is wanted again today, what was done today is no longer."""
    uses = dict(plan["uses"])
    for d, n, k in changes:
        if n in c.uses and (k < 0 or d == c.first) and c.uses[n].start_day <= c.first <= c.uses[n].end_day:
            uses[n, None, 0] = max(0.0, uses.get((n, None, 0), 0.0) - k)
    return {**plan, "uses": {q: x for q, x in uses.items() if x > 1e-9}}


def put(c, news):
    c.log = getattr(c, "log", [[]]) + [[]]
    for d, n, k in news.get("marks", []):
        remark(c, d, n, k)
    short = {i: v for i, v in c.have.items() if v < 0}
    c.have.update(dict.fromkeys(short, 0.0))
    c.short = short                 # spent on something that was not marked: the account must have had it
    for n, v in news["levels"].items():
        c.ladders[n].start = v
    for i, v in news["have"].items():
        c.have[key(i)] = v


def planned(c, on=True):
    """What the plan says is what is done, and materials belong to the upgrade due first. Off for a rough draft, which only wishes."""
    c.exact = c.own = on
    return c


def go_to(c, old, day):
    """Bring a fresh account to the morning of `day` along the saved plan, with every update on its own day."""
    stops = [n for n in old["news"] if n["day"] <= day] + [None]
    for news in stops:
        to = news["day"] if news else day
        if to > c.first:
            c.checking, c.snap_at, c.stop_day = False, frozenset([to - 1]), to - 1
            run = c.play(search.carry(old, c))
            c.log = getattr(c, "log", [[]])
            c.log[-1].append(({n: l.start for n, l in c.ladders.items()}, run))
            st = run["states"][to - 1]
            c.checking, c.snap_at, c.stop_day = True, frozenset(), 10 ** 6
            c.start_from(to, st)
            c.owed0 = {}                        # the plan names every purchase on its day: none waits from before
        if news:
            put(c, news)


def raise_gates(c, asks):
    """What the fights ask (open_areas, verify_fights): the Power an area opens at, and the area a fight's loot is paid with."""
    steps, c.moved = c.ladders["region"].steps, getattr(c, "moved", {})
    for what, x in asks.items():
        if str(what).startswith(DUNGEON):
            c.uses[what].power = x
            continue
        if str(what).startswith(ANY_RANK):
            c.uses[what[len(ANY_RANK):]].outrank = 0
            continue
        if ":" not in str(what):
            steps[int(what)].power = x
            continue
        n, sid = map(int, what.split(":"))
        frm, to = steps[c.moved.get(what, n)].gives, steps[int(x)].gives
        for i, v in FIGHTS[n][sid][1].items():
            left = frm.get(i, 0.0) - v
            frm[i] = left if left > 1e-9 else 0.0
            to[i] = to.get(i, 0.0) + v
        c.moved[what] = int(x)


def improve(c, plan, a, seconds, undo=0.0, items=()):
    """Work `plan` out as one whole (planner/yplay/lp.rs) until it gets no better, or for `seconds`; with `undo`, a short search around it
    instead. Then play it with every check on. What the real fights ask holds from then on, and it goes on with that when the plan
    is worse for it. Returns (plan, run, {what the fights ask})."""
    asks, checking, c.checking = {}, c.checking, False     # the finished plan is checked, not every step on the way to it
    while True:
        s = search.Search(c)
        try:
            if undo:
                plan, said = s.better(plan, seconds, a.threads, undo=undo, items=items)
            else:
                plan, said = s.one(plan, a.threads, seconds, say), ""
        finally:
            s.close()
        if said:
            say("  " + "; ".join(x for x in said.strip().splitlines() if x.startswith(("start", "best", "undo"))))
        run = c.play(plan)
        if not (a.no_grid_check or undo or asks):       # the better plan may win some fights sooner; once, after that areas only wait longer
            run, asks = settle(c, plan)
        while not a.no_grid_check:          # loot that has to wait: played again; an area that has to wait: searched again
            more, lost, fought = verify_fights(c, run)
            areas = sum(":" not in str(k) for k in more)
            runs, failed, played = dungeon_asks(c, run, every="new")
            raise_gates(c, runs)
            more.update(runs)
            say(f"  {fought} fights, {len(lost)} lost at first; {areas} areas ask for more Power, {len(more) - areas - len(runs)} fights put off; {played} dungeon runs played, {len(failed)} planned ones fail")
            asks.update(more)
            if areas or not more:
                break
            run = c.play(plan)
        else:
            areas = 0
        if not areas:
            c.checking = checking
            return plan, c.play(plan) if checking else run, asks


def proven(c, plan, run, until=None):
    """The plan as played (`run`), and every fight of it won: an area it cannot win yet waits, and the plan is played again.
    Only fights to day `until`. Returns (run, {what the fights ask})."""
    asks, every, first = {}, "new", True        # only what a weaker build has not cleared yet, until nothing moves any more; then every planned run
    while True:
        seen = up_to(run, until)
        more, lost, fought = verify_fights(c, seen)
        runs, failed, played = dungeon_asks(c, seen, every=every)
        if not first:                           # from here on a demand only goes up, as an area's always does, so this ends; `settle` may lower it again
            runs = {k: x for k, x in runs.items() if not str(k).startswith(DUNGEON) or x > c.uses[k].power}
        raise_gates(c, runs)
        more.update(runs)
        say(f"  {'whole plan' if until is None else f'to day {until}'}: {fought} fights, {len(lost)} lost at first; {played} dungeon runs, {len(failed)} fail")
        if not more and every == "all":
            return run, asks
        every = "new" if more else "all"
        if more:
            asks.update(more)
            run, first = c.play(plan), False


def worth(c, run):
    """The solver around a finished path, for what things are worth (shop list, price guide)."""
    try:
        return {k: v for k, v in c.solve(run["path"]).items() if k in ("days", "shadow")}
    except Exception as e:                      # the plan itself does not need it
        say(f"no prices: {e}")
        return {"days": [c.last], "shadow": {}}


def store(a, plan, run, asks, prices, base, cfg, last, news, past=None, stage=None):
    """The plan file: the account it began with, every day's part of the plan, what was reported on the way, and the prices."""
    path = {**(past or {}), **{str(d): round(p["power"]) for d, p in run["path"].items()}}
    tmp = a.plan + ".tmp"
    search.save(plan, tmp, base=base, cfg={k: v for k, v in cfg.items() if k != "days"}, last=last, tables=tables_mark(), news=news, **({} if stage is None else {"stage": stage}),
                asks={str(k): v for k, v in asks.items()}, power=path,
                prices={"days": prices["days"], "shadow": [[i, k, v] for (i, k), v in prices["shadow"].items() if v]})
    os.replace(tmp, a.plan)


def season_ends(first, last):
    return [e for _s, e in sorted(tables.season_bounds().values()) if first <= e < last] + [last]


def extend(account, plan, first, cut):
    """The plan taken from day `cut` on to the account's last day. The season before was planned to its own end and saved
    nothing for the next one, so it is also planned anew from its middle and from its start; what plays best is kept."""
    start = max(first, max((s for s, _e in tables.season_bounds().values() if s <= cut), default=first))
    tried = {}

    def from_day(day):
        c = account()
        try:
            found = search.solve_from(c, plan, day)
            tried[day] = (c.score(planned(c).play(found)), found)
        except Exception as e:                  # the other days may still give a plan
            say(f"  from day {day + 1}: {e}")
        finally:
            c.strength.close()

    jobs = [threading.Thread(target=from_day, args=(d,)) for d in sorted({cut, (start + cut) // 2, start})]
    for j in jobs:
        j.start()
    for j in jobs:
        j.join()
    if not tried:
        raise SystemExit("no starting plan for the next season")
    say("  planned anew from day: " + ", ".join(f"{d + 1} {s:.4f}" for d, (s, _p) in sorted(tried.items())))
    return max(sorted(tried.items()), key=lambda x: x[1][0])[1][1]


# Seasons after its own that an update is searched with (`refresh`): what is spent now is missed, and what is earned pays, later on.
AHEAD = 2


def draft(given, cfg, a, plan, asks, cut, first, last):
    """The whole span season by season, without a search: the long view the
    seasons are then worked out in."""
    for end in [e for e in season_ends(first, last) if e > cut]:
        def account():
            x = build(given, {**cfg, "days": end - first + 1})
            raise_gates(x, asks)
            return x

        c = account()
        if plan is None:
            c.checking = False
            plan = search.from_run(c, c.play(c.solve(c.play(c.spree())["path"])))
        else:
            plan = extend(account, plan, first, cut)
        run = planned(c).play(plan)
        if not a.no_grid_check:
            run, more = settle(c, plan)
            asks = {**asks, **more}
        say(f"draft to day {end}: average Power {c.average(run):,.0f}")
        store(a, plan, run, asks, {"days": [end], "shadow": {}}, given, cfg, end, [], stage=0)
        c.strength.close()
        cut = end
    return plan, asks


# Solver steps a season gets on its own, before all days are worked out together, and how often a season may be worked out
# again with what its fights asked.
# A season is worked out until a step gains less than SEASON_LEAST (mean log score): no step is known to be the last before it
# is made, and the ones after a small one were smaller (facts FG191)
SEASON_STEPS, SEASON_TRIES, SEASON_LEAST = 8, 2, 0.01


def season_anew(account, a, now, first, cut, own, end):
    """The days after `cut` up to `end` worked out on their own along the plan `now` (as `played` in `new_plan` gives it), and put
    back into it: `own` is the end of the season itself; `account(day)`: the account from `first` to that day. Returns the whole
    plan that plays best, and its score, before any fight."""
    _score, plan, _run, asks, c = now
    n, w, old = cut - first + 1, account(end), as_saved(plan)
    raise_gates(w, asks)
    w.checking = False
    try:
        if n:
            w.snap_at, w.stop_day = frozenset([cut]), cut
            st = w.play(search.carry(old, w))["states"][cut]
            w.snap_at, w.stop_day = frozenset(), 10 ** 6
            w.start_from(cut + 1, copy.deepcopy(st))
            w.owed0 = {}                        # the plan names every purchase on its day, as in `go_to`
        s = search.Search(w)
        try:
            got = s.one(search.carry(old, w), a.threads, 1e9, lambda _x: None, rounds=SEASON_STEPS, least=SEASON_LEAST)
        finally:
            s.close()
    finally:
        w.strength.close()
    tried, judge = [], search.Search(c)
    try:
        for upto in sorted({own, end}):
            m = upto - cut
            near = {q: v[:m] for q, v in got["levels"].items()}
            uses = {k: x for k, x in plan["uses"].items() if not n <= k[2] < n + m}
            uses.update({(q, None, k + n): x for (q, _r, k), x in got["uses"].items() if k < m})
            for catch_up in (True, False):
                after = then(near, {q: v[n:] for q, v in plan["levels"].items()}, m, catch_up)
                p = {**plan, "levels": {q: v[:n] + after[q] for q, v in plan["levels"].items()}, "uses": uses}
                _rows, said = judge.play(p)
                tried.append((float(said.split("score ")[1].split(",")[0]), p))
    finally:
        judge.close()
    score, plan = max(tried, key=lambda x: x[0])
    return plan, score


def by_season(account, a, best, first, last, played, done=0, keep=None):
    """Every season worked out with the next one behind it, one after another along the plan as it then is: a far smaller problem
    than all days at once. After each the whole plan is played with every fight won (`played`), fought to the end of the season
    behind it: the days after that are worked out anew later, and all are fought at the end. It is kept only if it is better
    so, and if not, the season is worked out once more with what the fights asked. `done`: so many seasons were worked out
    before; `keep(plan as played, seasons done)` is told after each. Returns the plan as `played` gives it. A season that nothing new reaches costs one step and no fights."""
    ends, t0, start, fought = season_ends(first, last), time.time(), best, last      # fought: the day to which every fight of `best` is won
    for i, own in enumerate(ends):
        if i < done:
            continue
        cut, end, now, better = ends[i - 1] if i else first - 1, ends[min(i + 1, len(ends) - 1)], best, False
        if cut >= REAL_LAST or time.time() - t0 >= a.seconds:          # the repeated season is not played by anyone
            break
        for _again in range(SEASON_TRIES):
            plan, hoped = season_anew(account, a, now, first, cut, own, end)
            if hoped <= best[0] + 1e-5:
                say(f"  [{time.time() - t0:.0f} s] days {cut + 1}-{end}: nothing better than {best[0]:.4f}")
                break
            got = played(plan, now[3], opened=True, until=None if end == last else end)
            if now is not best:
                now[4].strength.close()
            now, better = got, got[0] > best[0]
            say(f"  [{time.time() - t0:.0f} s] days {cut + 1}-{end}, with every fight won: {got[0]:.4f}" + ("" if better else f", no better than {best[0]:.4f}"))
            if better:
                break
        if better:
            if best is not start:
                best[4].strength.close()
            best, fought = now, end
        elif now is not best:
            now[4].strength.close()
        if keep:
            keep(best, i + 1)
    if fought != last:
        best[4].strength.close()
        best = played(best[1], best[3], opened=True)
        say(f"  [{time.time() - t0:.0f} s] all days fought: {best[0]:.4f}")
    if best is not start and best[0] <= start[0]:
        best[4].strength.close()
        return start
    if best is not start:
        start[4].strength.close()
    return best


def then(near, far, n, catch_up=True):
    """Levels wanted: `near` for its `n` days, `far` after that: its own levels, or as many more a day as it adds from there.
    What only later seasons have is in `far` alone."""
    def after(q, v):
        by = 0.0 if catch_up or not n else near[q][-1] - v[n - 1]
        return [max(x + by, near[q][-1]) for x in v[n:]]
    return {q: near[q] + after(q, v) if q in near else v for q, v in far.items()}


def player(account, a, last):
    def played(plan, asks, opened=False, until=None):
        """(score, plan, run, asks, account) over all days with every fight (to day `until`) won; `opened`: areas may also open sooner."""
        c = account(last)
        raise_gates(c, asks)
        c.checking = False
        run = c.play(plan)
        if not a.no_grid_check:
            if opened:
                run, more = settle(c, plan, until)
                asks = {**asks, **more}
            run, more = proven(c, plan, run, until)
            asks = {**asks, **more}
        return c.score(run), plan, run, asks, c
    return played


def as_saved(plan):
    """A plan the way its file has it."""
    uses = {}
    for (n, _r, k), x in plan["uses"].items():
        if x > 1e-9:
            uses.setdefault(str(plan["days"][k]), []).append([n, x])
    return dict(days=plan["days"], levels=plan["levels"], uses=uses)


def new_plan(given, cfg, a):
    """A draft of the whole span first, or the plan of `--start-from`. Then all days are worked out together, step by step
    (planner/yplay/lp.rs), and after every step every fight is fought: what the fights ask holds for the next step. The best plan with all
    its fights won is kept and saved after each step; a plan file that was left half way is taken further."""
    span = build(given, cfg)
    first, last = span.first, span.last
    plan, asks, cut, done = None, {}, 0, 0
    if os.path.exists(a.plan) and not a.new:
        with open(a.plan, encoding="utf-8") as f:
            old = search.read(f)
        plan, asks, cut = join(old, 10 ** 6, dict(days=[], levels={n: [] for n in old["levels"]}, uses={})), old["asks"], old["last"]
        done = old.get("stage", 0) if cut == last else 0
        if cut == REAL_LAST < last:             # from before plans looked a season past the tables
            plan, cut = search.carry(old, span), last
    elif a.start_from:
        with open(a.start_from, encoding="utf-8") as f:
            old = search.read(f)
        if old["base"].get("day", 1) != first or old["last"] not in (last, min(last, REAL_LAST)) or old["cfg"].get("class_line", "Shushi") != cfg["class_line"]:
            raise SystemExit("--start-from: that plan is for other days or another class")
        plan, asks, cut = search.carry(old, span), old["asks"], last
    span.strength.close()
    if cut < last:
        plan, asks = draft(given, cfg, a, plan, asks, cut, first, last)
    ends = season_ends(first, last)
    t0, bare = time.time(), {"days": [last], "shadow": {}}

    def keep(x, seasons):
        """Saved after every season, so that a run that is cut off goes on from there; the stage of a finished plan is higher."""
        store(a, x[1], x[2], x[3], bare, given, cfg, last, [], stage=min(seasons, len(ends) - 1))

    account = lambda end: planned(build(given, {**cfg, "days": end - first + 1}))
    played = player(account, a, last)

    def tell(what, x):
        say(f"[{time.time() - t0:.0f} s] {what}: {x[0]:.4f}, average Power {x[4].average(x[2]):,.0f}, day {min(last, REAL_LAST)} {x[2]['path'][min(last, REAL_LAST)]['power']:,.0f}"
            + (f", to that day {sum(p['worth'] for d, p in x[2]['path'].items() if d <= REAL_LAST) / sum(d <= REAL_LAST for d in x[2]['path']):.4f}" if last > REAL_LAST else ""))

    best = played(plan, asks)
    tell("whole plan to begin with", best)
    keep(best, done)
    if len(ends) > 2:                           # else a season and the next are as much as all days together
        best = by_season(account, a, best, first, last, played, done, keep)
    now = best
    tell("season by season", best)
    known, idle = {}, 0
    while idle < 2 and time.time() - t0 < a.seconds:
        s = search.Search(now[4])
        try:
            found = s.one(now[1], a.threads, a.seconds, say, rounds=1, known=known)
        finally:
            s.close()
        if found["levels"] == now[1]["levels"] and found["uses"] == now[1]["uses"]:
            break                               # no width gains anything: once more would be the same question
        got = played(found, now[3], opened=True)
        tell("  with every fight won", got)
        idle = 0 if got[0] > best[0] + search.SMALL else idle + 1      # the fights may ask more than a step gains: one more try with that known
        if now is not best:
            now[4].strength.close()
        now = got
        if got[0] > best[0] + 1e-9:
            best[4].strength.close()
            best = got
            store(a, best[1], best[2], best[3], bare, given, cfg, last, [], stage=len(ends) - 1)
            say("  saved")
    if now is not best:
        now[4].strength.close()
    _score, plan, run, asks, c = best
    near = build(given, {**cfg, "days": ends[min(1, len(ends) - 1)] - first + 1})     # as after a report: what things are worth, this season and the next
    raise_gates(near, asks)
    prices = worth(near, near.play(search.carry(as_saved(plan), near)))
    near.strength.close()
    store(a, plan, run, asks, prices, given, cfg, last, [], stage=len(ends))
    c.checking = True
    run = c.play(plan)                          # every rule checked, once, on the plan as it is handed over
    fights = [] if a.no_grid_check else entrance_fights(c, run, _combat_gates())
    return c, {**plan, **prices}, run, fights


def join(old, first, plan):
    """The plan's days before `first` as they were, then the new ones."""
    n = sum(1 for d in old["days"] if d < first)
    return dict(days=old["days"][:n] + plan["days"], levels={q: old["levels"][q][:n] + v for q, v in plan["levels"].items() if q in old["levels"]},
                uses={**{(q, None, k): x for k in range(n) for q, x in old["uses"].get(str(old["days"][k]), [])},
                      **{(q, r, k + n): x for (q, r, k), x in plan["uses"].items()}})


def new_tables(a, old, account, c, news, changes, first, last, cfg):
    """The game itself has changed (an event, a patch): what it brings can move any later day. Every season from today on is worked
    out again along the plan, one after another, so what one leaves behind reaches the next; one that is not touched takes a step."""
    put(c, news)
    news["marks"] = changes
    plan = due(c, search.carry(old, c), changes)
    c.strength.close()

    def today(end):
        c = account(end)
        put(c, news)
        return c

    def after(end):
        """Without what the fights ask: `played` and the seasons bring that themselves, and it may be more by then."""
        return planned(today(end))

    played = player(after, a, last)
    start = played(plan, old["asks"])
    say(f"the game tables have changed: every season from day {first} on once more; as it was: {start[0]:.4f}, average Power {start[4].average(start[2]):,.0f}")
    _score, plan, run, asks, c = by_season(after, a, start, first, last, played)
    say(f"now: {_score:.4f}, average Power {c.average(run):,.0f}")
    ends = season_ends(first, last)
    near = after(ends[min(1, len(ends) - 1)])
    raise_gates(near, asks)
    prices = worth(near, near.play(search.carry(as_saved(plan), near)))
    near.strength.close()
    c.checking = True
    run = c.play(plan)
    done = [] if a.no_grid_check else entrance_fights(c, run, _combat_gates())
    store(a, join(old, first, plan), run, {**old["asks"], **asks}, prices, old["base"], cfg, last, [x for x in old["news"] if x["day"] <= first] + [news],
          past={d: p for d, p in old["power"].items() if int(d) < first})
    return c, {**plan, **prices}, run, done


def refresh(given, cfg, a):
    with open(a.plan, encoding="utf-8") as f:
        old = search.read(f)
    first, last = int(given.get("day", 1)), old["last"]
    if not old["base"].get("day", 1) <= first <= last:
        raise SystemExit(f"the saved plan covers days {old['base'].get('day', 1)}-{last}: make a new one with --new")
    cfg = {**old["cfg"], **{k: v for k, v in cfg.items() if k == "upgrades"}}

    def account(until):
        c = planned(build(old["base"], {**cfg, "upgrades": [], "days": until - old["base"].get("day", 1) + 1}))
        raise_gates(c, old["asks"])
        go_to(c, old, first)
        return c

    c = account(last)
    changes = marks(c, old, given["done"]) if "done" in given else []
    if changes:
        put(c, {"levels": {}, "have": {}, "marks": changes})
    news = differs(c, reported(given, cfg, c)) if given != old["base"] else {"day": first, "levels": {}, "have": {}}
    shadow, days = {(key(i), k): v for i, k, v in old["prices"]["shadow"]}, old["prices"]["days"]
    k0 = next((k for k, d in enumerate(days) if d >= first), len(days) - 1)
    prices = {"days": days[k0:], "shadow": {(i, k - k0): v for (i, k), v in shadow.items() if k >= k0}}
    fights = lambda run: [] if a.no_grid_check else entrance_fights(c, run, _combat_gates())
    if old["tables"] == tables_mark() and not news["levels"] and not news["have"] and not changes:
        say("nothing differs from the plan: it stays as it is")
        plan = search.carry(old, c)
        run = c.play(plan)
        return c, {**plan, **prices}, run, fights(run)
    if changes:
        say(f"{sum(1 for x in changes if x[2] < 0)} thing(s) not done after all, {sum(1 for x in changes if x[2] > 0)} done beyond the plan")
    say("differs from the plan: " + ", ".join([f"{n} {v}" for n, v in news["levels"].items()] + [f"{tables.M['items'].get(i, i)} {v:,.0f}" for i, v in news["have"].items()][:12]))
    if old["tables"] != tables_mark():
        return new_tables(a, old, account, c, news, changes, first, last, cfg)
    # what came in today is spent within the seasons a new plan would judge this day by; the days after that keep their plan
    ends, box = season_ends(first, last), {}
    near, side = account(ends[min(AHEAD, len(ends) - 1)]), account(ends[min(1, len(ends) - 1)])
    put(c, news)
    news["marks"] = changes
    for x in (near, side):
        put(x, news)
    plan, start = due(c, search.carry(old, c), changes), due(near, search.carry(old, near), changes)
    touched = {*news["levels"], *(n for _d, n, _k in changes)}
    moved = sorted({*news["have"], *(str(i) for q in touched if q in c.ladders for s in c.ladders[q].steps for d in (s.cost, s.gives) for i in d),
                    *(str(i) for q in touched if q in c.uses for d in (c.uses[q].cost, c.uses[q].flat, c.uses[q].scaled) for i in d)})
    job = threading.Thread(target=lambda: box.update(worth(side, side.play(start))))
    job.start()
    found, _run, asks = improve(near, start, a, a.refresh_seconds, undo=a.refresh_seconds, items=moved)
    near.strength.close()
    raise_gates(c, asks)
    n = len(found["days"])
    uses = {**found["uses"], **{k: x for k, x in plan["uses"].items() if k[2] >= n}}
    fresh = [{**plan, "levels": then(found["levels"], plan["levels"], n, x), "uses": uses} for x in ((True, False) if n < len(plan["days"]) else (True,))]
    (kept, plan, run), *new = [(c.score(r), p, r) for p in (plan, *fresh) for r in (c.play(p),)]
    new = max(new, key=lambda x: x[0])
    say(f"average Power {c.average(run):,.0f} with the old plan, {c.average(new[2]):,.0f} with the new one")
    if new[0] > kept:
        _score, plan, run = new
    job.join()
    side.strength.close()
    done = fights(run)
    store(a, join(old, first, plan), run, {**old["asks"], **asks}, box, old["base"], cfg, last, [x for x in old["news"] if x["day"] <= first] + [news],
          past={d: p for d, p in old["power"].items() if int(d) < first})
    return c, {**plan, **box}, run, done


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("--days", type=int, default=None)
    ap.add_argument("--plan", help="the saved plan (default: <input>_plan.json)")
    ap.add_argument("--new", action="store_true", help="make the plan afresh even if there is one")
    ap.add_argument("--start-from", metavar="PLAN", help="a new plan that begins with this saved one instead of a draft")
    ap.add_argument("--seconds", type=float, default=4 * 3600.0, help="no new step of a new plan is begun after this; it ends sooner once nothing gets better")
    ap.add_argument("--refresh-seconds", type=float, default=15.0, help="search time after an inventory update")
    ap.add_argument("--threads", type=int, default=max(1, (os.cpu_count() or 2) // 2))
    ap.add_argument("--rank-bracket", type=int, default=100)
    ap.add_argument("--bounties-per-day", type=float, default=0.0)
    ap.add_argument("--plot-helps-per-day", type=float, default=0.0)
    ap.add_argument("--market-band", choices=("low", "standard", "high"), default="standard")
    ap.add_argument("--min-season-score", type=float, default=0.0)
    ap.add_argument("--region-power", type=float, default=1.0, help="share of the recommended Power an area waits for until its fights have been played; then the fights decide")
    ap.add_argument("--price-guide", action="store_true")
    ap.add_argument("--no-grid-check", action="store_true")
    ap.add_argument("--monthly-pass", action="store_true")
    ap.add_argument("--monthly-budget", type=float, default=0.0)
    ap.add_argument("--no-cooking", action="store_true")
    ap.add_argument("--no-gems", action="store_true")
    ap.add_argument("--no-prayers", action="store_true")
    ap.add_argument("--guild-members", type=int, default=None, help="members of the guild, you included (default: the input's guild_members, else 40)")
    ap.add_argument("--unique-friends", type=int, default=None, help="friends who are not in the guild: their home shops are visited too (default: the input's unique_friends, else 0)")
    ap.add_argument("--objective", choices=("cp", "combat"), default="cp")
    ap.add_argument("--class", dest="cls", choices=("knight", "duelist", "sorcerer", "sage"), default=None)
    ap.add_argument("--upgrade", action="append", default=[], metavar="LADDER=LEVEL", help="personal upgrade done since inventory snapshot (repeatable)")
    ap.add_argument("--json")
    a = ap.parse_args()
    global FIGHTERS
    FIGHTERS = max(1, a.threads)

    with open(a.input, encoding="utf-8") as f:
        given = json.load(f)
    if a.monthly_pass:
        given = {**given, "monthly_pass": True}
    cls_map = {"knight": "Huwei", "duelist": "Doushi", "sorcerer": "Shushi", "sage": "Xianzhe",
               "Huwei": "Huwei", "Doushi": "Doushi", "Shushi": "Shushi", "Xianzhe": "Xianzhe"}
    raw_cls = a.cls or given.get("class") or "sorcerer"
    class_line = cls_map.get(raw_cls, cls_map.get(str(raw_cls).lower()))
    if not class_line:
        raise SystemExit(f"unknown class {raw_cls!r}: use sorcerer, sage, knight or duelist")
    cfg = dict(
        days=a.days,
        rank_bracket=a.rank_bracket,
        bounties_per_day=a.bounties_per_day,
        plot_helps_per_day=a.plot_helps_per_day,
        market_band=a.market_band,
        min_season_score=a.min_season_score,
        region_power=a.region_power,
        no_cooking=a.no_cooking,
        no_gems=a.no_gems,
        no_prayers=a.no_prayers,
        guild_members=int(a.guild_members if a.guild_members is not None else given.get("guild_members", 40)),
        unique_friends=int(a.unique_friends if a.unique_friends is not None else given.get("unique_friends", 0)),
        monthly_budget=a.monthly_budget,
        objective=a.objective,
        class_line=class_line,
        upgrades=a.upgrade,
    )
    given = {**given, "region_power": a.region_power}
    first = int(given.get("day", 1))
    if first + int(a.days or given.get("days", GOAL_DAY)) - 1 == REAL_LAST:          # to the last day the tables know: judged a season further too
        a.days = cfg["days"] = GOAL_DAY - first + 1
    if not a.plan:
        a.plan = os.path.splitext(a.input)[0] + "_plan.json"
    unfinished = False
    if os.path.exists(a.plan) and not a.new:
        with open(a.plan, encoding="utf-8") as f:
            old = search.read(f)
        if (a.cls or given.get("class")) and class_line != old["cfg"].get("class_line", "Shushi"):
            raise SystemExit("the saved plan is for another class: make a new one with --new, or name another file with --plan")
        goal = min(first + int(a.days or given.get("days", GOAL_DAY)) - 1, GOAL_DAY)
        unfinished = given == old["base"] and not old["news"] and old["tables"] == tables_mark() and (old["last"] < goal or old.get("stage", 99) < len(season_ends(first, old["last"])))
        if old["last"] < min(goal, REAL_LAST) and not unfinished:
            say(f"NOTE: the saved plan ends on day {old['last']}, not day {goal}: only those days are brought up to date; --new plans the rest")
    c, plan, run, fights = (new_plan if a.new or unfinished or not os.path.exists(a.plan) else refresh)(given, cfg, a)
    try:
        cp_rows = [] if a.no_grid_check else checkpoint_combat(c, run, _combat_gates())
        report(c, plan, run, cp_rows, fights, given, show_price_guide=a.price_guide)

        if a.json:
            with open(a.json, "w", encoding="utf-8") as f:
                json.dump(
                    {
                        "days": {
                            str(d): {
                                "levels": {n: whole(n, v) for n, v in p["levels"].items()},
                                "power": p.get("power"),
                                "have": {str(k): round(v, 1) for k, v in p["have"].items()},
                            }
                            for d, p in run["path"].items() if d <= REAL_LAST
                        },
                        "when": {n: {k: d for k, d in v.items() if d <= REAL_LAST} for n, v in run["when"].items()},
                        "todo": {str(d): x for d, x in sorted(todo(c, run).items()) if d <= REAL_LAST},
                        "shop": shop_list(c, plan, run),
                        "used": {k: {str(d): round(n, 3) for d, n in v.items() if d <= REAL_LAST} for k, v in run["used"].items() if min(v, default=REAL_LAST + 1) <= REAL_LAST},
                        "checkpoints": [
                            {"day": d, "cp": cp, "ehp": ehp, "dps": dps, "pve_win": pve, "pvp_win": pvp}
                            for d, cp, ehp, dps, pve, pvp in cp_rows
                        ],
                    },
                    f,
                )
    finally:
        if c.strength:
            c.strength.close()


if __name__ == "__main__":
    main()
