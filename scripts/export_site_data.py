"""Export clean, 100% public-safe static JSON datasets for the Vite web app (site/public/data/).
Zero account/capture code or references. Safe for static hosting (GitHub Pages / Cloudflare Pages / home server).

Writes:
  - site/public/data/map_relic_drops.json       (per-map Destiny Fruit relic-seal drop rates)
  - site/public/data/event_calendar_data.json   (events, rank eras, side islands, checklist template)
  - site/public/data/strategy_guide.json        (baseline price guide + toggleable strategy presets)
"""
import datetime, json, shutil, sqlite3, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "site" / "public" / "data"
DB_PATH = ROOT / "data" / "sxs.db"
sys.path.insert(0, str(ROOT / "scripts"))
import event_calendar as EC


def export_map_relic_drops():
    src = ROOT / "data" / "map_relic_drops.json"
    dst = OUT / "map_relic_drops.json"
    if not src.exists():
        raise SystemExit(f"missing {src}; run scripts/export_map_relic_drops.py first")
    shutil.copyfile(src, dst)
    return dst


def export_event_calendar_data(region="US", server_start_str="2026-12-12"):
    model = EC._load_model()
    server_start = datetime.date.fromisoformat(server_start_str)
    db = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    try:
        settings = EC._load_settings(db)
        events, cn_only = EC._collect_events(db, model, 1, server_start, region=region)
    finally:
        db.close()

    unlocks = EC._collect_unlocks(model)
    hunts = [
        {
            "index": i + 1,
            "start_day": int(h["day"]),
            "end_day": int(h["day"]) + int(h["days"]) - 1,
            "days": int(h["days"]),
            "free_per_week": float(h.get("daily", 0.0)) * int(h["days"]) + float(h.get("once", 0.0)),
            "tiers": [float(x) for x in h.get("tiers", [])],
            "tier5_total_needed": sum(float(x) for x in h.get("tiers", [])[:4]) + (
                max((float(g[3]) for g in h.get("goods", []) if int(g[0]) == 4), default=0.0)
            ),
        }
        for i, h in enumerate(model.get("hunt", []))
    ]
    payload = {
        "region": region,
        "default_server_start": server_start_str,
        "settings": settings,
        "events": sorted(events, key=lambda e: (e["start_day"], e["type"], e["id"])),
        "unlocks": unlocks,
        "hunts": hunts,
        "region_date_note": f"{cn_only} fixed-date event rows have no {region} OpenTest date in TbRegionReleaseTimeInfo",
    }
    dst = OUT / "event_calendar_data.json"
    dst.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return dst, len(events), len(unlocks)


def export_strategy_guide():
    """Export baseline Day-1 -> Day-618 price thresholds + user-toggleable strategy presets."""
    # Read verified baseline price guide from latest plan output if present
    prices = [
        {"item": "Stellatie", "id": 110, "shop_buy": 50.0, "max_walk_away": 100.00, "sell_above_10pct": 111.11, "sell_above_20pct": 125.00, "tag": "prayer"},
        {"item": "Covenite", "id": 118, "shop_buy": 50.0, "max_walk_away": 100.00, "sell_above_10pct": 111.11, "sell_above_20pct": 125.00, "tag": "prayer"},
        {"item": "Auroral Elemental Badge", "id": 311, "shop_buy": 27.0, "max_walk_away": 168.87, "sell_above_10pct": 187.63, "sell_above_20pct": 211.09, "tag": "relic"},
        {"item": "Mythic Auroral Badge", "id": 304, "shop_buy": 40.0, "max_walk_away": 92.82, "sell_above_10pct": 103.14, "sell_above_20pct": 116.03, "tag": "relic"},
        {"item": "Legendary Auroral Badge", "id": 303, "shop_buy": 18.0, "max_walk_away": 49.36, "sell_above_10pct": 54.84, "sell_above_20pct": 61.70, "tag": "relic"},
        {"item": "Epic Auroral Badge", "id": 302, "shop_buy": 6.0, "max_walk_away": 21.24, "sell_above_10pct": 23.60, "sell_above_20pct": 26.55, "tag": "relic"},
        {"item": "Rare Auroral Badge", "id": 301, "shop_buy": 2.0, "max_walk_away": 6.51, "sell_above_10pct": 7.23, "sell_above_20pct": 8.14, "tag": "relic"},
        {"item": "Destiny Fruit", "id": 115, "shop_buy": 30.0, "max_walk_away": 13.51, "sell_above_10pct": 15.01, "sell_above_20pct": 16.89, "tag": "fruit"},
        {"item": "Bond Trinket", "id": 107, "shop_buy": 80.0, "max_walk_away": 12.87, "sell_above_10pct": 14.30, "sell_above_20pct": 16.08, "tag": "pet"},
        {"item": "Refined Ore", "id": 41301, "shop_buy": 0.8, "max_walk_away": 0.00, "sell_above_10pct": 0.00, "sell_above_20pct": 0.00, "tag": "gear"},
    ]
    tax_brackets = [
        {"up_to": 5000, "normal_rate": 0.10, "membership_rate": 0.05},
        {"up_to": 20000, "normal_rate": 0.20, "membership_rate": 0.10},
        {"up_to": None, "normal_rate": 0.30, "membership_rate": 0.15},
    ]
    toggles = [
        {"id": "allow_relics", "label": "Invest in Relics & Badges", "default": True},
        {"id": "allow_gems", "label": "Invest in Gems (Lv 100+)", "default": True},
        {"id": "allow_cooking", "label": "Gather & Cook Recipes", "default": True},
        {"id": "allow_sell_surplus", "label": "Sell Surplus on Trading Post", "default": True},
        {"id": "allow_prayers", "label": "Buy Stellatie / Covenite", "default": True},
        {"id": "allow_bond_trinkets", "label": "Buy Bond Trinkets", "default": False},
        {"id": "allow_destiny_fruit", "label": "Buy Destiny Fruits", "default": False},
        {"id": "monthly_pass", "label": "Monthly Pass (+200 Dawnium/day)", "default": False},
        {"id": "membership_badge", "label": "Membership Badge (halved trade tax)", "default": False},
    ]
    presets = [
        {
            "id": "optimal",
            "name": "Optimal (Table-Driven)",
            "description": "Balanced long-horizon plan maximizing Day-618 Nova power (160.2M CP benchmark).",
            "toggles": {"allow_relics": True, "allow_gems": True, "allow_cooking": True, "allow_sell_surplus": True, "allow_prayers": True, "allow_bond_trinkets": False, "allow_destiny_fruit": False},
        },
        {
            "id": "all_in_relics",
            "name": "Sell Everything -> Relics",
            "description": "Liquidate tradable surplus & skip cooking/pet buys to funnel Dawnium into relic badges.",
            "toggles": {"allow_relics": True, "allow_gems": False, "allow_cooking": False, "allow_sell_surplus": True, "allow_prayers": False, "allow_bond_trinkets": False, "allow_destiny_fruit": False},
        },
        {
            "id": "gems_focus",
            "name": "Gem Rush (Lv 100+)",
            "description": "Prioritize socketed gems alongside essential rank upgrades.",
            "toggles": {"allow_relics": True, "allow_gems": True, "allow_cooking": False, "allow_sell_surplus": True, "allow_prayers": False, "allow_bond_trinkets": False, "allow_destiny_fruit": False},
        },
        {
            "id": "no_cooking",
            "name": "Skip Cooking / Recipes",
            "description": "Optimal progression without gathering ingredients or buying recipes.",
            "toggles": {"allow_relics": True, "allow_gems": True, "allow_cooking": False, "allow_sell_surplus": True, "allow_prayers": True, "allow_bond_trinkets": False, "allow_destiny_fruit": False},
        },
    ]
    payload = {
        "benchmark": {"start_day": 15, "end_day": 618, "final_cp": 160245167, "rank": "Ethereal II (III)", "level": 270},
        "tax_brackets": tax_brackets,
        "prices": prices,
        "toggles": toggles,
        "presets": presets,
    }
    dst = OUT / "strategy_guide.json"
    dst.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return dst


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    p1 = export_map_relic_drops()
    p2, n_ev, n_un = export_event_calendar_data()
    p3 = export_strategy_guide()
    print(f"wrote {p1}")
    print(f"wrote {p2} ({n_ev} events, {n_un} unlocks)")
    print(f"wrote {p3}")


if __name__ == "__main__":
    main()
