"""Trace all table sources for core treasures (61xxx-62xxx) and their shards (63xxx).

Exports:
  - data/treasure_sources.csv -> decoded_treasure_sources
  - data/treasure_source_links.csv -> decoded_treasure_source_links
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
        item_qual = dict(conn.execute("SELECT id, quality FROM items").fetchall())

        treasures = conn.execute(
            "SELECT ClassId, TreasurePieceId, IsLimited "
            "FROM TbTreasureInfo WHERE ClassId BETWEEN 61000 AND 62999 ORDER BY ClassId"
        ).fetchall()

        shard_to_treasure = {p: t for t, p, _ in treasures if p}
        target_ids = {t for t, _, _ in treasures} | {p for _, p, _ in treasures if p}

        links: list[dict] = []
        seen = set()

        def add_link(tid: int, via_shard: int, table: str, detail: str, mn: float, mx: float) -> None:
            key = (tid, via_shard, table, detail)
            if key in seen:
                return
            seen.add(key)
            links.append(
                {
                    "treasure_id": tid,
                    "treasure_name": items.get(tid, ""),
                    "via_shard_id": via_shard,
                    "source_table": table,
                    "source_detail": detail,
                    "amount_min": mn,
                    "amount_max": mx,
                }
            )

        # 1. item_flows (excluding self-refs & raw pool tables)
        flow_rows = conn.execute(
            "SELECT item_id, source_table, row_id, amount_min, amount_max, note "
            "FROM item_flows "
            "WHERE (item_id BETWEEN 61000 AND 63999) "
            "AND role IN ('reward', 'drop', 'shop_good') "
            "AND source_table NOT IN ('TbTreasureInfo', 'TbRewardRuleInfo', 'TbRandomRewardInfo')"
        ).fetchall()
        for iid, stbl, rid, mn, mx, note in flow_rows:
            if iid not in target_ids:
                continue
            tid = shard_to_treasure.get(iid, iid)
            via_shard = iid if iid in shard_to_treasure else 0
            detail = f"row={rid}" + (f" ({note})" if note else "")
            add_link(tid, via_shard, stbl, detail, mn or 0, mx or 0)

        # 2. TbChestInfo.OptionalRewards (selection chests)
        for cid, opt_raw in conn.execute(
            "SELECT ClassId, OptionalRewards FROM TbChestInfo WHERE OptionalRewards IS NOT NULL AND OptionalRewards != ''"
        ).fetchall():
            try:
                opt = json.loads(opt_raw)
            except json.JSONDecodeError:
                continue
            if not isinstance(opt, dict):
                continue
            cname = items.get(cid, str(cid))
            for k, qty in opt.items():
                iid = int(k)
                if iid in target_ids:
                    tid = shard_to_treasure.get(iid, iid)
                    via_shard = iid if iid in shard_to_treasure else 0
                    add_link(
                        tid,
                        via_shard,
                        "TbChestInfo(Optional)",
                        f"chest={cid} ({cname})",
                        float(qty),
                        float(qty),
                    )

        # 3. TbArenaSeasonLimitedTreasureInfo
        for sint, slot_raw in conn.execute(
            "SELECT SeasonInterval, SlotItemIds FROM TbArenaSeasonLimitedTreasureInfo"
        ).fetchall():
            slots = json.loads(slot_raw or "{}")
            for slot_name, iid in slots.items():
                if iid in target_ids:
                    tid = shard_to_treasure.get(iid, iid)
                    via_shard = iid if iid in shard_to_treasure else 0
                    add_link(
                        tid,
                        via_shard,
                        "TbArenaSeasonLimitedTreasureInfo",
                        f"SeasonInterval={sint}, slot={slot_name}",
                        1,
                        20,
                    )

        by_t = defaultdict(list)
        for lk in links:
            by_t[lk["treasure_id"]].append(lk)

        summary_rows = []
        for tid, pid, is_lim in treasures:
            t_links = by_t.get(tid, [])
            tables = sorted({lk["source_table"] for lk in t_links})
            summary_rows.append(
                {
                    "treasure_id": tid,
                    "treasure_name": items.get(tid, ""),
                    "quality": item_qual.get(tid, ""),
                    "is_limited": is_lim,
                    "shard_id": pid,
                    "shard_name": items.get(pid, ""),
                    "source_count": len(t_links),
                    "source_tables": ", ".join(tables),
                    "has_known_source": 1 if t_links else 0,
                }
            )

        write_and_load(
            conn,
            DATA_DIR / "treasure_sources.csv",
            "decoded_treasure_sources",
            [
                "treasure_id",
                "treasure_name",
                "quality",
                "is_limited",
                "shard_id",
                "shard_name",
                "source_count",
                "source_tables",
                "has_known_source",
            ],
            summary_rows,
        )
        write_and_load(
            conn,
            DATA_DIR / "treasure_source_links.csv",
            "decoded_treasure_source_links",
            [
                "treasure_id",
                "treasure_name",
                "via_shard_id",
                "source_table",
                "source_detail",
                "amount_min",
                "amount_max",
            ],
            links,
        )
        conn.commit()

    known = sum(1 for r in summary_rows if r["has_known_source"])
    print(f"Core treasures (61xxx-62xxx): {len(summary_rows)} total, {known} with known table sources, {len(summary_rows) - known} without")
    print(f"Total links: {len(links)}")


if __name__ == "__main__":
    main()
