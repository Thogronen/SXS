r"""Saved capture -> everything the fight builder needs about the character (ue_account.md B1-B24). Reads a file only.

  python scripts\capture_account.py captures\file.pcap     -> captures\file_account.json

The capture must have been running when the game started. No account ids, names or login data are written.
Companion to capture_profile.py (the site's thinner profile), which is left alone."""
import json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import capture_profile as C

PRIVATE = {"PlayerId", "PlayerID", "NpcId", "Account", "Name", "ChangeNameTime", "ChangeNameCount", "LastUseTime"}


def clean(v):
    """Drop identifying fields; [key, value] lists stay lists (keys may be instance numbers, resolved below)."""
    if isinstance(v, dict):
        return {k: clean(x) for k, x in v.items() if k not in PRIVATE}
    if isinstance(v, (list, tuple)):
        return [clean(x) for x in v]
    return v


def enum_values(name):
    """number -> member name of a C# enum in the decompiled code (explicit values honoured)."""
    path = os.path.join(C.ROOT, "decompiled", "src_Console", "Common", name + ".cs")
    with open(path, encoding="utf-8", errors="ignore") as f:
        body = re.search(r"enum %s\b[^{]*\{(.*?)\}" % name, f.read(), re.S).group(1)
    out, at = {}, 0
    for member in (m.strip() for m in body.split(",")):
        if member:
            label, _, value = (x.strip() for x in member.partition("="))
            at = int(value) if value else at
            out[at], at = label, at + 1
    return out


def table_ids(name, column):
    with open(os.path.join(C.ROOT, "data", "json", name + ".json"), encoding="utf-8") as f:
        return {row[column] for row in json.load(f)}


def build(msgs):
    connect = msgs["PLAYER_CONNECT"][-1]
    me, lists = connect["PlayerData"], connect["PlayerDatas"]
    items = {x["ItemIndex"]: x for body in msgs["PLAYER_CONNECT_ITEMS"] for x in body["Items"]}
    params = lambda it: {val[0]: val[1] for _, val in it.get("ParamDict") or [] if val}
    of = lambda kind: {str(it["Id"]): clean(params(it)[kind]) for it in items.values() if kind in params(it)}

    gear = []
    for _, g in sorted(lists.get("PlayerEquipDict") or []):
        it = items.get(g["ItemIndex"])
        if it:
            worn = {k: v for k, v in g.items() if k != "ItemIndex"}
            gear.append(dict(clean(worn), item=it["Id"], params=clean(params(it).get("ItemParamEquip"))))

    pets, pet_of = [], {}
    for index, p in lists.get("PlayerPetDataDict") or []:
        pet_of[index] = p["ClassId"]
        pets.append(clean({k: v for k, v in p.items() if k not in ("Index", "PetStatus")}))
    formation = []
    for _, f in me["PetFormationData"]["Formation"]:
        formation.append(dict(clean({k: v for k, v in f.items() if k != "PetIndex"}), pet=pet_of.get(f["PetIndex"])))

    plans = []
    for _, p in lists.get("PlayerSkillPlanDict") or []:
        skills = [[group, [[slot, items[i]["Id"]] for slot, i in sorted(entries) if i in items]]
                  for group, entries in p["EquipedSkills"]]
        plans.append({"index": p["Index"], "skills": skills, "pet": pet_of.get(p["PetId"])})

    profession = me["ProfessionData"]
    PROP, PROF, SUB = enum_values("PropType"), enum_values("Profession"), enum_values("SubRank")
    for g in gear:
        p = g["params"] or {}
        if p.get("SecPropType"):
            p["SecPropType"] = PROP[p["SecPropType"]]
        for entry in p.get("OtherProps") or []:
            line = entry[1][1] if isinstance(entry[1], list) else None
            if line and "PropType" in line:
                line["PropType"] = PROP[line["PropType"]]
    extra = [clean(v) for _, v in lists.get("k8") or []]
    for e in extra:
        e["PropType"] = PROP[e["PropType"]]
    # Optional trade state from PLAYER_CONNECT_TRADE_DATAS (11237)
    monthly_gross = 0
    for td in msgs.get("PLAYER_CONNECT_TRADE_DATAS") or []:
        for src, per_money in (td.get("PlayerIncomeDataDict") or []):
            if str(src) in ("TradingPost", "0"):
                for mid, info in (per_money or []):
                    if mid == 2 and isinstance(info, dict):
                        monthly_gross = max(monthly_gross, int(info.get("MontylyIncomeCount") or info.get("MonthlyIncomeCount") or 0))
    trade_privilege = any(it.get("Id") == 330 for it in items.values())
    # Daily / weekly completion snapshot (no account ids or names)
    dd = me.get("DailyDungeonData") or {}
    dr = me.get("DailyRewardData") or {}
    tr = me.get("TaskRecord") or {}
    fc = me.get("FriendCoinData") or {}
    na = me.get("NpcAdventureData") or {}
    vf = me.get("VoidFissureData") or {}
    qb_daily = {}
    for kind, payload in ((me.get("QuickBuyData") or {}).get("BuyDatas") or []):
        if kind == 1 and isinstance(payload, (list, tuple)) and len(payload) == 2 and isinstance(payload[1], dict):
            for iid, cnt in (payload[1].get("k1") or []):
                qb_daily[str(iid)] = int(cnt)
    fast_hangup_today = 0
    for _hid, fh in ((me.get("FastHangUpData") or {}).get("FastHangUpDataDic") or []):
        if isinstance(fh, dict):
            fast_hangup_today = max(fast_hangup_today, int(fh.get("TodayFastHangUpCount", 0)))
    arena_data = me.get("ArenaData") or {}
    guild_war_battles = sum(int(v) for _k, v in ((me.get("LegionFightData") or {}).get("BattleCountDict") or []))
    hunt_spent = {str(k): int(v) for k, v in (me.get("ShopLevelGroupExperience") or [])}
    dungeons_left = int(dd.get("DailyRemainCount", -1))
    commissions_done = int(tr.get("DelegateTaskDailyCount", 0))
    assists_today = len(fc.get("TodayAssistRecord") or [])
    vista_today = int(na.get("DailyBattleCount", 0))
    daily_status = {
        "dungeons_left": dungeons_left,
        "dungeons_buy_left": int(dd.get("DailyRemainBuyCount", 0)),
        "sign_in_count": int(dr.get("SignInCount", 0)),
        "commissions_done": commissions_done,
        "assists_today": assists_today,
        "vista_battles_today": vista_today,
        "fast_hangup_today": fast_hangup_today,
        "arena_buy_today": int(arena_data.get("DailyBuyChallengeItemCount", 0)),
        "guild_war_battles": guild_war_battles,
        "void_fissure_award_times": int(vf.get("AwardTimes", 0)),
        "fruit_tree_count": int(me.get("GetFruitTreeRewardCount", 0)),
        "quick_buy_daily": qb_daily,
        "hunt_energy_spent": hunt_spent,
        "done": {
            "dungeons": dungeons_left == 0,
            "commissions": commissions_done >= 4,
            "assist": assists_today >= 3,
            "vista": vista_today > 0,
            "bed": fast_hangup_today >= 1,
            "guild_war": guild_war_battles > 0,
        },
    }
    return {
        "format": "sxs-account", "version": 1,
        "level": me["Level"], "sub_rank": SUB[me["SubRank"]], "home_level": me["HomeLevel"],
        "power": me["CombatRating"], "power_without_bless": me["NoBlessCombatRating"],
        "class": PROF[profession["CurProfession"]], "classes": [[PROF[c], lv] for c, lv in profession["UnlockedData"]],
        "gear": gear, "resonance": me["ActivedEquipResonanceLevel"],
        "skills": of("ItemParamSkill"), "skill_slots": clean(me["SkillSlotData"]),
        "plans": plans, "plan_used_for": clean(me["UsedSkillPlans"]),
        "relics": of("ItemParamTreasure"), "relic_slots": clean(me["TreasureSlotData"]),
        "relic_suits": sorted({it["Id"] for it in items.values()} & table_ids("TbTreasureSuitInfo", "ClassId")),
        "pets": pets, "pet_formation": formation,
        "pet_shared": {k: me["PetFormationData"][k] for k in ("SharedLevel", "BlessSharedLevel")},
        "companions": [clean(n) for _, n in lists.get("PlayerNpcDict") or []],
        "companion_talents": clean(me["PlayerNpcTalentTreeData"]),
        "dishes": [clean(d) for _, d in lists.get("PlayerCookingDict") or []],
        "visage_level": me["AppearanceData"]["AppearanceLevel"], "astral_cost": me["AstrologicalCost"],
        "armory": clean(me["EquipCabinetData"]),
        "extra_stats": extra,
        "monthly_gross": monthly_gross,
        "trade_privilege": trade_privilege,
        "daily_status": daily_status,
    }


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    path = sys.argv[1]
    account = build(C.login(path))
    out = os.path.splitext(path)[0] + "_account.json"
    with open(out, "w", encoding="utf-8") as f:
        json.dump(account, f, ensure_ascii=False, indent=1, default=str)
    print("level %d, %d worn gear, %d skills, %d relics, %d pets, %d plans" % (
        account["level"], len(account["gear"]), len(account["skills"]), len(account["relics"]), len(account["pets"]), len(account["plans"])))
    print("account: " + out)


if __name__ == "__main__":
    main()
