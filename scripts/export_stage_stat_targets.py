"""Build engine-readable stage-by-stage class stat targets and stat-skill drop thresholds.

Outputs:
  - sim_port/data/stage_stat_targets.json
  - data/stage_stat_targets.csv -> decoded_stage_stat_targets in data/sxs.db
  - data/stat_skill_thresholds.csv -> decoded_stat_skill_thresholds in data/sxs.db
"""
import csv
import json
import os
import sqlite3
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT, "data", "sxs.db")
LEVEL_PROPS_CSV = os.path.join(ROOT, "data", "level_props.csv")
REGION_LIST_JSON = os.path.join(ROOT, "sim_port", "data", "region_list.json")
RULES_JSON = os.path.join(ROOT, "sim_port", "rules", "out", "rules_all.json")

OUT_JSON = os.path.join(ROOT, "sim_port", "data", "stage_stat_targets.json")
OUT_STAGE_CSV = os.path.join(ROOT, "data", "stage_stat_targets.csv")
OUT_SKILL_CSV = os.path.join(ROOT, "data", "stat_skill_thresholds.csv")

# Map world progression order -> (stage_tier, monster_curve_id, representative_level, speed_scale, player_rank_for_class, player_denom_class_id)
MAP_TIERS = {
    10: ("Norank",     500, 10,  1,    1, 2),
    11: ("Blackiron",  500, 50,  1,    2, 2),
    12: ("Bronze",     500, 75,  1,    3, 3),
    16: ("Silver",     501, 100, 1,    4, 4),
    13: ("Silver",     501, 90,  1,    4, 4),
    14: ("Gold",       502, 120, 1,    5, 5),
    17: ("Saint",      503, 145, 1,    6, 6),
    19: ("Legend",     504, 175, 10,   7, 7),
    21: ("Angel",      505, 200, 150,  8, 8),
    23: ("Godtouched", 506, 230, 1500, 8, 9),
}

CLASS_LINES = {
    "Knight":   {1: "Warrior", 2: "Knight",   3: "Paladin",   4: "Guardian",  5: "Templar",   6: "Justicar",  7: "Vindicator",  8: "Caelifer"},
    "Duelist":  {1: "Warrior", 2: "Duelist",  3: "Berserker", 4: "Conqueror", 5: "Ravager",   6: "Marauder",  7: "Doomreaver",  8: "Infernifer"},
    "Sorcerer": {1: "Mage",    2: "Sorcerer", 3: "Archmage",  4: "Destroyer", 5: "Magister",  6: "Arcanarch", 7: "Thaumaturge", 8: "Entropist"},
    "Sage":     {1: "Mage",    2: "Sage",     3: "Arcanist",  4: "Dominator", 5: "Prophet",   6: "Hierarch",  7: "Demiurge",    8: "Omnifex"},
}

DROP_RULES = {
    "CritRatePercent":   ("crit_cap_100", "Drop once class + % gear Crit >= 95% + enemy CritAvoid% (or 100% effective Crit)."),
    "BlockPercent":      ("block_cap_100", "Drop once Knight class + % gear Block >= 100% + enemy BlockAvoid%."),
    "Speed":             ("spd_even_turn", "Drop whenever removing it keeps you at or above your target even-turn SPD breakpoint."),
    "CritPowerPercent":  ("crit_power_or_atk", "Keep on Duelist/Crit builds after 100% Crit; swap for ATK/Elemental DMG if crit is not capped."),
    "BlockValuePercent": ("block_value_tank", "Keep on Knight tank builds when Block% is high; drop in pure DPS/burst fights."),
    "EffectRate":        ("effect_cap_100", "Drop once EffectRate / BaseEffectRate >= 100% + enemy EffectDodge% (or when not running DoT/control)."),
    "CureAddPercent":    ("cure_soft_cap_500", "Diminishes above +500% CureAdd (max +750%); swap out once Sage healing exceeds +500%."),
    "Attack":            ("never_hard_capped", "ATK has no cap and counts twice; keep unless replaced by a higher-tier multiplier."),
    "Defence":           ("smooth_armor", "Smooth diminishing returns; keep on Knight/tank setups, swap for ATK in timed DPS checks."),
    "MaxHp":             ("hp_scaling", "Keep on Sage (SkillCureByHp) or survivability checks; swap for ATK when survival is comfortable."),
}


def load_level_props():
    lp = {}
    with open(LEVEL_PROPS_CSV, "r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            cid = int(row["class_id"])
            lv = int(row["level"])
            lp.setdefault((cid, lv), {})[row["prop"]] = float(row["value_scaled_if_float"])
    return lp


def load_skill_names(con):
    names = {}
    sys.path.insert(0, os.path.join(ROOT, "scripts"))
    try:
        import q as qmod
        # Use TbSkillInfo + item lookup if available, else fallback to rules_all.json
    except Exception:
        pass
    if os.path.exists(RULES_JSON):
        with open(RULES_JSON, "r", encoding="utf-8") as f:
            r = json.load(f)
        for sid, sk in r.get("skills", {}).items():
            nm = sk.get("name", "")
            if isinstance(nm, dict):
                nm = nm.get("v", "")
            if nm:
                names[int(sid)] = nm
    # Also read game_names/lang or TbItemInfo if present
    cur = con.cursor()
    for tid, nm in cur.execute("SELECT ClassId, Name_en FROM TbItemInfo WHERE ClassId BETWEEN 10000 AND 11000"):
        if nm and tid not in names:
            names[tid] = nm
    return names


def main():
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    lp = load_level_props()

    with open(REGION_LIST_JSON, "r", encoding="utf-8") as f:
        rl = json.load(f)
    by_map = {}
    for v in rl.values():
        by_map.setdefault(v["map"], []).append(v)

    # Load decoded_class_stats for exact class bonuses
    class_stats = {}
    for r in cur.execute("SELECT class_name, rank, block_pct, crit_pct, block_pierce_pct, crit_res_pct, cure_add_pct FROM decoded_class_stats"):
        class_stats[r[0]] = {
            "rank": int(r[1]),
            "block_pct": float(r[2]),
            "crit_pct": float(r[3]),
            "block_pierce_pct": float(r[4]),
            "crit_res_pct": float(r[5]),
            "cure_add_pct": float(r[6]),
        }

    stage_rows = []
    for map_id in [10, 11, 12, 13, 16, 14, 17, 19, 21, 23]:
        tier, mcurve, rep_lv, spd_scale, p_rank, denom_cid = MAP_TIERS[map_id]
        xs = by_map.get(map_id, [])
        lvs = [x["level"] for x in xs if x.get("level") is not None]
        lv_min, lv_max = (min(lvs), max(lvs)) if lvs else (rep_lv, rep_lv)
        sample_names = ", ".join(sorted(set(x["name"] for x in xs if x.get("name")))[:3])

        # Clamp rep_lv to available level_props for monster curve
        avail_lvs = sorted(lv for (c, lv) in lp if c == mcurve)
        mlv = max((lv for lv in avail_lvs if lv <= rep_lv), default=avail_lvs[0])
        mp = lp[(mcurve, mlv)]

        e_crit = round(mp.get("CritRatePercent", 0.0) * 100.0, 2)
        e_crit_avoid = round(mp.get("CritAvoidPercent", 0.0) * 100.0, 2)
        e_block = round(mp.get("BlockPercent", 0.0) * 100.0, 2)
        e_block_avoid = round(mp.get("BlockAvoidPercent", 0.0) * 100.0, 2)
        e_ed_base = mp.get("BaseEffectDodge", 1.0) or 1.0
        e_eff_dodge = round((mp.get("EffectDodge", 0.0) / e_ed_base) * 100.0, 2)

        denom_lvs = sorted(lv for (c, lv) in lp if c == denom_cid)
        dlv = denom_lvs[0] if denom_lvs else 1
        crit_denom_lv1 = int(round(lp.get((denom_cid, dlv), {}).get("BaseCritRatePercentValue", 0.0) * 10000))

        for line, rank_map in CLASS_LINES.items():
            cname = rank_map[p_rank]
            cs = class_stats[cname]
            target_crit = round(max(0.0, 95.0 + e_crit_avoid), 2)
            gear_crit_needed = round(max(0.0, target_crit - cs["crit_pct"]), 2)
            target_block = round(100.0 + e_block_avoid, 2) if line == "Knight" else 0.0
            gear_block_needed = round(max(0.0, target_block - cs["block_pct"]), 2) if line == "Knight" else 0.0
            target_bp = round(e_block, 2)
            gear_bp_needed = round(max(0.0, target_bp - cs["block_pierce_pct"]), 2)
            target_eff_rate = round(100.0 + e_eff_dodge, 2)

            stage_rows.append({
                "map_id": map_id,
                "stage_tier": tier,
                "sample_regions": sample_names,
                "level_min": lv_min,
                "level_max": lv_max,
                "speed_scale": spd_scale,
                "class_line": line,
                "class_name": cname,
                "class_rank": p_rank,
                "enemy_crit_pct": e_crit,
                "enemy_crit_avoid_pct": e_crit_avoid,
                "enemy_block_pct": e_block,
                "enemy_block_avoid_pct": e_block_avoid,
                "enemy_effect_dodge_pct": e_eff_dodge,
                "class_crit_pct": cs["crit_pct"],
                "class_block_pct": cs["block_pct"],
                "class_block_pierce_pct": cs["block_pierce_pct"],
                "class_crit_res_pct": cs["crit_res_pct"],
                "class_cure_add_pct": cs["cure_add_pct"],
                "target_crit_pct": target_crit,
                "gear_crit_needed_pct": gear_crit_needed,
                "target_block_pct": target_block,
                "gear_block_needed_pct": gear_block_needed,
                "target_block_pierce_pct": target_bp,
                "gear_block_pierce_needed_pct": gear_bp_needed,
                "target_effect_rate_pct": target_eff_rate,
                "spd_12t": round(3600 / spd_scale, 1),
                "spd_14t": round(4900 / spd_scale, 1),
                "spd_16t": round(6400 / spd_scale, 1),
                "spd_18t": round(8100 / spd_scale, 1),
                "spd_20t": round(10000 / spd_scale, 1),
                "rating_denom_crit_lv1": crit_denom_lv1,
            })

    # Stat-granting skills (active self-buffs from rules_all.json + PassivePropFactors from TbSkillInfo)
    skill_names = load_skill_names(con)
    c2001_r1 = lp.get((2001, 1), {})
    c2001_r3 = lp.get((2001, 3), {})

    skill_rows = []
    # Active self-buffs from rules_all.json
    if os.path.exists(RULES_JSON):
        with open(RULES_JSON, "r", encoding="utf-8") as f:
            rules = json.load(f)
        for sid_s, sk in sorted(rules.get("skills", {}).items(), key=lambda x: int(x[0])):
            sid = int(sid_s)
            b = sk.get("buffs", {}).get("v") if isinstance(sk.get("buffs"), dict) else sk.get("buffs")
            if not b:
                continue
            for st in b:
                if st.get("target") != "self":
                    continue
                mods = [(m["prop"], m["val"]["v"] if isinstance(m.get("val"), dict) else m.get("val")) for m in st.get("mods", [])]
                unm = [(m["prop"], m["v"]) for m in st.get("unmodelled", [])]
                for prop, val in mods + unm:
                    rule_key, rule_desc = DROP_RULES.get(prop, ("kit_dependent", f"Active self-buff ({prop}); keep while active buff beats alternative damage skill."))
                    skill_rows.append({
                        "skill_id": sid,
                        "name": skill_names.get(sid, f"Skill {sid}"),
                        "kind": "active",
                        "stat_prop": prop,
                        "pct_bonus_r1": round(val * 100.0, 2) if "Fixed" not in prop and "MoveDist" not in prop else 0.0,
                        "pct_bonus_r3": round(val * 100.0, 2) if "Fixed" not in prop and "MoveDist" not in prop else 0.0,
                        "flat_rating_r3": 0.0,
                        "duration_turns": st["rounds"]["v"],
                        "drop_rule": rule_key,
                        "drop_condition": rule_desc,
                    })

    # Passive stat skills from TbSkillInfo
    for cid, rpid, pf_json in cur.execute("SELECT ClassId, PassiveRankPropId, PassivePropFactors FROM TbSkillInfo WHERE ClassId BETWEEN 10000 AND 11000 ORDER BY ClassId"):
        if not pf_json or len(pf_json) <= 2:
            continue
        pf = json.loads(pf_json)
        for prop, raw_v in pf.items():
            if prop.endswith("Value"):
                continue
            base_v = raw_v / 10000.0
            m1 = c2001_r1.get(prop, 1.0) if rpid == 2001 else 1.0
            m3 = c2001_r3.get(prop, 1.0) if rpid == 2001 else 1.0
            pct_r1 = round(base_v * m1 * 100.0, 2) if ("Percent" in prop or "Scale" in prop or "DamageAdd" in prop or "Master" in prop or "Resistance" in prop or "Effect" in prop or "BreakResilience" in prop) else 0.0
            pct_r3 = round(base_v * m3 * 100.0, 2) if pct_r1 or ("Percent" in prop or "Scale" in prop) else 0.0
            flat_prop = prop + "Value" if (prop + "Value") in pf else (prop.replace("Percent", "") if prop.replace("Percent", "") in pf else None)
            flat_r3 = round((pf[flat_prop] / 10000.0) * c2001_r3.get(flat_prop, 1.0) * 10000, 1) if flat_prop else (round(raw_v, 1) if pct_r3 == 0.0 else 0.0)
            rule_key, rule_desc = DROP_RULES.get(prop, ("elemental_or_niche", f"Passive {prop} boost; keep if it matches your active element/kit, drop otherwise."))
            skill_rows.append({
                "skill_id": cid,
                "name": skill_names.get(cid, f"Skill {cid}"),
                "kind": "passive",
                "stat_prop": prop,
                "pct_bonus_r1": pct_r1,
                "pct_bonus_r3": pct_r3,
                "flat_rating_r3": flat_r3,
                "duration_turns": -1,
                "drop_rule": rule_key,
                "drop_condition": rule_desc,
            })

    # Write JSON for engine
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump({
            "stage_stat_targets": stage_rows,
            "stat_skill_thresholds": skill_rows,
        }, f, indent=2, ensure_ascii=False)

    # Write CSVs
    stage_cols = list(stage_rows[0].keys())
    with open(OUT_STAGE_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=stage_cols)
        w.writeheader()
        w.writerows(stage_rows)

    skill_cols = list(skill_rows[0].keys())
    with open(OUT_SKILL_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=skill_cols)
        w.writeheader()
        w.writerows(skill_rows)

    # Load into data/sxs.db
    cur.execute("DROP TABLE IF EXISTS decoded_stage_stat_targets")
    cur.execute(f"CREATE TABLE decoded_stage_stat_targets ({', '.join(c + (' TEXT' if c in ('stage_tier','sample_regions','class_line','class_name') else ' REAL' if 'pct' in c or 'spd_' in c else ' INTEGER') for c in stage_cols)})")
    cur.executemany(
        f"INSERT INTO decoded_stage_stat_targets ({', '.join(stage_cols)}) VALUES ({', '.join('?' for _ in stage_cols)})",
        [[r[c] for c in stage_cols] for r in stage_rows],
    )

    cur.execute("DROP TABLE IF EXISTS decoded_stat_skill_thresholds")
    cur.execute(f"CREATE TABLE decoded_stat_skill_thresholds ({', '.join(c + (' TEXT' if c in ('name','kind','stat_prop','drop_rule','drop_condition') else ' REAL' if 'pct_' in c or 'flat_' in c else ' INTEGER') for c in skill_cols)})")
    cur.executemany(
        f"INSERT INTO decoded_stat_skill_thresholds ({', '.join(skill_cols)}) VALUES ({', '.join('?' for _ in skill_cols)})",
        [[r[c] for c in skill_cols] for r in skill_rows],
    )
    con.commit()
    con.close()
    print(f"Exported {len(stage_rows)} stage_stat_targets and {len(skill_rows)} stat_skill_thresholds to JSON, CSV, and sxs.db")


if __name__ == "__main__":
    main()
