"""Does the Rust playback of the year plan (planner/yplay.rs) still equal the reference (year_calc/frame.py `play_draft`)?

python scripts/year_parity.py [plan.json ...]     # own plans, and any saved plan given; exit code 1 on a difference
Every level and the Power of every evening, for whole plans and for plans that go on from a later day."""
import copy, json, sys
import year
from year_calc import search

CFG = dict(rank_bracket=100, bounties_per_day=0.0, plot_helps_per_day=0.0, market_band="standard", min_season_score=0.0,
           region_power=0.0, no_cooking=False, no_gems=False, no_prayers=False, guild_members=40, monthly_budget=0.0,
           objective="cp", class_line="Shushi", upgrades=[])


def compare(c, plan, what):
    run, s = c.play_draft(plan), search.Search(c)
    try:
        rows, _said = s.play(plan)
    finally:
        s.close()
    for d, (power, levels) in zip(sorted(run["path"]), rows):
        p = run["path"][d]
        off = {n: (p["levels"][n], v) for n, v in levels.items() if p["levels"][n] != v}
        if off or abs(power / p["power"] - 1) > 1e-9:
            print(f"DIFFERS {what}: day {d}, Power {p['power']:.0f} and {power:.0f}, levels {dict(list(off.items())[:5])}")
            return 1
    print(f"same    {what}: {len(rows)} days")
    return 0


def later(c, plan, cut, what):
    plan = search.from_run(c, c.play(plan))         # what was really done: a wish long overdue does not know its day after a cut
    j = dict(days=plan["days"], levels=plan["levels"], uses={})
    for (n, _r, k), x in plan["uses"].items():
        j["uses"].setdefault(str(plan["days"][k]), []).append([n, x])
    c.snap_at = frozenset([cut])
    whole = c.play(plan)
    c.snap_at = frozenset()
    c.start_from(cut + 1, copy.deepcopy(whole["states"][cut]))
    rest = search.carry(j, c)
    part = c.play(rest)
    bad = [d for d, p in part["path"].items() if abs(p["power"] / whole["path"][d]["power"] - 1) > 1e-9]
    if bad:
        print(f"DIFFERS {what}: going on from day {cut + 1} leaves the plan on day {bad[0]}")
        return 1
    return compare(c, rest, f"{what}, from day {cut + 1}")


def main():
    wrong = 0
    for days, cut in ((60, 20), (120, 90)):         # with one and with two season ends
        c = year.build({"day": 1}, {**CFG, "days": days})
        plan = search.from_run(c, c.play(c.spree()))
        year.planned(c)
        wrong += compare(c, plan, f"plain spending, {days} days")
        s = search.Search(c)
        plan, _said = s.better(plan, 6, 4)
        s.close()
        wrong += compare(c, plan, f"searched, {days} days") or later(c, plan, cut, f"searched, {days} days")
        c.strength.close()
    for f in sys.argv[1:]:
        with open(f, encoding="utf-8") as fh:
            old = search.read(fh)
        first = old["base"].get("day", 1)
        c = year.build(old["base"], {**old["cfg"], "days": old["last"] - first + 1})
        year.raise_gates(year.planned(c), old["asks"])
        year.go_to(c, old, first)
        wrong += compare(c, search.carry(old, c), f) or later(c, search.carry(old, c), (first + old["last"]) // 2, f)
        c.strength.close()
    sys.exit(1 if wrong else 0)


if __name__ == "__main__":
    main()
