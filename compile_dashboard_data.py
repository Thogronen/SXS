"""Compile all region tier_list.json files into one consolidated dataset for the HTML dashboard."""
import json, os

RULES = r"sim_port\rules"
REGIONS = {
    "out_region_11_2":   "11:2",
    "out_region_11_2_v2":"11:2_v2",
    "out_region_11_51":  "11:51",
    "out_region_11_55":  "11:55",
    "out_region_11_59":  "11:59",
    "out_region_11_59_v2":"11:59_v2",
    "out_region_11_60":  "11:60",
    "out_region_11_62":  "11:62",
    "out_region_11_63":  "11:63",
    "out_region_11_64":  "11:64",
    "out_region_11_69":  "11:69",
    "out_region_11_70":  "11:70",
    "out_region_11_75":  "11:75",
    "out_region_12_5":   "12:5",
    "out_region_12_6":   "12:6",
    "out_region_12_8":   "12:8",
    "out_region_12_9":   "12:9",
    "out_region_12_10":  "12:10",
    "out_region_12_11":  "12:11",
    "out_region_12_12":  "12:12",
}
CLASS_NAME = {"Fashi": "Mage", "Doushi": "Sorcerer", "Shushi": "Sage"}
CLASS_SHORT = {"Fashi": "Mage", "Doushi": "Sorc.", "Shushi": "Sage"}

# Load region metadata
region_list = json.load(open(r"sim_port\data\region_list.json", encoding="utf-8"))

data = {"meta": {"generated": "2026-12-20", "classes": CLASS_NAME,
                 "charms_default": None, "charm_pool": None},
        "classes": {},
        "regions": {}}

for dname, rkey in REGIONS.items():
    path = os.path.join(RULES, dname, "tier_list.json")
    if not os.path.exists(path):
        print(f"SKIP (no tier_list.json): {dname}")
        continue
    j = json.load(open(path, encoding="utf-8"))
    if data["meta"]["charms_default"] is None:
        data["meta"]["charms_default"] = j["meta"]["charms_default"]
        data["meta"]["charm_pool"] = j["meta"]["charm_pool"]

    rmeta = region_list.get(rkey, {})
    region_entry = {
        "key": rkey,
        "name": rmeta.get("name", rkey),
        "recommended_cr": rmeta.get("recommended_cr"),
        "level": rmeta.get("level"),
        "tag": rmeta.get("tag", "Main"),
    }
    data["regions"][rkey] = region_entry

    for cls in ["Fashi", "Doushi", "Shushi"]:
        cj = j["classes"][cls]
        entry = {"name": CLASS_NAME[cls], "short": CLASS_SHORT[cls], "region": rkey, "levels": {}}
        for levkey, lev in cj["levels"].items():
            rank, pen = levkey.split("|")
            rank, pen = int(rank), float(pen)
            entry["levels"].setdefault(rank, {})[pen] = {}
            for grp in ["packs", "bosses", "shielded"]:
                g = lev["groups"][grp]
                entry["levels"][rank][pen][grp] = {
                    "screen_best": g["screen_best"],
                    "n_sets": g["n_sets"],
                    "skills": g.get("skills", []),
                    "builds": g["builds"],
                    "styles": g["styles"],
                }
        data["classes"].setdefault(cls, {})[rkey] = entry

json.dump(data, open("tier_dashboard_data.json", "w"), indent=1)
print(f"compiled {len(data['classes'])} classes, {len(data['regions'])} regions")
for cls, regs in data["classes"].items():
    print(f"  {CLASS_NAME[cls]}: {list(regs.keys())}")
