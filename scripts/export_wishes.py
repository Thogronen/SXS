"""Export all Wish/Gacha drop tables and Wishes-per-Promotion estimates to CSV & data/sxs.db.

Writes:
  - data/wish_drop_tables.csv -> decoded_wish_drop_tables
  - data/wishes_per_promotion.csv -> decoded_wishes_per_promotion
"""

from __future__ import annotations

import csv
import json
import math
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "sxs.db"
DATA_DIR = ROOT / "data"

SHARDS_BY_QUALITY_SKILL = {"Orange": 90, "Purple": 30, "Blue": 10, "White": 3}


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

        gacha_info = {
            r[0]: {
                "chest_id": r[1],
                "cost_item_id": r[2],
                "cost_item_name": items.get(r[2], str(r[2])),
                "gacha_class": r[3],
            }
            for r in conn.execute(
                "SELECT GachaType, ChestId, CostItemId, GachaClassType FROM TbGachaInfo"
            ).fetchall()
        }

        drop_rows: list[dict] = []
        for gtype, qual, grp, prob in conn.execute(
            "SELECT GachaType, Quality, GroupType, PityProbability FROM TbGachaPityProbabilityInfo"
        ).fetchall():
            gi = gacha_info.get(gtype, {})
            pct = prob / 100.0
            shards = (
                SHARDS_BY_QUALITY_SKILL.get(qual, 0)
                if gtype in ("Skill", "SkillSenior")
                else 0
            )
            drop_rows.append(
                {
                    "gacha_type": gtype,
                    "gacha_class": gi.get("gacha_class", ""),
                    "cost_item_id": gi.get("cost_item_id", ""),
                    "cost_item_name": gi.get("cost_item_name", ""),
                    "drop_category": grp,
                    "quality_or_item": qual,
                    "count": 3 if grp == "SkillPiece" else 1,
                    "effective_prob_pct": round(pct, 2),
                    "shard_equiv": shards,
                    "ev_shards_per_wish": round(pct / 100.0 * shards, 4),
                }
            )

        # Friend Wish (ChestId=6001 -> RewardRuleId=20080)
        fr = conn.execute(
            "SELECT IdList, WeightList, CountList FROM TbRewardRuleInfo WHERE Id = 20080"
        ).fetchone()
        if fr:
            ids = json.loads(fr[0])
            wts = json.loads(fr[1])
            cnts = json.loads(fr[2])
            tot_w = sum(wts)
            gi = gacha_info["Friend"]
            for iid, w, c in zip(ids, wts, cnts):
                pct = 100.0 * w / tot_w
                drop_rows.append(
                    {
                        "gacha_type": "Friend",
                        "gacha_class": gi["gacha_class"],
                        "cost_item_id": gi["cost_item_id"],
                        "cost_item_name": gi["cost_item_name"],
                        "drop_category": "Item",
                        "quality_or_item": f"{iid} ({items.get(iid, iid)})",
                        "count": c,
                        "effective_prob_pct": round(pct, 2),
                        "shard_equiv": 0,
                        "ev_shards_per_wish": 0.0,
                    }
                )

        write_and_load(
            conn,
            DATA_DIR / "wish_drop_tables.csv",
            "decoded_wish_drop_tables",
            [
                "gacha_type",
                "gacha_class",
                "cost_item_id",
                "cost_item_name",
                "drop_category",
                "quality_or_item",
                "count",
                "effective_prob_pct",
                "shard_equiv",
                "ev_shards_per_wish",
            ],
            drop_rows,
        )

        # Wishes per promotion gate using exact per-quality counts & RankSkillGachaSettings class pity
        # TbGachaPityProbabilityInfo rates & TbSkillRankInfo (Badge = Piece / 5):
        #   Orange: 2.41% * 18 badges = 0.43380
        #   Purple: 7.90% * 6  badges = 0.47400
        #   Blue:   24.00% * 2 badges = 0.48000
        #   Piece:  65.69% * 0.6 badges = 0.39414
        #   Total = 1.78194 badges/wish
        ev_by_q = {
            "Orange": 0.0241 * 18.0,
            "Purple": 0.0790 * 6.0,
            "Blue": 0.2400 * 2.0,
            "Piece": 0.6569 * 0.6,
        }
        ev_total = sum(ev_by_q.values())

        qual_map = dict(conn.execute("SELECT id, quality FROM items").fetchall())
        prof_skills = conn.execute(
            "SELECT Profession, Rank, Skills FROM TbProfessionBaseInfo "
            "WHERE Rank > 0 ORDER BY Rank, BadgeClassId"
        ).fetchall()
        # Representative counts per rank (take first line per rank; all 4 lines match)
        counts_by_rank: dict[int, dict[str, int]] = {}
        for _, rk, sk_raw in prof_skills:
            if rk in counts_by_rank:
                continue
            sks = json.loads(sk_raw)
            counts_by_rank[rk] = {
                "Orange": sum(1 for s in sks if qual_map.get(s) == "Orange"),
                "Purple": sum(1 for s in sks if qual_map.get(s) == "Purple"),
                "Blue": sum(1 for s in sks if qual_map.get(s) == "Blue"),
                "Piece": len(sks),
            }

        pity_cfg = json.loads(
            conn.execute("SELECT RankSkillGachaSettings FROM TbGameSettings").fetchone()[0]
        )
        # RankSkillGachaSettings "1".."4" all use Orange:3, Purple:7, Blue:7, Piece:7
        pity_n = {
            "Orange": pity_cfg["1"]["EnsureHightRankConfig"]["Orange"],
            "Purple": pity_cfg["1"]["EnsureHightRankConfig"]["Purple"],
            "Blue": pity_cfg["1"]["EnsureHightRankConfig"]["Blue"],
            "Piece": pity_cfg["1"]["EnsureHighRankPieceCount"],
        }

        def pity_share(p: float, n_miss: int) -> float:
            # Exact expected hit rate when after n_miss misses, the (n_miss+1)th is guaranteed:
            # E[trials] = (1 - (1-p)^(n_miss+1)) / p  =>  eff_p = 1 / E[trials]
            return p / (1.0 - (1.0 - p) ** (n_miss + 1))

        promo_rows = conn.execute(
            "SELECT DISTINCT rank, badges_to_next_promo, next_promo_lv "
            "FROM decoded_class_promotions WHERE cast(next_promo_lv as int) > 0 "
            "ORDER BY cast(rank as int)"
        ).fetchall()

        wishes_rows = []
        cum_q = {"Orange": 0, "Purple": 0, "Blue": 0, "Piece": 0}
        for rank_str, badges_str, next_lv_str in promo_rows:
            rank = int(rank_str)
            badges = int(badges_str)
            cur_q = counts_by_rank[rank]
            for q in cum_q:
                cum_q[q] += cur_q[q]

            if rank == 1:
                eff_std_badges = ev_total
                eff_share = 1.0
            else:
                eff_std_badges = 0.0
                for q, ev_q in ev_by_q.items():
                    p = cur_q[q] / cum_q[q]
                    eff_std_badges += ev_q * pity_share(p, pity_n[q])
                eff_share = eff_std_badges / ev_total

            cov_premium = math.ceil(badges / ev_total)
            stel_std_pity = math.ceil(badges / eff_std_badges)
            # +10% Covenite rebate (100% current-class) per Stellatie
            stel_std_with_rebate = math.ceil(badges / (eff_std_badges + 0.10 * ev_total))
            wishes_rows.append(
                {
                    "from_rank": rank,
                    "to_rank": rank + 1,
                    "promo_class_lv": int(next_lv_str),
                    "badges_needed": badges,
                    "current_class_skills": cur_q["Piece"],
                    "cumulative_line_skills": cum_q["Piece"],
                    "effective_current_share_pct": round(100.0 * eff_share, 1),
                    "covenite_needed_premium": cov_premium,
                    "stellatie_needed_std_pity": stel_std_pity,
                    "stellatie_needed_std_with_rebate": stel_std_with_rebate,
                }
            )

        write_and_load(
            conn,
            DATA_DIR / "wishes_per_promotion.csv",
            "decoded_wishes_per_promotion",
            [
                "from_rank",
                "to_rank",
                "promo_class_lv",
                "badges_needed",
                "current_class_skills",
                "cumulative_line_skills",
                "effective_current_share_pct",
                "covenite_needed_premium",
                "stellatie_needed_std_pity",
                "stellatie_needed_std_with_rebate",
            ],
            wishes_rows,
        )
        conn.commit()

    print(f"Exported & loaded decoded_wish_drop_tables ({len(drop_rows)} rows)")
    print(f"Exported & loaded decoded_wishes_per_promotion ({len(wishes_rows)} rows)")


if __name__ == "__main__":
    main()
