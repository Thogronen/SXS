"""Bake decoded_monster_passives (746 rows) into scenario JSONs under sim_port/data/.

Multiplies monster kind.stats elemental/mitigation fields by (PropFactor / 10000.0)
for any monster kind whose name matches decoded_monster_passives in data/sxs.db.
"""
import glob
import json
import os
import sqlite3

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT, "data", "sxs.db")
SIM_DATA = os.path.join(ROOT, "sim_port", "data")

PROPS = [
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


def load_passives():
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    by_name = {}
    for row in cur.execute(f"SELECT monster_name, {', '.join(PROPS)} FROM decoded_monster_passives WHERE group_id = 0"):
        nm = row[0]
        factors = {p: int(row[i + 1]) / 10000.0 for i, p in enumerate(PROPS) if int(row[i + 1]) != 10000}
        if factors:
            by_name[nm] = factors
    con.close()
    return by_name


def main():
    by_name = load_passives()
    targets = [
        os.path.join(SIM_DATA, "sxs_sim.json"),
        os.path.join(SIM_DATA, "sxs_sim_scen_extended.json"),
    ] + sorted(glob.glob(os.path.join(SIM_DATA, "sim_region_*.json")))

    files_updated = 0
    kinds_updated = 0
    for path in targets:
        if not os.path.exists(path):
            continue
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        changed = False
        for st in data.get("stages", {}).values():
            for k in st.get("kinds", []):
                fac = by_name.get(k.get("name"))
                if not fac:
                    continue
                stats = k.get("stats", {})
                if k.get("_passives_baked"):
                    continue
                for p, mult in fac.items():
                    if p in stats:
                        stats[p] = stats[p] * mult
                    else:
                        stats[p] = mult - 1.0 if "Percent" in p or "Scale" in p else mult
                k["_passives_baked"] = True
                kinds_updated += 1
                changed = True
        if changed:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, separators=(",", ":"))
            files_updated += 1

    print(f"Loaded {len(by_name)} non-default monster passive profiles; updated {kinds_updated} kinds across {files_updated}/{len(targets)} scenario files.")


if __name__ == "__main__":
    main()
