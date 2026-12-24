"""What gets done on one day, read from a planner run (M4b): the push, the promotion, the Bed claim, upgrades, and the hour of each.

run_plans(days) is the entry point: it runs scripts\\planner.py once, takes a State each morning, and builds that morning's plan
from what the run then manages that day. Clock times are assumed (A): they come from the planner's objects-per-hour and play hours."""
import math
import os
import re
import sys
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

from .state import State

KILL_CHANCE = 0.301                           # rank item per kill, as in planner.spend_stamina (T chance, A for the right map)


@dataclass
class Forecast:
    day: int
    push: Optional[str] = None                # furthest main region cleared
    push_by: Optional[int] = None             # hour it is done by
    regions: int = 0                          # regions cleared in all
    promote: Optional[str] = None
    promote_items: str = ""
    promote_by: Optional[int] = None
    bed_xp: int = 0
    bed_by: Optional[int] = None
    bed_wasted: int = 0                       # part of the claim that went over the level cap
    order: List[str] = field(default_factory=list)      # promote / bed / clear, in the order they happen
    gear_to: Optional[int] = None
    slot_to: Optional[int] = None
    level_end: Optional[int] = None
    next_rank: Optional[str] = None           # the promotion that is still ahead this morning
    next_level: Optional[int] = None
    next_day: Optional[int] = None
    next_missing: Dict[str, int] = field(default_factory=dict)       # every item still short this morning
    farm: Dict[str, int] = field(default_factory=dict)               # the part that only drops from kills
    farm_kills: int = 0
    upgrade_first: Optional[str] = None       # "gear" or "slot": the better buy this morning, by the planner's own rule
    gather: List[str] = field(default_factory=list)                    # what Stamina goes into, biggest first (rolla / ore / essence)

    @classmethod
    def from_log(cls, day: int, log: List[Tuple[int, int, str]], start: Dict[str, Any], end: Dict[str, Any], islands: List[str]) -> "Forecast":
        """`islands`: names of the main maps. Their numbered regions (Cinder Ridge XV) are the push; side areas (Crate Ruins III) only count."""
        f = cls(day=day, **start["next"])
        main = re.compile("(" + "|".join(map(re.escape, islands)) + r") [IVXLC]+$")
        side = None
        for _, h, t in (e for e in log if e[0] == day):
            m = re.match(r"day total: stamina (\d+) kills, (\d+) gold taps, (\d+) iron taps", t)
            if m:
                taps = dict(essence=int(m.group(1)), rolla=int(m.group(2)), ore=int(m.group(3)))
                f.gather = [k for k, v in sorted(taps.items(), key=lambda kv: -kv[1]) if v]
            m = re.match(r"promoted to (.+?) \(cost (.*?)\); ", t)
            if m and not f.promote:
                f.promote, f.promote_items, f.promote_by = m.group(1), m.group(2), h + 1
                f.order.append("promote")
            m = re.match(r"collected Bed ([\d,]+) XP", t)
            if m and not f.bed_xp:
                f.bed_xp, f.bed_by = int(m.group(1).replace(",", "")), h + 1
                f.order.append("bed")
            if t.startswith("cleared "):
                f.regions += 1
                name = re.sub(r" \(.*", "", t[8:])
                if main.match(name):
                    f.push, f.push_by = name, h + 1
                else:
                    side = (name, h + 1)
        if side and not f.push:
            f.push, f.push_by = side
        if f.push:
            f.order.append("clear")
        f.gear_to = end["up"] if end["up"] > start["up"] else None
        f.slot_to = end["slot"] if end["slot"] > start["slot"] else None
        f.level_end = end["level"]
        f.bed_wasted = start.get("wasted", 0)
        return f


def _next_promotion(p: Any, U: Any, names: Dict[int, str]) -> Dict[str, Any]:
    pr = p.promo()
    if not pr:
        return {}
    nxt, need, info = pr
    gap = {i: int(math.ceil(v - p.inv[i])) for i, v in need.items() if p.inv[i] < v}
    farm = {i: v for i, v in gap.items() if i not in (1, 2)}
    return dict(next_rank=U.rank_name(nxt), next_level=info["needs_level"], next_day=info["first_server_day"],
                next_missing={names.get(i, U.db().item(i)): v for i, v in gap.items()},
                farm={names.get(i, U.db().item(i)): v for i, v in farm.items()},
                farm_kills=int(math.ceil(max(farm.values()) / KILL_CHANCE)) if farm else 0)


def _upgrade_first(p: Any, planner: Any) -> Optional[str]:
    base = p.power()
    opts = [((p2 - base) / sum(planner.VALUE.get(i, 1) * v for i, v in cost.items()), name) for name, cost, p2 in p.upgrade_options()]
    return max(opts)[1] if opts else None


def run_days(days: int = 14, **planner_opts: Any) -> List[Dict[str, Any]]:
    """[{day, state, forecast}] for each day of one planner run; the state is the one at the first hour of play."""
    import planner
    import unlocks as U

    mornings: Dict[int, Dict[str, Any]] = {}

    class Recorder(planner.Planner):
        def tick(self, active):
            if active and self.day not in mornings:
                mornings[self.day] = dict(state=State.from_planner(self), up=self.up, slot=self.slot,
                                          next=dict(_next_promotion(self, U, planner.NAME), upgrade_first=_upgrade_first(self, planner)))
            return super().tick(active)

        def bed_collect(self, why):
            before = self.xp_lost
            super().bed_collect(why)
            if self.day in mornings:
                mornings[self.day]["wasted"] = mornings[self.day].get("wasted", 0) + int(self.xp_lost - before)

    p = Recorder(**planner_opts)
    ends = {r["day"]: r for r in p.run(days)}
    islands = [U.db().map_name(m) for m in planner.MAPS]
    return [dict(day=d, state=m["state"], forecast=Forecast.from_log(d, p.log, m, ends[d], islands)) for d, m in sorted(mornings.items())]


def run_plans(days: int = 14, **planner_opts: Any) -> List[Dict[str, Any]]:
    """One plan.json document per day of a planner run."""
    from .plan import build_plan
    from .resolver import ShortfallResolver
    from .season import SeasonEvaluator
    res, sev = ShortfallResolver(), SeasonEvaluator()
    return [build_plan(r["state"], resolver=res, season_eval=sev, forecast=r["forecast"]) for r in run_days(days, **planner_opts)]
