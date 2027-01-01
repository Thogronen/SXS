"""Events, Grand Treasure Hunt (with cross-week energy carryover), Daily Dungeons,
Demon Battlefield, Crucible/Split Mirage, Side Islands, Bounties, Team Challenges, Demon King, and Arena."""
import datetime, json, math, os, sqlite3, functools
from ..frame import Ladder, Step, Use
from ..tables import M, RANKS, SUB, ROOT, ARENA_TICKET, HUNT_ENERGY, ROLLA, AFFECTION_TOKEN, FRUIT_THROWN_TODAY, XP, amounts, first_rank, rank_tier, season_bounds, trade
from .region import FIRST, ORDER
from .stamina import STAMINA_SPENT_TODAY


@functools.cache
def _ship_rows():
    """{planet: {item: amount}}: what a layer of the spaceship maps pays once its planet is done: the pages of its story book,
    its eggs (each of its kinds as likely) and the achievements for that many layers (TbMapGalaxyLayerInfo, TbMapGalaxyEggInfo)."""
    out, path = {}, os.path.join(ROOT, "data", "sxs.db")
    db = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        rules = {}
        for rid, pct, ids, wts, cnts in db.execute("SELECT Id, Percent, IdList, WeightList, CountList FROM TbRewardRuleInfo"):
            rules.setdefault(rid, []).append((float(pct or 0.0), json.loads(ids or "[]"), json.loads(wts or "[]"), json.loads(cnts or "[]")))

        def pays(rule):
            got = {}
            for pct, ids, wts, cnts in rules[int(rule)]:
                for i, w, n in zip(ids, wts, cnts):
                    got[int(i)] = got.get(int(i), 0.0) + pct * float(w) / (float(sum(wts)) or 1.0) * float(n)
            return got

        eggs = {int(e): [int(x) for x in json.loads(r)] for e, r in db.execute("SELECT EggId, RuleIds FROM TbMapGalaxyEggInfo")}
        done = {}
        for group, need, reward in db.execute("SELECT GroupParams, CompleteParams, Reward FROM TbAchievementRawInfo WHERE AchievementType='MapGalaxyLayer'"):
            number = lambda x: int(x.strip("{}").split(":")[1])
            done[number(group), number(need)] = json.loads(reward)
        for group, layer, planet, story, n, kinds in db.execute("SELECT MapGroupId, GalaxyLayer, PlantMapId, ReadStoryBookAward, CountEgg, EggRange FROM TbMapGalaxyLayerInfo"):
            parts = [(x, 1.0) for x in map(pays, json.loads(story or "[]"))] + [(done.get((group, layer), {}), 1.0)]
            kinds = json.loads(kinds or "[]")
            parts += [(pays(x), float(n) / len(kinds)) for e in kinds for x in eggs[int(e)]]
            for got, k in parts:
                row = out.setdefault(int(planet), {})
                for i, v in got.items():
                    row[int(i)] = row.get(int(i), 0.0) + float(v) * k
    finally:
        db.close()
    return out


def _ship_layers():
    return {planet: dict(got) for planet, got in _ship_rows().items() if got}


def add(c, start):
    rank_bracket = int(c.config.get("rank_bracket", 100))
    bounties_per_day = float(c.config.get("bounties_per_day", 0.0))

    # ---- Dated Events (TbActivityInfo + free BattlePass + SevenDayTask + SignDays via builder events.rs)
    # Note: seven_day_scores is ALREADY inside M["events"] (verified in Step 3), so do NOT add it separately.
    bounds = season_bounds()
    s_start_by_num = {snum: st for snum, (st, _en) in bounds.items()}

    for snum, day_off, items in M.get("events", []):
        snum, day_off = int(snum), int(day_off)
        at = day_off if snum == 0 else s_start_by_num.get(snum, 10 ** 6) + day_off
        if c.first <= at <= c.last:
            for i, v in amounts(items).items():
                c.once[at, i] += v

    # Season sign-in (TbSeasonSignAwardInfo — not included in builder events.rs)
    for sid, day_off, rew in M.get("season_sign", []):
        at = s_start_by_num.get(int(sid), 10 ** 6) + int(day_off)
        if c.first <= at <= c.last:
            for i, v in amounts(rew).items():
                c.once[at, i] += v

    # ---- Grand Treasure Hunt (Auroradrasil Energy 17 carries over across weeks!)
    for hi, h in enumerate(M.get("hunt", [])):
        h_start = int(h["day"])
        h_days = int(h["days"])
        h_end = h_start + h_days - 1
        if h_end < c.first or h_start > c.last:
            continue
        item = int(h["item"])
        daily = float(h.get("daily", 0.0))
        once = float(h.get("once", 0.0))
        for d in range(max(c.first, h_start), min(c.last, h_end) + 1):
            c.once[d, item] += daily
            if d == h_start + 1 or d == h_start + 4:
                c.once[d, item] += once / 2.0
        # Goods: each buyable once per hunt; LP naturally saves energy across weeks for Lv 4/5 jackpots!
        # a tier's goods open with the energy spent in the same hunt: every good counts its price, a free ladder keeps the tiers
        tiers, spent = [float(x) for x in h.get("tiers", [0])], f"HUNT_SPENT_{hi}"
        c.ladders[f"hunt {hi}"] = Ladder(f"hunt {hi}", 0, [Step(cost={spent: b - a}, day=h_start) for a, b in zip(tiers, tiers[1:])],
                                         free=True, season_start=h_start, season_end=h_end)
        for gi, (tier_idx, g_item, g_cnt, g_price) in enumerate(h.get("goods", [])):
            got = amounts([(int(g_item), float(g_cnt))])
            if not got or g_price <= 0:
                continue
            c.uses[f"hunt {hi} g{gi} {g_item}"] = Use(
                f"Hunt #{hi+1} T{int(tier_idx)+1} {g_item}",
                cost={item: float(g_price)},
                flat={**got, spent: float(g_price)},
                needs=[(f"hunt {hi}", int(tier_idx))] if int(tier_idx) else [],
                start_day=max(c.first, h_start),
                end_day=min(c.last, h_end),
                cap_once=1.0,
            )

    # ---- Daily Dungeons: free and bought runs, spent on one island each; its pieces are worn (combat.rs expected_worn)
    src = M.get("gear_sources", {})
    entry = {}
    for dg in src.get("dungeons", []):
        if int(dg["map"]) in FIRST and float(dg.get("runs", 0.0)) > 0:
            entry.setdefault(int(dg["map"]), dg)        # the island's own run; the rated ones cost the same run
    if entry:
        opens = ("region", min(FIRST[mp] for mp in entry) + 1)
        first = next(iter(entry.values()))
        c.income("DUNGEON_RUN", float(first["runs"]), opens)
        c.hold["DUNGEON_RUN"] = float(first["hold"])
        for k, price in enumerate(src.get("buy", [])):
            c.uses[f"dungeon buy {k}"] = Use(f"Daily Dungeon run bought ({float(price):.0f} D)", cost={int(src["buy_item"]): float(price)},
                                             flat={"DUNGEON_RUN": 1.0}, cap_daily=1.0, needs=[opens])
        # an account that starts later: assumed to have made the free runs each day its island was the newest one open
        opened = {mp: next(int(M["era_start"][k]) for r in RANKS if r["level_limit"] >= dg["pieces"][0]["level"]
                           for k in M["era_start"] if r["sub"].startswith(k)) for mp, dg in entry.items()}
        before = {mp: int(float(dg["runs"]) * max(0, min([c.first] + [d for d in opened.values() if d > opened[mp]]) - opened[mp]))
                  for mp, dg in entry.items() if FIRST[mp] < start.get("region", 0)}
        # Each tier of an island, and its Hard version, costs the same run and pays the same materials. They open behind a level and a
        # day of their own (free ladders) and ask a Power on every run, which nobody asks of a higher rank than the dungeon's
        # (C: CombatRatingOrRankSuppressCondition, from TbGameSettings.SuppressUnlockRank on). The real fights ask more (year.dungeon_asks). A tier's Mythic has a season level of its own; Hard pays more pieces.
        opened_rank = lambda dg: int(M["era_start"].get(dg["rank"], 1)) + int(dg.get("days", 0))
        with sqlite3.connect(f"file:{os.path.join(ROOT, 'data', 'sxs.db')}?mode=ro", uri=True) as db:
            tier_of = dict(db.execute("select EntryMapClassId, Rank from TbDailyDungeonBattleInfo"))
            suppress = first_rank(db.execute("select SuppressUnlockRank from TbGameSettings").fetchone()[0])
        c.entry_power = {}
        for mp, own in entry.items():
            past = max(i for i, r in enumerate(RANKS) if rank_tier(r["sub"]) == tier_of[mp]) + 1
            versions, worn, reach = [], [], ("region", FIRST[mp] + 1)
            for n, dg in enumerate(d for d in src["dungeons"] if int(d["map"]) == mp):
                tier = mp + 100 * n
                a_run = float(dg["per_day"]) / float(dg["runs"])      # pieces a run
                for hard in (False, True) if dg.get("hard") else (False,):
                    power, a_day = dg["hard"] if hard else (float(dg["rating"]), dg["per_day"])
                    name, needs = f"{tier} Hard" if hard else f"{tier}", [reach]
                    if float(power) > 0:
                        c.ladders[f"gate {name}"] = Ladder(f"gate {name}", 0, [Step(needs=[reach, ("level", int(dg.get("level", 0)))], day=opened_rank(dg))], free=True)
                        needs.append((f"gate {name}", 1))
                    # the rooms' ore and the pieces their monsters drop, melted; the Pact's bonuses: a piece one quality higher
                    # (a boss's Legendary becomes the dungeon's Mythic), the rating reward twice
                    got, up, mythic = dg["rooms"][int(hard)]
                    rating = float(a_day) / float(dg["per_day"])
                    # what comes as shards is more of them than a whole piece breaks into; the whole ones are worn first
                    shard = f"SHARD_{dg['shard']}"
                    more = {shard: float(dg["extra"][int(hard)]) * a_run * rating}
                    plus = lambda *ds: {i: sum(d.get(i, 0.0) for d in ds) for i in {k: None for d in ds for k in d}}
                    c.uses[f"dungeon run {name}"] = Use(f"Daily Dungeon {name}", cost={"DUNGEON_RUN": 1.0}, needs=needs, power=float(power), outrank=max(past, suppress) if past < len(RANKS) else 0,
                                                        flat={f"DUNGEON_{tier}": rating, **plus(amounts(got), more)},
                                                        pact={"ascend": ({}, {f"DUNGEON_{tier}": float(mythic) / a_run, **amounts(up)}),
                                                              "twice": ({}, {f"DUNGEON_{tier}": rating, **more})})
                    c.entry_power[f"dungeon run {name}"] = float(power)
                    versions.append(f"dungeon run {name}")
                wear = math.ceil(len(dg["pieces"]) / a_run)         # runs until every slot has its piece
                c.ladders[f"dungeon_{tier}"] = Ladder(f"dungeon_{tier}", min(before.get(mp, 0), wear) if n == 0 else 0,
                                                      [Step(cost={f"DUNGEON_{tier}": 1.0}) for _ in range(wear)], block=5, strength=True)
                worn.append(f"dungeon_{tier}")
                # a piece that is not worn is broken into shards of its set; those are melted, or sold while the Trading Post takes them
                c.uses[f"dungeon melt {tier}"] = Use(f"Break spare dungeon pieces ({tier})", cost={f"DUNGEON_{tier}": 1.0}, flat={shard: float(dg["broken"]) * a_run})
                c.uses[f"shard melt {dg['shard']}"] = Use(f"Melt {dg['shard']}", cost={shard: 1.0}, flat=amounts(dg["shard_pays"]))
                offer = next((r for r in M.get("market", {}).get("items", []) if int(r[0]) == int(dg["shard"])), None)
                if offer:
                    price, when = trade(c, offer)
                    c.uses[f"sell {dg['shard']}"] = Use(f"Sell {dg['shard']} (@{price:.0f}D gross)", cost={shard: 1.0}, flat={"TP_GROSS": price}, **when)
            c.versions.update({v: versions for v in versions})
            c.pools.update({w: worn for w in worn})

    # ---- Demon Battlefield: a layer pays once, at the Power the game recommends for it (TbStagePartInfoDemonBattlefield),
    # once its track is open (TbFunctionLimitInfo). The layers of a track are cleared in order
    demon = M.get("demon", {})
    for track, (mp, region, rank) in enumerate(demon.get("gates", []), 1):
        layers = [(float(power), rew) for t, power, rew in demon["layers"] if t == track]
        if not layers or (mp and mp not in FIRST):
            continue
        needs = ([("region", ORDER.index((mp, max(region, 0))) + 1)] if mp else []) + ([("rank", first_rank(rank))] if rank else [])
        c.ladders[f"demon {track}"] = Ladder(f"demon {track}", 0,
            [Step(needs=needs, power=power, gives=amounts(rew)) for power, rew in layers], block=10, free=True)

    # ---- Crucible of Hieromon & Split Mirage (daily_events)
    # The tier rewards are daily (TbStepAwardInfo through DailyStepAwardId; C: SecretAreaUtils.IsAllDailyAwared,
    # IsTodayChallenged). A rank's phases take turns, each for its OpenDays (C: SelectSecretAreaInfo), so a day at that
    # rank pays the phases' ladders in that proportion. A: every tier of the ladder is reached at the player's own rank
    for gates, phases in M.get("daily_events", []):
        if not gates:
            continue
        # it opens with the first of its regions that is done
        opens = min((ORDER.index((int(mp), int(r))) for mp, r in gates if (int(mp), int(r)) in ORDER), default=None)
        if opens is None:
            continue
        paid = {}
        lowest = {rank_name: first_rank(rank_name) for rank_name, _ in phases}
        for rank_name, steps in sorted(phases, key=lambda x: lowest[x[0]]):
            sub = lowest[rank_name]
            cycle = sum(days_open for days_open, _rew in steps)
            if not cycle:
                continue
            a_day = {}
            for days_open, rew in steps:
                for i, v in amounts(rew).items():
                    a_day[i] = a_day.get(i, 0.0) + v * days_open / cycle
            if not paid:        # the lowest rank that has it: from the day the place is open
                for i, v in a_day.items():
                    c.income(i, v, ("region", opens + 1))
            else:               # a higher rank pays its own ladder instead
                for i in dict.fromkeys([*a_day, *paid]):
                    c.income(i, a_day.get(i, 0.0) - paid.get(i, 0.0), ("rank", sub))
            paid = a_day

    # ---- Arena Daily (unlocked with Cinder Ridge map 12)
    arena_gate = ("region", FIRST[12] + 1) if 12 in FIRST else ("level", 30)
    for i, v in amounts(M.get("arena", {}).get("daily", [])).items():
        c.income(i, v, arena_gate)
    # its challenges: a lost one pays 50 Arena Tokens, a won one 100. You pick whom you fight, so they are counted as won (user, 2026-12-28)
    arena = M.get("arena", {})
    if arena.get("win"):
        c.income(ARENA_TICKET, float(arena["free"]), arena_gate)
        c.uses["arena challenge"] = Use("Arena challenge", cost={ARENA_TICKET: 1.0}, flat={int(arena["coin"]): float(arena["win"])}, needs=[arena_gate])

    # ---- Side Islands (open 14 days after their rank era; TbMapWorldAloneInfo + FinishRewardRuleIds)
    era_start = M.get("era_start", {})
    si_rules = {}
    db_path = os.path.join(ROOT, "data", "sxs.db")
    if os.path.exists(db_path):
        db = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        try:
            for rid, pct, idl, wtl, cntl in db.execute("SELECT Id, Percent, IdList, WeightList, CountList FROM TbRewardRuleInfo WHERE Id BETWEEN 770 AND 779"):
                si_rules.setdefault(rid, []).append((pct, idl, wtl, cntl))
        finally:
            db.close()
    for row in M.get("side_islands", []):
        _entry, _ptype, pparam, rids = row
        # Parse Rank:'Silver',DayOffset:14
        if isinstance(pparam, str) and "Rank:" in pparam:
            rk = pparam.split("Rank:'")[1].split("'")[0]
            off = 14
            if "DayOffset:" in pparam:
                try:
                    off = int(pparam.split("DayOffset:")[1].split(",")[0].split("}")[0])
                except ValueError:
                    off = 14
            open_day = int(era_start.get(rk, 10 ** 6)) + off
            if c.first <= open_day <= c.last:
                for rid in (rids or []):
                    for pct, idl, wtl, cntl in si_rules.get(int(rid), []):
                        ids = json.loads(idl) if idl else []
                        wts = json.loads(wtl) if wtl else []
                        cnts = json.loads(cntl) if cntl else []
                        tw = float(sum(wts)) or 1.0
                        for ii, it in enumerate(ids):
                            ev = float(pct or 0.0) * (float(wts[ii]) / tw) * (float(cnts[ii]) if ii < len(cnts) else 0.0)
                            for i, v in amounts([(int(it), ev)]).items():
                                c.once[open_day, i] += v
                c.limit(f"Side island {_entry} opens day {open_day} ({rk}+{off}d) + finish reward", "TbMapWorldAloneInfo")

    # ---- What the side islands' areas pay once: open on their day, for the rank asked, at the Power for a quick clear
    ship = _ship_layers()
    for r in M.get("side_areas", []):
        if r["sub"] not in SUB: raise ValueError(f"a side island's area asks for a rank the planner does not know: {r['sub']}")
        name, k = f"side areas {r['rank']}", RANKS[SUB[r["sub"]]]
        steps = c.ladders.setdefault(name, Ladder(name, 0, [], block=12, free=True)).steps
        day, needs = int(era_start[r["rank"]]) + int(r["days"]), [("rank", SUB[r["sub"]])]
        if not steps or (steps[-1].day, steps[-1].needs, steps[-1].power) != (day, needs, r["power"]):
            steps.append(Step(gives={}, needs=needs, day=day, power=r["power"]))
        got = amounts([(i, flat + scaled * k["mult"]) for i, flat, scaled in r["loot"]])
        got[XP] = got.get(XP, 0.0) + M["table_rules"]["object_xp"] * k["xpf"] * r["objs"]
        for i, v in amounts(ship.pop(int(r["map"]), {})).items(): got[i] = got.get(i, 0.0) + v
        for i, v in got.items(): steps[-1].gives[i] = steps[-1].gives.get(i, 0.0) + v
    c.limit("Side islands' areas pay once: on their day, at their rank and the Power for a quick clear", "TbMapRegionInfo / map placements")

    # ---- Bounties (configurable daily count, default 0 — daily count is not in tables)
    if bounties_per_day > 0:
        rules = M.get("bounties", {}).get("rules", [])
        for _rid, item_id, cnt, _scale in rules:
            if int(item_id) in (ROLLA, AFFECTION_TOKEN):
                c.income(int(item_id), float(cnt) * bounties_per_day, ("level", 30))
        c.limit(f"Bounties ({bounties_per_day:.0f}/day, user flag)", "TbArrestMonsterInfo")

    # ---- Team Challenge & Demon King (bracketed by --rank-bracket, default 100)
    tc_reg = M.get("team_challenges", {}).get("regular", [])
    for rk, mode, typ, awd in tc_reg:
        if mode == "TeamChallenge2v2" and typ == "SignupFailed" and rk == "Silver":
            for i, v in amounts(awd).items():
                c.income(i, v / 14.0, ("level", 50))
            break

    # ---- Legion Boss HP-layer first-pass rewards (TbStagePartInfoLegionBoss, 460 layers)
    db_path = os.path.join(ROOT, "data", "sxs.db")
    if os.path.exists(db_path):
        db = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        try:
            lb_rows = db.execute("SELECT Layer, FirstPassReward FROM TbStagePartInfoLegionBoss ORDER BY Layer").fetchall()
            # US OpenTest free event bonuses (AppearanceGift, AdvertActivity, ActivityRandomBoss, ActivityFestivalBoss)
            server_start_str = c.config.get("server_start", "2026-12-12")
            try:
                s0 = datetime.date.fromisoformat(str(server_start_str))
            except ValueError:
                s0 = datetime.date(2026, 12, 12)
            us_dates = {}
            for gid, dstr in db.execute(
                "SELECT GroupId, Date FROM TbRegionReleaseTimeInfo WHERE Region='US' AND ReleaseType='OpenTest'"
            ):
                if dstr:
                    us_dates[gid] = datetime.date.fromisoformat(dstr.strip("()").split()[0])
            conds = {i: json.loads(x or "{}") for i, x in db.execute("SELECT ClassId, Condition FROM TbConditionInfo")}

            def met_here(i):
                """None: not known here (the server's number). As builder events.rs met_here."""
                if i == 999999999:
                    return False
                x = conds[i]
                if "RegionCodes" in x:
                    yes = "US" in x["RegionCodes"]
                elif "ReleaseTypes" in x:
                    yes = "OpenTest" in x["ReleaseTypes"]
                elif "DomainType" in x:         # A: an ordinary server, not a themed one
                    yes = x["DomainType"] == "Normal"
                elif "PlanesId" in x:
                    yes = None
                elif "Ids" in x:
                    either, parts = composite.get(str(i)) == "Or", [met_here(k) for k in x["Ids"]]
                    yes = either if either in parts else None if None in parts else not either
                else:
                    raise ValueError(f"condition {i} of an activity has a kind the planner does not read")
                return None if yes is None else yes != bool(x.get("Not"))

            def open_here(i):
                """Is a condition that names servers or releases met here?"""
                yes = True if not i or i <= 0 else met_here(i)
                if yes is None:
                    raise ValueError(f"condition {i} of an activity depends on something the planner does not know")
                return yes

            with open(os.path.join(ROOT, "data", "entities", "composite_types.json"), encoding="utf-8") as _f:
                composite = json.load(_f)
            closed = {(t, a) for t, a, i in db.execute("SELECT ActivityType, Id, OpenConditionId FROM TbActivityInfo") if not open_here(i)}
            acts = {
                (atype, aid): (dsrv, dur, fg)
                for atype, aid, dsrv, dur, fg in db.execute(
                    "SELECT ActivityType, Id, DaysSinceServerStart, Duration, FixedStartDateGroupId FROM TbActivityInfo"
                )
            }
            season_acts = {
                (atype, aid): (int(snum), int(off))
                for atype, aid, snum, off in db.execute(
                    "SELECT ActivityType, Id, Season, OpenTimeOffset FROM TbAstrologicalSeasonActivityInfo"
                )
                if off is not None and int(off) >= 0
            }
            def _act_day(atype, aid):
                if (atype, aid) in closed:
                    return None
                row = acts.get((atype, aid))
                if row:
                    dsrv, dur, fg = row
                    if fg in us_dates:
                        return (us_dates[fg] - s0).days + 1
                    if fg == 0 and dur > 0 and (atype, aid) not in season_acts:       # the season's own day goes first
                        return int(dsrv) + 1
                srow = season_acts.get((atype, aid))
                if srow:
                    snum, off_h = srow
                    st = s_start_by_num.get(snum)
                    if st is not None and st < 10 ** 6:
                        return st + off_h // 24
                return None

            ag_cnt = ag_dawn = 0
            for aid, rew_raw in db.execute("SELECT ActivityId, FreeAwardDict FROM TbActivityAppearanceGiftMapperInfo"):
                at = _act_day("AppearanceGift", aid)
                if at is not None and c.first <= at <= c.last and rew_raw:
                    ag_cnt += 1
                    rew = json.loads(rew_raw)
                    for i, v in amounts(rew).items():
                        c.once[at, i] += v
                        if i == 2:
                            ag_dawn += v

            ad_cnt = ad_dawn = 0
            for aid, rew_raw in db.execute("SELECT ActivityId, FreeAwardDcit FROM TbActivityAdvertInfo"):
                at = _act_day("AdvertActivity", aid)
                if at is not None and c.first <= at <= c.last and rew_raw:
                    ad_cnt += 1
                    rew = json.loads(rew_raw)
                    for i, v in amounts(rew).items():
                        c.once[at, i] += v
                        if i == 2:
                            ad_dawn += v

            rb_cat = "A" if rank_bracket <= 10 else "B" if rank_bracket <= 100 else "C"
            rb_cnt = 0
            rb_rules = {}
            for rid, pct, idl, wtl, cntl in db.execute("SELECT Id, Percent, IdList, WeightList, CountList FROM TbRewardRuleInfo"):
                rb_rules.setdefault(rid, []).append((pct, idl, wtl, cntl))
            for aid, day_off, cat, rids_raw in db.execute(
                "SELECT ActivityId, Day, AwardCategory, AwardRuleIds FROM TbActivityRandomBossAwardInfo WHERE AwardCategory=?",
                (rb_cat,),
            ):
                base_d = _act_day("ActivityRandomBoss", aid)
                if base_d is None or not rids_raw:
                    continue
                at = base_d + int(day_off) - 1
                if not (c.first <= at <= c.last):
                    continue
                rb_cnt += 1
                for rid in json.loads(rids_raw):
                    for pct, idl, wtl, cntl in rb_rules.get(int(rid), []):
                        ids = json.loads(idl) if idl else []
                        wts = json.loads(wtl) if wtl else []
                        cnts = json.loads(cntl) if cntl else []
                        tw = float(sum(wts)) or 1.0
                        for ii, it in enumerate(ids):
                            ev = float(pct or 0.0) * (float(wts[ii]) / tw) * (float(cnts[ii]) if ii < len(cnts) else 0.0)
                            for i, v in amounts([(int(it), ev)]).items():
                                c.once[at, i] += v

            # Overworld HP-segment popups (TbMonsterSegmentRewardInfo: 5x rule 51 map coin + 5x rule 52 Dawnium = 50 D/map)
            seg_rows = db.execute("SELECT DISTINCT MapClassId FROM TbMonsterSegmentRewardInfo").fetchall()
            seg_maps = [int(r[0]) for r in seg_rows if int(r[0]) in FIRST]
            rule51_coins = {}
            for pct, idl, wtl, cntl, cond_raw in db.execute(
                "SELECT Percent, IdList, WeightList, CountList, Condition FROM TbRewardRuleInfo WHERE Id=51"
            ):
                cond = json.loads(cond_raw) if cond_raw else {}
                mg = cond.get("MapGroupId")
                if mg is None:
                    continue
                ids = json.loads(idl) if idl else []
                wts = json.loads(wtl) if wtl else []
                cnts = json.loads(cntl) if cntl else []
                tw = float(sum(wts)) or 1.0
                for ii, it in enumerate(ids):
                    ev = float(pct or 0.0) * (float(wts[ii]) / tw) * (float(cnts[ii]) if ii < len(cnts) else 0.0)
                    rule51_coins.setdefault(int(mg), {})[int(it)] = rule51_coins.get(int(mg), {}).get(int(it), 0.0) + ev * 5.0
            for mp in seg_maps:
                gives = c.ladders["region"].steps[FIRST[mp]].gives
                gives[2] = gives.get(2, 0.0) + 50.0
                for ci, cv in amounts(rule51_coins.get(mp, {})).items():
                    gives[ci] = gives.get(ci, 0.0) + cv
            # Void Rift (TbStagePartInfoVoidFissure: 225 stages, 5 reward tiers across 10 awards/week)
            vf_tiers = [
                (50, (2700, 2702, 2703)),
                (100, (2704, 2706, 2707)),
                (130, (2708, 2710, 2711)),
                (160, (2712, 2714, 2715, 2716)),
                (190, (2717, 2719, 2720, 2721, 2722)),
            ]
            all_vf_rids = tuple(rid for _, rids in vf_tiers for rid in rids)
            vf_rules = {}
            for rid, pct, idl, wtl, cntl in db.execute(
                f"SELECT Id, Percent, IdList, WeightList, CountList FROM TbRewardRuleInfo WHERE Id IN ({','.join('?'*len(all_vf_rids))})",
                all_vf_rids,
            ):
                vf_rules.setdefault(rid, []).append((pct, idl, wtl, cntl))
            prev_vf = {}
            for gate_lv, rids in vf_tiers:
                cur_vf = {}
                for rid in rids:
                    for pct, idl, wtl, cntl in vf_rules.get(rid, []):
                        ids = json.loads(idl) if idl else []
                        wts = json.loads(wtl) if wtl else []
                        cnts = json.loads(cntl) if cntl else []
                        tw = float(sum(wts)) or 1.0
                        for ii, it in enumerate(ids):
                            ev = float(pct or 0.0) * (float(wts[ii]) / tw) * (float(cnts[ii]) if ii < len(cnts) else 0.0)
                            for i, v in amounts([(int(it), ev)]).items():
                                cur_vf[i] = cur_vf.get(i, 0.0) + v
                # 10 Void Fissure awards / week (matches PlayerData.VoidFissureData.AwardTimes = 10)
                for i in dict.fromkeys([*cur_vf, *prev_vf]):
                    delta = cur_vf.get(i, 0.0) - prev_vf.get(i, 0.0)
                    if delta != 0.0:
                        c.income(i, delta * (10.0 / 7.0), ("level", gate_lv))
                prev_vf = cur_vf
            fb_cnt = 0
            for aid, _layer, rew_raw in db.execute("SELECT ActivityId, Layer, DestroyAward FROM TbActivityFestivalBossLayerInfo"):
                at = _act_day("ActivityFestivalBoss", aid)
                if at is not None and c.first <= at <= c.last and rew_raw:
                    fb_cnt += 1
                    for i, v in amounts(json.loads(rew_raw)).items():
                        c.once[at, i] += v

            # ---- US-dated minigames & one-time little rewards (zero CN-only Douyin sidebar)
            mg_cnt = 0
            for tbl, col in (
                ("TbActivityJumpGameStageInfo", "Reward"),
                ("TbActivityMatch3GameStageInfo", "Reward"),
                ("TbActivityMiniGameScoreInfo", "Reward"),
                ("TbActivityMusicLivePopularityRewardInfo", "Reward"),
                ("TbActivtyLinkagePuzzleTaskInfo", "AwardDict"),
            ):
                cols = {r[1] for r in db.execute(f"PRAGMA table_info({tbl})")}
                if col not in cols or "ActivityId" not in cols:
                    continue
                for aid, rew_raw in db.execute(f"SELECT ActivityId, {col} FROM {tbl}"):
                    if not rew_raw:
                        continue
                    row_a = next((v for (t, k), v in acts.items() if k == aid), None)
                    if not row_a:
                        continue
                    dsrv, dur, fg = row_a
                    at = (us_dates[fg] - s0).days + 1 if fg in us_dates else (int(dsrv) + 1 if fg == 0 and dur > 0 else None)
                    if at is not None and c.first <= at <= c.last:
                        mg_cnt += 1
                        for i, v in amounts(json.loads(rew_raw)).items():
                            c.once[at, i] += v

            once_dawn = 0.0
            for typ, rew_raw in db.execute("SELECT Type, RewardDict FROM TbOnceRewardInfo"):
                if typ == "CloudDouMiniGameSidebar" or not rew_raw:
                    continue
                if c.first <= 1 <= c.last:
                    for i, v in amounts(json.loads(rew_raw)).items():
                        c.once[1, i] += v
                        if i == 2:
                            once_dawn += v
            for (rew_raw,) in db.execute("SELECT Reward FROM TbQAGameRewardInfo"):
                if rew_raw and c.first <= 1 <= c.last:
                    for i, v in amounts(json.loads(rew_raw)).items():
                        c.once[1, i] += v

            # ---- Additional US-dated small events, minigames & free rewards
            def _aid_day(aid_val: int):
                row_a = next((v for (t, k), v in acts.items() if k == aid_val), None)
                if not row_a:
                    return None
                dsrv, dur, fg = row_a
                return (us_dates[fg] - s0).days + 1 if fg in us_dates else (int(dsrv) + 1 if fg == 0 and dur > 0 else None)

            extra_ev_cnt = 0
            # Direct Reward/Awards/RewardDict/ShareReward US-dated event tables
            for tbl, col in (
                ("TbActivityCelebrationPhotoAlbumTaskInfo", "ShareReward"),  # tasks already in TbTaskInfo
                ("TbActivityFestivalCollectInfo", "RewardDict"),
                ("TbActivityKnowledgeQuizStageInfo", "Reward"),
                ("TbActivityMiniGameLevelInfo", "Awards"),
                ("TbDoubleKitchenActivityStageInfo", "Reward"),
            ):
                for aid, rew_raw in db.execute(f"SELECT ActivityId, {col} FROM {tbl}"):
                    if not rew_raw:
                        continue
                    at = _aid_day(aid)
                    if at is not None and c.first <= at <= c.last:
                        extra_ev_cnt += 1
                        for i, v in amounts(json.loads(rew_raw)).items():
                            c.once[at, i] += v

            # Anniversary map build (completion + per-building submit rewards; event currency)
            for aid, b_ids_raw, comp_raw in db.execute(
                "SELECT ActivityId, BuildingIds, CompletionRewardItems FROM TbAnniversaryMapBuildInfo"
            ):
                at = _aid_day(aid)
                if at is None or not (c.first <= at <= c.last):
                    continue
                extra_ev_cnt += 1
                if comp_raw:
                    for i, v in amounts(json.loads(comp_raw)).items():
                        c.once[at, i] += v
                if b_ids_raw:
                    b_ids = set(json.loads(b_ids_raw))
                    for bid, s_raw in db.execute("SELECT BuildingId, SubmitRewardItems FROM TbAnniversaryMapBuildItemInfo"):
                        if bid in b_ids and s_raw:
                            extra_ev_cnt += 1
                            for i, v in amounts(json.loads(s_raw)).items():
                                c.once[at, i] += v

            # Activity leaderboard rewards (conservative: match --rank-bracket or worst listed rank)
            gr_by_aid: dict[int, list[tuple[int, str]]] = {}
            for aid, rnk, rew_raw in db.execute("SELECT ActivityId, Ranking, Reward FROM TbActivityGameRewardInfo"):
                if rew_raw:
                    gr_by_aid.setdefault(aid, []).append((int(rnk), rew_raw))
            rb_target = int(getattr(c, "rank_bracket", 100) or 100)
            for aid, rows_gr in gr_by_aid.items():
                at = _aid_day(aid)
                if at is None or not (c.first <= at <= c.last):
                    continue
                rows_gr.sort()
                picked = next((rw for rnk, rw in rows_gr if rnk >= rb_target), rows_gr[-1][1])
                extra_ev_cnt += 1
                for i, v in amounts(json.loads(picked)).items():
                    c.once[at, i] += v

            # Free-only rows in TbGeneralActivityShopInfo (MoneyCostId=0); deduplicate (ActivityId, Award)
            seen_free_shop: set[tuple[int, str]] = set()
            for aid, rew_raw in db.execute(
                "SELECT ActivityId, Award FROM TbGeneralActivityShopInfo WHERE MoneyCostId=0 OR MoneyCostId IS NULL"
            ):
                if not rew_raw or (aid, rew_raw) in seen_free_shop:
                    continue
                seen_free_shop.add((aid, rew_raw))
                at = _aid_day(aid)
                if at is not None and c.first <= at <= c.last:
                    extra_ev_cnt += 1
                    for i, v in amounts(json.loads(rew_raw)).items():
                        c.once[at, i] += v

            # TbFreeRewardInfo: only US-dated ActivityFreeAwardGift links (skip PrePayGift & comeback)
            free_rew_map = {
                rid: rew_raw
                for rid, rew_raw, src in db.execute("SELECT Id, Reward, SourceOperate FROM TbFreeRewardInfo")
                if rew_raw and src == "ActivityFreeAwardGift"
            }
            for aid, atype, fg_id in db.execute(
                "SELECT Id, ActivityType, FreeAwardGiftId FROM TbActivityInfo WHERE FreeAwardGiftId > 0"
            ):
                if atype == "ActivityComeback" or fg_id not in free_rew_map:
                    continue
                at = _aid_day(aid)
                if at is not None and c.first <= at <= c.last:
                    extra_ev_cnt += 1
                    for i, v in amounts(json.loads(free_rew_map[fg_id])).items():
                        c.once[at, i] += v

            # Jigsaw minigame: Id matches ActivityId, AwardIds reference TbRewardRuleInfo
            rr_cache: dict[int, list[tuple[float, list[int], list[int], list[int]]]] = {}
            for rid, pct, items_raw, wts_raw, cnts_raw in db.execute(
                "SELECT Id, Percent, IdList, WeightList, CountList FROM TbRewardRuleInfo WHERE Id >= 70000"
            ):
                if items_raw and cnts_raw:
                    it_l = json.loads(items_raw)
                    cn_l = json.loads(cnts_raw)
                    wt_l = json.loads(wts_raw) if wts_raw else [1] * len(it_l)
                    rr_cache.setdefault(rid, []).append((float(pct or 0.0), it_l, wt_l, cn_l))
            for aid, a_ids_raw in db.execute("SELECT Id, AwardIds FROM TbActivityMinigameJigsawInfo"):
                if not a_ids_raw:
                    continue
                at = _aid_day(aid)
                if at is None or not (c.first <= at <= c.last):
                    continue
                for rid in json.loads(a_ids_raw):
                    for pct, it_list, wt_list, cn_list in rr_cache.get(rid, ()):
                        tw = sum(wt_list)
                        if pct > 0 and tw > 0:
                            extra_ev_cnt += 1
                            for iid, wt, cnt in zip(it_list, wt_list, cn_list):
                                for i, v in amounts({str(iid): cnt * pct * (wt / tw)}).items():
                                    c.once[at, i] += v

            # One-time guide/fixed rewards (TbFixedRewardInfo) & preview rewards (TbPreviewActivityInfo)
            fixed_dawn = 0.0
            if c.first <= 1 <= c.last:
                for (rew_raw,) in db.execute("SELECT Reward FROM TbFixedRewardInfo"):
                    if rew_raw:
                        for i, v in amounts(json.loads(rew_raw)).items():
                            c.once[1, i] += v
                            if i == 2:
                                fixed_dawn += v
            for aid, rew_raw in db.execute("SELECT Id, Award FROM TbPreviewActivityInfo"):       # a season's preview opens days before it
                at = _act_day("PreviewActivity", aid)
                if rew_raw and at is not None and c.first <= at <= c.last:
                    for i, v in amounts(json.loads(rew_raw)).items():
                        c.once[at, i] += v
                        if i == 2:
                            fixed_dawn += v

            # Lucky Bingo (100% table-driven from TbActivityInfo, TbBingoActivityInfo, TbTaskInfo,
            # TbBingoActivityGridInfo, and TbBingoActivityLineInfo — zero hardcoded fruit counts or reserve rules!):
            # 1) Remove builder/src/events.rs's static pre-baked Bingo payout from c.once so quests are actually earned.
            # 2) Wire every task in TbBingoActivityInfo.TaskIdList directly from TbTaskInfo (Stamina, Arena, Login, Fruit)
            #    into event-scoped Bingo Tickets, and wire each board RoundId as a ticket-consuming Use.
            bingo_cnt = 0
            bingo_tasks_cache = {}
            for t_cid, t_rt, t_ct, t_ac, t_fc, t_rw in db.execute(
                "SELECT ClassId, RefreshType, CompletedTimes, AcquestCondition, FinishCondition, Reward FROM TbTaskInfo WHERE TaskType LIKE 'BingoActivity%'"
            ):
                bingo_tasks_cache[int(t_cid)] = (
                    str(t_rt or "None"),
                    max(1, int(t_ct or 1)),
                    json.loads(t_ac) if t_ac else {},
                    json.loads(t_fc) if t_fc else {},
                    json.loads(t_rw) if t_rw else {},
                )
            for b_aid, b_start, b_days in M.get("bingo", []):
                b_end = b_start + b_days - 1
                if b_end < c.first or b_start > c.last:
                    continue
                brow = db.execute(
                    "SELECT ItemId, SingleCostCount, TaskIdList, RoundAwardDict FROM TbBingoActivityInfo WHERE Id=?",
                    (int(b_aid),),
                ).fetchone()
                if not brow:
                    continue
                tkt_item_id = str(brow[0])
                single_cost = max(1.0, float(brow[1] or 1.0))
                t_list = json.loads(brow[2]) if brow[2] else []
                rdict = json.loads(brow[3]) if brow[3] else {}
                r_keys = sorted(int(k) for k in rdict.keys())
                if not r_keys:
                    continue

                # Step A: Subtract the exact static estimate builder/src/events.rs added to M["events"] for this Bingo ID
                static_draws = 0.0
                for tid in t_list:
                    tinfo = bingo_tasks_cache.get(int(tid))
                    if tinfo:
                        rt_s, _ct_i, _ac_d, _fc_d, rw_d = tinfo
                        static_draws += float(rw_d.get(tkt_item_id, 0.0)) * (7.0 if rt_s == "Daily" else 1.0)
                static_draws /= single_cost
                rem_static = static_draws
                for r_id in r_keys:
                    g_rows = [json.loads(g[0]) for g in db.execute("SELECT GridAward FROM TbBingoActivityGridInfo WHERE RoundId=?", (r_id,)) if g[0]]
                    l_rows = [json.loads(l[0]) for l in db.execute("SELECT LineAward FROM TbBingoActivityLineInfo WHERE RoundId=?", (r_id,)) if l[0]]
                    n_cells = max(1, len(g_rows))
                    f_st = min(1.0, max(0.0, rem_static / float(n_cells)))
                    rem_static -= f_st * float(n_cells)
                    st_tot = {}
                    for gr in g_rows:
                        for gi, gv in amounts(gr, f_st).items():
                            st_tot[gi] = st_tot.get(gi, 0.0) + gv
                    for lr in l_rows:
                        for li, lv in amounts(lr, f_st ** 4).items():
                            st_tot[li] = st_tot.get(li, 0.0) + lv
                    if f_st >= 1.0:
                        for ri, rv in amounts(rdict.get(str(r_id)) or {}).items():
                            st_tot[ri] = st_tot.get(ri, 0.0) + rv
                    for d_off in range(7):
                        d_at = b_start + d_off
                        if c.first <= d_at <= c.last:
                            for si_k, si_v in st_tot.items():
                                c.once[d_at, si_k] = max(0.0, c.once[d_at, si_k] - si_v / 7.0)

                # Step B: Wire every quest in TaskIdList directly from TbTaskInfo -> event-scoped ticket token
                tkt_tok = f"BINGO_TKT_{b_aid}"
                bingo_cnt += 1
                for tid in t_list:
                    tinfo = bingo_tasks_cache.get(int(tid))
                    if not tinfo:
                        continue
                    rt_s, ct_i, ac_d, fc_d, rw_d = tinfo
                    rew_tkts = float(rw_d.get(tkt_item_id, 0.0))
                    if rew_tkts <= 0:
                        continue
                    req_lv = int(ac_d.get("Level", 1) or 1)
                    t_needs = [("level", req_lv)] if req_lv > 1 else []
                    fc_item = int(fc_d.get("ClassId", 0) or 0)
                    fc_cnt = float(fc_d.get("Count", 0.0) or 0.0)
                    is_daily = (rt_s == "Daily")
                    if fc_item == 115 and fc_cnt > 0:
                        c.uses[f"bingo {b_aid} task {tid}"] = Use(
                            f"Bingo #{b_aid} Task {tid} ({fc_cnt:.0f} Fruits -> {rew_tkts:.0f} Tkt)",
                            cost={FRUIT_THROWN_TODAY: fc_cnt},
                            flat={tkt_tok: rew_tkts},
                            start_day=max(c.first, b_start),
                            end_day=min(c.last, b_end),
                            cap_daily=float(ct_i) if is_daily else 0.0,
                            cap_once=0.0 if is_daily else float(ct_i),
                            needs=t_needs,
                        )
                    elif fc_item == 57 and fc_cnt > 0:
                        c.uses[f"bingo {b_aid} task {tid}"] = Use(
                            f"Bingo #{b_aid} Task {tid} ({fc_cnt:.0f} Stamina -> {rew_tkts:.0f} Tkt)",
                            cost={STAMINA_SPENT_TODAY: fc_cnt},
                            flat={tkt_tok: rew_tkts},
                            start_day=max(c.first, b_start),
                            end_day=min(c.last, b_end),
                            cap_daily=float(ct_i) if is_daily else 0.0,
                            cap_once=0.0 if is_daily else float(ct_i),
                            needs=t_needs,
                        )
                    else:
                        if fc_d.get("StageType") == "Arena" and 12 in FIRST:
                            t_needs = [*t_needs, ("region", FIRST[12] + 1)]
                        if is_daily:
                            for d_at in range(max(c.first, b_start), min(c.last, b_end) + 1):
                                c.once[d_at, tkt_tok] += rew_tkts * float(ct_i)
                        else:
                            c.once[max(c.first, b_start), tkt_tok] += rew_tkts * float(ct_i)

                # Step C: Wire each Bingo Board (RoundId) sequentially (Board r+1 requires Board r draws)
                prev_gate_tok = None
                prev_n_cells = 0
                for r_idx, r_id in enumerate(r_keys):
                    g_rows = [json.loads(g[0]) for g in db.execute("SELECT GridAward FROM TbBingoActivityGridInfo WHERE RoundId=?", (r_id,)) if g[0]]
                    l_rows = [json.loads(l[0]) for l in db.execute("SELECT LineAward FROM TbBingoActivityLineInfo WHERE RoundId=?", (r_id,)) if l[0]]
                    n_cells = max(1, len(g_rows))
                    cell_ev = {}
                    for gr in g_rows:
                        for gi, gv in amounts(gr, 1.0 / float(n_cells)).items():
                            cell_ev[gi] = cell_ev.get(gi, 0.0) + gv
                    for lr in l_rows:
                        for li, lv in amounts(lr, 1.0 / float(n_cells)).items():
                            cell_ev[li] = cell_ev.get(li, 0.0) + lv
                    for ri, rv in amounts(rdict.get(str(r_id)) or {}, 1.0 / float(n_cells)).items():
                        cell_ev[ri] = cell_ev.get(ri, 0.0) + rv
                    b_cost = {tkt_tok: single_cost}
                    if prev_gate_tok is not None and prev_n_cells > 0:
                        b_cost[prev_gate_tok] = float(prev_n_cells) / float(n_cells)
                    if r_idx + 1 < len(r_keys):
                        next_gate_tok = f"BINGO_GATE_{b_aid}_{r_idx + 1}"
                        cell_ev[next_gate_tok] = 1.0
                        prev_gate_tok = next_gate_tok
                        prev_n_cells = n_cells
                    if cell_ev:
                        c.uses[f"bingo {b_aid} board {r_idx + 1}"] = Use(
                            f"Bingo #{b_aid} Board {r_idx + 1} Draw",
                            cost=b_cost,
                            flat=cell_ev,
                            start_day=max(c.first, b_start),
                            end_day=min(c.last, b_end),
                            cap_once=float(n_cells),
                        )

            c.limit(
                f"Lucky Bingo table-driven quests & boards ({bingo_cnt} events; LP decides fruit throws from TbTaskInfo & board cells)",
                "TbBingoActivityInfo / TbBingoActivityGridInfo / TbBingoActivityLineInfo / TbTaskInfo",
            )
            c.limit(
                f"US-dated minigames ({mg_cnt} rows), extra events ({extra_ev_cnt} rows) & one-time rewards (TbOnceRewardInfo {once_dawn:.0f}D + TbFixedRewardInfo/TbPreviewActivityInfo {fixed_dawn:.0f}D + TbQAGameRewardInfo)",
                "TbActivityJumpGameStageInfo / TbActivityMatch3GameStageInfo / TbActivityMiniGameScoreInfo / TbActivityMusicLivePopularityRewardInfo / TbActivtyLinkagePuzzleTaskInfo / TbActivityCelebrationPhotoAlbumTaskInfo / TbActivityFestivalCollectInfo / TbActivityKnowledgeQuizStageInfo / TbActivityMiniGameLevelInfo / TbDoubleKitchenActivityStageInfo / TbAnniversaryMapBuildInfo / TbAnniversaryMapBuildItemInfo / TbActivityGameRewardInfo / TbGeneralActivityShopInfo / TbFreeRewardInfo / TbActivityMinigameJigsawInfo / TbFixedRewardInfo / TbPreviewActivityInfo / TbOnceRewardInfo / TbQAGameRewardInfo",
            )
        finally:
            db.close()
        if lb_rows:
            n_lv = len(c.ladders["level"].steps)
            c.conquest = [min(max(15, 15 + int(n / len(lb_rows) * 245)), n_lv) for n in range(len(lb_rows))]
            for idx_lb, (_layer, rew_raw) in enumerate(lb_rows):
                if not rew_raw:
                    continue
                rew = json.loads(rew_raw)
                # Spread first-pass layers monotonically across Lv 15..260 (exact table totals, zero double-count)
                est_lv = c.conquest[idx_lb]
                for i, v in amounts(rew).items():
                    c.ladders["level"].steps[est_lv - 1].gives[i] = c.ladders["level"].steps[est_lv - 1].gives.get(i, 0.0) + v
            c.limit(f"Legion Boss HP-layer first-pass awards ({len(lb_rows)} layers)", "TbStagePartInfoLegionBoss")
        c.limit(
            f"US-dated free events: {ag_cnt} AppearanceGift ({ag_dawn:.0f}D), {ad_cnt} Advert ({ad_dawn:.0f}D), {rb_cnt} RandomBoss days, {fb_cnt} FestivalBoss layers",
            "TbActivityAppearanceGiftMapperInfo / TbActivityAdvertInfo / TbActivityRandomBossAwardInfo / TbActivityFestivalBossLayerInfo",
        )

    c.limit("Dated events, free passes & 7-day tasks (deduplicated)", "TbActivityInfo / TbTaskInfo / TbSevenDayTaskScoreRewardInfo")
    c.limit("Grand Treasure Hunt energy carryover across weeks", "TbActivePayInfo / TbShopLevelGroupInfo")
    c.limit("Daily Dungeons, Demon Battlefield, Crucible/Split Mirage & Arena daily", "TbDungeonInfo / TbDemonBattlefieldInfo / TbArenaInfo")
