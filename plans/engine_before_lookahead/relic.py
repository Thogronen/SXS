"""Relic slots: twenty together. Badges are drawn as they come, at average odds."""
from ..frame import Ladder, Step, blocks
from ..strength import MAX_PULLS
from ..tables import M, RANKS, amounts

SLOTS = 20


def add(c, start):
    top = max(r.get("relic_cap", 0) for r in RANKS)
    need = lambda lv: next(i for i, r in enumerate(RANKS) if r.get("relic_cap", 0) >= lv)
    raw_lvs = start.get("relic_levels") or (start.get("real") or {}).get("relic_levels")
    if raw_lvs:
        relic_lvs = [int(x) for x in raw_lvs[:SLOTS]] + [1] * max(0, SLOTS - len(raw_lvs))
        relic_start = int(start.get("relic", min(relic_lvs)))
        cost = {
            lv: amounts(v, cnt) if (cnt := sum(1 for x in relic_lvs if x < lv)) > 0 else {}
            for lv, v in M["relics"]["level_costs"]
        }
    else:
        relic_start = start.get("relic", 1)
        cost = {lv: amounts(v, SLOTS) for lv, v in M["relics"]["level_costs"]}
    steps = [Step()] + [Step(cost=cost[lv], needs=[("rank", need(lv))]) for lv in range(2, top + 1)]
    paid = [0] + [sum(x < lv for x in relic_lvs) for lv in range(2, top + 1)] if raw_lvs else None
    c.ladders["relic"] = Ladder("relic", relic_start, steps, strength=True, slots=SLOTS, paid=paid)
    # Relic badge pulls as explicit strength=True ladders so LP prices Auroral Badges (301..304, 311) directly. The game sets
    # no limit on pulls and sells Rare badges without one (TbQuickBuyInfo), so the ladders end where the engine's counter does.
    real = start.get("real") or {}
    for bid, base in ((301, 50), (302, 25), (303, 15), (304, 5), (311, 10)):       # solver blocks only
        blk, n_steps = blocks(base, min(1200 * base, MAX_PULLS))
        start_b = max(0, min(int(real.get(f"badge_{bid}_pulls", start.get(f"badge_{bid}_pulls", 0))), n_steps))
        c.ladders[f"badge_{bid}"] = Ladder(
            f"badge_{bid}",
            start_b,
            [Step(cost={bid: 10.0}) for _ in range(n_steps)],
            block=blk,
            strength=True,
        )
    for bid in (99902, 99903, 99904):        # relics bought outright from the Mysterious Merchant (economy.py)
        c.ladders[f"badge_{bid}"] = Ladder(f"badge_{bid}", 0, [Step(cost={bid: 1.0}) for _ in range(200)], block=blocks(1, 200)[0], strength=True)
    c.limit("A relic level costs its Chrono Sand and Rolla on each of 20 slots (5 of one sand make 1 of the next)", "TbTreasureLevelInfo / TbItemMergeInfo")
    c.limit("Relic level cap of the rank", "TbSystemLevelLimitInfo")
    c.limit("10 Auroral Badges per relic 10-pull", "TbTreasurePoolInfo")
