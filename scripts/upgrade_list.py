r"""What to upgrade now, on one real account: every upgrade is applied to a copy of the account and the fighter builder
recomputes Power, so each figure is what the game's own rules give. Reads a saved capture only.

  python scripts\upgrade_list.py captures\file.pcapng   ->  captures\upgrade_list.md (private)

Power only: what a Technique or Charm rank adds to damage beyond Power is not in these figures."""
import argparse, copy, csv, itertools, json, math, os, re, sqlite3, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import capture_account as A
import capture_profile as C

BUILDER = os.path.join(ROOT, "sim_port", "builder", "target", "release", "sxs-builder.exe")
db = sqlite3.connect(os.path.join(ROOT, "data", "sxs.db"))
q = lambda sql, *a: db.execute(sql, a).fetchall()
MODEL = json.load(open(os.path.join(ROOT, "sim_port", "data", "planner_model.json"), encoding="utf-8"))
TMP = tempfile.mkdtemp(prefix="up")
ROLLA, ORE, REFINED, ESSENCE, SAND, RARE_SAND = 1, 41300, 41301, 42200, 41400, 41401


def item(i):
    r = q("select name, type, quality from items where id=?", i)
    return r[0] if r else ("item %s" % i, "", "")


name = lambda i: item(int(i))[0]


STATS = ("Attack", "MaxHp", "Defence", "Speed")
STAT_NAMES = {"Attack": "Attack", "MaxHp": "HP", "Defence": "Defense", "Speed": "Speed"}
_count = itertools.count()
_stats = {}


def power(account):
    """Power of an account; its battle stats are kept under the same Power for stats_of."""
    path = os.path.join(TMP, "%d.json" % next(_count))
    unit = path + ".unit"
    json.dump(account, open(path, "w", encoding="utf-8"), default=str)
    out = subprocess.run([BUILDER, "fighter", ROOT, path, unit], capture_output=True, text=True, encoding="utf-8", cwd=ROOT)
    os.remove(path)
    m = re.search(r"(\d+)\s+built so far", out.stdout)
    if not m:
        sys.exit("builder failed: " + out.stderr[-600:])
    _stats[key_of(account)] = json.load(open(unit, encoding="utf-8"))["stats"]
    os.remove(unit)
    return int(m.group(1))


def key_of(account):
    return json.dumps(account, sort_keys=True, default=str)


def stats_of(account):
    if key_of(account) not in _stats:
        power(account)
    return _stats[key_of(account)]


def stat_text(before, after):
    out = ["%s %s%s" % (STAT_NAMES[k], "+" if after.get(k, 0) > before.get(k, 0) else "-", format(int(round(abs(after.get(k, 0) - before.get(k, 0)))), ","))
           for k in STATS if int(round(after.get(k, 0) - before.get(k, 0)))]
    other = sum(1 for k in set(before) | set(after) if k not in STATS and abs(after.get(k, 0) - before.get(k, 0)) > 1e-9)
    if other:
        out.append("%d other stat%s" % (other, "" if other == 1 else "s"))
    return ", ".join(out) or "no stat change"


def measure(account, moves):
    with ThreadPoolExecutor(os.cpu_count()) as ex:
        return list(ex.map(lambda mv: power(mv["apply"](copy.deepcopy(account))), moves))


def row(table, key, value):
    r = q("select * from %s where %s=?" % (table, key), value)
    if not r:
        return None
    return dict(zip([c[1] for c in q("pragma table_info(%s)" % table)], r[0]))


def cost_of(text):
    """{"id": amount} with Rare Chrono Sand written as the Chrono Sand it is merged from (5 to 1)."""
    c = {int(k): v for k, v in json.loads(text or "{}").items()}
    if RARE_SAND in c:
        c[SAND] = c.get(SAND, 0) + 5 * c.pop(RARE_SAND)
    return c


def upgrades(a, caps, stock):
    """Every single upgrade step open on the account: label, cost, change."""
    out = []
    slot_name = lambda g: item(g["item"])[1]
    for n, g in enumerate(a["gear"]):
        lv = g["UpgradeLevel"]
        r = row("TbEquipUpgradeMatInfo", "UpgradeLevel", lv + 1)
        if r and lv < caps["equip_cap"]:
            def f(x, n=n):
                x["gear"][n]["UpgradeLevel"] += 1
                return x
            out.append(dict(kind="gear", label="%s +%d" % (name(g["item"]), lv + 1), cost=cost_of(r["Items"]), apply=f))
    for gi, (group, slots) in enumerate(a["skill_slots"]["SkillSlotLevelData"]):
        for si, (slot, lv) in enumerate(slots):
            r = row("TbSkillSlotUpgradeMaterialInfo", "Level", lv + 1)
            if r and lv < caps["skill_cap"]:
                def f(x, gi=gi, si=si):
                    x["skill_slots"]["SkillSlotLevelData"][gi][1][si][1] += 1
                    return x
                label = "%s slot %d to level %d" % ("Technique" if group == 100 else "Charm", slot + 1, lv + 1)
                out.append(dict(kind="slot", label=label, cost=cost_of(r["LevelCostItems"]), apply=f))
    for ei, (element, e) in enumerate(a["relic_slots"]["TreasureSlotDataDict"]):
        for si, (_, s) in enumerate(e["TreasureSlots"]):
            lv = s["BaseLevel"]
            r = row("TbTreasureLevelInfo", "Level", lv + 1)
            if r and lv < caps["relic_cap"]:
                def f(x, ei=ei, si=si):
                    el = x["relic_slots"]["TreasureSlotDataDict"][ei][1]
                    el["TreasureSlots"][si][1]["BaseLevel"] += 1
                    low = min(t[1]["BaseLevel"] for t in el["TreasureSlots"])
                    el["BaseShareLevel"] = el["ShareLevel"] = max(el["BaseShareLevel"], low)
                    return x
                out.append(dict(kind="relic", label="relic slot of %s to level %d" % (name(s["TreasureClassId"]), lv + 1),
                                cost=cost_of(r["Materials"]), apply=f))
    for fi, f_ in enumerate(a["pet_formation"]):
        lv = f_["Level"]
        curve = MODEL["pet_exp"]
        if lv < caps["pet_cap"] and lv + 1 < len(curve):
            need = max(curve[lv + 1] - f_["Exp"], 0)
            def f(x, fi=fi, to=lv + 1):
                slot = x["pet_formation"][fi]
                slot["Level"], slot["Exp"] = to, curve[to]
                for p in x["pets"]:
                    if p["ClassId"] == slot["pet"]:
                        p["Level"] = to
                return x
            out.append(dict(kind="pet", label="%s to level %d" % (name(f_["pet"]), lv + 1), cost={"xp": need}, apply=f))
    for sid, s in a["skills"].items():
        r = row("TbSkillRankInfo", "Rank", s["Rank"] + 1)
        shard = q("select id from items where name=?", name(sid) + " Shard")
        if r and shard:
            def f(x, sid=sid):
                x["skills"][sid]["Rank"] += 1
                return x
            cost = {shard[0][0]: r["Piece"]}
            if r["CostMoney"]:
                cost[ROLLA] = r["CostMoney"]
            out.append(dict(kind="rank", label="%s to rank %d" % (name(sid), s["Rank"] + 1), cost=cost, apply=f))
    for rid, t in a["relics"].items():
        info = row("TbTreasureInfo", "ClassId", int(rid))
        if not info or not t.get("Active") or t["Star"] >= info["StarMax"]:
            continue
        up = q("select PieceCount, Materials from TbTreasureUpgradeInfo where Quality=? and Star=?", item(int(rid))[2], t["Star"] + 1)
        if up:
            def f(x, rid=rid):
                x["relics"][rid]["Star"] += 1
                return x
            cost = cost_of(up[0][1] if up[0][1].startswith("{") else "{}")
            cost[info["TreasurePieceId"]] = up[0][0]
            out.append(dict(kind="star", label="%s to %d star" % (name(rid), t["Star"] + 1), cost=cost, apply=f))
    return out


def free_moves(a, spares):
    out = []
    for n, g in enumerate(a["gear"]):
        for s in spares:
            if item(s["item"])[1] == item(g["item"])[1]:
                def f(x, n=n, s=s):
                    x["gear"][n] = dict(x["gear"][n], item=s["item"], params=s["params"])
                    return x
                out.append(dict(kind="gear", key=("gear", n), label="wear the spare %s instead of %s" % (name(s["item"]), name(g["item"])), apply=f))
    slotted = {s[1]["TreasureClassId"] for _, e in a["relic_slots"]["TreasureSlotDataDict"] for s in e["TreasureSlots"]}
    element = lambda i: q("select ElementType from TbItemInfo where ClassId=?", int(i))[0][0]
    for ei, (_, e) in enumerate(a["relic_slots"]["TreasureSlotDataDict"]):
        for si, (_, s) in enumerate(e["TreasureSlots"]):
            old = s["TreasureClassId"]
            for rid, t in a["relics"].items():
                if t.get("Active") and int(rid) not in slotted and element(rid) == element(old):
                    def f(x, ei=ei, si=si, rid=rid):
                        x["relic_slots"]["TreasureSlotDataDict"][ei][1]["TreasureSlots"][si][1]["TreasureClassId"] = int(rid)
                        return x
                    out.append(dict(kind="relic", key=("relic", ei, si), new=int(rid), label="slot %s instead of %s" % (name(rid), name(old)), apply=f))
    return out


def affordable(cost, stock):
    return all(stock.get(k, 0) >= v for k, v in cost.items())


NODE_OF = {ROLLA: "8011", ORE: "8021", SAND: "8026", ESSENCE: "5011"}  # the four entities that cost stamina
RANKS = ["None", "Norank", "Blackiron", "Bronze", "Silver", "Gold", "Saint", "Legend", "Angel"]


def may_sell(item_id, sub_rank):
    """TradingPostItemInfo.IsRankLimit: (sellable now, the days after the rank opens at which it is removed)."""
    limit, op, remove = q("select RankLimit, RankLimitOp, RemoveDays from TbTradingPostItemInfo where ClassId=?", item_id)[0]
    if not limit:
        return True, 0
    mine = RANKS.index(sub_rank.rstrip("0123456789"))
    need = RANKS.index(q("select LimitRank from TbItemInfo where ClassId=?", item_id)[0][0])
    return {"=": mine == need, ">=": mine >= need}[op], remove


def yields(sub_rank):
    """What one stamina action and one tool hit give at this rank. Stamina nodes: facts E008 and the user's own taps.
    Tools: the reward tables' average per hit (planner model). Both carry the rank multiplier."""
    mult = next(r for r in MODEL["ranks"] if r["sub"] == sub_rank)["mult"]
    tap = {}
    with open(os.path.join(ROOT, "data", "entities", "entity_rewards.csv"), encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            item_id = int(r["item_id"] or 0)
            if NODE_OF.get(item_id) == r["class_id"] and not r["condition"]:
                roll = (float(r["roll_min"]) + float(r["roll_max"])) / 2 if r["roll_min"] else 1.0
                tap[item_id] = float(r["prob"]) * float(r["count"]) * roll * (mult if r["mult"] == "subrank:6" else 1)
    tool = {}
    for t in MODEL["mop_up"]:
        got = {}
        for i, rising, flat in t["items"]:
            k, n = (SAND, 5 * (rising * mult + flat)) if i == RARE_SAND else (i, rising * mult + flat)
            got[k] = got.get(k, 0) + n
        tool[t["tool"]] = got
    return tap, tool, mult


def gather(state, now, caps, left, sources, budget):
    """Take the step that adds the most Power per part of the budgets it needs, until none fits.
    sources: material -> (budget name, amount per use). What a use gives beyond the step stays in left."""
    used, steps = {k: 0 for k in budget}, []
    while True:
        fits = []
        for m in upgrades(state, caps, left):
            need, ok = {}, True
            for k, v in m["cost"].items():
                short = v - left.get(k, 0)
                if short > 0:
                    if k not in sources:
                        ok = False
                        break
                    b, per = sources[k]
                    need[b] = need.get(b, 0) + math.ceil(short / per)
                    m.setdefault("uses", {})[k] = math.ceil(short / per)
            if ok and all(used[b] + n <= budget[b] for b, n in need.items()):
                m["need"] = need
                fits.append(m)
        if not fits:
            break
        gains = measure(state, fits)
        def value(i):
            m = fits[i]
            share = sum(n / budget[b] for b, n in m["need"].items())
            share += sum(v / max(left.get(k, 0), v) for k, v in m["cost"].items() if k != ROLLA) * 0.01
            return (gains[i] - now) / share
        best = max(range(len(fits)), key=value)
        if gains[best] <= now:
            break
        m = fits[best]
        for k, n in m.get("uses", {}).items():
            left[k] = left.get(k, 0) + n * sources[k][1]
        for b, n in m["need"].items():
            used[b] += n
        for k, v in m["cost"].items():
            left[k] -= v
        before = state
        state = m["apply"](copy.deepcopy(state))
        steps.append((m, gains[best] - now, before, state))
        now = gains[best]
    return state, now, used, steps


def main():
    args = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    args.add_argument("capture")
    args.add_argument("--stamina", type=int, default=None, help="stamina to spend (default: what the capture holds)")
    args = args.parse_args()
    msgs = C.login(args.capture)
    account = A.build(msgs)
    items = [x for body in msgs["PLAYER_CONNECT_ITEMS"] for x in body["Items"]]
    stock = {}
    for it in items:
        stock[it["Id"]] = stock.get(it["Id"], 0) + (it.get("Count") or 0)
    stock[SAND] = stock.get(SAND, 0) + 5 * stock.pop(RARE_SAND, 0)
    xp_per = dict(q("select Id, Exp from TbPetFoodInfo"))
    stock["xp"] = sum(stock.get(i, 0) * e for i, e in xp_per.items())

    # spare gear: bag pieces that are not worn
    worn = {g["ItemIndex"] for _, g in msgs["PLAYER_CONNECT"][-1]["PlayerDatas"].get("PlayerEquipDict") or []}
    PROP = A.enum_values("PropType")
    spares = []
    for it in items:
        if it["ItemIndex"] in worn:
            continue
        for _, val in it.get("ParamDict") or []:
            if val and val[0] == "ItemParamEquip":
                p = A.clean(val[1])
                if p.get("SecPropType"):
                    p["SecPropType"] = PROP[p["SecPropType"]]
                for entry in p.get("OtherProps") or []:
                    line = entry[1][1] if isinstance(entry[1], list) else None
                    if line and "PropType" in line:
                        line["PropType"] = PROP[line["PropType"]]
                spares.append(dict(item=it["Id"], params=p))

    rank = next(r for r in MODEL["ranks"] if r["sub"] == account["sub_rank"])
    caps = {k: rank[k] for k in ("skill_cap", "equip_cap", "pet_cap", "relic_cap")}
    base = power(account)
    if base != account["power"]:
        print("warning: built Power %d, game says %d" % (base, account["power"]))

    # 1. free swaps: the best one, then again, until none adds Power
    now, state, swaps = base, copy.deepcopy(account), []
    while True:
        moves = free_moves(state, spares)
        if not moves:
            break
        gains = measure(state, moves)
        best = max(range(len(moves)), key=lambda i: gains[i])
        if gains[best] <= now:
            break
        after = moves[best]["apply"](copy.deepcopy(state))
        swaps.append((moves[best]["label"], gains[best] - now, stat_text(stats_of(state), stats_of(after))))
        state = after
        now = gains[best]
    after_swaps = now

    # 2. spend the bag: whatever adds the most Power for the largest share of what is held, then look again
    left, spent = dict(stock), []
    while True:
        moves = [m for m in upgrades(state, caps, left) if affordable(m["cost"], left)]
        if not moves:
            break
        gains = measure(state, moves)
        def value(i):
            share = sum(v / max(stock.get(k, 0), 1) for k, v in moves[i]["cost"].items() if k != ROLLA)
            return (gains[i] - now) / max(share, 1e-9)
        best = max(range(len(moves)), key=value)
        if gains[best] <= now:
            break
        m = moves[best]
        after = m["apply"](copy.deepcopy(state))
        spent.append((m["label"], m["cost"], gains[best] - now, stat_text(stats_of(state), stats_of(after))))
        for k, v in m["cost"].items():
            left[k] -= v
        state = after
        now = gains[best]

    # 3. what to save for: the next step of everything, ranked inside each material
    moves = upgrades(state, caps, left)
    gains = measure(state, moves)
    groups = {"gear": "Gear (Raw Ore and Rolla)", "slot": "Technique and Charm slots (Battle Essence)",
              "relic": "Relic slots (Chrono Sand and Rolla)", "pet": "Fantomon levels (Treats)",
              "rank": "Technique and Charm ranks (their shards)", "star": "Relic stars (their shards)"}
    main_mat = {"gear": ORE, "slot": ESSENCE, "relic": SAND, "pet": "xp"}

    def price(cost):
        return ", ".join(("%d Fantomon EXP" % v) if k == "xp" else "%s %s" % (format(v, ","), "Chrono Sand" if k == SAND else name(k))
                         for k, v in cost.items())

    lines = ["# What to upgrade now", "",
             "Power now %s. Ranked by Power, with stat changes beside each. Damage from skill effects is not counted, and no fights were run." % format(base, ",")]
    lines += ["", "## Free: swap these"]
    lines += ["- %s: **+%s Power** (%s)" % (l, format(g, ","), t) for l, g, t in swaps] or ["- nothing: no spare gear or relic adds Power"]
    lines += ["", "## Spend what is in your bag (in this order)"]
    lines += ["%d. %s: **+%s Power**, %s (costs %s)" % (i + 1, l, format(g, ","), t, price(c)) for i, (l, c, g, t) in enumerate(spent)] or ["- nothing is affordable"]
    lines += ["", "Power after all of the above: **%s** (+%s, of which %s from the free swaps)." % (
        format(now, ","), format(now - base, ","), format(after_swaps - base, ","))]
    tap, tool, mult = yields(account["sub_rank"])
    stamina = args.stamina if args.stamina is not None else stock.get(57, 0)
    node = {ROLLA: "gold", ORE: "iron", SAND: "sand", ESSENCE: "monster"}
    st_state, st_now, st_used, st_steps = gather(copy.deepcopy(state), now, caps, dict(left), {k: ("stamina", v) for k, v in tap.items()},
                                                 {"stamina": stamina // 5})
    uses = {}
    for m, _, _, _ in st_steps:
        for k, n in m.get("uses", {}).items():
            uses[k] = uses.get(k, 0) + n
    lines += ["", "## Your %d stamina (%d actions of 5): spend it, it stops filling at 300" % (stamina, stamina // 5)]
    lines += ["- " + ", ".join("%d %s node%s" % (n, node[k], "" if n == 1 else "s") if k != ESSENCE else "%d monster kills" % n for k, n in uses.items())]
    lines += ["%d. %s: +%s Power, %s" % (i + 1, m["label"], format(g, ","), stat_text(stats_of(b), stats_of(a))) for i, (m, g, b, a) in enumerate(st_steps)]
    lines += ["", "Power with the stamina spent: **%s** (+%s)." % (format(st_now, ","), format(st_now - now, ","))]

    hit_of = {ORE: 100, ROLLA: 101, ESSENCE: 102, SAND: 103}
    sources = {k: (t, tool[t][k]) for k, t in hit_of.items()}
    held = {t: stock.get(t, 0) for t in hit_of.values()}
    tl_state, tl_now, tl_used, tl_steps = gather(copy.deepcopy(st_state), st_now, caps, dict(left), sources, {t: max(n, 1) for t, n in held.items()})
    lines += ["", "## Your mop-up tools, if you used them now", "",
              "| Tool | You have | One hit at your rank gives | Used | ", "|---|---|---|---|"]
    for k, t in hit_of.items():
        lines.append("| %s | %d | %s %s | %d |" % (name(t), held[t], format(int(tool[t][k]), ","), "Chrono Sand" if k == SAND else name(k), tl_used[t]))
    kinds = {}
    for m, g, _, _ in tl_steps:
        c = kinds.setdefault(m["kind"], [0, 0])
        c[0] += 1
        c[1] += g
    title = {"gear": "gear levels", "slot": "slot levels", "relic": "relic slot levels", "pet": "Fantomon levels", "rank": "ranks", "star": "stars"}
    lines += ["", "They buy " + ", ".join("%d %s (+%s Power)" % (n, title[k], format(g, ",")) for k, (n, g) in kinds.items()) + "."]
    b0, b1 = stats_of(st_state), stats_of(tl_state)
    lines += ["Power **%s → %s**. %s." % (format(st_now, ","), format(tl_now, ","), ", ".join(
        "%s %s → %s" % (STAT_NAMES[k], format(int(b0.get(k, 0)), ","), format(int(b1.get(k, 0)), ",")) for k in STATS))]
    later = [(r["name"], r["mult"]) for r in MODEL["ranks"] if r["mult"] > mult][:3]
    lines += ["", "A tool gives more at a higher rank, and upgrade prices do not rise with it: " +
              ", ".join("%s %d%% more" % (n, round(100 * (m / mult - 1))) for n, m in later) + "."]

    s0, s1 = stats_of(account), stats_of(st_state)
    lines += ["", "## Stats, now → after swaps, bag and stamina", ""]
    lines += ["- %s %s → %s (%+.1f%%)" % (STAT_NAMES[k], format(int(s0.get(k, 0)), ","), format(int(s1.get(k, 0)), ","),
                                            100 * (s1.get(k, 0) / s0[k] - 1)) for k in STATS]
    lines += ["", "## Save for next (best first in each group)"]
    for kind, title in groups.items():
        rows = [(gains[i] - now, m) for i, m in enumerate(moves) if m["kind"] == kind and gains[i] > now]
        if not rows:
            continue
        def per(r):
            g, m = r
            k = main_mat.get(kind)
            amount = m["cost"].get(k) if k is not None else sum(v for c, v in m["cost"].items() if c != ROLLA)
            return g / max(amount or 1, 1)
        rows.sort(key=per, reverse=True)
        k = main_mat.get(kind)
        head = "" if k is None else (" — you have %s" % (format(left.get(k, 0), ",") + (" EXP in Treats" if k == "xp" else "")))
        lines += ["", "### %s%s" % (title, head)]
        for g, m in rows[:5]:
            need = {c: v for c, v in m["cost"].items() if v > left.get(c, 0)}
            short = ", ".join("%s more %s" % (format(v - left.get(c, 0), ","), "EXP" if c == "xp" else "Chrono Sand" if c == SAND else name(c))
                              for c, v in need.items())
            lines.append("- %s: +%s for %s%s" % (m["label"], format(g, ","), price(m["cost"]), " (short %s)" % short if short else ""))
    # buying and selling: what the bag holds that trades for Dawnium (standard price, before the server's price moves)
    lum, daw = stock.get(15, 0), stock.get(2, 0)
    shards, stuck, dishes = [], [], []
    for i, n in sorted(stock.items(), key=lambda x: str(x[0])):
        r = q("select Type, StandardPrice, TradeFixedCount from TbTradingPostItemInfo where ClassId=? and IsObsolete=0", i) if n else []
        if r and r[0][0] == "CommonEquipPiece":
            ok, remove = may_sell(i, account["sub_rank"])
            if ok:
                shards.append((name(i), n, remove))
            else:
                stuck.append((name(i), n))
        elif r and r[0][0] == "Cooking":
            dishes.append((name(i), n))
    lines += ["", "## Dawnium and selling", "", "- %s Dawnium and %s Luminium held." % (format(daw, ","), format(lum, ","))]
    lines += ["- %d %s: sellable at your rank%s. Hold for now." % (n, nm, ", removed from the Trading Post %d days after your rank opened" % r if r else "")
              for nm, n, r in shards]
    lines += ["- %d %s: cannot be sold at your rank (table rank limit)." % (n, nm) for nm, n in stuck]
    if dishes:
        lines += ["- Dishes held: %s. The first ten uses of a dish give its full permanent stats." % ", ".join(nm for nm, _ in dishes)]
    lines += ["- Skill Shard Vouchers: %d, each buys 30 shards of one skill." % stock.get(4, 0),
              "- Unspent pulls: %s." % ", ".join("%s %s" % (format(stock[i], ","), name(i)) for i in (110, 118, 301, 302, 303, 304) if stock.get(i)),
              "- What to buy, and when to sell or pull, is not decided yet: that needs the milestone comparison."]
    lines += ["", "## Not judged yet",
              "- Relic swaps: Power only. A relic you take out may do something in fights that Power does not show; read it before swapping.",
              "- Fighting: loadout and damage from skill effects.",
              "- Whether holding tools or shards beats spending them: that needs the whole path to day 400.",
              "- In your bag, unopened or unused: " + ", ".join("%s %s" % (format(stock[i], ","), name(i)) for i in (742, 4, 723, 6954) if stock.get(i)) + "."]
    out = os.path.join(ROOT, "captures", "upgrade_list.md")
    open(out, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("\n".join(lines))
    print("caps at this rank:", caps)


if __name__ == "__main__":
    main()
