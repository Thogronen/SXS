"""Export monster element/damage passives and status prop factors to CSV & data/sxs.db.

Writes:
  - data/monster_element_passives.csv -> decoded_monster_passives
  - data/status_effects_decoded.csv -> decoded_status_effects
"""

from __future__ import annotations

import csv
import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "sxs.db"
MGROUPS_PATH = ROOT / "sim_port" / "data" / "all_monster_groups.json"
DATA_DIR = ROOT / "data"

PROP_KEYS = [
    "WindDamageReduce",
    "WaterDamageReduce",
    "FireDamageReduce",
    "LightDamageReduce",
    "DarkDamageReduce",
    "ElementResistance",
    "KongFuResistance",
    "DmgReducePercent",
    "PlayerDmgReduceScale",
    "PlayerSkillDmgReduceScale",
    "PetSkillDmgReduceScale",
]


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
    mgroups = json.loads(MGROUPS_PATH.read_text(encoding="utf-8"))

    with sqlite3.connect(DB_PATH) as conn:
        monsters = dict(
            conn.execute("SELECT Id, Memo_en FROM TbMonsterInfo").fetchall()
        )

        # 1. Monster element/damage passives
        m_rows = []
        for key, val in sorted(mgroups.items()):
            mid_str, gid_str = key.split("/", 1)
            mid = int(mid_str)
            pf = json.loads(val["PropCfg"]).get("PropFactors", {})
            non_def = {k: pf[k] for k in PROP_KEYS if pf.get(k, 10000) != 10000}
            if not non_def:
                continue
            row = {
                "monster_key": key,
                "monster_id": mid,
                "group_id": int(gid_str),
                "monster_name": monsters.get(mid, str(mid)),
                "non_default_props": json.dumps(non_def),
            }
            for k in PROP_KEYS:
                row[k] = pf.get(k, 10000)
            m_rows.append(row)

        write_and_load(
            conn,
            DATA_DIR / "monster_element_passives.csv",
            "decoded_monster_passives",
            ["monster_key", "monster_id", "group_id", "monster_name", "non_default_props"] + PROP_KEYS,
            m_rows,
        )

        # 2. Status effects 24000-26999 from TbEntityProp
        s_rows = []
        for eid, glp, rpid, pf_raw in conn.execute(
            "SELECT EntityId, GroupLevelPropId, RankPropId, PropFactors "
            "FROM TbEntityProp WHERE EntityId BETWEEN 24000 AND 26999 "
            "AND PropFactors IS NOT NULL AND PropFactors != '{}' ORDER BY EntityId"
        ).fetchall():
            s_rows.append(
                {
                    "status_entity_id": eid,
                    "group_level_prop_id": glp,
                    "rank_prop_id": rpid,
                    "prop_factors": pf_raw,
                }
            )

        write_and_load(
            conn,
            DATA_DIR / "status_effects_decoded.csv",
            "decoded_status_effects",
            ["status_entity_id", "group_level_prop_id", "rank_prop_id", "prop_factors"],
            s_rows,
        )

        # Update battle_engine_todos status in DB
        conn.execute(
            "UPDATE decoded_battle_engine_todos SET status='tables_ready' "
            "WHERE kind='data_solvable' AND priority IN (1, 4)"
        )
        conn.commit()

    print(f"Exported & loaded decoded_monster_passives ({len(m_rows)} rows)")
    print(f"Exported & loaded decoded_status_effects ({len(s_rows)} rows)")


if __name__ == "__main__":
    main()
