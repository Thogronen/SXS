"""Build notes\\flow_web_data.json and notes\\flow_web.html (resource-flow web).
Usage (from C:\\Github\\SXS): python scripts\\flow_web_build.py
Reads data\\sxs.db only for ledger counts. No game art. In-game names only.
"""
import json, os, sqlite3, sys
sys.path.insert(0, os.path.dirname(__file__))
from flow_web_data import NODES, E

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
db = sqlite3.connect(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "data", "sxs.db"))

def counts(ids):
    if not ids:
        return None
    q = ",".join(str(i) for i in ids)
    src = db.execute(f"select count(*), count(distinct source_table) from item_flows where item_id in ({q}) and role in ('reward','drop','shop_good') and source_table not in ('TbRewardRuleInfo','TbRandomRewardInfo')").fetchone()
    snk = db.execute(f"select count(*), count(distinct source_table) from item_flows where item_id in ({q}) and role in ('cost','shop_price')").fetchone()
    oth = db.execute(f"select count(*) from item_flows where item_id in ({q}) and role='other'").fetchone()[0]
    return {"src_rows": src[0], "src_tables": src[1], "sink_rows": snk[0], "sink_tables": snk[1], "other_rows": oth}

nodes = []
for nid, label, kind, ids in NODES:
    nodes.append({"id": nid, "label": label, "kind": kind, "ids": ids if len(ids) <= 4 else ids[:3] + ["..."], "ledger": counts(ids)})

edges = [{"from": a, "to": b, "label": l, "perDay": p, "tag": t, "note": n} for a, b, l, p, t, n in E]
ids = {n["id"] for n in nodes}
for ed in edges:
    assert ed["from"] in ids and ed["to"] in ids, ed

gaps = [
 {"title": "Treasure acquisition", "tag": "A", "text": "User: treasures come from events, spending or buying. The tables show no direct source for 9 treasures and 14 of 17 shards (ledger), so the exact shop or event offers are still to be found. Edges from shops and events are assumed."},
 {"title": "EXP from objects", "tag": "A", "text": "User: EXP comes from interacting with objects in areas not yet cleared; kills give none. The amount per object is in the data (EXP rule, CountList 0 / server-side) but has not been read out."},
 {"title": "Guild activity", "tag": "A", "text": "Contribution Point is the guild activity counter. What else activity unlocks has not been read."},
 {"title": "Stone and Wood", "tag": "T", "text": "Spent only on idle-cart upgrades (3,024 rows); the daily supply is not turned into a number."},
 {"title": "Commissions", "tag": "M", "text": "4 a day (user); more tabs are sold in the daily shop (price and cap not read). Reward per commission 100-500 Rolla plus 10-30 Affection Token."},
 {"title": "Partner adventures", "tag": "T", "text": "1-2 Stellatie and Covenite per trip row are in the tables; trip duration and number per day are not."},
 {"title": "Gear melt-down", "tag": "A", "text": "User says melting gear returns Refined Ore; the decompose table and its returns were not located yet."},
]
resolved = [
 "Battle Essence 502 vs 3,190: forgotten (user). Normal kills match the table.",
 "Class badges, Grand Mine payouts, Temporal Crystal: user says they do not matter.",
 "Refined Ore: Material Realms pay it (TbMopUpMaterialInfo, 5-75 per row) and gear melt-down returns it (user).",
]
notconnected = [
 {"name": "Partner friendship, mop-up tool rewards and adventures", "why": "On the web now, but the planner does not model them."},
 {"name": "Daily dungeon", "why": "Rating rewards are on the web; entry cost, daily limit and gear rule are not tied in."},
 {"name": "Gem effects and merging", "why": "Sources, trading and sockets are on the web; the planner does not model gems."},
 {"name": "Recipes and ingredient nodes", "why": "Researched in notes, not on the web."},
 {"name": "Fantomon food, abilities, eggs; Fantasia Ascent; Gran's Treasure Hunt; Autoplayer", "why": "Not tied to sources."},
 {"name": "New in data version 173", "why": "Higher-tier chests and carts, more Fantomon ability rows, 245 more treasures, two new minigames. No change found to early-game values."},
]
data = {"nodes": nodes, "edges": edges, "gaps": gaps, "resolved": resolved, "notconnected": notconnected, "built": "2026-12-23"}
out = os.path.join(ROOT, "notes")
json.dump(data, open(os.path.join(out, "flow_web_data.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
tpl = open(os.path.join(os.path.dirname(__file__), "flow_web_template.html"), encoding="utf-8").read()
open(os.path.join(out, "flow_web.html"), "w", encoding="utf-8").write(tpl.replace("/*DATA*/null", json.dumps(data, ensure_ascii=False)))
print("nodes", len(nodes), "edges", len(edges))
