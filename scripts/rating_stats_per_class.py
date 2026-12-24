"""Generate per-class player stat blocks at target combat ratings.
Scales from the user's current stats (level 45, CR ~85.8K) using the rating model's
marginal returns, applies class FeatureProps for per-class variants."""
import csv, json, os, sqlite3, math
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

def power(a):
    pure, formate = ref_data(a)
    level, rank, cls, feat = base_parts(a, a.level)
    rank = {p: max(v - DEDUCT.get(p, 0), 0) for p, v in rank.items()}
    cr = lambda props: common_rating(props, pure, formate)
    base_gear = cr(add(*[g.props(False) for g in a.gear]))
    gear = cr(add(*[g.props() for g in a.gear]))
    quality, slot = 0, 0
    if a.active_skills or a.passive_skills:
        quality, slot = skill_parts(a)
    parts = {
        "level": cr(level), "rank": cr(rank), "class_level": cr(cls), "class_feature": cr(feat),
        "gear_items": base_gear, "gear_upgrade": gear - base_gear, "gear_resonance": 0,
        "skill_slot_level": slot, "skill_quality": quality,
        "relics": sum(int(curve(4033, r[0]).get("Attack", 0) * {0:1,1:1.2,2:1.4,3:1.6,4:1.8,5:2.0,6:4.0}[r[1]] * 2.5) for r in a.relics),
        "statues": 0, "extra": cr(a.extra) if a.extra else 0,
    }
    parts["total"] = sum(parts.values())
    return parts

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

def x_slot(a, slot_level):
    props = {p: v for p, v in add(*base_parts(a, slot_level)).items() if p in CFG and CFG[p][4]}
    return rate_by_props(apply_base_rates(apply_base_rates(props)), only=FOUR)

# ---------------------------------------------------------------------------
# User's current known state (from screenshots / export)
CURRENT_LEVEL = 45
CURRENT_CR = 85800
CURRENT_STATS = {
    "Attack": 7289.4, "Defence": 5188.56, "MaxHp": 34352.77, "Speed": 4104.42,
    "CritRatePercent": 0.0532, "CritPowerPercent": 0.548, "CritAvoidPercent": 0.0528,
    "BlockPercent": 0.0416, "BlockValuePercent": 0.062, "BlockAvoidPercent": 0.1,
    "DmgAddPercent": 0.02, "DmgReducePercent": 0.028, "CureAddPercent": 0.234,
    "ElementMaster": 280.0, "KongFuMaster": 85.0, "KongFuResistance": 140.0,
    "EffectRate": 153.0, "EffectDodge": 162.0,
    "WindDamageAdd": 540.0, "WaterDamageAdd": 72.0, "FireDamageAdd": 540.0,
    "LightDamageAdd": 288.0, "DarkDamageAdd": 216.0,
    "WindDamageReduce": 144.0, "WaterDamageReduce": 216.0, "FireDamageReduce": 120.0,
    "LightDamageReduce": 216.0, "DarkDamageReduce": 216.0,
    "ElementResistance": 0.0, "MonsterDmgAddScale": 0.03, "MonsterDmgReduceScale": 0.02,
}

# Classes to model (Profession key -> display name)
CLASSES = {
    "Fashi": "Mage",
    "Doushi": "Sorcerer",      # Mage -> Sorcerer promotion
    "Shushi": "Sage",          # Mage -> Sage promotion
    "Zhanshi": "Warrior",
    "Huwei": "Knight",
    "Xianzhe": "Arcanist",
}

def class_feature_props(profession):
    _, feat = _class_info(profession)
    return feat

def strip_class_features(stats, profession):
    """Remove a class's FeatureProps (Base*Rate applied to Base* stats) from a stat block.
    Approximation: divide base stats by (1 + rate)."""
    feat = class_feature_props(profession)
    out = dict(stats)
    rate_map = {"Attack": "BaseAttackRate", "MaxHp": "BaseMaxHpRate", "Defence": "BaseDefenceRate", "Speed": "BaseSpeedRate"}
    for stat, rate_prop in rate_map.items():
        if rate_prop in feat:
            rate = feat[rate_prop] / 10000.0
            out[stat] = out[stat] / (1.0 + rate)
    return out

def apply_class_features(stats, profession):
    """Apply a class's FeatureProps to a stat block."""
    feat = class_feature_props(profession)
    out = dict(stats)
    rate_map = {"Attack": "BaseAttackRate", "MaxHp": "BaseMaxHpRate", "Defence": "BaseDefenceRate", "Speed": "BaseSpeedRate"}
    for stat, rate_prop in rate_map.items():
        if rate_prop in feat:
            rate = feat[rate_prop] / 10000.0
            out[stat] = out[stat] * (1.0 + rate)
    # Add direct percent props
    for prop in ("CritRatePercent", "BlockPercent", "BlockAvoidPercent", "CritAvoidPercent", "CureAddPercent"):
        if prop in feat:
            out[prop] = out.get(prop, 0) + feat[prop] / 10000.0
    return out

def scale_stats(stats, target_cr, current_cr=CURRENT_CR, cap_level=100):
    """Scale stats from current CR to target CR.
    Uses sub-linear exponent (0.85) since percent stats don't scale linearly.
    Caps level-based growth."""
    ratio = target_cr / current_cr
    # Sub-linear: CR grows faster than stats due to percent stats scaling with base
    scale = ratio ** 0.78
    out = {}
    for k, v in stats.items():
        if k in ("Attack", "Defence", "MaxHp", "Speed"):
            out[k] = v * scale
        elif k.endswith("Percent") or k.endswith("Value"):
            # Percent stats scale slower
            out[k] = v * (ratio ** 0.3)
        else:
            out[k] = v * scale
    return out

def stat_block_at_cr(target_cr, profession="Fashi"):
    """Generate a player stat block at the given target CR for the given class.
    Strips current class features, scales stats, applies target class features."""
    # Start with current stats, strip current class (Fashi) features
    base = strip_class_features(CURRENT_STATS, "Fashi")
    # Scale to target CR
    scaled = scale_stats(base, target_cr)
    # Apply target class features
    out = apply_class_features(scaled, profession)
    out["level"] = CURRENT_LEVEL
    out["subrank"] = "Bronze1"
    out["profession"] = profession
    out["target_cr"] = target_cr
    out["estimated_cr"] = None  # filled by caller if needed
    return out

if __name__ == "__main__":
    import sys
    targets = [int(x) for x in sys.argv[1:]] if len(sys.argv) > 1 else [85800, 150000, 250000, 500000]
    for t in targets:
        print(f"\n=== Target CR {t:,} ===")
        for cls, name in CLASSES.items():
            sb = stat_block_at_cr(t, cls)
            print(f"  {name:12s} ({cls}): ATK={sb['Attack']:>9.0f} DEF={sb['Defence']:>8.0f} "
                  f"HP={sb['MaxHp']:>9.0f} SPD={sb['Speed']:>7.0f} "
                  f"Crit={sb.get('CritRatePercent',0):.3f} DmgAdd%={sb.get('DmgAddPercent',0):.3f}")
