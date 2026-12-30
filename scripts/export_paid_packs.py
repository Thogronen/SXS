"""Export exact paid-pack catalog with USD prices, cadence (once vs. recurring),
monthly normalized USD cost, and LP Dawnium-equivalent values to
site/public/data/paid_packs.json. Reads only data/sxs.db (read-only URI) and
site/public/data/strategy_guide.json. Zero capture/account data.
"""
import json, sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "sxs.db"
GUIDE_PATH = ROOT / "site" / "public" / "data" / "strategy_guide.json"
OUT_PATH = ROOT / "site" / "public" / "data" / "paid_packs.json"

CADENCE_MULT = {
    "once": 0.0,
    "daily": 30.0,
    "weekly": 30.0 / 7.0,
    "biweekly": 30.0 / 14.0,
    "monthly": 1.0,
    "event": 0.0,
}


def _parse_award(raw):
    if not raw:
        return {}
    obj = json.loads(raw)
    if isinstance(obj, dict):
        return {int(k): float(v) for k, v in obj.items() if float(v) > 0}
    return {}


def main():
    guide = json.loads(GUIDE_PATH.read_text(encoding="utf-8"))
    dawn_val = {2: 1.0, 15: 1.0}  # Dawnium=1, Luminium>=1 (convertible 1:1 min)
    for row in guide.get("prices", []):
        if row["max_walk_away"] > 0:
            dawn_val[int(row["id"])] = float(row["max_walk_away"])

    db = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    try:
        iname = {r[0]: r[1] for r in db.execute("SELECT id, name FROM items")}
        prices = {}
        for r in db.execute("SELECT Id, CurrencyCost FROM TbMoneyCostInfo"):
            cc = json.loads(r["CurrencyCost"]) if r["CurrencyCost"] else {}
            if "USD" in cc and float(cc["USD"]) > 0:
                prices[int(r["Id"])] = float(cc["USD"])

        packs = []

        def add_pack(pid, category, name, usd, items, cadence="once", note="", days=0, buy_limit=0):
            if not usd or usd <= 0 or not items:
                return
            eq = sum(cnt * dawn_val.get(iid, 0.0) for iid, cnt in items.items())
            packs.append({
                "id": pid,
                "category": category,
                "cadence": cadence,
                "monthly_usd": round(usd * CADENCE_MULT.get(cadence, 0.0), 2),
                "name": name,
                "usd": round(usd, 2),
                "days": days,
                "buy_limit": buy_limit,
                "note": note,
                "items": [
                    {"id": iid, "name": iname.get(iid, f"#{iid}"), "count": round(cnt, 2), "dawn_each": round(dawn_val.get(iid, 0.0), 2)}
                    for iid, cnt in sorted(items.items())
                ],
                "dawn_equiv": round(eq, 1),
                "dawn_per_usd": round(eq / usd, 1),
            })

        # 1. Periodic Cards (Monthly & Weekly)
        for r in db.execute("SELECT * FROM TbPeriodicCardPayInfo"):
            usd = prices.get(int(r["MoneyCostId"]))
            days = int(r["PeriodicTime"])
            items = _parse_award(r["FixAward"])
            per = _parse_award(r["PeriodicAward"])
            for k, v in per.items():
                items[k] = items.get(k, 0.0) + v * days
            cad = "monthly" if days >= 28 else "weekly"
            name = "Monthly Card (30d)" if days >= 28 else f"Weekly Card ({days}d)"
            note = "+5% XP & +5% Cart rewards" if days >= 28 else ""
            add_pack(f"card_{r['Id']}", "card", name, usd, items, cadence=cad, note=note, days=days, buy_limit=1)

        # 2. Battle / Pilgrimage Passes (TbBattlePassInfo + TbBattlePassLevelInfo.AdvancedReward)
        bp_rewards = {}
        for r in db.execute("SELECT Id, AdvancedReward FROM TbBattlePassLevelInfo"):
            pid = int(r["Id"])
            adv = _parse_award(r["AdvancedReward"])
            if adv:
                d = bp_rewards.setdefault(pid, {})
                for k, v in adv.items():
                    d[k] = d.get(k, 0.0) + v
        for r in db.execute("SELECT Id, Type, AdvancedMoneyCostId FROM TbBattlePassInfo WHERE AdvancedMoneyCostId > 0"):
            pid = int(r["Id"])
            usd = prices.get(int(r["AdvancedMoneyCostId"]))
            items = bp_rewards.get(pid)
            if not items:
                continue
            btype = r["Type"] or "Pass"
            cad = "biweekly" if "Task" in btype or pid < 10 else "monthly"
            add_pack(f"bp_{pid}", "pass", f"Battle Pass ({btype} #{pid})", usd, items, cadence=cad, note="Full advanced track", buy_limit=1)

        # 3. Growth Funds (TbActivityGrowthFundInfo + TbActivityGrowthFundRewardInfo.PayRewards, one-time)
        gf_rewards = {}
        for r in db.execute("SELECT FundId, PayRewards FROM TbActivityGrowthFundRewardInfo"):
            fid = int(r["FundId"])
            pay = _parse_award(r["PayRewards"])
            if pay:
                d = gf_rewards.setdefault(fid, {})
                for k, v in pay.items():
                    d[k] = d.get(k, 0.0) + v
        for r in db.execute("SELECT FundId, MoneyCostId, Rank FROM TbActivityGrowthFundInfo WHERE MoneyCostId > 0"):
            fid = int(r["FundId"])
            usd = prices.get(int(r["MoneyCostId"]))
            items = gf_rewards.get(fid)
            if not items:
                continue
            rk = r["Rank"] or ""
            add_pack(f"fund_{fid}", "fund", f"Growth Fund #{fid} ({rk})".strip(), usd, items, cadence="once", note="One-time milestone track", buy_limit=1)

        # 4. Direct Luminium Top-ups (first-time 2x = once, repeat = repeatable)
        for r in db.execute("SELECT * FROM TbDirectPayInfo"):
            usd = prices.get(int(r["MoneyCostId"]))
            fix = _parse_award(r["FixAward"])
            first = dict(fix)
            for k, v in _parse_award(r["FirstExtraAward"]).items():
                first[k] = first.get(k, 0.0) + v
            lum = int(fix.get(15, 0))
            add_pack(f"topup_{r['Id']}_first", "topup", f"{lum} Luminium (1st-time 2x)", usd, first, cadence="once", note="One-time double bonus", buy_limit=1)
            rep = dict(fix)
            for k, v in _parse_award(r["NotFirstExtraAward"]).items():
                rep[k] = rep.get(k, 0.0) + v
            add_pack(f"topup_{r['Id']}_repeat", "topup", f"{lum} Luminium (repeat)", usd, rep, cadence="event", note="Standard repeat bonus")

        # 5. Daily Packs (daily recurring)
        for r in db.execute("SELECT * FROM TbDailyPayGiftInfo"):
            usd = prices.get(int(r["MoneyCostId"]))
            add_pack(f"daily_{r['GroupId']}_{r['GiftId']}", "daily", f"Daily Pack #{r['GroupId']}-{r['GiftId']}", usd, _parse_award(r["Award"]), cadence="daily", buy_limit=1)

        # 6. Event / Starter Packs
        for r in db.execute("SELECT ActivityId, Id, MoneyCostId, MaxBuyCount, Award, Name_en FROM TbActivityPayGiftInfo WHERE MoneyCostId > 0"):
            usd = prices.get(int(r["MoneyCostId"]))
            nm = r["Name_en"] or f"Event Pack {r['ActivityId']}-{r['Id']}"
            cad = "once" if int(r["ActivityId"]) == 1 else "event"
            add_pack(f"act_{r['ActivityId']}_{r['Id']}", "event", nm, usd, _parse_award(r["Award"]), cadence=cad, buy_limit=int(r["MaxBuyCount"] or 0))

        # 7. First Top-Up 3-day bonus track (TbFirstPayAwardInfo)
        fp_items = {}
        for r in db.execute("SELECT [Index], FirstAwardItems, OtherAwardItemId, OtherAwardItemCount FROM TbFirstPayAwardInfo"):
            for k, v in _parse_award(r["FirstAwardItems"]).items():
                fp_items[k] = fp_items.get(k, 0.0) + v
            oids = json.loads(r["OtherAwardItemId"]) if r["OtherAwardItemId"] else []
            ocnts = json.loads(r["OtherAwardItemCount"]) if r["OtherAwardItemCount"] else []
            for oi, oc in zip(oids, ocnts):
                if float(oc) > 0:
                    fp_items[int(oi)] = fp_items.get(int(oi), 0.0) + float(oc)
        add_pack("first_pay_bundle", "first_pay", "First Top-Up 3-Day Bonus (any purchase)", 0.99, fp_items, cadence="once", note="Unlocked by any $0.99+ purchase", days=3, buy_limit=1)

        # 8. Witching Pact / Pre-Pay Seasonal Bundles (TbActivityPrePayInfo + TbActivityPrePayGiftInfo)
        pp_gifts = {
            int(r["Id"]): (int(r["UnlockHours"]), _parse_award(r["Award"]))
            for r in db.execute("SELECT Id, UnlockHours, Award FROM TbActivityPrePayGiftInfo")
        }
        for r in db.execute("SELECT ActivityId, MoneyCostId, Award, GiftList, PrePayEndHours FROM TbActivityPrePayInfo WHERE MoneyCostId > 0"):
            usd = prices.get(int(r["MoneyCostId"]))
            items = _parse_award(r["Award"])
            gids = json.loads(r["GiftList"]) if r["GiftList"] else []
            for gid in gids:
                if int(gid) in pp_gifts:
                    for k, v in pp_gifts[int(gid)][1].items():
                        items[k] = items.get(k, 0.0) + v
            add_pack(
                f"prepay_{r['ActivityId']}",
                "prepay",
                f"Witching Pact / Pre-Pay #{r['ActivityId']}",
                usd,
                items,
                cadence="event",
                note=f"Includes {len(gids)} seasonal bonus gift milestones",
                buy_limit=1,
            )

        # 9. Timer / Limited-Time Trigger Packs (TbLimitedTimeGiftPayItemInfo, deduplicated)
        seen_lt = set()
        for r in db.execute("SELECT Id, MoneyCostId, Awards, SuperValue FROM TbLimitedTimeGiftPayItemInfo ORDER BY Id"):
            usd = prices.get(int(r["MoneyCostId"]))
            items = _parse_award(r["Awards"])
            if not usd or not items:
                continue
            sig = (round(usd, 2), tuple(sorted(items.items())))
            if sig in seen_lt:
                continue
            seen_lt.add(sig)
            sv = int(r["SuperValue"] or 0)
            note = f"In-game tag: {sv}% value" if sv > 0 else "Milestone trigger timer pack"
            add_pack(f"timer_{r['Id']}", "timer", f"Timer Pack #{r['Id']}", usd, items, cadence="once", note=note, buy_limit=1)

        # 10. Accumulated Top-Up Milestones (TbAccumulatedPayAwardInfo; USD is in cents)
        acc_rows = db.execute("SELECT Level, StartValueRequire, CoreAward, SubAwards, IsBigLevel FROM TbAccumulatedPayAwardInfo ORDER BY Level").fetchall()
        for r in acc_rows:
            req = json.loads(r["StartValueRequire"]) if r["StartValueRequire"] else {}
            usd = float(req.get("USD", 0.0)) / 100.0
            if usd <= 0:
                continue
            items = _parse_award(r["CoreAward"])
            for k, v in _parse_award(r["SubAwards"]).items():
                items[k] = items.get(k, 0.0) + v
            lv = int(r["Level"])
            special = " · Contains Vitality Elixir (61311)!" if 61311 in items else (" · Vitality Elixir Shards (63311)" if 63311 in items else "")
            add_pack(
                f"accum_{lv}",
                "milestone",
                f"Cumulative Top-Up Lv {lv} (${usd:,.0f} total)",
                usd,
                items,
                cadence="milestone",
                note=f"Lifetime spend tier{special}",
                buy_limit=1,
            )
    finally:
        db.close()

    # Deduplicate exact (category, cadence, name, usd, dawn_equiv) & sort by value per USD
    seen = set()
    unique = []
    for p in sorted(packs, key=lambda x: (-x["dawn_per_usd"], x["usd"])):
        key = (p["category"], p["cadence"], p["name"], p["usd"], p["dawn_equiv"])
        if key not in seen:
            seen.add(key)
            unique.append(p)

    payload = {
        "source": "TbPeriodicCardPayInfo / TbBattlePassInfo / TbActivityGrowthFundInfo / TbDirectPayInfo / TbDailyPayGiftInfo / TbActivityPayGiftInfo / TbFirstPayAwardInfo / TbActivityPrePayInfo / TbLimitedTimeGiftPayItemInfo / TbAccumulatedPayAwardInfo / TbMoneyCostInfo",
        "valuation_note": "Items valued at Day-15->618 LP Max Walk-Away Dawnium/unit (Dawnium=1, Luminium=1 min; unpriced items=0)",
        "count": len(unique),
        "packs": unique,
    }
    OUT_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"wrote {OUT_PATH} ({len(unique)} unique packs)")
    print("\nTop 12 packs by Dawnium-equiv / USD:")
    for p in unique[:12]:
        print(f"  ${p['usd']:5.2f} | {p['dawn_per_usd']:7.1f} D/$ | {p['dawn_equiv']:8.1f} D | [{p['category']:5s}/{p['cadence']:8s}] {p['name']}")


if __name__ == "__main__":
    main()
