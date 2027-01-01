"""Map regions in order: what clearing one pays, the statues that raise the Bed, and what must be there to enter."""
from collections import defaultdict
import heapq, threading
from ..frame import BED_HOURS, Ladder, Step, Use
from ..tables import pact as pact_of, M, RANKS, SUB, XP, QUEST_SCROLL, TEMPORAL_CRYSTAL, amounts, era_day, rank_for_level, season_bounds
from .rank import AREAS

ORDERS = int(M["quest_scroll"]["free"])     # commissions a day without a scroll
FIRST, ORDER, CART_BONUS = {}, [], []
FIGHTS = []               # per area in ORDER: {fight: (stands in the way in, what winning it pays)}
_FILL = threading.Lock()  # accounts are prepared several at a time; these lists come from the tables alone, so the first one fills them for all
SIDE = {}                 # ladder: [(Bed EXP share, {Cart: share})] with that many of its statues


def _asked(r):
    """Rank and player level an area itself asks: an island's first area its rank, the others their level."""
    return max(rank_for_level(r["limit"]), SUB[r["sub"]] if r["r"] == 0 else 1), r["limit"]


def _season(rank):
    """How many seasons are over when a rank opens; the first one is there from the start."""
    return sum(end < era_day(RANKS[rank]["era"]) for _start, end in season_bounds().values()) if rank > 1 else 0


def _areas_before(cond):
    """The areas an entry condition names. A level is in `limit`; a story step no table places is taken as done."""
    if cond["k"] == "and":
        return [y for p in cond["parts"] for y in _areas_before(p)]
    if cond["k"] == "region":
        return [(cond["m"], cond["r"])]
    if cond["k"] in ("level", "unknown", "true"):
        return []
    raise ValueError(f"entry condition of an area not known to the planner: {cond}")


def opening_order():
    """All areas in the order they open: from each island's first area on to its neighbours, once the areas an entry
    condition names are done, and among the open ones, at a rank the areas done so far allow, the lowest recommended
    Power first. So a side area that asks for much Power is passed by and done later (measured 2026-12-30: with every side
    area of a rank tier before the next step, an area waited 5.3 days on average behind others and the plan stood before
    one from day 430 to 618; now 0.1 days). What a season leaves over comes
    before the areas of the next one: a season ends with more Power than the next begins with.
    Returns (areas, conditions left out because the area they name lies behind the area itself)."""
    areas = {(r["map"], r["r"]): r for r in M["regions"] if r["sub"] in SUB}
    near = {k: set() for k in areas}
    for (m, r), a in areas.items():
        for b in a["adj"]:
            if (m, b) in areas:
                near[m, r].add((m, b)); near[m, b].add((m, r))
    def beyond(roots, without=None):
        seen = set(roots); todo = list(roots)
        while todo:
            for b in near[todo.pop()]:
                if b != without and b not in seen: seen.add(b); todo.append(b)
        return seen
    # a part of an island with no border to the rest comes after the area before it in the island's own order (Order),
    # a part of the main path after the main path
    for m in M["maps"]:
        row = sorted((k for k in areas if k[0] == m), key=lambda k: areas[k]["order"])
        if not row: continue
        joined = beyond([(m, 0)])
        for k in row:
            if k in joined: continue
            main = areas[k]["tag"] == "Main"
            before = [b for b in row[:row.index(k)] if not main or areas[b]["tag"] == "Main"][-1]
            near[k].add(before); near[before].add(k)
            joined |= beyond([k])
    roots = [k for k in areas if k[1] == 0]
    asks, circular = {}, []
    for k, a in areas.items():
        named = [y for x in a["conds"] for y in _areas_before(x)]
        reached = beyond([r for r in roots if r != k], k) if named else ()
        asks[k] = [y for y in named if y in reached]
        circular += [(k, y) for y in named if y not in reached]
    # the season an area can first be entered in: no earlier than its rank's day and than the areas on the way to it;
    # and its Power: its own, or the least that any area of the rank it asks (or a higher one) asks for
    rank_of = {k: _asked(a)[0] for k, a in areas.items()}
    least = {n: min((a["rcmd"] for k, a in areas.items() if a["rcmd"] and rank_of[k] >= n), default=0) if n > 1 else 0 for n in set(rank_of.values())}
    power = {k: max(a["rcmd"] or 0, a.get("door", 0.0), least[rank_of[k]]) for k, a in areas.items()}
    season = {k: _season(rank_of[k]) for k in roots}
    front, seen, wait, done, out, rank = set(roots), set(roots), {}, set(), [], 1
    while front:
        # the highest rank whose materials the areas done so far have
        while rank + 1 < len(RANKS) and all(any(a in done for a in AREAS[int(m)]) for m in RANKS[rank + 1]["promo"] if int(m) in AREAS):
            rank += 1
        can = [k for k in front if rank_of[k] <= rank] or [min(front, key=lambda k: (rank_of[k], k))]
        k = min(can, key=lambda k: (season[k], power[k], areas[k]["rcmd"] or 0, k))
        front.discard(k); done.add(k); out.append(areas[k])
        for b in near[k] - seen:
            wait[b] = min(wait.get(b, season[k]), season[k])
        for b in [b for b in wait if all(y in done for y in asks[b])]:
            season[b] = max(wait.pop(b), _season(rank_of[b])); seen.add(b); front.add(b)
    if len(out) != len(areas):
        raise ValueError(f"areas that can never be entered: {sorted(set(areas) - done)[:10]}")
    return out, circular


def _paid(x):
    """The same without the zeros: looking an item up in a table of amounts leaves one there."""
    if isinstance(x, dict): return {k: y for k, y in ((k, _paid(v)) for k, v in list(x.items())) if not isinstance(y, float) or y}
    return [_paid(v) for v in x] if isinstance(x, (list, tuple)) else x


def _publish(order, first, fights, cart_bonus, side):
    with _FILL:
        if not ORDER:
            ORDER.extend(order); FIRST.update(first); FIGHTS.extend(fights); CART_BONUS.extend(cart_bonus); SIDE.update(side)
        elif (ORDER, FIRST, _paid(FIGHTS), _paid(CART_BONUS), _paid(SIDE)) != (order, first, _paid(fights), _paid(cart_bonus), _paid(side)):
            raise ValueError("the areas of this account are not those of the first one")


def add(c, start):
    share = start.get("region_power", 0.0)
    order, circular = opening_order()
    first, fights_of, cart_bonus, side = {}, [], [defaultdict(float)], {}       # of this account; `_publish` at the end
    bed, top_bed = M["bed"], max(map(int, M["bed"]))
    pass_ = 1.05 if start.get("monthly_pass") else 1.0
    rate = lambda statues, lost: 50.0 * bed[str(min(statues + 1, top_bed))] * (1 + 0.01 * lost) * pass_ * BED_HOURS
    c.income(XP, rate(0, 0))
    # EXP bonus of the Astral Pact on the Bed (TbHangUpInfo.FinallyEffectPercentPropType, TbAstrologicalLevelInfo)
    pact = pact_of("AddFinallyAwardExpPercent")
    # Lost Goddess Statues of the season islands, towers and underground maps: they wait for their day, rank and Power
    lost_at = [0]
    for rank_, days, sub, asked, exp, cart, share_ in M.get("side_statues", []):
        if sub not in SUB: continue
        name = f"statues {rank_}"
        if name not in c.ladders:
            c.ladders[name] = Ladder(name, start.get(name, 0), [], block=12, free=True)
            side[name] = [(0.0, defaultdict(float))]
        c.ladders[name].steps.append(Step(needs=[("rank", SUB[sub])], day=M["era_start"].get(rank_, 10 ** 6) + int(days), power=asked))
        got = defaultdict(float, side[name][-1][1])
        if cart: got[cart] += share_
        side[name].append((side[name][-1][0] + exp, got))
    if side: c.limit("Lost Goddess Statues off the main islands open on their day, at the Power for a quick clear", "TbMapRegionInfo LimitServerRank / FastStageCombatRating")
    def bed_factor(lv):
        more = sum(rows[lv.get(n, 0)][0] for n, rows in side.items())
        return (1.0 + pact[min(int(lv.get("astral", 0)), len(pact) - 1)]) * (1.0 + more / (1.0 + 0.01 * lost_at[lv.get("region", 0)]))
    c.flow_factor[XP] = bed_factor
    # TbFastHangUpInfo: a Temporal Crystal (120) is 2 hours of the Bed (FastHangUpItemDic: item -> hours, FastHangUpInfoParser), 100 at most
    c.uses["bed speed-up crystal m0"] = Use(
        "Bed Speed-Up (Temporal Crystal, base)",
        cost={TEMPORAL_CRYSTAL: 1.0},
        flat={XP: rate(0, 0) / BED_HOURS * 2.0},
        group_cap="bed_crystal_speedup",
        group_period="daily",
        group_limit=100.0,
    )
    steps, level, rank, statues, lost, bed_now = [], 0, 1, 0, 0, rate(0, 0)
    orders, scroll = {}, None
    for n, r in enumerate(order):
        # rank and level are never lost, so the most asked so far holds; the Power is the area's own
        rank, level = max(rank, _asked(r)[0]), max(level, _asked(r)[1])
        # a barrier door turns away who has less Power; the recommended Power is only a first guess, until the fights have been played (year.py open_areas)
        power = max((r["rcmd"] or 0.0) * share, r.get("door", 0.0))
        s = Step(needs=[("rank", rank), ("level", level)] if level else [("rank", rank)], power=power)
        k = RANKS[rank]         # paid at the lowest rank that can be there
        loot = lambda rows, times: [(i, (flat + scaled * k["mult"]) * times) for i, flat, scaled in rows]
        one_xp = M["table_rules"]["object_xp"] * k["xpf"]
        s.gives = defaultdict(float, {XP: one_xp * r["objs"]})
        for i, v in amounts(loot(r["loot"], 1), extra=AREAS).items(): s.gives[i] += v
        fights = {r["ent"]: (True, defaultdict(float))} if r["ent"] else {}
        for f in r["fights"]:       # ordinary monsters stand in the way (assumed); camps, elites, bosses, caves and ruins can wait
            way, pays = fights.get(f["sid"], (f["kind"] == "minion", defaultdict(float)))
            if f["kind"] != "ruin": pays[XP] += one_xp * f["n"]        # a ruin's floors are no objects of the area
            for i, v in amounts(loot(f["loot"], f["n"]), extra=AREAS).items(): pays[i] += v
            fights[f["sid"]] = (way or f["kind"] == "minion", pays)
        for _way, pays in fights.values():
            for i, v in pays.items(): s.gives[i] += v
        fights_of.append(fights)
        statues += r["goddess"]; lost += r["lost"]; lost_at.append(lost)
        now = rate(statues, lost)
        s.flow[XP] = now - bed_now; bed_now = now
        bonus = defaultdict(float, cart_bonus[-1])
        if r["lost"] and r["cart"][0]: bonus[r["cart"][0]] += r["cart"][1] * r["lost"]
        cart_bonus.append(bonus)
        if r["map"] not in first:
            first[r["map"]] = n
            c.uses[f"bed speed-up crystal m{r['map']}"] = Use(
                f"Bed Speed-Up (Temporal Crystal, map {r['map']})",
                cost={TEMPORAL_CRYSTAL: 1.0},
                flat={XP: now / BED_HOURS * 2.0},
                needs=[("region", n + 1)],
                group_cap="bed_crystal_speedup",
                group_period="daily",
                group_limit=100.0,
            )
            # commissions are dealt over the islands entered: this island changes the average
            open_ = [q for q in M["commissions"] if q["map"] in first]
            total = sum(q["weight"] for q in open_)
            new = defaultdict(float)
            for q in open_:
                for i, v in amounts(q["items"]).items(): new[i] += v * ORDERS * q["weight"] / total
                new[f"COMM_{q['map']}"] += q["affinity"] * ORDERS * q["weight"] / total       # affection of the Companions of that island's commissions (strength.rs)
            for i in dict.fromkeys([*new, *orders]): s.flow[i] = s.flow.get(i, 0.0) + new.get(i, 0.0) - orders.get(i, 0.0)
            orders = new
            # one more commission for a Quest Scroll, at the average of the islands open then
            if new:
                if scroll: scroll.until_region = n + 1
                scroll = c.uses[f"commission by scroll m{r['map']}"] = Use(
                    f"Commission by Quest Scroll (map {r['map']})", cost={QUEST_SCROLL: 1.0}, flat={i: v / ORDERS for i, v in new.items()},
                    needs=[("region", n + 1)])
            for node in M["daily_nodes"]:
                if r["map"] == min(node["maps"]):
                    for i, v in amounts(node["items"], node["cap"]).items(): s.flow[i] = s.flow.get(i, 0.0) + v
        steps.append(s)
    _publish([(r["map"], r["r"]) for r in order], first, fights_of, cart_bonus, side)
    # a rank's picked-up materials: a region that has them must be reached
    for i, st in enumerate(c.ladders["rank"].steps):
        for m in RANKS[i + 1]["promo"]:
            if int(m) in AREAS: st.needs.append(("region", reach(int(m))))
    c.ladders["region"] = Ladder("region", start.get("region", 0), steps, block=12, free=True)
    c.limit("A region needs its player level; an island's first region needs its rank", "TbMapAreaInfo / TbMapRegionInfo")
    c.limit("An area opens at the Power that wins the fights in its way; a side area behind a barrier door also needs the door's Power (a rank above the area's, which waives it, is not counted)", "StageConCombatRatingComponent / TbLevelNumber")
    c.limit("A region opens after a neighbour and the regions its entry condition names; of the open ones the lowest recommended Power goes first, a season's areas before the next one's; an object or fight pays once, at the lowest rank that can be there", "TbMapRegionInfo AdjacentRegions, AccessibleConditionId / TbRewardRuleInfo / TbLevelNumber")
    if circular: c.limit(f"{len(circular)} entry conditions name a region that lies behind the region itself (a story step placed in the wrong region): left out", "data/story_triggers.csv")


def reach(item):
    """Regions done before the first one that has this item is entered, itself included."""
    return min(ORDER.index(a) for a in AREAS[item] if a in ORDER) + 1
