"""Export battle engine gap & to-do list to data/battle_engine_todos.csv and data/sxs.db."""

from __future__ import annotations

import csv
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "sxs.db"
OUT_CSV = ROOT / "data" / "battle_engine_todos.csv"

ROWS = [
    {"kind": "data_solvable", "priority": 1, "task": "Monster element passives", "status": "open", "source": "TbMonsterInfo, TbSkillInfo, TbEntityProp, all_monster_groups.json"},
    {"kind": "data_solvable", "priority": 2, "task": "Grid summon simulation (66 skills)", "status": "done", "source": "sim_port/rules/engine_rules.mjs"},
    {"kind": "data_solvable", "priority": 3, "task": "Fantasia Ascent floors & rank offset scale", "status": "done", "source": "decoded_fantasia_floors, decoded_fantasia_rank_scale, sim_port/rust"},
    {"kind": "data_solvable", "priority": 4, "task": "Status-driven DRs & trigger heals", "status": "open", "source": "TbStatusEffectInfo, TbEntityProp"},
    {"kind": "data_solvable", "priority": 5, "task": "Equipment suits (64 sets) & 5 missing pets", "status": "tables_ready", "source": "data/equip_suits.csv, scripts/pet_scenarios.py"},
    {"kind": "ingame_verify", "priority": 1, "task": "Battle Test & 1 hard fight hit calibration", "status": "needs_user", "source": "NEEDS_INGAME_DATA.md"},
    {"kind": "ingame_verify", "priority": 2, "task": "Monster skill pick order & resilience drain", "status": "needs_user", "source": "NEEDS_INGAME_DATA.md"},
    {"kind": "ingame_verify", "priority": 3, "task": "Counter reactions & HpLimit 1-HP survives", "status": "needs_user", "source": "NEEDS_INGAME_DATA.md"},
    {"kind": "ingame_verify", "priority": 4, "task": "Unstable Aura value (0.45 vs 0.40)", "status": "needs_user", "source": "decipher_status.md"},
]


def main() -> None:
    fieldnames = ["kind", "priority", "task", "status", "source"]
    with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(ROWS)

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("DROP TABLE IF EXISTS decoded_battle_engine_todos")
        conn.execute(
            "CREATE TABLE decoded_battle_engine_todos "
            "(kind TEXT, priority INT, task TEXT, status TEXT, source TEXT)"
        )
        conn.executemany(
            "INSERT INTO decoded_battle_engine_todos VALUES (?,?,?,?,?)",
            [[r[c] for c in fieldnames] for r in ROWS],
        )
        conn.commit()
    print(f"Exported & loaded decoded_battle_engine_todos ({len(ROWS)} rows)")


if __name__ == "__main__":
    main()
