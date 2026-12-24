# SxS Patch Diff: `sxs.db` → `sxs.db`

* Tables added: **23** | removed: **18** | shared: **711**

## Added Tables
* `TbActivityLinkagePuzzleTaskImageInfo` (1 rows)
* `TbCharacterCollisionCharacterInfo` (10 rows)
* `TbCharacterCollisionObstacleInfo` (5 rows)
* `TbCharacterCollisionSkillHudInfo` (10 rows)
* `TbCharacterCollisionSkillInfo` (10 rows)
* `TbCharacterCollisionSkillVfxInfo` (16 rows)
* `TbMinigameNumberLinkInfo` (6 rows)
* `TbPcPayVoucherInfo` (6 rows)
* `TbQuickBuyLimitGroupInfo` (1 rows)
* `aeonic_gacha_pools` (17 rows)
* `aeonic_gacha_strategy` (204 rows)
* `astral_pact_levels` (520 rows)
* `crucible_rotation` (87 rows)
* `event_schedule` (615 rows)
* `home_furniture` (13 rows)
* `market_catalog` (267 rows)
* `market_guide_table` (330 rows)
* `mopup_realms` (17 rows)
* `pvp_skill_tiers` (79 rows)
* `season_primostar_config` (7 rows)
* `season_ranking_awards` (28 rows)
* `season_score_grades` (126 rows)
* `summon_stats` (52 rows)

## Removed Tables
* `decoded_aeonic_gacha_pools`
* `decoded_aeonic_gacha_strategy`
* `decoded_astral_pact_levels`
* `decoded_class_region_tiers`
* `decoded_crucible_rotation`
* `decoded_event_schedule`
* `decoded_home_furniture`
* `decoded_market_catalog`
* `decoded_market_guide_table`
* `decoded_mopup_realms`
* `decoded_pet_scenarios`
* `decoded_pvp_skill_tiers`
* `decoded_season_primostar_config`
* `decoded_season_ranking_awards`
* `decoded_season_score_grades`
* `decoded_shop_by_rank`
* `decoded_shop_value`
* `decoded_summon_stats`

## Key Gameplay Table Changes
| Table | Area | Old | New | +Added | -Removed |
| :--- | :--- | :---: | :---: | :---: | :---: |
| `TbShopGoodsInfo` | Shop goods | 4993 | 5696 | **+703** | -0 |
| `TbTradingPostItemInfo` | Trading Post items | 313 | 348 | **+35** | -0 |
| `TbAuctionGoodsInfo` | Auction House goods | 720 | 854 | **+134** | -0 |
| `TbItemInfo` | Items & Relics | 12788 | 14439 | **+14439** | -12788 |
| `TbSkillInfo` | Skills | 1875 | 2055 | **+191** | -11 |
| `TbChestInfo` | Chests / draw costs | 765 | 835 | **+91** | -21 |
| `TbSevenDayTaskScoreRewardInfo` | 7-Day launch milestones | 224 | 266 | **+42** | -0 |
| `TbActivityPuzzleInfo` | Puzzle event stages | 522 | 630 | **+108** | -0 |
| `TbScratchCardActivityRewardInfo` | ScratchCard rewards | 28 | 29 | **+1** | -0 |
| `TbBingoActivityInfo` | Bingo event | 30 | 36 | **+6** | -0 |
| `TbCookingInfo` | Cooking recipes | 110 | 123 | **+13** | -0 |

## Other Tables With Row-Count Changes
| Table | Old | New | Delta |
| :--- | :---: | :---: | :---: |
| `TbPetAbilityPropInfo` | 29250 | 90450 | +61200 |
| `item_flows` | 308025 | 356849 | +48824 |
| `TbPetAbilityInfo` | 2925 | 9045 | +6120 |
| `TbPetAbilityGraphInfo` | 1296 | 3996 | +2700 |
| `TbActivityHotValueInfo` | 5793 | 8097 | +2304 |
| `TbDialogInfo` | 6816 | 8237 | +1421 |
| `TbNpcFriendshipLevelInfo` | 10100 | 11500 | +1400 |
| `TbRewardRuleInfo` | 10685 | 11718 | +1033 |
| `TbAchievementRawInfo` | 8576 | 9595 | +1019 |
| `TbTaskInfo` | 5841 | 6790 | +949 |
| `TbBattlePassLevelInfo` | 3990 | 4830 | +840 |
| `TbStageInfo` | 9266 | 10086 | +820 |
| `TbNpcDialogueInfo` | 6784 | 7548 | +764 |
| `TbConditionInfo` | 4516 | 5213 | +697 |
| `TbHangUpUpgradeMaterialInfo` | 3024 | 3654 | +630 |
| `TbFurnitureLevelRuleInfo` | 595 | 1116 | +521 |
| `TbProfessionLevelCostInfo` | 3622 | 4098 | +476 |
| `TbLegionMapBuildingLevelInfo` | 468 | 881 | +413 |
| `TbEquipAttributeBlessScaleInfo` | 1753 | 2154 | +401 |
| `TbDailyDungeonRoomInfo` | 1804 | 2173 | +369 |
| `TbEquipCabinetScoreInfo` | 1755 | 2106 | +351 |
| `TbLegionMapSkillStudyLevelInfo` | 498 | 849 | +351 |
| `TbRandomRewardInfo` | 2023 | 2343 | +320 |
| `TbEquipUpgradeBlessMatInfo` | 1800 | 2100 | +300 |
| `TbEntityProp` | 2666 | 2960 | +294 |
| `TbMapAreaInfo` | 2176 | 2421 | +245 |
| `TbTreasureInfo` | 1399 | 1644 | +245 |
| `TbMapRegionInfo` | 2039 | 2281 | +242 |
| `TbMapRegionBgmInfo` | 606 | 847 | +241 |
| `TbMonsterGroupInfo` | 2657 | 2872 | +215 |
| `TbRegionReleaseTimeInfo` | 1352 | 1552 | +200 |
| `TbEquipInfo` | 1223 | 1421 | +198 |
| `TbSystemLevelLimitInfo` | 1124 | 1317 | +193 |
| `TbBingoActivityGridInfo` | 960 | 1152 | +192 |
| `class_region_tiers` | 32 | 224 | +192 |
| `TbEquipDropBlessLevelInfo` | 840 | 1030 | +190 |
| `TbStoryOptionInfo` | 1720 | 1907 | +187 |
| `TbPlayerMapLevelInfo` | 826 | 1007 | +181 |
| `TbPetUpgradeBlessInfo` | 1020 | 1200 | +180 |
| `TbSkillSlotUpgradeBlessInfo` | 1020 | 1200 | +180 |

## Sample Row Diffs (Key Tables)
### `TbShopGoodsInfo` (Shop goods)
* `+` `(10125, '{"From":"Godtouched2_1","To":"Godtouched2_3","Jumpable":null}', 100, 42001, 15800, 1, 316000, 1, -1, 'Default', 0, 0, 'AwardListPanel', 0, None, None)`
* `+` `(10126, '{"From":"Godtouched2_1","To":"Godtouched2_3","Jumpable":null}', 100, 42001, 17000, 1, 340000, 1, -1, 'Default', 0, 0, 'AwardListPanel', 0, None, None)`
* `+` `(10127, '{"From":"Godtouched2_1","To":"Godtouched2_3","Jumpable":null}', 100, 42001, 18000, 1, 360000, 1, -1, 'Default', 0, 0, 'AwardListPanel', 0, None, None)`
* `+` `(10225, '{"From":"Godtouched2_1","To":"Godtouched2_3","Jumpable":null}', 100, 42000, 15800, 1, 316000, 1, -1, 'Default', 0, 0, 'AwardListPanel', 0, None, None)`
* `+` `(10226, '{"From":"Godtouched2_1","To":"Godtouched2_3","Jumpable":null}', 100, 42000, 17000, 1, 340000, 1, -1, 'Default', 0, 0, 'AwardListPanel', 0, None, None)`
* `+` `(10227, '{"From":"Godtouched2_1","To":"Godtouched2_3","Jumpable":null}', 100, 42000, 18000, 1, 360000, 1, -1, 'Default', 0, 0, 'AwardListPanel', 0, None, None)`
* `+` `(10339, '{"From":"Godtouched2_1","To":"Godtouched2_3","Jumpable":null}', 100, 41300, 24800, 1, 248000, 1, -1, 'Default', 0, 0, 'AwardListPanel', 0, None, None)`
* `+` `(10340, '{"From":"Godtouched2_1","To":"Godtouched2_3","Jumpable":null}', 100, 41300, 26000, 1, 260000, 1, -1, 'Default', 0, 0, 'AwardListPanel', 0, None, None)`
* `+` `(10341, '{"From":"Godtouched2_1","To":"Godtouched2_3","Jumpable":null}', 100, 41300, 27000, 1, 270000, 1, -1, 'Default', 0, 0, 'AwardListPanel', 0, None, None)`
* `+` `(10342, '{"From":"Godtouched2_1","To":"Godtouched2_3","Jumpable":null}', 100, 41300, 28200, 1, 282000, 1, -1, 'Default', 0, 0, 'AwardListPanel', 0, None, None)`
* `+` `(10343, '{"From":"Godtouched2_1","To":"Godtouched2_3","Jumpable":null}', 100, 41300, 29300, 1, 293000, 1, -1, 'Default', 0, 0, 'AwardListPanel', 0, None, None)`
* `+` `(10450, '{"From":"Godtouched2_1","To":"Godtouched2_3","Jumpable":null}', 100, 41401, 4800, 1, 288000, 1, -1, 'Default', 0, 0, 'AwardListPanel', 0, None, None)`
* … and `691` more added row(s)

### `TbTradingPostItemInfo` (Trading Post items)
* `+` `(58216, 'AppendAppearance', 15, 2, 300, 1000, 100, 10, 1, 1, 1, 10, 5, 0, 0, 1, '>=', 0, 0, 1, None, None, None, 1, 0)`
* `+` `(58217, 'AppendAppearance', 15, 2, 300, 1000, 100, 10, 1, 1, 1, 10, 5, 0, 0, 1, '>=', 0, 0, 1, None, None, None, 1, 0)`
* `+` `(58320, 'AppendAppearance', 15, 2, 300, 1000, 100, 10, 1, 1, 1, 10, 5, 0, 0, 1, '>=', 0, 0, 1, None, None, None, 1, 0)`
* `+` `(58321, 'AppendAppearance', 15, 2, 300, 1000, 100, 10, 1, 1, 1, 10, 5, 0, 0, 1, '>=', 0, 0, 1, None, None, None, 1, 0)`
* `+` `(58322, 'AppendAppearance', 15, 2, 300, 1000, 100, 10, 1, 1, 1, 10, 5, 0, 0, 1, '>=', 0, 0, 1, None, None, None, 1, 0)`
* `+` `(58323, 'AppendAppearance', 15, 2, 300, 1000, 100, 10, 1, 1, 1, 10, 5, 0, 0, 1, '>=', 0, 0, 1, None, None, None, 1, 0)`
* `+` `(58511, 'AppendAppearance', 15, 2, 300, 1000, 100, 10, 1, 1, 1, 10, 5, 0, 0, 1, '>=', 0, 0, 1, None, None, None, 1, 0)`
* `+` `(58512, 'AppendAppearance', 15, 2, 300, 1000, 100, 10, 1, 1, 1, 10, 5, 0, 0, 1, '>=', 0, 0, 1, None, None, None, 1, 0)`
* `+` `(760, 'CommonEquipPiece', 2, 2, 250, 300, 10, 10, 10, 100, 1, 100, 50, 0, 0, 1, '=', 0, 27, 0, '{"Player":5,"Behavior":10,"Fluctuation":5}', '{"Player":10,"Behavior":20,"Fluctuatio`
* `+` `(761, 'CommonEquipPiece', 2, 2, 250, 300, 10, 10, 10, 100, 1, 100, 50, 0, 0, 1, '=', 13, 41, 0, '{"Player":5,"Behavior":10,"Fluctuation":5}', '{"Player":10,"Behavior":20,"Fluctuati`
* `+` `(762, 'CommonEquipPiece', 2, 2, 250, 300, 10, 10, 10, 100, 1, 100, 50, 0, 0, 1, '=', 27, 55, 0, '{"Player":5,"Behavior":10,"Fluctuation":5}', '{"Player":10,"Behavior":20,"Fluctuati`
* `+` `(763, 'CommonEquipPiece', 2, 2, 250, 300, 10, 10, 10, 100, 1, 100, 50, 0, 0, 1, '=', 41, 69, 0, '{"Player":5,"Behavior":10,"Fluctuation":5}', '{"Player":10,"Behavior":20,"Fluctuati`
* … and `23` more added row(s)

### `TbAuctionGoodsInfo` (Auction House goods)
* `+` `(20200, 100, 'Catalog0', 74)`
* `+` `(20201, 100, 'Catalog0', 75)`
* `+` `(20202, 100, 'Catalog0', 77)`
* `+` `(20203, 100, 'Catalog0', 79)`
* `+` `(20204, 100, 'Catalog0', 81)`
* `+` `(20205, 100, 'Catalog0', 83)`
* `+` `(20206, 100, 'Catalog0', 85)`
* `+` `(20211, 100, 'Catalog0', 76)`
* `+` `(20212, 100, 'Catalog0', 78)`
* `+` `(20213, 100, 'Catalog0', 80)`
* `+` `(20214, 100, 'Catalog0', 82)`
* `+` `(20215, 100, 'Catalog0', 84)`
* … and `122` more added row(s)

### `TbItemInfo` (Items & Relics)
* `+` `(None, None, None, None, 1, '罗拉', 'ItemIcon/Money/Money_1', 0, None, 'Money', -1, 'White', 'None', '{}', 1, 0, 0, None, 0, 1, 0, 1, 0, 0, 'None', None, 0, 1, 'Norank', 'None', None`
* `+` `(None, None, None, None, 100, '铁矿锤', 'ItemIcon/Other/item_100', 0, None, 'Other', -1, 'Blue', 'None', '{"2":20}', 1, 0, 0, '[13300]', 0, 1, 1, 1, 0, 0, 'None', None, 0, 1, 'Norank'`
* `+` `(None, None, None, None, 10000, '水弹', 'ItemIcon/Skill/skill_10000', 0, None, 'ActiveSkill', 1, 'Blue', 'None', '{"2":150}', 0, 12000, 10, None, 1, 1, 0, 0, 0, 0, 'None', None, 0, 1`
* `+` `(None, None, None, None, 100000, '普通初始装备', 'ItemIcon/Box/item_50400', 0, None, 'RandomReward', -1, 'White', 'None', '{}', 1, 0, 0, None, 1, 1, 0, 0, 0, 0, 'None', None, 0, 1, 'Nora`
* `+` `(None, None, None, None, 100001, '普通初始装备', 'ItemIcon/Box/item_50400', 0, None, 'RandomReward', -1, 'White', 'None', '{}', 1, 0, 0, None, 1, 1, 0, 0, 0, 0, 'None', None, 0, 1, 'Nora`
* `+` `(None, None, None, None, 100002, '普通初始装备', 'ItemIcon/Box/item_50400', 0, None, 'RandomReward', -1, 'White', 'None', '{}', 1, 0, 0, None, 1, 1, 0, 0, 0, 0, 'None', None, 0, 1, 'Nora`
* `+` `(None, None, None, None, 100003, '普通初始装备', 'ItemIcon/Box/item_50400', 0, None, 'RandomReward', -1, 'White', 'None', '{}', 1, 0, 0, None, 1, 1, 0, 0, 0, 0, 'None', None, 0, 1, 'Nora`
* `+` `(None, None, None, None, 100004, '普通初始装备', 'ItemIcon/Box/item_50400', 0, None, 'RandomReward', -1, 'White', 'None', '{}', 1, 0, 0, None, 1, 1, 0, 0, 0, 0, 'None', None, 0, 1, 'Nora`
* `+` `(None, None, None, None, 100005, '普通初始装备', 'ItemIcon/Box/item_50400', 0, None, 'RandomReward', -1, 'White', 'None', '{}', 1, 0, 0, None, 1, 1, 0, 0, 0, 0, 'None', None, 0, 1, 'Nora`
* `+` `(None, None, None, None, 10001, '风息飞弹', 'ItemIcon/Skill/skill_10001', 0, None, 'ActiveSkill', 3, 'Purple', 'None', '{"2":450}', 0, 12001, 30, None, 1, 1, 0, 0, 0, 0, 'None', None, `
* `+` `(None, None, None, None, 10002, '星辉爆发', 'ItemIcon/Skill/skill_10002', 0, None, 'ActiveSkill', 3, 'Purple', 'None', '{"2":450}', 0, 12002, 30, None, 1, 1, 0, 0, 0, 0, 'None', None, `
* `+` `(None, None, None, None, 10003, '水龙术', 'ItemIcon/Skill/skill_10003', 0, None, 'ActiveSkill', 6, 'Orange', 'None', '{"2":1350,"4":3}', 0, 12003, 90, None, 1, 1, 0, 0, 0, 0, 'None', `
* … and `14427` more added row(s)
* `-` `(None, None, None, None, 1, '罗拉', 'ItemIcon/Money/Money_1', 0, None, 'Money', -1, 'White', 'None', '{}', 1, 0, 0, None, 0, 1, 0, 1, 0, 0, 'None', None, 0, 1, 'Norank', 'None', None`
* `-` `(None, None, None, None, 100, '铁矿锤', 'ItemIcon/Other/item_100', 0, None, 'Other', -1, 'Blue', 'None', '{"2":20}', 1, 0, 0, '[13300]', 0, 1, 1, 1, 0, 0, 'None', None, 0, 1, 'Norank'`
* `-` `(None, None, None, None, 10000, '水弹', 'ItemIcon/Skill/skill_10000', 0, None, 'ActiveSkill', 1, 'Blue', 'None', '{"2":150}', 0, 12000, 10, None, 1, 1, 0, 0, 0, 0, 'None', None, 0, 1`
* `-` `(None, None, None, None, 100000, '普通初始装备', 'ItemIcon/Box/item_50400', 0, None, 'RandomReward', -1, 'White', 'None', '{}', 1, 0, 0, None, 1, 1, 0, 0, 0, 0, 'None', None, 0, 1, 'Nora`
* `-` `(None, None, None, None, 100001, '普通初始装备', 'ItemIcon/Box/item_50400', 0, None, 'RandomReward', -1, 'White', 'None', '{}', 1, 0, 0, None, 1, 1, 0, 0, 0, 0, 'None', None, 0, 1, 'Nora`
* `-` `(None, None, None, None, 100002, '普通初始装备', 'ItemIcon/Box/item_50400', 0, None, 'RandomReward', -1, 'White', 'None', '{}', 1, 0, 0, None, 1, 1, 0, 0, 0, 0, 'None', None, 0, 1, 'Nora`
* `-` `(None, None, None, None, 100003, '普通初始装备', 'ItemIcon/Box/item_50400', 0, None, 'RandomReward', -1, 'White', 'None', '{}', 1, 0, 0, None, 1, 1, 0, 0, 0, 0, 'None', None, 0, 1, 'Nora`
* `-` `(None, None, None, None, 100004, '普通初始装备', 'ItemIcon/Box/item_50400', 0, None, 'RandomReward', -1, 'White', 'None', '{}', 1, 0, 0, None, 1, 1, 0, 0, 0, 0, 'None', None, 0, 1, 'Nora`

### `TbSkillInfo` (Skills)
* `+` `('None', 10059, 11380, '{}', '[]', '[]', 'None', 12001, '["SingleHit","AbnormalDebuff"]', '["Single","SingleHit"]', 'None', 0, 0, 2050, '{}', '[]', 0, 0, '[11380]', '[]', '["Entry"`
* `+` `('None', 10094, 12800, '{}', '[]', '[]', 'None', 12001, '["Attack"]', None, 'None', 0, 0, 2050, '{}', '[]', 0, 0, '[12800,12820]', '[]', '["Entry","Entry"]', '["{EntryId:110}","{En`
* `+` `('None', 10113, 12290, '{}', '[]', '[]', 'None', 12001, '["Mobile","SingleHit"]', '["Single","SingleHit"]', 'None', 0, 0, 2050, '{}', '[]', 0, 0, '[12290]', '[]', '[]', '[]', 'Play`
* `+` `('None', 10133, 12350, '{}', '[]', '[]', 'None', 12001, '["Attack"]', None, 'None', 0, 0, 2050, '{}', '[]', 0, 0, '[12350,12570]', '[]', '["Entry","Entry"]', '["{EntryId:110}","{En`
* `+` `('None', 10167, 13300, '{}', '[]', '[]', 'None', 12001, '["Summon"]', None, 'None', 0, 0, 2050, '{}', '[]', 0, 0, '[13300,13301,13302]', '["Speed","Attack","Defence"]', '["Entry","`
* `+` `('None', 10168, 13310, '{}', '[]', '[]', 'None', 12001, '["SingleHit","Debuff"]', '["Single","SingleHit"]', 'None', 0, 0, 2050, '{}', '[]', 0, 0, '[13310]', '[]', '["Entry","Entry"`
* `+` `('None', 10216, 14090, '{}', '[]', '[]', 'None', 12001, '["Summon"]', None, 'None', 0, 0, 2050, '{}', '[]', 0, 0, '[14090,14091,14092]', '["Speed","Defence","MaxHp"]', '["Monster",`
* `+` `('None', 10217, 14100, '{}', '[]', '[]', 'None', 12001, '["SingleHit","Debuff"]', '["Single","SingleHit"]', 'None', 0, 0, 2050, '{}', '[]', 0, 0, '[14100]', '[]', '["Entry","Entry"`
* `+` `('None', 10218, 14110, '{}', '[]', '[]', 'None', 12001, '["SingleHit"]', '["Single","SingleHit"]', 'None', 0, 0, 2050, '{}', '[]', 0, 0, '[14110]', '[]', '["Entry"]', '["{EntryId:2`
* `+` `('None', 10219, 14120, '{}', '[]', '[]', 'None', 12001, '["SingleHit"]', '["SingleHit"]', 'None', 0, 0, 2050, '{}', '[]', 0, 0, '[14120]', '[]', '["Entry"]', '["{EntryId:132}"]', '`
* `+` `('None', 10220, 14130, '{}', '[]', '[]', 'None', 12001, '["Attack","Debuff"]', None, 'None', 0, 0, 2050, '{}', '[]', 0, 0, '[14130,14136]', '[]', '["Entry","Entry","Entry"]', '["{E`
* `+` `('None', 10221, 14140, '{}', '[]', '[]', 'None', 12001, '["SingleHit","Debuff"]', '["SingleHit"]', 'None', 0, 0, 2050, '{}', '[]', 0, 0, '[14140,14145]', '[]', '["Entry","Entry","E`
* … and `179` more added row(s)
* `-` `('None', 10059, 11380, '{}', '[]', '[]', 'None', 12001, '["SingleHit","AbnormalDebuff"]', '["SingleHit"]', 'None', 0, 0, 2050, '{}', '[]', 0, 0, '[11380]', '[]', '["Entry","Entry"]`
* `-` `('None', 10094, 12800, '{}', '[]', '[]', 'None', 12001, '["Attack"]', None, 'None', 0, 0, 2050, '{}', '[]', 0, 0, '[12800,12820]', '[]', '["Entry","Entry"]', '["{EntryId:110}","{En`
* `-` `('None', 10113, 12290, '{}', '[]', '[]', 'None', 12001, '["SingleHit"]', '["Single","SingleHit"]', 'None', 0, 0, 2050, '{}', '[]', 0, 0, '[12290]', '[]', '[]', '[]', 'Player', 0, 0`
* `-` `('None', 10133, 12350, '{}', '[]', '[]', 'None', 12001, '["Attack"]', None, 'None', 0, 0, 2050, '{}', '[]', 0, 0, '[12350,12570]', '[]', '["Entry","Entry"]', '["{EntryId:110}","{En`
* `-` `('None', 10167, 13300, '{}', '[]', '[]', 'None', 12001, '["Summon"]', None, 'None', 0, 0, 2050, '{}', '[]', 0, 0, '[13300,13301,13302]', '["Speed","Attack","Defence"]', '["Entry","`
* `-` `('None', 10168, 13310, '{}', '[]', '[]', 'None', 12001, '["SingleHit"]', '["Single","SingleHit"]', 'None', 0, 0, 2050, '{}', '[]', 0, 0, '[13310]', '[]', '["Entry","Entry","Entry"]`
* `-` `('None', 14386, 56100, '{}', '[]', '[]', 'None', 12001, '["Summon"]', None, 'Summon', 0, 0, 0, '{}', '[]', 0, 0, '[56100]', '[]', '["Monster","Monster"]', '["{MonsterId:3277}","{Mo`
* `-` `('None', 14528, 57180, '{}', '[]', '[]', 'None', 12001, '["Buff"]', None, 'Buff', 0, 0, 0, '{}', '[]', 0, 0, '[57180,24419]', '[]', '[]', '[]', 'Monster', 0, 0, -1, -1, None)`

### `TbChestInfo` (Chests / draw costs)
* `+` `(58216, 0, None, None, '[]', '{"38216":1}', None, 0, None, '{"58216":1}', 0, None)`
* `+` `(58217, 0, None, None, '[]', '{"38217":1}', None, 0, None, '{"58217":1}', 0, None)`
* `+` `(58320, 0, None, None, '[]', '{"38320":1}', None, 0, None, '{"58320":1}', 0, None)`
* `+` `(58321, 0, None, None, '[]', '{"38321":1}', None, 0, None, '{"58321":1}', 0, None)`
* `+` `(58322, 0, None, None, '[]', '{"38322":1}', None, 0, None, '{"58322":1}', 0, None)`
* `+` `(58323, 0, None, None, '[]', '{"38323":1}', None, 0, None, '{"58323":1}', 0, None)`
* `+` `(58511, 0, None, None, '[]', '{"38511":1}', None, 0, None, '{"58511":1}', 0, None)`
* `+` `(58512, 0, None, None, '[]', '{"38512":1}', None, 0, None, '{"58512":1}', 0, None)`
* `+` `(6004, 0, None, None, '[20000]', '{"255":1}', None, 0, '[1,10,100]', '{"105":1}', 0, None)`
* `+` `(6413, 0, None, None, '[24040]', None, None, 0, None, '{"6413":1}', 0, None)`
* `+` `(6588, 0, None, None, '[65880]', None, None, 0, None, '{"6588":1}', 0, None)`
* `+` `(6589, 0, None, None, '[65890]', None, None, 0, None, '{"6589":1}', 0, None)`
* … and `79` more added row(s)
* `-` `(9359, 0, None, None, '[]', '{"1":0}', None, 0, None, '{"9359":1}', 0, None)`
* `-` `(9374, 0, None, None, '[]', '{"1":0}', None, 0, None, '{"9374":1}', 0, None)`
* `-` `(9389, 0, None, None, '[]', '{"1":0}', None, 0, None, '{"9389":1}', 0, None)`
* `-` `(9409, 0, None, None, '[]', '{"42001":0}', None, 0, None, '{"9409":1}', 0, None)`
* `-` `(9424, 0, None, None, '[]', '{"42001":0}', None, 0, None, '{"9424":1}', 0, None)`
* `-` `(9439, 0, None, None, '[]', '{"42001":0}', None, 0, None, '{"9439":1}', 0, None)`
* `-` `(9459, 0, None, None, '[]', '{"42000":0}', None, 0, None, '{"9459":1}', 0, None)`
* `-` `(9474, 0, None, None, '[]', '{"42000":0}', None, 0, None, '{"9474":1}', 0, None)`

### `TbSevenDayTaskScoreRewardInfo` (7-Day launch milestones)
* `+` `(701, 100, '{"Zhanshi":{"110":5},"Fashi":{"110":5}}', 0)`
* `+` `(702, 200, '{"Zhanshi":{"302":30},"Fashi":{"302":30}}', 0)`
* `+` `(703, 300, '{"Zhanshi":{"107":3},"Fashi":{"107":3}}', 0)`
* `+` `(704, 400, '{"Zhanshi":{"6588":1},"Fashi":{"6588":1}}', 0)`
* `+` `(705, 500, '{"Zhanshi":{"110":5},"Fashi":{"110":5}}', 0)`
* `+` `(706, 600, '{"Zhanshi":{"302":30},"Fashi":{"302":30}}', 0)`
* `+` `(707, 700, '{"Zhanshi":{"107":3},"Fashi":{"107":3}}', 0)`
* `+` `(708, 800, '{"Zhanshi":{"6808":1},"Fashi":{"6808":1}}', 0)`
* `+` `(709, 900, '{"Zhanshi":{"110":5},"Fashi":{"110":5}}', 0)`
* `+` `(710, 1000, '{"Zhanshi":{"302":30},"Fashi":{"302":30}}', 0)`
* `+` `(711, 1100, '{"Zhanshi":{"107":3},"Fashi":{"107":3}}', 0)`
* `+` `(712, 1200, '{"Zhanshi":{"110":8},"Fashi":{"110":8}}', 0)`
* … and `30` more added row(s)

### `TbActivityPuzzleInfo` (Puzzle event stages)
* `+` `(30, 1, 'ChainTheTablet', 41011, 0, '{"1530":5,"115":1,"2":100}')`
* `+` `(30, 10, 'ElementLink', 1120, 72, '{"1530":5,"115":1,"2":100}')`
* `+` `(30, 11, 'ElementLink', 1121, 72, '{"1540":5,"115":1,"1132":1}')`
* `+` `(30, 12, 'ElementLink', 1122, 72, '{"1550":5,"115":1,"112":1}')`
* `+` `(30, 13, 'PushBox', 41022, 96, '{"1530":5,"115":1,"2":100}')`
* `+` `(30, 14, 'PushBox', 41309, 96, '{"1540":5,"115":1,"1103":1}')`
* `+` `(30, 15, 'PushBox', 41024, 96, '{"1550":5,"115":1,"118":1}')`
* `+` `(30, 16, 'PushBox', 41311, 120, '{"1530":5,"115":1,"2":100}')`
* `+` `(30, 17, 'PushBox', 41324, 120, '{"1540":5,"115":1,"1113":1}')`
* `+` `(30, 18, 'PushBox', 41316, 120, '{"1550":5,"115":1,"118":3}')`
* `+` `(30, 2, 'ChainTheTablet', 41208, 0, '{"1540":5,"115":1,"1102":1}')`
* `+` `(30, 3, 'ChainTheTablet', 41210, 0, '{"1550":5,"115":1,"118":1}')`
* … and `96` more added row(s)

### `TbScratchCardActivityRewardInfo` (ScratchCard rewards)
* `+` `(4, 9, 425, '{"FirstPrize":{"41":900},"SecondPrize":{"41":600},"ThirdPrize":{"41":300}}', '{"FirstPrize":40,"SecondPrize":35,"ThirdPrize":25}', '{"MapClassId":25,"Jumpable":null}')`

### `TbBingoActivityInfo` (Bingo event)
* `+` `(30, 3000, 1, 811, '[11400,11401,11402,11601]', '{"59":{"112":1},"60":{"7959":1}}')`
* `+` `(31, 3000, 1, 811, '[11400,11401,11402,11601]', '{"61":{"112":1},"62":{"7958":1}}')`
* `+` `(32, 3000, 1, 811, '[11400,11401,11402,11601]', '{"63":{"112":1},"64":{"7959":1}}')`
* `+` `(33, 3000, 1, 811, '[11400,11401,11402,11601]', '{"65":{"112":1},"66":{"7958":1}}')`
* `+` `(34, 3000, 1, 811, '[11400,11401,11402,11601]', '{"67":{"112":1},"68":{"7959":1}}')`
* `+` `(35, 3000, 1, 811, '[11400,11401,11402,11601]', '{"69":{"112":1},"70":{"7958":1}}')`

### `TbCookingInfo` (Cooking recipes)
* `+` `(7508, 50, '{"8058":2,"8109":4}', 'Recovery', '{"Recovery":{"CurePercent":0.08,"CureValue":10800000}}', '{"MapClassId":25,"Jumpable":null}', 'ItemIcon/Props/Buff_Recovery', '#69E48`
* `+` `(7950, 1, '{"8120":5,"8282":5}', 'Buff', '{"Buff":{"StatusEffectId":7950}}', '{"ClassId":7450,"UseSourceOperate":"CookingFormula","Jumpable":null}', 'ItemIcon/Props/P_Defence', '#F`
* `+` `(7951, 1, '{"8055":1,"8057":1,"8282":10}', 'Buff', '{"Buff":{"StatusEffectId":7951}}', '{"ClassId":7451,"UseSourceOperate":"CookingFormula","Jumpable":null}', 'ItemIcon/Props/P_Def`
* `+` `(7952, 1, '{"8058":1,"8182":10}', 'Buff', '{"Buff":{"StatusEffectId":7952}}', '{"ClassId":7452,"UseSourceOperate":"CookingFormula","Jumpable":null}', 'ItemIcon/Props/P_MaxHp', '#C4`
* `+` `(7953, 1, '{"8104":2,"8109":2,"8282":10}', 'Buff', '{"Buff":{"StatusEffectId":7953}}', '{"ClassId":7453,"UseSourceOperate":"CookingFormula","Jumpable":null}', 'ItemIcon/Props/P_Def`
* `+` `(7954, 1, '{"8243":5,"8280":5}', 'Buff', '{"Buff":{"StatusEffectId":7954},"Prop":{"PropId":7954,"PropTypes":["BaseAttackPercent"]}}', '{"ClassId":7454,"UseSourceOperate":"CookingFo`
* `+` `(7955, 1, '{"8140":5,"8283":5}', 'Buff', '{"Buff":{"StatusEffectId":7955},"Prop":{"PropId":7955,"PropTypes":["BaseDefencePercent"]}}', '{"ClassId":7455,"UseSourceOperate":"CookingF`
* `+` `(7956, 1, '{"8102":2,"8183":5,"8284":5}', 'Buff', '{"Buff":{"StatusEffectId":7956},"Prop":{"PropId":7956,"PropTypes":["BaseMaxHpPercent"]}}', '{"ClassId":7456,"UseSourceOperate":"C`
* `+` `(7957, 1, '{"8121":3,"8126":3,"8280":4}', 'Buff', '{"Buff":{"StatusEffectId":7957},"Prop":{"PropId":7957,"PropTypes":["BaseSpeedPercent"]}}', '{"ClassId":7457,"UseSourceOperate":"C`
* `+` `(7958, 1, '{"8122":4,"8220":3,"8281":5}', 'Buff', '{"Buff":{"StatusEffectId":7958},"Prop":{"PropId":7958,"PropTypes":["BaseAttackPercent"]}}', '{"ClassId":7458,"UseSourceOperate":"`
* `+` `(7959, 1, '{"8141":1,"8245":1,"8285":4,"8286":4}', 'Buff', '{"Buff":{"StatusEffectId":7959},"Prop":{"PropId":7959,"PropTypes":["BaseAttackPercent"]}}', '{"ClassId":7459,"UseSourceO`
* `+` `(7960, 1, '{"8003":2,"8141":3,"8181":3,"8288":5}', 'Buff', '{"Buff":{"StatusEffectId":7960},"Prop":{"PropId":7960,"PropTypes":["BaseMaxHpPercent"]}}', '{"ClassId":7460,"UseSourceOp`
* … and `1` more added row(s)

