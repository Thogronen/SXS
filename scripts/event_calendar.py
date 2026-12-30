"""Pure table-driven Event & Unlock Calendar + Dynamic Daily/Weekly Checklist.

Works identically from manual inputs (normal mode) or any account JSON (no capture code referenced).

Usage:
  python scripts/calendar.py --day 15 --level 75 --rank Silver1 --region US --server-start 2026-12-12
  python scripts/calendar.py --input captures/live_1226_stats_plan_input.json --window 21 --json out.json
"""
import argparse, datetime, json, math, os, sqlite3, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT, "data", "sxs.db")
MODEL_PATH = os.path.join(ROOT, "sim_port", "data", "planner_model.json")

# Player-facing labels for TbActivityInfo.ActivityType
ACTIVITY_LABELS = {
    "ActivePay": "Grand Treasure Hunt",
    "ActivePayShop": "Grand Treasure Hunt Shop",
    "BattlePass": "Battle Pass",
    "BingoActivity": "Lucky Bingo",
    "ScratchCard": "Scratch Card",
    "Puzzle": "Puzzle Event",
    "ActivitySign": "Sign-In Event",
    "SevenDayTask": "7-Day Launch Tasks",
    "ActivityGrowthFund": "Growth Fund",
    "AppearanceGift": "Appearance Gift",
    "ActivityGacha": "Limited Gacha",
    "ActivityFestivalStage": "Festival Stage",
    "ActivityFestivalShop": "Festival Shop",
    "FestivalMinigame": "Festival Minigame",
    "ActivityTask": "Event Tasks",
    "ActivityHomeVisit": "Home Visit Event",
    "ActivityOutputAddition": "Output Boost Event",
    "ActivityDomainBoss": "Domain Boss Event",
    "ActivityRandomBoss": "Random Boss Event",
    "ActivityDifficultyChallenge": "Challenge Event",
}

# Rank display names matching the planner model
def _load_model():
    with open(MODEL_PATH, encoding="utf-8") as f:
        return json.load(f)


def _rank_index(model, rank_str):
    if not rank_str:
        return 1
    for i, r in enumerate(model["ranks"]):
        if rank_str in (r["sub"], r["name"]):
            return i
    return 1


def _rank_label(model, idx):
    if 0 <= idx < len(model["ranks"]):
        return model["ranks"][idx]["name"]
    return str(idx)


def _parse_server_date(date_str):
    if not date_str:
        return None
    s = str(date_str).strip().strip("()")
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.datetime.strptime(s, fmt).date()
        except ValueError:
            pass
    return None


def _load_region_dates(db, region="US", release_type="OpenTest"):
    out = {}
    for gid, date_str in db.execute(
        "SELECT GroupId, Date FROM TbRegionReleaseTimeInfo WHERE Region = ? AND ReleaseType = ?",
        (region, release_type),
    ):
        dt = _parse_server_date(date_str)
        if dt is not None:
            out[int(gid)] = dt
    return out


def _duration_days(hours):
    if not hours or hours <= 0:
        return 0
    return max(1, math.ceil(float(hours) / 24.0))


def _load_settings(db):
    row = db.execute(
        "SELECT AssistFriendCoinDailyLimit, FriendCoinWeeklyLimit, LegionBossDailyChallengeTimes, LegionMapSetting "
        "FROM TbGameSettings LIMIT 1"
    ).fetchone()
    assist_daily = int(row[0]) if row and row[0] is not None else 0
    friend_weekly = int(row[1]) if row and row[1] is not None else 0
    boss_daily = int(row[2]) if row and row[2] is not None else 0
    legion_cfg = json.loads(row[3]) if row and row[3] else {}
    plot_boost_daily = int(legion_cfg.get("HangUpBoostMaxCount", 0))
    return {
        "assist_daily": assist_daily,
        "friend_weekly": friend_weekly,
        "boss_daily": boss_daily,
        "plot_boost_daily": plot_boost_daily,
    }


def _collect_events(db, model, day, server_start, region="US"):
    reg_dates = _load_region_dates(db, region=region, release_type="OpenTest")
    rows = db.execute(
        "SELECT ActivityType, Id, DaysSinceServerStart, Duration, FixedStartDateGroupId, DaysSincePlayerCreate, OpenConditionId "
        "FROM TbActivityInfo"
    ).fetchall()
    events = []
    cn_only_count = 0
    for atype, aid, d_srv, dur_h, fix_gid, d_create, cond_id in rows:
        # Skip shop mirror rows to keep checklist concise
        if atype == "ActivePayShop":
            continue
        dur_d = _duration_days(dur_h)
        start_day = None
        schedule = "unknown"
        if fix_gid and int(fix_gid) > 0:
            dt = reg_dates.get(int(fix_gid))
            if dt is None:
                cn_only_count += 1
                continue
            start_day = (dt - server_start).days + 1
            schedule = f"{region}-dated"
        elif d_srv is not None and int(d_srv) >= 0 and (d_create is None or int(d_create) < 0):
            start_day = int(d_srv) + 1
            schedule = "server-day"
        elif d_create is not None and int(d_create) >= 0:
            if dur_d == 0:
                continue  # skip 0-duration template rows (#100-#106)
            start_day = int(d_create) + 1
            schedule = "account-age"
        else:
            continue
        if dur_d == 0:
            continue  # skip permanent/template rows without a calendar end date
        end_day = (start_day + dur_d - 1) if dur_d > 0 else start_day
        label = ACTIVITY_LABELS.get(atype, atype)
        events.append({
            "type": atype,
            "id": int(aid),
            "name": f"{label} #{aid}",
            "schedule": schedule,
            "start_day": start_day,
            "end_day": end_day,
            "duration_days": dur_d if dur_d > 0 else None,
            "condition_id": int(cond_id or 0),
        })
    return events, cn_only_count


def _collect_unlocks(model):
    unlocks = []
    # Rank era openings (TbRankKeepTimeInfo via planner_model.json)
    for rk_name, sday in sorted(model.get("era_start", {}).items(), key=lambda x: x[1]):
        if sday <= 700:
            label = rk_name
            for r in model["ranks"]:
                if r["sub"].startswith(rk_name):
                    label = r["name"].rsplit(" ", 1)[0]
                    break
            unlocks.append({"day": int(sday), "kind": "rank_era", "name": f"{label} era opens"})
    # Side islands (TbMapWorldAloneInfo via planner_model.json)
    era_start = model.get("era_start", {})
    for entry, _ptype, pparam, _rids in model.get("side_islands", []):
        if isinstance(pparam, str) and "Rank:" in pparam:
            rk = pparam.split("Rank:'")[1].split("'")[0]
            off = 14
            if "DayOffset:" in pparam:
                try:
                    off = int(pparam.split("DayOffset:")[1].split(",")[0].split("}")[0])
                except ValueError:
                    off = 14
            open_day = int(era_start.get(rk, 10 ** 6)) + off
            if open_day <= 700:
                unlocks.append({"day": open_day, "kind": "side_island", "name": f"Side Island {entry} opens ({rk}+{off}d)"})
    unlocks.sort(key=lambda u: (u["day"], u["kind"], u["name"]))
    return unlocks


def _hunt_info(model, day, inv):
    for h in model.get("hunt", []):
        hs = int(h["day"])
        he = hs + int(h["days"]) - 1
        if hs <= day <= he:
            energy_held = float(inv.get("17", 0.0))
            free_week = float(h.get("daily", 0.0)) * float(h.get("days", 7)) + float(h.get("once", 0.0))
            tiers = [int(t) for t in h.get("tiers", [])]
            t5_req = (tiers[-1] + 1200) if tiers else 3240
            can_t5 = (energy_held + free_week) >= t5_req
            t5_items = [
                model["items"].get(str(g[1]), str(g[1]))
                for g in h.get("goods", [])
                if int(g[0]) == len(tiers) - 1
            ]
            return {
                "start_day": hs,
                "end_day": he,
                "days_left": he - day + 1,
                "energy_held": energy_held,
                "free_per_week": free_week,
                "tier_thresholds": tiers,
                "tier5_total_needed": t5_req,
                "can_reach_tier5": can_t5,
                "tier5_prizes": t5_items,
            }
    return None


def _build_checklists(level, rank_idx, model, settings, active_events, hunt):
    daily_lv = int(model.get("table_rules", {}).get("consts", {}).get("daily_level", 10))
    daily = [
        {"id": "stamina", "task": "Spend Stamina (regen cap 300; hold cap 1,200)", "source": "TbItemInfo / TbItemCountLimitInfo"},
        {"id": "bed", "task": "Claim Bed XP + free 2h speed-up (36h cap)", "source": "TbFastHangUpInfo"},
    ]
    if level >= daily_lv:
        daily.append({"id": "daily_tasks", "task": "Complete daily tasks & home animals/leaves", "source": "TbTaskInfo / TbHomeRandomRewardTypeInfo"})
        daily.append({"id": "commissions", "task": "Finish 4 Companion commissions", "source": "TbNpcCommissionInfo"})
    if level >= 15:
        daily.append({"id": "guild_work", "task": "Guild work & free donation (300 Guild Tokens)", "source": "TbLegionDonateInfo / TbLegionMapHangUpInfo"})
        daily.append({"id": "guild_boss", "task": f"Guild Boss ({settings['boss_daily']}x/day)", "source": "TbGameSettings.LegionBossDailyChallengeTimes"})
        daily.append({"id": "plot_boost", "task": f"Guild Plot boost ({settings['plot_boost_daily']}x/day; 36h tick cap)", "source": "TbGameSettings.LegionMapSetting"})
    if level >= 18:
        daily.append({"id": "vault_stam", "task": "Claim free 30 Stamina in Vault", "source": "TbShopGoodsPriceOffInfo"})
    if level >= 31:
        fd = float(model.get("destiny_fruit", {}).get("daily", 6.0))
        daily.append({"id": "fruit", "task": f"Collect Arborisfatum Destiny Fruit ({fd:.0f}/day, 40h cap)", "source": "TbHangUpRewardInfo 100"})
    if level >= 40:
        daily.append({"id": "vista", "task": "Run Companion Vista Dispatch trips", "source": "TbNpcAdventureInfo"})
    if settings["assist_daily"] > 0 and level >= 15:
        daily.append({"id": "assist", "task": f"Daily player assists for Affection Tokens ({settings['assist_daily']}/day, {settings['friend_weekly']}/wk cap)", "source": "TbGameSettings"})
    if rank_idx >= 5:  # Expert+ / Cinder Ridge
        daily.append({"id": "arena", "task": "Do Arena daily battles", "source": "TbArenaInfo"})
    daily.append({"id": "dungeons", "task": "Run free Daily Dungeons (don't overflow held runs)", "source": "TbDungeonInfo"})
    for ev in active_events:
        if ev["type"] in ("BingoActivity", "ScratchCard", "Puzzle", "ActivitySign", "SevenDayTask"):
            daily.append({"id": f"ev_{ev['type']}_{ev['id']}", "task": f"{ev['name']}: finish today's tasks ({ev['end_day'] - ev['start_day'] + 1}d event)", "source": "TbActivityInfo"})

    weekly = []
    if level >= 15:
        weekly.append({"id": "guild_war", "task": "Participate in Guild War", "source": "TbLegionFightPeriodInfo"})
        weekly.append({"id": "guild_shop", "task": "Buy priority weekly Guild Shop caps", "source": "TbShopInfo"})
    if rank_idx >= 5:
        weekly.append({"id": "arena_shop", "task": "Buy priority weekly Arena Shop caps (3x Stellatie, etc.)", "source": "TbShopInfo"})
    if settings["friend_weekly"] > 0:
        weekly.append({"id": "friend_cap", "task": f"Cap weekly Affection Tokens ({settings['friend_weekly']}/week)", "source": "TbGameSettings.FriendCoinWeeklyLimit"})
    if hunt:
        advice = (
            f"Can reach Tier 5 ({hunt['tier5_total_needed']} E total): {', '.join(hunt['tier5_prizes'])}"
            if hunt["can_reach_tier5"]
            else f"Save energy across weeks for Tier 5 ({hunt['tier5_total_needed']} E needed)"
        )
        weekly.append({
            "id": "hunt",
            "task": f"Grand Treasure Hunt (Days {hunt['start_day']}-{hunt['end_day']}, {hunt['days_left']}d left): {hunt['energy_held']:.0f} E held + up to {hunt['free_per_week']:.0f} free — {advice}",
            "source": "TbActivePayInfo / TbShopLevelGroupInfo",
        })
    if rank_idx >= 5:
        weekly.append({"id": "modes", "task": "Crucible of Hieromon / Split Mirage / Team Challenge", "source": "TbTeamChallengeAwardInfo"})
    return daily, weekly


def generate(day, level, rank_str, inv, region="US", server_start_str="2026-12-12", window=14, done=None):
    done = done or {}
    model = _load_model()
    rank_idx = _rank_index(model, rank_str)
    server_start = _parse_server_date(server_start_str) or datetime.date(2026, 12, 12)
    db = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    try:
        settings = _load_settings(db)
        all_events, cn_only = _collect_events(db, model, day, server_start, region=region)
    finally:
        db.close()

    active = sorted(
        [e for e in all_events if e["start_day"] <= day <= e["end_day"]],
        key=lambda e: (e["end_day"], e["type"], e["id"]),
    )
    upcoming = sorted(
        [e for e in all_events if day < e["start_day"] <= day + window],
        key=lambda e: (e["start_day"], e["type"], e["id"]),
    )
    unlocks = [u for u in _collect_unlocks(model) if day <= u["day"] <= day + window]
    hunt = _hunt_info(model, day, inv)
    daily, weekly = _build_checklists(level, rank_idx, model, settings, active, hunt)
    for item in daily:
        item["done"] = bool(done.get(item["id"], False))
    for item in weekly:
        item["done"] = bool(done.get(item["id"], False))

    return {
        "day": day,
        "date": str(server_start + datetime.timedelta(days=day - 1)),
        "region": region,
        "level": level,
        "rank": _rank_label(model, rank_idx),
        "window_days": window,
        "active_events": [
            {**e, "days_left": e["end_day"] - day + 1} for e in active
        ],
        "upcoming_events": upcoming,
        "upcoming_unlocks": unlocks,
        "grand_treasure_hunt": hunt,
        "daily_checklist": daily,
        "weekly_checklist": weekly,
        "region_date_note": f"{cn_only} fixed-date event rows have no {region} OpenTest date in TbRegionReleaseTimeInfo",
    }


def _print_md(data):
    print(f"# Calendar & Checklist — Day {data['day']} ({data['date']}, {data['region']})")
    print(f"Account: **{data['rank']}**, Level **{data['level']}** | Lookahead: next **{data['window_days']}** days\n")

    print("## Today's Daily Checklist")
    for item in data["daily_checklist"]:
        mark = "x" if item.get("done") else " "
        print(f"- [{mark}] {item['task']} *({item['source']})*")

    print("\n## This Week's Checklist")
    for item in data["weekly_checklist"]:
        mark = "x" if item.get("done") else " "
        print(f"- [{mark}] {item['task']} *({item['source']})*")

    print("\n## Active Events Today")
    if not data["active_events"]:
        print("- None")
    for e in data["active_events"]:
        print(f"- **{e['name']}** ({e['schedule']}): Days {e['start_day']}-{e['end_day']} (**{e['days_left']}d left**)")

    print(f"\n## Upcoming Events (Days {data['day'] + 1}-{data['day'] + data['window_days']})")
    if not data["upcoming_events"]:
        print("- None")
    for e in data["upcoming_events"][:25]:
        print(f"- Day {e['start_day']}: **{e['name']}** ({e['schedule']}, {e['duration_days'] or 1}d)")

    print(f"\n## Upcoming Rank & Side-Island Unlocks (Days {data['day']}-{data['day'] + data['window_days']})")
    if not data["upcoming_unlocks"]:
        print("- None")
    for u in data["upcoming_unlocks"]:
        print(f"- Day {u['day']}: **{u['name']}**")

    print(f"\n> Note: {data['region_date_note']}.")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Table-driven Event & Unlock Calendar + Daily/Weekly Checklist")
    ap.add_argument("--input", help="Optional account JSON (normal mode works with --day/--level/--rank alone)")
    ap.add_argument("--day", type=int)
    ap.add_argument("--level", type=int)
    ap.add_argument("--rank")
    ap.add_argument("--region", default="US")
    ap.add_argument("--server-start", default="2026-12-12")
    ap.add_argument("--window", type=int, default=14)
    ap.add_argument("--json", dest="json_out")
    a = ap.parse_args()

    inv = {}
    done = {}
    day, level, rank = a.day or 1, a.level or 1, a.rank or "Norank"
    if a.input:
        with open(a.input, encoding="utf-8") as f:
            given = json.load(f)
        day = a.day or int(given.get("day", 1))
        level = a.level or int(given.get("level", 1))
        rank = a.rank or given.get("rank") or "Norank"
        inv = given.get("inventory") or {}
        done = given.get("done") or (given.get("daily_status") or {}).get("done") or {}

    data = generate(day, level, rank, inv, region=a.region, server_start_str=a.server_start, window=a.window, done=done)
    _print_md(data)
    if a.json_out:
        with open(a.json_out, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
