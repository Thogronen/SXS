"""Combat rating (power) by part, from an account description. See notes/skill_rating.md.

    python scripts\\rating.py            # skill tables, 85.8k calibration, day-1 account

Code followed: CombatRatingCalculateIntent, BattleFormulaHandler.CalcCombatRating*,
CommonCombatRatingRefData.Update. Read-only on data\\sxs.db and data\\level_props.csv.
Not modelled: pets, companions, gems, gear affix lines, relic suits/percent props,
cabinet, contract, costume, legion, cooking (pass `extra` for anything known).
"""
import csv
import json
import os
import sqlite3
from dataclasses import dataclass, field

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = sqlite3.connect("file:" + os.path.join(ROOT, "data", "sxs.db").replace("\\", "/") + "?mode=ro", uri=True)

SUBRANK = {
    "Norank": 1,
    "Blackiron1": 2, "Blackiron2": 3, "Blackiron3": 4,
    "Bronze1": 5, "Bronze2": 6, "Bronze3": 7,
    "Silver1": 8, "Silver2": 9, "Silver3": 10,
    "Gold1": 11, "Gold2": 12, "Gold3": 13,
    "Saint1": 14, "Saint2": 15, "Saint3": 16,
    "Legend1": 17, "Legend2": 18, "Legend3": 19,
    "Angel1": 20, "Angel2": 21, "Angel3": 22,
    "Godtouched1_1": 23, "Godtouched1_2": 24, "Godtouched1_3": 25,
    "Godtouched2_1": 26, "Godtouched2_2": 27, "Godtouched2_3": 28,
    "Godtouched3_1": 29, "Godtouched3_2": 30, "Godtouched3_3": 31,
    "Demigod1_1": 32, "Demigod1_2": 33, "Demigod1_3": 34,
    "Demigod2_1": 35, "Demigod2_2": 36, "Demigod2_3": 37,
    "Demigod3_1": 38, "Demigod3_2": 39, "Demigod3_3": 40,
}
QUALITY_CURVE = {"White": 1210, "Blue": 1211, "Purple": 1212, "Orange": 1213}
# Flip once the account clears the daily gear dungeon at grade S: modelled gear becomes Orange (also read by
# entrance_sim.py). Until then modelled gear is the average of Blue and Purple (user, 2026-12-16).
S_RANK_GEAR_DUNGEON = False
FOUR = ("BaseAttack", "BaseSpeed", "BaseMaxHp", "BaseDefence")  # TbGameSettings.SkillScoreBase


def _settings(*names):
    row = DB.execute("select %s from TbGameSettings" % ",".join(names)).fetchone()
    return [json.loads(v) if isinstance(v, str) else v for v in row]


(SKILL_RANK_SCORE, SKILL_LEVEL_SCORE, RANK_FACTORS, SKILL_RANK_CURVE, SLOTS, DEDUCT, SLOT_ADD) = _settings(
    "SkillRankScore", "SkillLevelScore", "SkillProfessionRankFactors", "SkillRankAttack",
    "SkillTypes", "CombatRatingDeductProps", "TreasureSlotPropAddRate")

CFG = {p: (score, json.loads(base) if base else None, sort, isfloat, battle) for p, score, base, sort, isfloat, battle in
       DB.execute("select PropType,Score,ScoreBase,CombatRatingSort,Float,IsBattleProp from TbPropCfgInfo")}
RANK_NUMS = json.loads(DB.execute("select Nums from TbLevelNumber where Id=?", (SKILL_RANK_CURVE,)).fetchone()[0])

CURVES = {}
with open(os.path.join(ROOT, "data", "level_props.csv"), encoding="utf-8") as f:
    for r in csv.DictReader(f):
        CURVES.setdefault((int(r["class_id"]), int(r["level"])), {})[r["prop"]] = int(r["value_raw"])


def curve(cid, level):
    return CURVES.get((cid, level), {})


def add(*dicts):
    out = {}
    for d in dicts:
        for k, v in d.items():
            out[k] = out.get(k, 0) + v
    return out


def value(props, p):
    v = props.get(p, 0)
    return v / 10000 if CFG[p][3] else v


def rate_by_props(props, base=None, only=None):
    """CalcCombatRatingByProps without the elemental level scale (no such props used here)."""
    total = 0
    for p in props:
        if p not in CFG or (only and p not in only):
            continue
        score, score_base = CFG[p][0], CFG[p][1]
        if score_base:
            total += int(score * value(props, p) * rate_by_props(base or {}, only=score_base))
        else:
            total += int(score * value(props, p))
    return total


def apply_base_rates(props):
    """HandlePropRate: adds Base*Rate to Base*. The rate prop stays in the dictionary."""
    out = dict(props)
    for b in FOUR:
        if out.get(b + "Rate"):
            out[b] = out.get(b, 0) + int(out.get(b, 0) * value(out, b + "Rate"))
    return out


def common_rating(props, pure_base, formate_base):
    """CalcCombatRatingCommon. NonBasePercent is scored on calc-combat NonBase props, which are empty."""
    total = 0
    for sort, base in (("Base", None), ("NonBase", None), ("BaseRate", pure_base),
                       ("BasePercent", formate_base), ("Advanced", formate_base)):
        sub = {p: v for p, v in props.items() if p in CFG and CFG[p][2] == sort}
        total += rate_by_props(sub, base)
    return total


@dataclass
class Gear:
    item_level: int
    upgrade: int
    quality: str = "Blue"
    main_curve: int = 1002      # Blackiron; Bronze 1003
    sec_curve: int = 1052       # Blackiron; Bronze 1053
    main: str = "Attack"
    sec: str = "Speed"          # "A|B|C" = average over the possible rolls

    def props(self, with_upgrade=True):
        out = {}
        up = curve(1200, self.upgrade) if with_upgrade else {}
        qualities = self.quality.split("|")          # "Blue|Purple" = average of the two bonuses
        ranks = [curve(QUALITY_CURVE[q], 1) for q in qualities]
        secs = self.sec.split("|")
        for cid, p, share in [(self.main_curve, self.main, 1)] + [(self.sec_curve, p, 1 / len(secs)) for p in secs]:
            v = curve(cid, self.item_level)[p]
            bonus = sum(r.get(p, 0) for r in ranks) / len(ranks)
            out = add(out, {p: int(v * (1 + up.get(p, 0) / 10000) * (1 + bonus / 10000) * share)})
        return out


@dataclass
class Skill:
    rank: int                  # TbSkillRankInfo.Rank, 0..34
    profession_rank: int = 1   # class tier that unlocks the skill (factor 1 up to tier 5)

    @property
    def base_score(self):
        return RANK_FACTORS.get(str(self.profession_rank), 1) * RANK_NUMS[self.rank]


@dataclass
class Account:
    level: int
    subrank: str
    profession: str = "Fashi"
    class_levels: dict = field(default_factory=lambda: {"Fashi": 1})
    gear: list = field(default_factory=list)
    active_slots: list = field(default_factory=list)   # slot levels
    passive_slots: list = field(default_factory=list)
    active_skills: list = field(default_factory=list)  # every owned, class-usable Skill
    passive_skills: list = field(default_factory=list)
    relics: list = field(default_factory=list)         # (level, star, slotted) flat relics, hits full
    goddess_statues: int = 0                           # region rewards are idle-only: 0 rating
    extra: dict = field(default_factory=dict)          # flat props from anything else


def _class_info(profession):
    lp, feat = DB.execute("select LevelPropId,FeatureProps from TbProfessionBaseInfo where Profession=?",
                          (profession,)).fetchone()
    return lp, json.loads(feat)


def base_parts(a, level):
    """(level curve, sub-rank curve, class level curves, class features) at a given level."""
    cls = add(*[curve(_class_info(p)[0], lv) for p, lv in a.class_levels.items()])
    return curve(1, level), curve(50, SUBRANK[a.subrank]), cls, _class_info(a.profession)[1]


def ref_data(a):
    """PureBaseProps and RateFormateBaseProps at the current level."""
    props = add(*base_parts(a, a.level))
    pure = {p: v for p, v in props.items() if p in CFG and CFG[p][2] == "Base"}
    return pure, apply_base_rates(props)


def x_base(a):
    """X: rating of the four base stats that percent props and skill quality multiply."""
    return rate_by_props(ref_data(a)[1], only=FOUR)


def x_slot(a, slot_level):
    """Reference rating for a skill slot level. Rates are applied twice, as the game code does."""
    props = {p: v for p, v in add(*base_parts(a, slot_level)).items() if p in CFG and CFG[p][4]}
    return rate_by_props(apply_base_rates(apply_base_rates(props)), only=FOUR)


def skill_parts(a):
    total_slots = SLOTS["ActiveSkill"] + SLOTS["PassiveSkill"]
    x = x_base(a)
    quality = level = 0.0
    for kind, skills, slots in (("ActiveSkill", a.active_skills, a.active_slots),
                                ("PassiveSkill", a.passive_skills, a.passive_slots)):
        scores = sorted((s.base_score for s in skills), reverse=True)
        levels = sorted(slots, reverse=True) or [1]
        for i, score in enumerate(scores):
            weight = (1 if i < SLOTS[kind] else 0.1) / total_slots
            quality += score * weight
            level += SKILL_LEVEL_SCORE * score * x_slot(a, levels[min(i, len(levels) - 1)]) * weight
    return int(SKILL_RANK_SCORE * quality * x), int(level)


def relic_rating(level, star, slotted):
    """One flat-stat relic; all four flat types price the same, so the Attack curve is used."""
    scale = {0: 1, 1: 1.2, 2: 1.4, 3: 1.6, 4: 1.8, 5: 2.0, 6: 4.0}[star]
    return int(curve(4033, level).get("Attack", 0) * scale * (1 + SLOT_ADD if slotted else 1) * 2.5)


def resonance_props(gear):
    out = {}
    for need_count, need_level, effect in DB.execute("select EquipCount,EquipLevel,Effect from TbEquipResonanceInfo"):
        if sum(g.upgrade >= need_level for g in gear) >= need_count:
            out = add(out, json.loads(effect))
    return out


def power(a):
    """Return {part: rating}, including 'total'."""
    pure, formate = ref_data(a)
    level, rank, cls, feat = base_parts(a, a.level)
    rank = {p: max(v - DEDUCT.get(p, 0), 0) for p, v in rank.items()}
    cr = lambda props: common_rating(props, pure, formate)
    base_gear = cr(add(*[g.props(False) for g in a.gear]))
    gear = cr(add(*[g.props() for g in a.gear]))
    quality, slot = skill_parts(a)
    parts = {
        "level": cr(level),
        "rank": cr(rank),
        "class_level": cr(cls),
        "class_feature": cr(feat),
        "gear_items": base_gear,
        "gear_upgrade": gear - base_gear,
        "gear_resonance": cr(resonance_props(a.gear)),
        "skill_slot_level": slot,
        "skill_quality": quality,
        "relics": sum(relic_rating(*r) for r in a.relics),
        "statues": 0,
        "extra": cr(a.extra),
    }
    parts["total"] = sum(parts.values())
    return parts


def eight(rank, slot_level, **kw):
    """4+4 equipped skills of one rank in slots of one level."""
    return Account(active_slots=[slot_level] * 4, passive_slots=[slot_level] * 4,
                   active_skills=[Skill(rank) for _ in range(4)],
                   passive_skills=[Skill(rank) for _ in range(4)], **kw)


def print_tables():
    refs = [("Lv27 Apprentice II, class 1", dict(level=27, subrank="Blackiron2")),
            ("Lv44 Elite I, class 20", dict(level=44, subrank="Bronze1", class_levels={"Fashi": 20}))]
    slot_levels = (10, 15, 20, 25, 27, 30, 37, 40)
    ranks = (1, 2, 3, 4, 6, 8, 10, 16)
    for name, kw in refs:
        print(f"\n== {name}: X = {x_base(eight(1, 1, **kw))} ==")
        print("Skill LEVEL rating, all 8 slots at that level (rows: all 8 skills at rank)")
        print("rank\\slot " + " ".join(f"{s:>6}" for s in slot_levels))
        for r in ranks:
            print(f"{r:>9} " + " ".join(f"{skill_parts(eight(r, s, **kw))[1]:>6}" for s in slot_levels))
        print("Skill QUALITY rating by rank (independent of slot level)")
        print("rank quality      all 8   per equipped skill   per owned spare")
        for r, q in DB.execute("select Rank,Quality from TbSkillRankInfo where Rank>0 and Rank<=18"):
            total = skill_parts(eight(r, 1, **kw))[0]
            print(f"{r:>4} {q:<8} {total:>9} {total / 8:>12.0f} {total / 80:>17.0f}")


def calibrate():
    """Screenshot: 85.8K, level 44, Mage 20, Elite I, skills Lv 37."""
    kw = dict(level=44, subrank="Bronze1", class_levels={"Fashi": 20})
    x = x_base(eight(1, 37, **kw))
    p = power(Account(**kw))
    flat = 49713  # panel flat stats, notes/rating_equip_relic.md section 9
    advanced = int(0.416 * 0.092 * x + 0.416 * 0.062 * x + 0.3125 * 0.147 * x) + 1500 + 2600
    print(f"\n== Calibration 85.8k ==\nX = {x}; model level+rank+class = "
          f"{p['level'] + p['rank'] + p['class_level'] + p['class_feature']} (panel Character+Class flat 19285)")
    print(f"flat {flat} + advanced (base crit/block deducted) {advanced} = {flat + advanced}; "
          f"left before skills {85800 - flat - advanced}")
    for r in (1, 3, 4, 6, 8):
        q, s = skill_parts(eight(r, 37, **kw))
        print(f"8 skills rank {r}: quality {q} + level {s} = {q + s}; still unexplained {85800 - flat - advanced - q - s}")


def day1(rank=1, class_level=1, upgrade=16, quality=None, item_level=25, s_rank=S_RANK_GEAR_DUNGEON):
    quality = quality or ("Orange" if s_rank else "Blue|Purple")
    g = lambda main, sec: Gear(item_level, upgrade, quality, main=main, sec=sec)
    # Four pieces: the base Mage has no SecondWeapon type (TbEquipTypeInfo). Secondaries: TbEquipInfo.SecPropTypes.
    gear = [g("Attack", "Attack|Speed|ElementMaster"),
            g("Defence", "MaxHp|Defence|ElementResistance|KongFuResistance"),
            g("MaxHp", "MaxHp|Defence|ElementResistance|KongFuResistance"),
            g("Speed", "Attack|Speed|ElementMaster|KongFuMaster")]
    return eight(rank, 15, level=27, subrank="Blackiron2", class_levels={"Fashi": class_level},
                 gear=gear, goddess_statues=12)


if __name__ == "__main__":
    print_tables()
    calibrate()
    print("\n== Day 1 account ==")
    for k, v in power(day1()).items():
        print(f"{k:<18}{v:>7}")
    for label, kw in [("skills rank 2", dict(rank=2)), ("skills rank 3", dict(rank=3)), ("class 10", dict(class_level=10)),
                      ("gear White", dict(quality="White")), ("gear Blue", dict(quality="Blue")), ("gear Purple", dict(quality="Purple")), ("gear Orange (S-rank switch)", dict(s_rank=True)),
                      ("item level 20", dict(item_level=20))]:
        print(f"total with {label}: {power(day1(**kw))['total']}")
    spare = day1()
    spare.active_skills += [Skill(1) for _ in range(4)]
    spare.passive_skills += [Skill(1) for _ in range(4)]
    print(f"total with 8 spare rank-1 skills owned: {power(spare)['total']}")
    print("recommended: VII 23600, VIII 27000, IX 30000, X 34000, XI 37000")
