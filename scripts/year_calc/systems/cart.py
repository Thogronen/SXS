"""Carts: a level costs Wood, Stone and Rolla and pays more every hour. Statues raise the output."""
from ..frame import Ladder, Step
from ..tables import T, CONSTS, SAND, SANDS, FOLLOWED, ROLLA, WOOD, STONE, BLOCK
from .region import CART_BONUS, SIDE, BED_HOURS as HOURS     # the free speed-up runs the Carts too (TbFastHangUpInfo.HangUpIdList)

NAMES = ["Wood", "Stone", "Rolla", "Raw Ore", "Chrono Sand", "Battle Essence", "Treats"]
STATUE = ["Wood", "Stone", "Money", "RoughStone", "Sand", "Ganwu", "PetFood"]


def add(c, start):
    pass_ = 1.05 if start.get("monthly_pass") else 1.0
    for n, (item, opens, _) in enumerate(CONSTS["carts"]):
        item = SAND if item in SANDS else item
        if item not in FOLLOWED: continue
        rows = T["carts"][str(n + 3)]
        name = f"cart {NAMES[n]}"
        steps, was = [Step(flow={item: rows[0][4] / 1.1 * HOURS * pass_}, needs=[("level", opens)])], rows[0][4] / 1.1
        for lv, wood, stone, rolla, hourly in rows:
            steps.append(Step(cost={WOOD: wood, STONE: stone, ROLLA: rolla}, flow={item: (hourly - was) * HOURS * pass_}, needs=[("level", opens)]))
            was = hourly
        held = start.get("carts", [1] * 7)[n]
        bonus = lambda lv, k=STATUE[n]: 1.0 + CART_BONUS[lv["region"]][k] + sum(rows[lv.get(n, 0)][1][k] for n, rows in SIDE.items())
        c.ladders[name] = Ladder(name, held if opens <= start.get("level", 1) else 0, steps, block=BLOCK, factor=bonus)
    c.limit("A Cart opens at its player level; a level costs its Wood, Stone and Rolla", "TbHangUpInfo / TbFurnitureLevelRuleInfo")
