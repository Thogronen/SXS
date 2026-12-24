# Is everything an item? Item categories and a sort scheme (table analysis, 2026-12-20)

Source: TbItemInfo (12,788 rows, key ClassId, 95 ItemType values), view `items`. All counts table-verified.

## 1. Answer: no, but most "things you own or earn" are
Item-id space (TbItemInfo) holds:
- Currencies and tokens (Rolla, Dawnium, Luminium, guild/arena tokens, event money)
- Gear (1,223 pieces in TbEquipInfo, each a row of TbItemInfo) and Gems (360)
- Relics: every relic (Treasure, 1,399) and its shard (TreasurePiece, 1,399) is an item, plus 333 relic sets (TreasureSuit)
- Skills: all 1,875 TbSkillInfo ids are item ids (player skills, skill shards, skill skins, and 1,379 monster skills that no player can own)
- Pets (21 pet items, 21 shard items) and companion/NPC items (gifts, unlock items, friendship items)
- Cooking (dishes, ingredients, formulas), cosmetics, home furniture and skins, chests and random-reward pools, tools (mop-up, boosters)

Not items (separate tables, no item id): monsters (471, TbMonsterInfo), companions themselves (149, TbNpcInfo; only their unlock/gift items are items), tasks (5,841), shop goods (4,993; they refer to items), maps/regions, quests, buildings, status effects, rank/level tables. Pets as characters exist in TbPetInfo (21) but each is also one item row (type Pet); the same holds for skills and relics (a thing with an item id can be stored, counted and given as reward).

So in this game "has an item id" means "can be a reward, cost, drop or stored count"; it does not mean "appears in the bag". ShowInBag is 1 for only 3,178 of 12,788 items (24.9%). Items with ShowInBag 0 live in their own screens (relics, skills, pets, cosmetics, companions) or are internal (monster skills, random-reward pools: 2,020 RandomReward rows are server pools, not things a player holds).

## 2. Counts by group (all 95 types assigned; total 12,788)
Columns: items, of which ShowInBag, TbItemInfo types in group.
| Group | Items | In bag | Types |
|---|---|---|---|
| Currencies & tokens | 82 | 56 | Money 23, ActivityMoney 28, ActivePayMoney 1, BingoActivityMoney 1, Score 14, ExploreToken 6, LegionResource 4, GoddessCard 5 |
| Gear | 1,665 | 1,665 | Sword 142, Wand 142, Helmet 141, Clothes 141, Boot 141, Shield 129, Glove 129, Book 129, Ball 129, Gem 360, CommonEquipPiece 73, StrengthenMat 8, EquipAttributeReplaceItem 1 |
| Relics (treasures) | 3,146 | 15 | Treasure 1,399, TreasurePiece 1,399, TreasureSuit 333, CommonTreasureMaterial 4, RandomTreasurePiece 4, CommonItemPiece 3, TreasureChest 2, RandomTreasureChest 2 |
| Player skills | 917 | 2 | ActiveSkill 206, ActiveSkillPiece 190, PassiveSkill 188, PassiveSkillPiece 186, SkillSkin 36, SkillLvUpMat 1, SkillPieceChest 1, EntitySkill 19, PropActiveSkill 12, PropPassiveSkill 78 |
| Monster skills (never held) | 1,379 | 0 | MonsterActiveSkill 1,125, MonsterPassiveSkill 254 |
| Pets | 60 | 39 | Pet 21, PetPiece 21, GeneralPetPiece 2, PetFood 3, PetAbilityFood 9, PromotePlant 4 |
| Companions | 230 | 126 | NpcUnlockItem 102, NpcFriendship 98, NpcGift 24, NpcTalentTreePoint 3, NpcTalentTreeExp 3 |
| Cooking | 304 | 304 | Cooking 110, CookingMaterial 98, CookingFormula 96 |
| Cosmetics and titles | 1,730 | 99 | weapon/off-hand/clothes/head/hair/face/back/face-paint appearances 1,560, their chests 69, HonorTitle 35, Badge 30, SeasonBadge 30, ChatActionBook 6 |
| Home | 100 | 0 | Furniture 13, FurnitureSkin 65, HomeThemeSkin 19, HomeEnvironmentSkin 3 |
| Chests / reward pools | 2,715 | 672 | Chest 694, RandomReward 2,020 (internal pools), WrapItem 1 |
| Materials and drops | 181 | 115 | MonsterProduct 89, Material 2, LegionHangUpMaterial 12, LegionHangUpTool 30, MopUpMaterial 20, Prop 16, DoorKey 12 |
| Boosters and consumables | 17 | 13 | FastHangUp, ResetHangUpLevel, BlessItem 2, KnotRope 2, PeriodCard 2, Privilege, ScratchCard 3, ActivityFestivalCollect 5 |
| Other (uncategorised) | 262 | 72 | Other 262 (needs a name-level pass) |
Quality across bag-visible items: Orange 714, Purple 693, Gold 546, Blue 544, Red 408, White 224, Rainbow 49.

## 3. Proposed sort scheme for an inventory / item list page
1. Default scope = bag items (ShowInBag = 1, 3,178 rows); a toggle "all game items" adds the rest. Hide monster skills and RandomReward pools always (3,399 rows, not holdable).
2. Primary grouping (tabs): Currencies, Gear, Relics, Skills, Pets, Companions, Cooking, Cosmetics, Home, Chests, Materials, Boosters, Other. Gear splits by slot (Main Weapon Sword/Wand, Off-Hand Shield/Book/Ball, Helmet, Clothes, Boot, Glove) and Gems.
3. Secondary sort inside a group: Quality descending (Rainbow, Red, Gold, Orange, Purple, Blue, White), then Rank (TbItemInfo.Rank where >= 0; rank is the gear/region tier), then id. Show the in-game names only (data\game_names.csv).
4. Usage filter chips from flags: Usable (CanUse, 1,051 bag items), Stackable (CanOverlap), Droppable, Sells for (Price), Recyclable (RecycleReward present), Time-limited (ItemTimeLimitInfo).
5. Lookup columns on each row: sources/sinks from item_flows (gives "where from / what for") and region for cooking ingredients.
Edge cases: items with CanUse 1 and ItemUseEffectType Cooking/CookingFormula are cooked or learned, not consumed; chests (type Chest) should sit next to what they award; skill and relic shards belong under their parent group, not Materials.
