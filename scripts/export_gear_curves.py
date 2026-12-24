"""Export gear base/secondary/offhand/enhancement/quality curves, resonance levels, and upgrade costs.

Outputs:
  - sim_port/data/gear_curves.json
  - data/gear_resonance.csv -> decoded_gear_resonance in data/sxs.db
"""
import csv
import json
import os
import sqlite3

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT, "data", "sxs.db")
LEVEL_PROPS_CSV = os.path.join(ROOT, "data", "level_props.csv")
OUT_JSON = os.path.join(ROOT, "sim_port", "data", "gear_curves.json")
OUT_RES_CSV = os.path.join(ROOT, "data", "gear_resonance.csv")

WANT_CURVES = (
    set(range(1000, 1017))
    | set(range(1050, 1067))
    | set(range(1500, 1517))
    | {1200}
    | set(range(1211, 1217))
)

WANT_PROPS = {
    "Attack",
    "Defence",
    "MaxHp",
    "Speed",
    "ElementMaster",
    "ElementResistance",
    "KongFuMaster",
    "KongFuResistance",
    "EffectRate",
    "EffectDodge",
    "BaseEquipMainProp",
    "EquipMainPropPercent",
    "BaseEquipSecondProp",
}


def main():
    curves = {}
    with open(LEVEL_PROPS_CSV, "r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            cid = int(row["class_id"])
            if cid not in WANT_CURVES:
                continue
            prop = row["prop"]
            if cid >= 1200 and cid <= 1216:
                pass
            elif prop not in WANT_PROPS:
                continue
            lv = str(int(row["level"]))
            val = float(row["value_raw"])
            curves.setdefault(str(cid), {}).setdefault(lv, {})[prop] = val

    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()

    res_rows = []
    for lv, ec, el, eff in cur.execute(
        "SELECT Level, EquipCount, EquipLevel, Effect FROM TbEquipResonanceInfo ORDER BY Level"
    ):
        ef = json.loads(eff)
        prop_name, prop_val = next(iter(ef.items()))
        res_rows.append({
            "level": lv,
            "equip_count": ec,
            "equip_level": el,
            "prop": prop_name,
            "value": prop_val,
        })

    costs = {}
    for ulv, items_json in cur.execute("SELECT UpgradeLevel, Items FROM TbEquipUpgradeMatInfo ORDER BY UpgradeLevel"):
        costs[str(ulv)] = json.loads(items_json)

    with open(OUT_RES_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["level", "equip_count", "equip_level", "prop", "value"])
        w.writeheader()
        w.writerows(res_rows)

    cur.execute("DROP TABLE IF EXISTS decoded_gear_resonance")
    cur.execute("""
        CREATE TABLE decoded_gear_resonance (
            level INTEGER PRIMARY KEY,
            equip_count INTEGER NOT NULL,
            equip_level INTEGER NOT NULL,
            prop TEXT NOT NULL,
            value INTEGER NOT NULL
        )
    """)
    cur.executemany(
        "INSERT INTO decoded_gear_resonance (level, equip_count, equip_level, prop, value) VALUES (?, ?, ?, ?, ?)",
        [[r["level"], r["equip_count"], r["equip_level"], r["prop"], r["value"]] for r in res_rows],
    )
    con.commit()
    con.close()

    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump({
            "curves": curves,
            "quality_mult": {
                "White": 0,
                "Blue": 1000,
                "Purple": 2500,
                "Orange": 4200,
                "Mythic": 6200,
                "Divine": 8000,
                "Divine90": 9000,
            },
            "resonance": res_rows,
            "upgrade_costs": costs,
        }, f, separators=(",", ":"))

    print(f"Exported {len(curves)} gear curves, {len(res_rows)} resonance levels, {len(costs)} upgrade costs")


if __name__ == "__main__":
    main()
