r"""Plan from your own account: a capture that started before the game did -> the planner, started from what you hold.

  python scripts\plan_from_account.py captures\file.pcapng [--days 385] [--day 15] [--monthly]

Writes captures\file_plan_input.json and captures\file_plan.json (both private). Reads files only.
Carried over: level, rank, class levels, lowest gear "+", lowest slot level, the whole bag, owned relics and their slot
level, the worn gear pieces, the Fantomons held and the main one's XP, each companion's affinity, dishes, Visage, extra stats.
NOT carried yet (the planner's standard free account on that day stands in): map progress, owned Techniques and
Charms, each Fantomon's own level, cart levels."""
import argparse, collections, csv, datetime, json, os, sqlite3, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import capture_account as A
import capture_profile as C

SERVER_START = datetime.date(2026, 12, 12)          # the same date the builder assumes (events.rs)


def gear_pieces(account):
    """The worn pieces in the planner's shape, in the planner's slot order (that of its starting gear)."""
    db = sqlite3.connect(os.path.join(C.ROOT, "data", "sxs.db"))
    db.row_factory = sqlite3.Row
    one = lambda q, *v: db.execute(q, v).fetchone()
    item = lambda i: one("select ItemType, Quality from TbItemInfo where ClassId=?", i)
    with open(os.path.join(C.ROOT, "sim_port", "data", "planner_model.json"), encoding="utf-8") as f:
        starter = json.load(f)["gear"]["starter"]
    slot_of = {item(e["id"])["ItemType"]: k for k, e in enumerate(starter)}
    out = []
    for g in account["gear"]:
        e, it = one("select * from TbEquipInfo where ClassId=?", g["item"]), item(g["item"])
        pool = one("select OtherPropTypes from TbEquipTypeInfo where ItemType=?", it["ItemType"])["OtherPropTypes"]
        out.append({"slot": slot_of.get(it["ItemType"], len(starter)), "level": g["params"]["Level"], "cap": g["params"]["Level"], "quality": it["Quality"],
                    "id": g["item"], "main": e["MainPropType"], "mc": e["MainPropId"], "sc": e["SecPropId"],
                    "secs": json.loads(e["SecPropTypes"] or "[]"), "weights": json.loads(e["SecPropWeights"] or "[]"),
                    "pool": json.loads(pool or "[]"), "oc": e["OtherPropId"]})
    assert sorted(x["slot"] for x in out) == sorted(set(x["slot"] for x in out)), "two worn pieces in one slot"
    return out


def real_holdings(account, account_path):
    """What the account holds that the standard account must not stand in for, in the planner's shape."""
    builder = os.path.join(C.ROOT, "sim_port", "builder", "target", "release", "sxs-builder.exe")
    sources = json.loads(subprocess.run([builder, "sources", C.ROOT, account_path], capture_output=True, text=True, encoding="utf-8", check=True).stdout)
    with open(os.path.join(C.ROOT, "data", "affinity_partners.csv"), encoding="utf-8-sig") as f:
        names = {int(r["id"]): r["name"] for r in csv.DictReader(f)}
    fixed = collections.Counter()
    for source in ("extra stats", "Visage"):
        fixed.update(sources[source]["props"])
    levels = [slot[1]["BaseLevel"] for _, element in account["relic_slots"]["TreasureSlotDataDict"] for slot in element["TreasureSlots"]]
    return {
        "companions": {names[c["NpcClassId"]]: c["FriendShip"] for c in account["companions"]},
        "dishes": {str(d["Id"]): d["UseTimes"] for d in account["dishes"]},
        "fixed": dict(fixed), "team": sources["Fantomons"]["each"], "relic_level": min(levels),
        "gear_levels": [int(g["UpgradeLevel"]) for g in account["gear"]],
        "slot_levels": [int(lv) for _, group in account["skill_slots"]["SkillSlotLevelData"] for _, lv in group],
        "relic_levels": [int(lv) for lv in levels],
        "no_sets": not any(g["params"].get("EquipSuitId") for g in account["gear"]),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("capture")
    ap.add_argument("--days", type=int, default=385)
    ap.add_argument("--day", type=int, default=(datetime.date.today() - SERVER_START).days + 1)
    ap.add_argument("--monthly", action="store_true")
    ap.add_argument("--guild-glyph", type=float, default=0, help="Glyph Bonus on Guild Token in percent (guild AFK Details)")
    ap.add_argument("--guild-shop", type=int, help="the guild's Shop building level")
    a = ap.parse_args()
    msgs = C.login(a.capture)
    account = A.build(msgs)
    bag = collections.Counter()
    items = {x["ItemIndex"]: x for body in msgs["PLAYER_CONNECT_ITEMS"] for x in body["Items"]}
    for it in items.values():
        bag[it["Id"]] += it["Count"]
    levels = dict((c, lv) for c, lv in account["classes"])
    base = os.path.splitext(a.capture)[0]
    with open(base + "_account.json", "w", encoding="utf-8") as f:
        json.dump(account, f, default=str)
    plan_input = {
        "day": a.day, "days": min(a.days, 401 - a.day), "monthly_pass": a.monthly,
        "level": account["level"], "rank": account["sub_rank"],
        "gear": min(g["UpgradeLevel"] for g in account["gear"]),
        "slot": min(lv for _, group in account["skill_slots"]["SkillSlotLevelData"] for _, lv in group),
        "classes": [levels.get("Fashi", 1), levels.get("Shushi", 0)],
        "relics": {k: 1 for k in account["relics"]},
        "gear_pieces": gear_pieces(account),
        "pet_xp": max(f["Exp"] for f in account["pet_formation"]),
        "inventory_exact": True,
        "real": real_holdings(account, base + "_account.json"),
        "inventory": {str(k): v for k, v in bag.items() if str(k) not in account["relics"]},
    }
    plan_input["real"]["guild_token_bonus"] = a.guild_glyph / 100
    if a.guild_shop is not None:
        plan_input["real"]["guild_shop_level"] = a.guild_shop
    with open(base + "_plan_input.json", "w", encoding="utf-8") as f:
        json.dump(plan_input, f)
    guide = os.path.join(C.ROOT, "sim_port", "rust", "target", "release", "guide.exe")
    reply = subprocess.run([guide, base + "_plan_input.json"], capture_output=True, text=True, encoding="utf-8", check=True).stdout
    with open(base + "_plan.json", "w", encoding="utf-8") as f:
        f.write(reply)
    plan = json.loads(reply)
    for name in ("model", "start"):
        s = plan[name]
        print("%-6s day %d  %s level %d  gear +%d  slot %d  Power %d  cleared %d" % (
            name, s["day"], s["rank"], s["level"], s["gear"], s["slot"], s["power"], s["cleared"]))
    print("real Power %d" % account["power"])
    last = plan["days"][-1]
    print("end    day %d  %s level %d  gear +%d  slot %d  Power %d" % (
        last["day"], last["rank"], last["level"], last["gear"], last["slot"], last["power"]))
    print("plan: " + base + "_plan.json")


if __name__ == "__main__":
    main()
