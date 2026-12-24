"""Export all 30 class stat multipliers and stat breakpoints to CSV tables.

Read-only on data/sxs.db and data/level_props.csv.
Writes:
  - data/class_stats.csv
  - data/stat_breakpoints.csv
"""

from __future__ import annotations

import csv
import json
import math
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "sxs.db"
LEVEL_PROPS_PATH = ROOT / "data" / "level_props.csv"
OUT_CLASS = ROOT / "data" / "class_stats.csv"
OUT_BREAKPOINTS = ROOT / "data" / "stat_breakpoints.csv"

PROFESSION_EN = {
    "Zhanshi": "Warrior",
    "Fashi": "Mage",
    "Huwei": "Knight",
    "Doushi": "Duelist",
    "Shushi": "Sorcerer",
    "Xianzhe": "Sage",
    "Dunjiashi": "Paladin",
    "Kuangzhanshi": "Berserker",
    "Modaoshi": "Archmage",
    "Mishushi": "Arcanist",
    "Shouhuzhe": "Guardian",
    "Zhengfuzhe": "Conqueror",
    "Huimiezhe": "Destroyer",
    "Zhangkongzhe": "Dominator",
    "LegendShouhuzhe": "Templar",
    "LegendZhengfuzhe": "Ravager",
    "LegendHuimiezhe": "Magister",
    "LegendZhangkongzhe": "Prophet",
    "Shouhuzhe6": "Justicar",
    "Zhengfuzhe6": "Marauder",
    "Huimiezhe6": "Arcanarch",
    "Zhangkongzhe6": "Hierarch",
    "Shouhuzhe7": "Vindicator",
    "Zhengfuzhe7": "Doomreaver",
    "Huimiezhe7": "Thaumaturge",
    "Zhangkongzhe7": "Demiurge",
    "Shouhuzhe8": "Caelifer",
    "Zhengfuzhe8": "Infernifer",
    "Huimiezhe8": "Entropist",
    "Zhangkongzhe8": "Omnifex",
}


def export_classes(conn: sqlite3.Connection) -> int:
    rows = conn.execute(
        "SELECT Profession, Rank, PrePro, BadgeClassId, LevelPropId, FeatureProps "
        "FROM TbProfessionBaseInfo WHERE Rank > 0 ORDER BY Rank, BadgeClassId"
    ).fetchall()

    fieldnames = [
        "class_name",
        "internal_name",
        "rank",
        "pre_class",
        "badge_id",
        "level_prop_id",
        "base_hp_pct",
        "base_atk_pct",
        "base_def_pct",
        "base_spd_pct",
        "block_pct",
        "crit_pct",
        "block_pierce_pct",
        "crit_res_pct",
        "cure_add_pct",
    ]
    with OUT_CLASS.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for prof, rank, pre, badge, lpid, fp_raw in rows:
            fp = json.loads(fp_raw or "{}")
            w.writerow(
                {
                    "class_name": PROFESSION_EN.get(prof, prof),
                    "internal_name": prof,
                    "rank": rank,
                    "pre_class": PROFESSION_EN.get(pre, pre),
                    "badge_id": badge,
                    "level_prop_id": lpid,
                    "base_hp_pct": fp.get("BaseMaxHpRate", 0) / 100.0,
                    "base_atk_pct": fp.get("BaseAttackRate", 0) / 100.0,
                    "base_def_pct": fp.get("BaseDefenceRate", 0) / 100.0,
                    "base_spd_pct": fp.get("BaseSpeedRate", 0) / 100.0,
                    "block_pct": fp.get("BlockPercent", 0) / 100.0,
                    "crit_pct": fp.get("CritRatePercent", 0) / 100.0,
                    "block_pierce_pct": fp.get("BlockAvoidPercent", 0) / 100.0,
                    "crit_res_pct": fp.get("CritAvoidPercent", 0) / 100.0,
                    "cure_add_pct": fp.get("CureAddPercent", 0) / 100.0,
                }
            )
    return len(rows)


def export_breakpoints(conn: sqlite3.Connection) -> int:
    battle = json.loads(
        conn.execute("SELECT Battle FROM TbGameSettings").fetchone()[0]
    )
    records = []

    # Speed breakpoints for 10-round fight: turns = floor(sqrt(SPD) / 5)
    for turns in range(8, 22):
        spd = (turns * 5) ** 2
        records.append(
            {
                "category": "speed_10_round",
                "name": f"{turns}_turns",
                "value": spd,
                "unit": "Speed",
                "notes": f"{turns} turns in 10 rounds; {turns // 2} casts of 1-CD skill",
            }
        )

    # Caps and floors from TbGameSettings.Battle + battle.rs
    caps = [
        ("cap_floor", "min_crit_power", battle["MinCritPowerPercent"], "multiplier", "Minimum crit multiplier even vs high Crit RES"),
        ("cap_floor", "min_block_value", battle["MinBlockValuePercent"], "multiplier", "Minimum block divisor even vs high Block Pierce"),
        ("cap_floor", "crit_chance_base", 0.05, "rate", "Base crit chance before bonuses; clamped [0, 1]"),
        ("cap_floor", "dmg_reduce_denom_floor", 0.1, "multiplier", "Floor on max(0.1, 1 + DmgReducePercent)"),
        ("cap_floor", "effect_dodge_denom_floor", 0.1, "multiplier", "Floor on max(0.1, 1 + EffectDodge / BaseEffectDodge)"),
        ("cap_floor", "abnormal_debuff_decay", battle["ContinuousAbnormalDebuffRateDecay"], "rate", "Consecutive abnormal debuff rate decay"),
        ("cap_floor", "cure_add_soft_cap_threshold", battle["CureAddSoftCapThreshold"] / 10000.0, "rate", "Soft cap starts at +500% CureAdd"),
        ("cap_floor", "cure_add_overflow_scale", battle["CureAddOverflowScale"] / 10000.0, "rate", "Overflow scale 2.5 (asymptote +750% = 8.5x)"),
        ("cap_floor", "fixed_dmg_limit_pct", battle["FixedDmgLimitPercent"] / 10000.0, "rate", "Fixed damage reduction floor (-90%)"),
    ]
    for cat, name, val, unit, notes in caps:
        records.append({"category": cat, "name": name, "value": val, "unit": unit, "notes": notes})

    # Sub-rank secondary denominators from level_props.csv (class_id 2..9 at level 1)
    rank_names = {
        "2": "Norank/Blackiron",
        "3": "Elite (Bronze)",
        "4": "Silver",
        "5": "Gold",
        "6": "Saint",
        "7": "Legend",
        "8": "Angel",
        "9": "Godtouched+",
    }
    if LEVEL_PROPS_PATH.exists():
        with LEVEL_PROPS_PATH.open(encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                cid = r.get("class_id")
                if cid in rank_names and r.get("level") == "1":
                    records.append(
                        {
                            "category": "rank_denominator",
                            "name": f"{rank_names[cid]}_{r['prop']}",
                            "value": float(r["value_raw"]),
                            "unit": "rating_per_100pct",
                            "notes": f"class_id={cid} Lv1 denominator for {r['prop']}",
                        }
                    )

    fieldnames = ["category", "name", "value", "unit", "notes"]
    with OUT_BREAKPOINTS.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(records)
    return len(records)


def main() -> None:
    uri = f"file:{DB_PATH.as_posix()}?mode=ro"
    with sqlite3.connect(uri, uri=True) as conn:
        n_cls = export_classes(conn)
        n_bp = export_breakpoints(conn)
    print(f"Wrote {OUT_CLASS.relative_to(ROOT)} ({n_cls} rows)")
    print(f"Wrote {OUT_BREAKPOINTS.relative_to(ROOT)} ({n_bp} rows)")


if __name__ == "__main__":
    main()
