"""Export all 21 pets' raw stat curves, formation factors, and pool unlocks to DB/CSV/JSON for the engine.

Outputs:
  - sim_port/data/pet_stats.json
  - data/pet_stats.csv -> decoded_pet_stats in data/sxs.db
"""
import csv
import json
import os
import sqlite3

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT, "data", "sxs.db")
LEVEL_PROPS_CSV = os.path.join(ROOT, "data", "level_props.csv")
OUT_CSV = os.path.join(ROOT, "data", "pet_stats.csv")
OUT_JSON = os.path.join(ROOT, "sim_port", "data", "pet_stats.json")

UNLOCK_POOL = {
    1609: "pool_53103 (week1 / chest 6955)",
    1610: "pool_53103 (week1 / chest 6955)",
    1611: "pool_53104 (later rotation)",
    1614: "pool_53105 (later rotation)",
    1620: "pool_53106 (later rotation)",
}

COLS = [
    "pet_id",
    "name",
    "role",
    "quality",
    "curve_id",
    "ability_id",
    "piece_id",
    "piece_merge_count",
    "unlock_pool",
    "main_slot_factor",
    "sub_slot_factor",
    "idle_factor",
    "hp_lv1",
    "atk_lv1",
    "def_lv1",
    "spd_lv1",
    "hp_lv50",
    "atk_lv50",
    "def_lv50",
    "spd_lv50",
    "hp_lv100",
    "atk_lv100",
    "def_lv100",
    "spd_lv100",
    "hp_lv150",
    "atk_lv150",
    "def_lv150",
    "spd_lv150",
]


def load_pet_curves():
    curves = {}
    with open(LEVEL_PROPS_CSV, "r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            cid = int(row["class_id"])
            if cid not in (5080, 5081, 5082):
                continue
            lv = int(row["level"])
            if lv not in (1, 50, 100, 150):
                continue
            if row["prop"] in ("MaxHp", "Attack", "Defence", "Speed"):
                curves.setdefault((cid, lv), {})[row["prop"]] = int(float(row["value_raw"]))
    return curves


def main():
    curves = load_pet_curves()
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()

    rows = []
    for pid, nm, role, qual, lpid, aid, piece_id, merge_cnt in cur.execute("""
        SELECT p.ClassId, COALESCE(i.Name_en, ''), p.Type, COALESCE(i.Quality, ''),
               p.LevelPropId, p.AbilityId, p.PetPieceId, p.PieceMergeCount
        FROM TbPetInfo p
        LEFT JOIN TbItemInfo i ON i.ClassId = p.ClassId
        ORDER BY p.ClassId
    """):
        cid = int(json.loads(lpid).get("0", 5080))
        r = {
            "pet_id": pid,
            "name": nm,
            "role": role,
            "quality": qual,
            "curve_id": cid,
            "ability_id": aid,
            "piece_id": piece_id,
            "piece_merge_count": merge_cnt,
            "unlock_pool": UNLOCK_POOL.get(pid, "standard"),
            "main_slot_factor": 1.0,
            "sub_slot_factor": 0.5,
            "idle_factor": 0.2,
        }
        for lv in (1, 50, 100, 150):
            c = curves.get((cid, lv), {})
            r[f"hp_lv{lv}"] = c.get("MaxHp", 0)
            r[f"atk_lv{lv}"] = c.get("Attack", 0)
            r[f"def_lv{lv}"] = c.get("Defence", 0)
            r[f"spd_lv{lv}"] = c.get("Speed", 0)
        rows.append(r)

    with open(OUT_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        w.writerows(rows)

    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(rows, f, indent=2)

    cur.execute("DROP TABLE IF EXISTS decoded_pet_stats")
    cur.execute("""
        CREATE TABLE decoded_pet_stats (
            pet_id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            role TEXT NOT NULL,
            quality TEXT NOT NULL,
            curve_id INTEGER NOT NULL,
            ability_id INTEGER NOT NULL,
            piece_id INTEGER NOT NULL,
            piece_merge_count INTEGER NOT NULL,
            unlock_pool TEXT NOT NULL,
            main_slot_factor REAL NOT NULL,
            sub_slot_factor REAL NOT NULL,
            idle_factor REAL NOT NULL,
            hp_lv1 INTEGER NOT NULL,
            atk_lv1 INTEGER NOT NULL,
            def_lv1 INTEGER NOT NULL,
            spd_lv1 INTEGER NOT NULL,
            hp_lv50 INTEGER NOT NULL,
            atk_lv50 INTEGER NOT NULL,
            def_lv50 INTEGER NOT NULL,
            spd_lv50 INTEGER NOT NULL,
            hp_lv100 INTEGER NOT NULL,
            atk_lv100 INTEGER NOT NULL,
            def_lv100 INTEGER NOT NULL,
            spd_lv100 INTEGER NOT NULL,
            hp_lv150 INTEGER NOT NULL,
            atk_lv150 INTEGER NOT NULL,
            def_lv150 INTEGER NOT NULL,
            spd_lv150 INTEGER NOT NULL
        )
    """)
    cur.executemany(
        f"INSERT INTO decoded_pet_stats ({', '.join(COLS)}) VALUES ({', '.join('?' for _ in COLS)})",
        [[r[c] for c in COLS] for r in rows],
    )
    con.commit()
    con.close()
    print(f"Exported {len(rows)} pets to {OUT_CSV}, {OUT_JSON}, and decoded_pet_stats")


if __name__ == "__main__":
    main()
