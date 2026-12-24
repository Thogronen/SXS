r"""Export every table value the Rust planner needs, so Rust holds only the model (no SQL, no hand-copied numbers).

  python scripts\export_planner_model.py --ref-only -> sim_port\data\planner_ref.json (Python results for parity)
planner_model.json is now built by sim_port\builder (Rust). Run without --ref-only this script still overwrites it, with less
in it (no island 25, no season gear/pet/relic levels, no Astral Pact ladder, no fight rules):
  python scripts\export_planner_model.py [--ref]

Read-only on data\sxs.db and the files scripts\planner.py reads. Sources per block are noted below (T = table).
The few schedules that are NOT table values are written under "assumed" and listed in notes\planner_run.md.
"""
import csv, json, os, re, sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import planner as P
E, B, R, U, DB = P.E, P.B, P.R, P.U, P.DB

ROOT = P.ROOT
OUT = os.path.join(ROOT, "sim_port", "data", "planner_model.json")
REF = os.path.join(ROOT, "sim_port", "data", "planner_ref.json")
MAXLV = 250


def j(sql, *a):
    return DB.q(sql, *a)


def names():
    out = {}
    with open(os.path.join(ROOT, "data", "game_names.csv"), encoding="utf-8-sig") as f:
        rows = list(csv.reader(f))
    head = rows[0]
    return head, rows[1:]


# ------------------------------------------------------------------ ranks (T)
def ranks():
    subs = U.SUBRANKS
    caps = defaultdict(list)
    for r in j("select SubRank,PlayerLevel,SkillLevel,EquipLevel,PetLevel,TreasureLevel from TbSystemLevelLimitInfo "
               "where PlayerBlessLevel=0"):
        caps[r[0]].append(r[1:])
    info = {r[0]: r for r in j("select SubRank,LevelLimit,PetLevelLimit,GemLevelLimit,Items from TbPlayerSubRankInfo")}
    xpf = json.loads(j("select Nums from TbLevelNumber where Id=2")[0][0])
    out = []
    for i, s in enumerate(subs):
        if s == "None":                  # index 0 placeholder: sub-rank numbers are the list index (1 = No Rank)
            out.append(dict(sub=s, name=s, level_limit=0, equip_cap=0, pet_cap=0, era=0, rank_scale=1.0, mult=1.0, promo={}))
            continue
        if s not in info:
            break
        c = sorted(caps.get(s, []))
        top = c[-1] if c else (info[s][1], 0, 0, 0, 0)
        out.append(dict(sub=s, name=U.rank_name(s), level_limit=info[s][1], skill_cap=top[1], equip_cap=top[2], pet_cap=top[3],
                        relic_cap=top[4], era=U.rank_of_sub(i), rank_scale=B.rank_scale(s) if s != "None" else 1.0,
                        mult=DB.mult[i] if i < len(DB.mult) else DB.mult[-1], xpf=xpf[i] if i < len(xpf) else xpf[-1],
                        promo={int(k): v for k, v in json.loads(info[s][4] or "{}").items()}))
    return out


# ------------------------------------------------------------------ curves (T: level_props.csv)
def curves(ids):
    E.load_curves(sorted(ids))
    out = {}
    for cid in sorted(ids):
        props = sorted({p for (c, _), d in B.CURVES.items() if c == cid for p in d})
        if not props:
            continue
        levels = max(l for (c, l) in B.CURVES if c == cid)
        out[str(cid)] = {p: [B.CURVES.get((cid, l), {}).get(p, 0) for l in range(min(levels, MAXLV) + 1)] for p in props}
    return out


# ------------------------------------------------------------------ rules the client applies on top of the curves
def table_rules():
    """Values the planner used to type: object XP, Power's elemental level scale, Fantomon team factors and skill
    rating, the drop chance of promotion items, and the length of the last era."""
    # object XP: reward rule 1 (10 XP) times the sub-rank multiplier TbLevelNumber 2 (ranks[].xpf). Matches the three
    # readings in game; the objects' own rules are server side (count 0), so the link to rule 1 is inferred
    object_xp = json.loads(j("select CountList from TbRewardRuleInfo where Id=1")[0][0])[0]

    # BattleFormulaHandler.CalcCombatRatingByProps: props with a ScoreLevelGroupId are multiplied by a level number
    subs = U.SUBRANKS
    props = {p: g for p, g in j("select PropType, ScoreLevelGroupId from TbPropCfgInfo where ScoreLevelGroupId>0")}
    group = {(g, s): n for g, s, n in j("select Id, SubRank, LevelNumberID from TbScoreLevelGroupInfo")}
    nums = {i: json.loads(n) for i, n in j("select Id, Nums from TbLevelNumber")}
    ids = sorted({g for g in props.values()})
    assert len(ids) == 1, ids                       # one group in the tables today
    by_rank = [group.get((ids[0], s), 0) for s in subs]
    used = sorted({i for i in by_rank if i})
    score_scale = dict(props=sorted(props), by_rank=by_rank, nums={str(i): nums[i][:MAXLV + 1] for i in used})

    setting = json.loads(j("select PetSetting from TbGameSettings")[0][0])
    pet = dict(slots=setting["PetFormationPropChangeFactor"], idle=setting["PetIdlePropChangeFactor"], skills={})
    orig = {q: r for q, r in j("select Quality, min(Rank) from TbSkillRankInfo group by Quality")}
    quality = lambda i, up: up.get(str(i)) or j("select quality from items where id=?", i)[0][0]
    for cid, lp, sup_ln, ent_ln in j("select ClassId, LevelPropId, SupportSkillLevelId, EntitySkillLevelId from TbPetInfo order by ClassId"):
        curve = str(json.loads(lp)["0"])
        if curve in pet["skills"]:
            continue
        evo = {ph: (lv, json.loads(up or "{}"), ent, json.loads(sk or "[]")) for ph, lv, up, ent, sk in j(
            "select EvolutionPhase, EvolutionLevel, EvolutionSkillQuality, EntitySkill, SupportSkills "
            "from TbPetEvolutionInfo where ClassId=?", cid)}
        if "Childhood" not in evo or not evo["Childhood"][3]:
            continue
        # A: the skills are at the rank they start with (never upgraded)
        sup = evo["Childhood"][3][0]
        adult = max(evo.values(), key=lambda e: e[0])
        ent_value, ent_level = 0.0, adult[0]
        if adult[2]:
            ent_value = nums[ent_ln][orig[quality(adult[2], adult[1])]]
        pet["skills"][curve] = [nums[sup_ln][orig[quality(sup, {})]], ent_value, ent_level]

    # promotion items: the chance a monster drops it (TbRewardRuleInfo rules below 100%); no such rule = picked from
    # map nodes, which cost no stamina and have no daily cap in the tables
    need = {int(k) for r in j("select Items from TbPlayerSubRankInfo") for k in json.loads(r[0] or "{}")}
    drop = {}
    for ids_, weights, percent in j("select IdList, WeightList, Percent from TbRewardRuleInfo where Percent<1"):
        ids_, weights = json.loads(ids_ or "[]"), json.loads(weights or "[]")
        for k, i in enumerate(ids_):
            if i in need:
                share = weights[k] / sum(weights) if weights and sum(weights) else 1.0
                drop[str(i)] = max(drop.get(str(i), 0.0), round(percent * share, 4))

    keep = j("select RankKeepDays from TbRankKeepTimeInfo where ReleaseType='OpenTest' order by rowid desc limit 1")[0][0]
    return dict(object_xp=object_xp, score_scale=score_scale, pet=pet, promo_drop=drop, season_days=keep, consts=consts())


def consts():
    """Plain numbers the planner used to type."""
    one = lambda sql, *a: j(sql, *a)[0][0]
    money = one("select MoneyId from TbGameSettings")
    stamina = json.loads(one("select AutoIncreasePropItemList from TbGameSettings"))[1]
    regen = json.loads(one("select Effects from TbItemInfo where ClassId=?", stamina))[0]
    carts = []
    for reward, cond in j("select RewardId, UnlockCondition from TbHangUpInfo where BindFurniture='Cart' "
                          "and RewardType='SingleOutput' order by Id"):
        rule = one("select RewardRuleId from TbHangUpRewardInfo where Id=?", reward)
        item = json.loads(one("select IdList from TbRewardRuleInfo where Id=?", rule))[0]
        price = json.loads(one("select Price from TbItemInfo where ClassId=?", item) or "{}")
        carts.append([item, json.loads(cond)["Level"], 1.0 if item == money else float(price.get(str(money), 0))])
    # what one paid action gives at multiplier 1, from the entity classes that cost stamina
    cost, paid = 0, set()
    for cid, c in j("select EntityClassId, CostItems from TbEntityExtendParameterInfo where CostItems is not null"):
        for group in json.loads(c or "[]"):
            for x in group.get("CostItems", []):
                if x["ItemId"] == stamina:
                    cost = x["Amount"]
                    paid.add(cid)
    seen, tap = set(), defaultdict(float)
    with open(os.path.join(ROOT, "data", "entities", "entity_rewards.csv"), encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            cid, item = int(r["class_id"] or 0), int(r["item_id"] or 0)
            if cid not in paid or not item or r["condition"] or (cid, r["rule"], item) in seen:
                continue
            seen.add((cid, r["rule"], item))
            roll = (float(r["roll_min"]) + float(r["roll_max"])) / 2 if r["roll_min"] else 1.0
            tap[str(item)] += float(r["prob"] or 0) * float(r["count"] or 0) * roll
    # the Bed is furniture 4000; no column links the idle reward to it
    bed_level = json.loads(one("select UnlockCondition from TbFurnitureInfo where ClassId=4000"))["Level"]
    levels = [json.loads(c or "{}").get("Level", 0)
              for (c,) in j("select AcquestCondition from TbTaskInfo where RefreshType='Daily'")]
    return dict(stamina_cap=regen["MaxCount"], stamina_regen=regen["IncreaseSpeed"], stamina_cost=cost,
                store_hours=one("select MaxStoreTimeThread from TbFurnitureLevelRuleInfo where Id=2 limit 1"),
                carts=carts, treats=[[i, x] for i, x in j("select Id, Exp from TbPetFoodInfo")],
                skill_slots=sum(json.loads(one("select SkillTypes from TbGameSettings")).values()),
                tap=dict(tap), bed_level=bed_level, daily_level=min(x for x in levels if x > 0))


# ------------------------------------------------------------------ region conditions
def cond_tree(c, depth=0):
    """-> {k: level|sub|era|day|region|map|and|or|unknown}; unknown (story keys) never blocks, as planner.py."""
    keys = set(c) - {"Jumpable"}
    if not keys or depth > 8:
        return {"k": "true"}
    if keys == {"Ids"}:
        cid = next((k for k, v in DB.cond.items() if v is c), None)
        return {"k": "or" if DB.comp.get(cid) == "Or" else "and",
                "parts": [cond_tree(DB.cond.get(i, {"missing": i}), depth + 1) for i in c["Ids"]]}
    if keys == {"Level", "Op"}:
        return {"k": "level", "op": c["Op"], "v": c["Level"]}
    if "Rank" in keys and "Days" in keys and isinstance(c["Rank"], str):
        day = DB.era_start.get(c["Rank"])
        return {"k": "day", "v": day + c["Days"]} if day else {"k": "false"}
    if keys == {"MapClassId", "Region", "Progress"} or keys == {"MapClassId", "Region"}:
        return {"k": "region", "m": c["MapClassId"], "r": c["Region"]}
    if keys == {"MapClassId"}:
        return {"k": "true"} if c["MapClassId"] == 10 else {"k": "map", "m": c["MapClassId"]}
    return {"k": "unknown"}


def regions(static):
    conds = U.region_rows()
    # a lost goddess statue also adds 1% to one Cart income of its region (GoddessActivePropAwardDict)
    statue = {}
    for m, r, a in j("select ClassId, Region, GoddessActivePropAwardDict from TbMapRegionInfo"):
        for k, v in json.loads(a or "{}").items():
            if k != "HangUpExpAddPercent" and k.startswith("HangUp"):
                statue[(m, r)] = [k[len("HangUp"):-len("AddPercent")], v / 10000]
    out = []
    for key, d in sorted(static.items(), key=lambda kv: (kv[1]["map"], kv[1]["r"])):
        m, r = d["map"], d["r"]
        out.append(dict(map=m, r=r, name=d["name"], tag=d["tag"], level=d["level"], sub=d["sub"], limit=d["limit"],
                        adj=d["adj"], goddess=d["goddess"], lost=d["lost"], objs=d["objs"], ent=int(d["ent"]) if d["ent"] else 0,
                        loot=[[int(k), v[0], v[1]] for k, v in sorted(d["loot"].items(), key=lambda kv: int(kv[0]))],
                        fights=[dict(sid=int(s), n=f["n"], kind=f["kind"],
                                     loot=[[int(k), v[0], v[1]] for k, v in sorted(f["loot"].items(), key=lambda kv: int(kv[0]))])
                                for s, f in d["fights"].items()],
                        conds=[cond_tree(c) for c in conds[(m, r)]["conds"]],
                        cart=statue.get((m, r), ["", 0])))
    return out


# ------------------------------------------------------------------ fights (T: TbStageInfo, monster groups, skill entities)
def skill_entry(sid):
    ec = j("select EcEntityId from TbSkillInfo where ClassId=?", sid)
    if not ec:
        return None
    ent = j("select PropFactors, RankPropId from TbEntityProp where EntityId=?", ec[0][0])
    if not ent:
        return dict(fac={}, rp=0, el=B.skill_element(sid))
    fac = json.loads(ent[0][0])
    fac = {k: v for k, v in fac.items() if k.startswith("Skill") or k == "CD"}
    return dict(fac=fac, rp=ent[0][1], el=B.skill_element(sid))


def fights(static):
    sids = set()
    for d in static.values():
        sids |= {int(s) for s in d["fights"]}
        if d["ent"]:
            sids.add(int(d["ent"]))
    stages, groups, skills = {}, {}, {}
    for sid in sorted(sids):
        row = j("select WaveMonsterIds, MonsterGroupNo, MaxRound, MonsterLevelAdd from TbStageInfo where Id=?", sid)
        if not row:
            continue
        waves, group, rounds, add = row[0]
        waves = json.loads(waves)
        stages[str(sid)] = dict(waves=waves, group=group, rounds=rounds, add=add or 0)
        for w in waves:
            for mid in w:
                key = f"{mid}_{group}"
                if key in groups:
                    continue
                g = j("select ActiveSkills, PropCfg from TbMonsterGroupInfo where MonsterId=? and GroupNo=?", mid, group)
                if not g:
                    continue
                cfg = json.loads(g[0][1])
                sk = json.loads(g[0][0])
                groups[key] = dict(skills=sk, pg=cfg["PropGroupId"], factors=cfg["PropFactors"])
                for s in sk:
                    if str(s) not in skills:
                        e = skill_entry(s)
                        if e:
                            skills[str(s)] = e
    role = {f"{i}|{s}": lp for i, s, lp in j("select ID, SubRank, LevelPropID from TbRolePropGroupInfo")}
    used = {g["pg"] for g in groups.values()}
    role = {k: v for k, v in role.items() if int(k.split("|")[0]) in used}
    return stages, groups, skills, role


def suit_pool():
    """{item level: [suit ids]} the drop pieces of that tier can carry (T: TbEquipInfo.SuitId; none below 100)."""
    out = defaultdict(set)
    for level, suits in j("select Level, SuitId from TbEquipInfo where Level>0 and SuitId is not null"):
        out[level].update(int(k) for k in json.loads(suits or "{}"))
    return {str(k): sorted(v) for k, v in out.items() if v}


def island_offers():
    """Island kingdom shop goods (data/kingdom_offers.csv, its table columns only: price, stock, coins to the shop level).
    What is worth buying is worked out by the planner."""
    rows = list(csv.DictReader(open(os.path.join(ROOT, "data", "kingdom_offers.csv"), encoding="utf-8-sig")))
    return [[int(r["map_id"]), int(r["coin_id"]), int(r["coins_spent_to_unlock_level"]), int(r["item_id"]), int(r["count"]),
             int(r["price_coins"]), 999 if r["stock_lifetime"] == "unlimited" else int(r["stock_lifetime"])] for r in rows]


def guild_shop():
    """Guild Shop goods (T: shop 20, weekly) and the free donation's Guild Tokens a day (T: TbLegionDonateInfo).
    A: a line listed more than once counts once."""
    goods, seen = [], set()
    for f in json.loads(j("select FixedGoodsList from TbShopInfo where Id=20")[0][0]):
        for item, count, price, cur, stock in j("select ItemId,Count,OriginalPrice,Currency,Inventory from TbShopGoodsInfo where Id=?", f):
            if cur == 5 and price > 0 and (item, count, price) not in seen:
                seen.add((item, count, price))
                goods.append([item, count, price, 999 if stock < 0 else stock])
    free = json.loads(j("select MemberReward from TbLegionDonateInfo where Times=1")[0][0])
    return dict(goods=goods, tokens_a_day=free.get("5", 0))


def sand_achievements():
    """[cumulative Chrono Sand spent, {item: count}] (T: TbAchievementRawInfo TreasureTimeSandCostItem)."""
    out = []
    for params, reward in j("select CompleteParams, Reward from TbAchievementRawInfo where AchievementType='TreasureTimeSandCostItem'"):
        n = int(re.search(r"Count:(\d+)", params).group(1))
        out.append([n, [[int(k), v] for k, v in json.loads(reward).items()]])
    return sorted(out)


def power_achievements():
    """[own highest Power, {item: count}] (T: TbAchievementRawInfo MaxCombatRating)."""
    out = []
    for params, reward in j("select CompleteParams, Reward from TbAchievementRawInfo where AchievementType='MaxCombatRating' and CompleteParams is not null"):
        n = int(re.search(r"CombatRating:(\d+)", params).group(1))
        out.append([n, [[int(k), v] for k, v in json.loads(reward).items()]])
    return sorted(out)


def class_data():
    """Badge cost per level and the pool size of the Sorcerer line (T: TbProfessionLevelCostInfo, TbProfessionBaseInfo)."""
    out = {}
    for name in ("Fashi", "Shushi"):
        rows = j("select Level, UpgradeCost from TbProfessionLevelCostInfo where Profession=? order by Level", name)
        skills = json.loads(j("select Skills from TbProfessionBaseInfo where Profession=?", name)[0][0])
        out[name] = dict(cost=[[lv, sum(json.loads(c).values())] for lv, c in rows if lv <= 130], pool=len(skills))
    for key, name in (("gate2", "Shushi"), ("gate3", "Modaoshi")):
        g = json.loads(j("select PromoteConditon from TbProfessionBaseInfo where Profession=?", name)[0][0])
        out[key] = [g["ProfessionLevel"], g["TotalProfessionLevel"]]
    return out


def journals():
    """[companion journal item, affinity it gives its companion] (T: gift value x journal factor 2, facts S021)."""
    return [[i, f * 2] for i, f in j("select f.ClassId, g.Friendship from TbNpcUnlockItemInfo f join TbNpcGiftInfo g on g.ClassId=f.ClassId")]


def gifts():
    """[gift item, affinity] (T: TbNpcGiftInfo)."""
    return [[i, f] for i, f in j("select ClassId, Friendship from TbNpcGiftInfo")]


def island_gifts():
    """Companion gifts sold for island coins (T: TbShopGoodsInfo, TbShopInfo, TbShopLevelGroupInfo), in the
    island_offers() row layout with unlimited stock."""
    maps = {}
    for r in csv.DictReader(open(os.path.join(ROOT, "data", "kingdom_offers.csv"), encoding="utf-8-sig")):
        maps[int(r["shop_id"])] = (int(r["map_id"]), int(r["coin_id"]))
    value = dict(gifts())
    out = []
    for shop, (map_id, coin) in sorted(maps.items()):
        level = j("select ExpBoundary from TbShopLevelGroupInfo where ShopId=?", shop)
        fixed = json.loads(j("select FixedGoodsList from TbShopInfo where Id=?", shop)[0][0] or "[]")
        for goods in fixed:
            for item, count, price, cur in j("select ItemId, Count, OriginalPrice, Currency from TbShopGoodsInfo where Id=?", goods):
                if item in value and cur == coin:
                    out.append([map_id, coin, level[0][0] if level else 0, item, count, price, 999])
    return out


def vault_offers():
    """Daily Vault offers: [chance a day, count, price]. Chance = picks / goods in the group; price = list price x the
    mean of the discount list (the discount odds are not in the tables: assumed equal)."""
    groups, picks = j("select GroupIdList, GroupRandomCounts from TbShopInfo where Id=2")[0]
    found = defaultdict(list)
    for gid, n in zip(json.loads(groups), json.loads(picks)):
        ids = []
        for (lst,) in j("select ShopGoodsList from TbShopGoodsGroupInfo where GroupId=?", gid):
            ids += [x[0] if isinstance(x, list) else x for x in json.loads(lst)]
        for goods in ids:
            for item, count, price, cur in j("select ItemId, Count, OriginalPrice, Currency from TbShopGoodsInfo where Id=?", goods):
                if cur != 2:
                    continue
                off = j("select PriceOffList from TbShopGoodsPriceOffInfo where Id=?", goods)
                f = json.loads(off[0][0]) if off else [1]
                found[item].append((gid, n / len(ids), count, price * sum(f) / len(f)))
    gifts = {i: v for i, v in j("select ClassId, Friendship from TbNpcGiftInfo")}
    keys = {"vault_stell": [110], "vault_rare_badges": [301], "vault_epic_badges": [302], "vault_bond_trinket": [107],
            "vault_refined_ore": [41301], "vault_comp_gifts": [i for i in found if i in gifts]}
    out = {}
    for key, items in keys.items():
        rows = [r for i in items for r in found.get(i, [])]
        if not rows:
            continue
        chance = {}
        for gid, p, _, _ in rows:
            chance[gid] = chance.get(gid, 0) + (p / len([r for r in rows if r[0] == gid]))
        count = sum(r[2] for r in rows) / len(rows)
        if key == "vault_comp_gifts":
            count = sum(gifts[i] * found[i][0][2] for i in items) / len(items)
        out[key] = [min(1.0, sum(chance.values())), count, sum(r[3] for r in rows) / len(rows)]
    return out


def market():
    """Trading Post: [item, name, type, price per unit std/min/max, server day it opens, rank locked, fixed price]."""
    out = []
    for i, name, typ, std, lo, hi, n, day, lock, fixed in j(
            "select t.ClassId, i.name, t.Type, t.StandardPrice, t.MinPrice, t.MaxPrice, t.TradeFixedCount, t.DaysLimit, "
            "t.RankLimitOp, t.IsFixedPrice from TbTradingPostItemInfo t join items i on i.id=t.ClassId where t.IsObsolete=0"):
        n = n or 1
        out.append([i, name, typ, std / n, lo / n, hi / n, day, 1 if lock and "=" == lock else 0, fixed])
    tax = j("select IncomeStart, IncomeEnd, NormalTaxRate, PrivilegeTaxRate from TbTradeTaxRateInfo "
            "where TradeSource='TradingPost' and MoneyId=2 order by IncomeStart")
    return dict(items=out, tax=[list(r) for r in tax])


# ------------------------------------------------------------------ account parts
def equip(cid):
    main, mc, sc, types, weights, item_type, oc = j(
        "select e.MainPropType, e.MainPropId, e.SecPropId, e.SecPropTypes, e.SecPropWeights, i.ItemType, e.OtherPropId "
        "from TbEquipInfo e join TbItemInfo i on i.ClassId=e.ClassId where e.ClassId=?", cid)[0]
    pool = json.loads(j("select OtherPropTypes from TbEquipTypeInfo where ItemType=?", item_type)[0][0])
    return dict(id=cid, main=main, mc=mc, sc=sc, secs=json.loads(types), weights=json.loads(weights), pool=pool, oc=oc)


def tier_gear(mc):
    """Wand, Helmet, Clothes, Boot on armour curve `mc`, then the Book (off-hand) on curve mc+500 where one exists.
    planner.py looked the Book up on `mc`, found none and fell back to the Elite I set at every tier."""
    out = []
    for itype, curve_id in (("Wand", mc), ("Helmet", mc), ("Clothes", mc), ("Boot", mc), ("Book", mc + 500)):
        row = j("select e.ClassId from TbEquipInfo e join TbItemInfo i on i.ClassId=e.ClassId "
                "where i.ItemType=? and e.MainPropId=? and e.LevelLimit>0 order by e.ClassId desc limit 1", itype, curve_id)
        if row:
            out.append(equip(row[0][0]))
        elif itype != "Book":
            raise SystemExit(f"no {itype} on curve {curve_id}")
    return out


GEAR_SLOTS = ("Wand", "Helmet", "Clothes", "Boot", "Book")   # the planner's class, in its gear order


def gear_piece(cid):
    level, cap, quality, itype = j("select e.Level, e.LevelLimit, i.Quality, i.ItemType from TbEquipInfo e "
                                   "join TbItemInfo i on i.ClassId=e.ClassId where e.ClassId=?", cid)[0]
    return dict(equip(cid), level=level, cap=cap, quality=quality), itype


def gear_pool(pool):
    """A random equipment pool: [(slot index, piece, share of one drop)] for the planner's class."""
    ids, weights = j("select IdList, WeightOfIdList from TbRandomRewardInfo where Id=?", pool)[0]
    ids, weights = json.loads(ids), json.loads(weights)
    weights = weights or [1] * len(ids)   # no weights listed: equal chances
    out = []
    for cid, w in zip(ids, weights):
        if not w or not j("select 1 from TbEquipInfo where ClassId=?", cid):
            continue
        piece, itype = gear_piece(cid)
        if itype in GEAR_SLOTS:
            out.append([GEAR_SLOTS.index(itype), piece, w / sum(weights)])
    return out


def melt_pool(pool):
    """Expected melt-down yield of one drop from a pool (T: TbItemInfo.RecycleReward / RecycleGroupCount)."""
    ids, weights = (json.loads(x) for x in j("select IdList, WeightOfIdList from TbRandomRewardInfo where Id=?", pool)[0])
    weights = weights or [1] * len(ids)
    out = {}
    for cid, w in zip(ids, weights):
        row = j("select RecycleReward, RecycleGroupCount from TbItemInfo where ClassId=?", cid)
        if not w or not row or not row[0][0]:
            continue
        for item, n in json.loads(row[0][0]).items():
            out[item] = out.get(item, 0.0) + n / max(row[0][1] or 1, 1) * w / sum(weights)
    return out


def rule_expected(rule):
    """item -> expected count of one draw of a reward rule."""
    out = {}
    for pct, ids, weights, counts in j("select Percent, IdList, WeightList, CountList from TbRewardRuleInfo where Id=?", rule):
        ids, weights, counts = (json.loads(x) for x in (ids, weights, counts))
        for i, w, n in zip(ids, weights, counts):
            out[i] = out.get(i, 0.0) + pct * w / sum(weights) * n
    return out


def run_materials(room, seen):
    """Raw and Refined Ore of one dungeon run from `room` on, each branch taken equally often (A)."""
    if room in seen:
        return seen[room]
    row = j("select NextRoomIdList, DifficultySurpriseAwardRulesDict from TbDailyDungeonRoomInfo where RoomId=?", room)
    out = {}
    if row:
        nxt = json.loads(row[0][0] or "[]")
        for rules in json.loads(row[0][1] or "{}").get("Normal", {}).values():
            for rule in rules:
                for item, n in rule_expected(rule).items():
                    if item in (41300, 41301):
                        out[item] = out.get(item, 0.0) + n
        for r in nxt:
            for item, n in run_materials(r, seen).items():
                out[item] = out.get(item, 0.0) + n / len(nxt)
    seen[room] = out
    return out


def gear_sources():
    """Where gear comes from. AFK: the equipment roll of the idle reward (pools by sub-rank; HourlyOutput read as
    rolls an hour, unit assumed). Daily gear dungeon: the grade reward, a Mythic piece or shards (Normal S assumed)."""
    rule, per_hour = j("select RewardRuleId, HourlyOutput from TbHangUpRewardInfo where Id=2")[0]
    afk, melt = {}, {}
    for cond, ids, weights in j('select Condition, IdList, WeightList from TbRewardRuleInfo where Id=?', rule):
        ids, weights = json.loads(ids), json.loads(weights)
        sub = json.loads(cond or "{}").get("SubRank")
        if not sub:
            continue
        drops, ore = [], {}
        for pool, w in zip(ids, weights):
            if w:
                for item, n in melt_pool(pool).items():
                    ore[item] = ore.get(item, 0.0) + n * w / sum(weights)
                drops += [[s, p, share * w / sum(weights)] for s, p, share in gear_pool(pool)]
        afk[sub], melt[sub] = drops, ore
    runs = json.loads(j("select DailyDungeonSetting from TbGameSettings")[0][0])["DailyDungeonDailyFreeCount"]
    dungeons = []
    for gid, entry, rules in j("select g.GroupId, b.EntryMapClassId, g.DifficultyGradeAndRewardRulesDict "
                               "from TbDailyDungeonMapGroupInfo g join TbDailyDungeonBattleInfo b on b.DungeonBattleId=g.GroupId"):
        top = json.loads(rules).get("Normal", {}).get("S")
        if not top:
            continue
        row = j("select IdList, WeightList, CountList from TbRewardRuleInfo where Id=?", top[0])
        if not row:
            continue
        ids, weights, counts = (json.loads(x) for x in row[0])
        need = j("select PieceMergeCount, EquipIdList from TbEquipPieceMergeInfo where Id=?", ids[1]) if len(ids) == 2 else []
        if not need:
            continue
        pieces = [None] * len(GEAR_SLOTS)
        for cid in json.loads(need[0][1]):
            piece, itype = gear_piece(cid)
            if itype in GEAR_SLOTS:
                pieces[GEAR_SLOTS.index(itype)] = piece
        p = weights[0] / sum(weights)
        each = p * counts[0] + (1 - p) * counts[1] / need[0][0]
        if all(pieces):
            start = j("select StartRoomId from TbDailyDungeonMapGroupInfo where GroupId=?", gid)[0][0]
            ore = {str(i): runs * n for i, n in run_materials(start, {}).items()}
            dungeons.append(dict(map=entry, pieces=pieces, per_day=runs * each, ore=ore))
    return dict(per_hour=per_hour, afk=afk, melt=melt, dungeons=dungeons)


def account():
    gear = dict(starter=[equip(c) for c in E.STARTER_GEAR], route=[equip(c) for c in E.ROUTE_GEAR],
                legacy=[dict(equip(c), oc=1100) for c in P._tier_gear(1004)],   # planner.py reads lines off curve 1100          # what planner.py used at every tier (parity only)
                tiers={str(mc): tier_gear(mc) for mc in range(1002, 1017, 2)})
    prof = {}
    for c in sorted(c for c in B.PROF if c != "None"):     # every class: their level stats stack
        feat, lp, _pre = B.PROF[c]
        prof[c] = dict(level_prop=lp, feature=feat)
    partners = {n: [{}] + [{k: v for k, v in B.COMP.partner_stats(n, lv).items()} for lv in range(1, 101)]
                for n in E.DAY1_PARTNERS}
    resonance = [[c, l, json.loads(e)] for c, l, e in j("select EquipCount,EquipLevel,Effect from TbEquipResonanceInfo")]
    kit = []
    for sid, el, extra in list(E.STARTER) + [E.PULLED[0]]:
        e = skill_entry(sid)
        kit.append(dict(id=sid, el=el, start_rank=E.start_rank(sid), fac=e["fac"], rp=e["rp"],
                        n_hits=extra.get("hits", 1), area=extra.get("area", 1), each=bool(extra.get("each"))))
    return gear, prof, partners, resonance, kit


def rating_tables():
    cfg = {p: [score, base, sort, bool(isf), bool(battle)] for p, (score, base, sort, isf, battle) in R.CFG.items()}
    return dict(cfg=cfg, rank_score=R.SKILL_RANK_SCORE, level_score=R.SKILL_LEVEL_SCORE, rank_factors=R.RANK_FACTORS,
                rank_nums=R.RANK_NUMS, slots=R.SLOTS, deduct=R.DEDUCT,
                quality=dict(R.QUALITY_CURVE, Gold=1214), subrank=R.SUBRANK)


def relics():
    X = P.RELIC_ENGINE
    per_draw = {}
    for cid in (6201, 6202, 6203, 6204):                 # relic pull chests: CostItems = {badge: 10} per draw (T)
        per_draw.update(json.loads(j("select CostItems from TbChestInfo where ClassId=?", cid)[0][0]))
    return dict(badges_per_draw=per_draw, odds=X.odds, pools=X.pools, level_costs=[[l, {str(k): v for k, v in m.items()}] for l, m in X.level_costs],
                prop_share=X.prop_share)


# ------------------------------------------------------------------ commissions (T: TbTaskInfo Delegate, DelegateTaskRefreshWeights)
COIN_MAP = {11: 11, 12: 12, 13: 13, 14: 14, 18: 17, 19: 19, 21: 21, 22: 23}   # coin item id -> map (strategy_tables.py)


def reward_rules():
    return {i: (json.loads(a or "[]"), json.loads(b or "[]"), json.loads(d or "[]"))
            for i, a, b, d in j("select Id,IdList,WeightList,CountList from TbRewardRuleInfo")}


def daily_tasks():
    """What the daily tasks pay (T: TbTaskInfo TaskType='Daily'), with the level or region that opens each.
    Function and map-node unlock conditions are not read. Contribution Point is guild activity, not a held resource."""
    rules = reward_rules()
    out = []
    for cid, reward, rr, cond in j("select ClassId,Reward,RewardRuleId,AcquestCondition from TbTaskInfo where TaskType='Daily' order by ClassId"):
        items = defaultdict(float)
        for k, v in json.loads(reward or "{}").items():
            items[int(k)] += v
        for rid in json.loads(rr or "[]"):
            ids, w, cn = rules.get(rid, ([], [], []))
            tot = sum(w) or 1
            for k, iid in enumerate(ids):
                if iid > 0 and k < len(cn):
                    items[iid] += (w[k] / tot if k < len(w) else 1) * cn[k]
        items.pop(52, None)
        c = json.loads(cond or "{}")
        out.append(dict(level=c.get("Level", 10),
                        region=[c["MapClassId"], c["Region"]] if "MapClassId" in c else [],
                        items=[[k, v] for k, v in sorted(items.items())]))
    return out


# user-measured (facts S010): what one tool paid on the usual mine at Elite I, divided by that rank's x3.35.
# One tool is one swing; why it pays 10-16 times the table's per-swing count is not known.
MEASURED_HIT = {100: (41300, 515.2 / 5.75),  # PL053: mean of ten single hammers at Expert I
               101: (1, 2680 / 3.35), 102: (42200, 536 / 3.35), 103: (41400, 257 / 3.35)}


def mop_up():
    """What one mop-up tool pays on average in its Material Realm (T: TbMopUpDungeonInfo, TbMopUpMaterialInfo,
    reward rules). A tool is one swing; the mine it lands on follows spawn weight x durability. The realm's main
    resource is scaled so that the usual mine pays the measured hit; side resources are the table's one swing.
    Break rewards and free chests are left out: swings needed to break a mine are not in the tables.
    Per item: [id, amount that rises with rank (TbLevelNumber 6), flat amount]."""
    rules = {i: (json.loads(a or "[]"), json.loads(b or "[]"), json.loads(d or "[]"), json.loads(s or "[]"), pc)
             for i, a, b, d, s, pc in j("select Id,IdList,WeightList,CountList,SubRankCountId,Percent from TbRewardRuleInfo")}
    mines = {i: (json.loads(a or "[]"), dur, cost)
             for i, a, dur, cost in j("select ClassId,AttackRewardIds,Durability,NeedCost from TbMopUpMaterialInfo")}
    out = []
    for cost, spawn in j("select CostDict,GenerateMaterialRuleId from TbMopUpDungeonInfo"):
        ids, weights = rules[spawn][0], rules[spawn][1]
        share = {m: w * mines[m][1] for m, w in zip(ids, weights) if mines[m][2]}
        total = sum(share.values())
        pays = defaultdict(lambda: [0.0, 0.0])
        for m, s in share.items():
            for rid in mines[m][0]:
                items, w, count, scale, pc = rules[rid]
                for k, item in enumerate(items):
                    got = s / total * min(1.0, pc * w[k] / sum(w)) * count[k]
                    pays[item][0 if k < len(scale) and scale[k] == 6 else 1] += got
        for tool, n in json.loads(cost).items():
            main, hit = MEASURED_HIT[int(tool)]
            usual = max(share, key=share.get)
            table = sum(count[k] * min(1.0, pc * w[k] / sum(w)) for rid in mines[usual][0]
                        for items, w, count, scale, pc in [rules[rid]] for k, item in enumerate(items) if item == main)
            pays[main] = [pays[main][0] * hit / table, pays[main][1]]
            out.append(dict(tool=int(tool), items=[[i, a / n, b / n] for i, (a, b) in sorted(pays.items())]))
    return out


def events():
    """Event rewards from the tables, as claims (season, day, items). season 0: day is the server day (T: row day N is server day N+1,
    PE001); otherwise day counts from that season's first day (0). A: every task, level and game of an event is done as it opens.
    Not read: paid tracks, dated linkage events, the two Fantasia Ascent growth funds."""
    claims = defaultdict(lambda: defaultdict(float))
    rules = reward_rules()

    def add(season, day, items, scale=1.0):
        for k, v in items.items():
            claims[(season, int(day))][int(k)] += v * scale

    def rows(sql, *a):
        return j(sql, *a)

    opens = defaultdict(list)     # activity type -> (season, first day, id)
    for t, i, d in rows("select ActivityType,Id,DaysSinceServerStart from TbActivityInfo where DaysSinceServerStart>=0"):
        if i < 100:
            opens[t].append((0, d + 1, i))
    for t, i, sn, off in rows("select ActivityType,Id,Season,OpenTimeOffset from TbAstrologicalSeasonActivityInfo where OpenTimeOffset>=0"):
        opens[t].append((sn, off // 24, i))
    sn_rows = defaultdict(list)
    for r in seasons():
        if r["rank"] in DB.era_start:
            sn_rows[r["season"]].append(DB.era_start[r["rank"]])
    first = {n: min(v) for n, v in sn_rows.items()}
    keep = j("select RankKeepDays from TbRankKeepTimeInfo where ReleaseType='OpenTest' order by rowid desc limit 1")[0][0]
    length = {n: first.get(n + 1, v + keep) - v for n, v in first.items()}
    tasks = {c: (rt or "None", json.loads(r or "{}")) for c, rt, r in rows("select ClassId,RefreshType,Reward from TbTaskInfo")}

    # sign-ins: 1001 repeats 1 for another region, so one of the two
    for season, day0, i in opens["ActivitySign"]:
        if i == 1001:
            continue
        for d, rw in rows("select Days,Rewards from TbActivitySignDaysInfo where Id=?", i):
            add(season, day0 + d - 1, json.loads(rw))

    # seven-day tasks and their score steps (A: class rewards as for the Mage)
    for season, day0, i in opens["SevenDayTask"]:
        item = rows("select ScoreItemId from TbSevenDayTaskActivityInfo where ActivityId=?", i)
        if not item:
            continue
        steps = []
        for (sc,) in rows("select Scores from TbSevenDayTaskPhaseInfo where ActivityId=?", i):
            for sid in json.loads(sc):
                steps += rows("select Score,Rewards from TbSevenDayTaskScoreRewardInfo where Id=?", sid)
        score = 0
        for d, ts in sorted(rows("select Days,Tasks from TbSevenDayTaskInfo where ActivityId=?", i)):
            before = score
            for t in json.loads(ts):
                rw = tasks.get(t, ("", {}))[1]
                score += rw.get(str(item[0][0]), 0)
                add(season, day0 + d - 1, rw)
            for need, rw in steps:
                if before < need <= score:
                    rw = json.loads(rw)
                    add(season, day0 + d - 1, rw.get("Fashi", rw))

    # battle pass, free track
    pass_opens = [(0, d + 1, i) for i, d in rows("select Id,DaysSinceServerStart from TbActivityInfo where ActivityType='BattlePass' and DaysSinceServerStart>=0 and Id<100")]
    pass_opens += [x for x in opens["BattlePass"] if x[0]]
    for season, day0, i in pass_opens:
        row = rows("select ExpCfgId,Tasks,ExpItemId from TbBattlePassInfo where Id=?", i)
        if not row:
            continue
        cfg, ts, xp_item = row[0]
        need = json.loads(rows("select Exp from TbLevelExp where Id=?", cfg)[0][0])
        ts = [tasks[t] for t in json.loads(ts) if t in tasks]
        per = lambda kind: sum(r.get(str(xp_item), 0) for k, r in ts if k == kind)
        days = length.get(season, 42) if season else 14
        xp = lambda d: per("Daily") * d + per("Weekly") * ((d + 6) // 7) + per("None") * d / days
        got = 0
        for d in range(1, days + 1):
            level = max((lv for lv, v in enumerate(need) if v <= xp(d)), default=0)
            for (rw,) in rows("select NormalReward from TbBattlePassLevelInfo where Id=? and Level>? and Level<=?", i, got, level):
                for rid in json.loads(rw or "[]"):      # pass rewards are reward-rule numbers
                    ids, w, cn = rules.get(rid, ([], [], []))
                    tot = sum(w) or 1
                    add(season, day0 + d - 1, {str(iid): (w[k] / tot if k < len(w) else 1) * cn[k]
                                                for k, iid in enumerate(ids) if iid > 0 and k < len(cn)})
            got = max(got, level)

    # season growth funds, free track (A: every step reached by the season's last day)
    for season, day0, i in opens["ActivityGrowthFund"]:
        if not season:
            continue
        for (rw,) in rows("select r.Rewards from TbActivityGrowthFundInfo f join TbActivityGrowthFundRewardInfo r on r.FundId=f.FundId where f.GroupId=?", i):
            add(season, length.get(season, 42) - 1, json.loads(rw or "{}"))

    # puzzle: every level's award when it unlocks
    for season, day0, i in opens["Puzzle"]:
        if season:
            continue
        for h, rw in rows("select UnlockHours,Award from TbActivityPuzzleInfo where Id=?", i):
            add(0, day0 + h // 24, json.loads(rw))

    # bingo: one draw opens one square; full boards pay squares, lines and the round award
    for season, day0, i in opens["BingoActivity"]:
        if season:
            continue
        row = rows("select SingleCostCount,ItemId,TaskIdList,RoundAwardDict from TbBingoActivityInfo where Id=?", i)
        if not row:
            continue
        cost, ticket, ts, ra = row[0]
        ts = [tasks[t] for t in json.loads(ts) if t in tasks]
        draws = sum(r.get(str(ticket), 0) * (7 if k == "Daily" else 1) for k, r in ts) / cost
        for rnd, award in sorted(json.loads(ra).items(), key=lambda x: int(x[0])):
            grid = rows("select GridAward from TbBingoActivityGridInfo where RoundId=?", int(rnd))
            f = max(0.0, min(1.0, draws / max(1, len(grid))))
            draws -= f * len(grid)
            total = defaultdict(float)
            for (a,) in grid:
                for k, v in json.loads(a).items():
                    total[k] += v * f
            for (a,) in rows("select LineAward from TbBingoActivityLineInfo where RoundId=?", int(rnd)):
                for k, v in json.loads(a).items():
                    total[k] += v * f ** 4        # A: chance all four squares of a line are open
            if f >= 1:
                for k, v in award.items():
                    total[k] += v
            for d in range(7):
                add(0, day0 + d, total, 1 / 7)

    # scratch cards: expected prizes of the cards the tasks give (card colour = the card item's quality)
    group = defaultdict(list)
    for g, w, rw, pw in rows("select GroupId,Weight,Reward,RewardWeight from TbScratchCardActivityRewardInfo"):
        group[g].append((w, json.loads(rw), json.loads(pw)))

    def expect(g):
        out = defaultdict(float)
        total = sum(w for w, _, _ in group[g]) or 1
        for w, rw, pw in group[g]:
            tot = sum(pw.values()) or 1
            for prize, items in rw.items():
                for k, v in items.items():
                    out[k] += v * w / total * pw.get(prize, 0) / tot
        return out

    for season, day0, i in opens["ScratchCard"]:
        if season:
            continue
        row = rows("select CardGachaRules,TaskIdList from TbScratchCardActivityInfo where Id=?", i)
        if not row:
            continue
        rules, ts = json.loads(row[0][0]), [tasks[t] for t in json.loads(row[0][1]) if t in tasks]
        cards = defaultdict(float)
        for k, r in ts:
            for item, v in r.items():
                cards[int(item)] += v * (7 if k == "Daily" else 1)
        for item, n in cards.items():
            colour = rows("select Quality from TbItemInfo where ClassId=?", item)[0][0]
            for slot in rules.get(colour, []):   # A: each listed pool is one of the card's prizes, weights pick between pools listed together
                tot = sum(slot.values()) or 1
                for g, w in slot.items():
                    for d in range(7):
                        add(0, day0 + d, expect(int(g)), n * w / tot / 7)

    return [[sn, d, [[k, round(v, 4)] for k, v in sorted(it.items())]] for (sn, d), it in sorted(claims.items())]


def prayer():
    """What a Goddess Prayer pays (T: shard cost of each skill rank, published drop rates, the Mage pool by quality).
    The shard drop is 3 pieces of one skill of the pool (notes/goddess_prayer.md)."""
    pieces = [p for (p,) in j("select Piece from TbSkillRankInfo order by Rank")]
    rate = {q: p / 10000.0 for q, p in j("select Quality,PityProbability from TbGachaPityProbabilityInfo where GachaType='Skill' and GroupType='Skill'")}
    pool = dict(j("select i.quality,count(*) from TbProfessionBaseInfo p, json_each(p.Skills) s join items i on i.id=s.value "
                  "where p.Profession='Fashi' group by 1"))
    first = {q: r for q, r in j("select Quality,min(Rank) from TbSkillRankInfo group by 1")}
    return dict(pieces=pieces, shard_drop=3,
                kinds=[[rate[q], pool[q], first[q]] for q in ("Blue", "Purple", "Orange")])


def arena():
    """Arena (T): the daily award at rank 51-100 (user: assume always top 100) and the weekly Arena shop's fixed lines.
    The three dishes drawn each week are left out (dishes are not modelled)."""
    award = json.loads(j("select Award from TbArenaDailyAwardInfo where PlanesCount=1 and LastRank=100")[0][0])
    goods = []
    groups, counts = j("select GroupIdList,GroupRandomCounts from TbShopInfo where Id=30")[0]
    for g in json.loads(groups):
        lines = json.loads(j("select ShopGoodsList from TbShopGoodsGroupInfo where GroupId=?", g)[0][0])
        if len(lines) == 1:
            for item, count, price, cur, stock in j("select ItemId,Count,OriginalPrice,Currency,Inventory from TbShopGoodsInfo where Id=?", lines[0]):
                if cur == 7:
                    goods.append([item, count, price, 999 if stock < 0 else stock])
    return dict(daily=[[int(k), v] for k, v in award.items()], goods=goods)


def general_shop():
    """The general shop (TbShopInfo 1): what one stock of it holds on average at each sub-rank, as
    [item, amount, Rolla], and the refresh prices. Slots pick a goods group by weight; goods are tiered by rank."""
    gids, picks, prices = j("select GroupIdList,GroupRandomCounts,RefreshPriceBase from TbShopInfo where Id=1")[0]
    goods = {i: (item, n, price, w, json.loads(c or "{}"))
             for i, item, n, price, cur, w, c in j("select Id,ItemId,Count,OriginalPrice,Currency,Weight,Condition from TbShopGoodsInfo")
             if cur == 1}
    groups = {g: (json.loads(c) if c else None, json.loads(l or "[]"))
              for g, c, l in j("select GroupId,ComplexGroupWeight,ShopGoodsList from TbShopGoodsGroupInfo")}
    order = U.SUBRANKS

    def expect(gid, at, share, out):
        weights, lst = groups[gid]
        if weights:
            total = sum(weights.values())
            for sub_gid, w in weights.items():
                expect(int(sub_gid), at, share * w / total, out)
            return
        here = []
        for x in lst:
            g = goods.get(x[0] if isinstance(x, list) else x)
            if g is None:
                continue
            lo, hi = g[4].get("From"), g[4].get("To")
            if (lo is None or order.index(lo) <= at) and (hi is None or at <= order.index(hi)):
                here.append(g)
        total = sum(g[3] for g in here)
        for item, n, price, w, _ in here:
            out[item][0] += share * w / total * n
            out[item][1] += share * w / total * price

    offers = []
    for at in range(len(order)):
        out = defaultdict(lambda: [0.0, 0.0])
        for gid, n in zip(json.loads(gids), json.loads(picks)):
            expect(gid, at, n, out)
        offers.append([[i, a, b] for i, (a, b) in sorted(out.items())])
    return dict(offers=offers, refresh=json.loads(prices))


def dawnium_offers():
    """Every Dawnium offer of the daily shop (TbShopInfo 2), the travelling merchant (shop 51) and quick buy
    (TbQuickBuyInfo), read from the tables: nothing is picked by hand. A discounted price is the list price x the
    mean of its discount list (the discount odds are not in the tables: assumed equal)."""
    goods = {}
    for i, item, n, price, cur, w in j("select Id,ItemId,Count,OriginalPrice,Currency,Weight from TbShopGoodsInfo"):
        off = j("select PriceOffList from TbShopGoodsPriceOffInfo where Id=?", i)
        f = json.loads(off[0][0]) if off else [1]
        goods[i] = (item, n, price * sum(f) / len(f), cur, w)
    groups = {g: (json.loads(c) if c else None, [x[0] if isinstance(x, list) else x for x in json.loads(l or "[]")])
              for g, c, l in j("select GroupId,ComplexGroupWeight,ShopGoodsList from TbShopGoodsGroupInfo")}

    def odds(gid, share, out):
        """goods id -> expected number on offer in one stock"""
        weights, lst = groups[gid]
        if weights:
            total = sum(weights.values())
            for g, w in weights.items():
                odds(int(g), share * w / total, out)
            return
        here = [x for x in lst if x in goods]
        total = sum(goods[x][4] for x in here)
        for x in here:
            out[x] += share * goods[x][4] / total if total else share / len(here)

    out = []
    for shop, kind in ((2, "daily"), (51, "merchant")):
        gids, picks = j("select GroupIdList,GroupRandomCounts from TbShopInfo where Id=?", shop)[0]
        found = defaultdict(float)
        for gid, n in zip(json.loads(gids), json.loads(picks)):
            odds(gid, n, found)
        for g, chance in sorted(found.items()):
            item, n, price, cur, _ = goods[g]
            if cur == 2 and chance > 0 and price > 0:      # the free stamina is claimed by the walk itself
                out.append(dict(kind=kind, item=item, count=n, price=price, chance=min(1.0, chance)))
    cols = "select ItemId,PriceList,PriceBuyCount,BaseCount,SubRankScaleId,RefreshType,Condition,CurrencyId from TbQuickBuyInfo"
    for item, prices, times, n, scale, refresh, cond, cur in j(cols):
        if cur != 2:
            continue
        c = json.loads(cond or "{}")
        out.append(dict(kind="quick", item=item, count=n, ladder=[[p, t] for p, t in zip(json.loads(prices), json.loads(times))],
                        daily=refresh == "Daily", ranked=scale == 6, level=c.get("Level", 0), map=c.get("MapClassId", 0)))
    return out


def commissions():
    ts = json.loads(j("select TaskSettings from TbGameSettings")[0][0])
    W = {int(k): v for k, v in ts["DelegateTaskRefreshWeights"].items()}
    rules = reward_rules()
    groups = defaultdict(list)
    for gid, rr, fr in j("select GroupId,RewardRuleId,NpcFriendshipReward from TbTaskInfo where TaskType='Delegate'"):
        groups[gid].append((json.loads(rr or "[]"), json.loads(fr or "{}")))
    maps = [11, 12, 13, 14, 17, 19, 21, 23]
    out = []
    for gid, rows in sorted(groups.items()):
        if gid % 100 >= len(maps):      # version 173 added groups for a map the planner does not model yet
            continue
        items, aff = defaultdict(float), 0.0
        for rr, fr in rows:
            aff += sum(fr.values()) / len(rows)
            for rid in rr:
                ids, w, cn = rules.get(rid, ([], [], []))
                tot = sum(w) or 1
                for k, iid in enumerate(ids):
                    if iid > 0 and k < len(cn):
                        items[iid] += (w[k] / tot if k < len(w) else 1) * cn[k] / len(rows)
        out.append(dict(group=gid, map=maps[gid % 100], weight=W.get(gid, 0), affinity=aff,
                        items=[[k, v] for k, v in sorted(items.items())]))
    return out


# ------------------------------------------------------------------ appearance (T: TbAppearancePropInfo, TbLevelExp 6; facts S031)
def appearance():
    lv = {l: json.loads(a) for l, a in j("select Level, Attribuate from TbAppearancePropInfo")}
    return dict(exp=json.loads(j("select Exp from TbLevelExp where Id=6")[0][0])[:len(lv) + 1],
                attr=[lv.get(i, {}) for i in range(0, max(lv) + 1)])


def dishes():
    """Permanent-stat dishes (T: TbCookingInfo, TbCookingPropEffectFullInfo; BattleFormula.CalcCookingPropValue) and
    what their seasonings cost in the General shop."""
    season = {}
    for item, price, count in j("select ItemId, OriginalPrice, Count from TbShopGoodsInfo where Id between 10701 and 10708"):
        season[item] = price / count
    tiers = {}
    for cid, start, eff in j("select CookingId, StartCount, Efficiency from TbCookingPropEffectFullInfo order by StartCount"):
        tiers.setdefault(cid, []).append([start, eff / 10000])
    out = []
    for cid, mats, effects, cond in j("select Id, Materials, EffectInfos, Condition from TbCookingInfo"):
        mats, prop = json.loads(mats or "{}"), json.loads(effects).get("Prop")
        if cid not in tiers or not mats or not prop:
            continue
        rank = j("select Rank from TbItemInfo where ClassId=?", cid)[0][0]
        E.load_curves([prop["PropId"]])
        row = E.B.CURVES.get((prop["PropId"], int(rank)), {})
        out.append(dict(id=cid, recipe=json.loads(cond).get("ClassId", 0), mats=[[int(k), v] for k, v in mats.items()],
                        props={p: row[p] for p in prop["PropTypes"] if p in row}, tiers=tiers[cid]))
    return dict(list=out, season=[[k, v] for k, v in season.items()])


def appearance_items():
    """Appearance exp a first copy of each cosmetic adds (T: TbFashionExpGroupInfo, by item type and quality)."""
    order = ["White", "Blue", "Purple", "Orange", "Gold", "Red", "Rainbow"]
    out = {}
    for types, quals, exps in j("select FashionItemTypeList, FashionQualityList, FashionExpList from TbFashionExpGroupInfo"):
        exp = dict(zip(json.loads(quals), json.loads(exps)))
        for t in json.loads(types):
            for cid, q in j("select ClassId, Quality from TbItemInfo where ItemType=?", t):
                if q in exp:
                    out[str(cid)] = exp[q]
    return out


def friendship():
    """[[cumulative affinity, sub-rank needed]] by companion level (T: TbNpcFriendshipLevelInfo, Killian's curve)."""
    nid = B.companions.PARTNER_IDS["Killian"]
    return [[e, s] for e, s in j("select FriendshipExp, SubRankLimit from TbNpcFriendshipLevelInfo where Id=? order by Level", nid)]


def seasons():
    """Season levels: XP and more levels past the top sub-rank's cap of the era (T), converted at season end."""
    out = []
    for s, rank, base, pl, eq, sk, pet, rel in j(
            "select Season,Rank,BaseBlessAwardCount,BlessPlayerLevelScoreRate,BlessEquipLevelScoreRate,BlessSkillLevelScoreRate,"
            "BlessPetLevelScoreRate,BlessTreasureLevelScoreRate from TbAstrologicalSeasonConfig order by Season"):
        exp = [r[0] for r in j("select Exp from TbLevelBlessInfo where Rank=? order by BlessLevel", rank)]
        skill_cost = [sum(json.loads(r[0]).values()) for r in j(
            "select LevelCostItems from TbSkillSlotUpgradeBlessInfo where Rank=? order by BlessLevel", rank)]
        caps = dict(j("select PlayerBlessLevel,SkillBlessLevel from TbSystemLevelLimitInfo where SubRank=?", rank + "3"))
        skill_cap = [caps.get(i, 0) for i in range(len(exp) + 1)]     # by player season level
        out.append(dict(season=s, rank=rank, sub=rank + "3", base=base, exp=exp, skill_cost=skill_cost, skill_cap=skill_cap,
                        score=dict(player=pl, equip=eq, skill=sk, pet=pet, relic=rel)))
    return out


def promo_areas():
    """Where each promotion item is gathered or dropped (T: TbItemMapLocationInfo): item -> [[map, region]]."""
    need = {int(k) for r in j("select Items from TbPlayerSubRankInfo") for k in json.loads(r[0] or "{}")}
    return {str(i): [[a["MapClassId"], r] for a in json.loads(d)["AreaDatas"] for r in a["Areas"]]
            for i, d in j("select ItemId,Data from TbItemMapLocationInfo") if i in need and i > 2}


def daily_nodes():
    """Map nodes with a daily cap that cost no stamina: what one touch pays on average, and which maps spawn them.
    From data/entities/entity_caps.csv and entity_rewards.csv (both built from the game files).
    Rows with a condition or a rank multiplier are left out (ingredient nodes differ per map)."""
    def read(name):
        with open(os.path.join(ROOT, "data", "entities", name), encoding="utf-8-sig") as f:
            return list(csv.DictReader(f))

    pays = defaultdict(dict)
    seen = set()
    for r in read("entity_rewards.csv"):
        key = (r["class_id"], r["rule"], r["item_id"])
        if r["source"] != "class_rule" or not r["item_id"] or r["condition"] or r["mult"] or key in seen:
            continue
        seen.add(key)
        roll = (float(r["roll_min"]) + float(r["roll_max"])) / 2 if r["roll_min"] else 1.0
        got = float(r["prob"]) * float(r["count"]) * roll
        pays[int(r["class_id"])][r["item_id"]] = pays[int(r["class_id"])].get(r["item_id"], 0) + got
    groups = {int(g): json.loads(e) for g, e in j('select Id, Entitys from TbMapEntityGroupInfo')}
    maps = defaultdict(set)
    for m, rg in j("select ClassId, RefreshGroups from TbMapAreaInfo where RefreshGroups is not null"):
        for g in json.loads(rg):
            for c in groups.get(g, []):
                maps[c].add(m)
    out, done = [], set()
    for r in read("entity_caps.csv"):
        c, group = int(r["class_id"]), r["periodicity_group"]
        if r["date_type"] != "Day" or group in done or c not in pays or c not in maps:
            continue
        done.add(group)
        out.append(dict(node=c, cap=int(r["max_count"]), items=pays[c], maps=sorted(maps[c])))
    return out


def ingredient_nodes():
    """The capped ingredient nodes (T: TouchCook caps per periodicity group per day; rewards by MapGroupId):
    for each group, what one touch pays on average on each map that spawns it."""
    def read(name):
        with open(os.path.join(ROOT, "data", "entities", name), encoding="utf-8-sig") as f:
            return list(csv.DictReader(f))

    group_of = dict(j("select ClassId, MapGroupId from TbMapInfo"))
    entity_groups = {int(g): json.loads(e) for g, e in j('select Id, Entitys from TbMapEntityGroupInfo')}
    spawns = defaultdict(set)
    for m, rg in j("select ClassId, RefreshGroups from TbMapAreaInfo where RefreshGroups is not null"):
        for g in json.loads(rg):
            for c in entity_groups.get(g, []):
                spawns[c].add(m)
    pays, seen = defaultdict(dict), set()
    for r in read("entity_rewards.csv"):
        if r["source"] != "class_rule" or not r["item_id"] or not r["condition"]:
            continue
        mg = json.loads(r["condition"]).get("MapGroupId")
        key = (r["class_id"], mg, r["rule"], r["item_id"])
        if mg is None or key in seen:
            continue
        seen.add(key)
        roll = (float(r["roll_min"]) + float(r["roll_max"])) / 2 if r["roll_min"] else 1.0
        got = pays[(int(r["class_id"]), mg)]
        got[int(r["item_id"])] = got.get(int(r["item_id"]), 0) + float(r["prob"]) * float(r["count"]) * roll
    groups = {}
    for r in read("entity_caps.csv"):
        if r["stage_type"] != "TouchCook" or r["date_type"] != "Day":
            continue
        c = int(r["class_id"])
        cap, maps = groups.setdefault(r["periodicity_group"], (int(r["max_count"]), {}))
        for m in sorted(spawns.get(c, [])):
            got = pays.get((c, group_of.get(m)))
            if got:
                maps.setdefault(m, got)
    return [dict(cap=cap, maps=[dict(map=m, items=i) for m, i in sorted(maps.items())])
            for _, (cap, maps) in sorted(groups.items())]


def quick_sources():
    """Dish ingredients that can be fetched on demand, as [item, map (0 = any), seconds per unit]: uncapped
    gathering nodes and monster drops (rule 1200), each at its refresh interval (T: TbMapAreaInfo RefreshIntervals)."""
    def read(name):
        with open(os.path.join(ROOT, "data", "entities", name), encoding="utf-8-sig") as f:
            return list(csv.DictReader(f))

    wanted = {int(k) for r in j("select Materials from TbCookingInfo") for k in json.loads(r[0] or "{}")}
    group_of = dict(j("select ClassId, MapGroupId from TbMapInfo"))
    entity_groups = {int(g): json.loads(e) for g, e in j('select Id, Entitys from TbMapEntityGroupInfo')}
    spawns = {}
    for m, rg, ri in j("select ClassId, RefreshGroups, RefreshIntervals from TbMapAreaInfo where RefreshGroups is not null"):
        for g, t in zip(json.loads(rg), json.loads(ri or "[]")):
            for c in entity_groups.get(g, []):
                spawns[(c, m)] = min(t, spawns.get((c, m), t))
    capped = {int(r["class_id"]) for r in read("entity_caps.csv")}
    pays, seen = defaultdict(float), set()
    for r in read("entity_rewards.csv"):
        if r["source"] != "class_rule" or not r["item_id"] or not r["condition"] or int(r["class_id"]) in capped:
            continue
        mg = json.loads(r["condition"]).get("MapGroupId")
        key = (r["class_id"], mg, r["rule"], r["item_id"])
        if mg is None or key in seen or int(r["item_id"]) not in wanted:
            continue
        seen.add(key)
        roll = (float(r["roll_min"]) + float(r["roll_max"])) / 2 if r["roll_min"] else 1.0
        pays[(int(r["class_id"]), mg, int(r["item_id"]))] += float(r["prob"]) * float(r["count"]) * roll
    best = {}
    for (c, mg, item), got in pays.items():
        for (cls, m), t in spawns.items():
            if cls == c and group_of.get(m) == mg and got > 0:
                best[(item, m)] = min(t / got, best.get((item, m), 1e12))
    monster = min((t for (c, m), t in spawns.items() if c == 5011), default=0)
    for item, got in rule_expected(1200).items():
        if item in wanted and got > 0 and monster:
            best[(item, 0)] = monster / got
    return [[i, m, s] for (i, m), s in sorted(best.items())]


def build():
    static = P.build_static()
    stages, groups, skills, role = fights(static)
    gear, prof, partners, resonance, kit = account()
    ids = {1, 3, 50, 1801, 2010, 2051, 1200, 1210, 1211, 1212, 1213, 1214, 4030, 4031, 4032, 4033, 4100, 4101, 4102, 4104,
           5080, 5081, 5082}
    ids |= set(range(1000, 1017)) | set(range(1050, 1067)) | set(range(1100, 1108)) | set(range(1500, 1517)) | set(range(1550, 1567))
    ids |= {p["level_prop"] for p in prof.values()} | set(role.values()) | set(P.COMP_CURVE.values())
    ids |= {s["rp"] for s in skills.values() if s["rp"]} | {s["rp"] for s in kit if s["rp"]}
    cv = curves(ids)
    floats = sorted(B.FLOAT)
    rules_json = json.load(open(os.path.join(ROOT, "engine", "data", "rules.json"), encoding="utf-8"))
    head, rows = names()
    model = dict(
        schema="sxs-planner-model-v1",
        level_exp=P.EXP[:MAXLV + 1],
        pet_exp=json.loads(j("select Exp from TbLevelExp where Id=2")[0][0])[:MAXLV + 1],
        friend=friendship(),
        bed={str(k): v for k, v in P.BED.items()},
        ranks=ranks(),
        era_start=DB.era_start,
        seasons=seasons(),
        promo_areas=promo_areas(),
        daily_nodes=daily_nodes(),
        daily_tasks=daily_tasks(),
        mop_up=mop_up(),
        gear_sources=gear_sources(), dawnium_offers=dawnium_offers(),
        events=events(),
        arena=arena(),
        prayer=prayer(),
        guild=guild_shop(),
        general_shop=general_shop(),
        power_ach=power_achievements(),
        upg={str(l): {str(k): v for k, v in u.items()} for l, u in P.UPG.items()},
        slot={str(l): v for l, v in P.SLOTC.items()},
        items={str(k): v for k, v in DB.items.items()},
        daily_login={str(d): r for d, r in P.DAILY_LOGIN.items()},
        maps=list(P.MAPS),
        regions=regions(static),
        companions={str(m): [[n, P.COMP_CURVE[n]] for n in v] for m, v in P.MAP_COMPANIONS.items()},
        day1_partners=list(E.DAY1_PARTNERS),
        partner_stats=partners,
        stages=stages, groups=groups, skills=skills, role=role,
        curves=cv, floats=floats, rules=rules_json,
        gear=gear, prof=prof, resonance=resonance, kit=kit, suits=suit_pool(), island=[r for r in island_offers() if r[3] not in dict(gifts())] + island_gifts(), gifts=gifts(), sand_ach=sand_achievements(),
        rating=rating_tables(),
        classes=class_data(), journals=journals(), vault=vault_offers(), market=market(),
        relics=relics(),
        commissions=commissions(),
        appearance=appearance(), appearance_items=appearance_items(), dishes=dishes(), ingredient_nodes=ingredient_nodes(), quick_sources=quick_sources(),
        recipe_prices=[list(r) for r in j("select ClassId, Price from TbAuctionGoodsInfo where FirstCatalog='CatalogCookingFormula'")],
        table_rules=table_rules(),
        assumed=dict(class_lv=P.CLASS_LV, affinity=P.AFF, quality=dict(E.QUALITY, Gold=(0.62, 4, 1.025)),   # Mythic: 4 lines rolling 0.8-1.25
                     s_rank=bool(E.S_RANK)),
    )
    return model


def ref():
    """Python results for the Rust parity test (same inputs, planner.py's own rules)."""
    P.build_static()
    cases = []
    for lv, idx, up, slot, pull in [(1, 1, 0, 1, 0), (12, 2, 6, 6, 0), (27, 3, 16, 15, 20), (40, 4, 25, 20, 40),
                                    (52, 5, 40, 45, 60), (69, 7, 55, 53, 80), (85, 8, 70, 70, 200), (110, 11, 100, 100, 300)]:
        comps = ("Killian", "Hermes", "Qin", "Akane")
        power = P.power(lv, idx, up, slot, False, relic_stats=None, stell_pulled=pull, companions=comps)
        stats, loadout = P.sim_account(lv, idx, up, slot, stell_pulled=pull, companions=comps)
        cases.append(dict(level=lv, idx=idx, up=up, slot=slot, pulled=pull, power=power, stats=stats,
                          loadout=loadout))
    fights_ = []
    static = P.build_static()
    pick = [d for d in static.values() if d["ent"]]
    for n, d in enumerate(sorted(pick, key=lambda d: (d["map"], d["r"]))[::9]):
        c = cases[n % len(cases)]
        stats, loadout = P.sim_account(c["level"], c["idx"], c["up"], c["slot"], stell_pulled=c["pulled"],
                                       companions=("Killian", "Hermes", "Qin", "Akane"))
        try:
            w, share = E.fight((stats, loadout), c["level"], int(d["ent"]), d["level"], d["sub"], 6)
        except (KeyError, IndexError, TypeError):
            continue
        fights_.append(dict(case=n % len(cases), sid=int(d["ent"]), level=d["level"], sub=d["sub"], win=w, share=share))
    rel = []
    for badges, maps, sand in [({301: 40, 302: 10}, {11}, {41400: 3000}), ({301: 500, 302: 90, 303: 30, 304: 5}, {11, 12, 13}, {41400: 200000, 41401: 2000})]:
        stats, total, exp = P.RELIC_ENGINE.expected_stats(badges, maps, sand=sand)
        rel.append(dict(badges={str(k): v for k, v in badges.items()}, maps=sorted(maps), sand={str(k): v for k, v in sand.items()},
                        stats=stats, total=total, exp=exp))
    return dict(cases=cases, fights=fights_, relics=rel)


def main():
    m = build()
    if "--ref-only" not in sys.argv:
        with open(OUT, "w", encoding="utf-8") as f:
            json.dump(m, f, separators=(",", ":"), ensure_ascii=False)
        print(f"Wrote {OUT} ({os.path.getsize(OUT) / 1e6:.2f} MB): {len(m['regions'])} regions, {len(m['stages'])} stages, "
              f"{len(m['groups'])} monster groups, {len(m['commissions'])} commission groups")
    if "--ref" in sys.argv or "--ref-only" in sys.argv:
        r = ref()
        with open(REF, "w", encoding="utf-8") as f:
            json.dump(r, f, separators=(",", ":"))
        print(f"Wrote {REF}: {len(r['cases'])} accounts, {len(r['fights'])} fights, {len(r['relics'])} relic cases")


if __name__ == "__main__":
    main()
