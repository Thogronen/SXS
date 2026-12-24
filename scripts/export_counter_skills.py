"""Export decoded counter-reaction skills (10083, 10136, 10160) from rules_all.json to data/counter_skills.csv and decoded_counter_skills in data/sxs.db."""
import csv
import json
import os
import sqlite3

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RULES_PATH = os.path.join(ROOT, "sim_port", "rules", "out", "rules_all.json")
CSV_PATH = os.path.join(ROOT, "data", "counter_skills.csv")
DB_PATH = os.path.join(ROOT, "data", "sxs.db")

COLUMNS = [
    "skill_id",
    "name",
    "element",
    "status_id",
    "counter_entity",
    "factor",
    "fixed",
    "rank_curve",
    "by_def",
    "chance",
    "charges",
    "turns",
    "source",
    "ref",
]


def main():
    with open(RULES_PATH, "r", encoding="utf-8") as f:
        rules = json.load(f)

    rows = []
    for sid_str, sk in sorted(rules.get("skills", {}).items(), key=lambda kv: int(kv[0])):
        cnt = sk.get("counter")
        if not cnt or not isinstance(cnt.get("v"), dict):
            continue
        v = cnt["v"]
        ref = cnt.get("ref", "")
        status_id = None
        if "from status " in ref:
            try:
                status_id = int(ref.split("from status ")[1].split()[0].rstrip(")"))
            except ValueError:
                status_id = None
        name_val = sk.get("name", "")
        if isinstance(name_val, dict):
            name_val = name_val.get("v", "")
        elem_val = sk.get("element", "")
        if isinstance(elem_val, dict):
            elem_val = elem_val.get("v", "")
        rows.append({
            "skill_id": int(sid_str),
            "name": name_val,
            "element": elem_val,
            "status_id": status_id,
            "counter_entity": v.get("entity"),
            "factor": v.get("factor"),
            "fixed": v.get("fixed"),
            "rank_curve": v.get("rank_curve"),
            "by_def": int(bool(v.get("by_def"))),
            "chance": v.get("chance"),
            "charges": v.get("charges"),
            "turns": v.get("turns"),
            "source": cnt.get("src", ""),
            "ref": ref,
        })

    os.makedirs(os.path.dirname(CSV_PATH), exist_ok=True)
    with open(CSV_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)

    con = sqlite3.connect(DB_PATH)
    try:
        cur = con.cursor()
        cur.execute("DROP TABLE IF EXISTS decoded_counter_skills")
        cur.execute("""
            CREATE TABLE decoded_counter_skills (
                skill_id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                element TEXT NOT NULL,
                status_id INTEGER,
                counter_entity INTEGER NOT NULL,
                factor REAL NOT NULL,
                fixed REAL NOT NULL,
                rank_curve INTEGER NOT NULL,
                by_def INTEGER NOT NULL,
                chance REAL NOT NULL,
                charges INTEGER NOT NULL,
                turns INTEGER NOT NULL,
                source TEXT,
                ref TEXT
            )
        """)
        cur.executemany(
            f"INSERT INTO decoded_counter_skills ({', '.join(COLUMNS)}) VALUES ({', '.join('?' for _ in COLUMNS)})",
            [[r[c] for c in COLUMNS] for r in rows],
        )
        con.commit()
    finally:
        con.close()

    print(f"Exported {len(rows)} counter skills to {CSV_PATH} and decoded_counter_skills")


if __name__ == "__main__":
    main()
