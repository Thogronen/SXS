"""Export per-region companion (partner) and pet stats + scenario tiers across islands 0..7.

Outputs:
  - sim_port/data/region_pets_companions.json
  - data/region_pets_companions.csv -> decoded_region_pets_companions in data/sxs.db
"""
import csv
import json
import os
import sqlite3
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import battle_sim as b
import companions

REG_CHAR_JSON = os.path.join(ROOT, "data", "region_characters.json")
PETS_JSON = os.path.join(ROOT, "sim_port", "data", "pets.json")
PET_SCEN_CSV = os.path.join(ROOT, "data", "pet_scenarios.csv")
DB_PATH = os.path.join(ROOT, "data", "sxs.db")
OUT_CSV = os.path.join(ROOT, "data", "region_pets_companions.csv")
OUT_JSON = os.path.join(ROOT, "sim_port", "data", "region_pets_companions.json")

COLS = [
    "region_id",
    "map_id",
    "subrank",
    "level",
    "kind",
    "name",
    "attack",
    "defence",
    "max_hp",
    "speed",
    "bosses_tier",
    "packs_tier",
    "pvp_tier",
]


def main():
    rc = json.load(open(REG_CHAR_JSON, encoding="utf-8"))["islands"]
    pets_data = json.load(open(PETS_JSON, encoding="utf-8"))
    pet_meta = pets_data.get("pets", {})
    pet_lprop = pets_data.get("pet_level_prop", {})

    # Best Sorcerer/general tiers from pet_scenarios.csv
    pet_tiers = {}
    with open(PET_SCEN_CSV, "r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["Class"] == "Sorcerer":
                pet_tiers.setdefault(row["Pet"], {})[row["Scenario"]] = row["Tier"]

    rows = []
    for isl_str, info in sorted(rc.items(), key=lambda kv: int(kv[0])):
        isl = int(isl_str)
        mp = info["map"]
        sr = info["subrank"]
        lv = int(info["level"])

        # Companions (partners) at region level
        comp = companions.Companions(b, dict(companions.none_config(), partner_level=lv))
        for pname in companions.PARTNER_IDS:
            try:
                st, _ = comp.partner_base(pname)
            except Exception:
                st = {}
            rows.append({
                "region_id": isl,
                "map_id": int(mp),
                "subrank": sr,
                "level": lv,
                "kind": "companion",
                "name": pname,
                "attack": round(st.get("Attack", 0)),
                "defence": round(st.get("Defence", 0)),
                "max_hp": round(st.get("MaxHp", 0)),
                "speed": round(st.get("Speed", 0)),
                "bosses_tier": "",
                "packs_tier": "",
                "pvp_tier": "",
            })

        # Pets at region level (capped at max available curve level)
        for pet_name, meta in sorted(pet_meta.items()):
            pid = str(meta["id"])
            cid = int(pet_lprop.get(pid, {}).get("1", 0))
            avail = [k[1] for k in b.CURVES if k[0] == cid and k[1] <= lv]
            plv = max(avail) if avail else 1
            st = b.CURVES.get((cid, plv), {})
            tiers = pet_tiers.get(pet_name, {})
            rows.append({
                "region_id": isl,
                "map_id": int(mp),
                "subrank": sr,
                "level": lv,
                "kind": "pet",
                "name": pet_name,
                "attack": round(st.get("Attack", 0)),
                "defence": round(st.get("Defence", 0)),
                "max_hp": round(st.get("MaxHp", 0)),
                "speed": round(st.get("Speed", 0)),
                "bosses_tier": tiers.get("Bosses", ""),
                "packs_tier": tiers.get("Packs", ""),
                "pvp_tier": tiers.get("PvP_Arena", ""),
            })

    with open(OUT_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        w.writerows(rows)

    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(rows, f, indent=2)

    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute("DROP TABLE IF EXISTS decoded_region_pets_companions")
    cur.execute("""
        CREATE TABLE decoded_region_pets_companions (
            region_id INTEGER NOT NULL,
            map_id INTEGER NOT NULL,
            subrank TEXT NOT NULL,
            level INTEGER NOT NULL,
            kind TEXT NOT NULL,
            name TEXT NOT NULL,
            attack INTEGER NOT NULL,
            defence INTEGER NOT NULL,
            max_hp INTEGER NOT NULL,
            speed INTEGER NOT NULL,
            bosses_tier TEXT,
            packs_tier TEXT,
            pvp_tier TEXT,
            PRIMARY KEY (region_id, kind, name)
        )
    """)
    cur.executemany(
        f"INSERT INTO decoded_region_pets_companions ({', '.join(COLS)}) VALUES ({', '.join('?' for _ in COLS)})",
        [[r[c] for c in COLS] for r in rows],
    )
    con.commit()
    con.close()
    print(f"Exported {len(rows)} region pet/companion rows to {OUT_CSV}, {OUT_JSON}, and decoded_region_pets_companions")


if __name__ == "__main__":
    main()
