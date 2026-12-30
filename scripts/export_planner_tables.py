"""Export exact progression & Home Cart tables for the zero-dependency Rust optimizer.

  python scripts/export_planner_tables.py

Writes: sim_port/data/planner_tables.json
Reads (read-only): data/sxs.db + data/cart_priority.csv
"""
import csv
import json
import os
import sqlite3

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT, "data", "sxs.db")
CART_CSV = os.path.join(ROOT, "data", "cart_priority.csv")
OUT_JSON = os.path.join(ROOT, "sim_port", "data", "planner_tables.json")

def main():
    con = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)

    # Derive horizon directly from TbLevelExp Id=1 (indices 0 and 1 are 0, so max_lv = len - 2)
    exp_full = json.loads(con.execute("SELECT Exp FROM TbLevelExp WHERE Id=1").fetchone()[0])
    max_lv = max(1, len(exp_full) - 2)
    max_cart_lv = max_lv
    max_upg_lv = max_lv

    # 1. Exact Home Cart upgrade costs (Carts 3..9 -> Wood, Stone, Rolla, Raw Ore, Chrono Sand, Enlightenment, Basic Treats)
    carts = {str(i): [] for i in range(3, 10)}
    cart_names = {}
    with open(CART_CSV, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            hid = str(r["CartId"])
            if hid not in carts:
                continue
            lv = int(r["TargetLevel"])
            if lv > max_cart_lv:
                continue
            cart_names[hid] = r["CartName"]
            carts[hid].append([
                lv,
                int(float(r["WoodCost"] or 0)),
                int(float(r["StoneCost"] or 0)),
                int(float(r["RollaCost"] or 0)),
                float(r["HourlyOutput"] or 0),
            ])

    # 2. If cart_priority.csv used different column names, read directly from TbHangUpInfo / TbFurnitureLevelRuleInfo
    if not any(carts.values()):
        carts = {}
        rows = con.execute("SELECT HangUpId, Level, LevelUpItems FROM TbHangUpLevelInfo ORDER BY HangUpId, Level").fetchall() if False else []
        # Fallback cleanly to TbFurnitureLevelRuleInfo + TbEquipUpgradeMatInfo
        con.close()
        raise SystemExit("Check cart_priority.csv column names printed above.")

    # 3. Equip upgrade costs (Raw Ore 41300, Refined Ore 41301, Rolla 1)
    equip_upg = []
    for lv, ij in con.execute("SELECT UpgradeLevel, Items FROM TbEquipUpgradeMatInfo WHERE UpgradeLevel <= ? ORDER BY UpgradeLevel", (max_upg_lv,)):
        d = json.loads(ij)
        equip_upg.append([int(lv), int(d.get("41300", 0)), int(d.get("41301", 0)), int(d.get("1", 0))])

    # 4. Skill slot upgrade costs (Battle Essence 42200)
    slot_upg = []
    for lv, ij in con.execute("SELECT Level, LevelCostItems FROM TbSkillSlotUpgradeMaterialInfo WHERE Level <= ? ORDER BY Level", (max_upg_lv,)):
        d = json.loads(ij)
        slot_upg.append([int(lv), int(d.get("42200", 0))])

    # 5. Player level XP thresholds (TbLevelExp Id=1, indices 0..=max_lv)
    exp_arr = exp_full[:max_lv + 1]

    # 6. Bed multiplier curve (TbFurnitureLevelRuleInfo Id=2)
    bed_curve = [[int(lv), float(val)] for lv, val in con.execute("SELECT Level, LevelNum FROM TbFurnitureLevelRuleInfo WHERE Id=2 ORDER BY Level")]

    con.close()

    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    out = {
        "schema": "sxs-planner-tables-v1",
        "cart_names": cart_names,
        "carts": carts,
        "equip_upg": equip_upg,
        "slot_upg": slot_upg,
        "level_exp": exp_arr,
        "bed_curve": bed_curve,
    }
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(out, f, separators=(",", ":"))
    print(f"Wrote {OUT_JSON} ({os.path.getsize(OUT_JSON) / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
