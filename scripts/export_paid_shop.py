#!/usr/bin/env python3
"""Export human-readable Paid Shop value & tier list to site/public/data/paid_shop.json."""
import csv
import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "sxs.db"
OUT = ROOT / "site" / "public" / "data" / "paid_shop.json"


def main() -> None:
    import release_gate; release_gate.require_public_tree()
    con = sqlite3.connect(str(DB))
    names: dict[int, str] = {}
    with open(ROOT / "data" / "items.csv", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            if r["name_en"]:
                names[int(r["id"])] = r["name_en"]

    prices: dict[int, float] = {}
    for cid, cc in con.execute("SELECT Id, CurrencyCost FROM TbMoneyCostInfo"):
        try:
            prices[int(cid)] = float(json.loads(cc).get("USD", 0))
        except Exception:
            pass

    def fmt(d_str: str) -> str:
        try:
            d = json.loads(d_str)
        except Exception:
            return d_str
        return ", ".join(f"{v}x {names.get(int(k), f'Item {k}')}" for k, v in d.items())

    def tier(pct: int) -> str:
        return "S" if pct >= 1000 else "A" if pct >= 500 else "B" if pct >= 400 else "C"

    rows = []
    # 1. Growth Funds
    for fid, _gid, mcid, disc, main_ids in con.execute(
        "SELECT FundId, GroupId, MoneyCostId, Discount, MainRewardItemIds FROM TbActivityGrowthFundInfo ORDER BY FundId"
    ):
        usd = prices.get(int(mcid), 0.0)
        m = ", ".join(names.get(int(x), f"Item {x}") for x in json.loads(main_ids))
        rows.append({
            "tier": tier(int(disc)),
            "group": "Growth Fund",
            "name": f"Growth Fund #{fid}",
            "usd": usd,
            "value_pct": int(disc),
            "contents": f"Paid milestone track: {m}",
        })

    # 2. Daily Packs (Group 1 representative lineup)
    for _gid, pid, mcid, aw, gv in con.execute(
        "SELECT GroupId, GiftId, MoneyCostId, Award, GreatValue FROM TbDailyPayGiftInfo WHERE GroupId=1 ORDER BY GiftId"
    ):
        usd = prices.get(int(mcid), 0.0)
        if usd <= 0:
            continue
        rows.append({
            "tier": tier(int(gv)),
            "group": "Daily Pack",
            "name": f"Daily Pack #{pid}",
            "usd": usd,
            "value_pct": int(gv),
            "contents": fmt(aw),
        })

    # 3. Weekly Packs (Group 1 representative lineup)
    for _gid, pid, mcid, aw, gv in con.execute(
        "SELECT GroupId, GiftId, MoneyCostId, Award, GreatValue FROM TbWeeklyPayGiftInfo WHERE GroupId=1 ORDER BY GiftId"
    ):
        usd = prices.get(int(mcid), 0.0)
        if usd <= 0:
            continue
        rows.append({
            "tier": tier(int(gv)),
            "group": "Weekly Pack",
            "name": f"Weekly Pack #{pid}",
            "usd": usd,
            "value_pct": int(gv),
            "contents": fmt(aw),
        })

    # 4. Monthly Pass (recurring baseline)
    rows.append({
        "tier": "S",
        "group": "Recurring",
        "name": "Monthly Pass",
        "usd": 4.99,
        "value_pct": 1200,
        "contents": "+200 Dawnium/day (6,000/mo), +5% XP, +5% Carts",
    })

    rows.sort(key=lambda r: (-r["value_pct"], r["usd"]))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Exported {len(rows)} paid shop rows to {OUT}")


if __name__ == "__main__":
    main()
