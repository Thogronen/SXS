"""Economy systems: Monthly Pass, Fatum Sigil recycle, General/Dawnium/Guild/Arena/Island shops,
piecewise progressive monthly Trading Post tax, and per-island Destiny Fruit throws."""
from collections import defaultdict
import json
import sqlite3
from pathlib import Path
from ..frame import Ladder, Step, Use
from ..tables import (
    M, CONSTS, RANKS, DAWN, ROLLA, LUMINIUM, GUILD_TOKEN, ARENA_TOKEN, FATUM_SIGIL,
    STELLATIE, FRUIT, COVENITE, XP, MERCH_TOKEN, MYST_TOKEN, DISH_PTS, FRUIT_THROWN_TODAY,
    DISH_ITEM_PTS, DISH_TIERS, TREE_MERGES, FOLLOWED, SANDS, SAND, INGREDIENTS, RECIPES, CHESTS, amounts,
)
from ..tables import GEM_COST, GEM_T1, trade
from .region import FIRST, reach, BED_HOURS
from ..strength import guild_days

# Verified client draw weight for Travelling Merchant Molly shop 51 per Destiny Fruit throw (PL024).
MERCH_VISIT = 0.0505 * (150.0 / 505.0) / 3.0
# The Mysterious Merchant is met as often (TbExploreEntityGroupInfo 4); his food shop 58 is 10 in 100 of his visits (TbShopGroupInfo 55)
MYST_MET = 0.0505 * (150.0 / 505.0)
MYST_VISIT = MYST_MET * 10.0 / 100.0

_ROOT = Path(__file__).resolve().parents[3]
_DF_CACHE = None


def _merchant_offers(path):
    """The Mysterious Merchant's two other stocks, one good a visit, paid in Dawnium: (token, chance a fruit brings the offer,
    name, price, what it gives, level asked). A visit opens one shop by weight (TbShopGroupInfo 55); shop 55 shows relics and
    Fantomons, shop 56 one named skill. The price is the mean of the discounts he asks (odds not in the tables: assumed equal).
    A relic is one of its colour (badge 99902..99904), a skill the shards a drawn one of its tier gives, told in vouchers.
    The Mythic Fantomon (one visit in a thousand of shop 55) is left out: too rare to plan with."""
    db = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        ids, weights = db.execute("SELECT ShopIdList, ShopWeights FROM TbShopGroupInfo WHERE GroupId = 55").fetchone()
        opens = dict(zip(json.loads(ids), json.loads(weights)))
        def stock(shop):
            group = json.loads(db.execute("SELECT GroupIdList FROM TbShopInfo WHERE Id = ?", (shop,)).fetchone()[0])[0]
            goods = json.loads(db.execute("SELECT ShopGoodsList FROM TbShopGoodsGroupInfo WHERE GroupId = ?", (group,)).fetchone()[0])
            rows = []
            for g in goods:
                gid = g[0] if isinstance(g, list) else g
                item, price, weight, cond, quality = db.execute(
                    "SELECT g.ItemId, g.OriginalPrice, g.Weight, g.Condition, i.quality FROM TbShopGoodsInfo g JOIN items i ON i.id = g.ItemId WHERE g.Id = ?",
                    (gid,)).fetchone()
                off = db.execute("SELECT PriceOffList FROM TbShopGoodsPriceOffInfo WHERE Id = ?", (gid,)).fetchone()
                off = json.loads(off[0]) if off and off[0] else [1.0]
                rows.append((gid, item, price * sum(off) / len(off), float(weight), json.loads(cond) if cond else {}, quality))
            return rows
        shop55, shop56 = stock(55), stock(56)
    finally:
        db.close()
    share = lambda shop: opens[shop] / sum(opens.values())
    out = []
    ranked = [r for r in shop55 if "From" in r[4] or "SubRank" in r[4]]      # the Mythic ones: one of them at any rank
    total = sum(r[3] for r in shop55 if r not in ranked) + max((r[3] for r in ranked), default=0.0)
    badge = {"Purple": 99902, "Orange": 99903, "Gold": 99904}
    for gid, item, price, weight, cond, quality in shop55:
        if 51201 <= item <= 51203:
            got, name = {badge[quality]: 1.0}, f"a {quality} relic"
        elif item == 53101:
            got, name = {"FANTOMON_LEG": 1.0}, "a Legendary Fantomon"
        else:
            continue
        out.append((f"MYST_{gid}", MYST_MET * share(55) * weight / total, name, price, got, int(cond.get("Level", 0))))
    prayer = M["prayer"]
    for kind, quality in ((1, "Purple"), (2, "Orange")):      # the Epic and Legendary drops of a prayer (prayer.kinds)
        of = [r for r in shop56 if r[5] == quality]
        chance = sum(r[3] for r in of) / sum(r[3] for r in shop56)
        vouchers = prayer["pieces"][prayer["kinds"][kind][2]] / prayer["voucher_shards"]
        out.append((f"MYST_SKILL_{quality}", MYST_MET * share(56) * chance, f"a {quality} skill", of[0][2], {4: vouchers}, 0))
    return out


def _flat_ints(x):
    if isinstance(x, list):
        for y in x:
            yield from _flat_ints(y)
    elif isinstance(x, int) and not isinstance(x, bool):
        yield x


def _load_destiny_fruit_ev():
    """Derive exact per-throw expected yields from TbExploreTokenGroupInfo (ItemId=0),
    TbExploreEntityGroupInfo, TbMapEntityGroupInfo, entities.jsonl, TbRewardRuleInfo, and
    TbRandomRewardInfo. Excludes limited-time event groups (FilterCondition with ActivityType).
    Splits regular drops from LastMapRefreshOnly=1 groups (50..53, 60, 61) which ONLY spawn
    on the player's furthest unlocked island.
    Returns (flat_any, scaled_any, flat_last, scaled_last, map_coins).
    """
    global _DF_CACHE
    if _DF_CACHE is not None:
        return _DF_CACHE

    db_path = _ROOT / "data" / "sxs.db"
    ent_path = _ROOT / "data" / "entities" / "entities.jsonl"
    flat_any = defaultdict(float)
    scaled_any = defaultdict(float)
    flat_last = defaultdict(float)
    scaled_last = defaultdict(float)
    map_coins = defaultdict(lambda: defaultdict(float))
    if not db_path.exists() or not ent_path.exists():
        _DF_CACHE = ({}, {}, {}, {}, {})
        return _DF_CACHE

    j = lambda s: json.loads(s) if s else []
    db = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    try:
        tok = db.execute("SELECT * FROM TbExploreTokenGroupInfo WHERE ItemId=0").fetchone()
        if not tok:
            _DF_CACHE = ({}, {}, {})
            return _DF_CACHE
        eg_ids, eg_wts = j(tok["ExploreGroups"]), j(tok["ExploreWeights"])
        eegs = {
            r["GroupId"]: (j(r["EntityGroups"]), j(r["Weights"]))
            for r in db.execute("SELECT * FROM TbExploreEntityGroupInfo")
        }
        megs = {r["Id"]: dict(r) for r in db.execute("SELECT * FROM TbMapEntityGroupInfo")}
        rules = defaultdict(list)
        for r in db.execute("SELECT * FROM TbRewardRuleInfo"):
            rules[r["Id"]].append(dict(r))
        rand = {r["Id"]: dict(r) for r in db.execute("SELECT * FROM TbRandomRewardInfo")}
    finally:
        db.close()

    cls_comps = {}
    with ent_path.open(encoding="utf-8") as f:
        for line in f:
            d = json.loads(line)
            if d.get("in_catalog", True) or d["id"] not in cls_comps:
                cls_comps[d["id"]] = d["comps"]

    # Exclude event-gated ExploreGroups (e.g. G7 ActivityCompanion #220, G21 LinkageActivity #229)
    active_groups = []
    for gid, gw in zip(eg_ids, eg_wts):
        e_list, _ = eegs.get(gid, ([], []))
        if not e_list:
            continue
        is_event = all(
            "ActivityType" in (megs.get(mgid, {}).get("FilterCondition") or "")
            for mgid in e_list
        )
        if not is_event:
            active_groups.append((gid, float(gw)))
    eg_tot = sum(w for _, w in active_groups) or 1.0

    for gid, gw in active_groups:
        p_grp = gw / eg_tot
        e_list, w_list = eegs[gid]
        w_tot = float(sum(w_list)) or 1.0
        for mgid, mw in zip(e_list, w_list):
            m = megs.get(mgid)
            if not m:
                continue
            p_mg = p_grp * (float(mw) / w_tot)
            ents = j(m["Entitys"])
            ewts = j(m["Weights"]) if m["Weights"] else [1] * len(ents)
            ew_tot = float(sum(ewts)) or 1.0
            for eid, ew in zip(ents, ewts):
                p_ent = p_mg * (float(ew) / ew_tot)
                ar = sorted(set(_flat_ints(cls_comps.get(eid, {}).get("StageResultAwardComponent"))))
                for rid in ar:
                    if rid == 0:
                        continue
                    for rr in rules.get(rid, []):
                        cond = j(rr["Condition"]) if rr["Condition"] else {}
                        ids, wts, cnts = j(rr["IdList"]), j(rr["WeightList"]), j(rr["CountList"])
                        sr = j(rr["SubRankCountId"])
                        tw = float(sum(wts)) or 1.0
                        pct = float(rr["Percent"] or 0.0)
                        if not cond:
                            for i, it in enumerate(ids):
                                c = float(cnts[i]) if i < len(cnts) else 0.0
                                if c <= 0:
                                    continue
                                mult = 1.0
                                real_id = int(it)
                                if real_id in rand:
                                    rrand = rand[real_id]
                                    il = j(rrand["IdList"])
                                    if len(il) != 1:
                                        continue
                                    real_id = int(il[0])
                                    mult = 0.5 * (float(rrand["MinCount"]) + float(rrand["MaxCount"]))
                                ev = p_ent * pct * (float(wts[i]) / tw) * c * mult
                                got = amounts([(real_id, ev)])
                                if not got:
                                    continue
                                sr_id = int(sr[i]) if i < len(sr) and sr[i] else 0
                                is_last = bool(m.get("LastMapRefreshOnly"))
                                if is_last:
                                    target = scaled_last if sr_id == 6 else flat_last
                                else:
                                    target = scaled_any if sr_id == 6 else flat_any
                                for gk, gv in got.items():
                                    target[gk] += gv
                        elif "MapGroupId" in cond and int(cond.get("TagId", 0)) == 0:
                            mg_map = int(cond["MapGroupId"])
                            for i, it in enumerate(ids):
                                c = float(cnts[i]) if i < len(cnts) else 0.0
                                if c <= 0:
                                    continue
                                ev = p_ent * pct * (float(wts[i]) / tw) * c
                                for gk, gv in amounts([(int(it), ev)]).items():
                                    map_coins[mg_map][gk] += gv

    _DF_CACHE = (
        dict(flat_any), dict(scaled_any),
        dict(flat_last), dict(scaled_last),
        {k: dict(v) for k, v in map_coins.items()},
    )
    return _DF_CACHE


def _load_map_relic_drops():
    """Load exact per-island Destiny Fruit relic seal probabilities from data/map_relic_drops.json."""
    p = _ROOT / "data" / "map_relic_drops.json"
    if not p.exists():
        return {}
    with p.open(encoding="utf-8") as f:
        return json.load(f).get("maps", {})


def _tax_brackets(source="TradingPost", privilege=False):
    out = []
    for row in M.get("trade_tax", []):
        src, money, lo, hi, norm, priv = row
        if src == source and int(money) == 2:
            rate = (float(priv) if privilege else float(norm)) / 100.0
            width = -1.0 if float(hi) < 0 else float(hi) - float(lo) + 1.0
            out.append((float(lo), float(hi), width, rate))
    return out


def add(c, start):
    lvl_start = int(start.get("level", 1))
    real = start.get("real") or {}
    privilege = bool(real.get("trade_privilege") or start.get("trade_privilege"))
    if (start.get("inventory") or {}).get("330", 0) >= 1:
        privilege = True
    monthly_gross_used = float(real.get("monthly_gross", 0.0))
    market_band = c.config.get("market_band", "standard")
    price_idx = {"low": 4, "standard": 3, "high": 5}.get(market_band, 3)

    # Monthly Pass: +200 Dawnium/day
    if start.get("monthly_pass"):
        c.income(DAWN, 200.0)

    # Luminium (15) -> Dawnium (2) 1:1 exchange (walk.rs:1085) when Luminium isn't spent on Auction recipes
    c.uses["luminium to dawnium"] = Use(
        "Luminium -> Dawnium (1:1)",
        cost={LUMINIUM: 1.0},
        flat={DAWN: 1.0},
    )

    # Optional monthly USD spending budget (--monthly-budget): allocates across real decoded paid_packs.json
    # and automatically triggers TbAccumulatedPayAwardInfo cumulative top-up milestones.
    monthly_budget = float(c.config.get("monthly_budget", 0.0) or 0.0)
    packs_path = _ROOT / "site" / "public" / "data" / "paid_packs.json"
    if monthly_budget > 0.0 and packs_path.exists():
        pdata = json.loads(packs_path.read_text(encoding="utf-8")).get("packs", [])
        era_start_map = {k: int(v) for k, v in M.get("era_start", {}).items()}

        def _grant_pack_items(at_day, items_list, mult_k=1.0):
            for it_obj in items_list:
                iid = int(it_obj["id"])
                cnt = float(it_obj["count"]) * mult_k
                for gk, gv in amounts([(iid, cnt)]).items():
                    c.once[at_day, gk] += gv

        milestones = sorted(
            [p for p in pdata if p.get("category") == "milestone" and float(p.get("usd", 0)) > 0],
            key=lambda p: float(p["usd"]),
        )
        candidates = sorted(
            [
                p for p in pdata
                if p.get("category") != "milestone"
                and p.get("id") != "card_1"
                and float(p.get("usd", 0)) > 0
                and float(p.get("dawn_per_usd", 0)) > 0
            ],
            key=lambda p: -float(p.get("dawn_per_usd", 0)),
        )
        once_bought = set()
        prepay_used_season = set()
        ms_idx = 0
        cum_usd = 0.0
        n_months = max(1, (c.last - c.first) // 30 + 1)
        for m_idx in range(n_months):
            m_day = min(c.last, c.first + m_idx * 30)
            m_end = min(c.last, m_day + 29)
            left_usd = monthly_budget
            if start.get("monthly_pass") and left_usd >= 4.99:
                left_usd -= 4.99
                cum_usd += 4.99
                c.once[m_day, LUMINIUM] += 300.0
            timer_this_month = 0
            event_this_month = 0
            for p in candidates:
                if left_usd < 0.99:
                    break
                pid = p["id"]
                cat = p.get("category", "")
                cad = p.get("cadence", "once")
                usd = float(p["usd"])
                if usd > left_usd + 1e-6:
                    continue
                # Era gate for rank Growth Funds: e.g. "Growth Fund #1101 (Gold)"
                req_day = m_day
                if cat == "fund" and "(" in p.get("name", "") and ")" in p.get("name", ""):
                    rk_tag = p["name"].split("(")[-1].split(")")[0].strip()
                    if rk_tag in era_start_map:
                        if era_start_map[rk_tag] > m_end:
                            continue
                        req_day = max(m_day, era_start_map[rk_tag])
                if cad == "once":
                    if pid in once_bought:
                        continue
                    if cat == "timer":
                        if timer_this_month >= 4:
                            continue
                        timer_this_month += 1
                    once_bought.add(pid)
                    left_usd -= usd
                    cum_usd += usd
                    _grant_pack_items(req_day, p.get("items", []), 1.0)
                elif cat == "prepay":
                    s_bucket = m_idx // 2
                    if (pid, s_bucket) in prepay_used_season or any(x[1] == s_bucket for x in prepay_used_season):
                        continue
                    prepay_used_season.add((pid, s_bucket))
                    left_usd -= usd
                    cum_usd += usd
                    _grant_pack_items(req_day, p.get("items", []), 1.0)
                elif cad == "weekly":
                    max_k = min(4, int(left_usd // usd))
                    if max_k <= 0:
                        continue
                    for wk_i in range(max_k):
                        d_at = min(c.last, m_day + wk_i * 7)
                        left_usd -= usd
                        cum_usd += usd
                        _grant_pack_items(d_at, p.get("items", []), 1.0)
                elif cad == "event":
                    if event_this_month >= 8:
                        continue
                    lim = max(1, min(int(p.get("buy_limit", 1) or 1), int(left_usd // usd)))
                    event_this_month += 1
                    left_usd -= usd * lim
                    cum_usd += usd * lim
                    _grant_pack_items(min(c.last, m_day + 7), p.get("items", []), float(lim))
                elif cad == "daily":
                    max_k = min(30, int(left_usd // usd))
                    if max_k <= 0:
                        continue
                    left_usd -= usd * max_k
                    cum_usd += usd * max_k
                    _grant_pack_items(min(c.last, m_day + 14), p.get("items", []), float(max_k))
            while ms_idx < len(milestones) and float(milestones[ms_idx]["usd"]) <= cum_usd + 1e-6:
                _grant_pack_items(m_day, milestones[ms_idx].get("items", []), 1.0)
                ms_idx += 1
        c.limit(
            f"Paid budget ${monthly_budget:.2f}/mo (${cum_usd:,.2f} cumulative, {ms_idx} top-up milestones unlocked from paid_packs.json)",
            "paid_packs.json / TbPeriodicCardPayInfo / TbActivityGrowthFundInfo / TbActivityPrePayInfo / TbAccumulatedPayAwardInfo",
        )

    # Fatum Sigil (31) -> Stellatie (110) 100:1 (TbShopGoodsInfo 7013)
    c.uses["fatum sigil to stellatie"] = Use(
        "Fatum Sigil -> Stellatie",
        cost={FATUM_SIGIL: 100.0},
        flat={STELLATIE: 1.0},
    )

    # General Shop (Rolla): the stock of the rank held, once a day free and once more per refresh (TbShopInfo 1).
    # One stock is one lot of each line; a line's lot and price are the mean of what the shop can show at that rank.
    shop = M.get("general_shop", {})
    offers = shop.get("offers", [])[: len(RANKS)]
    shelf = lambda item: f"SHOP_LOT_{item}"
    lots, tiers = {}, defaultdict(list)     # lots: a dict, not a set, so the order is the same on every start
    lo = 1
    while lo < len(offers):
        hi = next((i for i in range(lo + 1, len(offers)) if offers[i] != offers[lo]), len(RANKS))
        if hi > c.ladders["rank"].start or hi >= len(RANKS):
            for item, cnt, price in offers[lo]:
                got = amounts([(int(item), float(cnt))])
                if price <= 0 or not got:
                    continue
                key = f"gen shop {item} rank {lo}"
                c.uses[key] = Use(f"General Shop {item}", cost={ROLLA: float(price), shelf(item): 1.0}, flat=got,
                                  needs=[("rank", lo)] if lo > 1 else [], until_rank=hi if hi < len(RANKS) else 0)
                lots[shelf(item)] = None
                tiers[item].append(key)
        lo = hi
    for i in lots:
        c.income(i, 1.0)
        c.hold[i] = 0.0             # gone with the day
    for keys in tiers.values():     # planned at one rank, bought at the rank held on the day
        for k in keys:
            c.versions[k] = keys
    for n, price in enumerate(shop.get("refresh", [])):
        c.uses[f"gen shop refresh {n + 1:02d}"] = Use(f"General Shop refresh {n + 1}", cost={ROLLA: float(price)}, flat={i: 1.0 for i in lots}, cap_daily=1.0)
    c.limit("General Shop: one stock a day and up to 10 refreshes, at the rank's lots and the mean discount", "TbShopInfo / TbShopGoodsPriceOffInfo")

    # Dawnium Offers: aggregate identical daily/visit discount tiers; keep merchant and escalating quick-buys
    daily_lv = int(CONSTS.get("daily_level", 10))
    # homes whose shop can be looked at each day: the guild's other members and the friends outside it (they change daily after
    # the reset: user, 2027-01-01). The best offers among them are bought, up to the week's limit.
    homes = max(0, int(c.config.get("guild_members", 40)) - 1) + max(0, int(c.config.get("unique_friends", 0)))
    agg_dv = {}
    for k, o in enumerate(M.get("dawnium_offers", [])):
        item = int(o["item"])
        cnt = float(o["count"])
        kind = o["kind"]
        got = amounts([(item, cnt)])
        if not got:
            continue
        if kind in ("daily", "visit"):
            price = float(o["price"])
            chance = float(o.get("chance", 1.0 if kind == "daily" else 0.0)) * (homes if kind == "visit" else 1)
            if price <= 0 or chance <= 0:
                continue
            item_key = tuple(sorted(str(gi) for gi in got.keys()))
            unit_price = round(price / max(cnt, 1e-9), 4)
            weekly = float(o.get("weekly", 1))
            key = (kind, item_key, unit_price)
            if key not in agg_dv:
                # Normalize each Use to 1 bundle (`got` at `price`), scaling `chance` cleanly
                agg_dv[key] = [price, got, chance, weekly, item]
            else:
                # Convert added chance into units of the first entry's bundle size
                base_price = agg_dv[key][0]
                agg_dv[key][2] += chance * (price / base_price)
        elif kind == "merchant":
            price = float(o["price"])
            chance = float(o.get("chance", 0.0))
            if price > 0 and chance > 0:
                c.uses[f"dawn merch {k} {item}@{price:.0f}"] = Use(
                    f"Merchant {item} @{price:.0f}D",
                    cost={DAWN: price, MERCH_TOKEN: 1.0 / max(chance, 1e-6)},
                    flat=got,
                )
        elif kind == "quick":
            req_lv = int(o.get("level", 1))
            req_map = int(o.get("map", 0))
            needs = [("level", req_lv)] if req_lv > 1 else []
            if req_map in FIRST:
                needs.append(("region", FIRST[req_map] + 1))
            is_daily = bool(o.get("daily", True))
            ranked = bool(o.get("ranked", False))
            for ri, rung in enumerate(o.get("ladder", [])):
                price, times = float(rung[0]), int(rung[1])
                if price <= 0:
                    continue
                kwargs = dict(
                    cost={DAWN: price},
                    needs=needs,
                )
                if ranked:
                    kwargs["scaled"] = got
                else:
                    kwargs["flat"] = got
                if times > 0:
                    if is_daily:
                        kwargs["cap_daily"] = float(times)
                    else:
                        kwargs["cap_once"] = float(times)
                c.uses[f"dawn quick {k}r{ri} {item}@{price:.0f}"] = Use(
                    f"Quick Buy {item} @{price:.0f}D",
                    **kwargs,
                )

    for idx_dv, ((kind, _ikey, _up), (price, got, chance, weekly, item)) in enumerate(sorted(agg_dv.items())):
        if kind == "daily":
            c.uses[f"dawn daily {idx_dv} {item}@{price:.0f}"] = Use(
                f"Daily Shop {item} @{price:.0f}D",
                cost={DAWN: price},
                flat=got,
                cap_daily=chance,
                needs=[("level", daily_lv)],
            )
        else:
            c.uses[f"dawn visit {idx_dv} {item}@{price:.0f}"] = Use(
                f"Home Visit {item} @{price:.0f}D",
                cost={DAWN: price},
                flat=got,
                cap_daily=chance,
                group_cap="home_visit_weekly",
                group_period="weekly",
                group_limit=weekly,
                needs=[("level", daily_lv)],
            )

    # Guild Shop: the lines on sale at the Shop building's level of the day (guild.rs; a known level is the least)
    guild_goods = M.get("guild", {}).get("goods", [])
    known = int(real.get("shop_level") or 0)
    shop_on = defaultdict(list)         # goods line: [first day, last day] stretches it is on sale
    for day, g in enumerate(guild_days(int(c.config.get("guild_members", 40)), c.last), 1):
        for k, line in enumerate(guild_goods[min(max(g["shop"], known), len(guild_goods) - 1)] if guild_goods else []):
            key = tuple(map(float, line))
            if shop_on[key] and shop_on[key][-1][1] == day - 1:
                shop_on[key][-1][1] = day
            else:
                shop_on[key].append([day, day])
    for (item, cnt, price, stock), (first, until) in ((key, s) for key, spans in sorted(shop_on.items()) for s in spans):
        if price <= 0 or until < c.first:
            continue
        k = f"from day {first} {cnt:g} for {price:g}"       # the same line has the same name however far the plan reaches
        item_i, open_ = int(item), dict(start_day=first, end_day=until, needs=[("level", 15)])
        # Selection chests (e.g. 6982 Lv 3 Guild Farm seed/animal box) expand into per-choice Uses sharing weekly stock
        chest = CHESTS.get(item_i)
        if chest and chest.get("choose") and int(chest.get("picks", 0)) > 0:
            for ci, opt in enumerate(chest["choose"]):
                got_opt = amounts(opt, cnt * float(chest["picks"]))
                if got_opt:
                    c.uses[f"guild shop {k} c{ci} {item_i}"] = Use(
                        f"Guild Shop {item_i} (choice {ci + 1})", cost={GUILD_TOKEN: price}, flat=got_opt, cap_weekly=stock,
                        group_cap=f"guild_chest_{k}_{item_i}", group_period="weekly", group_limit=stock, **open_)
            continue
        got = amounts([(item_i, cnt)])
        if got:
            c.uses[f"guild shop {k} {item_i}"] = Use(f"Guild Shop {item_i}", cost={GUILD_TOKEN: price}, flat=got, cap_weekly=stock, **open_)

    # Arena Shop (opens with Cinder Ridge map 12)
    arena_needs = [("region", FIRST[12] + 1)] if 12 in FIRST else []
    for k, (item, cnt, price, stock) in enumerate(M.get("arena", {}).get("goods", [])):
        got = amounts([(int(item), float(cnt))])
        if not got or price <= 0:
            continue
        c.uses[f"arena shop {k} {item}"] = Use(
            f"Arena Shop {item}",
            cost={ARENA_TOKEN: float(price)},
            flat=got,
            cap_weekly=float(stock),
            needs=arena_needs,
        )
    # its dishes: a few of many are on show each week. The odds count every dish as in the draw, also those of later
    # islands, so an early week is slightly better than counted.
    for g, group in enumerate(M.get("arena", {}).get("drawn", [])):
        total = sum(float(x[3]) for x in group["goods"])
        for item, cnt, price, weight, mp in group["goods"]:
            if int(item) not in DISH_ITEM_PTS:
                continue
            offered = min(1.0, float(group["shown"]) * float(weight) / total)
            for tier, share, cap in DISH_TIERS:
                c.uses[f"arena dish {g} {item} {tier}"] = Use(
                    f"Arena Shop dish {item} ({tier})",
                    cost={ARENA_TOKEN: float(price)},
                    flat={DISH_PTS: float(cnt) * DISH_ITEM_PTS[int(item)] * share},
                    cap_weekly=offered,
                    group_cap=f"dish {int(item)} {tier}", group_period="once", group_limit=cap,
                    needs=arena_needs + ([("region", FIRST[int(mp)] + 1)] if int(mp) in FIRST else []),
                )

    # 9 Island Kingdom Shops (maps 11..25 / coins 11,12,13,14,18,19,21,22,41), aggregated by (map, coin, unlock_spent, item, unit price)
    # Shop levels 1->4 unlock as coins are spent inside each island shop (TbShopLevelGroupInfo: 3,500 / 8,000 / 13,000).
    agg_isl = {}
    for row in M.get("island", []):
        mp, coin, unlock_spent, item, cnt, price, stock = row
        got = amounts([(int(item), float(cnt))])
        if not got or price <= 0 or cnt <= 0:
            continue
        key = (int(mp), int(coin), int(unlock_spent), int(item), round(float(price) / float(cnt), 4))
        if key not in agg_isl:
            agg_isl[key] = [got, float(price), float(stock)]
        else:
            agg_isl[key][2] += float(stock)
    isl_thresholds = {
        mp: sorted({u for (m, _c, u, _it, _up) in agg_isl if m == mp and u > 0})
        for mp in {m for (m, *_rest) in agg_isl}
    }
    isl_start_exp = real.get("island_shop_exp") or {}
    for mp, thresh_list in sorted(isl_thresholds.items()):
        if not thresh_list:
            continue
        exp_tok = f"ISLAND_SHOP_EXP_{mp}"
        s_exp = float(isl_start_exp.get(str(mp), isl_start_exp.get(mp, 0.0)) or 0.0)
        if s_exp > 0:
            c.have[exp_tok] += s_exp
        base_needs = [("region", FIRST[mp] + 1)] if mp in FIRST else []
        lad_steps = [
            Step(cost={exp_tok: float(th - prev)}, needs=list(base_needs))
            for prev, th in zip([0] + thresh_list[:-1], thresh_list)
        ]
        c.ladders[f"island_shop_lv_{mp}"] = Ladder(f"island_shop_lv_{mp}", 0, lad_steps, free=True)
    for k, ((mp, coin, unlock_spent, item, _up), (got, price, stock)) in enumerate(sorted(agg_isl.items())):
        needs = [("region", FIRST[mp] + 1)] if mp in FIRST else []
        flat_out = dict(got)
        if isl_thresholds.get(mp):
            exp_tok = f"ISLAND_SHOP_EXP_{mp}"
            flat_out[exp_tok] = flat_out.get(exp_tok, 0.0) + float(price)
            if unlock_spent > 0:
                lv_idx = isl_thresholds[mp].index(unlock_spent) + 1
                needs.append((f"island_shop_lv_{mp}", lv_idx))
        c.uses[f"island shop {mp}_{k} {item}"] = Use(
            f"Island {mp} Shop {item}",
            cost={coin: price},
            flat=flat_out,
            cap_once=stock,
            needs=needs,
        )

    TRADED_TIER = 5         # T: TbTradingPostItemInfo has only the gems of this tier; checked below
    # Piecewise progressive monthly Trading Post sales factored through TP_GROSS (TbTradeTaxRateInfo)
    # & optional CookingMaterial purchases
    brackets = _tax_brackets("TradingPost", privilege=privilege)
    if brackets:
        # Earliest island where each cooking ingredient spawns or is sold, so players can't buy unreached-era mats early
        ing_min_map = {}
        for grp in M.get("ingredient_nodes", []):
            for mp_row in grp.get("maps", []):
                mp = int(mp_row.get("map", 0))
                if mp in FIRST:
                    for iid in mp_row.get("items", {}):
                        ii = int(iid)
                        if ii not in ing_min_map or FIRST[mp] < FIRST[ing_min_map[ii]]:
                            ing_min_map[ii] = mp
        for iid, mp, _s in M.get("quick_sources", []):
            ii, mp = int(iid), int(mp)
            if mp in FIRST and (ii not in ing_min_map or FIRST[mp] < FIRST[ing_min_map[ii]]):
                ing_min_map[ii] = mp
        for row_isl in M.get("island", []):
            mp, ii = int(row_isl[0]), int(row_isl[3])
            if ii in INGREDIENTS and mp in FIRST and (ii not in ing_min_map or FIRST[mp] < FIRST[ing_min_map[ii]]):
                ing_min_map[ii] = mp

        tradable = [
            row for row in M.get("market", {}).get("items", [])
            if (int(row[0]) in FOLLOWED or int(row[0]) in TREE_MERGES) and row[price_idx] > 0
        ]
        allow_mkt_buy = not bool(c.config.get("no_market_buy"))
        TP_GROSS = "TP_GROSS"
        c.hold[TP_GROSS] = 0.0
        # Listings stand for a day at most and hold so many of an item. A: each is filled once a day
        SHELF = "SHELVES"
        c.hold[SHELF] = 0.0
        c.income(SHELF, float(M["market"]["shelves"][1 if privilege else 0]))
        for row in tradable:
            item_id = int(row[0])
            kind_m = str(row[2])
            gross, when = trade(c, row)
            c.uses[f"sell {item_id}"] = Use(
                f"Sell {item_id} (@{gross:.0f}D gross)",
                cost={**amounts([(item_id, 1.0)]), SHELF: 1.0 / float(row[11])},
                flat={TP_GROSS: gross},
                **when,
            )
            # Fantomon tree materials trade as their top tier; the plan holds them merged down (TbItemMergeInfo)
            if allow_mkt_buy and item_id in TREE_MERGES:
                c.uses[f"buy tree {item_id}"] = Use(
                    f"Trading Post Buy {item_id} @{gross:.0f}D",
                    cost={DAWN: gross},
                    flat=amounts([(item_id, 1.0)]),
                    **{**when, "needs": [("level", 30)] + when.get("needs", [])},
                )
            # Allow buying missing cooking ingredients on Trading Post at real Dawnium market price (never assumed free)
            if allow_mkt_buy and kind_m == "CookingMaterial" and item_id in INGREDIENTS:
                buy_needs = [("level", 30)]
                if item_id in ing_min_map:
                    buy_needs.append(("region", FIRST[ing_min_map[item_id]] + 1))
                c.uses[f"buy ing {item_id}"] = Use(
                    f"Trading Post Buy {item_id} @{gross:.0f}D",
                    cost={DAWN: gross},
                    flat={item_id: 1.0},
                    cap_daily=30.0,
                    **{**when, "needs": buy_needs + when.get("needs", [])},
                )
        # Gems trade as tier 5 ones of any kind, and are counted in the tier 1 gems they are merged from
        gems = [trade(c, row) for row in M.get("market", {}).get("items", []) if row[2] == "Gem"]
        if gems and not c.config.get("no_gems"):
            if any(g != gems[0] for g in gems) or any(int(row[0]) % 100 != TRADED_TIER for row in M["market"]["items"] if row[2] == "Gem"):
                raise ValueError("the gem kinds trade differently: one price no longer stands for all of them")
            (gross, when), merged = gems[0], GEM_COST[TRADED_TIER - 1]
            when = {**when, "needs": [("level", int(M["gems"]["level"]))] + when.get("needs", [])}
            c.uses["sell gem"] = Use(f"Sell a tier {TRADED_TIER} gem (@{gross:.0f}D gross)", cost={GEM_T1: merged, SHELF: 1.0 / float(next(r[11] for r in M["market"]["items"] if r[2] == "Gem"))}, flat={TP_GROSS: gross}, **when)
            if allow_mkt_buy:
                c.uses["buy gem"] = Use(f"Trading Post Buy a tier {TRADED_TIER} gem @{gross:.0f}D", cost={DAWN: gross}, flat={GEM_T1: merged}, **when)
        for bi, (_lo, _hi, width, rate) in enumerate(brackets):
            if 1.0 - rate <= 0:
                continue
            c.uses[f"tp tax band {bi}"] = Use(
                f"Trading Post tax band {bi} ({rate*100:.0f}% tax)",
                cost={TP_GROSS: 1.0},
                flat={DAWN: 1.0 - rate},
                cap_monthly=max(float(width), 0.0) if float(width) > 0 else 0.0,
            )

    # Destiny Fruit (115): Arborisfatum 6.0/day at Lv 31 (TbHangUpRewardInfo Id=100)
    # Zero hardcoded reserve caps: the LP decides on its own when to throw fruits vs hold for active event quests (e.g. Bingo task 11601).
    df = M.get("destiny_fruit", {})
    fruit_daily = float(df.get("daily", 6.0)) * BED_HOURS / 24.0      # the free Bed speed-up runs the tree too (TbFastHangUpInfo.ExtraHangUpRewardList)
    c.hold[FRUIT_THROWN_TODAY] = 0.0
    c.income(FRUIT, fruit_daily, ("level", 31))
    statue_cfg = M.get("table_rules", {}).get("statue", {})
    statue_xp = float(statue_cfg.get("level_up", 0.0))
    statue_p = float(statue_cfg.get("per_throw", 0.0))
    statue_pts = sum(float(v) for v in (statue_cfg.get("stats") or {}).values()) / 100.0
    df_flat_any, df_scaled_any, df_flat_last, df_scaled_last, df_coins = _load_destiny_fruit_ev()
    map_relics = _load_map_relic_drops()
    myst = _merchant_offers(_ROOT / "data" / "sxs.db") if (_ROOT / "data" / "sxs.db").exists() else []
    # Map seal qualities (data/map_relic_drops.json) -> conservative Auroral Badge pull equivalents
    # (10 badges = 1 pull; 1100 Blue 1.6%, 1101 Purple 0.5%, 1102 Orange 0.15%, 1110 Gold 0.03%).
    SEAL_TO_BADGE = {1100: (301, 10.0), 1101: (302, 10.0), 1102: (303, 10.0), 1110: (304, 10.0)}
    relic_pools = df.get("relic_pools", {})
    sorted_mps = sorted((int(k) for k in relic_pools.keys() if int(k) in FIRST), key=lambda m: FIRST[m])
    for idx_m, mp in enumerate(sorted_mps):
        next_mp = sorted_mps[idx_m + 1] if idx_m + 1 < len(sorted_mps) else None
        until_reg = (FIRST[next_mp] + 1) if next_mp is not None else 0
        base_flat = dict(df_flat_any)
        base_scaled = dict(df_scaled_any)
        base_flat[MERCH_TOKEN] = base_flat.get(MERCH_TOKEN, 0.0) + MERCH_VISIT
        base_flat[MYST_TOKEN] = base_flat.get(MYST_TOKEN, 0.0) + MYST_VISIT
        for token, chance, *_ in myst:
            base_flat[token] = base_flat.get(token, 0.0) + chance
        base_flat[FRUIT_THROWN_TODAY] = 1.0
        if statue_xp > 0 and statue_p > 0:
            base_flat[XP] = base_flat.get(XP, 0.0) + statue_p * statue_xp * 5000.0
        if statue_pts > 0 and statue_p > 0:
            base_flat[DISH_PTS] = base_flat.get(DISH_PTS, 0.0) + statue_p * statue_pts
        for ck, cv in df_coins.get(mp, {}).items():
            base_flat[ck] = base_flat.get(ck, 0.0) + cv
        for drop in map_relics.get(str(mp), {}).get("drops", []):
            grp = int(drop.get("map_entity_group", 0))
            ch = float(drop.get("chance_per_throw", 0.0))
            if grp in SEAL_TO_BADGE and ch > 0:
                bid, badges_per_seal = SEAL_TO_BADGE[grp]
                base_flat[bid] = base_flat.get(bid, 0.0) + ch * badges_per_seal
        # (a) Older-island throw (open forever after reaching mp): NO LastMapRefreshOnly bonus
        c.uses[f"fruit map {mp}"] = Use(
            f"Destiny Fruit (map {mp})",
            cost={FRUIT: 1.0},
            flat=dict(base_flat),
            scaled=dict(base_scaled),
            needs=[("level", 31), ("region", FIRST[mp] + 1)],
        )
        # (b) Frontier throw (only while mp is the player's furthest unlocked island): INCLUDES LastMapRefreshOnly (18.01%)
        front_flat = dict(base_flat)
        front_scaled = dict(base_scaled)
        for k, v in df_flat_last.items():
            front_flat[k] = front_flat.get(k, 0.0) + v
        for k, v in df_scaled_last.items():
            front_scaled[k] = front_scaled.get(k, 0.0) + v
        c.uses[f"fruit frontier {mp}"] = Use(
            f"Destiny Fruit frontier (map {mp})",
            cost={FRUIT: 1.0},
            flat=front_flat,
            scaled=front_scaled,
            needs=[("level", 31), ("region", FIRST[mp] + 1)],
            until_region=until_reg,
        )
    if map_relics:
        c.limit(
            "Per-island Destiny Fruit relic seals (1.6% Rare / 0.5% Epic / 0.15% Leg) & dynamic LastMapRefreshOnly bonus on current frontier island",
            "data/map_relic_drops.json / TbMapEntityGroupInfo",
        )

    # Lucky Bingo task 11601 (20 Destiny Fruits -> 1 Ticket 3000) is already counted inside M["events"]
    # via builder/src/events.rs under its fixed-completion assumption; do NOT add a duplicate Use here.
    db_path = _ROOT / "data" / "sxs.db"

    # Wheel of Destiny (TbWheelRewardInfo, consumes 1 Lucky Ticket 112)
    if db_path.exists():
        db = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        try:
            wrow = db.execute("SELECT RewardRuleIds FROM TbWheelRewardInfo WHERE WheelId=1").fetchone()
            wrules = {}
            if wrow:
                w_rids = json.loads(wrow[0])
                for rid, pct, idl, wtl, cntl in db.execute(
                    "SELECT Id, Percent, IdList, WeightList, CountList FROM TbRewardRuleInfo WHERE Id BETWEEN ? AND ?",
                    (min(w_rids), max(w_rids)),
                ):
                    wrules.setdefault(rid, []).append((pct, idl, wtl, cntl))
        finally:
            db.close()
        if wrow:
            w_rids = json.loads(wrow[0])
            n_slots = float(len(w_rids)) or 1.0
            w_flat = defaultdict(float)
            for rid in w_rids:
                for pct, idl, wtl, cntl in wrules.get(int(rid), []):
                    ids = json.loads(idl) if idl else []
                    wts = json.loads(wtl) if wtl else []
                    cnts = json.loads(cntl) if cntl else []
                    tw = float(sum(wts)) or 1.0
                    for ii, it in enumerate(ids):
                        ev = (float(pct or 0.0) * (float(wts[ii]) / tw) * (float(cnts[ii]) if ii < len(cnts) else 0.0)) / n_slots
                        for gk, gv in amounts([(int(it), ev)]).items():
                            w_flat[gk] += gv
            if w_flat:
                c.uses["wheel of destiny"] = Use(
                    "Wheel of Destiny (1 Lucky Ticket)",
                    cost={112: 1.0},
                    flat=dict(w_flat),
                )
                c.limit(f"Wheel of Destiny ({len(w_rids)} slots, 1 Lucky Ticket 112)", "TbWheelRewardInfo")

    # Mysterious Merchant (TraderClassId 8416: Shop 55 relics/pets and 56 skills above; Shop 58 Dawnium gourmet recipes, 0.15%/fruit)
    if db_path.exists():
        db = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        try:
            rec_shop_rows = db.execute(
                """SELECT grp.GroupId, g.Id, g.ItemId, g.Count, g.OriginalPrice, g.Weight, g.Condition
                   FROM TbShopGoodsGroupInfo grp, json_each(grp.ShopGoodsList) je, TbShopGoodsInfo g
                   WHERE grp.GroupId IN (4300, 4360) AND g.Id = je.value AND g.Currency = 2"""
            ).fetchall()
            # what he asks is one of these shares of the list price, each as likely (TbShopGoodsPriceOffInfo); the average is used
            asked = {int(i): sum(json.loads(v)) / len(json.loads(v)) for i, v in db.execute(
                "SELECT Id, PriceOffList FROM TbShopGoodsPriceOffInfo WHERE Id BETWEEN 4300 AND 4420 AND SubRank = 1") if v and json.loads(v)}
        finally:
            db.close()
        for token, _chance, name, price, got, level in myst:
            c.uses[f"myst {token}"] = Use(f"Mysterious Merchant: {name} @{price:.0f}D", cost={DAWN: float(price), token: 1.0},
                                          flat=dict(got), needs=[("level", max(31, level))])
        if myst or rec_shop_rows:
            c.limit(
                f"Mysterious Merchant (met by Destiny Fruit; relics, a Legendary Fantomon, skills, and {len(rec_shop_rows)} food offers)",
                "TbShopGroupInfo 55 / TbShopInfo 55, 56, 58 / TbShopGoodsInfo / TbShopGoodsPriceOffInfo",
            )
        if rec_shop_rows:
            # a visit shows 1 good of group 4300 (dishes and recipes) and 2 of group 4360 (TbShopInfo 58 GroupRandomCounts)
            picks_by_grp = {4300: 1.0, 4360: 2.0}
            wt_by_grp = defaultdict(float)
            for gid, _id, _iid, _cnt, _pr, wt, _cond in rec_shop_rows:
                wt_by_grp[int(gid)] += float(wt or 1.0)
            for gid, gid_good, iid, cnt, pr, wt, cond_raw in rec_shop_rows:
                iid, pr = int(iid), float(pr or 0) * asked.get(int(gid_good), 1.0)
                if (iid not in RECIPES and iid not in DISH_ITEM_PTS) or float(pr or 0) <= 0:
                    continue
                p_offer = min(1.0, picks_by_grp[int(gid)] * float(wt or 1.0) / wt_by_grp[int(gid)])
                cond = json.loads(cond_raw) if cond_raw else {}
                req_mp = int(cond.get("MapClassId", 0) or 0)
                r_needs = [("level", 31)]
                if req_mp in FIRST:
                    r_needs.append(("region", FIRST[req_mp] + 1))
                cost = {DAWN: float(pr), MYST_TOKEN: 1.0 / p_offer}
                if iid in RECIPES:
                    c.uses[f"myst rec {gid_good} {iid}"] = Use(
                        f"Shop 58 Recipe {iid} @{float(pr):.0f}D", cost=cost, flat={iid: float(cnt)}, cap_once=1.0, needs=r_needs)
                    continue
                for tier, share, cap in DISH_TIERS:
                    c.uses[f"myst dish {gid_good} {iid} {tier}"] = Use(
                        f"Shop 58 dish {iid} @{float(pr):.0f}D ({tier})", cost=dict(cost),
                        flat={DISH_PTS: float(cnt) * DISH_ITEM_PTS[iid] * share},
                        group_cap=f"dish {iid} {tier}", group_period="once", group_limit=cap, needs=r_needs)

    c.limit("Monthly Pass +200 Dawnium/day, +5% Bed XP (region.py), +5% Cart yield (cart.py) when enabled", "user flag")
    c.limit("Lucky Bingo task 11601 already included in M['events'] (events.rs); no duplicate Use", "TbBingoActivityInfo / TbTaskInfo 11601")
    c.limit("Fatum Sigil 100:1 Stellatie", "TbShopGoodsInfo 7013")
    c.limit("Daily/Visit/Merchant/Quick Dawnium offers & discount tiers", "TbShopInfo / TbShopGoodsPriceOffInfo / TbHomeVisitShopInfo")
    c.limit("Guild, Arena, and 9 Island Kingdom shops with resetting caps & shop level thresholds (3,500/8,000/13,000 coins spent)", "TbShopInfo / TbShopLevelGroupInfo / TbMapNationShopInfo")
    c.limit(
        f"Trading Post progressive monthly tax ({'Membership Badge' if privilege else 'Normal'}, band={market_band}, month1 gross={monthly_gross_used:.0f})",
        "TbTradeTaxRateInfo",
    )
    c.limit(f"Arborisfatum Destiny Fruit {fruit_daily:.1f}/day at Lv 31 + per-island throws", "TbHangUpInfo / TbHangUpRewardInfo 100")
