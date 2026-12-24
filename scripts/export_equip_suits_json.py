"""Export all 64 Equipment Suits (2pc numeric stats & 4pc effects) to sim_port/data/equip_suits.json and data/sxs.db.

Reads:
  - data/equip_suits.csv
  - data/sxs.db (TbEquipAttributesPropsInfo, TbEquipAttributesPassiveSkillInfo)
Writes:
  - sim_port/data/equip_suits.json
  - decoded_equip_suits in data/sxs.db
"""

from __future__ import annotations

import csv
import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "sxs.db"
SUITS_CSV = ROOT / "data" / "equip_suits.csv"
OUT_JSON = ROOT / "sim_port" / "data" / "equip_suits.json"


def main() -> None:
    with sqlite3.connect(DB_PATH) as conn:
        props_map = {
            rid: json.loads(p or "[]")
            for rid, p in conn.execute("SELECT Id, Props FROM TbEquipAttributesPropsInfo").fetchall()
        }
        pass_map = dict(
            conn.execute("SELECT Id, SkillId FROM TbEquipAttributesPassiveSkillInfo").fetchall()
        )

        suits = []
        with SUITS_CSV.open(encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                a2 = int(r["Attr2_Id"])
                a4 = int(r["Attr4_Id"])
                p2_list = props_map.get(a2, [])
                p2_scaled = {}
                for d in p2_list:
                    for k, v in d.items():
                        p2_scaled[k] = p2_scaled.get(k, 0.0) + v / 10000.0
                p4_list = props_map.get(a4, [])
                p4_scaled = {}
                for d in p4_list:
                    for k, v in d.items():
                        p4_scaled[k] = p4_scaled.get(k, 0.0) + v / 10000.0
                suits.append(
                    {
                        "suit_id": int(r["SuitId"]),
                        "name": r["SuitName_en"],
                        "ranks": r["Ranks"],
                        "attr2_id": a2,
                        "type2": r["Type2"],
                        "bonus2_desc": r["Bonus2"],
                        "stats2": p2_scaled,
                        "attr4_id": a4,
                        "type4": r["Type4"],
                        "bonus4_desc": r["Bonus4"],
                        "stats4": p4_scaled,
                        "passive4_skill_id": pass_map.get(a4, 0),
                    }
                )

        OUT_JSON.write_text(json.dumps(suits, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

        conn.execute("DROP TABLE IF EXISTS decoded_equip_suits")
        conn.execute(
            "CREATE TABLE decoded_equip_suits ("
            "suit_id INT PRIMARY KEY, name TEXT, ranks TEXT, "
            "attr2_id INT, stats2 TEXT, attr4_id INT, type4 TEXT, "
            "stats4 TEXT, passive4_skill_id INT, bonus2_desc TEXT, bonus4_desc TEXT)"
        )
        conn.executemany(
            "INSERT INTO decoded_equip_suits VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            [
                (
                    s["suit_id"],
                    s["name"],
                    s["ranks"],
                    s["attr2_id"],
                    json.dumps(s["stats2"]),
                    s["attr4_id"],
                    s["type4"],
                    json.dumps(s["stats4"]),
                    s["passive4_skill_id"],
                    s["bonus2_desc"],
                    s["bonus4_desc"],
                )
                for s in suits
            ],
        )
        conn.commit()

    print(f"Wrote {OUT_JSON.relative_to(ROOT)} & loaded decoded_equip_suits ({len(suits)} rows)")


if __name__ == "__main__":
    main()
