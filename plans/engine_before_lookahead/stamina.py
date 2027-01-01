"""Stamina: what it comes from and what a tap or kill pays, times the rank's multiplier."""
from ..frame import Use
from ..tables import CONSTS, STAMINA, ROLLA, ORE, SAND, ESSENCE, amounts
from .rank import AREAS, DROP
from .region import reach, BED_HOURS

STAMINA_SPENT_TODAY = "STAMINA_SPENT_TODAY"
# TbRewardRuleInfo Id=1200 on overworld monster 5011 (Percent=0.30, weights 8600:1200:180:20 for meats 8000..8003)
MONSTER_MEAT = amounts([(8000, 0.258), (8001, 0.036), (8002, 0.0054), (8003, 0.0006)])


def add(c, start):
    c.hold[STAMINA] = CONSTS["stamina_cap"]
    c.hold[STAMINA_SPENT_TODAY] = 0.0
    c.have[STAMINA] += 150 if c.first == 1 else 0          # assumed, as the old planner
    c.income(STAMINA, CONSTS["stamina_regen"] * BED_HOURS)      # the free speed-up gives its 2 hours too (ExtraHangUpRewardList)
    c.income(STAMINA, 30, ("level", 18))                    # the Vault's free 30 a day
    cost_amt = float(CONSTS["stamina_cost"])
    cost, tap = {STAMINA: cost_amt}, CONSTS["tap"]
    spent_track = {STAMINA_SPENT_TODAY: cost_amt}
    for name, item in (("Rolla", ROLLA), ("Raw Ore", ORE), ("Chrono Sand", SAND), ("Battle Essence", ESSENCE)):
        flat_kill = {**spent_track, **MONSTER_MEAT} if item == ESSENCE else dict(spent_track)
        c.uses[f"stamina for {name}"] = Use(name, cost, scaled={item: tap[str(item)]}, flat=flat_kill)
    # monsters that drop a rank material still pay their Battle Essence and overworld meat drops (rule 1200)
    for item, chance in DROP.items():
        before = next((r for r, s in enumerate(c.ladders["rank"].steps) if item in s.cost), None)     # the rank first asking for it
        if item in AREAS and before is not None:
            c.uses[f"stamina for rank material {item}"] = Use(
                str(item),
                cost,
                flat={**spent_track, **MONSTER_MEAT, item: chance, ESSENCE: tap[str(ESSENCE)] * c.mult[before]},
                needs=[("region", reach(item))],
            )
    c.limit("5 Stamina an hour, 300 held at most, 5 a tap or kill", "TbItemInfo / TbEntityExtendParameterInfo")
    c.limit("30 free Stamina a day in the Vault", "TbShopGoodsPriceOffInfo")
    c.limit("What a tap, a kill and a tool pay, times the rank's multiplier", "TbRewardRuleInfo / TbLevelNumber")
