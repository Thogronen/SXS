"""Writes notes\\materials_income.md: every progression material, what it is spent on, every table source, and
whether the year planner counts that source.

  python scripts\\materials_map.py

Spent-on and counted-or-not are written by hand below; the sources come from item_flows in data\\sxs.db."""
import json, os, re, sqlite3

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
db = sqlite3.connect(os.path.join(ROOT, "data", "sxs.db"))

MATERIALS = [  # (group, spent on, item ids)
    ("Money and energy", "Rolla: gear, relic and home building levels, shop refreshes", [1]),
    ("Money and energy", "Dawnium: shops, relic pulls, guild donations, tool rental, quick buy", [2]),
    ("Money and energy", "Stamina: map actions and Material Realms", [57]),
    ("Money and energy", "Material Realm tools: one use each in its realm", [100, 101, 102, 103]),
    ("Money and energy", "Guild Token: the guild shop", [5]),
    ("Gear", "gear levels", [41300, 41301]),
    ("Gear", "gear purify and inherit", [41302]),
    ("Skills and slots", "skill slot levels and season skill levels", [42200]),
    ("Relics", "relic levels", [41400, 41401, 41402]),
    ("Relics", "relic stars", [730, 731, 732, 733]),
    ("Class", "class levels", [350]),
    ("Pulls", "Stellatie: Skill Chest pulls", [110]),
    ("Pulls", "Affection Token: Affection Chest pulls", [3]),
    ("Pulls", "Covenite: Premium Skill Chest pulls", [118]),
    ("Pulls", "Bond Trinket: Fantomon Chest pulls", [107]),
    ("Fantomon", "Fantomon levels", [1500]),
    ("Fantomon", "Fantomon ability trees (4 basic merge into 1 middle, 4 middle into 1 high)",
     [1530, 1531, 1532, 1540, 1541, 1542, 1550, 1551, 1552]),
    ("Fantomon", "planted on a guild plot: the harvest is treats and tree material",
     [410, 411, 412, 420, 421, 422, 430, 431, 432]),
    ("Home", "home building levels", [42000, 42001]),
]

YES, PART, NO, PAID = "counted", "partly", "NOT counted", "paid with money"
SOURCES = {  # table -> (name, planner status)
    "TbStageInfo": ("stage first clears (Demon Battlefield floors among them)", PART),
    "TbAchievementRawInfo": ("achievements", PART),
    "TbNpcDialogueInfo": ("Companion stories", YES),
    "TbNpcFriendshipLevelInfo": ("Companion friendship levels", YES),
    "TbNpcGiftInfo": ("Companion gifts", YES),
    "TbBattlePassLevelInfo": ("pass levels (free track only)", PART),
    "TbShopGoodsInfo": ("shops", PART),
    "TbTaskInfo": ("tasks", PART),
    "TbChestInfo": ("chests that can give it", PART),
    "TbHangUpRewardInfo": ("AFK rewards", YES),
    "TbDailyDungeonBattleInfo": ("dungeon rewards", YES),
    "TbDailyDungeonRoomInfo": ("dungeon rooms", YES),
    "TbMopUpDungeonInfo": ("Material Realm clears", YES),
    "TbMapEntityGroupInfo": ("map nodes", PART),
    "TbArenaDailyAwardInfo": ("Arena daily rewards", YES),
    "TbStepAwardInfo": ("daily event step tracks", YES),
    "TbHomeRandomRewardSlotInfo": ("home visit rewards", YES),
    "TbLegionMapHangUpInfo": ("guild work (tokens counted, bonus item drops not)", PART),
    "TbLegionMapHangUpMaterialInfo": ("guild plot harvests (plot tool bonus not counted)", PART),
    "TbLegionDonateInfo": ("guild donations", YES),
    "TbLegionFightRankScoreInfo": ("guild war", PART),
    "TbLegionFightResultAwardInfo": ("guild war result rewards", NO),
    "TbActivitySignDaysInfo": ("event sign-in days", PART),
    "TbNpcAdventureTravelInfo": ("commissions", YES),
    "TbSevenDayTaskScoreRewardInfo": ("seven-day event tracks", YES),
    "TbDailyRewardInfo": ("daily login", YES),
    "TbMopUpMaterialInfo": ("Material Realm materials", YES),
    "TbHomeVisitBlessingCardInfo": ("home visit blessing cards", PART),
    "TbNpcProfileInfo": ("Companion profiles", YES),
    "TbStagePartInfoLegionBoss": ("guild boss", NO),
    "TbArrestMonsterInfo": ("bounties", NO),
    "TbMailSendTimerInfo": ("timed mail", NO),
    "TbTeamChallengeAwardInfo": ("team challenges", NO),
    "TbDomainTeamChallengeAwardInfo": ("team challenges (domain)", NO),
    "TbDomainTeamChallengePlanesAwardInfo": ("team challenges (planes)", NO),
    "TbDestinyScoreAwardInfo": ("Destiny score ranking", NO),
    "TbDemonKingTopInfo": ("Demon King ranking", NO),
}
PAY = ("Pay", "PiggyBank", "LimitedTimeGift", "Voucher", "PeriodicCard", "AppearanceGift")
EVENT = ("Activity", "Wheel", "SpecialGacha", "Bingo", "FreeReward", "Anniversary", "Lucky", "DigSand")
# conversions, pools and the returning-player shop: not income for this account
SKIP = {"TbActivityComebackShopInfo", "TbItemInfo", "TbItemMergeInfo", "TbRandomRewardInfo", "TbRewardRuleInfo", "TbRewardConfigInfo"}


EVENTS_READ = set(re.findall(r'"(Tb[A-Za-z0-9]+)"',
                             open(os.path.join(ROOT, "sim_port", "builder", "src", "events.rs"), encoding="utf-8").read()))


def source(table):
    if table in SOURCES:
        return SOURCES[table]
    bare = table[2:].removesuffix("Info")
    if table in EVENTS_READ and not any(p in table for p in PAY):
        return "events: " + bare, PART
    if any(p in table for p in PAY):
        return bare, PAID
    if any(p in table for p in EVENT):
        return "events: " + bare, NO
    return bare, "not checked"


def name(i):
    row = db.execute("select name from items where id=?", (i,)).fetchone()
    return row[0] if row else str(i)


def shops():
    """goods row -> the shop types that sell it"""
    where = {}
    groups = {g: json.loads(x or "[]") for g, x in db.execute("select GroupId, ShopGoodsList from TbShopGoodsGroupInfo")}
    for kind, fixed, ids in db.execute("select Type, FixedGoodsList, GroupIdList from TbShopInfo"):
        rows = json.loads(fixed or "[]")
        for g in json.loads(ids or "[]"):
            rows += groups.get(g, [])
        for r in rows:
            where.setdefault(str(r), set()).add(kind)
    return where


SHOP = shops()
out = ["# Materials: where they go and where they come from", "",
       "Written by `python scripts\\materials_map.py`. Sources come from the tables (`item_flows`); the scanner can miss",
       "server-side sources, and \"spent on\" and \"counted\" are written by hand.", "",
       "Status: counted = the planner gets it; partly = some of it; NOT counted = left out; not checked = unknown.", ""]
group = None
for title, spent, ids in MATERIALS:
    if title != group:
        out += [f"## {title}", ""]
        group = title
    out += [f"### {', '.join(dict.fromkeys(name(i) for i in ids))}", f"Spent on: {spent}.", ""]
    marks = ",".join("?" * len(ids))
    found = {}
    for table, row in db.execute(f"select source_table, row_id from item_flows where item_id in ({marks}) "
                                 "and role in ('reward','drop','shop_good')", ids):
        if table not in SKIP:
            found.setdefault(table, set()).add(row)
    order = [NO, "not checked", PART, YES, PAID]
    for table in sorted(found, key=lambda t: (order.index(source(t)[1]), source(t)[0])):
        label, status = source(table)
        extra = ""
        if table == "TbShopGoodsInfo":
            kinds = sorted({k for r in found[table] for k in SHOP.get(str(r), ["?"])})
            extra = " - shop types: " + ", ".join(kinds)
        out.append(f"- {status}: {label}, {len(found[table])} entries{extra}")
    if not found:
        out.append("- no table source found")
    out.append("")
open(os.path.join(ROOT, "notes", "materials_income.md"), "w", encoding="utf-8").write("\n".join(out))
print("\n".join(out))
