"""Permanent power & guild systems: Fantomons, Companions, Classes, Gems, Cooking,
Guild Boss/Work/War/Donations, Plot Tools, and Legion Library."""
from collections import defaultdict
from ..frame import Ladder, Step, Use, blocks
from ..tables import (
    M, RANKS, SUB, DAWN, LUMINIUM, GUILD_TOKEN,
    BASIC_TREATS, TREATS_XP, AFFINITY_FP, GIFTS_FP, ROLLA, BOND_TRINKET,
    GEM_LINES, GEM_COST, GEM_T1, PACT, INGREDIENTS, SEASONINGS, RECIPES, DISH_PTS, DISH_TIERS, amounts,
)
from .region import FIRST, ORDER
from ..strength import GEM_LADDERS, guild_days
from ..tables import first_rank, season_bounds


def add(c, start):
    lvl_start = int(start.get("level", 1))
    real = start.get("real") or {}
    rank_bracket = int(c.config.get("rank_bracket", 100))

    # ---- Fantomons (pet level ladder, paid in Basic Treats 1500 units -> XP)
    pet_exp = M.get("pet_exp", [])
    if pet_exp:
        top_pet = min(len(pet_exp) - 1, max(r.get("pet_cap", 0) for r in RANKS))
        treat_xp_base = TREATS_XP.get(BASIC_TREATS, 10.0)
        pet_need = lambda lv: next((i for i, r in enumerate(RANKS) if r.get("pet_cap", 0) >= lv), len(RANKS) - 1)
        steps = [Step()]
        for lv in range(1, top_pet):
            delta_xp = max(0.0, float(pet_exp[lv + 1]) - float(pet_exp[lv]))
            steps.append(Step(
                cost={BASIC_TREATS: delta_xp / max(treat_xp_base, 1.0)},
                needs=[("rank", pet_need(lv + 1))],
            ))
        start_pet = 1
        if start.get("pet_xp"):
            pxp = float(start["pet_xp"])
            start_pet = max(1, sum(1 for x in pet_exp[:top_pet + 1] if float(x) <= pxp) - 1)
        start_pet_gacha = max(0, int(real.get("pet_pulls", start.get("pet_pulls", 0))) // 10)
        # What else ten pulls give at the published odds: tree materials and Summon Crystals
        roll, shop = M["pet_roll"], M["pet_shop"]
        crystal = int(shop["coin"])
        side = amounts([(int(i), 10.0 * float(n)) for i, n in roll["stuff"] if int(i) != crystal])
        side[crystal] = 10.0 * sum(float(n) for i, n in roll["stuff"] if int(i) == crystal)
        chest_open = [("level", int(roll["level"]))]
        c.ladders["pet"] = Ladder("pet", start_pet, steps, block=10, strength=True)
        size, end = blocks(10, 8000)
        c.ladders["pet_gacha"] = Ladder(
            "pet_gacha",
            min(start_pet_gacha, end),
            [Step(cost={BOND_TRINKET: 10.0}, gives=dict(side), needs=chest_open) for _ in range(end)],
            block=size,
            strength=True,
        )
        # Legendary Fantomons bought as such (the Mysterious Merchant, economy.py)
        c.ladders["pet_copy"] = Ladder("pet_copy", 0, [Step(cost={"FANTOMON_LEG": 1.0}) for _ in range(50)], block=blocks(1, 50)[0], strength=True)
        # The Fantomon shop: a Legendary one or its shards once a week, Mythic ones of a kind each
        bounds, mythic = season_bounds(), {}
        for item, n, price, stock, share, quality, merge, pieces, season, day in shop["goods"]:
            if quality == "Gold":                               # sold twice under two release stages: the later day counts
                mythic[int(item)] = (float(price), max(mythic.get(int(item), (0, 1))[1], bounds.get(int(season), (10 ** 6,))[0] + int(day) - 1 if season else 1))
                continue
            what = {"FANTOMON_LEG": n * pieces / merge} if quality == "Orange" else amounts([(int(item), float(n))]) if not quality else {}
            if what:                                            # Epic ones come with the first pulls
                name = "crystal Legendary" if pieces == merge else f"crystal {item}"
                c.uses[name] = Use(f"Summon Crystals: {name[8:]}", cost={crystal: float(price)}, flat=what, needs=chest_open, cap_weekly=float(stock))
        for item, (price, day) in mythic.items():
            c.uses[f"crystal {item}"] = Use(f"Summon Crystals: {M['items'].get(str(item), item)}", cost={crystal: price}, flat={"FANTOMON_MYT": 1.0}, needs=chest_open, cap_once=1.0, start_day=max(c.first, day))
        c.ladders["pet_mythic"] = Ladder("pet_mythic", 0, [Step(cost={"FANTOMON_MYT": 1.0}) for _ in mythic], block=1, strength=True)
        # Fantomon Ability Trees (M["standard_trees"]: 3 families 1530 Essence / 1540 Wool / 1550 Egg, 1 step = one node)
        std_trees = M.get("standard_trees", [])
        raw_start_trees = real.get("pet_tree_nodes", start.get("pet_tree_nodes")) or [0, 0, 0]
        for ti, t_rows in enumerate(std_trees[:3]):
            t_steps = []
            for rk_s, cost_arr, _add in t_rows:
                c_pairs = [(int(cost_arr[j]), float(cost_arr[j + 1])) for j in range(0, len(cost_arr), 2)]
                t_needs = [("level", 10)]
                if rk_s in SUB and SUB[rk_s] > 0:
                    t_needs.append(("rank", SUB[rk_s]))
                t_steps.append(Step(cost=amounts(c_pairs), needs=t_needs))
            st_i = int(raw_start_trees[ti]) if ti < len(raw_start_trees) else 0
            c.ladders[f"pet_tree_{ti}"] = Ladder(
                f"pet_tree_{ti}",
                max(0, min(st_i, len(t_steps))),
                t_steps,
                block=100,
                strength=True,
            )
        c.limit("Fantomon level ladder (Basic Treats equiv, rank-capped)", "TbPetLevelInfo / TbSystemLevelLimitInfo")
        c.limit("10 Bond Trinkets per Fantomon gacha 10-pull (Poisson unique-species EV + rule-20400 tree mats)", "TbChestInfo 6003 / TbRewardRuleInfo 20400 / TbPetInfo")
        if std_trees:
            c.limit("Fantomon Ability Trees across 3 material families (1530 Essence / 1540 Wool / 1550 Egg + Guild Farm crops)", "TbPetAbilityInfo / TbItemMergeInfo / TbLegionMapHangUpMaterialInfo")

    # ---- Companions (unlocked by island/level/journal gates from M["unlock"], NOT guessed from rank)
    # Every companion has its own affinity bar. One step of the ladder is gift points worth a companion's first level;
    # strength.rs hands them to the companion where they add the most Power and holds each at the cap of the rank.
    friend = M.get("friend", [])
    if friend:
        unlocks = M.get("unlock", [])
        unit = float(friend[1][0])
        full = int(len(unlocks) * float(friend[-1][0]) / unit)
        size = lambda n: 5 if n <= 20 else 20 if n <= 100 else 100 if n <= 500 else 500 if n <= 2000 else 5000     # solver only
        had = int(float(start.get("affinity") or 0.0) / unit)
        c.ladders["affinity"] = Ladder("affinity", had, [Step(cost={AFFINITY_FP: unit}) for _ in range(full)], block=size, strength=True)
        c.limit(
            f"Companion affinity: a bar of its own for each of {len(unlocks)} companions, open by island and level, capped by rank",
            "TbNpcFriendshipLevelInfo / TbNpcUnlockItemInfo",
        )

    # Bond Odyssey: every stage is won once, from the day its season begins (T: TbFunctionLimitInfo NpcAdventure, the server's rank).
    # A: a stage is won at its recommended Power. Ten stages are one step (ten tries a day; the achievements go by ten),
    # the first is a step of its own: it opens the Vista Dispatch
    rows, steps, bounds = M.get("odyssey", []), [], season_bounds()
    for n, (season, rating, rank, _score, pays) in enumerate(rows):
        if int(season) not in bounds:
            break
        if n < 2 or n % 10 == 0:
            steps.append(Step(day=bounds[int(season)][0]))
        steps[-1].power = float(rating)
        for i, v in amounts([(i, flat + scaled * RANKS[SUB[rank]]["mult"]) for i, flat, scaled in pays]).items():
            steps[-1].gives[i] = steps[-1].gives.get(i, 0.0) + v
    c.ladders["odyssey"] = Ladder("odyssey", 0, steps, block=4, free=True)
    c.limit(f"Bond Odyssey: {len(rows)} stages, each won once at its recommended Power", "TbNpcAdventureInfo / TbStageInfo")

    # Vista Dispatch (Companion Adventures): open once the first stage of the Odyssey is won (T: TbFunctionLimitInfo NpcAdventureTravel)
    tr = M.get("travel", {})
    if tr and tr.get("trips", 0) > 0:
        trips = float(tr["trips"])
        base_item = int(tr.get("base_item", BASIC_TREATS))
        base_cnt = float(tr.get("base_count", 0.0)) * trips
        for i, v in amounts([(base_item, base_cnt)]).items():
            c.income(i, v, ("odyssey", 1))
        for q in tr.get("qualities", []):
            share = float(q.get("share", 0.0)) * trips
            chance = float(q.get("chance", 0.0))
            for item, cnt in q.get("items", []):
                for i, v in amounts([(int(item), float(cnt) * share * chance)]).items():
                    c.income(i, v, ("odyssey", 1))
        c.limit("Companion Vista Dispatch expected daily yields", "TbNpcAdventureInfo")

    # ---- Classes: badges come with the prayers and buy levels, the next class needs its levels and its tutor (classes.rs)
    lines = M.get("classes", {}).get("lines", {})
    line_id = c.config.get("class_line", "Shushi")
    line_rows = lines.get(line_id) or lines.get("Shushi", [])
    for i, s in enumerate(line_rows[1:], 1):
        if s["tutor"] and tuple(s["tutor"]) in ORDER:
            c.tutors[i] = ORDER.index(tuple(s["tutor"])) + 1
    held = start.get("classes") or []
    c.class_start = f"{','.join(str(int(x)) for x in held)}@{int(real.get('prayers', start.get('prayers', 0)))}" if held else "-@0"
    c.limit(
        f"Class levels from the badges of the prayers made; each next class at its levels and its tutor ({' -> '.join(s.get('name', s['id']) for s in line_rows)})",
        "TbProfessionBaseInfo / TbProfessionLevelCostInfo / TbSkillRankInfo",
    )

    # ---- Gems (real merge-costed Tier-1 economy using TbGemMergeInfo & open socket counts)
    gem_cfg = M.get("gems", {})
    gem_lv = int(gem_cfg.get("level", 100))
    if GEM_LINES and not c.config.get("no_gems"):
        # Daily Tier-1 gem equivalent income from Split Mirage (Joint Strike) and Team Challenge boxes
        for i, v in amounts(gem_cfg.get("joint", [])).items():
            c.income(i, v, ("level", gem_lv))
        seen_team, paid = set(), defaultdict(float)        # paid: (mode, item) -> a day, at the ranks before
        for rk, mode, box_id, cnt in gem_cfg.get("team", []):
            key = (mode, rk)
            if key in seen_team:
                continue
            seen_team.add(key)
            req_r = next((idx for idx, r in enumerate(RANKS) if r["sub"].startswith(rk)), None)
            if req_r is None:
                continue
            for i, v in amounts([(int(box_id), float(cnt) / 14.0)]).items():
                v, paid[mode, i] = v - paid[mode, i], v         # a rank's prize replaces the one before
                if req_r > 0:
                    c.income(i, v, ("rank", req_r))
                else:
                    c.income(i, v, ("level", gem_lv))
        c.flow_factor[GEM_T1] = lambda lv: 1.0 + PACT["gems"][int(lv.get("astral", 0))]
        # One ladder per gem a piece can hold: the first gem of all five pieces, the second, ... A step is one gem one tier higher, at
        # the tier 1 gems its merge takes on average. Season by season a piece holds more (T: InlayGemCount); the gear level each
        # socket asks for is checked by the engine (strength.rs `gem_stats`), which also says which kind goes where
        high = min(int(t) for t, high in M["gems"]["high_merge"] if high)       # from this tier on the merge has a rank of its own
        pieces = len({slot for slot, _lv in M["gems"]["sockets"]})
        bounds, holds = season_bounds(), {int(s["season"]): int(s["gems"]) for s in M["season_config"]}
        worth = len(GEM_LINES) * GEM_COST[int(real.get("gem_tier", start.get("gem_tier", 0))) - 1] if int(real.get("gem_tier", start.get("gem_tier", 0))) > 0 else 0.0
        for k, name in enumerate(GEM_LADDERS, 1):
            opens = min((bounds[n][0] for n, g in holds.items() if n in bounds and g >= k), default=None)
            steps, had = [], 0
            for t in range(1, min(len(GEM_COST), len(GEM_LINES[0]["tiers"])) + 1):
                price = GEM_COST[t - 1] - (GEM_COST[t - 2] if t > 1 else 0.0)
                for _piece in range(pieces):
                    steps.append(Step(cost={GEM_T1: price}, needs=[("level", gem_lv)] + ([("rank", first_rank(M["gems"]["high_rank"]))] if t >= high else []), day=opens or 10 ** 6))
                    if worth >= price - 1e-9 and had == len(steps) - 1 and t <= int(real.get("gem_tier", start.get("gem_tier", 0))):
                        worth, had = worth - price, len(steps)
            c.ladders[name] = Ladder(name, had, steps, block=pieces, strength=True)
        c.limit(
            "Gems: every socket by itself, at what the merges take on average",
            "TbGemInfo / TbGemMergeInfo / TbEquipInlaySiteInfo / TbAstrologicalSeasonConfig",
        )

    # ---- Cooking (real recipes from commissions/Shop 58/Auction, General Shop Rolla seasonings,
    #      shared-cap wild ingredient nodes, active overworld gathering, Island Shops & Trading Post)
    dishes = M.get("dishes", {}).get("list", [])
    if dishes and not c.config.get("no_cooking"):
        # 1) Shared daily wild ingredient node caps (20 / 10 / 5 touches per day; player picks best unlocked island)
        for gi, grp in enumerate(M.get("ingredient_nodes", [])):
            cap = float(grp.get("cap", 0.0))
            if cap <= 0:
                continue
            cap_tok = f"ING_CAP_{gi}"
            c.income(cap_tok, cap, ("level", 15))
            c.hold[cap_tok] = cap
            for mp_row in grp.get("maps", []):
                mp = int(mp_row.get("map", 0))
                if mp not in FIRST:
                    continue
                got = amounts(mp_row.get("items", {}))
                if not got:
                    continue
                c.uses[f"gather ing g{gi} m{mp}"] = Use(
                    f"Wild Ingredient Node G{gi + 1} (map {mp})",
                    cost={cap_tok: 1.0},
                    flat=got,
                    needs=[("region", FIRST[mp] + 1)],
                )

        # 2) Uncapped overworld TouchCook nodes & passive monster-1200 drops (M["quick_sources"], 1h/day active budget)
        QUICK_SEC = "QUICK_PLAY_SEC"
        c.income(QUICK_SEC, 3600.0, ("level", 15))
        c.hold[QUICK_SEC] = 3600.0
        for qi, (iid, mp, secs) in enumerate(M.get("quick_sources", [])):
            iid, mp, secs = int(iid), int(mp), float(secs)
            if secs <= 0 or iid not in INGREDIENTS:
                continue
            q_needs = [("region", FIRST[mp] + 1)] if mp in FIRST else [("level", 15)]
            c.uses[f"quick ing {qi} {iid} m{mp}"] = Use(
                f"Overworld Gather {iid} (map {mp})",
                cost={QUICK_SEC: secs},
                flat={iid: 1.0},
                needs=q_needs,
            )

        # 3) Recipe unlocks: 1 copy of recipe `rec` (from commissions, Shop 58 Dawnium, or Auction Luminium) unlocks 30 cooks
        recipe_lumi = {int(rid): float(pr) for rid, pr in M.get("recipe_prices", [])}
        has_lumi = c.have.get(LUMINIUM, 0.0) > 0 or c.base.get(LUMINIUM, 0.0) > 0 or any(i == LUMINIUM for _, i in c.once)
        unlocked_recs = set()
        for rec in sorted(RECIPES):
            c.uses[f"unlock rec {rec}"] = Use(
                f"Learn Recipe {rec}",
                cost={rec: 1.0},
                flat={f"KNOWN_{rec}": 30.0},
                cap_once=1.0,
            )
            unlocked_recs.add(rec)
            if has_lumi and rec in recipe_lumi and recipe_lumi[rec] > 0:
                c.uses[f"auction rec {rec}"] = Use(
                    f"Auction Recipe {rec} @{recipe_lumi[rec]:.0f}L",
                    cost={LUMINIUM: recipe_lumi[rec]},
                    flat={rec: 1.0},
                    cap_once=1.0,
                    needs=[("level", 30)],
                )

        # 4) Dish cooking uses: Tier 1 (cooks 1..10 at 100% stat efficiency) & Tier 2 (cooks 11..30 at 50% efficiency)
        #    1 DISH_PTS = +100 raw Base*Percent points (+1% permanent base stat)
        wired_dishes = 0
        for d in dishes:
            did = int(d["id"])
            rec = int(d.get("recipe", 0))
            mats = d.get("mats", [])
            props = d.get("props", {})
            pts = sum(float(v) for v in props.values()) / 100.0
            if not mats or pts <= 0:
                continue
            cost_dict = {}
            possible = True
            for mi, mc in mats:
                mi, mc = int(mi), float(mc)
                if mi in SEASONINGS:
                    cost_dict[ROLLA] = cost_dict.get(ROLLA, 0.0) + mc * SEASONINGS[mi]
                elif mi in INGREDIENTS:
                    cost_dict[mi] = cost_dict.get(mi, 0.0) + mc
                else:
                    possible = False
                    break
            if not possible:
                continue
            if rec > 0 and rec in unlocked_recs:
                cost_dict[f"KNOWN_{rec}"] = 1.0
            wired_dishes += 1
            for tier, share, cap in DISH_TIERS:
                c.uses[f"cook dish {did} {tier}"] = Use(
                    f"Cook Dish {did} ({tier})",
                    cost=dict(cost_dict),
                    flat={DISH_PTS: share * pts},
                    group_cap=f"dish {did} {tier}", group_period="once", group_limit=cap,     # with the bought ones
                    needs=[("level", 30)],
                )

        max_dish_pts = 2400
        steps = [Step(cost={DISH_PTS: 1.0}, needs=[("level", 30)]) for _ in range(max_dish_pts)]
        # Compute starting DISH_PTS from captured account's eaten dish counts using exact 1.0 / 0.5 / 0.2 / 0.05 tiers
        dish_pts_by_id = {
            int(d["id"]): sum(float(v) for v in d.get("props", {}).values()) / 100.0
            for d in dishes
        }
        start_dish_pts = 0.0
        for did_s, cnt_s in (real.get("dishes") or {}).items():
            n_c = max(0, int(cnt_s))
            eff_n = (
                min(n_c, 10) * 1.0
                + max(0, min(n_c, 30) - 10) * 0.5
                + max(0, min(n_c, 50) - 30) * 0.2
                + max(0, n_c - 50) * 0.05
            )
            start_dish_pts += eff_n * dish_pts_by_id.get(int(did_s), 1.0)
        c.ladders["dish"] = Ladder("dish", min(int(round(start_dish_pts)), len(steps)), steps, block=20, strength=True)
        c.limit(
            f"Cooking: {wired_dishes} permanent-stat dishes (10x 100% + 20x 50%), General Shop Rolla seasonings, shared wild caps (20/10/5), commission + Shop-58 recipes, Island & Trading Post ingredients",
            "TbCookingInfo / TbCookingPropEffectFullInfo / TbShopGoodsInfo / TbTradingPostItemInfo",
        )

    # ---- Guild Work, Free Donation, Paid Donations, Guild Boss (2x/day at Lv 15), Guild War
    g = M.get("guild", {})
    token_bonus = float(real.get("guild_token_bonus", 0.0))
    work_day = float(g.get("work_a_day", 0.0)) * (1.0 + token_bonus)
    free_tok = float(g.get("tokens_a_day", 0.0))
    c.income(GUILD_TOKEN, free_tok + work_day, ("level", 15))
    for i, v in amounts(g.get("war_a_week", [])).items():
        c.income(i, v / 7.0, ("level", 15))
    # Guild Boss daily (verified zero double-count in Step 2.2)
    gb = M.get("guild_boss", {})
    fights = float(gb.get("daily_fights", 0))
    if fights > 0:
        for key in ("join", "kill"):
            for i, v in amounts(gb.get(key, []), fights).items():
                c.income(i, v, ("level", 15))
    # The guild's treasury, buildings and Library are everyone's, not the player's: guild.rs plays them from the tables
    # and the plan only gets the dates. 401 / 402 therefore never enter the player's stock.
    # Paid Dawnium donations (TbLegionDonateInfo Times=2..5): exact costs {20, 50, 100, 200} D grant 300 tokens (the 500 of 400/401/402 go to the guild).
    # MineGather tool rentals packed into M["guild"]["donations"] by economy.rs (150 D / 300 D) grant tokens too.
    DONATE_COSTS = {20, 50, 100, 200}
    for k, (d_cost, t_gain) in enumerate(g.get("donations", [])):
        if d_cost <= 0 or t_gain <= 0:
            continue
        if int(round(d_cost)) in DONATE_COSTS and int(round(t_gain)) == 300:
            c.uses[f"guild donate {k}"] = Use(
                f"Guild Donation ({d_cost:.0f}D)",
                cost={DAWN: float(d_cost)},
                flat={GUILD_TOKEN: float(t_gain)},
                cap_daily=1.0,
                needs=[("level", 15)],
            )
        else:
            c.uses[f"guild tool rent {k}"] = Use(
                f"Guild Mine Tool Rental ({d_cost:.0f}D)",
                cost={DAWN: float(d_cost)},
                flat={GUILD_TOKEN: float(t_gain)},
                cap_daily=1.0,
                group_cap="mine_tool_rent",
                group_period="daily",
                group_limit=1.0,
                needs=[("level", 15)],
            )
    # Guild War bracket result awards (configurable via --rank-bracket, default 100)
    for r_lo, r_hi, awd in M.get("guild_war_results", []):
        if int(r_lo) <= rank_bracket <= int(r_hi):
            for i, v in amounts(awd).items():
                c.income(i, v / 7.0, ("level", 15))
            break

    # ---- Guild Library: the glyph levels the guild has studied by each day (guild.rs), for every member from Lv 15
    days = guild_days(int(c.config.get("guild_members", 40)), c.last)
    steps, was = [], 0
    for day, g_day in enumerate(days, 1):
        steps += [Step(day=day, needs=[("level", 15)])] * (g_day["glyphs"] - was)
        was = max(was, g_day["glyphs"])
    if steps:
        start_lib = max(0, min(int(real.get("library_level", start.get("library_level", 0))), len(steps)))
        c.ladders["library"] = Ladder("library", start_lib, steps, block=1, free=True, strength=True)
        c.limit("Guild Library glyphs: treasury from donations and stations (paid every 60 s), cheapest open building and glyph first, members at work all day",
                "TbLegionMapBuildingLevelInfo / TbLegionMapSkillStudyLevelInfo / TbGameSettings.LegionMapSetting")

    # ---- Configurable Plot Helps (--plot-helps-per-day, default 0: TbGameSettings.LegionMapSetting.LifeHangUpInteractReward = {3: 1})
    plot_helps = float(c.config.get("plot_helps_per_day", 0.0))
    if plot_helps > 0:
        c.income(3, plot_helps * 1.0, ("level", 15))  # Affection Token (3): 1 per help (AF032)

    # ---- Affection Prayers. A: user, 2027-01-01: the week's most tokens come in, so much a day
    love = M.get("affection")
    if love:
        gate = ("rank", next(i for i, r in enumerate(RANKS) if r["sub"] == love["rank"]))
        token = int(love["token"])
        c.income(token, float(love["week"]) / 7.0, gate)
        c.uses["affection prayer"] = Use("Affection Prayer", cost={token: float(love["cost"])}, flat=amounts([(i, v) for i, v, grows in love["gives"] if not grows]),
                                         scaled=amounts([(i, v) for i, v, grows in love["gives"] if grows]), needs=[gate])
        c.limit("Affection Prayers: 1,000 tokens a week, 25 a prayer", "TbGameSettings.FriendCoinWeeklyLimit / TbGachaInfo / TbChestInfo 6001")

    c.limit(f"Guild work/free donate/boss (2x/day)/war (bracket={rank_bracket})", "TbLegionDonateInfo / TbGameSettings / TbLegionFightResultAwardInfo")
