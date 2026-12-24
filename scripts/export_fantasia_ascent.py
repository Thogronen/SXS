"""Export Fantasia Ascent (DemonBattlefield) floors and rank offset scaling to CSV & data/sxs.db.

Writes:
  - data/fantasia_floors.csv -> decoded_fantasia_floors
  - data/fantasia_rank_scale.csv -> decoded_fantasia_rank_scale
"""

from __future__ import annotations

import csv
import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "sxs.db"
DATA_DIR = ROOT / "data"

ENTRY_NAMES = {
    1: "Blackiron",
    2: "Elite (Bronze)",
    3: "Silver",
    4: "Gold",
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
        items = dict(conn.execute("SELECT id, name FROM items").fetchall())
        rules = {
            rid: (json.loads(il or "[]"), json.loads(cl or "[]"))
            for rid, il, cl in conn.execute(
                "SELECT Id, IdList, CountList FROM TbRewardRuleInfo"
            ).fetchall()
        }

        floor_rows = []
        for entry, layer, cr_raw, stage_id, lv, max_r, aw_raw in conn.execute(
            "SELECT d.EntryIndex, d.Layer, d.CombatRating, d.Id, s.Level, s.MaxRound, s.Awards "
            "FROM TbStagePartInfoDemonBattlefield d "
            "LEFT JOIN TbStageInfo s ON d.Id = s.Id "
            "ORDER BY d.EntryIndex, d.Layer"
        ).fetchall():
            cr = json.loads(cr_raw or "[]")
            aw_ids = json.loads(aw_raw or "[]")
            rewards = []
            for rid in aw_ids:
                ids, cnts = rules.get(rid, ([], []))
                for iid, c in zip(ids, cnts):
                    rewards.append(f"{c}x {items.get(iid, iid)} ({iid})")
            floor_rows.append(
                {
                    "entry_index": entry,
                    "entry_rank": ENTRY_NAMES.get(entry, str(entry)),
                    "layer": layer,
                    "stage_id": stage_id,
                    "monster_level": lv,
                    "max_round": max_r,
                    "combat_rating_thresholds": json.dumps(cr),
                    "rewards_summary": "; ".join(rewards),
                }
            )

        write_and_load(
            conn,
            DATA_DIR / "fantasia_floors.csv",
            "decoded_fantasia_floors",
            [
                "entry_index",
                "entry_rank",
                "layer",
                "stage_id",
                "monster_level",
                "max_round",
                "combat_rating_thresholds",
                "rewards_summary",
            ],
            floor_rows,
        )

        scale_rows = [
            {
                "rank": rk,
                "damage_scale_raw": ds,
                "damage_scale_pct": ds / 100.0,
            }
            for rk, ds in conn.execute(
                "SELECT Rank, DamageScale FROM TbDemonBattlefieldFightRankOffsetDamageInfo"
            ).fetchall()
        ]
        write_and_load(
            conn,
            DATA_DIR / "fantasia_rank_scale.csv",
            "decoded_fantasia_rank_scale",
            ["rank", "damage_scale_raw", "damage_scale_pct"],
            scale_rows,
        )

        # Also export sim_port/data/fantasia_stages.json for battle_cli / Rust tools
        sim_stages = []
        for entry, layer, cr_raw, stage_id, lv, max_r, wm_raw in conn.execute(
            "SELECT d.EntryIndex, d.Layer, d.CombatRating, d.Id, s.Level, s.MaxRound, s.WaveMonsterIds "
            "FROM TbStagePartInfoDemonBattlefield d "
            "LEFT JOIN TbStageInfo s ON d.Id = s.Id "
            "ORDER BY d.EntryIndex, d.Layer"
        ).fetchall():
            waves = json.loads(wm_raw or "[]")
            sim_stages.append(
                {
                    "id": stage_id,
                    "entry_index": entry,
                    "entry_rank": ENTRY_NAMES.get(entry, str(entry)),
                    "layer": layer,
                    "level": lv,
                    "max_round": max_r,
                    "waves": waves,
                    "combat_rating": json.loads(cr_raw or "[]"),
                }
            )
        sim_out = ROOT / "sim_port" / "data" / "fantasia_stages.json"
        sim_out.write_text(json.dumps(sim_stages, separators=(",", ":")), encoding="utf-8")
        print(f"Wrote {sim_out.relative_to(ROOT)} ({len(sim_stages)} stages)")
        conn.commit()

    print(f"Exported & loaded decoded_fantasia_floors ({len(floor_rows)} rows)")
    print(f"Exported & loaded decoded_fantasia_rank_scale ({len(scale_rows)} rows)")


if __name__ == "__main__":
    main()
