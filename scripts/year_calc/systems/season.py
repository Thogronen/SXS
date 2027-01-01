"""Season systems: Bless level conversions -> permanent Astral Pact ladder (TbAstrologicalLevelInfo),
active-season temporary Bless ladders (Equip/Skill/Pet/Relic), and personal Gameplay Destiny Score awards."""
from ..frame import Ladder, Step, Use
from ..tables import (
    M, RANKS, CONSTS, XP, PRIMOSTAR, ESSENCE, BASIC_TREATS, TREATS_XP, DIVINECRAFT,
    amounts, season_bounds,
)
from .region import FIRST
from .relic import SLOTS as RELIC_SLOTS


def main_rank(sub):
    """Angel2 -> Angel, Godtouched1_2 -> Godtouched1."""
    return sub.split("_")[0] if "_" in sub else sub.rstrip("0123456789")


def _odyssey(snum):
    """[(Power, score)]: what the season's stages of the Odyssey add to its score; the last one won counts."""
    return [(float(need), float(score)) for season, need, _rank, score, _pays in M.get("odyssey", []) if int(season) == snum]


def season_score(lv, power, snum, days):
    """The Gameplay season score of what has been cleared (TbAstrologicalSeasonConfig.GamePlayRecordTypes).
    A: every Daily Dungeon entered is cleared at grade S, the season's island is fully explored, Arena and Team
    Challenges rank last, and the Crucible takes the boss down to the Stellatie tier, and a stage of the Odyssey is won at its
    recommended Power."""
    src = M["destiny_sources"]
    types = next((t for s, t in src["types"] if int(s) == snum), [])
    parts = {}
    if "DailyDungeon" in types:
        # one difficulty counts per dungeon, the highest passed
        total, seen = 0, {}
        for dg in M["gear_sources"]["dungeons"]:
            mp = int(dg["map"])
            tier = mp + 100 * seen.get(mp, 0)
            seen[mp] = seen.get(mp, 0) + 1
            if mp not in FIRST or lv.get("region", 0) < FIRST[mp] + 1:
                continue
            if lv.get(f"gate {tier} Hard", 0):
                total += dg["score"][1]
            elif not float(dg["rating"]) or lv.get(f"gate {tier}", 0):
                total += dg["score"][0]
        parts["DailyDungeon"] = total
    if "DemonBattle" in types:
        total = 0.0
        for entry in dict.fromkeys(r[0] for r in src["demon"]):
            passed = sum(1 for track, need, _rew in M["demon"]["layers"] if track == entry and float(need) <= power)
            row = next((r for r in src["demon"] if r[0] == entry and r[1] <= passed <= r[2]), None)
            if row:
                total += row[3] + (row[4] - row[3]) * (passed - row[1]) / max(row[2] - row[1], 1)
        parts["DemonBattle"] = total
    if "NPCAdventure" in types:
        parts["NPCAdventure"] = max((score for need, score in _odyssey(snum) if need <= power), default=0.0)
    if "SecretArea" in types:
        tier = main_rank(RANKS[lv.get("rank", 0)]["sub"])
        if tier in src["crucible"]:
            a_phase, length = src["crucible"][tier]
            parts["SecretArea"] = a_phase * days / length
    for name, key in (("ArenaFight", "arena"), ("TeamChallenge", "team")):
        if name in types:
            parts[name] = src[key].get(str(snum), 0)
    for name in types:
        if name.startswith("Map"):
            parts[name] = src["map"].get(str(snum), 0)
    return parts


def _award_table(grades, snum, days):
    """What `season_score` and the grades read, as plain numbers for the Rust playback (planner/yplay.rs)."""
    src = M["destiny_sources"]
    types = next((t for s, t in src["types"] if int(s) == snum), [])
    dungeons, seen = [], {}
    for dg in M["gear_sources"]["dungeons"]:
        mp = int(dg["map"])
        tier = mp + 100 * seen.get(mp, 0)
        seen[mp] = seen.get(mp, 0) + 1
        if mp in FIRST and "DailyDungeon" in types:
            dungeons.append((FIRST[mp] + 1, f"gate {tier} Hard", float(dg["score"][1]), f"gate {tier}", not float(dg["rating"]), float(dg["score"][0])))
    demon = []
    if "DemonBattle" in types:
        for entry in dict.fromkeys(r[0] for r in src["demon"]):
            demon.append(([float(need) for track, need, _rew in M["demon"]["layers"] if track == entry],
                          [[float(x) for x in r[1:5]] for r in src["demon"] if r[0] == entry]))
    if "NPCAdventure" in types:
        rows = _odyssey(snum)
        demon.append(([need for need, _ in rows], [[n + 1.0, n + 1.0, score, score] for n, (_, score) in enumerate(rows)]))
    ranks = []
    for r in RANKS:
        phase = src["crucible"].get(main_rank(r["sub"])) if "SecretArea" in types else None
        ranks.append(phase[0] * days / phase[1] if phase else 0.0)
    fixed = sum(float(src[key].get(str(snum), 0)) for name, key in (("ArenaFight", "arena"), ("TeamChallenge", "team")) if name in types)
    fixed += sum(float(src["map"].get(str(snum), 0)) for name in types if name.startswith("Map"))
    return dict(dungeons=dungeons, demon=demon, ranks=ranks, fixed=fixed, grades=[(float(need), amounts(got)) for need, got in grades])


def _grade_award(grades, snum, start, end):
    days = end - max(start, 1) + 1

    def pays(lv, power):
        score = sum(season_score(lv, power, snum, days).values())
        reached = [x for x in grades if x[0] <= score]
        return amounts(max(reached, key=lambda x: x[0])[1]) if reached else {}
    pays.table = lambda: _award_table(grades, snum, days)
    return pays


def add(c, start):
    # Permanent Astral Pact ladder (520 levels, paid in Primostars 61)
    astral_rows = M.get("astral_ladder", [])
    if astral_rows:
        steps = [Step(cost={PRIMOSTAR: float(cost)}) for _lv, cost, _props in astral_rows]
        real = start.get("real") or {}
        start_lv = int(real.get("astral_level", 0))
        c.ladders["astral"] = Ladder("astral", start_lv, steps, block=10, strength=True)
        c.limit("Astral Pact permanent stat levels (520 max)", "TbAstrologicalLevelInfo")

    treat_xp = float(TREATS_XP.get(BASIC_TREATS, 10.0))

    # Seasons: temporary active-season Bless ladders + Season Score -> Primostars (61)
    seasons = M.get("seasons", [])
    bounds = season_bounds()
    cfg_by_s = {int(r["season"]): r for r in M.get("season_config", [])}
    for s in seasons:
        snum = int(s["season"])
        s_start, s_end = bounds.get(snum, (10 ** 6, 10 ** 6))
        if s_end < c.first or s_start > c.last or s_end >= 10 ** 6 or not s["exp"]:       # no levels in the tables: stand_in.py
            continue
        cfg = cfg_by_s.get(snum, {})
        base_stars = float(cfg.get("base_award", s.get("base", 10)))
        divisor = float(cfg.get("score_per_mat", s.get("star_divisor", 100000))) / 1000.0
        sc_item = f"SEASON_SCORE_{snum}"
        c.season_score_items.append((snum, s_end, sc_item))
        # Base Primostars guaranteed at season end
        if s_end <= c.last:
            c.once[s_end, PRIMOSTAR] += base_stars
        # The game turns the whole score into Primostars when the season ends (astral pact rules, TbAstrologicalSeasonConfig):
        # nothing to decide, so none of it is left over. Parts of a Primostar are kept; the game rounds down.
        if divisor > 0:
            c.counted.add(sc_item)
            c.uses[f"season {snum} score convert"] = Use(
                f"Season {snum} Score -> Primostar", cost={sc_item: 1.0}, flat={PRIMOSTAR: 1.0 / divisor},
                start_day=s_end, season_id=snum)

        # Season Levels: what goes past the cap of the season's last rank. They end with the season; until
        # then they raise Power (strength.rs), and the score they leave pays Primostars.
        top = next((i for i, r in enumerate(RANKS) if r["sub"] == s["sub"]), None)
        if top is None:
            continue
        r, sc = RANKS[top], s["score"]
        name = f"season {snum} level"
        ladder = lambda key, steps, block, slots=1: c.ladders.__setitem__(
            f"season {snum} {key}", Ladder(f"season {snum} {key}", 0, steps, block=block, free=key == "level", strength=True, season_start=s_start, season_end=s_end, slots=slots))
        exp = [0.0] + [float(x) for x in s["exp"]]
        ladder("level", [Step(cost={XP: exp[i + 1] - exp[i]}, gives={sc_item: float(sc["player"])}, needs=[("rank", top), ("level", r["level_limit"])])
                         for i in range(len(exp) - 1)], 10)
        # past the cap the bar fills towards the next Season Level, which can ask more than one day brings (PL026, FG147)
        if name in c.ladders and len(exp) > 1:
            c.hold[XP][top] = max(c.hold[XP][top], *(exp[i + 1] - exp[i] for i in range(len(exp) - 1)))
            # When the season ends the started part of a level counts for its part of the score and the bar is empty again (game text:
            # "any Blessing EXP beyond your current level will award proportional points"). A: at the price of the last level, the dearest.
            if s_end <= c.last:
                c.counted.add(XP)
                c.uses[f"season {snum} started level"] = Use(
                    f"Season {snum} EXP past the last whole Season Level -> Season Score", cost={XP: 1.0}, flat={sc_item: float(sc["player"]) / (exp[-1] - exp[-2])},
                    needs=[("rank", top), ("level", r["level_limit"])], start_day=s_end, end_day=s_end, season_id=snum)
        # the others open at their own cap and go as far as the player's Season Level allows
        def rows(costs, caps, base, slots, weight):
            out = []
            for i, cost in enumerate(costs):
                at = next((lv for lv, cap in enumerate(caps) if cap >= i + 1), None)
                if at is None:
                    break
                out.append(Step(cost=amounts(cost, slots), gives={sc_item: float(weight) * slots}, needs=[("rank", top), base, (name, at)]))
            return out
        pet = [0.0] + [float(x) for x in s["pet_exp"]]
        ladder("skill", rows([{ESSENCE: v} for v in s["skill_cost"]], s["skill_cap"], ("skill", r["skill_cap"]), CONSTS["skill_slots"], sc["skill"]), 30, int(CONSTS["skill_slots"]))
        # no piece waits for another once Season Levels are open, and the Off-Hand gives 0.4 of what the others do: it is bought apart
        for key, pieces in (("gear", len(s["equip_poses"]) - 1), ("offhand", 1)):
            ladder(key, rows(s["equip_cost"], s["equip_cap"], ("gear", r["equip_cap"]), pieces, sc["equip"]), 60, pieces)
        ladder("relic", rows(s["relic_cost"], s["relic_cap"], ("relic", r["relic_cap"]), RELIC_SLOTS, sc["relic"]), 3, RELIC_SLOTS)
        ladder("pet", rows([{BASIC_TREATS: (pet[i + 1] - pet[i]) / treat_xp} for i in range(len(pet) - 1)], s["pet_cap"], ("pet", r["pet_cap"]), 1, sc["pet"]), 30)
        # Refinement: the extra lines of this season's Mythic gear rolled again. A step is one roll with nothing locked;
        # which lines to lock at what price is chosen inside the engine (refine.rs). It opens with the season's first rank.
        rf = M.get("refine")
        if rf and snum >= rf["first_season"]:
            first = top - 2
            ladder("refine", [Step(cost={DIVINECRAFT: float(rf["costs"][0])}, needs=[("rank", first)])
                              for _ in range(5 * 200)], 10)      # refine.rs MOST rolls on each of 5 pieces

    # Personal Gameplay Destiny Score thresholds (TbDestinyScoreAwardInfo) — independent of other players
    ds_by_season = {}
    for snum, _tier, score_req, rewards in M.get("destiny_score", []):
        ds_by_season.setdefault(int(snum), []).append((int(score_req), rewards))
    for s in seasons:
        snum = int(s["season"])
        _s_start, s_end = bounds.get(snum, (10 ** 6, 10 ** 6))
        if s_end < c.first or s_end > c.last or not s["exp"]:
            continue
        # only the grade reached pays (C: PlayerSeasonRecordDataWrapExtra.GetGamePlayGradeAward), and the score is what
        # the player has cleared by then
        c.awards.append((s_end, _grade_award(ds_by_season.get(snum, []), snum, _s_start, s_end)))

    c.limit("Active-season temporary Bless ladders (Equip/Skill/Pet/Relic) reset at season end", "TbEquipUpgradeBlessMatInfo / TbSkillSlotUpgradeBlessInfo / TbPetUpgradeBlessInfo / TbTreasureBlessInfo")
    c.limit("Season Bless score -> Primostars -> Astral Pact (no magic weights)", "TbAstrologicalSeasonConfig")
    c.limit("Personal Gameplay Destiny Score awards (independent of other players)", "TbDestinyScoreAwardInfo")
