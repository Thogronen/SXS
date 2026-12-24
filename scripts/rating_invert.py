"""Fast rating inverter using coordinate descent instead of full grid search."""
import csv, json, os, sqlite3
from dataclasses import dataclass, field

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = sqlite3.connect("file:" + os.path.join(ROOT, "data", "sxs.db").replace("\\", "/") + "?mode=ro", uri=True)

SUBRANK = {"Norank": 1, "Blackiron1": 2, "Blackiron2": 3, "Blackiron3": 4, "Bronze1": 5, "Bronze2": 6, "Bronze3": 7}
QUALITY_CURVE = {"White": 1210, "Blue": 1211, "Purple": 1212, "Orange": 1213}
FOUR = ("BaseAttack", "BaseSpeed", "BaseMaxHp", "BaseDefence")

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
    out = dict(props)
    for b in FOUR:
        if out.get(b + "Rate"):
            out[b] = out.get(b, 0) + int(out.get(b, 0) * value(out, b + "Rate"))
    return out

def common_rating(props, pure_base, formate_base):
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
    main_curve: int = 1003
    sec_curve: int = 1053
    main: str = "Attack"
    sec: str = "Speed"

    def props(self, with_upgrade=True):
        out = {}
        up = curve(1200, self.upgrade) if with_upgrade else {}
        qualities = self.quality.split("|")
        ranks = [curve(QUALITY_CURVE[q], 1) for q in qualities]
        secs = self.sec.split("|")
        for cid, p, share in [(self.main_curve, self.main, 1)] + [(self.sec_curve, p, 1 / len(secs)) for p in secs]:
            v = curve(cid, self.item_level)[p]
            bonus = sum(r.get(p, 0) for r in ranks) / len(ranks)
            out = add(out, {p: int(v * (1 + up.get(p, 0) / 10000) * (1 + bonus / 10000) * share)})
        return out

@dataclass
class Skill:
    rank: int
    profession_rank: int = 1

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
    active_slots: list = field(default_factory=list)
    passive_slots: list = field(default_factory=list)
    active_skills: list = field(default_factory=list)
    passive_skills: list = field(default_factory=list)
    relics: list = field(default_factory=list)
    goddess_statues: int = 0
    extra: dict = field(default_factory=dict)

def _class_info(profession):
    lp, feat = DB.execute("select LevelPropId,FeatureProps from TbProfessionBaseInfo where Profession=?",
                          (profession,)).fetchone()
    return lp, json.loads(feat)

def base_parts(a, level):
    cls = add(*[curve(_class_info(p)[0], lv) for p, lv in a.class_levels.items()])
    return curve(1, level), curve(50, SUBRANK[a.subrank]), cls, _class_info(a.profession)[1]

def ref_data(a):
    props = add(*base_parts(a, a.level))
    pure = {p: v for p, v in props.items() if p in CFG and CFG[p][2] == "Base"}
    return pure, apply_base_rates(props)

def x_base(a):
    return rate_by_props(ref_data(a)[1], only=FOUR)

def x_slot(a, slot_level):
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
    scale = {0: 1, 1: 1.2, 2: 1.4, 3: 1.6, 4: 1.8, 5: 2.0, 6: 4.0}[star]
    return int(curve(4033, level).get("Attack", 0) * scale * (1 + SLOT_ADD if slotted else 1) * 2.5)

def power(a):
    pure, formate = ref_data(a)
    level, rank, cls, feat = base_parts(a, a.level)
    rank = {p: max(v - DEDUCT.get(p, 0), 0) for p, v in rank.items()}
    cr = lambda props: common_rating(props, pure, formate)
    base_gear = cr(add(*[g.props(False) for g in a.gear]))
    gear = cr(add(*[g.props() for g in a.gear]))
    quality, slot = skill_parts(a)
    parts = {
        "level": cr(level), "rank": cr(rank), "class_level": cr(cls), "class_feature": cr(feat),
        "gear_items": base_gear, "gear_upgrade": gear - base_gear, "gear_resonance": 0,
        "skill_slot_level": slot, "skill_quality": quality,
        "relics": sum(relic_rating(*r) for r in a.relics), "statues": 0, "extra": 0,
    }
    parts["total"] = sum(parts.values())
    return parts

def base_stats_dict(a):
    """Compute the raw stat block from an Account."""
    level, rank, cls, feat = base_parts(a, a.level)
    props = add(level, rank, cls)
    props = apply_base_rates(props)
    for g in a.gear:
        props = add(props, g.props())
    return props

def make_account(level, subrank, gear_ilvl, gear_upgrade, gear_quality, skill_rank, slot_level, relic_level):
    g = [Gear(gear_ilvl, gear_upgrade, gear_quality, main="Attack", sec="Speed"),
         Gear(gear_ilvl, gear_upgrade, gear_quality, main="Defence", sec="MaxHp|Defence|ElementResistance|KongFuResistance"),
         Gear(gear_ilvl, gear_upgrade, gear_quality, main="MaxHp", sec="MaxHp|Defence|ElementResistance|KongFuResistance"),
         Gear(gear_ilvl, gear_upgrade, gear_quality, main="Speed", sec="Attack|Speed|ElementMaster|KongFuMaster")]
    relics = [(relic_level, 0, True)] * 4 if relic_level > 0 else []
    return Account(
        level=level, subrank=subrank, profession="Fashi",
        class_levels={"Fashi": 1}, gear=g,
        active_slots=[slot_level]*4, passive_slots=[slot_level]*4,
        active_skills=[Skill(skill_rank)]*4, passive_skills=[Skill(skill_rank)]*4,
        relics=relics)

def invert_cr(target_cr, subrank="Bronze1"):
    """Coordinate descent: start from a guess, adjust one parameter at a time."""
    # Start from user's known config approx: Lv44, ilvl 42, +40, Purple, rank 3, slot 37, relic 5
    state = {"level": 44, "gear_ilvl": 42, "gear_upgrade": 40, "gear_quality": "Purple",
             "skill_rank": 3, "slot_level": 37, "relic_level": 5}
    
    param_ranges = {
        "level": list(range(27, 101)),
        "gear_ilvl": list(range(25, 101)),
        "gear_upgrade": list(range(0, 51)),
        "gear_quality": ["Blue|Purple", "Purple", "Orange"],
        "skill_rank": [1, 2, 3, 4, 6, 8, 9, 10, 16],
        "slot_level": list(range(10, 51)),
        "relic_level": list(range(0, 31)),
    }
    
    def cr_of(s):
        a = make_account(s["level"], subrank, s["gear_ilvl"], s["gear_upgrade"], s["gear_quality"],
                         s["skill_rank"], s["slot_level"], s["relic_level"])
        return power(a)["total"]
    
    best_cr = cr_of(state)
    best_state = dict(state)
    
    # Coordinate descent: several passes
    for _ in range(6):
        improved = False
        for param in ["level", "gear_ilvl", "gear_upgrade", "gear_quality", "skill_rank", "slot_level", "relic_level"]:
            options = param_ranges[param]
            best_for_param = None
            for opt in options:
                trial = dict(state)
                trial[param] = opt
                trial_cr = cr_of(trial)
                diff = abs(trial_cr - target_cr)
                if best_for_param is None or diff < best_for_param[0]:
                    best_for_param = (diff, opt, trial_cr)
            if best_for_param and best_for_param[1] != state[param]:
                state[param] = best_for_param[1]
                best_cr = best_for_param[2]
                improved = True
        if not improved:
            break
    
    a = make_account(state["level"], subrank, state["gear_ilvl"], state["gear_upgrade"], state["gear_quality"],
                     state["skill_rank"], state["slot_level"], state["relic_level"])
    p = power(a)
    stats = base_stats_dict(a)
    return state, p, stats, abs(p["total"] - target_cr)

if __name__ == "__main__":
    import sys
    targets = [int(x) for x in sys.argv[1:]] if len(sys.argv) > 1 else [85800, 107000, 156000, 254000, 500000]
    for t in targets:
        state, p, stats, diff = invert_cr(t)
        print(f"target CR {t:,}: diff {diff:,} -> Lv{state['level']}, gear ilvl{state['gear_ilvl']}+{state['gear_upgrade']} {state['gear_quality']}, skill R{state['skill_rank']}, slot {state['slot_level']}, relic {state['relic_level']}")
        print(f"  parts: level={p['level']:,} rank={p['rank']:,} class={p['class_level']:,} feat={p['class_feature']:,} "
              f"gear={p['gear_items'] + p['gear_upgrade']:,} skill_q={p['skill_quality']:,} skill_lvl={p['skill_slot_level']:,} relics={p['relics']:,} total={p['total']:,}")
        print(f"  stats: ATK={stats.get('Attack',0):.0f} DEF={stats.get('Defence',0):.0f} HP={stats.get('MaxHp',0):.0f} SPD={stats.get('Speed',0):.0f} "
              f"Crit={stats.get('CritRatePercent',0):.3f} DmgAdd%={stats.get('DmgAddPercent',0):.3f}")
