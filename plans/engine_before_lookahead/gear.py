"""Gear enhancement: five pieces together."""
from ..frame import Ladder, Step
from ..tables import M, RANKS, amounts, BLOCK

PIECES = 5


def add(c, start):
    top = max(r["equip_cap"] for r in RANKS)
    need = lambda lv: next(i for i, r in enumerate(RANKS) if r["equip_cap"] >= lv)
    raw_lvs = start.get("gear_levels") or (start.get("real") or {}).get("gear_levels")
    if raw_lvs:
        piece_lvs = [int(x) for x in raw_lvs[:PIECES]] + [0] * max(0, PIECES - len(raw_lvs))
        gear_start = int(start.get("gear", min(piece_lvs)))
        steps = [
            Step(
                cost=amounts(M["upg"][str(lv)], cnt) if (cnt := sum(1 for x in piece_lvs if x < lv)) > 0 else {},
                needs=[("rank", need(lv))],
            )
            for lv in range(1, top + 1)
        ]
    else:
        gear_start = start.get("gear", 0)
        steps = [Step(cost=amounts(M["upg"][str(lv)], PIECES), needs=[("rank", need(lv))]) for lv in range(1, top + 1)]
    paid = [sum(x < lv for x in piece_lvs) for lv in range(1, top + 1)] if raw_lvs else None
    c.ladders["gear"] = Ladder("gear", gear_start, steps, block=BLOCK, strength=True, slots=PIECES, paid=paid)
    c.limit("A gear level costs its Raw Ore, Refined Ore and Rolla on each of 5 pieces", "TbEquipUpgradeMatInfo")
    c.limit("Gear level cap of the rank", "TbSystemLevelLimitInfo")
