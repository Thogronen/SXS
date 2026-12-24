"""Export player XP thresholds, Bed EXP curve, and sub-rank level caps to CSV and data/sxs.db.

Writes:
  - data/xp_thresholds.csv -> decoded_xp_thresholds
  - data/bed_exp_curve.csv -> decoded_bed_exp_curve
  - data/subrank_level_caps.csv -> decoded_subrank_level_caps
"""

from __future__ import annotations

import csv
import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "sxs.db"
DATA_DIR = ROOT / "data"

SUBRANK_IN_GAME = {
    "Norank": "Novice",
    "Blackiron1": "Blackiron I",
    "Blackiron2": "Blackiron II",
    "Blackiron3": "Blackiron III",
    "Bronze1": "Elite I",
    "Bronze2": "Elite II",
    "Bronze3": "Elite III",
    "Silver1": "Silver I",
    "Silver2": "Silver II",
    "Silver3": "Silver III",
    "Gold1": "Gold I",
    "Gold2": "Gold II",
    "Gold3": "Gold III",
    "Saint1": "Saint I",
    "Saint2": "Saint II",
    "Saint3": "Saint III",
    "Legend1": "Legend I",
    "Legend2": "Legend II",
    "Legend3": "Legend III",
    "Angel1": "Angel I",
    "Angel2": "Angel II",
    "Angel3": "Angel III",
}


def write_and_load(
    conn: sqlite3.Connection,
    csv_path: Path,
    table_name: str,
    fieldnames: list[str],
    rows: list[dict],
) -> None:
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)

    conn.execute(f"DROP TABLE IF EXISTS {table_name}")
    col_defs = ", ".join(f'"{c}" TEXT' for c in fieldnames)
    conn.execute(f"CREATE TABLE {table_name} ({col_defs})")
    placeholders = ", ".join("?" for _ in fieldnames)
    conn.executemany(
        f"INSERT INTO {table_name} VALUES ({placeholders})",
        [[r[c] for c in fieldnames] for r in rows],
    )


def main() -> None:
    with sqlite3.connect(DB_PATH) as conn:
        # 1. Player XP thresholds (TbLevelExp Id=1)
        exp_list = json.loads(
            conn.execute("SELECT Exp FROM TbLevelExp WHERE Id = 1").fetchone()[0]
        )
        xp_rows = []
        for lv in range(1, len(exp_list)):
            cum = exp_list[lv]
            prev = exp_list[lv - 1]
            xp_rows.append(
                {
                    "level": lv,
                    "cumulative_exp": cum,
                    "exp_from_prev": cum - prev if lv > 1 else 0,
                }
            )
        write_and_load(
            conn,
            DATA_DIR / "xp_thresholds.csv",
            "decoded_xp_thresholds",
            ["level", "cumulative_exp", "exp_from_prev"],
            xp_rows,
        )

        # 2. Bed EXP curve (TbFurnitureLevelRuleInfo Id=2, base 50/h)
        bed_rows_raw = conn.execute(
            "SELECT Level, LevelNum, MaxStoreTimeThread "
            "FROM TbFurnitureLevelRuleInfo WHERE Id = 2 ORDER BY Level"
        ).fetchall()
        bed_rows = [
            {
                "blessing_level": lv,
                "level_num": num,
                "base_exp_per_hour": round(50.0 * num, 2),
                "base_exp_per_day": round(50.0 * num * 24.0, 2),
                "max_store_hours": cap,
                "base_max_store_exp": round(50.0 * num * cap, 2),
            }
            for lv, num, cap in bed_rows_raw
        ]
        write_and_load(
            conn,
            DATA_DIR / "bed_exp_curve.csv",
            "decoded_bed_exp_curve",
            [
                "blessing_level",
                "level_num",
                "base_exp_per_hour",
                "base_exp_per_day",
                "max_store_hours",
                "base_max_store_exp",
            ],
            bed_rows,
        )

        # 3. Sub-rank level caps (TbPlayerSubRankInfo)
        rank_rows_raw = conn.execute(
            "SELECT SubRank, LevelLimit FROM TbPlayerSubRankInfo ORDER BY rowid"
        ).fetchall()
        rank_rows = [
            {
                "subrank": sr,
                "in_game_name": SUBRANK_IN_GAME.get(sr, sr),
                "level_cap": cap,
                "cumulative_exp_to_cap": exp_list[cap] if cap < len(exp_list) else None,
            }
            for sr, cap in rank_rows_raw
        ]
        write_and_load(
            conn,
            DATA_DIR / "subrank_level_caps.csv",
            "decoded_subrank_level_caps",
            ["subrank", "in_game_name", "level_cap", "cumulative_exp_to_cap"],
            rank_rows,
        )

        conn.commit()

    print(f"Exported & loaded decoded_xp_thresholds ({len(xp_rows)} rows)")
    print(f"Exported & loaded decoded_bed_exp_curve ({len(bed_rows)} rows)")
    print(f"Exported & loaded decoded_subrank_level_caps ({len(rank_rows)} rows)")


if __name__ == "__main__":
    main()
