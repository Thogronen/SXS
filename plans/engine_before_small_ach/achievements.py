"""Achievements that count something (TbAchievementRawInfo): prayers, relic pulls, materials spent, gifts, dungeon grades, ...

What the plan does is counted as a stock of its own: every step or use that pulls, prays or spends also gives the count.
Thresholds paid once are a free ladder on that stock. What repeats for ever is a use of it at the average of one full turn."""
from collections import defaultdict

from ..frame import Ladder, Step, Use, blocks
from ..strength import GEM_LADDERS
from ..tables import DAWN, GEM_COST, M, SAND, BASIC_TREATS, TREATS_XP, amounts
from .region import FIRST, ORDER


def add(c, start):
    kinds = defaultdict(list)
    for counter, at, every, times, items in M.get("counter_achievements", []):
        kinds[counter].append((float(at), float(every), items))
    points = {int(i): float(v) for i, v in M.get("box_points", {}).items()}

    steps = lambda name: c.ladders[name].steps if name in c.ladders else []
    ladder_counts = {                   # counter: {ladder: what one step of it counts}
        "box_points": {f"badge_{i}": v for i, v in points.items()},
        "box_pulls": {f"badge_{i}": 1.0 for i in points},
        "element_pulls": {"badge_311": 1.0},
        "pet_rolls": {"pet_gacha": 10.0},
        "pet_points": {"pet_gacha": 10.0},
    }
    use_counts = {"prayers": {"standard prayer": 1.0}, "premium": {"covenite premium prayer": 1.0}}
    # Gem merges: what one step of a gem ladder, or one gem sold, takes; each tier is the merges of the gems in it and one more
    made = [0.0]
    for low, high in zip(GEM_COST, GEM_COST[1:]):
        made.append(made[-1] * high / low + 1.0)
    for name in GEM_LADDERS:
        if name in c.ladders:
            pieces = len({slot for slot, _lv in M["gems"]["sockets"]})
            for n, s in enumerate(c.ladders[name].steps):
                t = n // pieces
                s.gives["COUNT_gem_merges"] = made[t] - (made[t - 1] if t else 0.0)
    by = M.get("counted_by", {})
    # A: what the Vendor Booth, the quick buy, visits and the Mysterious Merchant take counts as spent in a shop; the Trading Post and the guild do not
    use_counts["shop_score"] = {n: float(by["shop_score"]) * u.cost[DAWN] for n, u in c.uses.items() if DAWN in u.cost and n.startswith(("dawn ", "myst "))} if by else {}
    use_counts["gem_merges"] = {"sell gem": made[4]} if "sell gem" in c.uses else {}
    a_day = {**({"conquest": (float(by["conquest"]), ("level", 15)), "arena_fights": (float(by["arena_fights"]), ("region", FIRST[12] + 1))} if by else {}),
             "trips": (float(M.get("travel", {}).get("trips", 0) or 0), ("level", 40)), "dungeon_days": (1.0, ("level", 10))}

    # What was counted before the first day. A: which prayers were Covenite is not known, so neither kind's first rewards are paid again
    prayed = 10.0 * c.ladders["prayer"].start if "prayer" in c.ladders else 0.0
    before = {"prayers": prayed, "premium": prayed, **{k: a * (c.first - 1) for k, (a, _) in a_day.items()}}

    # Pre-index steps once instead of rescanning all 209,304 steps per achievement counter
    steps_by_ladder = {}
    steps_by_spent = defaultdict(list)
    steps_by_given = defaultdict(list)
    for name, l in c.ladders.items():
        lst = []
        for n, s in enumerate(l.steps):
            rec = (name, l, s, n)
            lst.append(rec)
            for si in s.cost:
                steps_by_spent[si].append(rec)
            for gi in s.gives:
                steps_by_given[gi].append(rec)
        steps_by_ladder[name] = lst
    uses_by_spent = defaultdict(list)
    for uname, u in c.uses.items():
        for si in u.cost:
            uses_by_spent[si].append((uname, u))

    def count(counter, rows, by_ladder=None, spent=None, given=None):
        """Attach the counting to what is done and open the rewards on it."""
        token, held, counted = f"COUNT_{counter}", before.get(counter, 0.0), False
        if not any(amounts(items) for _, _, items in rows):
            return
        seen_steps = set()
        candidates = []
        for lname in (by_ladder or ()):
            candidates.extend(steps_by_ladder.get(lname, ()))
        if spent is not None:
            candidates.extend(steps_by_spent.get(spent, ()))
        if given is not None:
            candidates.extend(steps_by_given.get(given, ()))
        for name, l, s, n in candidates:
            key_s = (name, n)
            if key_s in seen_steps:
                continue
            seen_steps.add(key_s)
            k = (by_ladder or {}).get(name, 0.0) + (s.cost.get(spent, 0.0) if spent else 0.0) + (s.gives.get(given, 0.0) if given else 0.0)
            if k > 0:
                s.gives[token] = s.gives.get(token, 0.0) + k
                held += k if n < l.start else 0.0
                counted = True
        seen_uses = set()
        u_candidates = []
        for uname in use_counts.get(counter, ()):
            if uname in c.uses:
                u_candidates.append((uname, c.uses[uname]))
        if spent is not None:
            u_candidates.extend(uses_by_spent.get(spent, ()))
        for name, u in u_candidates:
            if name in seen_uses:
                continue
            seen_uses.add(name)
            k = use_counts.get(counter, {}).get(name, 0.0) + (u.cost.get(spent, 0.0) if spent else 0.0)
            if k > 0:
                u.flat = {**u.flat, token: u.flat.get(token, 0.0) + k}
                counted = True
        if counter in a_day and a_day[counter][0] > 0:
            c.income(token, *a_day[counter])
            counted = True
        if not counted:             # nothing in these days counts for it
            return
        once = defaultdict(lambda: defaultdict(float))
        for at, turn, items in rows:
            if not turn and at > held:
                for i, v in amounts(items).items():
                    once[at][i] += v
        done, ladder = held, []
        for at in sorted(once):
            ladder.append(Step(cost={token: at - done}, gives=dict(once[at])))
            done = at
        if ladder:
            c.ladders[f"count {counter}"] = Ladder(f"count {counter}", 0, ladder, block=blocks(10, 0)[0], free=True)
        turn = [(every, items) for _, every, items in rows if every]
        if turn:
            pays = defaultdict(float)
            for every, items in turn:
                for i, v in amounts(items).items():
                    pays[i] += v / every
            if pays:
                c.uses[f"count {counter}"] = Use(f"Repeating achievement: {counter}", cost={token: 1.0}, flat=dict(pays),
                                                 needs=[(f"count {counter}", len(ladder))] if ladder else [])
                c.counted.add(token)

    for counter, rows in kinds.items():
        kind, _, rest = counter.partition(":")
        if kind == "spent":
            count(counter, rows, spent=int(rest))
        elif kind == "season_score":
            count(counter, rows, given=f"SEASON_SCORE_{rest}")
        elif counter in ladder_counts or counter in use_counts or counter in a_day:
            count(counter, rows, by_ladder=ladder_counts.get(counter))
        elif kind == "demon":           # with the layer itself
            for at, _, items in rows:
                if 0 < at <= len(steps(f"demon {rest}")):
                    s = steps(f"demon {rest}")[int(at) - 1]
                    for i, v in amounts(items).items():
                        s.gives[i] = s.gives.get(i, 0.0) + v
        elif kind == "map":             # A: paid when the island's last region is done
            last = max((n for n, (mp, _) in enumerate(ORDER) if mp == int(rest)), default=None)
            if last is not None and last < len(steps("region")):
                for _, _, items in rows:
                    for i, v in amounts(items).items():
                        s = steps("region")[last]
                        s.gives[i] = s.gives.get(i, 0.0) + v
    # Experience fed to the best Fantomon (all share one level here); its Season Levels are left out
    if "pet" in c.ladders:
        l, xp, fed = c.ladders["pet"], TREATS_XP.get(BASIC_TREATS, 10.0), 0.0
        due = sorted((at, items) for at, _, items in kinds.get("pet_xp", []))
        for n, s in enumerate(l.steps):
            last, fed = fed, fed + s.cost.get(BASIC_TREATS, 0.0) * xp
            for at, items in due if fed > last else ():
                if last < at <= fed:
                    for i, v in amounts(items).items():
                        s.gives[i] = s.gives.get(i, 0.0) + v
    count("sand", [(float(at), 0.0, items) for at, items in M.get("sand_ach", [])], spent=SAND)

    # Dungeon grades: S on Normal (A), once per tier, when the tier opens
    grades = defaultdict(lambda: defaultdict(float))
    hards = defaultdict(lambda: defaultdict(float))
    for counter, rows in kinds.items():
        if counter.startswith(("grade:", "hard:")):
            kind, mp, rating = counter.split(":")
            for _, _, items in rows:
                for i, v in amounts(items).items():
                    (grades if kind == "grade" else hards)[int(mp), int(rating)][i] += v
    tiers = defaultdict(list)
    for dg in M.get("gear_sources", {}).get("dungeons", []):
        tiers[int(dg["map"])].append(int(float(dg["rating"])))
    for (mp, rating), got in grades.items():
        if mp not in FIRST or FIRST[mp] < c.ladders["region"].start or rating not in tiers[mp]:
            continue
        needs, gate = [("region", FIRST[mp] + 1), ("level", 10)], f"gate {mp + 100 * tiers[mp].index(rating)}"
        if gate in c.ladders and c.ladders[gate].steps[0].day > c.last:
            continue
        if gate in c.ladders:
            needs.append((gate, 1))
        elif rating:
            continue
        c.ladders[f"grade {mp} {rating}"] = Ladder(f"grade {mp} {rating}", 0, [Step(gives=dict(got), needs=needs)], free=True)
        # Hard once it is open
        if hards.get((mp, rating)) and f"{gate} Hard" in c.ladders and c.ladders[f"{gate} Hard"].steps[0].day <= c.last:
            c.ladders[f"grade {mp} {rating} Hard"] = Ladder(f"grade {mp} {rating} Hard", 0, [Step(gives=dict(hards[mp, rating]), needs=needs + [(f"{gate} Hard", 1)])], free=True)

    # Power reached for the first time; year.py build() marks what an account that starts later has behind it
    c.ladders["power reached"] = Ladder("power reached", 0, [Step(gives=amounts(items), power=float(at)) for at, items in M.get("power_ach", [])], block=8, free=True)

    # Companions: every fifth level pays once, and so do profile pages and stories, some behind a region or a player level.
    # A: the gifts fill all companions evenly, so nothing is counted too early
    friend = M.get("friend", [])
    who = sorted(M.get("partner_rewards", {})) or sorted({p for p, _, _ in M.get("partner_achievements", [])})
    if friend and who and "affinity" in c.ladders:
        l, unit, order = c.ladders["affinity"], float(friend[1][0]), {p: n + 1 for n, p in enumerate(who)}
        at = lambda level: float(friend[min(max(level, 1), len(friend)) - 1][0])

        def gifts(name, level):
            """Gift steps made when this companion reaches the level: the ones before it in the row are there already."""
            return int(-(-(at(level - 1) * len(who) + (at(level) - at(level - 1)) * order[name]) // unit))

        rows = [(p, level, 0, 0, 0, items) for p, level, items in M.get("partner_achievements", []) if p in order]
        for p, v in M.get("partner_rewards", {}).items():
            rows += [(p, level, 0, 0, 0, [[i, n]]) for level, i, n in v["levels"]]
            rows += [(p, level, mp, region, lv, [[i, n]]) for level, mp, region, lv, i, n in v["story"]]
        behind = defaultdict(lambda: defaultdict(float))
        for p, level, mp, region, lv, items in rows:
            k = gifts(p, level) if level > 1 else 0
            if k > len(l.steps) or (mp and (mp, region) not in ORDER):
                continue
            needs = [x for x in (("affinity", k), ("region", ORDER.index((mp, region)) + 1 if mp else 0), ("level", lv)) if x[1] > 0]
            for i, v in amounts(items).items():
                if len(needs) == 1 and needs[0][1] <= len(c.ladders[needs[0][0]].steps):
                    g = c.ladders[needs[0][0]].steps[needs[0][1] - 1].gives
                    g[i] = g.get(i, 0.0) + v
                elif needs:
                    behind[tuple(needs)][i] += v
        for n, (needs, got) in enumerate(behind.items()):
            c.ladders[f"story {n}"] = Ladder(f"story {n}", 0, [Step(gives=dict(got), needs=list(needs))], free=True)
        c.limit("Companion level, profile page and story rewards", "TbNpcProfileInfo / TbNpcDialogueInfo")

    # The companions' daily visits home. Cards of other players are not counted: they depend on who calls
    for i, n in M.get("home_visitors", {}).get("companion", []):
        for i, v in amounts([(i, n)]).items():
            c.income(i, v, ("level", 10))
    c.limit("Achievements that count prayers, pulls, materials spent, gifts, islands, grades, Season Score and Power", "TbAchievementRawInfo")
    c.limit("Relic box points: Rare 1, Epic 2, Legendary 3, Mythic 5 a pull", "TbGachaInfo / TbChestInfo")
