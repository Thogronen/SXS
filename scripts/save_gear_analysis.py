#!/usr/bin/env python3
"""Save all gear analysis data to project JSON files for later use."""
import sqlite3, json, os, csv

ROOT = "C:/Github/SXS"
OUTDIR = f"{ROOT}/sim_port/data"
os.makedirs(OUTDIR, exist_ok=True)

DB = sqlite3.connect(f"file:{ROOT}/data/sxs.db?mode=ro", uri=True)

# ============================================================
# 1. Gear attributes: all rollable stats with value ranges
# ============================================================
rows = DB.execute("""
    SELECT a.Id, a.Type, a.Weight, a.MinQuality, a.MaxQuality, a.MinRank, a.MaxRank,
           a.EquipType, p.Props
    FROM TbEquipAttributeInfo a
    LEFT JOIN TbEquipAttributesPropsInfo p ON a.Id = p.Id
    WHERE a.Weight = 100
    ORDER BY a.Id
""").fetchall()

gear_attributes = []
all_props = {}
for id_val, typ, weight, min_q, max_q, min_r, max_r, equip_type, props_json in rows:
    props = json.loads(props_json) if props_json else []
    value_tiers = []
    for p in props:
        for prop_name, prop_val in p.items():
            value_tiers.append({"prop": prop_name, "value": prop_val})
            if prop_name not in all_props:
                all_props[prop_name] = []
            all_props[prop_name].append({
                "id": id_val, "value": prop_val,
                "min_q": min_q, "max_q": max_q,
                "min_r": min_r, "max_r": max_r
            })
    gear_attributes.append({
        "id": id_val, "type": typ, "weight": weight,
        "min_quality": min_q, "max_quality": max_q,
        "min_rank": min_r, "max_rank": max_r,
        "equip_type": equip_type,
        "value_tiers": value_tiers
    })

with open(f"{OUTDIR}/gear_attributes.json", "w") as f:
    json.dump(gear_attributes, f, indent=1)
print(f"Saved gear_attributes.json: {len(gear_attributes)} attributes")

# All rollable stats by prop type
prop_summary = {}
for prop_name, entries in sorted(all_props.items()):
    vals = sorted(set(e["value"] for e in entries))
    prop_summary[prop_name] = {
        "values": vals,
        "min_quality": min(e["min_q"] for e in entries),
        "max_quality": max(e["max_q"] for e in entries),
        "min_rank": min(e["min_r"] for e in entries),
        "max_rank": max(e["max_r"] for e in entries),
        "num_tiers": len(entries),
        "types": list(set(e.get("type", "SingleProp") for e in entries))
    }

with open(f"{OUTDIR}/gear_prop_summary.json", "w") as f:
    json.dump(prop_summary, f, indent=1)
print(f"Saved gear_prop_summary.json: {len(prop_summary)} prop types")

# ============================================================
# 2. Gear quality → secondary prop count + value scale range
# ============================================================
rank_rows = DB.execute("SELECT Quality, \"Index\", RankOtherPropNums, RankOtherPropRange FROM TbEquipRankInfo ORDER BY \"Index\"").fetchall()
quality_props = {}
for quality, idx, nums, rng in rank_rows:
    quality_props[quality] = {
        "index": idx,
        "secondary_prop_counts": json.loads(nums),
        "value_scale_range": json.loads(rng)
    }

with open(f"{OUTDIR}/gear_quality_props.json", "w") as f:
    json.dump(quality_props, f, indent=1)
print(f"Saved gear_quality_props.json: {len(quality_props)} qualities")

# ============================================================
# 3. Suppression table + region data (already exported but verify)
# ============================================================
suppression_path = f"{OUTDIR}/suppression.json"
if not os.path.exists(suppression_path):
    suppression = {}
    rows = DB.execute("SELECT Level, RangeLimit, ParameterA, ParameterB FROM TbFightCombatRatingSuppressionInfo ORDER BY Level, RangeLimit").fetchall()
    for lv, lim, a, b in rows:
        suppression.setdefault(lv, []).append([lim, a, b])
    for lv in suppression:
        suppression[lv].sort(key=lambda r: r[0])
    with open(suppression_path, "w") as f:
        json.dump(suppression, f)
    print(f"Saved suppression.json: {len(suppression)} levels")
else:
    print(f"suppression.json already exists")

upper_path = f"{OUTDIR}/suppression_upper.json"
if not os.path.exists(upper_path):
    battle = json.loads(DB.execute("select Battle from TbGameSettings").fetchone()[0])
    upper = battle.get("CombatRatingSuppressionUpperLimit", 1.0)
    if isinstance(upper, str):
        upper = float(upper) / 10000 if abs(float(upper)) > 10 else float(upper)
    with open(upper_path, "w") as f:
        json.dump({"upper": upper}, f)
    print(f"Saved suppression_upper.json: upper={upper}")
else:
    print(f"suppression_upper.json already exists")

# ============================================================
# 4. Per-CR band stat blocks per class
# ============================================================
CR_BANDS = [43000, 58000, 86000, 103000, 130000]
CLASSES = ["Fashi", "Doushi", "Shushi"]

# Load level_props.csv curves
CURVES = {}
with open(f"{ROOT}/data/level_props.csv", encoding="utf-8") as f:
    next(f)
    for line in f:
        cid, lv, prop, raw, _ = line.rstrip("\n").split(",")
        CURVES.setdefault(int(cid), {}).setdefault(int(lv), {})[prop] = int(raw)

def curve(cid, level):
    return CURVES.get(int(cid), {}).get(int(level), {})

def add(*dicts):
    out = {}
    for d in dicts:
        for k, v in d.items():
            out[k] = out.get(k, 0) + v
    return out

# Class info
CLASS_INFO = {}
for prof, lp, feat in DB.execute("SELECT Profession, LevelPropId, FeatureProps FROM TbProfessionBaseInfo"):
    CLASS_INFO[prof] = {"lp": lp, "feat": json.loads(feat)}

SUBRANK = {"Norank": 1, "Blackiron1": 2, "Blackiron2": 3, "Blackiron3": 4, "Bronze1": 5, "Bronze2": 6, "Bronze3": 7}

def apply_class_features(base_props, profession):
    feat = CLASS_INFO[profession]["feat"]
    out = dict(base_props)
    rate_map = {"Attack": "BaseAttackRate", "MaxHp": "BaseMaxHpRate", "Defence": "BaseDefenceRate", "Speed": "BaseSpeedRate"}
    for stat, rate_prop in rate_map.items():
        base_key = "Base" + stat
        if base_key in out and rate_prop in feat:
            rate = feat[rate_prop] / 10000.0
            out[stat] = int(out.get(base_key, 0) * (1.0 + rate))
    for prop in ("CritRatePercent", "BlockPercent", "BlockAvoidPercent", "CritAvoidPercent", "CureAddPercent"):
        if prop in feat:
            out[prop] = out.get(prop, 0) + feat[prop] / 10000.0
    return out

def strip_class_features(stats, profession):
    feat = CLASS_INFO[profession]["feat"]
    out = dict(stats)
    rate_map = {"Attack": "BaseAttackRate", "MaxHp": "BaseMaxHpRate", "Defence": "BaseDefenceRate", "Speed": "BaseSpeedRate"}
    for stat, rate_prop in rate_map.items():
        if rate_prop in feat:
            rate = feat[rate_prop] / 10000.0
            out[stat] = out.get(stat, 0) / (1.0 + rate)
    return out

QUALITY_BONUS = {"White": 0.0, "Blue": 0.10, "Purple": 0.25, "Orange": 0.42}

# Gear pieces
GEAR_PIECES = {}
rows = DB.execute("""
    SELECT e.ClassId, i.ItemType, e.Level, e.MainPropType, e.MainPropId, e.SecPropId
    FROM TbEquipInfo e JOIN TbItemInfo i ON i.ClassId=e.ClassId
    WHERE e.Level >= 0
    ORDER BY e.ClassId
""").fetchall()
for cid, item_type, level, main_type, main_prop_id, sec_prop_id in rows:
    slot = {"Wand": "weapon", "Helmet": "helmet", "Clothes": "clothes", "Boot": "boot"}.get(item_type, item_type)
    GEAR_PIECES.setdefault(slot, []).append({
        "cid": cid, "item_type": item_type, "level": level,
        "main_prop_type": main_type, "main_prop_id": main_prop_id, "sec_prop_id": sec_prop_id
    })

def gear_piece(main_prop_type, main_prop_id, sec_prop_id, item_level, upgrade, quality_names):
    out = {}
    up = curve(1200, upgrade)
    qnames = quality_names.split("|") if isinstance(quality_names, str) else [quality_names]
    bonus = sum(QUALITY_BONUS[q] for q in qnames) / len(qnames)
    main_curve = curve(main_prop_id, item_level)
    if main_prop_type in main_curve:
        v = main_curve[main_prop_type]
        out = add(out, {main_prop_type: int(v * (1 + up.get(main_prop_type, 0) / 10000) * (1 + bonus))})
    sec_curve = curve(sec_prop_id, item_level)
    n_secs = len(sec_curve)
    for prop, val in sec_curve.items():
        out = add(out, {prop: int(val * (1 + up.get(prop, 0) / 10000) * (1 + bonus) * (1 / n_secs))})
    return out

def gear_stats(item_level, upgrade, quality_names):
    out = {}
    for slot, pieces in GEAR_PIECES.items():
        available = [p for p in pieces if p["level"] <= item_level]
        if not available:
            continue
        piece = max(available, key=lambda p: p["level"])
        stats = gear_piece(piece["main_prop_type"], piece["main_prop_id"], piece["sec_prop_id"],
                          item_level, upgrade, quality_names)
        for prop, val in stats.items():
            out[prop] = out.get(prop, 0) + val
    return out

def base_props(level, subrank, profession):
    lp = CLASS_INFO[profession]["lp"]
    return add(curve(1, level), curve(50, SUBRANK.get(subrank, 5)), curve(lp, 1))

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
    "BaseCritRatePercentValue": 1373.0, "BaseCritAvoidPercentValue": 1373.0,
    "BaseBlockPercentValue": 1373.0, "BaseBlockAvoidPercentValue": 1373.0,
    "BaseElementMaster": 1690.0, "BaseElementResistance": 1690.0,
    "BaseElementAdd": 2926.0, "BaseElementReduce": 2926.0,
    "BaseKongFuMaster": 1690.0, "BaseKongFuResistance": 1690.0,
    "BaseEffectRate": 1220.0, "BaseEffectDodge": 1220.0,
    "BaseCureAdd": 1373.0, "BaseBeCureAdd": 1373.0,
}

stat_blocks = {}
for cr in CR_BANDS:
    stat_blocks[str(cr)] = {}
    for cls in CLASSES:
        level = min(100, max(27, int(CURRENT_LEVEL * (cr / CURRENT_CR) ** 0.5)))
        ilvl = min(40, level)
        upgrade = min(45, max(0, (level - 27) // 2))
        
        gs = gear_stats(ilvl, upgrade, "Blue|Purple")
        bp = base_props(level, "Bronze1", cls)
        base_with_features = apply_class_features(bp, cls)
        
        gear_ratio = {}
        for prop in ("Attack", "Defence", "MaxHp", "Speed"):
            if prop in gs and prop in base_with_features:
                gear_ratio[prop] = gs[prop] / max(base_with_features.get(prop, 1), 1)
        
        base_no_class = strip_class_features(CURRENT_STATS, "Fashi")
        scaled = {}
        cr_ratio = cr / CURRENT_CR
        for k, v in base_no_class.items():
            if k in ("Attack", "Defence", "MaxHp", "Speed"):
                ratio = gear_ratio.get(k, 1.0)
                scaled[k] = v * ratio
            elif k.endswith("Percent") or k.endswith("Value"):
                scaled[k] = v * (cr_ratio ** 0.3)
            elif k.startswith("Base"):
                scaled[k] = v
            else:
                scaled[k] = v * (cr_ratio ** 0.78)
        
        out = apply_class_features(scaled, cls)
        for prop in ("Attack", "Defence", "MaxHp", "Speed"):
            if prop in gs:
                rate = CLASS_INFO[cls]["feat"].get(f"Base{prop}Rate", 0) / 10000.0
                out[prop] = gs[prop] * (1.0 + rate)
        
        out["level"] = level
        out["subrank"] = "Bronze1"
        out["profession"] = cls
        out["target_cr"] = cr
        stat_blocks[str(cr)][cls] = out

with open(f"{OUTDIR}/stat_blocks_per_cr.json", "w") as f:
    json.dump(stat_blocks, f, indent=1)
print(f"Saved stat_blocks_per_cr.json: {len(CR_BANDS)} CR bands x {len(CLASSES)} classes")

print("\nAll data saved to", OUTDIR)
