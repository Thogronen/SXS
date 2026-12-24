"""Curated nodes and edges for the resource-flow web (notes\\flow_web.html).
Edge = (from, to, label, per_day or None, tag, note). Tag: T table-verified, M user-measured, A assumed/unverified.
per_day is a number in units of the 'from' resource moving per day (None = unknown or per-event).
Run scripts\\flow_web_build.py to rebuild the page; it adds ledger counts from data\\sxs.db.
"""

# kind: res (item/currency), sys (game system). ids = item ids used for ledger counts.
NODES = [
 # resources
 ("stamina", "Stamina", "res", [57]),
 ("rolla", "Rolla", "res", [1]),
 ("dawnium", "Dawnium", "res", [2]),
 ("stellatie", "Stellatie", "res", [110]),
 ("rawore", "Raw Ore", "res", [41300]),
 ("refined", "Refined Ore", "res", [41301]),
 ("be", "Battle Essence", "res", [42200]),
 ("sand", "Chrono Sand", "res", [41400]),
 ("rsand", "Rare Chrono Sand", "res", [41401]),
 ("flowers", "Rank flowers (Bellflower to Misty Dream)", "res", [40500, 40501, 40502, 40503]),
 ("rankitems", "Rank items (monster drops)", "res", [43003, 43012, 43027, 43072]),
 ("tools", "Mop-up tools (Iron Hammer, Gold Pickaxe, Worn Knuckles, Sand Shovel)", "res", [100, 101, 102, 103]),
 ("stonewood", "Stone and Wood", "res", [42000, 42001]),
 ("exp", "EXP", "res", [50]),
 ("luminium", "Luminium", "res", [15]),
 ("tc", "Temporal Crystal", "res", [120]),
 ("shards", "Treasure shards", "res", [63010, 63011, 63021, 63110, 63111, 63119, 63218, 63219, 63410]),
 ("treasures", "Treasures (relic items)", "res", [61010, 61011, 61021, 61110, 61111, 61119, 61218, 61311, 61411, 61418]),
 ("badges", "Class badges", "res", list(range(350, 380))),
 ("arenatoken", "Arena Token", "res", [7]),
 ("guildtoken", "Guild Token", "res", [5]),
 ("affection", "Affection Token", "res", [3]),
 ("contrib", "Contribution Point", "res", [52]),
 ("covenite", "Covenite", "res", [118]),
 # systems
 ("regen", "Stamina regen (5 per hour)", "sys", []),
 ("kills", "Monster kills (map)", "sys", []),
 ("taps", "Map taps (gold, iron, sand ore)", "sys", []),
 ("grandmine", "Grand Mine events", "sys", []),
 ("maps", "Map regions and free objects", "sys", []),
 ("realms", "Material Realms", "sys", []),
 ("vault", "Vault shop (daily)", "sys", []),
 ("shops", "General, kingdom and quick-buy shops", "sys", []),
 ("dailytasks", "Daily and weekly tasks", "sys", []),
 ("onetime", "One-time quests, achievements, seven-day tasks", "sys", []),
 ("battlepass", "Battle pass and events", "sys", []),
 ("cashshop", "Paid gifts and Monthly Pass", "sys", []),
 ("arena", "Arena", "sys", []),
 ("arenashop", "Arena shop", "sys", []),
 ("guild", "Guild (donation, farm)", "sys", []),
 ("guildshop", "Guild shop", "sys", []),
 ("rank", "Rank promotion", "sys", []),
 ("level", "Player level", "sys", []),
 ("bed", "Bed and idle cart", "sys", []),
 ("gear", "Gear upgrades", "sys", []),
 ("relics", "Relics (treasures)", "sys", []),
 ("skills", "Skills (slots, ranks)", "sys", []),
 ("prayer", "Goddess prayer (skill gacha)", "sys", []),
 ("companions", "Companions (partners)", "sys", []),
 ("pets", "Pets (Fantomon)", "sys", []),
 ("power", "Power and fights", "sys", []),
 ("dungeon", "Daily dungeon (gear dungeon)", "sys", []),
 ("commissions", "Commissions (arrest monsters)", "sys", []),
 ("adventures", "Partner adventures (NPC travel)", "sys", []),
 ("auction", "Auction Hall and Trading Post", "sys", []),
 ("autoplayer", "Autoplayer", "sys", []),
 ("fantasia", "Fantasia Ascent", "sys", []),
 ("granhunt", "Gran's Treasure Hunt", "sys", []),
 ("gems", "Gems", "res", []),
 ("mapnodes", "Daily-limit map nodes (ore and gems)", "sys", []),
]

E = []
def e(a, b, label, per_day, tag, note=""):
    E.append((a, b, label, per_day, tag, note))

# ---- stamina
e("regen", "stamina", "5 per hour, cap 300 held (hold limit 1,200)", 120, "T", "TbItemInfo 57 Effects; notes\\stamina_budget.md")
e("vault", "stamina", "free daily stamina in the Vault", 30, "M", "user-measured free 30; price-off list [0]")
e("dailytasks", "stamina", "dailies 7005 and 7012 give 20 each", 40, "T", "needs map gates")
e("bed", "stamina", "free 2-hour speed-up", 10, "A", "reading of TbFastHangUpInfo, unconfirmed")
e("battlepass", "stamina", "wheel, bingo and pay gifts (amounts per event)", None, "T", "TbWheelRewardInfo 32 rows, TbBingoActivityGridInfo 30")
e("stamina", "kills", "5 stamina per kill", None, "T", "TbEntityExtendParameterInfo 5011")
e("stamina", "taps", "5 stamina per tap (gold, iron, sand)", None, "T", "entities 8011, 8021, 8026")
e("stamina", "grandmine", "each stamina rolls a Grand Mine event: 1 percent, guaranteed within 75", None, "T", "TbMapConsumingEventInfo 101-103")
e("stamina", "exp", "kills give NO EXP; gathering plants give some (amount server-side)", None, "M", "user: stamina kills give no EXP; N002 plants have EXP rule")

# ---- kills / taps
e("kills", "be", "150 x rank multiplier per kill (502 at Elite I)", 5522, "M", "table 150 x 3.35 = 502 and user kills 502/504; per day assumes 11 kills")
e("kills", "rankitems", "0.301 chance per kill of the tier item (rule 911 etc.)", 3.3, "T", "chance reading from code; per day = 11 kills")
e("taps", "rolla", "gold tap: 4,050 Rolla (810 per stamina)", None, "M", "formula 12 x 100 x 3.35 = 4,020")
e("taps", "rawore", "iron tap: 407 Raw Ore (81 per stamina)", None, "M", "formula 402")
e("taps", "sand", "sand tap: 337 Chrono Sand", None, "M", "formula 335")
e("grandmine", "rolla", "big gold tap about 2x a small tap, no stamina; 600 s, shared 1-3 times", None, "A", "payouts server-side; C reading of code")
e("grandmine", "rawore", "big iron tap about 2x a small tap", None, "A", "same")
e("grandmine", "sand", "big sand tap about 2x a small tap", None, "A", "same")
e("maps", "flowers", "rank flowers are free taps (no stamina)", None, "T", "TapRank entities 8031-8062; Copper Rose from free taps")
e("maps", "exp", "interacting with objects in areas not yet cleared gives EXP; size is in the data, not yet read", None, "A", "user-stated; N002 EXP rule CountList 0; Explore-spawned ones give 0")
e("maps", "rolla", "one-time placements: about 160,000 Rolla over Originisle and Verdantglade", None, "A", "PL002 entity_rewards sum")
e("maps", "treasures", "chests and bosses (only partly traced)", None, "A", "5 of 17 treasures appear in TbChestInfo rewards")
e("maps", "kills", "regions hold the monsters; higher regions drop higher rank items", None, "T", "TbItemEntityLocationInfo")
e("maps", "taps", "regions hold the ore", None, "T", "")
e("rank", "kills", "yield multiplier 1.0 to 120 by rank (Elite I 3.35)", None, "T", "TbLevelNumber row 6")
e("rank", "taps", "same multiplier on tap payouts", None, "M", "formula matches measured taps")
e("rank", "realms", "same multiplier on realm hits", None, "M", "428 = 127.8 x 3.35")

# ---- tools / realms
e("dailytasks", "tools", "5 Iron Hammer, 5 Gold Pickaxe, 5 Worn Knuckles, 10 Sand Shovel", 25, "T", "7001, 7003, 7005, 7012")
e("dawnium", "vault", "tools 5 for 100 Dawnium (20 each), 2 of 4 kinds a day", None, "T", "TbShopGoodsGroupInfo")
e("vault", "tools", "bought tools (price-off 0.4-0.6 on some)", None, "T", "")
e("tools", "realms", "1 tool per hit, no stamina", None, "T", "")
e("realms", "rawore", "Iron Hammer hit: 428 Raw Ore", None, "M", "")
e("realms", "rolla", "Gold Pickaxe hit: 2,948 Rolla", None, "M", "")
e("realms", "sand", "Sand Shovel hit: 211 Chrono Sand", None, "M", "")
e("realms", "be", "Worn Knuckles hit: 368 Battle Essence", None, "M", "")
e("realms", "refined", "realm payouts include Refined Ore (5 to 75 per row)", None, "T", "TbMopUpMaterialInfo 2 rows; user also says realms give it")
e("gear", "refined", "melting down (decomposing) gear returns Refined Ore", None, "A", "user-stated; decompose table not located; unlocks level 12")

# ---- Dawnium, Stellatie
e("dailytasks", "dawnium", "11 dailies, one claim each (7000-7012)", 170, "T", "level and map gated ones need level 20-40")
e("dailytasks", "dawnium", "5 weeklies, 190 a week", 27, "T", "8000-8005")
e("dailytasks", "stellatie", "7000 gives 1, 7004 gives 2", 3, "T", "")
e("dailytasks", "rolla", "7000 gives 2,000 Rolla", 2000, "T", "")
e("onetime", "dawnium", "main quests about 21,300; seven-day about 8,890; puzzles about 510 (once)", None, "T", "TbTaskInfo")
e("onetime", "refined", "achievements (1,335 reward rows) and seven-day tasks", None, "T", "TbAchievementRawInfo")
e("onetime", "stellatie", "main quest and seven-day rewards", None, "T", "")
e("battlepass", "dawnium", "battle pass levels (3,204 reward rows over seasons)", None, "T", "events pay little Dawnium")
e("battlepass", "refined", "battle pass levels", None, "T", "")
e("battlepass", "tc", "battle pass and event shops", None, "T", "")
e("cashshop", "dawnium", "Monthly Pass: 200 a day for 30 days, +5 percent EXP and cart", 200, "M", "while the pass runs; facts F023")
e("cashshop", "luminium", "paid gifts and top-ups; Monthly Pass 300 per purchase, 7-Day Prayer 680", None, "T", "TbPeriodicCardPayInfo and pay gift tables")
e("cashshop", "stellatie", "7-Day Prayer Pass: 10 a day for 7 days", 10, "T", "while the pass runs")
e("luminium", "dawnium", "exchange 1 for 1 when you are short of Dawnium", None, "T", "client text")
e("luminium", "auction", "auction bids and some Trading Post buys are paid in Luminium", None, "T", "AuctionSetting BuyerMoney; the seller receives Dawnium")
e("contrib", "guild", "counts as guild activity, lasts 7 days; Guild Clash sign-up asks for 300", None, "A", "TbGameSettings LegionActivityItemId; reading of the settings")
e("arena", "dawnium", "daily award by rank: 40 to 300 (plane count raises it)", None, "T", "TbArenaDailyAwardInfo; unlocks level 40")
e("arena", "arenatoken", "100 per win, 50 per loss, cap 500 a day", None, "T", "")
e("arenatoken", "arenashop", "tokens are spent only in the Arena shop", None, "T", "")
e("arenashop", "stellatie", "1,000 tokens each, 3 a week", None, "T", "")
e("dawnium", "guild", "donations #2-#5 cost 20/50/100/200", None, "T", "")
e("guild", "guildtoken", "each donation 300 Guild Token", None, "T", "")
e("guild", "contrib", "10 Contribution Point per donation", None, "T", "")
e("guildtoken", "guildshop", "tokens are spent only in the Guild shop", None, "T", "")
e("guildshop", "stellatie", "500 tokens each, 3 a week (6 if both goods live)", None, "A", "WU001")
e("dawnium", "stellatie", "100 Dawnium each (Vault half price on its day; quick-buy 100)", None, "T", "TbShopGoodsInfo 21601")
e("rolla", "shops", "General shop: Stellatie 20,750 Rolla at Elite I (207.5 per Dawnium)", None, "T", "S003")
e("shops", "stellatie", "Stellatie, badges, trinkets for Rolla", None, "T", "")
e("dawnium", "tc", "400 Dawnium in the shop", None, "T", "")
e("dawnium", "battlepass", "extra battle-pass level 100 Dawnium", None, "T", "")
e("dawnium", "shops", "414 shop offers cost Dawnium (relics 300-2,400, Fantomon 4,200-14,400)", None, "T", "TbShopGoodsInfo")
e("shops", "relics", "relic items bought for Dawnium", None, "T", "")
e("shops", "treasures", "treasures or shards bought in shops", None, "A", "user: treasures come from spending or buying")
e("battlepass", "treasures", "treasures or shards from events", None, "A", "user: events give treasures")
e("shops", "pets", "Fantomon eggs for Dawnium", None, "T", "")
e("shops", "refined", "kingdom shop: Refined Ore x100 once at 100 coins", None, "T", "S027")

# ---- rank
e("rolla", "rank", "20,000 Rolla into Elite I up to 2,400,000 at Ethereal", None, "T", "TbPlayerSubRankInfo")
e("flowers", "rank", "20-50 flowers per promotion", None, "T", "")
e("rankitems", "rank", "5 tier items per promotion (Depleted Core for Elite II)", None, "T", "")
e("rank", "level", "level cap raised per rank (Elite I = 50)", None, "T", "TbSystemLevelLimitInfo")
e("rank", "gear", "gear level cap 40 / 70 / 100 by rank", None, "T", "")
e("rank", "relics", "relic level cap 1 to 25 by rank", None, "T", "")
e("rank", "pets", "pet level cap by rank", None, "T", "")

# ---- gear, relics, skills
e("rawore", "gear", "level 41 piece: 2,180 Raw Ore", None, "T", "per piece-level; stamina_budget step 5")
e("rolla", "gear", "twice the Raw Ore in Rolla (4,360 at level 41)", None, "T", "")
e("refined", "gear", "step upgrades +5 to +40: 10 to 330 per piece", None, "T", "PL003: the gear bottleneck")
e("dungeon", "rawore", "dungeon room rewards (1,340 rows)", None, "T", "TbDailyDungeonRoomInfo")
e("dungeon", "gear", "S-grade gear rule; gear drops from rooms", None, "A", "entry cost and limits not traced")
e("bed", "gear", "idle cart drops equipment sets (Common to Legendary)", None, "T", "TbHangUpRewardInfo rule 11100, 2 per hour")
e("sand", "rsand", "5 Chrono Sand merge into 1 Rare Chrono Sand", None, "T", "TbItemMergeInfo")
e("sand", "relics", "relic levels: 4,500 sand at level 5", None, "T", "TbTreasureLevelInfo")
e("rsand", "relics", "750 Rare Chrono Sand per level 5; blessing steps cost 15 rows", None, "T", "TbTreasureBlessInfo")
e("rolla", "relics", "14,850 Rolla per relic at level 5", None, "T", "")
e("treasures", "relics", "unlocked by their shard item", None, "T", "TbTreasureInfo.TreasurePieceId")
e("shards", "treasures", "shards unlock treasures", None, "T", "")
e("be", "skills", "skill slot levels 1,285 to 1,825 each; 8 slots 41 to 50 = 114,120", None, "T", "TbSkillSlotUpgradeMaterialInfo")
e("level", "skills", "slot level cap equals player level at low ranks", None, "T", "")
e("stellatie", "prayer", "1 Stellatie per prayer pull", None, "T", "TbGachaInfo")
e("prayer", "badges", "about 1.78 badges per Stellatie (class badges have no table source)", None, "A", "F159")
e("badges", "skills", "badges spent per skill rank (refunded on reset)", None, "T", "TbSkillRankInfo.Badge")
e("prayer", "skills", "skill pieces and shards for ranks", None, "T", "")
e("skills", "power", "skills", None, "T", "")
e("gear", "power", "gear", None, "T", "rating.py")
e("relics", "power", "relics", None, "T", "")
e("companions", "power", "partner stats", None, "T", "")
e("pets", "power", "pet stats", None, "T", "")
e("level", "power", "player level", None, "T", "")
e("power", "maps", "fight strength gates new regions and statues", None, "A", "fight model uncalibrated")
e("level", "maps", "level gates regions and dailies", None, "T", "TbFunctionLimitInfo")

# ---- bed / exp / level
e("bed", "exp", "idle EXP per hour (statues raise it); Monthly Pass +5 percent", None, "A", "xp_model.py; EXP per hour not measured")
e("bed", "stonewood", "idle cart yields Wood (rule 11003)", None, "T", "TbHangUpRewardInfo")
e("stonewood", "bed", "Stone and Wood buy idle cart upgrades (3,024 rows)", None, "T", "TbHangUpUpgradeMaterialInfo")
e("rolla", "bed", "idle cart upgrades also cost Rolla", None, "T", "")
e("exp", "level", "EXP fills the level bar", None, "T", "")
e("maps", "bed", "statues add idle EXP", None, "A", "overview.md")
e("tc", "bed", "Temporal Crystal appears in the fast idle table (speed-up)", None, "A", "TbFastHangUpInfo 'other'; effect unverified")

# ---- companions, pets, commissions, adventures
e("commissions", "rolla", "100 to 500 Rolla per commission (148 rows); 4 a day, more bought in the daily shop", 4, "M", "user: 4 a day; extra commission tabs sold in the daily shop; per_day is commissions, not Rolla")
e("commissions", "affection", "10 to 30 Affection Token", None, "T", "")
e("affection", "companions", "Affection Token spent in gacha and chest (2 cost rows)", None, "A", "tie to affinity levels not traced")
e("adventures", "stellatie", "1 to 2 Stellatie per trip row (864 rows)", None, "T", "TbNpcAdventureTravelInfo; trip length and count unknown")
e("adventures", "covenite", "1 to 2 Covenite per trip row", None, "T", "")
e("companions", "adventures", "partners are sent on trips", None, "A", "gift/affinity gate")
e("covenite", "shops", "Covenite is bought in shops at discount", None, "A", "no standalone sink table found")
e("shops", "companions", "gifts and trinkets raise affinity", None, "A", "TbNpcGiftInfo 116 rows")
e("dawnium", "companions", "Bond Trinket 160 Dawnium", None, "T", "")

# ---- not-connected systems (edges only where the tables give one)
e("dawnium", "auction", "buy ingredients, gear shards and gems", None, "T", "TbTradingPostItemInfo BuyMoneyId")
e("auction", "gear", "buy gear pieces (auction) and gear shards (Trading Post)", None, "T", "TbAuctionGoodsInfo, TbTradingPostItemInfo")
e("gear", "auction", "spare gear and gear shards are what you list", None, "T", "")
e("dungeon", "auction", "dungeon gear and shards you do not need can be sold", None, "A", "which drops are tradeable is not traced")
e("auction", "gems", "T1 to T6 gems are bought here for Dawnium", None, "T", "48 gem rows")
e("gems", "auction", "T1 to T6 gems can be sold for Dawnium", None, "T", "less tax")
e("gems", "gear", "socketed into gear (25 sockets, 5 per slot); higher tiers come from merging", None, "T", "TbEquipInlaySiteInfo, TbGemMergeInfo")
e("battlepass", "gems", "random gem boxes (Joint Strike T1, Domain Team Challenge T2), events, step awards", None, "T", "facts GSUP005")
e("cashshop", "gems", "paid gifts include higher-tier gems", None, "T", "facts GSUP008")
e("battlepass", "shards", "Demon King ranking and shard chests (1 of the 9 shards checked)", None, "T", "item 63410; the other 8 have no table source")
e("autoplayer", "stamina", "autoplayer spends stamina on kills and taps (rules unknown)", None, "A", "no table")
e("fantasia", "dawnium", "free income from exploring unknown", None, "A", "to-do")
e("granhunt", "tc", "rotating rewards not yet read", None, "A", "request 4")

# ---- added 2026-12-23 (game data 173): sources the first web missed
e("maps", "mapnodes", "some nodes have a daily limit and need no stamina", None, "T", "TbMapEntityGroupInfo")
e("mapnodes", "refined", "Refined Ore node, 4 a day, about 120 each: NOT SEEN in game yet", None, "A", "entity 8024; facts PL039")
e("mapnodes", "gems", "5 T1 gems a day from Loong Haven on", 5, "A", "entity 8006; table only")
e("dungeon", "refined", "first time you rate D, C, A on each dungeon and difficulty: 15, 20, 25 (achievements)", None, "T", "DailyDungeonPersonalGrade")
e("dungeon", "rolla", "the same rating achievements pay Rolla", None, "T", "DailyDungeonPersonalGrade")
e("sand", "refined", "milestones for spending Chrono Sand on relics pay Refined Ore", None, "T", "TreasureTimeSandCostItem")
e("power", "dawnium", "30 Dawnium at each Power milestone", None, "T", "MaxCombatRating; in the planner")
e("maps", "dawnium", "server-record achievements for map progress", None, "T", "AllMapGroupProgressTop")
e("companions", "tools", "friendship levels pay mop-up tools (not in the planner)", None, "T", "NpcFriendshipLevel")
e("adventures", "dawnium", "first to clear adventure nodes", None, "T", "NpcAdventureNodeTop")
e("auction", "dawnium", "sell gear shards, dishes, ingredients and gift boxes (less tax)", None, "T", "facts AH002-AH005; demand unknown")

