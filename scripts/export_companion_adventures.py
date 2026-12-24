"""Export Companion Adventures and Talent Trees to CSV & data/sxs.db.

Writes:
  - data/companion_adventure_tiers.csv -> decoded_companion_adventure_tiers
  - data/companion_adventure_nodes.csv -> decoded_companion_adventure_nodes
  - data/companion_talent_trees.csv -> decoded_companion_talent_trees
"""

from __future__ import annotations

import csv
import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "sxs.db"
DATA_DIR = ROOT / "data"

PARTNER_CSV = DATA_DIR / "affinity_partners.csv"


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
    partners = {}
    if PARTNER_CSV.exists():
        with PARTNER_CSV.open(encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                partners[int(r["id"])] = r["name"]

    with sqlite3.connect(DB_PATH) as conn:
        items = dict(conn.execute("SELECT id, name FROM items").fetchall())
        adv_cfg = json.loads(
            conn.execute("SELECT NpcAdventureSettings FROM TbGameSettings").fetchone()[0]
        )
        rules = {
            rid: (json.loads(il or "[]"), json.loads(wl or "[]"), json.loads(cl or "[]"))
            for rid, il, wl, cl in conn.execute(
                "SELECT Id, IdList, WeightList, CountList FROM TbRewardRuleInfo "
                "WHERE Id IN (3511, 3521, 3531, 3541)"
            ).fetchall()
        }
        rule_by_qual = {"Blue": 3511, "Purple": 3521, "Orange": 3531, "Gold": 3541}

        # 1. Travel tiers
        tier_rows = []
        base_item = adv_cfg["BaseRewardItemId"]
        base_cnt = adv_cfg["BaseRewardItemCount"]
        for q in ("Blue", "Purple", "Orange", "Gold"):
            prob = adv_cfg["QualityTravelRefreshProbabilityDict"][q] / 100.0
            dur = adv_cfg["QualityTravelDurationDict"][q]
            base_add = adv_cfg["QualityTravelBaseRewardAddDict"][q] / 100.0
            pity = adv_cfg["QualityTravelRefreshThresholdDict"].get(q, 0)
            rid = rule_by_qual[q]
            ids, wts, cnts = rules[rid]
            tot_w = sum(wts) if wts else 1
            extra_list = [
                f"{round(100*w/tot_w,1)}% {c}x {items.get(i, i)} ({i})"
                for i, w, c in zip(ids, wts, cnts)
            ]
            tier_rows.append(
                {
                    "quality": q,
                    "refresh_prob_pct": prob,
                    "pity_threshold": pity,
                    "duration_minutes": dur,
                    "partner_slots": adv_cfg["QualityTravelNpcCountDict"][q],
                    "condition_slots": adv_cfg["QualityTravelConditionCountDict"][q],
                    "base_reward_item": f"{items.get(base_item, base_item)} ({base_item})",
                    "base_reward_count": round(base_cnt * (1.0 + base_add / 100.0)),
                    "extra_reward_rule_id": rid,
                    "extra_reward_drops": "; ".join(extra_list[:6]) + ("..." if len(extra_list) > 6 else ""),
                }
            )

        write_and_load(
            conn,
            DATA_DIR / "companion_adventure_tiers.csv",
            "decoded_companion_adventure_tiers",
            [
                "quality",
                "refresh_prob_pct",
                "pity_threshold",
                "duration_minutes",
                "partner_slots",
                "condition_slots",
                "base_reward_item",
                "base_reward_count",
                "extra_reward_rule_id",
                "extra_reward_drops",
            ],
            tier_rows,
        )

        # 2. Adventure nodes (880 rows)
        node_rows = [
            {
                "map_group_id": mg,
                "region_id": rg,
                "node_id": nid,
                "stage_id": sid,
                "season": ssn,
                "season_level": slv,
                "season_subrank": ssr,
                "combat_rating": cr,
                "season_score": sscore,
                "base_reward_add_count": badd,
                "base_reward_add_pct": bpct,
                "extra_reward_prob_add": eprob,
            }
            for mg, rg, nid, sid, ssn, slv, ssr, cr, sscore, badd, bpct, eprob in conn.execute(
                "SELECT MapGroupId, RegionId, NodeId, StageId, Season, SeasonLevel, "
                "SeasonSubRank, SeasonStageCombatRating, SeasonScore, "
                "TravelNodeBaseRewardAddCount, TravelNodeBaseRewardAddPercent, "
                "TravelNodeExtraRewardAddProbability "
                "FROM TbNpcAdventureInfo ORDER BY MapGroupId, RegionId, NodeId"
            ).fetchall()
        ]
        write_and_load(
            conn,
            DATA_DIR / "companion_adventure_nodes.csv",
            "decoded_companion_adventure_nodes",
            [
                "map_group_id",
                "region_id",
                "node_id",
                "stage_id",
                "season",
                "season_level",
                "season_subrank",
                "combat_rating",
                "season_score",
                "base_reward_add_count",
                "base_reward_add_pct",
                "extra_reward_prob_add",
            ],
            node_rows,
        )

        # 3. Companion talent trees (252 rows)
        talent_rows = [
            {
                "npc_id": npc,
                "partner_name": partners.get(npc, str(npc)),
                "node_id": nid,
                "node_type": ntype,
                "title": title,
                "cost_talent_points": cost,
                "prop_type": ptype,
                "unlock_condition": ucond,
            }
            for npc, nid, ntype, title, cost, ptype, ucond in conn.execute(
                "SELECT NpcClassId, NodeId, NodeType, Title_en, CostTalentPointCount, "
                "ShowPropType, UnlockCondition "
                "FROM TbNpcTalentTreeNpcMapInfo ORDER BY NpcClassId, NodeId"
            ).fetchall()
        ]
        write_and_load(
            conn,
            DATA_DIR / "companion_talent_trees.csv",
            "decoded_companion_talent_trees",
            [
                "npc_id",
                "partner_name",
                "node_id",
                "node_type",
                "title",
                "cost_talent_points",
                "prop_type",
                "unlock_condition",
            ],
            talent_rows,
        )
        conn.commit()

    print(f"Exported & loaded decoded_companion_adventure_tiers ({len(tier_rows)} rows)")
    print(f"Exported & loaded decoded_companion_adventure_nodes ({len(node_rows)} rows)")
    print(f"Exported & loaded decoded_companion_talent_trees ({len(talent_rows)} rows)")


if __name__ == "__main__":
    main()
