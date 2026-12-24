"""Export all 63 4-piece equipment set skills (17xxx) with sprite IDs (RawIcon) and entity props to data/equip_suit_skills.csv and decoded_equip_suit_skills in data/sxs.db."""
import csv
import json
import os
import sqlite3
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "sim_port", "rules"))
import graph as g

DB_PATH = os.path.join(ROOT, "data", "sxs.db")
SUITS_JSON = os.path.join(ROOT, "sim_port", "data", "equip_suits.json")
OUT_CSV = os.path.join(ROOT, "data", "equip_suit_skills.csv")

COLS = [
    "suit_id",
    "suit_name",
    "ranks",
    "passive4_skill_id",
    "skill_name",
    "raw_icon",
    "ec_entity_id",
    "passive_rank_prop_id",
    "passive_status_ids",
    "entity_prop_factors",
    "child_entity_ids",
    "child_prop_factors",
    "components",
    "bonus4_desc",
]


def main():
    with open(SUITS_JSON, "r", encoding="utf-8") as f:
        suits = json.load(f)

    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()

    skill_map = {}
    for cid, eid, rpid, pf, psl in cur.execute(
        "SELECT ClassId, EcEntityId, PassiveRankPropId, PassivePropFactors, PassiveStatusIdList FROM TbSkillInfo"
    ):
        skill_map[cid] = (eid, rpid, pf, psl)

    item_map = {}
    for cid, icon, nm in cur.execute("SELECT ClassId, RawIcon, Name_en FROM TbItemInfo"):
        item_map[cid] = (icon or "", nm or "")

    eprop_map = {}
    for eid, pf in cur.execute("SELECT EntityId, PropFactors FROM TbEntityProp"):
        eprop_map[eid] = pf or ""

    rows = []
    for s in suits:
        pid = s.get("passive4_skill_id")
        if not pid:
            continue
        eid, rpid, _, psl = skill_map.get(pid, (0, 0, "{}", "[]"))
        icon, nm = item_map.get(pid, ("", ""))
        epf = eprop_map.get(eid, "")
        hop1 = set(g.refs(eid)) if eid else set()
        hop2 = set()
        for r in hop1:
            hop2.update(g.refs(r))
        all_refs = sorted((hop1 | hop2) - {eid})
        cprops = {str(r): json.loads(eprop_map[r]) for r in all_refs if r in eprop_map and eprop_map[r] not in ("", "{}")}
        comps = [c for c in g.comps(eid) if c not in ("ActionComponent", "FightStatusComponent", "FightGameplayTagComponent", "StatusEndComponent", "StatusAutoRemoveComponent", "StatusStackCountComponent")] if eid else []
        rows.append({
            "suit_id": s["suit_id"],
            "suit_name": s["name"],
            "ranks": s.get("ranks", ""),
            "passive4_skill_id": pid,
            "skill_name": nm,
            "raw_icon": icon,
            "ec_entity_id": eid,
            "passive_rank_prop_id": rpid,
            "passive_status_ids": psl,
            "entity_prop_factors": epf,
            "child_entity_ids": json.dumps(all_refs),
            "child_prop_factors": json.dumps(cprops, ensure_ascii=False) if cprops else "",
            "components": ",".join(comps),
            "bonus4_desc": s.get("bonus4_desc", ""),
        })

    with open(OUT_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        w.writerows(rows)

    cur.execute("DROP TABLE IF EXISTS decoded_equip_suit_skills")
    cur.execute("""
        CREATE TABLE decoded_equip_suit_skills (
            suit_id INTEGER PRIMARY KEY,
            suit_name TEXT NOT NULL,
            ranks TEXT,
            passive4_skill_id INTEGER NOT NULL,
            skill_name TEXT,
            raw_icon TEXT,
            ec_entity_id INTEGER,
            passive_rank_prop_id INTEGER,
            passive_status_ids TEXT,
            entity_prop_factors TEXT,
            child_entity_ids TEXT,
            child_prop_factors TEXT,
            components TEXT,
            bonus4_desc TEXT
        )
    """)
    cur.executemany(
        f"INSERT INTO decoded_equip_suit_skills ({', '.join(COLS)}) VALUES ({', '.join('?' for _ in COLS)})",
        [[r[c] for c in COLS] for r in rows],
    )
    con.commit()
    con.close()
    with_icon = sum(1 for r in rows if r["raw_icon"])
    print(f"Exported {len(rows)} 4pc suit skills ({with_icon} with RawIcon) to {OUT_CSV} and decoded_equip_suit_skills")


if __name__ == "__main__":
    main()
