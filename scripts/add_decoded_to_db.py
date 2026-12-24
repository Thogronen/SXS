"""Load decoded CSV/JSON tables into additive decoded_* tables in data/sxs.db.

Does NOT modify any existing Luban table, view, build_db.py, or strategy_tables.py.
Creates/replaces:
  - decoded_class_stats
  - decoded_stat_breakpoints
  - decoded_arena_guard_templates
  - decoded_arena_daily_awards
  - decoded_arena_season_awards
  - decoded_battle_royale_buffs
  - decoded_autoplayer_hangup
"""

from __future__ import annotations

import csv
import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "sxs.db"
DATA_DIR = ROOT / "data"


def load_csv_table(conn: sqlite3.Connection, table_name: str, csv_path: Path) -> int:
    with csv_path.open(encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        cols = reader.fieldnames or []
        rows = list(reader)
    conn.execute(f"DROP TABLE IF EXISTS {table_name}")
    col_defs = ", ".join(f'"{c}" TEXT' for c in cols)
    conn.execute(f"CREATE TABLE {table_name} ({col_defs})")
    placeholders = ", ".join("?" for _ in cols)
    conn.executemany(
        f"INSERT INTO {table_name} VALUES ({placeholders})",
        [[r[c] for c in cols] for r in rows],
    )
    return len(rows)


def load_json_tables(conn: sqlite3.Connection) -> dict:
    """Arena / Battle Royale / autoplayer decoded_* tables from data\\*_config.json (CSV-sourced ones live in extra_tables.py)."""
    arena = json.loads((DATA_DIR / "arena_config.json").read_text(encoding="utf-8"))
    br = json.loads((DATA_DIR / "battle_royale_config.json").read_text(encoding="utf-8"))
    auto = json.loads((DATA_DIR / "autoplayer_config.json").read_text(encoding="utf-8"))
    counts = {}
    # Arena guard templates
    conn.execute("DROP TABLE IF EXISTS decoded_arena_guard_templates")
    conn.execute(
        "CREATE TABLE decoded_arena_guard_templates ("
        "Id INT PRIMARY KEY, Profession TEXT, ProfessionInGame TEXT, "
        "Level INT, SubRank TEXT, ActiveSkill TEXT, PassiveSkill TEXT)"
    )
    conn.executemany(
        "INSERT INTO decoded_arena_guard_templates VALUES (?,?,?,?,?,?,?)",
        [
            (
                g["Id"],
                g["Profession"],
                g.get("ProfessionInGame", g["Profession"]),
                g["Level"],
                g["SubRank"],
                json.dumps(g["ActiveSkill"]),
                json.dumps(g["PassiveSkill"]),
            )
            for g in arena["guard_templates"]
        ],
    )
    counts["decoded_arena_guard_templates"] = len(arena["guard_templates"])

    # Arena daily awards
    conn.execute("DROP TABLE IF EXISTS decoded_arena_daily_awards")
    conn.execute(
        "CREATE TABLE decoded_arena_daily_awards ("
        "PlanesCount INT, LastRank INT, Dawnium INT, ArenaToken INT)"
    )
    conn.executemany(
        "INSERT INTO decoded_arena_daily_awards VALUES (?,?,?,?)",
        [
            (
                a["PlanesCount"],
                a["LastRank"],
                a["Award"].get("2", 0),
                a["Award"].get("7", 0),
            )
            for a in arena["daily_awards"]
        ],
    )
    counts["decoded_arena_daily_awards"] = len(arena["daily_awards"])

    # Arena season awards
    conn.execute("DROP TABLE IF EXISTS decoded_arena_season_awards")
    conn.execute(
        "CREATE TABLE decoded_arena_season_awards ("
        "PlanesCount INT, SeasonInterval INT, LastRank INT, "
        "Dawnium INT, ArenaToken INT, CommonTreasurePiece INT, LimitedTreasurePiece INT)"
    )
    conn.executemany(
        "INSERT INTO decoded_arena_season_awards VALUES (?,?,?,?,?,?,?)",
        [
            (
                a["PlanesCount"],
                a["SeasonInterval"],
                a["LastRank"],
                a["SlotCounts"].get("Morningstar", 0),
                a["SlotCounts"].get("ArenaCoin", 0),
                a["SlotCounts"].get("CommonTreasurePiece", 0),
                a["SlotCounts"].get("LimitedTreasurePiece", 0),
            )
            for a in arena["season_awards"]
        ],
    )
    counts["decoded_arena_season_awards"] = len(arena["season_awards"])

    # Battle Royale fight buffs
    conn.execute("DROP TABLE IF EXISTS decoded_battle_royale_buffs")
    conn.execute(
        "CREATE TABLE decoded_battle_royale_buffs ("
        "ClassId INT PRIMARY KEY, FightStatusId INT, Level INT, Type TEXT, Quality TEXT)"
    )
    conn.executemany(
        "INSERT INTO decoded_battle_royale_buffs VALUES (?,?,?,?,?)",
        [
            (
                b["ClassId"],
                b["FightStatusId"],
                b["Level"],
                b["Type"],
                (b.get("Config") or {}).get("Quality", ""),
            )
            for b in br["fight_buffs"]
        ],
    )
    counts["decoded_battle_royale_buffs"] = len(br["fight_buffs"])

    # Autoplayer hang-up summary
    rewards_by_id = {r["Id"]: r for r in auto["hang_up_rewards"]}
    conn.execute("DROP TABLE IF EXISTS decoded_autoplayer_hangup")
    conn.execute(
        "CREATE TABLE decoded_autoplayer_hangup ("
        "Id INT PRIMARY KEY, BindFurniture TEXT, CanLevelUp INT, "
        "RewardRuleId INT, HourlyOutput REAL, LevelRuleId INT)"
    )
    conn.executemany(
        "INSERT INTO decoded_autoplayer_hangup VALUES (?,?,?,?,?,?)",
        [
            (
                h["Id"],
                h["BindFurniture"],
                h["CanLevelUp"],
                rewards_by_id.get(h["Id"], {}).get("RewardRuleId", -1),
                rewards_by_id.get(h["Id"], {}).get("HourlyOutput", 0.0),
                h["LevelRuleId"],
            )
            for h in auto["hang_up"]
        ],
    )
    counts["decoded_autoplayer_hangup"] = len(auto["hang_up"])

    return counts


def main() -> None:
    with sqlite3.connect(DB_PATH) as conn:
        counts = load_json_tables(conn)
        conn.commit()
    for k, v in counts.items():
        print(f"Loaded {k}: {v} rows")


if __name__ == "__main__":
    main()
