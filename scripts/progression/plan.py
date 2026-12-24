"""plan.json contract builder (M4). All wording is in words.py."""
from typing import Any, Dict, List, Optional
from .state import State, STAMINA
from .actions import action_catalog
from .forecast import Forecast
from .resolver import ITEM_NAME, ShortfallResolver
from .notices import generate_notices
from .season import SeasonEvaluator
from .words import say, when

NOW_ACTIONS = ("claim_bed", "spend_stamina", "mop_up", "upgrade_gear", "upgrade_skill_slot", "upgrade_relic")


def _list(d: Dict[str, int]) -> str:
    return ", ".join(f"{v:,} {k}" for k, v in d.items())


def _promotion_ahead(s: State, f: Forecast) -> bool:
    """A promotion is the thing to work on: something is still short for it and it is near, or everything is ready and it opens within 3 days."""
    if not f.next_rank or f.promote:
        return False
    days_left = max(0, (f.next_day or 0) - s.day)
    if s.level < (f.next_level or 0) or f.next_missing:
        return s.level >= (f.next_level or 0) - 8 or days_left <= 1
    return days_left <= 3


def _headline(s: State, f: Optional[Forecast], steps: List[dict]) -> Dict[str, str]:
    if f and f.push:
        return dict(today=say("today.push", region=f.push), today_how=say("today.push.how", first=say("lead." + steps[0]["id"])), today_by="")
    if f and f.promote:
        return dict(today=say("today.promote", rank=f.promote), today_how=say("today.promote.how", items=f.promote_items), today_by="")
    if f and _promotion_ahead(s, f):
        if s.level < (f.next_level or 0):
            how = say("today.prepare.level", level=f.next_level)
        elif f.next_missing:
            how = say("today.prepare.items", items=_list(f.next_missing))
        elif f.next_day and f.next_day > s.day:
            how = say("today.prepare.wait", when=when(f.next_day - s.day))
        else:
            how = say("today.prepare.open")
        return dict(today=say("today.prepare", rank=f.next_rank), today_how=how, today_by="")
    if steps:
        return dict(today=steps[0]["do"], today_how=steps[0]["how"], today_by="")
    return dict(today=say("today.nothing"), today_how=say("today.nothing.how"), today_by="")


def _forecast_steps(s: State, f: Forecast) -> List[dict]:
    """In the order a player does it: promote, claim, gather, upgrade, push. No clock times: the planner's hours are not deadlines."""
    out: List[dict] = []

    def add(id_, do, how, tone="blue"):
        out.append(dict(id=id_, do=do, how=how, why="", cost={}, by="", time="", tone=tone))

    capped = s.at_level_cap
    if f.promote:
        add("promote", say("step.promote", rank=f.promote),
            say("step.promote.capped" if capped else "step.promote.how", items=f.promote_items), "yellow")
    if capped and not f.promote and (f.bed_wasted or not f.bed_xp) and s.bed_xp >= 1000:
        add("hold", say("step.hold"), say("step.hold.how"), "yellow")
    elif f.bed_xp >= 1000:
        add("bed", say("step.bed"), say("step.bed.after" if capped and f.promote else "step.bed.how", xp=f"{f.bed_xp:,}"))
    if not f.push and f.farm and _promotion_ahead(s, f):
        add("farm", say("step.farm", items=_list(f.farm)), say("step.farm.how", kills=f.farm_kills, stamina=f"{5 * f.farm_kills:,}"), "yellow")
    elif f.gather and (f.gear_to or f.slot_to):
        add("gather", say("step.gather", what=" and ".join(say("gather." + k) for k in f.gather[:2])), say("step.gather.how"))
    if f.gear_to and f.slot_to:
        add("upgrade", say("step.slots_first" if f.upgrade_first == "slot" else "step.gear_first", plus=f.gear_to, level=f.slot_to), say("step.upgrade.how"))
    elif f.gear_to:
        add("upgrade", say("step.gear", plus=f.gear_to), say("step.upgrade.how"))
    elif f.slot_to:
        add("upgrade", say("step.slots", level=f.slot_to), say("step.upgrade.how"))
    if f.push:
        add("clear", say("step.clear", region=f.push), say("step.clear.one") if f.regions == 1 else say("step.clear.many", n=f.regions))
    return out


def _unlocked_dailies(s: State) -> List[dict]:
    """Only what is lost if skipped today, and only what this player has unlocked (gates from scripts\\unlocks.py)."""
    import unlocks as U          # forecast.py puts scripts\ on the path
    gates = {g.name: g for g in U.gates()}
    st = U.normal_state(U.State(s.level, s.rank if s.rank in U.SUBRANKS else None, s.day, frozenset(s.cleared_regions) or None))

    def is_open(*names):
        for n in names:                       # the next name is asked only when a gate depends on something the State does not know
            v = U.gate_status(gates[n], st)[0]
            if v is not None:
                return v
        return False

    rows = [
        ("vault", s.level >= 18),
        ("dungeon", is_open("Daily dungeon (entry)", "Daily: Complete Daily Dungeon once.")),
        ("arena", is_open("Arena", "Daily: Complete 1 Arena Challenge")),
        ("guild", is_open("Guild")),
        ("crucible", is_open("Daily: Challenge the Crucible of Hieromon and claim T1 rewards once")),
        ("ascent", is_open("Daily: Challenge Fantasia Ascent once to prove your strength.")),
    ]
    return [{"id": k, "do": say(f"daily.{k}"), "lost_if_skipped": True} for k, ok in rows if ok]


def build_plan(
    s: State,
    resolver: Optional[ShortfallResolver] = None,
    season_eval: Optional[SeasonEvaluator] = None,
    bot_snapshot: Optional[Dict[str, Any]] = None,
    shortfalls: Optional[List[Dict[str, Any]]] = None,
    forecast: Optional[Forecast] = None,
) -> Dict[str, Any]:
    """Assemble the unified plan.json contract consumed by the hub UI.

    With a forecast (forecast.py) the plan names the push, the promotion and the hours. Without one it can only list what is possible now."""
    res = resolver or ShortfallResolver()
    sev = season_eval or SeasonEvaluator()
    steps: List[Dict[str, Any]] = []

    # 1. Active shortfalls, through the resolver
    for sf in (shortfalls or []):
        opts = res.resolve(s, sf["item_id"], sf["need"], blocking=sf.get("blocking", True))
        if opts:
            top = opts[0]
            steps.append(dict(
                id=f"get:{sf['item_id']}",
                do=sf.get("label") or say("step.shortfall", amount=f"{int(sf['need'] - s.have(sf['item_id'])):,}", item=ITEM_NAME.get(sf["item_id"], "")),
                how=top.how, why=sf.get("why", say("why.blocked")), cost={str(k): int(v) for k, v in top.cost.items()},
                by="", time="now" if top.time_hours == 0 else f"~{top.time_hours:.0f} h",
                tone="yellow" if sf.get("blocking", True) else "blue"))

    # 2. The day's own steps, or what can be done right now
    if forecast:
        steps += _forecast_steps(s, forecast)
    if not steps:          # no forecast, or a day the forecast has nothing for (level cap reached, next era weeks away)
        for a in action_catalog(s):
            if a.can_do and a.id in NOW_ACTIONS and len(steps) < 5:
                steps.append(dict(id={"claim_bed": "bed"}.get(a.id, a.id), do=a.label, how=a.how, why="",
                                  cost={str(k): int(v) for k, v in a.costs.items()}, by="", time="now", tone="blue"))
    for n, st in enumerate(steps, 1):
        st["n"] = n

    today_list = _unlocked_dailies(s)
    notices = [dict(tone=n.tone, text=n.text, how=n.how, ends=n.ends, ends_day=n.ends_day, ends_hour=n.ends_hour, source=n.source)
               for n in generate_notices(s, already_shown={x["id"] for x in steps} | {x["id"] for x in today_list})]

    rank_goal = forecast.next_rank if forecast else None
    if not rank_goal:
        import unlocks as U
        if s.rank in U.SUBRANKS and U.SUBRANKS.index(s.rank) + 1 < len(U.SUBRANKS):
            rank_goal = U.rank_name(U.SUBRANKS[U.SUBRANKS.index(s.rank) + 1])

    bot_out = None
    if bot_snapshot:
        gap = s.level - int(bot_snapshot.get("level", s.level))
        bot_out = {
            "day": s.day,
            "you_level": s.level,
            "bot_level": int(bot_snapshot.get("level", s.level)),
            "gap": f"{gap:+d}",
            "you_power": int(s.power),
            "bot_power": int(bot_snapshot.get("power", 0)),
        }

    return {
        "at": f"server day {s.day}, {s.hour:02d}:00",
        "day": s.day,
        "level": s.level,
        "level_end": forecast.level_end if forecast else None,
        **_headline(s, forecast, steps),
        "times_assumed": False,
        "steps": steps,
        "today_list": today_list,
        "notices": notices,
        "goals": [{"name": say("goal.rank", rank=rank_goal), "next_step": 1 if steps else 0}] if rank_goal else [],
        "bot": bot_out,
        "season": sev.evaluate(s),
    }
