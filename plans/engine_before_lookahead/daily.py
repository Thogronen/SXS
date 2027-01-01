"""What finished dailies, weeklies, sign-ins and the home's animals pay."""
from ..tables import M, CONSTS, SUB, XP, amounts
from .region import ORDER


def add(c, start):
    for t in M["daily_tasks"]:
        # an area opens later than the level such a task asks
        gate = ("region", ORDER.index(tuple(t["region"])) + 1) if t["region"] else ("level", t["level"])
        for i, v in amounts(t["items"]).items():
            c.income(i, v, gate)
    for t in M["weekly_tasks"]:
        if t["region"]: raise ValueError(f"a weekly task waits for an area, which the planner does not read: {t}")
        for i, v in amounts(t["items"]).items():
            if t["day"] <= 1:
                c.income(i, v / 7.0, ("level", t["level"]))
            else:       # a later season's task: its level is long passed by then
                for day in range(max(c.first, t["day"]), c.last + 1): c.once[day, i] += v / 7.0
    for i, v in amounts(M["home_rewards"]).items():
        c.income(i, v, ("level", CONSTS["daily_level"]))
    for day, items in M["daily_login"].items():
        for i, v in amounts(items).items():
            c.once[int(day), i] += v
    # the main quest line: paid once, with the region a quest names, else with its rank or levels
    for q in M["main_quests"]:
        got = amounts(q["items"])
        for i, v in q["items"]:
            if int(i) == 50: got[XP] = got.get(XP, 0.0) + v
        if q["region"]:
            if tuple(q["region"]) not in ORDER: continue
            at = "region", ORDER.index(tuple(q["region"])) + 1
        elif q["rank"]:
            if q["rank"] not in SUB: continue
            at = "rank", SUB[q["rank"]]
        else:
            at = next(((k, int(q[k])) for k in ("gear", "skill", "level") if q[k]), None)
        if at is None and c.first > 1: continue
        gives = c.ladders[at[0]].steps[at[1] - 1].gives if at else c.have
        for i, v in got.items(): gives[i] = gives.get(i, 0.0) + v
    c.limit("Main quests pay once, when their chain gets there", "TbTaskInfo")
    c.limit("Daily and weekly tasks open at their player level; all are finished", "TbTaskInfo")
    c.limit("Sign-in rewards by server day, home animals", "TbDailyRewardInfo / TbHomeRandomRewardTypeInfo")
