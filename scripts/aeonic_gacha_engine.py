"""Pure-math Aeonic Gacha (Treasure Gacha) EV & pull-vs-save strategy engine.

  python scripts/aeonic_gacha_engine.py

Reads (read-only on Luban tables):
  - data/sxs.db: TbTreasureGachaInfo (17 country pools), TbTreasureSuitInfo (333 4-relic sets),
    TbGachaPityProbabilityInfo (exact whole + shard probabilities), items (names & quality).
  - site/public/data/relic_values.a8bb8ecaa3.json (latest relic_values in manifest.json).

Writes:
  - data/aeonic_gacha_pools.csv        -> decoded_aeonic_gacha_pools in data/sxs.db
  - data/aeonic_gacha_strategy.csv     -> decoded_aeonic_gacha_strategy in data/sxs.db
  - sim_port/data/aeonic_gacha.json    -> ready for the #/gacha page UI
"""
import csv
import glob
import json
import os
import sqlite3
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT, "data", "sxs.db")
OUT_POOLS_CSV = os.path.join(ROOT, "data", "aeonic_gacha_pools.csv")
OUT_STRAT_CSV = os.path.join(ROOT, "data", "aeonic_gacha_strategy.csv")
OUT_JSON = os.path.join(ROOT, "sim_port", "data", "aeonic_gacha.json")

BADGE_TYPES = [
    ("BlueTreasure", 301, "Blue Badge"),
    ("PurpleTreasure", 302, "Purple Badge"),
    ("OrangeTreasure", 303, "Orange Badge"),
    ("GoldTreasure", 304, "Gold Badge"),
]
QUALITY_ORDER = ["Blue", "Purple", "Orange", "Gold"]
Q_LABEL = {"Blue": "Rare", "Purple": "Epic", "Orange": "Legendary", "Gold": "Mythic"}
MAP_TO_REGION = {11: 0, 12: 1, 13: 2, 14: 3, 17: 4, 19: 5, 21: 6, 23: 7}


def load_relic_values():
    mpath = os.path.join(ROOT, "site", "public", "data", "manifest.json")
    if os.path.exists(mpath):
        m = json.load(open(mpath, encoding="utf-8"))
        rv_name = m.get("relic_values")
        if rv_name:
            rv_path = os.path.join(ROOT, "site", "public", "data", rv_name)
            if os.path.exists(rv_path):
                return json.load(open(rv_path, encoding="utf-8"))
    matches = sorted(glob.glob(os.path.join(ROOT, "site", "public", "data", "relic_values.*.json")))
    return json.load(open(matches[-1], encoding="utf-8")) if matches else {}


def harmonic(n: int) -> float:
    return sum(1.0 / k for k in range(1, n + 1)) if n > 0 else 0.0


def expected_pulls_to_finish_k(pool_size: int, need: int, prob_whole_quality: float) -> float:
    """Exact expected pulls to obtain `need` distinct unseen items from a pool of size `pool_size`
    using whole-item drops only (conservative upper bound — ignores shard crafting / selection chests)."""
    if pool_size <= 0 or need <= 0 or prob_whole_quality <= 0:
        return 0.0
    # Waiting for the need-th missing item out of `need` remaining: sum_{i=1..need} pool_size / (i * p)
    return (pool_size / prob_whole_quality) * harmonic(need)


def write_decoded_table(con: sqlite3.Connection, table_name: str, cols: list[str], rows: list[tuple]):
    con.execute(f'DROP TABLE IF EXISTS "{table_name}"')
    col_defs = ", ".join(f'"{c}" TEXT' for c in cols)
    con.execute(f'CREATE TABLE "{table_name}" ({col_defs})')
    placeholders = ", ".join("?" for _ in cols)
    con.executemany(f'INSERT INTO "{table_name}" VALUES ({placeholders})', rows)


def main():
    ro = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    items = {
        int(cid): (name, qual)
        for cid, name, qual in ro.execute("SELECT id, name, quality FROM items")
    }

    # Load exact Treasure gacha probabilities (PityProbability / 10000)
    probs = {}
    for gtype, qual, grp, pity in ro.execute(
        "SELECT GachaType, Quality, GroupType, PityProbability FROM TbGachaPityProbabilityInfo WHERE GachaType LIKE '%Treasure%'"
    ):
        probs.setdefault(gtype, {}).setdefault(grp, {})[qual] = pity / 10000.0

    # Load 4-relic sets
    suits = []
    for cid, tr_json in ro.execute("SELECT ClassId, Treasures FROM TbTreasureSuitInfo"):
        tlist = json.loads(tr_json)
        if isinstance(tlist, list) and tlist:
            suits.append((int(cid), [int(x) for x in tlist]))

    # Load all 17 country pools
    pools_raw = list(
        ro.execute(
            "SELECT ChestGachaId, [Order], MapClassId, MainTitle_en, Subtitle_en, ChestGachaItems "
            "FROM TbTreasureGachaInfo ORDER BY [Order]"
        )
    )
    ro.close()

    rv = load_relic_values()
    rv_sets = rv.get("sets") or {}

    pool_rows = []
    strat_rows = []
    json_pools = []

    for gacha_id, order, map_id, island, subtitle, items_json in pools_raw:
        relic_ids = [int(x) for x in json.loads(items_json)]
        rset = set(relic_ids)
        q_counts = Counter(items.get(rid, ("", "Unknown"))[1] for rid in relic_ids)

        # Find all 4-relic sets wholly contained inside this pool
        contained_suits = [(sid, members) for sid, members in suits if all(m in rset for m in members)]
        suit_q_counts = Counter(
            items.get(members[0], ("", "Unknown"))[1] for _, members in contained_suits
        )

        # Average FullCollected set score across available classes for the region closest to this pool
        reg_idx = MAP_TO_REGION.get(map_id, 0)
        rv_reg_key = str(reg_idx) if str(reg_idx) in rv_sets else (max(rv_sets.keys(), key=int) if rv_sets else None)
        suit_scores = {}
        if rv_reg_key and rv_sets.get(rv_reg_key, {}).get("PvE"):
            pve_cls = rv_sets[rv_reg_key]["PvE"]
            for sid, _ in contained_suits:
                vals = [
                    pve_cls[c][str(sid)][1]
                    for c in pve_cls
                    if str(sid) in pve_cls[c]
                ]
                if vals:
                    suit_scores[sid] = sum(vals) / len(vals)

        total_suit_score = sum(suit_scores.values())
        avg_suit_score = (total_suit_score / len(suit_scores)) if suit_scores else 0.0
        pool_rows.append({
            "ChestGachaId": gacha_id,
            "Order": order,
            "MapClassId": map_id,
            "Island": island,
            "PoolName": subtitle,
            "TotalRelics": len(relic_ids),
            "Blue": q_counts.get("Blue", 0),
            "Purple": q_counts.get("Purple", 0),
            "Orange": q_counts.get("Orange", 0),
            "Gold": q_counts.get("Gold", 0),
            "SetsInPool": len(contained_suits),
            "BlueSets": suit_q_counts.get("Blue", 0),
            "PurpleSets": suit_q_counts.get("Purple", 0),
            "OrangeSets": suit_q_counts.get("Orange", 0),
            "GoldSets": suit_q_counts.get("Gold", 0),
            "AvgSetScore": round(avg_suit_score, 1),
            "TotalSetScore": round(total_suit_score, 1),
        })

        # Compute EV per badge at 0%, 50%, 75% pool ownership
        badge_metrics = {}
        for gtype, item_id, label in BADGE_TYPES:
            p_whole = probs.get(gtype, {}).get("Treasure", {})
            p_shard = probs.get(gtype, {}).get("TreasurePiece", {})

            # Dominant quality sets finish fastest with that badge tier
            for owned_pct in (0, 50, 75):
                frac_unseen = 1.0 - owned_pct / 100.0
                # Expected new whole relic hits per pull
                ev_new_whole = sum(
                    p_whole.get(q, 0.0) * frac_unseen for q in QUALITY_ORDER if q_counts.get(q, 0) > 0
                )
                # Expected shard-bundle hits per pull (for copies/stars even after owning)
                ev_shard_hit = sum(
                    p_shard.get(q, 0.0) for q in QUALITY_ORDER if q_counts.get(q, 0) > 0
                )
                # Expected pulls to finish one full 4-piece set of each quality (upper bound, whole drops only)
                pulls_4_blue = expected_pulls_to_finish_k(q_counts.get("Blue", 0), max(1, round(4 * frac_unseen)), p_whole.get("Blue", 0.0)) if owned_pct < 100 else 0.0
                pulls_4_purple = expected_pulls_to_finish_k(q_counts.get("Purple", 0), max(1, round(4 * frac_unseen)), p_whole.get("Purple", 0.0)) if owned_pct < 100 else 0.0

                # Approximate marginal set-completion score per pull (proxy: avg_suit_score * p_whole_total * frac_unseen / 4)
                p_whole_total = sum(p_whole.get(q, 0.0) for q in QUALITY_ORDER if q_counts.get(q, 0) > 0)
                set_ev_per_pull = (avg_suit_score / 4.0) * p_whole_total * frac_unseen if avg_suit_score else 0.0

                strat_rows.append({
                    "ChestGachaId": gacha_id,
                    "Island": island,
                    "PoolName": subtitle,
                    "BadgeType": gtype,
                    "BadgeItemId": item_id,
                    "OwnedPct": owned_pct,
                    "ExpNewWholePerPull": round(ev_new_whole, 4),
                    "ExpShardHitPerPull": round(ev_shard_hit, 4),
                    "PullsFor4BlueWholeOnly": round(pulls_4_blue, 1) if pulls_4_blue else "",
                    "PullsFor4PurpleWholeOnly": round(pulls_4_purple, 1) if pulls_4_purple else "",
                    "SetScorePerPullProxy": round(set_ev_per_pull, 3),
                })

            badge_metrics[gtype] = {
                "item_id": item_id,
                "label": label,
                "whole_odds": {q: round(p_whole.get(q, 0.0) * 100, 2) for q in QUALITY_ORDER if p_whole.get(q, 0.0) > 0},
                "shard_odds": {q: round(p_shard.get(q, 0.0) * 100, 2) for q in QUALITY_ORDER if p_shard.get(q, 0.0) > 0},
                "fresh_new_whole_pct": round(
                    sum(p_whole.get(q, 0.0) for q in QUALITY_ORDER if q_counts.get(q, 0) > 0) * 100, 2
                ),
            }

        json_pools.append({
            "id": gacha_id,
            "order": order,
            "map_id": map_id,
            "island": island,
            "name": subtitle,
            "total_relics": len(relic_ids),
            "counts": {q: q_counts.get(q, 0) for q in QUALITY_ORDER},
            "sets_total": len(contained_suits),
            "sets_by_quality": {q: suit_q_counts.get(q, 0) for q in QUALITY_ORDER},
            "avg_set_score": round(avg_suit_score, 1),
            "total_set_score": round(total_suit_score, 1),
            "relic_ids": relic_ids,
            "badges": badge_metrics,
        })

    # Write CSVs
    pool_cols = list(pool_rows[0].keys())
    with open(OUT_POOLS_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=pool_cols)
        w.writeheader()
        w.writerows(pool_rows)

    strat_cols = list(strat_rows[0].keys())
    with open(OUT_STRAT_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=strat_cols)
        w.writeheader()
        w.writerows(strat_rows)

    # Write JSON bundle for Opus / #/gacha
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    bundle = {
        "schema": 1,
        "badge_probs": probs,
        "pools": json_pools,
        "notes": {
            "source": "TbTreasureGachaInfo + TbTreasureSuitInfo + TbGachaPityProbabilityInfo + relic_values",
            "strategy_rule": "Pull Blue/Purple badges until core 4-piece Blue/Purple sets are collected (~50-65% pool coverage), then save badges for the next island's fresh pool because expected new whole relics drop linearly with (1 - owned_pct).",
        },
    }
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(bundle, f, indent=2)

    # Write decoded_* tables into data/sxs.db
    rw = sqlite3.connect(DB_PATH)
    write_decoded_table(
        rw,
        "decoded_aeonic_gacha_pools",
        pool_cols,
        [tuple(str(r[c]) for c in pool_cols) for r in pool_rows],
    )
    write_decoded_table(
        rw,
        "decoded_aeonic_gacha_strategy",
        strat_cols,
        [tuple(str(r[c]) for c in strat_cols) for r in strat_rows],
    )
    rw.commit()
    rw.close()

    print(f"wrote {OUT_POOLS_CSV} ({len(pool_rows)} pools)")
    print(f"wrote {OUT_STRAT_CSV} ({len(strat_rows)} strategy rows)")
    print(f"wrote {OUT_JSON}")
    print("updated decoded_aeonic_gacha_pools and decoded_aeonic_gacha_strategy in data/sxs.db")


if __name__ == "__main__":
    main()
