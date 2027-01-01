"""Ranks: date, level and materials needed; a rank multiplies what taps, kills and tools pay."""
from ..frame import Ladder, Step
from ..tables import M, RANKS, FOLLOWED, amounts, era_day

MATERIALS = {int(i) for r in RANKS for i in r["promo"]} - FOLLOWED
DROP = {int(i): p for i, p in M["table_rules"]["promo_drop"].items()}    # chance a kill drops it
AREAS = {int(i): [tuple(a) for a in v] for i, v in M["promo_areas"].items()}
for r in M["regions"]:          # and every region whose own fights or objects pay it
    for i in {int(x[0]) for x in r["loot"]} | {int(x[0]) for f in r["fights"] for x in f["loot"]}:
        if i in MATERIALS: AREAS.setdefault(i, []).append((r["map"], r["r"]))


def add(c, start):
    steps = []                      # steps[i] takes rank i to i + 1
    for before, r in zip(RANKS, RANKS[1:]):
        cost = {i: v for i, v in amounts(r["promo"], extra=MATERIALS).items() if i not in MATERIALS or i in DROP}
        steps.append(Step(cost=cost, day=era_day(r["era"]), needs=[("level", before["level_limit"])]))
    c.ladders["rank"] = Ladder("rank", start.get("rank", 1), steps, strength=True)
    c.materials |= MATERIALS
    c.mult = [r["mult"] for r in RANKS]
    c.limit("A rank needs the level cap of the rank before it, its materials and its Rolla", "TbPlayerSubRankInfo")
    c.limit("A rank opens on its server day", "TbRankKeepTimeInfo")
    c.limit("Rank materials no monster drops are taken as picked up once a region that has them is reached (no amount a day in the tables)", "TbItemMapLocationInfo")
