"""Grand Treasure Hunt (Auroradrasil Energy shop) decision function.

Spec: notes/gran_treasure_hunt.md section 7.  Reads only table values (data/sxs.db).
No player numbers are assumed: everything the player knows comes in through a Profile.

    python scripts/gran_hunt.py table            # writes data/gran_hunt_activities.csv (default profile)
    python scripts/gran_hunt.py decide 68 2040   # activity 68, 2040 energy in stock, default profile

decide(activity, energy, profile, horizon) -> dict(action='spend'|'skip', plan=[(good, buys)], ...)
"""
import csv
import json
import os
import sqlite3
import sys
from dataclasses import dataclass, field

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "data", "sxs.db")
LEVEL_START = [0, 240, 640, 1240, 2040]      # cumulative energy spent to unlock level 1..5 (T, TbShopLevelGroupInfo)
D_PER_STAMINA = 4.8                          # yardstick (A, notes/shop_value.md)

# Default stamina value per single unit of each item id, with the status of the number.
# Order of use: profile.unit_value_S[id] > DEFAULT_UNIT_S[id] > sticker price / yardstick (A).
# Tags: T table-verified, M user-measured (shop_value.md E008), A assumed.
DEFAULT_UNIT_S = {
    41300: (1 / 402.0, "M: iron tap 402 ore per stamina"),
    41400: (1 / 335.0, "M: sand tap 335 per stamina"),
    1500: (0.0, "T: no sink in any table (shop_value.md)"),
    115: (0.0, "T: Destiny Fruit has no sink"),
    53000: (200 / 804.0, "T: NPC gifts recycle for 200 Rolla; 804 R per S at Bronze1 (A rank)"),
    53001: (200 / 804.0, "T: NPC gifts recycle for 200 Rolla; 804 R per S at Bronze1 (A rank)"),
}
SKILL_SHARD_D = 15            # sticker D per skill shard (T TbItemInfo.Price)
SHARD_CHEST_IDS = {6812, 6813, 6814, 6815, 6816}   # Class III-VII skill shard selection chests, x180 shards
TOOL_IDS = {100, 101, 102, 103}
TOOL_R_PER_SWING = 270        # T per swing in every realm (shop_value.md)


@dataclass
class Profile:
    """Everything the decision needs from the player. All optional; defaults = 'par' valuation.

    unit_value_S:   {item_id: stamina value of ONE unit}. Overrides defaults. Use 0 for things the player does not need.
    remaining_need: {item_id: units still lacking}. Units beyond this are worth `salvage_S` each. Missing key = unlimited.
    salvage_S:      {item_id: stamina value of a unit that is not needed}. Default 0.
    chest_value_S:  {item_id: stamina value of one chest}. Relic selection chests (Mythic Relic ..., Special Relic ...)
                    have NO table price; without this they count 0 (required input if the player lacks relics).
    swings_per_hit: mop-up swings per tool hit (server side, needed to price Iron Hammer etc.). None = sticker price.
    rolla_per_stamina: stamina value in Rolla at the player's rank (240 x rank multiplier). Default 804 (Bronze1).
    stellatie_alt_D: cheapest repeatable Dawnium price of Stellatie/Covenite/Trinket (par 100). Lower = energy worth less.
    """
    unit_value_S: dict = field(default_factory=dict)
    remaining_need: dict = field(default_factory=dict)
    salvage_S: dict = field(default_factory=dict)
    chest_value_S: dict = field(default_factory=dict)
    swings_per_hit: float = None
    rolla_per_stamina: float = 804.0
    stellatie_alt_D: float = 100.0


def schedule(con=None):
    """{activity: (start_server_day, duration_hours)} from TbActivityInfo ActivityType 'ActivePay' (T).
    Only activities 1-33 have a row; 34-84 have shop/task data but no start date in the tables."""
    con = con or _conn()
    return {r[0]: (r[1], r[2]) for r in con.execute(
        "select Id, DaysSinceServerStart, Duration from TbActivityInfo where ActivityType='ActivePay'")}


def activity_for_server_day(day):
    """Scheduled activity running on a server day (day 7 starts activity 1; each lasts 167 h), else None."""
    for a, (d0, dur) in schedule().items():
        if d0 <= day < d0 + 7:
            return a
    return None


def _conn():
    return sqlite3.connect(DB)


def _prices(con, ids):
    out = {}
    q = "select ClassId, Name_en, Price from TbItemInfo where ClassId in (%s)" % ",".join(str(int(i)) for i in ids)
    for cid, name, price in con.execute(q):
        out[cid] = (name, json.loads(price or "{}"))
    return out


def activity_goods(con, activity):
    """[(level, shop_good_id, item_id, name, count, energy_price)] for one activity (T)."""
    row = con.execute("select ShopLevelGroupId from TbActivePayInfo where ActivityId=?", (activity,)).fetchone()
    if not row:
        raise KeyError("no activity %s" % activity)
    out = []
    q = """select l.Level, g.Id, g.ItemId, i.Name_en, g.Count, g.OriginalPrice
           from TbShopLevelGroupInfo l join TbShopInfo s on s.Id=l.ShopId
           join json_each(s.FixedGoodsList) j join TbShopGoodsInfo g on g.Id=j.value
           left join TbItemInfo i on i.ClassId=g.ItemId
           where l.Id=? and g.Currency=17 order by l.Level, g.Id"""
    for r in con.execute(q, (row[0],)):
        out.append(r)
    return out


def unit_value(con, item_id, prof, cache={}):
    """Stamina per unit and a source tag."""
    if item_id in prof.unit_value_S:
        return prof.unit_value_S[item_id], "profile"
    if item_id in SHARD_CHEST_IDS:
        return None, "chest"
    if item_id in TOOL_IDS and prof.swings_per_hit:
        return prof.swings_per_hit * TOOL_R_PER_SWING / prof.rolla_per_stamina, "T swing rule x profile swings"
    if item_id in DEFAULT_UNIT_S and item_id not in TOOL_IDS:
        v, tag = DEFAULT_UNIT_S[item_id]
        return v, tag
    if item_id not in cache:
        cache[item_id] = _prices(con, [item_id]).get(item_id)
    pr = cache[item_id]
    if not pr:
        return 0.0, "no price"
    cur = pr[1]
    if "2" in cur:                       # Dawnium sticker
        d = cur["2"]
        if item_id in (110, 118, 107):   # Stellatie, Covenite, Bond Trinket: priced at the cheapest repeatable alternative
            d = d * prof.stellatie_alt_D / 100.0
        return d / D_PER_STAMINA, "A sticker D / 4.8"
    if "1" in cur:
        return cur["1"] / prof.rolla_per_stamina, "A sticker R / rank rate"
    return 0.0, "no price"


def good_value_S(con, level, good, prof):
    """(value in S for one purchase, tag). good = (level, id, item_id, name, count, price)."""
    _, gid, item, name, cnt, price = good
    if item in SHARD_CHEST_IDS:
        shard_S = SKILL_SHARD_D * (prof.stellatie_alt_D / 100.0) / D_PER_STAMINA
        v = prof.chest_value_S.get(item, cnt * shard_S)
        tag = "profile" if item in prof.chest_value_S else "A 180 shards x 15 D"
        return v, tag
    if item in prof.chest_value_S:
        return prof.chest_value_S[item], "profile"
    name_l = (name or "").lower()
    if "relic selection chest" in name_l or item in (61012, 61013):
        return 0.0, "UNPRICED (needs profile.chest_value_S[%d])" % item
    u, tag = unit_value(con, item, prof)
    need = prof.remaining_need.get(item)
    if need is None:
        return u * cnt, tag
    useful = min(cnt, need)
    return u * useful + prof.salvage_S.get(item, 0.0) * (cnt - useful), tag + "; need cap %s" % need


def _marginal(con, g, prof, left):
    """S value of one more purchase of good g given remaining need `left` {item: units}; tag."""
    item, cnt = g[2], g[4]
    if item in SHARD_CHEST_IDS or item in prof.chest_value_S or "relic selection chest" in (g[3] or "").lower() \
            or item in (61012, 61013):
        v, tag = good_value_S(con, g[0], g, prof)
        return v, tag
    u, tag = unit_value(con, item, prof)
    need = left.get(item, prof.remaining_need.get(item))
    if need is None:
        return u * cnt, tag
    useful = max(0, min(cnt, need))
    return u * useful + prof.salvage_S.get(item, 0.0) * (cnt - useful), tag + "; need cap"


def simulate(con, activity, energy, target_level, prof):
    """Buy one good at a time. Until `target_level` is unlocked only goods of lower levels are bought (the climb);
    afterwards the best unlocked good by marginal S per energy, with remaining need shrinking as you buy.
    Returns (value_S, {(level, name): buys}, tags)."""
    goods = activity_goods(con, activity)
    left = dict(prof.remaining_need)
    spent, value, bought, tags = 0.0, 0.0, {}, {}
    while True:
        unlocked = [g for g in goods if LEVEL_START[g[0] - 1] <= spent]
        if spent >= LEVEL_START[target_level - 1]:
            pool = unlocked
        else:
            pool = [g for g in unlocked if g[0] < target_level]
        cand = []
        for g in pool:
            if spent + g[5] > energy:
                continue
            v, tag = _marginal(con, g, prof, left)
            cand.append((v / g[5], v, g, tag))
        if not cand:
            break
        cand.sort(key=lambda x: -x[0])
        rate, v, g, tag = cand[0]
        if rate <= 0 and spent >= LEVEL_START[target_level - 1]:
            break
        spent += g[5]
        value += v
        key = (g[0], g[3], g[4], g[5])
        bought[key] = bought.get(key, 0) + 1
        tags[key] = tag
        if g[2] in left:
            left[g[2]] = max(0, left[g[2]] - g[4])
        elif g[2] in prof.remaining_need:
            left[g[2]] = max(0, prof.remaining_need[g[2]] - g[4])
    return value, bought, tags, spent


def level_table(con, activity, prof):
    """best good per level by S per energy at first purchase (no need depletion), and all goods."""
    best, allg = {}, []
    for g in activity_goods(con, activity):
        v, tag = _marginal(con, g, prof, {})
        per_e = v / g[5]
        allg.append((g[0], g[3], g[4], g[5], v, per_e, tag))
        if g[0] not in best or per_e > best[g[0]][0]:
            best[g[0]] = (per_e, g[3], g[4], g[5], tag)
    return best, allg


def best_plan(con, activity, energy, prof):
    """Best target level 1..5 for `energy`. Returns (value_S, level, bought, tags, spent)."""
    res = None
    for k in range(1, 6):
        if energy < LEVEL_START[k - 1]:
            continue
        v, bought, tags, spent = simulate(con, activity, energy, k, prof)
        if res is None or v > res[0]:
            res = (v, k, bought, tags, spent)
    return res


def other_sources(con, item_id):
    """Number of obtain-rows for the item outside the Hunt shop (0 = exclusive to the Hunt as far as tables show).
    Heuristic ledger (item_flows): server-side and client-code sources are invisible, so 0 is evidence, not proof."""
    return con.execute("""select count(*) from item_flows where item_id=? and role in ('reward','drop','shop_good')
        and not (source_table='TbShopGoodsInfo' and note like '%currency 17%')
        and source_table not in ('TbRewardRuleInfo','TbRandomRewardInfo')""", (item_id,)).fetchone()[0]


def decide(activity, energy, prof=None, horizon=4, assume_future=True, margin=0.05, known_only=True):
    """Spend or skip `energy` in `activity`.

    Value of acting now = best plan (simulate) in S. Value of waiting = the same energy spent in the best of the next
    `horizon` activities (energy carries over: T string; that activity numbers advance weekly: A). Skip only when a
    coming activity beats this one by more than `margin`. Also skip when the plan is worth 0 (nothing needed).
    """
    prof = prof or Profile()
    con = _conn()
    now = best_plan(con, activity, energy, prof)
    future = {}
    if assume_future:
        sched = schedule(con)
        for a in range(activity + 1, activity + 1 + horizon):
            if known_only and a not in sched:
                break      # no start date in the tables: not counted as a coming activity
            try:
                fp = best_plan(con, a, energy, prof)
            except KeyError:
                break
            future[a] = fp[0]
    wait = max(future.values()) if future else 0.0
    v = now[0] if now else 0.0
    action = "spend" if v > 0 and v * (1 + margin) >= wait else "skip"
    goods = []
    if action == "spend":
        for (lv, name, cnt, price), n in sorted(now[2].items()):
            goods.append({"level": lv, "good": name, "per_buy": cnt, "price": price, "buys": n,
                          "tag": now[3][(lv, name, cnt, price)]})
    best, allg = level_table(con, activity, prof)
    # exclusive goods (no other table source) with no profile price: the plan cannot judge them -> ask for a price
    gs = activity_goods(con, activity)
    excl = sorted({g[3] for g in gs if other_sources(con, g[2]) == 0})
    unpriced_excl = [g[3] for g in gs if g[3] in excl and g[2] not in prof.chest_value_S and g[2] not in prof.unit_value_S
                     and (g[2] in SHARD_CHEST_IDS or "relic" in (g[3] or "").lower() or g[2] in (61012, 61013))
                     and g[2] not in SHARD_CHEST_IDS]
    if unpriced_excl:
        action = "review"      # value_now_S is then only a lower bound: price the exclusive chest, then decide
    return {"exclusive_in_hunt": excl, "needs_price": unpriced_excl, "activity": activity, "scheduled": activity in schedule(con), "energy": energy, "action": action, "value_now_S": round(v, 1),
            "value_if_wait_S": round(wait, 1), "target_level": now[1] if now else 0,
            "energy_spent": now[4] if now else 0, "goods": goods,
            "S_per_energy_by_level": {l: (round(x[0], 4), x[1]) for l, x in best.items()},
            "future_value_S": {a: round(x, 1) for a, x in future.items()},
            "unpriced": [g[1] for g in allg if g[6].startswith("UNPRICED")]}


def table(path):
    con = _conn()
    prof = Profile()
    rows = []
    for (a,) in con.execute("select ActivityId from TbActivePayInfo order by 1").fetchall():
        best, allg = level_table(con, a, prof)
        gs = activity_goods(con, a)
        l1 = [g for g in gs if g[0] == 1]
        l2tool = [g[3] for g in gs if g[0] == 2 and g[2] in TOOL_IDS]
        l5 = [g[3] for g in gs if g[0] == 5 and g[3] not in ("Covenite", "Mythic Auroral Badge")]
        w = best_plan(con, a, 2040, prof)[0]
        sd = schedule(con).get(a)
        row = {"activity": a, "server_day_start": sd[0] if sd else "", "scheduled": bool(sd),
               "raw_ore_240": next((g[4] for g in l1 if g[2] == 41300), ""),
               "chrono_sand_240": next((g[4] for g in l1 if g[2] == 41400), ""),
               "treats_240": next((g[4] for g in l1 if g[2] == 1500), ""),
               "L2_tool": "|".join(l2tool),
               "L5_chest": "|".join(l5)}
        for lv in range(1, 6):
            row["S_per_energy_L%d" % lv] = round(best[lv][0], 3)
            row["best_L%d" % lv] = best[lv][1]
        row["avg_S_per_energy_2040_to_L5"] = round(w / 2040, 3)
        rows.append(row)
    with open(path, "w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        wr.writeheader()
        wr.writerows(rows)
    return rows


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "table"
    if cmd == "table":
        r = table(os.path.join(ROOT, "data", "gran_hunt_activities.csv"))
        print("wrote %d rows" % len(r))
    else:
        print(json.dumps(decide(int(sys.argv[2]), float(sys.argv[3])), indent=1, ensure_ascii=False))


def chest_values_from_relics(relic_copy_value_S, con=None):
    """Build Profile.chest_value_S from per-relic values (no arbitrary numbers here).

    relic_copy_value_S: {relic_id (61xxx): stamina value of ONE MORE copy for this player now}. The engine
    fills it from the relic tier list and the player's collection (copy 1 = unlock, later copies = star steps,
    0 when the relic is maxed or useless for the class). A pick-one chest (TbChestInfo OptionCount 1) is worth
    the best option; a relic not listed counts as 0. Direct relics (Lucky Statue 61012, Primal Gem 61013) map
    through the same dict. Returns {chest_item_id: value}; chests whose options are all unlisted are omitted,
    so decide() keeps answering "review" for them.
    """
    import json
    con = con or _conn()
    out = {}
    for cid, opts in con.execute("select ClassId, OptionalRewards from TbChestInfo where OptionalRewards is not null and OptionalRewards != ''"):
        try:
            ids = [int(k) for k in json.loads(opts)]
        except Exception:
            continue
        vals = [relic_copy_value_S[i] for i in ids if i in relic_copy_value_S]
        if vals:
            out[cid] = max(vals)
    for rid in (61012, 61013):
        if rid in relic_copy_value_S:
            out[rid] = relic_copy_value_S[rid]
    return out
