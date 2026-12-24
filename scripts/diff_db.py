#!/usr/bin/env python3
"""Compare two extracted SxS SQLite databases and emit a Markdown patch-diff report.

Usage:
    python scripts/diff_db.py <old.db> <new.db> [output.md]

Focuses on gameplay tables first (shops, items, skills, pets, gacha, events)
and also summarizes added/removed tables and row-count changes across the DB.
"""

from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

KEY_TABLES = [
    ("TbShopGoodsInfo", "Shop goods"),
    ("TbHomeVisitShopGoodsInfo", "Home Vendor Booth"),
    ("TbTradingPostItemInfo", "Trading Post items"),
    ("TbAuctionGoodsInfo", "Auction House goods"),
    ("TbItemInfo", "Items & Relics"),
    ("TbSkillInfo", "Skills"),
    ("TbSkillRankInfo", "Skill ranks"),
    ("TbPetInfo", "Pets"),
    ("TbPetEvolutionInfo", "Pet evolutions"),
    ("TbGachaPityProbabilityInfo", "Gacha odds"),
    ("TbChestInfo", "Chests / draw costs"),
    ("TbLegionDonateInfo", "Guild donations"),
    ("TbSevenDayTaskScoreRewardInfo", "7-Day launch milestones"),
    ("TbActivityPuzzleInfo", "Puzzle event stages"),
    ("TbScratchCardActivityRewardInfo", "ScratchCard rewards"),
    ("TbBingoActivityInfo", "Bingo event"),
    ("TbDemonKingTopInfo", "Demon King rankings"),
    ("TbCookingInfo", "Cooking recipes"),
]


def list_tables(conn: sqlite3.Connection) -> list[str]:
    return [
        r[0]
        for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        ).fetchall()
    ]


def row_set(conn: sqlite3.Connection, table: str) -> set[tuple]:
    return set(conn.execute(f'SELECT * FROM "{table}"').fetchall())


def row_count(conn: sqlite3.Connection, table: str) -> int:
    return conn.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]


def diff_dbs(old_path: Path, new_path: Path, out_path: Path | None = None) -> str:
    old_c = sqlite3.connect(str(old_path))
    new_c = sqlite3.connect(str(new_path))

    old_tables = set(list_tables(old_c))
    new_tables = set(list_tables(new_c))
    added_tables = sorted(new_tables - old_tables)
    removed_tables = sorted(old_tables - new_tables)
    common_tables = sorted(old_tables & new_tables)

    lines = [
        f"# SxS Patch Diff: `{old_path.name}` → `{new_path.name}`",
        "",
        f"* Tables added: **{len(added_tables)}** | removed: **{len(removed_tables)}** | shared: **{len(common_tables)}**",
        "",
    ]

    if added_tables:
        lines.append("## Added Tables")
        for t in added_tables:
            lines.append(f"* `{t}` ({row_count(new_c, t)} rows)")
        lines.append("")

    if removed_tables:
        lines.append("## Removed Tables")
        for t in removed_tables:
            lines.append(f"* `{t}`")
        lines.append("")

    lines.append("## Key Gameplay Table Changes")
    lines.append("| Table | Area | Old | New | +Added | -Removed |")
    lines.append("| :--- | :--- | :---: | :---: | :---: | :---: |")

    details: list[str] = []
    for table, label in KEY_TABLES:
        if table not in common_tables:
            continue
        old_r = row_set(old_c, table)
        new_r = row_set(new_c, table)
        add = new_r - old_r
        rem = old_r - new_r
        if add or rem:
            lines.append(f"| `{table}` | {label} | {len(old_r)} | {len(new_r)} | **+{len(add)}** | -{len(rem)} |")
            details.append(f"### `{table}` ({label})")
            for r in list(sorted(add, key=str))[:12]:
                details.append(f"* `+` `{str(r)[:180]}`")
            if len(add) > 12:
                details.append(f"* … and `{len(add) - 12}` more added row(s)")
            for r in list(sorted(rem, key=str))[:8]:
                details.append(f"* `-` `{str(r)[:180]}`")
            details.append("")

    changed_other = []
    key_names = {t for t, _ in KEY_TABLES}
    for t in common_tables:
        if t in key_names:
            continue
        oc = row_count(old_c, t)
        nc = row_count(new_c, t)
        if oc != nc:
            changed_other.append((t, oc, nc, nc - oc))

    if changed_other:
        lines.append("")
        lines.append("## Other Tables With Row-Count Changes")
        lines.append("| Table | Old | New | Delta |")
        lines.append("| :--- | :---: | :---: | :---: |")
        for t, oc, nc, d in sorted(changed_other, key=lambda x: -abs(x[3]))[:40]:
            lines.append(f"| `{t}` | {oc} | {nc} | {d:+d} |")

    if details:
        lines.append("")
        lines.append("## Sample Row Diffs (Key Tables)")
        lines.extend(details)
    else:
        lines.append("")
        lines.append("_No row changes detected in the tracked key gameplay tables._")

    report = "\n".join(lines) + "\n"
    if out_path:
        out_path.write_text(report, encoding="utf-8")
    return report


def main() -> None:
    if len(sys.argv) < 3:
        print("Usage: python scripts/diff_db.py <old.db> <new.db> [output.md]")
        sys.exit(2)
    old_p = Path(sys.argv[1])
    new_p = Path(sys.argv[2])
    out_p = Path(sys.argv[3]) if len(sys.argv) >= 4 else None
    report = diff_dbs(old_p, new_p, out_p)
    if out_p:
        print(f"Wrote patch diff to {out_p} ({len(report.splitlines())} lines).")
    else:
        print(report)


if __name__ == "__main__":
    main()
