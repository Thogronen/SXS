"""Gear supply decode: sources of gear materials/gems and melt-down yields.
Reads data/sxs.db READ-ONLY. Writes data/gear_supply_sources.csv and data/gear_recycle_yields.csv,
prints a needs summary (upgrade + bless cost by rank cap) for notes/gear_supply.md.
Run: python scripts\\gear_supply.py
"""
import csv, json, os, sqlite3, sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "data", "sxs.db")
con = sqlite3.connect("file:" + DB.replace("\\", "/") + "?mode=ro", uri=True)
con.row_factory = sqlite3.Row


def q(sql, *a):
    return con.execute(sql, a).fetchall()


# ---- in-game names
names = {}
with open(os.path.join(ROOT, "data", "game_names.csv"), encoding="utf-8-sig") as f:
    for r in csv.DictReader(f):
        names[(r["group"], r["file_name"])] = r["game_name"]
qual = lambda x: names.get(("quality", x), x)
rank_name = lambda x: names.get(("rank", x), x)
RANK_BASE = {"Norank": "Newcomer", "Blackiron": "Apprentice", "Bronze": "Elite", "Silver": "Expert",
             "Gold": "Champion", "Saint": "Master", "Legend": "Paragon", "Angel": "Saint",
             "Godtouched1": "Ethereal I"}

item_name = {r["id"]: r["name"] for r in q("select id,name from items")}
iname = lambda i: item_name.get(int(i), str(i))

# ---- 1. recycle yields
equip = {r["ClassId"]: r for r in q("select ClassId,Rank,Level,SuitId from TbEquipInfo")}
rows = q("select ClassId,Name_en,ItemType,Quality,Rank,LimitRank,RecycleReward,RecycleGroupCount from TbItemInfo "
         "where RecycleReward is not null and RecycleReward not in ('','null','{}','[]')")
out = []
for r in rows:
    try:
        rw = json.loads(r["RecycleReward"])
    except Exception:
        continue
    e = equip.get(r["ClassId"])
    out.append({
        "item_id": r["ClassId"], "item_name": r["Name_en"], "item_type": r["ItemType"],
        "quality": qual(r["Quality"]), "limit_rank": (RANK_BASE.get(r["LimitRank"].rstrip("0123456789_"), r["LimitRank"]) if e and r["LimitRank"] else ""),
        "equip_level": e["Level"] if e else "", "is_equipment": int(e is not None),
        "group_count": r["RecycleGroupCount"] or 1,
        "yield_ids": ";".join(rw.keys()),
        "yield_names": ";".join(iname(k) for k in rw),
        "yield_amounts": ";".join(str(v) for v in rw.values()),
        "tag": "table-verified (TbItemInfo.RecycleReward); formula yield x floor(count/group_count) code-verified (DecomposePreviewContent)",
    })
with open(os.path.join(ROOT, "data", "gear_recycle_yields.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
    w.writeheader(); w.writerows(out)

# ---- 2. sources of gear materials, gems, shards, gear
gems = [r["ClassId"] for r in q("select i.ClassId from TbItemInfo i join TbGemPartInfo g on g.ClassId=i.ClassId "
                                "where i.Name_en<>'DNT'")]
shards = [r["ClassId"] for r in q("select ClassId from TbItemInfo where ItemType='CommonEquipPiece'")]
boxes = [6450, 6451, 6452, 6453, 6454, 51001, 51002, 51003, 51004, 51005]
mats = [41300, 41301, 41302, 900, 901, 903]
equip_ids = [r["ClassId"] for r in q("select ClassId from TbEquipInfo")]
groups = {"material": mats, "shard": shards, "gem": gems, "gem_box": boxes}

task_cat = {r["ClassId"]: (r["TaskType"], r["RefreshType"]) for r in q("select ClassId,TaskType,RefreshType from TbTaskInfo")}
stage_cat = {r["Id"]: r["Type"] for r in q("select Id,Type from TbStageInfo")}


def subkind(table, row_id):
    try:
        k = int(row_id)
    except Exception:
        return ""
    if table == "TbTaskInfo" and k in task_cat:
        return "%s/%s" % task_cat[k]
    if table == "TbStageInfo" and k in stage_cat:
        return stage_cat[k]
    return ""


POOLS = ("TbRewardRuleInfo", "TbRandomRewardInfo")


def collect(ids, label):
    agg = defaultdict(lambda: {"n": 0, "lo": None, "hi": None, "ex": []})
    ph = ",".join("?" * len(ids))
    for r in q("select item_id,source_table,row_id,role,amount_min,amount_max,note from item_flows "
               "where item_id in (%s)" % ph, *ids):
        key = (label, r["item_id"], r["source_table"], r["role"], subkind(r["source_table"], r["row_id"]))
        a = agg[key]
        a["n"] += 1
        lo = r["amount_min"]; hi = r["amount_max"] if r["amount_max"] is not None else lo
        if lo is not None:
            a["lo"] = lo if a["lo"] is None else min(a["lo"], lo)
            a["hi"] = hi if a["hi"] is None else max(a["hi"], hi)
        if len(a["ex"]) < 3:
            a["ex"].append("%s:%s" % (r["row_id"], (r["note"] or "")[:40]))
    return agg


def tagfor(table, role, sub):
    if table in POOLS:
        return "pool row (not an independent source; see referrers)"
    if table == "TbItemInfo":
        return "table-verified (melt-down yield of another item)"
    if role in ("shop_good",):
        return "table-verified (shop; refresh/limit in TbShopGoodsInfo)"
    if "SevenDay" in sub or table in ("TbStepAwardInfo",):
        return "table-verified; milestone, see milestones note"
    return "table-verified"


recs = []
for label, ids in groups.items():
    for key, a in collect(ids, label).items():
        label_, iid, table, role, sub = key
        recs.append({"category": label_, "item_id": iid, "item_name": iname(iid), "source_table": table,
                     "role": role, "subkind": sub, "n_rows": a["n"],
                     "amount_min": a["lo"], "amount_max": a["hi"], "examples": " | ".join(a["ex"]),
                     "tag": tagfor(table, role, sub)})
# gear pieces: aggregate per source table x quality (13k rows otherwise)
qmap = {r["ClassId"]: r["Quality"] for r in q("select ClassId,Quality from TbItemInfo where ItemType in "
        "('Sword','Wand','Helmet','Clothes','Boot','Glove','Book','Ball','Shield')")}
agg = defaultdict(lambda: [0, set()])
for r in q("select item_id,source_table,role from item_flows"):
    if r["item_id"] in qmap:
        k = (r["source_table"], r["role"], qual(qmap[r["item_id"]]))
        agg[k][0] += 1; agg[k][1].add(r["item_id"])
for (t, role, ql), (n, s) in agg.items():
    recs.append({"category": "gear_piece", "item_id": "", "item_name": "all %s equipment" % ql, "source_table": t,
                 "role": role, "subkind": "", "n_rows": n, "amount_min": 1, "amount_max": 1,
                 "examples": "%d distinct pieces" % len(s), "tag": tagfor(t, role, "")})
recs.sort(key=lambda r: (r["category"], str(r["item_id"]), -r["n_rows"]))
with open(os.path.join(ROOT, "data", "gear_supply_sources.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(recs[0].keys()))
    w.writeheader(); w.writerows(recs)

# ---- 3. needs by rank cap (upgrade + bless)
CAP = [("Elite", 70), ("Expert", 100), ("Champion", 130), ("Master", 160), ("Paragon", 190), ("Saint", 220), ("Ethereal", 250)]
up = {}
for r in q("select UpgradeLevel,Items from TbEquipUpgradeMatInfo"):
    up[r["UpgradeLevel"]] = json.loads(r["Items"])
print("Cumulative one slot (x5 slots; Off-Hand included = 5 slots in notes) Raw/Refined/Rolla to + cap")
for nm, cap in CAP:
    t = defaultdict(int)
    for lv in range(1, cap + 1):
        for k, v in up.get(lv, {}).items():
            t[k] += v
    print(nm, cap, "raw", t["41300"], "refined", t["41301"], "rolla", t["1"])
# first level costing refined and the 29/30 detail
for lv in (25, 29, 30, 35):
    print("level", lv, up.get(lv))
print("levels with refined:", [lv for lv in sorted(up) if "41301" in up[lv]][:12])
print("Bless refined per level (Silver weapon):")
bl = [(r["BlessLevel"], json.loads(r["Items"])) for r in
      q("select BlessLevel,Items from TbEquipUpgradeBlessMatInfo where Rank='Silver' and EquipPoses like '%Weapon%' order by BlessLevel")]
print([b for b, i in bl if "41301" in i][:12], "of", len(bl))
for rk in ("Silver", "Gold", "Saint", "Legend", "Angel", "Godtouched1"):
    tot = defaultdict(int)
    for r in q("select Items from TbEquipUpgradeBlessMatInfo where Rank=? and EquipPoses like '%Weapon%'", rk):
        for k, v in json.loads(r["Items"]).items():
            tot[k] += v
    print(rk, "bless 1-300 one slot", dict(tot))
print("rows:", len(out), "recycle;", len(recs), "source rows")

# ---- 4. gem merge cost table (code: GemMergeManager, PlayerGemDataExt; AllRequireCount = RequireCount + 1)
mg = {r["Rank"]: r for r in q("select Rank,RequireCount,NeedMaterialRank,BaseRate,PercentMininum from TbGemMergeInfo")}
cost = {1: 1.0}          # T1-gem equivalents to hold one gem of tier t
rowsg = []
for t in range(2, 16):
    m = mg[t]; feeder = m["NeedMaterialRank"]; n = m["RequireCount"]
    p = (m["BaseRate"] or 10000) / 10000.0
    pity = m["PercentMininum"] if m["BaseRate"] < 10000 else 0
    attempts = sum((1 - p) ** k for k in range(0, pity + 1)) if p < 1 else 1.0
    # Explode = main gem kept, feeders lost (GetItemIdByMergeResult -> GetCurRankItemId; UI text "Secondary materials will be lost")
    cost[t] = cost[t - 1] + n * cost[feeder] * attempts
    rowsg.append({"tier": t, "main_gem": "T%d" % (t - 1), "feeder_count": n, "feeder_tier": "T%d" % feeder,
                  "base_chance_pct": round(p * 100, 1), "misses_for_guarantee": pity,
                  "expected_attempts": round(attempts, 2), "t1_equivalents_one_gem": round(cost[t], 1),
                  "tag": "table+code+UI-text verified: failure keeps main gem, loses feeders; pity (furnace charge) needs the story unlock: assumed"})
with open(os.path.join(ROOT, "data", "gear_gem_costs.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rowsg[0].keys())); w.writeheader(); w.writerows(rowsg)
for r in rowsg:
    print("gem T%d: %s" % (r["tier"], r))
