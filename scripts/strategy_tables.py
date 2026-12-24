"""Strategy tables for commissions and kingdom shops (feeds build_db.py; also runnable alone).
Tables (kingdom_* now come from extra_tables.py): commission_groups, commission_series, commission_regions, kingdom_offers/kingdom_shops/kingdom_coins (copied
from data\\shop_wiki.db when present), player_state (INPUT: edit it), views commission_daily, shop_level_now, shop_next_buys.
Derived from TbTaskInfo (Delegate), TbGameSettings.TaskSettings, TbRewardRuleInfo, TbItemInfo. Labels in notes\\commissions.md."""
import json, os, sqlite3, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__)); DB = os.path.join(HERE, "..", "data", "sxs.db")
COINS = {11: "Verdantglade", 12: "Cinder Ridge", 13: "Aqualis", 14: "Loong Haven", 18: "Aethyris", 19: "Harpadia", 21: "Ignis", 22: "Aeperis"}
MAPS = {"Verdantglade": 11, "Cinder Ridge": 12, "Aqualis": 13, "Loong Haven": 14, "Aethyris": 17, "Harpadia": 19, "Ignis": 21, "Aeperis": 23}

def map_name(i):
    return list(MAPS)[i] if i < len(MAPS) else f"region {i}"  # newer data has groups past the eight regions

def build(con):
    cur = con.cursor()
    ts = json.loads(cur.execute("select TaskSettings from TbGameSettings").fetchone()[0])
    W = {int(k): v for k, v in ts["DelegateTaskRefreshWeights"].items()}
    HV = set(ts["DelegateTaskHighValueGroupIds"])
    rules = {i: (json.loads(a), json.loads(b or "[]"), json.loads(d or "[]")) for i, a, b, d in cur.execute("select Id,IdList,WeightList,CountList from TbRewardRuleInfo")}
    rows = cur.execute("select GroupId,RewardRuleId,FinishCondition,NpcFriendshipReward from TbTaskInfo where TaskType='Delegate'").fetchall()
    pc = collections.defaultdict(collections.Counter)  # group -> partner id -> task count
    g = collections.defaultdict(lambda: {"n": 0, "coin": 0.0, "coin_id": None, "aff": 0.0, "npcs": set(), "goal": set(), "journal": 0, "tool": 0})
    for gid, rr, fc, fr in rows:
        x = g[gid]; x["n"] += 1
        f = json.loads(fc); x["goal"].add("deliver" if "Items" in f else "kill" if "MonsterIds" in f else "other")
        for npc, a in json.loads(fr).items(): x["npcs"].add(int(npc)); x["aff"] += a; pc[gid][(int(npc), a)] += 1
        for r in json.loads(rr):
            ids, w, cn = rules[r]
            if len(ids) == 1 and ids[0] in COINS: x["coin"] += cn[0]; x["coin_id"] = ids[0]
            if len(ids) == 1 and cur.execute("select type from items where id=?", (ids[0],)).fetchone() == ("NpcUnlockItem",): x["journal"] += 1
            if ids and ids[0] == 100: x["tool"] += 1
    cur.executescript("DROP TABLE IF EXISTS commission_groups; DROP TABLE IF EXISTS commission_series; DROP TABLE IF EXISTS commission_regions;")
    cur.execute("CREATE TABLE commission_groups(group_id INT PRIMARY KEY, series INT, region INT, kingdom TEXT, orders_in_group INT, weight INT, high_value INT, goal TEXT, coin_id INT, mean_coin REAL, mean_affinity REAL, affinity_npc_ids TEXT, journal_share REAL, toolpack_share REAL)")
    tot = sum(W.get(k, 0) for k in g)  # only groups that have task rows can be rolled
    for gid, x in sorted(g.items()):
        n = x["n"]; coin_id = x["coin_id"]
        reg = gid % 100
        cur.execute("INSERT INTO commission_groups VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (gid, gid // 100, reg, COINS.get(coin_id) or map_name(reg), n, W.get(gid, 0), int(gid in HV), "/".join(sorted(x["goal"])), coin_id, x["coin"] / n, x["aff"] / n, json.dumps(sorted(x["npcs"])), x["journal"] / n, x["tool"] / n))
    # series: weights are shares of all orders (T); rewards are means over groups weighted by group weight
    cur.execute("CREATE TABLE commission_series(series INT PRIMARY KEY, weight INT, share_pct REAL, high_value INT, goal TEXT, mean_coin REAL, mean_affinity REAL, journal_share REAL, toolpack_share REAL, label TEXT)")
    lab = {51: "T weights/rewards; low-tier deliver", 52: "low-tier kill 3", 53: "high-value deliver", 54: "high-value kill", 56: "high-value kill", 57: "Journal orders (meet a partner)", 58: "Journal orders for Special partners", 59: "high-value kill, region 5905 only"}
    for s, in cur.execute("select distinct series from commission_groups order by 1").fetchall():
        r = cur.execute("select sum(weight),max(high_value),group_concat(distinct goal),sum(weight*mean_coin),sum(weight*mean_affinity),sum(weight*journal_share),sum(weight*toolpack_share) from commission_groups where series=?", (s,)).fetchone()
        w = r[0] or 1
        cur.execute("INSERT INTO commission_series VALUES(?,?,?,?,?,?,?,?,?,?)", (s, r[0], round(100 * r[0] / tot, 2), r[1], r[2], r[3] / w, r[4] / w, r[5] / w, r[6] / w, lab.get(s, "")))
    cur.execute("CREATE TABLE commission_regions(region INT PRIMARY KEY, kingdom TEXT, map_id INT, coin_id INT, coin TEXT, weight INT, share_pct REAL, mean_coin_per_order REAL, mean_affinity_per_order REAL, affinity_partners TEXT, gate TEXT)")
    names = dict(cur.execute("select id,name from items where id in (11,12,13,14,18,19,21,22)").fetchall())
    pn = {}
    try:
        import csv
        for r in csv.DictReader(open(os.path.join(HERE, "..", "data", "affinity_partners.csv"), encoding="utf-8-sig")): pn[int(r["id"])] = r["name"]
    except Exception: pass
    for reg in range(8):
        r = cur.execute("select sum(weight),sum(weight*mean_coin),sum(weight*mean_affinity) from commission_groups where region=?", (reg,)).fetchone()
        npcs = sorted({n for (j,) in cur.execute("select affinity_npc_ids from commission_groups where region=? and mean_affinity>0", (reg,)) for n in json.loads(j)})
        k = map_name(reg)
        cur.execute("INSERT INTO commission_regions VALUES(?,?,?,?,?,?,?,?,?,?,?)", (reg, k, MAPS[k], [c for c, v in COINS.items() if v == k][0], names.get([c for c, v in COINS.items() if v == k][0]), r[0], round(100 * r[0] / tot, 2), r[1] / r[0], r[2] / r[0], ", ".join(pn.get(n, str(n)) for n in npcs), "region partner at friendship level 1 (conditions 5400-5471); Journal series 57/58 while unmet"))
    # per-partner chance: each task in a group is assumed equally likely (A); group chance = weight / total of groups that have task rows
    present = sum(W.get(k, 0) for k in g)
    cur.execute("DROP TABLE IF EXISTS commission_partners")
    cur.execute("CREATE TABLE commission_partners(npc_id INT, partner TEXT, kingdom TEXT, series INT, affinity_per_order INT, order_share_pct REAL, PRIMARY KEY(npc_id,kingdom,series))")
    for gid, cnts in pc.items():
        n = g[gid]["n"]
        for (npc, a), k in cnts.items():
            cur.execute("INSERT OR REPLACE INTO commission_partners VALUES(?,?,?,?,?,?)", (npc, pn.get(npc, str(npc)), map_name(gid % 100), gid // 100, a, round(100 * W.get(gid, 0) / present * k / n, 4)))
    cur.execute("DROP VIEW IF EXISTS commission_partner_daily")
    cur.execute("""CREATE VIEW commission_partner_daily AS
      SELECT cp.partner, cp.kingdom,
             ROUND(SUM(cp.order_share_pct)/(SELECT sum(c2.order_share_pct) FROM commission_partners c2 JOIN player_state p2 ON p2.kingdom=c2.kingdom WHERE p2.is_open=1)*ps.orders_per_day,3) AS orders_per_day,
             ROUND(SUM(cp.order_share_pct*cp.affinity_per_order)/(SELECT sum(c2.order_share_pct) FROM commission_partners c2 JOIN player_state p2 ON p2.kingdom=c2.kingdom WHERE p2.is_open=1)*ps.orders_per_day,2) AS affinity_per_day
      FROM commission_partners cp JOIN player_state ps ON ps.kingdom=cp.kingdom WHERE ps.is_open=1 GROUP BY cp.partner,cp.kingdom""")
    # kingdom_offers / kingdom_shops / kingdom_coins are loaded from data\\kingdom_*.csv by extra_tables.py (written by shop_wiki.py)
    # INPUT table: edit these rows (or let the progression page write them)
    cur.execute("DROP VIEW IF EXISTS commission_daily"); cur.execute("DROP VIEW IF EXISTS shop_level_now"); cur.execute("DROP VIEW IF EXISTS shop_next_buys")
    cur.execute("CREATE TABLE IF NOT EXISTS player_state(kingdom TEXT PRIMARY KEY, is_open INT, coins_spent INT DEFAULT 0, coins_held INT DEFAULT 0, orders_per_day INT DEFAULT 4, note TEXT)")
    for k, m in MAPS.items():
        cur.execute("INSERT OR IGNORE INTO player_state VALUES(?,?,0,0,4,?)", (k, 1 if m in (11, 12) else 0, "default: maps 11/12 open (A); edit is_open, coins_spent (total paid in this shop), coins_held"))
    # a rebuild of sxs.db starts empty: restore input rows from data\\player_state.csv / commission_targets.csv if saved
    import csv
    cur.execute("CREATE TABLE IF NOT EXISTS commission_targets(id INTEGER PRIMARY KEY, kingdom TEXT, kind TEXT, amount REAL, note TEXT)")
    for tbl, fn, cols in (("player_state", "player_state.csv", ("kingdom", "is_open", "coins_spent", "coins_held", "orders_per_day", "note")), ("commission_targets", "commission_targets.csv", ("id", "kingdom", "kind", "amount", "note"))):
        path = os.path.join(HERE, "..", "data", fn)
        if os.path.exists(path):
            cur.execute(f"DELETE FROM {tbl}")
            for r in csv.DictReader(open(path, encoding="utf-8-sig")): cur.execute(f"INSERT OR REPLACE INTO {tbl}({','.join(cols)}) VALUES({','.join('?'*len(cols))})", [r[c] for c in cols])
    cur.execute("""CREATE VIEW commission_daily AS
      SELECT r.kingdom, p.is_open, ROUND(p.orders_per_day*r.weight*1.0/(SELECT sum(r2.weight) FROM commission_regions r2 JOIN player_state p2 ON p2.kingdom=r2.kingdom WHERE p2.is_open=1),2) AS orders_per_day,
             ROUND(p.orders_per_day*r.weight*1.0/(SELECT sum(r2.weight) FROM commission_regions r2 JOIN player_state p2 ON p2.kingdom=r2.kingdom WHERE p2.is_open=1)*r.mean_coin_per_order,0) AS coins_per_day,
             ROUND(p.orders_per_day*r.weight*1.0/(SELECT sum(r2.weight) FROM commission_regions r2 JOIN player_state p2 ON p2.kingdom=r2.kingdom WHERE p2.is_open=1)*r.mean_affinity_per_order,0) AS affinity_per_day, r.affinity_partners
      FROM commission_regions r JOIN player_state p ON p.kingdom=r.kingdom WHERE p.is_open=1""")
    if True:  # views read kingdom_* lazily; the tables arrive from extra_tables.py
        cur.execute("""CREATE VIEW shop_level_now AS
          SELECT p.kingdom, p.coins_spent, p.coins_held, (SELECT max(level) FROM kingdom_shops s WHERE s.kingdom=p.kingdom AND s.coins_spent_to_unlock<=p.coins_spent) AS shop_level,
                 (SELECT min(coins_spent_to_unlock)-p.coins_spent FROM kingdom_shops s WHERE s.kingdom=p.kingdom AND s.coins_spent_to_unlock>p.coins_spent) AS coins_to_next_level
          FROM player_state p WHERE p.is_open=1""")
        cur.execute("""CREATE VIEW shop_next_buys AS
          SELECT o.kingdom,o.shop_level,o.priority,o.verdict,o.item,o.count,o.price_coins,o.stock_lifetime,o.times_par,
                 CASE WHEN o.shop_level<=l.shop_level THEN 'open' ELSE 'needs '||(SELECT min(coins_spent_to_unlock) FROM kingdom_shops s WHERE s.kingdom=o.kingdom AND s.level=o.shop_level)-l.coins_spent||' more coins' END AS status,
                 CASE WHEN l.coins_held>=o.price_coins THEN 1 ELSE 0 END AS affordable, o.reason
          FROM kingdom_offers o JOIN shop_level_now l ON l.kingdom=o.kingdom WHERE o.verdict LIKE 'BUY%'
          ORDER BY o.kingdom,o.shop_level,o.priority""")
    # TARGETS (input): what you work towards; the view gives expected days at the current open-kingdom split.
    # kind 'coins' = kingdom coins wanted, 'affinity' = partner affinity wanted (amount, in the region's partners together).
    cur.execute("DROP VIEW IF EXISTS commission_target_days")
    cur.execute("CREATE TABLE IF NOT EXISTS commission_targets(id INTEGER PRIMARY KEY, kingdom TEXT, kind TEXT, amount REAL, note TEXT)")
    if not cur.execute("select count(*) from commission_targets").fetchone()[0] and not os.path.exists(os.path.join(HERE, "..", "data", "commission_targets.csv")):
        cur.execute("INSERT INTO commission_targets(kingdom,kind,amount,note) VALUES('Verdantglade','coins',13000,'shop level 4 (13,000 coins spent)'),('Cinder Ridge','coins',13000,'shop level 4'),('Cinder Ridge','affinity',1500,'e.g. Karlos level 2 to 5 (cumulative 300 to 1,500)')")
    cur.execute("""CREATE VIEW commission_target_days AS
      SELECT t.id,t.kingdom,t.kind,t.amount,t.note,
             ROUND(t.amount/NULLIF(CASE t.kind WHEN 'coins' THEN d.coins_per_day ELSE d.affinity_per_day END,0),1) AS expected_days
      FROM commission_targets t LEFT JOIN commission_daily d ON d.kingdom=t.kingdom""")
    con.commit()

def save_state(con):
    import csv
    for tbl, fn in (("player_state", "player_state.csv"), ("commission_targets", "commission_targets.csv")):
        cur = con.execute(f"select * from {tbl}")
        with open(os.path.join(HERE, "..", "data", fn), "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f); w.writerow([d[0] for d in cur.description]); w.writerows(cur.fetchall())

if __name__ == "__main__":
    if "--save-state" in sys.argv:  # persist the input tables so a build_db rebuild keeps them
        c = sqlite3.connect(DB); save_state(c); print("saved data\\player_state.csv, commission_targets.csv"); sys.exit()
    c = sqlite3.connect(DB); build(c); import extra_tables; extra_tables.build(c); c.close(); print("strategy + extra tables built into", DB)
