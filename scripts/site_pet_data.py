"""Write the hashed pet data bundle for site/: site/public/data/pets.<hash>.json and update manifest.json.

  python scripts/site_pet_data.py

Reads data/pet_scenarios.csv, sim_port/data/pet_stats.json, and reuses icon/region metadata from notes/pet_app.html.
"""
import csv
import datetime
import glob
import hashlib
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "site", "public", "data")
CSV_PATH = os.path.join(ROOT, "data", "pet_scenarios.csv")
PET_STATS_JSON = os.path.join(ROOT, "sim_port", "data", "pet_stats.json")
PET_APP_HTML = os.path.join(ROOT, "notes", "pet_app.html")

DAY1 = datetime.date(2026, 12, 12)
SEASON_START = {2: 47, 3: 114, 4: 215}
GATES = {
    "Kels": ("Arena Shop (7,000 tok / 10 sh)", "Cinder Ridge R1 cleared", "Week 1 (~3 wks)", True),
    "Nyxarchon": ("Crystal Shop (60 cr)", "Lv 50 + Fruit Tree 2", "Week 1 once Lv 50", True),
    "Aegiswing": ("Crystal Shop (60 cr)", "Lv 50 + Fruit Tree 2", "Week 1 once Lv 50", True),
    "Pandarial": ("Crystal Shop (60 cr)", "Cond 523: Season 2, Day 45", f"Day {SEASON_START[2]+45} ({(DAY1 + datetime.timedelta(days=SEASON_START[2]+44)).isoformat()}) [A]", False),
    "Prismora": ("Crystal Shop (60 cr)", "Cond 531: Season 3, Day 45", f"Day {SEASON_START[3]+45} ({(DAY1 + datetime.timedelta(days=SEASON_START[3]+44)).isoformat()}) [A]", False),
    "Hexitty": ("Crystal Shop (60 cr)", "Cond 532: Season 4, Day 45", f"Day {SEASON_START[4]+45} ({(DAY1 + datetime.timedelta(days=SEASON_START[4]+44)).isoformat()}) [A]", False),
    "Mumpkin": ("Event (Halloween)", "Ended event", "Event rerun unknown", False),
    "Cabbage Dog": ("Event (Vegetable Dog)", "Ended event", "Event rerun unknown", False),
    "Luminarch Steed": ("Event (Festival)", "Ended event", "Event rerun unknown", False),
    "Brave Duck": ("Event (May Day)", "JP release only", "Future event", False),
    "Chomusuke": ("Event (Spring)", "JP release only", "Future event", False),
}

SHORT_GATE = {
    "Kels": "Arena Shop",
    "Nyxarchon": "Shop Open",
    "Aegiswing": "Shop Open",
    "Pandarial": "S2 D45 [A]",
    "Prismora": "S3 D45 [A]",
    "Hexitty": "S4 D45 [A]",
    "Mumpkin": "Event (Ended)",
    "Cabbage Dog": "Event (Ended)",
    "Luminarch Steed": "Event (Ended)",
    "Brave Duck": "Event (Future)",
    "Chomusuke": "Event (Future)",
}


def load_pet_app_data():
    html = open(PET_APP_HTML, encoding="utf-8").read()
    m = re.search(r'<script id="data" type="application/json">(.*?)</script>', html, flags=re.S)
    return json.loads(m.group(1)) if m else {}


def main():
    import release_gate; release_gate.require_public_tree()
    app_data = load_pet_app_data()
    icons = (app_data.get("icons") or {}).get("pet") or {}
    regions = [
        {"name": r["name"], "ranks": r["ranks"], "caps": r["caps"], "day": r["day"], "date": r["date"]}
        for r in app_data.get("regions", [])
    ]
    pet_meta = {p["name"]: p for p in app_data.get("pets", [])}

    raw_stats = json.load(open(PET_STATS_JSON, encoding="utf-8"))
    pets = []
    q_map = {"Gold": "Mythic", "Orange": "Legendary", "Purple": "Epic"}
    for s in raw_stats:
        name = s["name"]
        if name.startswith("DNT"):
            continue
        meta = pet_meta.get(name, {})
        q = q_map.get(s["quality"], s["quality"])
        gate_info = GATES.get(name)
        pets.append({
            "name": name,
            "quality": q,
            "role": s["role"],
            "atk50": s["atk_lv50"],
            "hp50": s["hp_lv50"],
            "skill": meta.get("skill", ""),
            "text": meta.get("text", ""),
            "plot": meta.get("plot", ""),
            "shards": meta.get("shards", 60 if q == "Legendary" else (120 if q == "Mythic" else 30)),
            "icon": icons.get(name, ""),
            "gate": SHORT_GATE.get(name, "Chest / Shop"),
            "where": gate_info[0] if gate_info else "Fantomon Chest / Crystal Shop",
            "condition": gate_info[1] if gate_info else "Lv 50 + Fruit Tree 2",
            "when": gate_info[2] if gate_info else "Week 1 once Lv 50",
            "week1": gate_info[3] if gate_info else True,
        })
    # Ensure Brave Duck is included even if pet_stats.json used an alternate name
    if not any(p["name"] == "Brave Duck" for p in pets) and "Brave Duck" in pet_meta:
        meta = pet_meta["Brave Duck"]
        pets.append({
            "name": "Brave Duck",
            "quality": meta.get("quality", "Legendary"),
            "role": meta.get("type", "Attacker"),
            "atk50": 350,
            "hp50": 1750,
            "skill": meta.get("skill", ""),
            "text": meta.get("text", ""),
            "plot": meta.get("plot", ""),
            "shards": meta.get("shards", 60),
            "icon": icons.get("Brave Duck", ""),
            "gate": "Event (Future)",
            "where": "Event (May Day)",
            "condition": "JP release only",
            "when": "Future event",
            "week1": False,
        })

    pets.sort(key=lambda x: (-x["atk50"], x["name"]))

    scenarios = []
    for r in csv.DictReader(open(CSV_PATH, encoding="utf-8")):
        scenarios.append({
            "cls": r["Class"],
            "scen": r["Scenario"],
            "rank": int(r["Rank"]),
            "tier": r["Tier"],
            "pet": r["Pet"],
            "score": float(r["Score"]),
            "fast": float(r["FasterPct"]),
            "long": float(r["LongerPct"]),
        })

    # Include fallback baseline scores from pet_model for pets not yet in pet_scenarios.csv
    model_by_class = ((app_data.get("model") or {}).get("by_class") or {})
    cls_map = {"Fashi": "Mage", "Zhanshi": "Warrior", "Shushi": "Sorcerer", "Xianzhe": "Sage"}
    have_pairs = {(s["cls"], s["pet"]) for s in scenarios}
    fallback_scores = []
    for k, cname in cls_map.items():
        res = (model_by_class.get(k) or {}).get("res") or {}
        for pname, vals in res.items():
            if (cname, pname) not in have_pairs and isinstance(vals, list) and len(vals) >= 3:
                fallback_scores.append({
                    "cls": cname,
                    "pet": pname,
                    "fast": float(vals[0]),
                    "long": float(vals[1]),
                    "score": float(vals[2]),
                })

    bundle = {
        "day1": DAY1.isoformat(),
        "regions": regions,
        "pets": pets,
        "scenarios": scenarios,
        "fallback": fallback_scores,
        "econ": {
            "chest": {
                "whole_legendary": "2.0%",
                "shards_legendary": "13.3% (3 shards)",
                "whole_epic": "6.4%",
                "shards_epic": "8.0% (3 shards)",
                "crystal": "12.0% (1 crystal)",
            },
            "sources": [
                ["Arena Shop", "Kels x10 shards: 7,000 tok (2/wk) · Bond Trinket: 1,600 tok (2/wk)", "Cinder Ridge R1"],
                ["Guild Shop", "Bond Trinket: 400 Guild Tokens (stock grows with Shop lv)", "Guild lv 15"],
                ["Vault Shop", "Bond Trinket: 160 Dawnium (~1/3 days chance)", "Vendor Booth"],
                ["Crystal Shop", "Legendary: 18 cr · Mythic: 60 cr · Universal Epic: 1 cr (15 sh)", "Lv 50 + Fruit Tree 2"],
            ],
        },
    }

    blob = json.dumps(bundle, separators=(",", ":")).encode("utf-8")
    name = f"pets.{hashlib.sha256(blob).hexdigest()[:10]}.json"
    os.makedirs(OUT, exist_ok=True)
    for old in glob.glob(os.path.join(OUT, "pets.*.json")):
        os.remove(old)
    with open(os.path.join(OUT, name), "wb") as f:
        f.write(blob)

    mpath = os.path.join(OUT, "manifest.json")
    manifest = json.load(open(mpath, encoding="utf-8")) if os.path.exists(mpath) else {}
    manifest["pets"] = name
    with open(mpath, "w", encoding="utf-8") as f:
        json.dump(manifest, f)

    print(f"wrote {name} ({round(len(blob)/1024, 1)} KB) — {len(pets)} pets, {len(scenarios)} scenario rows, {len(fallback_scores)} fallback rows")


if __name__ == "__main__":
    main()
