"""Export simulated per-region, per-scenario class-kit tier list (192 rows) to CSV, SQLite, and Markdown."""
import csv
import json
import os
import sqlite3

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT, "data", "sxs.db")
SIMS_JSON = os.path.join(ROOT, "sim_port", "data", "class_kit_sims.json")
OUT_CSV = os.path.join(ROOT, "data", "class_region_tiers.csv")
OUT_MD = os.path.join(ROOT, "notes", "class_tier_list.md")

COLS = [
    "region_id", "island_name", "map_id", "subrank", "level", "scenario", "scenario_label",
    "kit_key", "class_line", "class_name", "tier", "dps", "pct_vs_avg",
    "dealt", "time_s", "skills_desc", "suit_rec",
    "skill_cap", "equip_cap", "pet_cap", "relic_cap", "gem_limit",
    "target_crit_pct", "gear_crit_needed_pct", "target_block_pct",
    "gear_block_needed_pct", "target_block_pierce_pct", "spd_12t", "spd_16t",
    "stat_priority",
]


def main():
    rows = json.load(open(SIMS_JSON, encoding="utf-8"))
    with open(OUT_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        w.writerows(rows)

    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute("DROP TABLE IF EXISTS decoded_class_region_tiers")
    cur.execute("""
        CREATE TABLE decoded_class_region_tiers (
            region_id INTEGER NOT NULL,
            island_name TEXT NOT NULL,
            map_id INTEGER NOT NULL,
            subrank TEXT NOT NULL,
            level INTEGER NOT NULL,
            scenario TEXT NOT NULL,
            scenario_label TEXT NOT NULL,
            kit_key TEXT NOT NULL,
            class_line TEXT NOT NULL,
            class_name TEXT NOT NULL,
            tier TEXT NOT NULL,
            dps INTEGER NOT NULL,
            pct_vs_avg REAL NOT NULL,
            dealt INTEGER NOT NULL,
            time_s REAL NOT NULL,
            skills_desc TEXT NOT NULL,
            suit_rec TEXT NOT NULL,
            skill_cap INTEGER NOT NULL,
            equip_cap INTEGER NOT NULL,
            pet_cap INTEGER NOT NULL,
            relic_cap INTEGER NOT NULL,
            gem_limit INTEGER NOT NULL,
            target_crit_pct REAL NOT NULL,
            gear_crit_needed_pct REAL NOT NULL,
            target_block_pct REAL NOT NULL,
            gear_block_needed_pct REAL NOT NULL,
            target_block_pierce_pct REAL NOT NULL,
            spd_12t REAL NOT NULL,
            spd_16t REAL NOT NULL,
            stat_priority TEXT NOT NULL,
            PRIMARY KEY (region_id, scenario, kit_key)
        )
    """)
    cur.executemany(
        f"INSERT INTO decoded_class_region_tiers ({', '.join(COLS)}) VALUES ({', '.join('?' for _ in COLS)})",
        [[r[c] for c in COLS] for r in rows],
    )
    con.commit()
    con.close()

    md = [
        "# Class & Kit Tier List per Region (Simulated via `engine_rules.mjs`)",
        "",
        "Simulates `6` class kits (`Sorcerer`, `Duelist`, `Knight`, `Sage_Healer`, `Sage_Shadow`, `Sage_Mixed`) across `8` regions and `4` scenarios (`Packs`, `Bosses`, `Events_DPS`, `PvP_Arena`).",
        "Visual infographic: [class_tier_app.html](file:///C:/Github/SXS/notes/class_tier_app.html) | Data: [class_region_tiers.csv](file:///C:/Github/SXS/data/class_region_tiers.csv) (`decoded_class_region_tiers`, `192` rows).",
        "",
        "## Region-by-Region Leaders (S Tier by Scenario)",
        "",
        "| Island | Sub-rank (Lv) | Map Clear (Packs + Elites) | Bosses (1v1) | Events / Daily Bosses | PvP (Arena) | Caps (Skill / Equip / Pet / Relic / Gem) |",
        "|---|---|---|---|---|---|---|",
    ]
    for isl in range(8):
        sub = [r for r in rows if r["region_id"] == isl]
        r0 = sub[0]
        def top(sc):
            x = [r for r in sub if r["scenario"] == sc][0]
            return f"**{x['kit_key']}** ({x['pct_vs_avg']:+.1f}%)"
        md.append("| %d %s | %s (Lv %d) | %s | %s | %s | %s | %d (=Lv) / %d (rank cap) / %d / %d / %d |" % (
            isl + 1, r0["island_name"], r0["subrank"], r0["level"],
            top("Packs"), top("Bosses"), top("Events_DPS"), top("PvP_Arena"),
            r0["skill_cap"], r0["equip_cap"], r0["pet_cap"], r0["relic_cap"], r0["gem_limit"],
        ))
    with open(OUT_MD, "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print(f"Exported {len(rows)} rows to {OUT_CSV}, {OUT_MD}, and decoded_class_region_tiers")


if __name__ == "__main__":
    main()
