"""Export class promotion gates, badge level costs, and class-change gear awards to CSV & data/sxs.db.

Writes:
  - data/class_promotions.csv -> decoded_class_promotions
  - data/class_change_awards.csv -> decoded_class_change_awards
"""

from __future__ import annotations

import csv
import json
import sqlite3
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "sxs.db"
DATA_DIR = ROOT / "data"

PROFESSION_EN = {
    "None": "None",
    "Zhanshi": "Warrior",
    "Fashi": "Mage",
    "Huwei": "Knight",
    "Doushi": "Duelist",
    "Shushi": "Sorcerer",
    "Xianzhe": "Sage",
    "Dunjiashi": "Paladin",
    "Kuangzhanshi": "Berserker",
    "Modaoshi": "Archmage",
    "Mishushi": "Arcanist",
    "Shouhuzhe": "Guardian",
    "Zhengfuzhe": "Conqueror",
    "Huimiezhe": "Destroyer",
    "Zhangkongzhe": "Dominator",
    "LegendShouhuzhe": "Templar",
    "LegendZhengfuzhe": "Ravager",
    "LegendHuimiezhe": "Magister",
    "LegendZhangkongzhe": "Prophet",
    "Shouhuzhe6": "Justicar",
    "Zhengfuzhe6": "Marauder",
    "Huimiezhe6": "Arcanarch",
    "Zhangkongzhe6": "Hierarch",
    "Shouhuzhe7": "Vindicator",
    "Zhengfuzhe7": "Doomreaver",
    "Huimiezhe7": "Thaumaturge",
    "Zhangkongzhe7": "Demiurge",
    "Shouhuzhe8": "Caelifer",
    "Zhengfuzhe8": "Infernifer",
    "Huimiezhe8": "Entropist",
    "Zhangkongzhe8": "Omnifex",
}


def write_and_load(
    conn: sqlite3.Connection,
    csv_path: Path,
    table_name: str,
    fieldnames: list[str],
    rows: list[dict],
) -> None:
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)

    conn.execute(f"DROP TABLE IF EXISTS {table_name}")
    col_defs = ", ".join(f'"{c}" TEXT' for c in fieldnames)
    conn.execute(f"CREATE TABLE {table_name} ({col_defs})")
    placeholders = ", ".join("?" for _ in fieldnames)
    conn.executemany(
        f"INSERT INTO {table_name} VALUES ({placeholders})",
        [[r[c] for c in fieldnames] for r in rows],
    )


def main() -> None:
    with sqlite3.connect(DB_PATH) as conn:
        items = dict(conn.execute("SELECT id, name FROM items").fetchall())

        # Group TbProfessionLevelCostInfo by Profession
        cost_by_prof: dict[str, list[tuple[int, dict[str, int]]]] = defaultdict(list)
        for prof, lv, cost_raw in conn.execute(
            "SELECT Profession, Level, UpgradeCost FROM TbProfessionLevelCostInfo ORDER BY Profession, Level"
        ).fetchall():
            cost_by_prof[prof].append((lv, json.loads(cost_raw or "{}")))

        # Next-class requirement map: pre_prof -> required_level
        profs = conn.execute(
            "SELECT Profession, Rank, PrePro, BadgeClassId, PromoteConditon "
            "FROM TbProfessionBaseInfo WHERE Rank > 0 ORDER BY Rank, BadgeClassId"
        ).fetchall()

        next_req: dict[str, int] = {}
        for _, _, pre, _, cond_raw in profs:
            cond = json.loads(cond_raw or "{}")
            if pre != "None" and cond.get("ProfessionLevel"):
                next_req[pre] = int(cond["ProfessionLevel"])

        promo_rows = []
        for prof, rank, pre, badge_id, cond_raw in profs:
            cond = json.loads(cond_raw or "{}")
            costs = cost_by_prof.get(prof, [])
            max_lv = max((lv for lv, _ in costs), default=1)
            total_badges = sum(sum(c.values()) for _, c in costs)
            req_next = next_req.get(prof, 0)
            badges_to_next = sum(sum(c.values()) for lv, c in costs if lv <= req_next) if req_next else 0
            promo_rows.append(
                {
                    "class_name": PROFESSION_EN.get(prof, prof),
                    "internal_name": prof,
                    "rank": rank,
                    "pre_class": PROFESSION_EN.get(pre, pre),
                    "req_pre_class_lv": cond.get("ProfessionLevel", 0),
                    "req_total_class_lv": cond.get("TotalProfessionLevel", 0),
                    "badge_id": badge_id,
                    "badge_name": items.get(badge_id, str(badge_id)),
                    "max_class_lv": max_lv,
                    "next_promo_lv": req_next,
                    "badges_to_next_promo": badges_to_next,
                    "badges_to_max": total_badges,
                }
            )

        write_and_load(
            conn,
            DATA_DIR / "class_promotions.csv",
            "decoded_class_promotions",
            [
                "class_name",
                "internal_name",
                "rank",
                "pre_class",
                "req_pre_class_lv",
                "req_total_class_lv",
                "badge_id",
                "badge_name",
                "max_class_lv",
                "next_promo_lv",
                "badges_to_next_promo",
                "badges_to_max",
            ],
            promo_rows,
        )

        # TbFreedomProfessionAwardInfo
        award_rows = []
        for prof, rank, aw_raw in conn.execute(
            "SELECT Profession, Rank, AwardItem FROM TbFreedomProfessionAwardInfo"
        ).fetchall():
            aw = json.loads(aw_raw or "{}")
            aw_named = {f"{k} ({items.get(int(k), k)})": v for k, v in aw.items()}
            award_rows.append(
                {
                    "class_name": PROFESSION_EN.get(prof, prof),
                    "internal_name": prof,
                    "rank": rank,
                    "award_items": json.dumps(aw_named, ensure_ascii=False),
                }
            )

        write_and_load(
            conn,
            DATA_DIR / "class_change_awards.csv",
            "decoded_class_change_awards",
            ["class_name", "internal_name", "rank", "award_items"],
            award_rows,
        )
        conn.commit()

    print(f"Exported & loaded decoded_class_promotions ({len(promo_rows)} rows)")
    print(f"Exported & loaded decoded_class_change_awards ({len(award_rows)} rows)")


if __name__ == "__main__":
    main()
