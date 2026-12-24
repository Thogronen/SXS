"""Export a unified Auction House & Trading Post reference table for players & UI.

  python scripts/export_market_guide_table.py

Writes:
  - data/market_guide_table.csv -> decoded_market_guide_table in data/sxs.db
Covers all non-obsolete Trading Post items + all 63 Auction House recipes.
"""
import csv
import os
import sqlite3

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT, "data", "sxs.db")
OUT_CSV = os.path.join(ROOT, "data", "market_guide_table.csv")
RECIPES_CSV = os.path.join(ROOT, "data", "recipe_sources.csv")
DISHES_CSV = os.path.join(ROOT, "data", "dish_values.csv")

MAP_TO_ISLAND = {
    "11": "Verdantglade",
    "12": "Cinder Ridge",
    "13": "Aqualis",
    "14": "Loong Haven",
    "17": "Aethyris",
    "19": "Harpadia",
    "21": "Ignis",
    "23": "Aeperis",
}


def island_from_dish_id(did: int) -> str:
    if 7550 <= did <= 7599: return "Verdantglade"
    if 7600 <= did <= 7649: return "Cinder Ridge"
    if 7650 <= did <= 7699: return "Aqualis"
    if 7700 <= did <= 7749: return "Loong Haven"
    if 7750 <= did <= 7799: return "Aethyris"
    if 7800 <= did <= 7849: return "Harpadia"
    if 7850 <= did <= 7899: return "Ignis"
    if 7900 <= did <= 7949: return "Aeperis"
    return "All Islands"


def island_from_days(days: int) -> str:
    if days <= 0: return "Verdantglade"
    if days < 12: return "Cinder Ridge"
    if days < 47: return "Aqualis"
    if days < 114: return "Loong Haven"
    if days < 215: return "Aethyris"
    if days < 316: return "Harpadia"
    if days < 417: return "Ignis"
    return "Aeperis"


def load_csv_map(path: str, key_col: str) -> dict[str, dict]:
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as f:
        return {r[key_col]: r for r in csv.DictReader(f)}


def main():
    ro = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    items = {int(cid): (name, qual) for cid, name, qual in ro.execute("SELECT id, name, quality FROM items")}

    recipes = load_csv_map(RECIPES_CSV, "recipe_id")
    dishes = load_csv_map(DISHES_CSV, "dish_id")
    dishes_by_name = {d["dish"]: d for d in dishes.values()} if dishes else {}

    # Market catalog already has roll weights & 20-shard recycle values
    mcat_rows = list(ro.execute("SELECT * FROM decoded_market_catalog"))
    mcat_cols = [d[0] for d in ro.execute("SELECT * FROM decoded_market_catalog LIMIT 0").description]
    mcat = [dict(zip(mcat_cols, r)) for r in mcat_rows]

    rows = []

    # 1. All Trading Post non-obsolete items
    for m in mcat:
        sec = m["Section"]
        name = m["Name"]
        qual = m["Quality"]
        std = int(m["StandardPrice"] or 0)
        lo = int(m["MinPrice"] or 0)
        hi = int(m["MaxPrice"] or 0)
        lot = int(m["LotSize"] or 1)
        buy_cur = m["BuyerCurrency"]
        sell_cur = m["SellerCurrency"]
        alt_source = ""
        verdict = ""
        why = ""
        max_buy_1to1 = ""
        island = "All Islands"
        stage_gate = "All stages"
        net_at_std = round(std * 0.9, 1)
        days_lim = int(m["DaysLimit"] or 0)

        if sec == "CommonEquipPiece":
            rec_max = float(m["Recycle20NetAtMax"] or 0)
            island = island_from_days(days_lim)
            stage_gate = f"Day {days_lim}+ (Rank-locked '=')"
            alt_source = f"Daily Dungeons / Recycle (20 sh = {rec_max:.0f} D net at max)"
            verdict = "Sell at ceiling"
            why = f"Pinned demand sells near max ({hi}/10). Merge only for a needed upgrade; recycle floor for junk pieces = {rec_max:.0f} Lum"
            max_buy_1to1 = int(rec_max)
        elif sec == "Cooking":
            d = dishes_by_name.get(name)
            did = int(d["dish_id"]) if d else int(m["ItemId"])
            island = island_from_dish_id(did)
            stage_gate = f"{island} recipes" if island != "All Islands" else "All stages"
            stat = f"+{d['pct_per_use']}% {d['stat']}/use" if d else "Permanent/buff dish"
            ing_val = d["ingredient_value_dawnium"] if d else ""
            alt_source = f"Cook ({ing_val} D ingredients)" if ing_val else "Cook"
            verdict = "Eat 1-10, sell surplus"
            why = f"{stat}. First 10 eaten = 100% eff. (50% for 11-30). Selling beats raw ingredients above ~{ing_val or 450} D"
        elif sec == "CookingMaterial":
            stage_gate = "All stages"
            alt_source = "Map gather / Commissions / Region shops"
            verdict = "Buy missing / hold low"
            why = f"Band {lo}-{hi} (std {std}). Buy missing ones at/below {std}; avoid selling near {lo} (cooking captures up to 3x std)"
        elif sec == "AppendAppearance" or sec == "GiftBox":
            alt_source = "Drops / Events"
            verdict = "Skip buying / sell drops"
            why = f"Buying {std} Lum -> {net_at_std:.0f} D net (0.9x) loses vs direct 1:1 convert. Sell unneeded drops"
        elif sec == "PetAbilityFood":
            alt_source = "Guild farms (Garden / Roost / Sheepfold)"
            verdict = "Buy if short / sell surplus"
            why = f"Legendary aptitude food ({name}): band {lo}-{hi} (std {std} D). Saves Guild Tokens on farm plots"
        elif sec == "Gem":
            stage_gate = "Lv 100+ (Gem merge)"
            alt_source = "Gem merge / Dungeons"
            verdict = "Check price vs std"
            why = f"T5 Purple gem: band {lo}-{hi} (std {std} D). Buy only below std if filling an open socket"
        else:
            alt_source = "See item sources"
            verdict = "Check price vs std"
            why = f"Band {lo}-{hi} (std {std})"

        rows.append({
            "Market": "Trading Post",
            "Category": sec,
            "Island": island,
            "StageGate": stage_gate,
            "ItemId": m["ItemId"],
            "Name": name,
            "Quality": qual,
            "BuyerCurrency": buy_cur,
            "SellerCurrency": sell_cur,
            "LotSize": lot,
            "MinPrice": lo,
            "StandardPrice": std,
            "MaxPrice": hi,
            "NetAtStd": net_at_std,
            "MaxBidBeat1to1": max_buy_1to1,
            "AltSource": alt_source,
            "Verdict": verdict,
            "Why": why,
        })

    # 2. All Auction House cooking recipes
    for cid, start_p in ro.execute("SELECT ClassId, Price FROM TbAuctionGoodsInfo WHERE ClassId BETWEEN 7000 AND 7500 ORDER BY ClassId"):
        iname, qual = items.get(int(cid), (f"Recipe {cid}", ""))
        rec = recipes.get(str(cid), {})
        shop_p = rec.get("shop_price", "")
        comm_pct = rec.get("odds_per_commission_pct", "")
        map_gate = rec.get("shop_map_class_gate", "")
        island = MAP_TO_ISLAND.get(map_gate, "Verdantglade" if qual in ("Orange", "Gold") else "All Islands")
        stage_gate = f"Map {map_gate} ({island})" if map_gate else (f"{island} (ungated)" if qual in ("Orange", "Gold") else "All stages")

        if qual == "Orange":
            alt = f"Mysterious Merchant {shop_p or 800} D / Comm {comm_pct or '12.5'}%"
            verdict = "Skip near 800"
            why = f"Free {comm_pct or '12.5'}% commission drop & {shop_p or 800} D shop price. Below 500 Lum only if wanted now (500 Lum flips to ~2,700 D via junk gear)"
        elif qual == "Gold":
            alt = f"Mysterious Merchant {shop_p or '2400/4800'} D (no free drop)"
            verdict = "Bid below shop"
            why = f"No free commission drop — only in Mysterious Merchant/town shop for {shop_p or '2400/4800'} D. Good deal well below {shop_p or 'shop price'} Lum"
        else:
            alt = "Region shop 600 region currency"
            verdict = "Skip"
            why = "Unlimited in region shop for 600 region currency — never spend Luminium"

        rows.append({
            "Market": "Auction House",
            "Category": "CookingRecipe",
            "Island": island,
            "StageGate": stage_gate,
            "ItemId": cid,
            "Name": iname,
            "Quality": qual,
            "BuyerCurrency": "Luminium",
            "SellerCurrency": "Dawnium",
            "LotSize": 1,
            "MinPrice": start_p,
            "StandardPrice": shop_p or start_p,
            "MaxPrice": 999999,
            "NetAtStd": "",
            "MaxBidBeat1to1": "",
            "AltSource": alt,
            "Verdict": verdict,
            "Why": why,
        })

    ro.close()

    cols = list(rows[0].keys())
    with open(OUT_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)

    rw = sqlite3.connect(DB_PATH)
    rw.execute('DROP TABLE IF EXISTS "decoded_market_guide_table"')
    rw.execute('CREATE TABLE "decoded_market_guide_table" (' + ", ".join(f'"{c}" TEXT' for c in cols) + ")")
    rw.executemany(
        'INSERT INTO "decoded_market_guide_table" VALUES (' + ", ".join("?" for _ in cols) + ")",
        [tuple("" if r[c] is None else str(r[c]) for c in cols) for r in rows],
    )
    rw.commit()
    rw.close()

    print(f"wrote {OUT_CSV} ({len(rows)} rows) -> decoded_market_guide_table")


if __name__ == "__main__":
    main()
