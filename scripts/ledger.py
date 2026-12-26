# Item flow ledger builder; exec'd by build_db.py (needs: json, re, sqlite3 already imported).
# item_flows(item_id,item_name,source_table,row_id,role,amount_min,amount_max,note)
#   role: reward | drop | shop_good  = item is obtained   (sources)
#         cost | shop_price          = item is spent      (sinks)
#         other                      = referenced, direction unknown (settings, filters, lists)

ROLE_COST = re.compile(r"cost|consume|material|upgradecost|levelup|retrieve|rent|submit|handin|hand_in|donate|price|currenc|exchange|bet", re.I)
ROLE_REWARD = re.compile(r"reward|award|gift|prize|output|collect|bonus|compensat|mail|drop|grant|loot", re.I)
VOCAB = re.compile(r"cost|consume|material|reward|award|gift|prize|item|currenc|output|retrieve|discount|rent|submit|handin|donate|resource|collect|price|upgrade|levelup|items|goods|exchange|bonus|loot", re.I)
NOVOCAB = re.compile(r"weight|scale|propid|suit|ratio|mapgroup|focuscale|probab|percent|limit|times|sort|order|show", re.I)
AMT_KEYS = ("Amount", "Count", "Num", "Number")


def build_ledger(con, tables, keycols, item_en, zh2en):
    cur = con.cursor()
    items = {r["ClassId"]: r for r in tables["TbItemInfo"]}
    def iname(i):
        return item_en.get(i) or zh2en.get(items[i].get("Name")) or items[i].get("Name") or str(i)

    rules = {}   # rule id -> list of rows (an Id can have several rows: alternatives / conditions)
    for r in tables["TbRewardRuleInfo"]: rules.setdefault(r["Id"], []).append(r)
    rands = {r["Id"]: r for r in tables["TbRandomRewardInfo"]}
    cfgs = {r["Id"]: r for r in tables.get("TbRewardConfigInfo", [])}

    out = []  # tuples
    fcache = {}
    def filter_items(r):
        types = r.get("ItemTypes") or []
        if not types: return []
        key = (tuple(types), r.get("Quality"), tuple(r.get("ElementTypes") or []), r.get("Rank"))
        if key not in fcache:
            q = r.get("Quality"); els = r.get("ElementTypes") or []
            fcache[key] = [i for i, x in items.items() if x["ItemType"] in types and (q in (None, "None") or x["Quality"] == q)
                           and (not els or x["ElementType"] in els) and (r.get("Rank", -1) in (-1, None) or x.get("Rank") == r.get("Rank"))]
            if len(fcache[key]) > 800: fcache[key] = []
        return fcache[key]

    def label(t, i, row):
        kc = keycols.get(t)
        if kc and kc in row and keycols_unique(t): return str(row[kc])
        sc = [str(v) for v in row.values() if isinstance(v, (int, str)) and not isinstance(v, bool)][:2]
        return "/".join(sc) if sc else str(i)

    uniq = {}
    def keycols_unique(t):
        return keycols.get(t) is not None

    def role_for(table, path):
        p = path.lower()
        if ROLE_COST.search(p) and not re.search(r"reward|award", p): return "cost"
        if ROLE_REWARD.search(p): return "reward"
        if re.search(r"monster|entity|stage|firework|egg", table, re.I) and "item" not in p: return "drop"
        return "other"

    def add(item, table, rid, role, lo, hi, note):
        if item in items:
            out.append((item, iname(item), table, rid, role, lo, hi, note[:200]))

    # ---- rule / random / config expansion (pools of items)
    def expand_pool(kind, pid, table, rid, role, path):
        if kind == "rule":
            for ri, r in enumerate(rules[pid]):
                ids = r["IdList"]; w = r.get("WeightList") or []; cnt = r.get("CountList") or []
                tw = sum(w) or 1
                alt = f" row{ri+1}/{len(rules[pid])}" if len(rules[pid]) > 1 else ""
                for k, it in enumerate(ids):
                    c = cnt[k] if k < len(cnt) else None
                    p = (r.get("Percent") or 0)
                    wt = w[k] / tw if k < len(w) else None
                    add(it, table, rid, role, c, c, f"{path} via rule {pid}{alt}" + (f" chance={p:g}" if p else "") + (f" pick={wt:.0%}" if wt is not None and len(ids) > 1 else ""))
        elif kind == "rand":
            r = rands[pid]; ids = r["IdList"]; tag = "random pool"
            if not ids:
                ids = filter_items(r); tag = "FILTER pool " + "/".join(r.get("ItemTypes") or []) + " " + str(r.get("Quality"))
            for it in ids:
                add(it, table, rid, role, r.get("MinCount"), r.get("MaxCount"), f"{path} via {tag} {pid} ({len(ids)} items)")
        elif kind == "cfg":
            for k, v in cfgs[pid]["Reward"].items():
                if isinstance(v, (int, float)): add(int(k), table, rid, role, v, v, f"{path} via config {pid}")

    # ---- decide which scalar/list columns reference pools: data-driven by overlap
    refcols = {}  # (table,col) -> kind
    HINT = re.compile(r"rule|reward|award|random|drop|gacha|loot|step", re.I)
    # numbers that are how many, not which pool: "RewardTimes", "AwardCount", "...Weight", and {item: amount} lists
    NOTPOOL = re.compile(r"(Counts?|Times|Hours|CacheTime|Step|Multiplier|Weight(List)?|Weight|Offset(Upper|Lower)?|Diff|Indexs)$|TimesOf|GachaId$")

    def amounts(d):
        return bool(d) and all(k.isdigit() and int(k) in items for k in d) and all(isnum(x) for x in d.values())
    for t, rows in tables.items():
        if t in ("TbRewardRuleInfo", "TbRandomRewardInfo", "TbItemInfo") or not rows: continue
        cols = set()
        for r in rows[:2000]: cols |= set(r)
        for c in cols:
            if not HINT.search(c) or NOTPOOL.search(c) or c == "RuleInfo": continue
            vals = []
            def grab(v):
                if isinstance(v, bool): return
                if isinstance(v, int): vals.append(v)
                elif isinstance(v, list):
                    for x in v: grab(x)
                elif isinstance(v, dict):
                    if amounts(v) and "Rule" not in c: return
                    for x in v.values(): grab(x)
            for r in rows:
                if c in r: grab(r[c])
            vals = [v for v in vals if v > 0]
            if len(vals) < 1: continue
            for kind, S in (("rule", rules), ("rand", rands)):
                cov = sum(1 for v in vals if v in S) / len(vals)
                if cov >= 0.9 and len(vals) >= 2 or (cov == 1 and len(vals) >= 1):
                    if (t, c) not in refcols:
                        refcols[(t, c)] = kind
    # ---- walk every table
    def is_itemdict(d, path):
        if not d or any(not isinstance(k, str) or not k.lstrip("-").isdigit() for k in d): return False
        if not all(isnum(v) for v in d.values()): return False
        return all(int(k) in items for k in d)

    def walk(t, rid, path, v, row, depth=0):
        if isinstance(v, dict):
            if "ItemId" in v and isinstance(v["ItemId"], int):
                a = next((v[k] for k in AMT_KEYS if k in v and isnum(v[k])), None)
                lo = v.get("MinAmount", a); hi = v.get("MaxAmount", a)
                add(v["ItemId"], t, rid, role_for(t, path + ".ItemId"), lo, hi, path)
                for k, x in v.items():
                    if k != "ItemId" and isinstance(x, (dict, list)): walk(t, rid, path + "." + k, x, row, depth + 1)
                return
            if is_itemdict(v, path) and VOCAB.search(path) and not NOVOCAB.search(path.rsplit(".", 1)[-1]):
                for k, a in v.items():
                    add(int(k), t, rid, role_for(t, path), a, a, path)
                return
            for k, x in v.items():
                if isinstance(x, (dict, list)): walk(t, rid, path + "." + k if path else k, x, row, depth + 1)
        elif isinstance(v, list):
            for x in v:
                if isinstance(x, (dict, list)): walk(t, rid, path + "[]", x, row, depth + 1)

    SCALAR_ITEM = re.compile(r"(item|currency|coin|cost)[a-z]*id$|^itemid$|^currency$|itemids?$|itemidlist$|^items?$", re.I)
    for t, rows in tables.items():
        if t == "TbItemInfo": continue
        kc = keycols.get(t)
        for i, row in enumerate(rows):
            rid = str(row[kc]) if kc and kc in row else "/".join(str(x) for x in list(row.values())[:2] if isinstance(x, (int, str)) and not isinstance(x, bool)) or str(i)
            for c, v in row.items():
                if v is None: continue
                if isinstance(v, (dict, list)):
                    walk(t, rid, c, v, row)
                # scalar / int-list item columns
                if SCALAR_ITEM.search(c) and "classid" not in c.lower():
                    vs = [v] if isinstance(v, int) and not isinstance(v, bool) else (v if isinstance(v, list) and all(isinstance(x, int) for x in v) else [])
                    for it in vs:
                        if it in items:
                            amt = next((row[k] for k in ("Count", "Amount", "Num") if isnum(row.get(k))), None)
                            if t == "TbShopGoodsInfo":
                                continue  # handled below
                            add(it, t, rid, role_for(t, c) if c.lower().startswith(("cost", "currency")) or "cost" in c.lower() else "other", amt, amt, c)
                # pool references
                kind = refcols.get((t, c))
                if kind:
                    ids = []
                    def g(x):
                        if isinstance(x, bool): return
                        if isinstance(x, int): ids.append(x)
                        elif isinstance(x, list):
                            for y in x: g(y)
                        elif isinstance(x, dict) and ("Rule" in c or not amounts(x)):
                            for y in x.values(): g(y)
                    g(v)
                    role = role_for(t, c)
                    if role == "other": role = "reward"
                    for pid in ids:
                        if kind == "rule" and pid in rules: expand_pool("rule", pid, t, rid, role, c)
                        elif kind == "rand" and pid in rands: expand_pool("rand", pid, t, rid, role, c)
    # direct tables: shop, pools themselves (so unreferenced pools are still visible)
    for row in tables["TbShopGoodsInfo"]:
        rid = str(row["Id"])
        add(row["ItemId"], "TbShopGoodsInfo", rid, "shop_good", row.get("Count"), row.get("Count"),
            f"price {row.get('OriginalPrice')} of currency {row.get('Currency')}")
        if row.get("Currency") in items:
            add(row["Currency"], "TbShopGoodsInfo", rid, "shop_price", row.get("OriginalPrice"), row.get("OriginalPrice"),
                f"buys item {row['ItemId']} x{row.get('Count')}")
    for pid in rules:
        expand_pool("rule", pid, "TbRewardRuleInfo", str(pid), "reward", "pool")
    for pid in rands:
        expand_pool("rand", pid, "TbRandomRewardInfo", str(pid), "reward", "pool")
    for r in tables.get("TbTreasureInfo", []):   # treasure <- its shard item
        sp = r.get("TreasurePieceId")
        if sp in items:
            add(r["ClassId"], "TbTreasureInfo", str(r["ClassId"]), "reward", 1, 1, f"unlocked by collecting shard {sp}")
            add(sp, "TbTreasureInfo", str(r["ClassId"]), "cost", None, None, f"shards unlock/star treasure {r['ClassId']}")
    # plain int lists of relic ids that the walk above does not see
    for r in tables.get("TbTreasureGachaInfo", []):   # relic prayer pool, one per island
        isle = zh2en.get(r.get("MainTitle")) or r.get("MainTitle")
        for it in r.get("ChestGachaItems") or []:
            add(it, "TbTreasureGachaInfo", str(r["ChestGachaId"]), "reward", None, None,
                f"ChestGachaItems relic prayer, island map {r['MapClassId']} {isle}")
    for r in tables.get("TbMapRegionInfo", []):
        for it in r.get("DropItems") or []:
            add(it, "TbMapRegionInfo", f"{r['ClassId']}/{r['Region']}", "drop", None, None,
                f"DropItems map {r['ClassId']} region {r['Region']}")
    for r in tables.get("TbEquipPieceMergeInfo", []):   # set shards -> one gear piece of the player's choice
        shard, n = r["Id"], r["PieceMergeCount"]
        for it in r.get("EquipIdList") or []:
            add(it, "TbEquipPieceMergeInfo", str(shard), "reward", 1, 1, f"pick one, made from {n} of shard {shard}")
        add(shard, "TbEquipPieceMergeInfo", str(shard), "cost", n, n, f"{n} shards combine into one gear piece")
    for k, r in enumerate(tables.get("TbItemMergeInfo", [])):   # Product / MaterialN / CountN columns
        rid = str(r.get("ProductId", k))
        add(r["ProductId"], "TbItemMergeInfo", rid, "reward", r.get("Count"), r.get("Count"), "merge product")
        for n in range(1, 6):
            if r.get(f"Material{n}"): add(r[f"Material{n}"], "TbItemMergeInfo", rid, "cost", r.get(f"Count{n}"), r.get(f"Count{n}"), f"merge into {r['ProductId']}")
    for r in tables["TbItemInfo"]:   # sell/recycle style values
        for k, a in (r.get("Price") or {}).items():
            if int(k) in items: add(int(k), "TbItemInfo", str(r["ClassId"]), "other", a, a, f"Price of item {r['ClassId']}")
        rr = r.get("RecycleReward")
        if isinstance(rr, dict):
            for k, a in rr.items():
                if k.isdigit() and int(k) in items and isnum(a): add(int(k), "TbItemInfo", str(r["ClassId"]), "reward", a, a, f"RecycleReward of item {r['ClassId']}")

    out = [(i, n, t, r, ro, lo, hi, (nt + f" chest={iname(int(r))}") if t == "TbChestInfo" and r.isdigit() and int(r) in items else nt)
           for (i, n, t, r, ro, lo, hi, nt) in out]
    cur.execute("""CREATE TABLE item_flows(item_id INTEGER, item_name TEXT, source_table TEXT, row_id TEXT, role TEXT,
        amount_min REAL, amount_max REAL, note TEXT)""")
    cur.executemany("INSERT INTO item_flows VALUES(?,?,?,?,?,?,?,?)", dict.fromkeys(out))
    cur.execute("CREATE INDEX ix_flow_item ON item_flows(item_id, role)")
    cur.execute("CREATE INDEX ix_flow_src ON item_flows(source_table)")
    con.commit()


def isnum(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)
