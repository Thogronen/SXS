"""Player level: experience, capped by rank; level achievements."""
from ..frame import Ladder, Step
from ..tables import M, RANKS, XP, amounts, rank_for_level, BLOCK


def add(c, start):
    exp = M["level_exp"]
    top = max(r["level_limit"] for r in RANKS)
    steps = [Step()] + [Step(cost={XP: exp[i + 1] - exp[i]}, needs=[("rank", rank_for_level(i + 1))]) for i in range(1, top)]
    for at, every, times, items in M["level_achievements"]:
        for n in range(max(times, 1) if every else 1):
            if 1 <= at + n * every <= top:
                g = steps[max(at + n * every, 1) - 1].gives
                for i, v in amounts(items).items(): g[i] = g.get(i, 0.0) + v
    c.ladders["level"] = Ladder("level", start.get("level", 1), steps, block=BLOCK, free=True, strength=True)
    # at the cap the bar still fills to just under the next level; the rest is lost
    c.hold[XP] = [exp[min(r["level_limit"] + 1, len(exp) - 1)] - exp[r["level_limit"]] for r in RANKS]
    c.limit("A level needs its experience", "TbLevelExp")
    c.limit("Level cap of the rank; experience past the cap is lost", "TbPlayerSubRankInfo")
