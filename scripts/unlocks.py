r"""One lookup over the unlock gates in the decoded tables (read-only, data\sxs.db).

CLI:  python scripts\unlocks.py --level 27 --rank "Apprentice II" --day 1 [--cleared "10:*,11:0-20"] [--all]
      python scripts\unlocks.py --timeline            (markdown body used for notes\unlocks.md)
Import: unlocked(level, subrank, server_day, cleared_regions), next_unlocks(state), State, gates().

Every gate evaluates to True (open), False (locked) or None (depends on something the state does not hold:
story played, NPC friendship, stage cleared, items owned, activity schedule ...).
cleared_regions = iterable of (map, region), or None for "not tracked" (region conditions then give None).
"Cleared" means 100% progress and is also taken to mean activated and the map entered.

Assumptions (not table facts):
  * server day 1 = opening day; table "Days" values count from 0 (from TimeUtils.CalcDays, not observed in game).
  * server rank eras follow TbRankKeepTimeInfo OpenTest back to back, with no server-side delay or merge boost.
  * player platform: US region, OpenTest release, none of the special channels.
  * a furniture "hold 1 x" condition is met once the furniture's TbFurnitureInfo.UnlockCondition is met
    (repair cost / story step ignored).
  * the Key0=-1 row of a function type gates all its sub-rows (not applied to shops).
  * promotion needs player level = current rank's level cap (TbPlayerSubRankInfo), plus the items.
"""
import argparse, json, os, re, sqlite3, sys
from collections import namedtuple

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
DATA = os.path.join(ROOT, "data")

State = namedtuple("State", "level subrank server_day cleared_regions", defaults=(None,))
Gate = namedtuple("Gate", "cat name conds source note", defaults=("",))  # conds: list of condition dicts, all ANDed

SUBRANKS = ["None", "Norank"] + [f"{e}{i}" for e in ("Blackiron", "Bronze", "Silver", "Gold", "Saint", "Legend", "Angel") for i in (1, 2, 3)] \
    + [f"{e}_{i}" for e in ("Godtouched1", "Godtouched2", "Godtouched3", "Demigod1", "Demigod2", "Demigod3") for i in (1, 2, 3)]
RANKS = ["None", "Norank", "Blackiron", "Bronze", "Silver", "Gold", "Saint", "Legend", "Angel",
         "Godtouched1", "Godtouched2", "Godtouched3", "Demigod1", "Demigod2", "Demigod3"]
ERA_EN = dict(zip(RANKS[2:], ["Apprentice", "Elite", "Expert", "Champion", "Master", "Paragon", "Saint",
                              "Ethereal I", "Ethereal II", "Ethereal III", "Ascendant I", "Ascendant II", "Ascendant III"]))
SEASON_RANK = {i + 1: r for i, r in enumerate(RANKS[4:])}  # season 1 = Silver (TbAstrologicalSeasonConfig)
MAPS = [10, 11, 12, 13, 14, 16, 17, 19, 21, 23]
PLAYER_REGION, RELEASE_TYPE = "US", "OpenTest"
HIDDEN = "events & paid"
EVENT_PAT = re.compile(r"Activity|Pay|Voucher|Gift|BattlePass|Questionnaire|Linkage|Community|Social|TopUp|Creator|Puzzle|ScratchCard|Bingo|"
                       r"VIPLink|WX|Advert|ThirdParty|CloudDou|StoreReview|Redeem|Google|Appearance|Celebration|ClientVersion")
INCOME_TYPES = {"DemonBattlefield", "DailyDungeon", "SecretArea", "Arena", "QuickMopUp", "TeamChallenge", "TeamChallenge2v2",
                "DomainTeamChallenge", "JointStrike", "DemonInvade", "VoidFissure", "NormalMaterial", "FastHangUp", "SevenDayTask",
                "DailyReward", "MapGamePlayEnergyCollect", "LegionFight", "AstrologicalSeason", "Trade", "NpcAdventure", "Bagualu", "Cooking"}
# panel text "Reach Apprentice III to unlock Daily Quests / Weekly Quests / Commissions" (strings table)
PANEL_RANK = "Blackiron3"
FEATURE_NAMES = {"DemonBattlefield": "Demon Battlefield", "SecretArea": "Secret Area", "Legion": "Guild", "GameFastForward": "Battle fast-forward",
                 "HangUpQuickReceiveSwitch": "Hang-up quick receive", "Profession": "Class change", "FreedomProfession": "Free class switch"}


def subrank_index(s):
    """Accept table names (Blackiron2), in-game names (Apprentice II) or 'Norank'."""
    key = s.replace(" ", "").lower()
    for i, n in enumerate(SUBRANKS):
        if key == n.lower() or key == rank_name(n).replace(" ", "").lower():
            return i
    raise ValueError(f"unknown rank {s!r}")


def _game_names():
    """data\\game_names.csv (python scripts\\game_names.py): file name -> in-game name, per group."""
    import csv
    out = {}
    with open(os.path.join(DATA, "game_names.csv"), encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            out.setdefault(r["group"], {})[r["file_name"]] = r["game_name"]
    return out


GAME = _game_names()


def gear_name(x):
    return GAME.get("gear_slot", {}).get(x, x)


def class_name(x):
    return GAME.get("class", {}).get(x, x)


def rank_name(sub):
    if sub in ("None", "Norank"):
        return "No Rank"
    if sub in GAME.get("rank", {}):
        return GAME["rank"][sub]
    i = SUBRANKS.index(sub) - 2
    if i < 21:
        return f"{ERA_EN[RANKS[2 + i // 3]]} {'I' * (i % 3 + 1)}"
    return f"{ERA_EN[RANKS[9 + (i - 21) // 3]]} step {(i - 21) % 3 + 1}"


def rank_of_sub(sub_i):
    """Index into RANKS for an index into SUBRANKS."""
    if sub_i < 2:
        return sub_i
    i = sub_i - 2
    return 2 + i // 3 if i < 21 else 9 + (i - 21) // 3


class DB:
    def __init__(self):
        path = os.path.abspath(os.path.join(DATA, "sxs.db")).replace("\\", "/")
        self.con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        self.cond = {i: json.loads(c) for i, c in self.q("select ClassId,Condition from TbConditionInfo")}
        with open(os.path.join(DATA, "entities", "composite_types.json")) as f:
            self.comp = {int(k): v for k, v in json.load(f).items()}
        self.items = dict(self.q("select id,name from items"))
        with open(os.path.join(DATA, "text", "resolved_keys.json"), encoding="utf-8") as f:
            self.keys = json.load(f)["keys"]
        with open(os.path.join(DATA, "entities", "region_names.json"), encoding="utf-8") as f:
            self.regions = json.load(f)
        self.furn = {r[0]: (r[1], json.loads(r[2])) for r in self.q("select ClassId,FurnitureType,UnlockCondition from TbFurnitureInfo")}
        self.sub = {r[0]: r[1:] for r in self.q("select SubRank,LevelLimit,PetLevelLimit,GemLevelLimit,Items from TbPlayerSubRankInfo")}
        self.caps = {(r[0], r[1]): r[2:] for r in self.q(
            "select SubRank,PlayerLevel,SkillLevel,EquipLevel,PetLevel,TreasureLevel from TbSystemLevelLimitInfo")}
        self.mult = json.loads(self.q("select Nums from TbLevelNumber where Id=6")[0][0])
        keep = {r: d for r, d in self.q("select Rank,RankKeepDays from TbRankKeepTimeInfo where ReleaseType=?", RELEASE_TYPE)}
        self.era_start, day = {}, 1
        for r in RANKS[2:]:
            if r in keep:
                self.era_start[r] = day
                day += keep[r]

    def q(self, sql, *a):
        return self.con.execute(sql, a).fetchall()

    def text(self, key):
        return (self.keys.get(key) or {}).get("5eaa2fd3")

    def item(self, i):
        return self.items.get(i, f"item {i}")

    def map_name(self, m):
        return (self.regions.get(str(m)) or {}).get("name_en") or f"map {m}"

    def region_name(self, m, r):
        n = (self.regions.get(str(m)) or {}).get("regions", {}).get(str(r))
        return n[0] if n and n[0] else f"{self.map_name(m)} region {r}"

    def server_era(self, day):
        """Index into RANKS of the server's rank on that day."""
        return max(RANKS.index(r) for r, s in self.era_start.items() if day >= s)


_db = None


def db():
    global _db
    if _db is None:
        _db = DB()
    return _db


# ---------------------------------------------------------------- condition evaluation
def all3(values):
    values = list(values)
    return False if False in values else None if None in values else True


def any3(values):
    values = list(values)
    return True if True in values else None if None in values else False


def evaluate(cond, st, depth=0):
    """-> (True/False/None, [readable unmet or unknown requirements])."""
    D = db()
    keys = set(cond) - {"Jumpable"}
    sub_i = subrank_index(st.subrank)
    if not keys:
        return True, []
    if depth > 8:
        return None, ["condition nesting too deep"]
    if keys == {"Ids"}:
        # composite; And unless composite_types.json says Or (single-element lists behave the same either way)
        parts, is_or = [], False
        for cid in cond["Ids"]:
            parts.append(evaluate(D.cond.get(cid, {"missing": cid}), st, depth + 1))
        owner = next((k for k, v in D.cond.items() if v is cond), None)
        is_or = D.comp.get(owner) == "Or"
        v = (any3 if is_or else all3)(p[0] for p in parts)
        if v is True:
            return True, []
        need = [n for p in parts if p[0] is not True for n in p[1]]
        return v, [" or ".join(need)] if is_or else need

    def out(value, text):
        return value, [] if value is True else [text]

    if keys == {"Level", "Op"}:
        return out(compare(st.level, cond["Op"], cond["Level"]), f"level {cond['Level']}")
    if keys == {"SubRank", "Op"}:
        return out(compare(sub_i, cond["Op"], SUBRANKS.index(cond["SubRank"])), f"rank {rank_name(cond['SubRank'])}")
    if keys == {"From", "To"}:
        return out(SUBRANKS.index(cond["From"]) <= sub_i <= SUBRANKS.index(cond["To"]),
                   f"rank {rank_name(cond['From'])} to {rank_name(cond['To'])}")
    if keys == {"Rank", "Op"} and isinstance(cond["Rank"], int):
        return out(compare(rank_of_sub(sub_i), cond["Op"], cond["Rank"]), f"rank era {ERA_EN.get(RANKS[cond['Rank']], 'No Rank')}")
    if "Rank" in keys and "Days" in keys and isinstance(cond["Rank"], str):
        r, era = RANKS.index(cond["Rank"]), D.server_era(st.server_day)
        day = D.era_start.get(cond["Rank"])
        first = day + cond["Days"] if day else None
        ok = day is not None and era >= r and (not cond.get("IsOnlyRank") or era == r) \
            and compare(st.server_day - day, cond.get("Op", ">="), cond["Days"])
        return out(ok, f"server day {first} ({ERA_EN[cond['Rank']]} era +{cond['Days']})")
    if {"Season", "Days"} <= keys:
        rank = SEASON_RANK.get(cond["Season"])
        day = D.era_start.get(rank)
        ok = day is not None and st.server_day >= day and compare(st.server_day - day, cond["Op"], cond["Days"]) \
            and (not cond.get("SpecificSeason") or RANKS[D.server_era(st.server_day)] == rank)
        return out(ok, f"server day {day + cond['Days'] if day else '?'} (season {cond['Season']} day {cond['Days']})")
    if keys == {"Day", "Op"}:
        return out(compare(st.server_day - 1, cond["Op"], cond["Day"]), f"server day {cond['Day'] + 1} (table Day {cond['Day']})")
    cleared = st.cleared_regions
    if keys in ({"MapClassId"}, {"MapClassId", "Region"}, {"MapClassId", "Region", "Progress"}):
        m = cond["MapClassId"]
        if "Region" not in cond:
            text = f"enter {D.map_name(m)}"
            if m == 10:
                return True, []
            return out(None if cleared is None else any(c[0] == m for c in cleared), text)
        text = f"{'clear' if 'Progress' in cond else 'activate'} {D.region_name(m, cond['Region'])}"
        return out(None if cleared is None else (m, cond["Region"]) in cleared, text)
    if keys == {"ClassId", "Count", "Op"} or keys == {"ClassId"}:
        cid = cond["ClassId"]
        if cid in D.furn:
            v, need = evaluate(D.furn[cid][1], st, depth + 1)
            return v, [f"{n} (for {D.item(cid)})" for n in need]
        return None, [f"own {cond.get('Count', 1)} x {D.item(cid)}"]
    if keys == {"Furniture"}:
        cid = next((c for c, (t, _) in D.furn.items() if t == cond["Furniture"]), None)
        if cid:
            return evaluate({"ClassId": cid}, st, depth + 1)
    if keys == {"RegionCodes", "Not"}:
        return out((PLAYER_REGION in cond["RegionCodes"]) != cond["Not"], "other client region")
    if keys == {"ReleaseTypes", "Not"}:
        return out((RELEASE_TYPE in cond["ReleaseTypes"]) != cond["Not"], "other release type")
    if keys == {"Channels", "Not"}:
        return out(bool(cond["Not"]), "special store channel")
    if keys == {"Rank", "Op"}:
        return out(compare(rank_of_sub(sub_i), cond["Op"], RANKS.index(cond["Rank"])), f"rank era {ERA_EN[cond['Rank']]}")
    if keys >= {"StoryKey"}:
        return None, [f"story '{cond['StoryKey']}'"]
    if keys == {"StageId", "Op"}:
        return None, [f"stage {cond['StageId']} cleared"]
    if "DungeonId" in keys:
        return None, ["that dungeon unlocked (dungeon progress)"]
    if "NpcClassId" in keys:
        return None, ["companion friendship / presence"]
    if keys == {"ItemType", "Count"}:
        return None, [f"own {cond['Count']} x any {cond['ItemType']}"]
    if "EntryIndex" in keys:
        return None, ["Demon Battlefield track progress (EntryIndex)"]
    if "EquipPos" in keys:
        return None, [f"{gear_name(cond['EquipPos'])} gear level {cond['Level']}" + (f", bless {cond['BlessLevel']}" if cond["BlessLevel"] else "")]
    if "CombatRating" in keys:
        return None, [f"combat power {cond['CombatRating']}"]
    if keys == {"Profession"}:
        return None, [f"class {class_name(cond['Profession'])}"]
    return None, ["unmodelled: " + "+".join(sorted(keys))]


def compare(a, op, b):
    return {">=": a >= b, ">": a > b, "<=": a <= b, "<": a < b, "==": a == b, "=": a == b, "!=": a != b}[op]


def gate_status(gate, st):
    parts = [evaluate(c, st) for c in gate.conds]
    v = all3(p[0] for p in parts)
    need = list(dict.fromkeys(n for p in parts if p[0] is not True for n in p[1]))
    if gate.note == "panel" and v is True and subrank_index(st.subrank) < SUBRANKS.index(PANEL_RANK):
        return None, [f"table accepts it now, panel text says {rank_name(PANEL_RANK)}"]
    return v, need


# ---------------------------------------------------------------- gates
def humanize(t):
    return FEATURE_NAMES.get(t) or re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", t).capitalize()


_gates = None


def gates():
    global _gates
    if _gates is not None:
        return _gates
    D, g = db(), []
    rows = [(t, k0, k1, json.loads(c)) for t, k0, k1, c in D.q("select Type,Key0,Key1,Condition from TbFunctionLimitInfo")]
    root = {t: c for t, k0, _, c in rows if k0 == -1}
    shop_gate = {k0: c for t, k0, _, c in rows if t == "Shop"}
    merge_tools = dict(D.q("select Id,Type from TbMopUpDungeonInfo"))
    for t, k0, k1, c in rows:
        if t == "Shop":
            continue
        cat = HIDDEN if EVENT_PAT.search(t) else "income & dailies" if t in INCOME_TYPES else "features"
        name = humanize(t)
        if k0 == -1:
            name += " (entry)"
        elif t == "ItemMerge" and k0:
            name += f": {D.item(k0)}"
        elif t == "QuickMopUp":
            name += f": {merge_tools.get(k0, k0)}"
        elif t == "DemonBattlefield" and k0:
            name += f": track {k0}"
        elif k0 > 0:
            name += f" #{k0}" + (f".{k1}" if k1 else "")
        conds = [c] + ([root[t]] if k0 != -1 and t in root else [])
        g.append(Gate(cat, name, conds, "TbFunctionLimitInfo"))
    # shops
    fallback = {50: "Traveling merchant A", 51: "Traveling merchant B (badges)", 52: "Traveling merchant C (gifts)",
                55: "Traveling merchant D (relics)", 56: "Traveling merchant (56)", 58: "Traveling merchant (58)"}
    kingdom = set()
    for sid, typ, filt, cycle in D.q("select Id,Type,FilterCondition,RefreshCycleType from TbShopInfo where Type in ('Normal','Legion','Map','DemonInvade') order by Id"):
        gc = shop_gate.get(sid) or {}
        if sid > 100 and set(gc) - {"Jumpable"} == {"MapClassId"}:
            m = gc["MapClassId"]
            if m in kingdom:
                continue
            kingdom.add(m)
            name = f"{D.map_name(m)} Kingdom Shop"
        else:
            name = D.text(f"shop_{sid}_name")
            if sid in fallback:
                name = fallback[sid]
            elif sid == 20:
                name = "Guild Shop"
            elif sid == 30:
                name = "Arena Shop"
            elif name == "General":
                name = "General Store"
            name = name or f"shop {sid}"
        conds = [c for c in (shop_gate.get(sid), json.loads(filt) if filt else None) if c]
        if cycle not in (None, "None"):
            name += f" [{cycle.lower()}]"
        g.append(Gate("shops", name, conds, "TbFunctionLimitInfo+TbShopInfo", "" if conds else "no gate row"))
    # repeatable tasks
    for cid, typ, c in D.q("select ClassId,TaskType,AcquestCondition from TbTaskInfo where TaskType in ('Daily','Weekly') order by ClassId"):
        title = D.text(f"task_{cid}_desc") or D.text(f"task_{cid}_title") or f"task {cid}"
        title = re.sub(r"<[^>]*>|\{\d\}", "", title).strip()
        g.append(Gate("income & dailies", f"{typ}: {title}", [json.loads(c) if c else {}], "TbTaskInfo", "panel"))
    g.append(Gate("income & dailies", "Commissions", [{"SubRank": PANEL_RANK, "Op": ">="}], "panel text only", "per-companion conditions not modelled"))
    # bed and cart
    for hid, furn, uc, pct in D.q("select Id,BindFurniture,UnlockCondition,EffectPercentPropType from TbHangUpInfo where Id<100"):
        what = re.sub(r"HangUp(\w+?)AddPercent", r"\1", pct)
        what = {"Exp": "XP", "Equip": "equipment", "Wood": "wood", "Stone": "stone", "Money": "Rolla", "RoughStone": "raw ore",
                "Sand": "sand", "Ganwu": "Battle Essence", "PetFood": "pet food"}.get(what, what)
        conds = [json.loads(uc), {"Furniture": furn}] if furn == "Bed" else [json.loads(uc)]
        g.append(Gate("income & dailies", f"{furn} income: {what}", conds, "TbHangUpInfo"))
    for cid, (ftype, c) in D.furn.items():
        g.append(Gate("features", f"Home: {D.item(cid)}", [c], "TbFurnitureInfo"))
    _gates = g
    return g


_regions = None


def region_rows():
    """World-map regions with their access condition and level limit."""
    global _regions
    if _regions is None:
        D = db()
        with open(os.path.join(DATA, "entities", "regions.json"), encoding="utf-8") as f:
            adj = {(r["map"], r["region"]): r["adjacent"] for r in json.load(f)["regions"]}
        _regions = {}
        for m, r, tag, aid, lvl, srank, off in D.q(
                "select ClassId,Region,RegionTag,AccessibleConditionId,LimitLevel,LimitServerRank,LimitServerRankUnlockDayOffset "
                f"from TbMapRegionInfo where ClassId in ({','.join(map(str, MAPS))})"):
            conds = [D.cond[aid]] if aid else []
            if lvl:
                conds.append({"Level": lvl, "Op": ">="})
            if srank not in (None, "None"):
                conds.append({"Rank": srank, "Days": off or 0, "IsOnlyRank": False, "Op": ">="})
            _regions[(m, r)] = dict(tag=tag, conds=conds, level=lvl, adjacent=[(m, a) for a in adj.get((m, r), [])])
    return _regions


def frontier(st):
    """Uncleared regions next to a cleared one -> [(name, status, needs)]. Needs cleared_regions."""
    cleared = st.cleared_regions
    if cleared is None:
        return []
    R, out = region_rows(), []
    for key, r in sorted(R.items()):
        if key in cleared or not (key == (10, 0) or any(a in cleared for a in r["adjacent"])):
            continue
        v, need = gate_status(Gate("", "", r["conds"], ""), st)
        out.append((db().region_name(*key), v, need))
    return out


def map_summary(st):
    """Per world map: main regions whose level / server limits are met (not the same as walkable)."""
    D, out = db(), []
    for m in MAPS:
        main = [r for k, r in region_rows().items() if k[0] == m and r["tag"] == "Main"]
        limits = [[c for c in r["conds"] if "Level" in c or "Rank" in c] for r in main]
        ok = sum(all(evaluate(c, st)[0] for c in cs) for cs in limits)
        first = min((r["level"] for r in main if r["level"]), default=0)
        out.append((D.map_name(m), ok, len(main), first))
    return out


# ---------------------------------------------------------------- public lookups
def normal_state(st):
    sub = SUBRANKS[subrank_index(st.subrank)]
    sub = "Norank" if sub == "None" else sub
    cl = None if st.cleared_regions is None else frozenset(tuple(x) for x in st.cleared_regions)
    return State(st.level, sub, st.server_day, cl)


def caps(st):
    D = db()
    st = normal_state(st)
    lim, pet, gem, _ = D.sub[st.subrank]
    # rows only cover the levels a rank can be at; below that range use the rank's first row
    levels = [l for s, l in D.caps if s == st.subrank]
    row = D.caps.get((st.subrank, max(min(st.level, lim, max(levels)), min(levels)))) if levels else None
    era = D.server_era(st.server_day)
    return dict(player_level=lim, skill=row[0] if row else None, equip=row[1] if row else None,
                pet=row[2] if row else None, relic=row[3] if row else None, gem=gem,
                income_multiplier=D.mult[subrank_index(st.subrank)] if subrank_index(st.subrank) < len(D.mult) else None,
                server_era=ERA_EN[RANKS[era]])


def promotion(st):
    D = db()
    i = subrank_index(st.subrank)
    if i + 1 >= len(SUBRANKS) or SUBRANKS[i + 1] not in D.sub:
        return None
    nxt = SUBRANKS[i + 1]
    items = json.loads(D.sub[nxt][3] or "{}")
    era = RANKS[rank_of_sub(i + 1)]
    return dict(subrank=nxt, name=rank_name(nxt), needs_level=D.sub[st.subrank][0],
                first_server_day=D.era_start.get(era),
                cost={D.item(int(k)): v for k, v in items.items()})


def unlocked(level, subrank, server_day, cleared_regions=None, include_events=False):
    """Everything known about one state: caps, open gates, gates that depend on untracked things, promotion, maps."""
    st = normal_state(State(level, subrank, server_day, cleared_regions))
    res = dict(state=st, caps=caps(st), open={}, depends={}, locked={}, promotion=promotion(st),
               maps=map_summary(st), frontier=frontier(st))
    for g in gates():
        if g.cat == HIDDEN and not include_events:
            continue
        v, need = gate_status(g, st)
        bucket = res["open" if v is True else "depends" if v is None else "locked"]
        bucket.setdefault(g.cat, []).append((g.name, need, g.note))
    return res


def opened(before, after, include_events=False):
    """Gates that are True in `after` and not in `before`."""
    return [g.name for g in gates()
            if (include_events or g.cat != HIDDEN) and gate_status(g, after)[0] is True and gate_status(g, before)[0] is not True]


def next_unlocks(state, include_events=False):
    """What the next level / rank / server day / region clear opens, each changed alone from `state`."""
    D = db()
    st = normal_state(State(*state))
    out = {}
    for level in range(st.level + 1, 401):
        names = opened(st, st._replace(level=level), include_events)
        newmaps = [f"{a[0]}: {b[1] - a[1]} more main regions within level" for a, b in
                   zip(map_summary(st._replace(level=level - 1)), map_summary(st._replace(level=level))) if b[1] > a[1]]
        if names or newmaps:
            out["level"] = dict(level=level, opens=names + newmaps, over_cap=level > D.sub[st.subrank][0])
            break
    p = promotion(st)
    if p:
        out["rank"] = dict(p, opens=opened(st, st._replace(subrank=p["subrank"]), include_events),
                           caps=caps(st._replace(subrank=p["subrank"])))
    for day in range(st.server_day + 1, 500):
        names = opened(st, st._replace(server_day=day), include_events)
        eras = [ERA_EN[r] for r, s in D.era_start.items() if s == day]
        if eras:
            names.append(f"{eras[0]} era (rank may be promoted to it)")
        if names:
            out["day"] = dict(day=day, opens=names)
            break
    base = st.cleared_regions or frozenset()
    wanted = set()

    def collect(c, depth=0):
        if "Ids" in c:
            for i in c["Ids"]:
                collect(D.cond.get(i, {}), depth + 1)
        elif "Region" in c and "MapClassId" in c:
            wanted.add((c["MapClassId"], c["Region"]))
        elif "MapClassId" in c:
            wanted.add((c["MapClassId"], 0))
        elif c.get("ClassId") in D.furn and depth < 8:
            collect(D.furn[c["ClassId"]][1], depth + 1)

    for g in gates():
        for c in g.conds:
            collect(c)
    out["regions"], out["maps"] = [], []
    entered = {m for m, _ in base} | {10}
    for m in sorted({k[0] for k in wanted} - entered):
        names = opened(st._replace(cleared_regions=base), st._replace(cleared_regions=base | {(m, -1)}), include_events)
        if names:
            out["maps"].append((D.map_name(m), m, names))
    for key in sorted(wanted - set(base)):
        # region -1 stands for "map entered, nothing cleared", so map-entry unlocks are not repeated per region
        start = st._replace(cleared_regions=base | {(key[0], -1)})
        names = opened(start, st._replace(cleared_regions=start.cleared_regions | {key}), include_events)
        if names:
            out["regions"].append((D.region_name(*key), key, names))
    return out


# ---------------------------------------------------------------- timeline
def requirement(conds, depth=0):
    """Flatten ANDed conditions -> (level, server day, rank index, other requirements). Or -> easiest branch."""
    D = db()
    level, day, sub, other = 0, 0, 0, []
    for c in conds:
        keys = set(c) - {"Jumpable"}
        if not keys:
            continue
        if keys == {"Ids"}:
            owner = next((k for k, v in D.cond.items() if v is c), None)
            parts = [requirement([D.cond.get(i, {})], depth + 1) for i in c["Ids"]]
            if D.comp.get(owner) == "Or":
                parts = [min(parts, key=lambda p: (len(p[3]), p[1], p[2], p[0]))]
            for l, d, s, o in parts:
                level, day, sub, other = max(level, l), max(day, d), max(sub, s), other + o
        elif c.get("ClassId") in D.furn and depth < 8:
            l, d, s, o = requirement([D.furn[c["ClassId"]][1]], depth + 1)
            level, day, sub, other = max(level, l), max(day, d), max(sub, s), other + o
        elif keys == {"Furniture"}:
            fc = next(v[1] for v in D.furn.values() if v[0] == c["Furniture"])
            l, d, s, o = requirement([fc], depth + 1)
            level, day, sub, other = max(level, l), max(day, d), max(sub, s), other + o
        elif keys == {"Rank", "Op"} and isinstance(c["Rank"], str):
            sub = max(sub, 2 + 3 * (RANKS.index(c["Rank"]) - 2))
        elif keys == {"Level", "Op"}:
            level = max(level, c["Level"])
        elif keys == {"SubRank", "Op"}:
            sub = max(sub, SUBRANKS.index(c["SubRank"]))
        elif keys == {"Rank", "Op"} and isinstance(c["Rank"], int):
            sub = max(sub, 1 if c["Rank"] <= 1 else 2 + 3 * (c["Rank"] - 2))
        else:
            # evaluate at an impossible-low state to get the wording and the day
            v, need = evaluate(c, State(0, "Norank", 1, frozenset()), depth)
            for n in need:
                m = re.match(r"server day (\d+)", n)
                if m:
                    day = max(day, int(m.group(1)))
                else:
                    other.append(n)
    return level, day, sub, list(dict.fromkeys(other))


def timeline():
    D = db()
    by_level, by_day, by_other = {}, {}, {}
    for g in gates():
        if g.cat == HIDDEN or g.name.startswith(("Open chest", "Inlay gem", "Split equip")):
            continue
        level, day, sub, other = requirement(g.conds)
        if sub >= 2:
            level = max(level, D.sub[SUBRANKS[sub - 1]][0])
        extra = ([f"rank {rank_name(SUBRANKS[sub])}"] if sub >= 2 else []) + other
        name = g.name + (f" [{'; '.join(extra)}]" if extra else "")
        if day > 1:
            by_day.setdefault(day, []).append(name + (f" [level {level}]" if level else ""))
        elif level:
            by_level.setdefault(level, []).append(name)
        else:
            by_other.setdefault("; ".join(extra) or "from the start", []).append(g.name)

    def collapse(names):
        # group "Daily: x" style families onto one line each
        fam, out = {}, []
        for n in names:
            m = re.match(r"(Daily|Weekly|Item merge|Quick mop up|Daily dungeon)(?::| #).*", n)
            if m:
                fam.setdefault(m.group(1), []).append(n)
            else:
                out.append(n)
        for k, v in fam.items():
            out.append(v[0] if len(v) == 1 else f"{k} x{len(v)}")
        return ", ".join(dict.fromkeys(out))

    lines = ["## By player level", "", "| Level | Opens ([ ] = also needs) |", "|---|---|"]
    lines += [f"| {l} | {collapse(by_level[l])} |" for l in sorted(by_level)]
    lines += ["", "## By server day", "", "| Day | Opens |", "|---|---|"]
    for r, s in D.era_start.items():
        if s > 1:
            by_day.setdefault(s, []).insert(0, f"**{ERA_EN[r]} era**")
    lines += [f"| {d} | {collapse(by_day[d])} |" for d in sorted(by_day)]
    lines += ["", "## Gated by map progress, story or items only (no level or day)", "", "| Needs | Opens |", "|---|---|"]
    lines += [f"| {k} | {collapse(v)} |" for k, v in by_other.items()]
    return "\n".join(lines)


# ---------------------------------------------------------------- CLI
def parse_cleared(text):
    """'10:*,11:0-20,12:3' -> set of (map, region)."""
    out = set()
    for part in filter(None, (p.strip() for p in text.split(","))):
        m, r = part.split(":")
        m = int(m)
        if r == "*":
            out |= {k for k in region_rows() if k[0] == m}
        else:
            a, _, b = r.partition("-")
            out |= {(m, i) for i in range(int(a), int(b or a) + 1)}
    return out


def short_list(names, limit=12):
    fam = {}
    for n in names:
        head = re.split(r": | #", n)[0]
        fam.setdefault(head, []).append(n)
    out = []
    for head, v in fam.items():
        if len(v) > 3 and head not in ("Daily", "Weekly"):
            out.append(f"{head} (x{len(v)})")
        else:
            out += v
    return ", ".join(out[:limit]) + (f", +{len(out) - limit} more" if len(out) > limit else "")


def main():
    ap = argparse.ArgumentParser(description="What is open at a level / rank / server day, and what comes next.")
    ap.add_argument("--level", type=int)
    ap.add_argument("--rank", default="Norank")
    ap.add_argument("--day", type=int, default=1)
    ap.add_argument("--cleared", help="e.g. 10:*,11:0-20 (omit = regions not tracked)")
    ap.add_argument("--all", action="store_true", help="include event / paid features and locked gates")
    ap.add_argument("--timeline", action="store_true")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    if a.timeline:
        print(timeline())
        return
    if a.level is None:
        ap.error("--level is required")
    cleared = None if a.cleared is None else parse_cleared(a.cleared)
    r = unlocked(a.level, a.rank, a.day, cleared, a.all)
    st = r["state"]
    print(f"Level {st.level}, {rank_name(st.subrank)}, server day {st.server_day}, "
          f"regions {'not tracked' if cleared is None else len(cleared)}")
    c = r["caps"]
    if st.level > c["player_level"]:
        print(f"WARNING: level {st.level} is above this rank's cap {c['player_level']}")
    print("Caps: " + ", ".join(f"{k.replace('_', ' ')} {v}" for k, v in c.items()))
    print("\nOPEN")
    for cat, rows in r["open"].items():
        print(f"  {cat}: {short_list([n for n, _, _ in rows], 40)}")
    print("\nDEPENDS on things the state does not hold")
    for cat, rows in r["depends"].items():
        by = {}
        for name, need, _ in rows:
            by.setdefault("; ".join(need), []).append(name)
        print(f"  {cat}:")
        for need, names in by.items():
            print(f"    {short_list(names, 6)} <- {need}")
    if a.all:
        print("\nLOCKED")
        for cat, rows in r["locked"].items():
            for name, need, _ in rows:
                print(f"  {name} <- {'; '.join(need)}")
    print("\nMAPS (main regions within level/server limits; walking also needs the region chain)")
    print("  " + ", ".join(f"{n} {ok}/{tot}" + ("" if ok else f" (from level {first})") for n, ok, tot, first in r["maps"]))
    for name, v, need in r["frontier"]:
        print(f"  next to cleared: {name}: {'open' if v is True else 'needs ' + '; '.join(need)}")
    n = next_unlocks(st, a.all)
    print("\nNEXT (each change on its own)")
    if "level" in n:
        x = n["level"]
        print(f"  level {x['level']}{' (needs promotion first)' if x['over_cap'] else ''}: {short_list(x['opens'])}")
    if "rank" in n:
        x = n["rank"]
        cost = ", ".join(f"{v:,} {k}" for k, v in x["cost"].items())
        print(f"  promote to {x['name']} at level {x['needs_level']}, server day {x['first_server_day']}+, cost {cost}")
        print(f"    opens: {short_list(x['opens'], 20) or 'nothing new among the gates'}")
        print(f"    caps: " + ", ".join(f"{k.replace('_', ' ')} {v}" for k, v in x["caps"].items() if k != "server_era"))
    if "day" in n:
        print(f"  server day {n['day']['day']}: {short_list(n['day']['opens'])}")
    if n["maps"]:
        print("  entering a new map opens:")
        for name, _, names in n["maps"]:
            print(f"    {name}: {short_list(names, 6)}")
    if n["regions"]:
        print("  region clears that open something:")
        for name, _, names in n["regions"]:
            print(f"    {name}: {short_list(names, 6)}")


if __name__ == "__main__":
    main()
