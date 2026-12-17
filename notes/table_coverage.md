# Table coverage (generated 2026-12-16)

All 620 tables the client's `Tables.cs` lists are in `data\sxs.db` (none missing, none extra). 7 are empty in the game files themselves (2-byte JSON): TbDailyDungeonEventInfo, TbFightStatusInfo, TbGachaAdditionalAwardsInfo, TbGridEntityPenGroupPatternInfo, TbGridEntityPenGroupRandomRuleInfo, TbMapLegionSeizeFightInfo, TbStageStartDelayInfo.

**Analysed:** 151 tables are used by at least one analysis note or script (not counting `schema.md` and the dump/build scripts). **Never analysed:** 462 tables with data.

## Analysed tables and where

| Table | Rows | Used in |
|---|---|---|
| TbAchievementRawInfo | 8576 | facts.md, goddess_prayer.md, goddess_prayer.py |
| TbActivePayGiftInfo | 602 | forum_crosscheck.md |
| TbActivityGrowthAccelerationInfo | 1 | stamina_budget.md |
| TbActivityInfo | 615 | v2.py, v3.py, v5.py, v6.py, v7.py |
| TbActivityPayGiftInfo | 215 | stamina_budget.md |
| TbActivitySignDaysInfo | 370 | e6.py |
| TbAiPriorityInfo | 40 | grid_sim.md, grid_sim.py |
| TbAppearancePropInfo | 1000 | facts.md, rating_model.md |
| TbArenaDailyAwardInfo | 60 | d4.py, e3.py, e4.py, e5.py, facts.md |
| TbArenaScoreRatioInfo | 20 | facts.md |
| TbArenaSeasonLimitedTreasureInfo | 6 | entity_regions.md, facts.md, forum_crosscheck.md, t4.py |
| TbArenaSeasonMultiPlanesAwardInfo | 60 | entity_regions.md, facts.md |
| TbAstrologicalLevelInfo | 520 | facts.md |
| TbAstrologicalSeasonActivityInfo | 60 | v4.py |
| TbAstrologicalSeasonConfig | 7 | forum_crosscheck.md, progression.md, shop_value.md, shop_wiki.py, unlocks.py, v4.py |
| TbAwardRetrieveInfo | 23 | shop_wiki.py |
| TbBattlePassInfo | 57 | e6.py, facts.md |
| TbBattlePassLevelInfo | 3990 | e6.py, facts.md, shop_wiki.py |
| TbBubbleDialogInfo | 20 | facts.md |
| TbChestInfo | 765 | entity_decode.md, facts.md, farming.md, forum_crosscheck.md, goddess_prayer.py, rank_promotion_sources.md ... |
| TbConditionInfo | 4516 | affinity.py, condition_raw.py, entity_regions.md, entity_regions.py, facts.md, progression.md ... |
| TbCookingInfo | 110 | farming.md |
| TbCookingPropEffectFullInfo | 284 | facts.md, farming.md |
| TbDailyDungeonBattleInfo | 76 | m1.py |
| TbDailyDungeonMapGroupInfo | 136 | facts.md, shop_wiki.py |
| TbDailyPayGiftInfo | 12 | stamina_budget.md |
| TbDailyRewardInfo | 30 | e6.py |
| TbDamageTestStageMonsterInfo | 5 | grid_sim.py, replay_page.py |
| TbDemonKingTopInfo | 10 | forum_crosscheck.md |
| TbDialogInfo | 6816 | region_requirements.md, region_requirements.py |
| TbEntityExtendParameterInfo | 621 | entity_awards.py, entity_caps.py, entity_decode.md, entity_icons.py, entity_node_sheet.py, entity_regions.md ... |
| TbEntityProp | 2666 | battle_sim.md, battle_sim.py, companions.md, companions.py, entrance_sim.py, facts.md |
| TbEntityPropGroupLevelInfo | 840 | companions.py |
| TbEquipCabinetEvaluateInfo | 56 | forum_crosscheck.md, progression.md |
| TbEquipCabinetScoreInfo | 1755 | forum_crosscheck.md |
| TbEquipInfo | 1223 | entrance_sim.py, extract_icons.py, rating.py, rating_equip_relic.md, rating_model.md |
| TbEquipInheritCostInfo | 4 | forum_crosscheck.md |
| TbEquipPieceMergeInfo | 73 | facts.md, rating_equip_relic.md |
| TbEquipRankInfo | 8 | entrance_sim.py |
| TbEquipResonanceInfo | 240 | entrance_fights.md, entrance_sim.py, rating.py, rating_model.md |
| TbEquipTypeInfo | 9 | entrance_fights.md, entrance_sim.py, rating.py |
| TbEquipUpgradeMatInfo | 250 | mining_model.py, rating_equip_relic.md, rating_model.md |
| TbFashionExpGroupInfo | 4 | facts.md |
| TbFastHangUpInfo | 1 | bonus.py, facts.md, forum_crosscheck.md, idle_model.py, stamina_budget.md, stamina_model_tablecounts_old.py |
| TbFightCombatRatingSuppressionInfo | 3610 | facts.md, progression.md |
| TbFightLevelOffsetDamageInfo | 21 | battle_sim.py |
| TbFixedRewardInfo | 94 | entrance_fights.md, facts.md, rank_promotion_sources.md |
| TbFreeRewardInfo | 52 | d4.py, e3.py, v6.py |
| TbFunctionLimitInfo | 431 | facts.md, farming.md, progression.md, shop_wiki.py, unlocks.py |
| TbFurnitureInfo | 13 | unlocks.py |
| TbFurnitureLevelRuleInfo | 595 | a1.py, forum_crosscheck.md, idle_model.py, xp_model.py |
| TbGachaInfo | 13 | facts.md, forum_crosscheck.md, goddess_prayer.md, goddess_prayer.py, t8.py |
| TbGachaPityProbabilityInfo | 51 | facts.md, goddess_prayer.md, goddess_prayer.py |
| TbGamePlayModeInfo | 21 | battle_sim.py, companions.md, facts.md, grid_sim.py |
| TbGameSettings | 1 | battle_sim.py, bonus.py, facts.md, forum_crosscheck.md, goddess_prayer.md, goddess_prayer.py ... |
| TbHandInItemInfo | 13 | rank_promotion_sources.md |
| TbHangUpInfo | 12 | forum_crosscheck.md, idle_model.py, progression.md, unlocks.py |
| TbHangUpRewardInfo | 11 | forum_crosscheck.md, idle_model.py, shop_wiki.py, xp_model.py |
| TbHangUpUpgradeMaterialInfo | 3024 | idle_model.py |
| TbHomeLevelInfo | 162 | bonus.py, idle_model.py |
| TbHomeVisitShopGoodsInfo | 24 | facts.md, shop_wiki.py |
| TbHomeVisitShopInfo | 1 | facts.md |
| TbItemCountLimitInfo | 4 | facts.md, stamina_budget.md, stamina_model_tablecounts_old.py |
| TbItemEntityLocationInfo | 105 | facts.md, rank_promotion_sources.md, rank_sources.py, stamina_budget.md |
| TbItemInfo | 12788 | a2.py, a6.py, d1.py, d3.py, e2.py, entity_icons.py ... |
| TbItemMapLocationInfo | 106 | rank_promotion_sources.md |
| TbItemMergeInfo | 38 | rank_promotion_sources.md |
| TbItemSourceInfo | 371 | entity_regions.md, t5.py |
| TbLegionDonateInfo | 5 | facts.md, forum_crosscheck.md, shop_wiki.py |
| TbLegionMapHangUpInfo | 10 | a2.py |
| TbLegionMapHangUpMaterialInfo | 9 | facts.md |
| TbLegionMapHangUpToolInfo | 30 | a2.py, a3.py, facts.md, shop_wiki.py |
| TbLegionMapSkillStudyLevelInfo | 498 | a2.py, a3.py |
| TbLegionPropInfo | 22 | a2.py, rating_model.md |
| TbLevelExp | 6 | facts.md, skills_upgrades.md, xp_model.py |
| TbLevelNumber | 43 | HANDOFF.md, d2.py, d3.py, entity_decode.md, entity_regions.md, entity_rewards.py ... |
| TbLevelPropDefaultValue | 73 | rating_model.md |
| TbMapActivityEntityInfo | 209 | facts.md, stamina_budget.md |
| TbMapAreaInfo | 2176 | entity_regions.md, facts.md |
| TbMapConsumingEventInfo | 7 | facts.md, mining_model.py, stamina_budget.md |
| TbMapEntityGroupInfo | 278 | entity_regions.md, rank_promotion_sources.md, rank_sources.py |
| TbMapEntityLockInfo | 4 | region_requirements.md |
| TbMapEntityStageAction | 7 | stamina_budget.md |
| TbMapInfo | 373 | entity_regions.md, entity_regions.py |
| TbMapPeriodicityInteractionInfo | 103 | entity_caps.py, entity_decode.md, entity_regions.md, facts.md |
| TbMapRegionInfo | 2039 | a1.py, entity_regions.md, entity_regions.py, entrance_sim.py, facts.md, idle_model.py ... |
| TbMapRegionTaskInfo | 27 | region_requirements.md, region_requirements.py |
| TbMapTalkInfo | 526 | progression.md, region_requirements.md, region_requirements.py |
| TbMapWorldRefreshGroupLocationInfo | 212 | rank_promotion_sources.md |
| TbMonsterGroupInfo | 2657 | battle_sim.md, battle_sim.py, facts.md, grid_sim.py, tier_page.py |
| TbMonsterInfo | 471 | battle_sim.py, grid_sim.py, region_requirements.py |
| TbMonsterRewardInfo | 477 | entity_decode.md, entity_regions.py, entity_rewards.py, facts.md, rank_promotion_sources.md, rank_sources.py ... |
| TbMopUpDungeonInfo | 4 | d1.py, d3.py, facts.md, forum_crosscheck.md, m1.py, m2.py ... |
| TbMopUpMaterialInfo | 17 | d1.py, d3.py, m1.py, m2.py, m3.py, m5.py |
| TbNpcFriendshipLevelInfo | 10100 | affinity.py, rating_model.md, shop_value.md |
| TbNpcGiftInfo | 116 | facts.md, farming.md |
| TbNpcInfo | 149 | affinity.py, companion_priority.md, companion_priority.py, companions.md, companions.py, extract_icons.py ... |
| TbNpcLevelDetailInfo | 1214 | companions.md, companions.py, facts.md |
| TbNpcNavigateInfo | 29 | progression.md |
| TbNpcProfessionDetailInfo | 968 | companions.md, companions.py, facts.md |
| TbNpcRegionImageInfo | 8 | facts.md |
| TbNpcTalentTreeMapPropInfo | 252 | rating_model.md |
| TbOutputAdditionInfo | 108 | a2.py, entity_decode.md, mining_model.py, stamina_budget.md |
| TbPeriodCardItemInfo | 2 | e6.py |
| TbPeriodicCardPayInfo | 2 | a2.py, a3.py, e6.py, facts.md, shop_wiki.py, stamina_budget.md |
| TbPersonalPhotoNpcInfo | 12 | facts.md |
| TbPetAbilityInfo | 2925 | rating_model.md |
| TbPetAbilityPropInfo | 29250 | facts.md, farming.md, rating_model.md |
| TbPetEvolutionInfo | 40 | extract_icons.py, facts.md |
| TbPetInfo | 21 | companions.md, companions.py, facts.md, farming.md, skill_rating.md |
| TbPlayerSubRankInfo | 40 | facts.md, progression.md, rank_sources.py, rating_equip_relic.md, shop_wiki.py, sxs_common.py ... |
| TbProfessionBaseInfo | 31 | battle_sim.py, class_skills_dump.py, extract_class_icons.py, forum_crosscheck.md, goddess_prayer.md, goddess_prayer.py ... |
| TbProfessionLevelCostInfo | 3622 | facts.md, goddess_prayer.md, goddess_prayer.py, progression.md |
| TbPropCfgInfo | 352 | affinity.py, battle_sim.py, rating.py, rating_model.md, shop_value.md |
| TbQuickBuyInfo | 26 | facts.md, shop_value.md, shop_value.py, shop_wiki.py |
| TbRandomRewardInfo | 2023 | entity_decode.md, entity_regions.md, entity_rewards.py, facts.md, goddess_prayer.py, mining_model.py ... |
| TbRandomTreasureExchangeInfo | 6 | forum_crosscheck.md |
| TbRankKeepTimeInfo | 24 | forum_crosscheck.md, progression.md, unlocks.py |
| TbRegionReleaseTimeInfo | 1352 | forum_crosscheck.md, stamina_budget.md, v4.py, v5.py, v6.py |
| TbRewardRuleInfo | 10685 | a6.py, d1.py, d3.py, d4.py, e1.py, e2.py ... |
| TbRolePropGroupInfo | 369 | battle_check.py, battle_sim.md, battle_sim.py, companions.py, entrance_sim.py, facts.md ... |
| TbScoreLevelGroupInfo | 40 | rating_equip_relic.md, rating_model.md |
| TbSeasonBadgeInfo | 30 | forum_crosscheck.md |
| TbSeasonLoopActivityInfo | 302 | v4.py |
| TbSeasonSignAwardInfo | 56 | e6.py |
| TbShopGoodsGroupInfo | 110 | facts.md, shop_rank_table.py, shop_value.py, shops.py |
| TbShopGoodsInfo | 4993 | facts.md, farming.md, forum_crosscheck.md, rank_promotion_sources.md, region_requirements.md, shop_rank_table.py ... |
| TbShopGoodsPriceOffInfo | 909 | facts.md, shop_rank_table.py, shop_value.md, shop_value.py, shop_wiki.py |
| TbShopInfo | 502 | facts.md, forum_crosscheck.md, rank_promotion_sources.md, shop_rank_table.py, shop_value.md, shop_value.py ... |
| TbShopLevelGroupInfo | 462 | facts.md, shop_wiki.py |
| TbSkillInfo | 1875 | battle_sim.py, class_skills_dump.py, companions.py, entrance_sim.py, goddess_prayer.md, grid_sim.py |
| TbSkillRankInfo | 35 | companions.py, entrance_sim.py, facts.md, goddess_prayer.md, goddess_prayer.py, mage_sorcerer_vs_sage.md ... |
| TbSkillRecommendInfo | 143 | mage_sorcerer_vs_sage.md, progression.md |
| TbSkillSlotUpgradeBlessInfo | 1020 | goddess_prayer.md, skill_costs.py |
| TbSkillSlotUpgradeMaterialInfo | 250 | goddess_prayer.md, skill_costs.py, skills_upgrades.md, stamina_model.py |
| TbStageInfo | 9266 | a6.py, battle_check.py, battle_sim.md, battle_sim.py, companions.md, entity_decode.md ... |
| TbStageMapLocationInfo | 196 | region_requirements.md, region_requirements.py |
| TbStageMonsterArrayInfo | 1 | grid_sim.md, grid_sim.py |
| TbStagePartInfoMapExploreBoss | 49 | region_requirements.md, region_requirements.py |
| TbStoryEntityListenInfo | 3 | region_requirements.md |
| TbStoryEntityStatusInfo | 111 | story_key_triggers.py |
| TbStoryInfo | 969 | facts.md, region_requirements.md |
| TbSummonRankAdditiveFactor | 171 | mage_sorcerer_vs_sage.md |
| TbSystemLevelLimitInfo | 1124 | forum_crosscheck.md, progression.md, skill_costs.py, skills_upgrades.md, unlocks.py |
| TbTaskInfo | 5841 | d4.py, e1.py, e2.py, e4.py, facts.md, shop_wiki.py ... |
| TbTreasureBlessInfo | 102 | facts.md |
| TbTreasureGachaInfo | 17 | facts.md, forum_crosscheck.md, t8.py, t9.py |
| TbTreasureInfo | 1399 | a2.py, a3.py, battle_sim.py, extract_icons.py, facts.md, forum_crosscheck.md ... |
| TbTreasureLevelInfo | 24 | facts.md, mining_model.py, rating_equip_relic.md |
| TbTreasureSuitInfo | 333 | facts.md, forum_crosscheck.md, rating_equip_relic.md, rating_model.md, tier_page.py |
| TbTreasureUpgradeInfo | 28 | facts.md, rating_equip_relic.md |

## Never analysed, grouped by name

| Group | Tables | Rows | Tables |
|---|---|---|---|
| Activity | 99 | 18182 | TbActivityAdvertInfo, TbActivityAirshipBannerInfo, TbActivityAppearanceGiftInfo, TbActivityAppearanceGiftMapperInfo, TbActivityAwardLimitInfo, TbActivityBroadcastNoticeInfo, TbActivityCelebrationPhotoAlbumTaskInfo, TbActivityComebackInfo, TbActivityComebackShopInfo, TbActivityCompanionOutputAdditionInfo, TbActivityDailyFortuneCardInfo, TbActivityDailyFortuneFateInfo, TbActivityDailyFortuneSettings, TbActivityDifficultyChallengeBuffClassInfo, TbActivityDifficultyChallengeBuffInfo, TbActivityDifficultyChallengeInfo, TbActivityDomainBossDifficultyInfo, TbActivityDomainBossInfo, TbActivityDomainBossPropCorrectionInfo, TbActivityDomainFunnyBossInfo, TbActivityDreamDanceMapInfo, TbActivityDreamDanceQuizComboInfo, TbActivityDreamDanceQuizInfo, TbActivityDreamDanceQuizScoreInfo, TbActivityDreamDanceRewardInfo, TbActivityDreamDanceTimelineInfo, TbActivityEntryGroupInfo, TbActivityEntryInfo, TbActivityFestivalBossInfo, TbActivityFestivalBossLayerInfo, TbActivityFestivalBossNpcInfo, TbActivityFestivalCollectInfo, TbActivityFestivalEventBatchInfo, TbActivityFestivalMiniGamePickGameInfo, TbActivityFestivalMinigamePuzzleInfo, TbActivityFestivalShopInfo, TbActivityFestivalStageInfo, TbActivityGachaStaticResultInfo, TbActivityGachaTimesAwardInfo, TbActivityGameRewardInfo, TbActivityGroupInfo, TbActivityGrowthFundGroupInfo, TbActivityGrowthFundInfo, TbActivityGrowthFundRewardInfo, TbActivityHideAndSeekInfo, TbActivityHomeVisitInfo, TbActivityHotValueInfo, TbActivityItemBroadcastNoticeInfo, TbActivityJumpGameStageInfo, TbActivityKnowledgeQuizQuestionInfo, TbActivityKnowledgeQuizStageInfo, TbActivityLimitedTimeGiftInfo, TbActivityLimitedTimeGiftPayItemInfo, TbActivityLinkagePuzzleTaskUnlockInfo, TbActivityLiveInfo, TbActivityMapConsumingInfo, TbActivityMapEntityCreateInfo, TbActivityMapInfo, TbActivityMatch3GameStageInfo, TbActivityMiniGameBBQFoodInfo, TbActivityMiniGameBBQFormulaInfo, TbActivityMiniGameBBQLevelInfo, TbActivityMiniGameHistoricalLevelRecordInfo, TbActivityMiniGameIceCreamInfo, TbActivityMiniGameLevelInfo, TbActivityMiniGameScoreInfo, TbActivityMinigameFootballInfo, TbActivityMinigameJigsawInfo, TbActivityMinigameJumpScoreRuleInfo, TbActivityMinigameJumpSettingKvInfo, TbActivityMinigameTreeFellingRoundConfigInfo, TbActivityMusicFestivalEventBatchInfo, TbActivityMusicFestivalTimelineInfo, TbActivityMusicLiveEventsInfo, TbActivityMusicLivePopularityRewardInfo, TbActivityMusicLivePropertyInfo, TbActivityMusicLivePropertyLevelInfo, TbActivityMusicLiveRoundNpcInfo, TbActivityMusicLiveSettings, TbActivityOutputAdditionInfo, TbActivityPayGiftFreeAwardInfo, TbActivityPayGiftGroupInfo, TbActivityPayRebateInfo, TbActivityPayRebateTierInfo, TbActivityPiggyBankInfo, TbActivityPiggyBankLevelInfo, TbActivityPrePayGiftInfo, TbActivityPrePayInfo, TbActivityPuzzleInfo, TbActivityRecommendInfo, TbActivityRedPacketInfo, TbActivityRoomMatchUIInfo, TbActivitySeasonBadgeInfo, TbActivityShowOtherAwardInfo, TbActivitySpecialAwardInfo, TbActivitySpecialGachaInfo, TbActivityTaskInfo, TbActivityTimeMessageInfo, TbActivityUnlockDescInfo |
| Map | 46 | 2958 | TbMapActivityInfo, TbMapActivityMusicFestivalEventInfo, TbMapActivityMusicFestivalInfo, TbMapActivityPointInfo, TbMapActivityPointPaletteInfo, TbMapAreaBgmInfo, TbMapBubbleTipInfo, TbMapChannelStatusLimitConfigInfo, TbMapCharacterActionInfo, TbMapCompletedDestinyScoreInfo, TbMapConsumingEventEntityWeightInfo, TbMapCustomSpawnInfo, TbMapEntityActionTimeInfo, TbMapEntityBehMatchInfo, TbMapEntityConditionShowInfo, TbMapEntityFunctionDisableInfo, TbMapEntityGroupSequentialRefreshInfo, TbMapEntityIconInfo, TbMapEntitySpawnBatchInfo, TbMapEntitySpawnConditionInfo, TbMapEntitySpawnOverrideGroupInfo, TbMapEntitySpawnOverrideInfo, TbMapExploreLimitInfo, TbMapFastClearOperationInfo, TbMapFireworkInfo, TbMapGalaxyEggInfo, TbMapGalaxyLayerInfo, TbMapGroupInfo, TbMapGroupProgressDestinyInfo, TbMapGroupRegionProgressDestinyInfo, TbMapHideAndSeekInfo, TbMapLogicEntityTagInfo, TbMapModelPrefabInfo, TbMapNationShopInfo, TbMapPeriodicityRandomAwardInteractionInfo, TbMapPetInfo, TbMapProgressDestinyInfo, TbMapPuzzleStageInfo, TbMapRecommendInfo, TbMapRegionBgmInfo, TbMapSceneStatusInfo, TbMapToStageInfo, TbMapUIDisplayInfo, TbMapVoidFissureInfo, TbMapWorldAloneInfo, TbMapWorldInfo |
| Legion | 18 | 973 | TbLegionFightBaseScoreInfo, TbLegionFightContributionScoreInfo, TbLegionFightGuardTemplateInfo, TbLegionFightPeriodInfo, TbLegionFightRankScoreInfo, TbLegionFightResultAwardInfo, TbLegionFightStrongholdInfo, TbLegionIconInfo, TbLegionMapBuildingInfo, TbLegionMapBuildingLevelInfo, TbLegionMapBuildingLevelPartInfoHall, TbLegionMapGatherInfo, TbLegionMapLifeHangUpInfo, TbLegionMapSkillInfo, TbLegionOperMutexInfo, TbLegionPermissionsDutyInfo, TbLegionPermissionsInfo, TbLegionProtectPlunderSequenceInfo |
| Npc | 13 | 10304 | TbNpcAdventureInfo, TbNpcAdventureTravelInfo, TbNpcDialogueInfo, TbNpcFriendshipTagInfo, TbNpcHomePositionInfo, TbNpcPetInfo, TbNpcProfileInfo, TbNpcStarGodInfo, TbNpcTalentItemInfo, TbNpcTalentTreeNpcMapInfo, TbNpcTalkInfo, TbNpcTemplateInfo, TbNpcUnlockItemInfo |
| Equip | 12 | 5344 | TbEquipAttributeBlessScaleInfo, TbEquipAttributeInfo, TbEquipAttributeReplaceItemInfo, TbEquipAttributeReplaceRangeInfo, TbEquipAttributesPassiveSkillInfo, TbEquipAttributesPropsInfo, TbEquipCabinetGemScoreInfo, TbEquipDropBlessLevelInfo, TbEquipInlaySiteInfo, TbEquipPurifyCostInfo, TbEquipSuitInfo, TbEquipUpgradeBlessMatInfo |
| Home | 12 | 252 | TbHomeDecorationInfo, TbHomeEnvironmentSkinInfo, TbHomeRandomRewardGroupInfo, TbHomeRandomRewardSlotInfo, TbHomeRandomRewardTypeInfo, TbHomeRightEntryUIActivityInfo, TbHomeSkinWeatherOverridePrefabInfo, TbHomeThemeSkinInfo, TbHomeVisitBlessingCardContentInfo, TbHomeVisitBlessingCardInfo, TbHomeVisitHistoryInfo, TbHomeVisitNpcBlessingInfo |
| Stage | 11 | 1928 | TbStageEntry, TbStageMonsters, TbStageNpcInfo, TbStageOverrideBgmInfo, TbStagePartInfoAppendEntity, TbStagePartInfoBattleStele, TbStagePartInfoDemonBattlefield, TbStagePartInfoLegionBoss, TbStagePartInfoVoidFissure, TbStageStoryInfo, TbStageTypeInfo |
| Battle | 10 | 687 | TbBattleReportSkillOverrideInfo, TbBattleRoyaleFightBuffGroupInfo, TbBattleRoyaleFightBuffInfo, TbBattleRoyaleMonsterAdditionalLevelInfo, TbBattleRoyaleMonsterGroup, TbBattleRoyaleMonsterTypeAssignInfo, TbBattleRoyaleMonsterTypeGroupInfo, TbBattleRoyaleScheduleInfo, TbBattleRoyaleScheduleRuleInfo, TbBattleRoyaleStageMonsters |
| Character | 6 | 152 | TbCharacterHeadInfo, TbCharacterSkinColorInfo, TbCharacterSkinDyeInfo, TbCharacterSkinIdGroupInfo, TbCharacterSkinInfo, TbCharacterWeaponInfo |
| Chat | 6 | 276 | TbChatActionInfo, TbChatActionPackageInfo, TbChatChannelInfo, TbChatEmojiInfo, TbChatEmojiPackageInfo, TbChatSystemMsgRuleInfo |
| Pet | 6 | 2453 | TbPetAbilityGraphInfo, TbPetAbilityPropScaleFactorInfo, TbPetBattleInfo, TbPetFoodInfo, TbPetPotentialInfo, TbPetUpgradeBlessInfo |
| Arena | 5 | 614 | TbArenaDestinyInfo, TbArenaGuardTemplateInfo, TbArenaMatchRuleInfo, TbArenaMatchStrategyInfo, TbArenaRankTemplateInfo |
| Daily | 5 | 1974 | TbDailyDungeonDestinyInfo, TbDailyDungeonProfessionScoreFactorInfo, TbDailyDungeonRandomEventGroupInfo, TbDailyDungeonRoomInfo, TbDailyPayGiftGroupInfo |
| Entity | 5 | 2162 | TbEntityErrorCodeOverrideTextInfo, TbEntityGridMoverInfo, TbEntityMapDisplayActionInfo, TbEntityMapDisplayInfo, TbEntityMapUIDisplayInfo |
| Item | 5 | 1136 | TbItemAlertInfo, TbItemPieceMergeInfo, TbItemSourceRedirectInfo, TbItemTagInfo, TbItemTimeLimitInfo |
| Seven | 5 | 277 | TbSevenDayTaskActivityInfo, TbSevenDayTaskGroupInfo, TbSevenDayTaskInfo, TbSevenDayTaskPhaseInfo, TbSevenDayTaskScoreRewardInfo |
| Append | 4 | 1659 | TbAppendAppearanceGroupInfo, TbAppendAppearanceImageInfo, TbAppendAppearanceInfo, TbAppendEntityAwardInfo |
| Demon | 4 | 71 | TbDemonBattleViewInfo, TbDemonBattlefieldDestinyInfo, TbDemonBattlefieldFightRankOffsetDamageInfo, TbDemonInvadeMapActivityInfo |
| Fight | 4 | 312 | TbFightRankOffsetDamageInfo, TbFightSceneInfo, TbFightStageStatusInfo, TbFightThemeInfo |
| Hide | 4 | 95 | TbHideAndSeekItemInfo, TbHideAndSeekLevelInfo, TbHideAndSeekMapLayerGroupLimitInfo, TbHideAndSeekObjectiveInfo |
| Limited | 4 | 757 | TbLimitedTimeGiftGroupCollectionInfo, TbLimitedTimeGiftGroupInfo, TbLimitedTimeGiftPayItemInfo, TbLimitedTimeGiftTierInfo |
| Monster | 4 | 210 | TbMonsterHpPliesInfo, TbMonsterSegmentRewardInfo, TbMonsterSkinInfo, TbMonsterSpecialPropTypeInfo |
| Planes | 4 | 93 | TbPlanesMergeOutputAdditionInfo, TbPlanesSkinColorInfo, TbPlanesSkinDyeInfo, TbPlanesSkinPathInfo |
| Player | 4 | 845 | TbPlayerBehaviourStatusInfo, TbPlayerBenefitInfo, TbPlayerMapLevelInfo, TbPlayerRobotInvite |
| Active | 3 | 200 | TbActivePayGoodsGroupInfo, TbActivePayGoodsInfo, TbActivePayInfo |
| Auction | 3 | 730 | TbAuctionGoodsInfo, TbAuctionGoodsPriceIncreaseInfo, TbAuctionPermissionInfo |
| Bingo | 3 | 1590 | TbBingoActivityGridInfo, TbBingoActivityInfo, TbBingoActivityLineInfo |
| Game | 3 | 159 | TbGameMatchConfigInfo, TbGameMatchNegativeLevelInfo, TbGameMatchNpcInfo |
| Grid | 3 | 301 | TbGridEntityPenGroupInfo, TbGridGroundObjectPaletteInfo, TbGridItemInfo |
| Joint | 3 | 153 | TbJointStrikeInfo, TbJointStrikePhaseInfo, TbJointStrikeStyleInfo |
| Message | 3 | 39 | TbMessagePushGameInfo, TbMessagePushSettingsInfo, TbMessagePushSystemInfo |
| Multi | 3 | 52 | TbMultiGroupRivalryGuardTemplateInfo, TbMultiGroupRivalryInfo, TbMultiGroupRivalryStageInfo |
| Personal | 3 | 8 | TbPersonalPhotoFallbackRegionInfo, TbPersonalPhotoPlayerActionInfo, TbPersonalPhotoSettings |
| Random | 3 | 931 | TbRandomAwardGuaranteeInfo, TbRandomNameInfo, TbRandomRewardShareInfo |
| Secret | 3 | 177 | TbSecretAreaDestinyInfo, TbSecretAreaPhaseInfo, TbSecretAreaStyleInfo |
| Story | 3 | 1900 | TbStoryBookInfo, TbStoryOptionInfo, TbStoryTipInfo |
| Team | 3 | 532 | TbTeamChallengeAwardInfo, TbTeamChallengeDestinyInfo, TbTeamTargetInfo |
| Trade | 3 | 27 | TbTradeBanInfo, TbTradeLedgerInfo, TbTradeTaxRateInfo |
| Anniversary | 2 | 9 | TbAnniversaryMapBuildInfo, TbAnniversaryMapBuildItemInfo |
| Dialog | 2 | 337 | TbDialogNodeInfo, TbDialogRoleInfo |
| Domain | 2 | 403 | TbDomainTeamChallengeAwardInfo, TbDomainTeamChallengePlanesAwardInfo |
| Double | 2 | 4 | TbDoubleKitchenActivityStageInfo, TbDoubleKitchenLevelInfo |
| Explore | 2 | 25 | TbExploreEntityGroupInfo, TbExploreTokenGroupInfo |
| Function | 2 | 145 | TbFunctionDisabledGroupsInfo, TbFunctionDisabledInfo |
| Furniture | 2 | 98 | TbFurnitureSkinInfo, TbFurnitureUISkinInfo |
| Gem | 2 | 374 | TbGemMergeInfo, TbGemPartInfo |
| Google | 2 | 38 | TbGoogleAchievementInfo, TbGoogleGameStatsEventMapInfo |
| Loading | 2 | 10 | TbLoadingBgInfo, TbLoadingTipInfo |
| Lucky | 2 | 53 | TbLuckySpecialGachaInfo, TbLuckyTemplateInfo |
| Mail | 2 | 160 | TbMailInfo, TbMailSendTimerInfo |
| Match3 | 2 | 95 | TbMatch3GameItemInfo, TbMatch3GameStageInfo |
| Minigame | 2 | 252 | TbMinigameElementLinkInfo, TbMinigameEnergyCircuitInfo |
| New | 2 | 5 | TbNewPlayerCompensationInfo, TbNewYearMainSummaryGroupInfo |
| Periodic | 2 | 50 | TbPeriodicActivityInfo, TbPeriodicActivityStateInfo |
| Q | 2 | 2 | TbQABankInfo, TbQAGameRewardInfo |
| Questionnaire | 2 | 59 | TbQuestionnaireInfo, TbQuestionnaireSurveyInfo |
| Redeem | 2 | 4 | TbRedeemCodeGiftInfo, TbRedeemCodeVoucherInfo |
| Role | 2 | 39 | TbRoleTradeBagItemsInfo, TbRoleTradeLimitOperationsInfo |
| Scratch | 2 | 58 | TbScratchCardActivityInfo, TbScratchCardActivityRewardInfo |
| Skill | 2 | 53 | TbSkillPlanInfo, TbSkillSkinInfo |
| Special | 2 | 296 | TbSpecialGachaAwardGroupInfo, TbSpecialGachaInfo |
| Status | 2 | 174 | TbStatusEffectInfo, TbStatusEffectScopeInfo |
| Summon | 2 | 104 | TbSummonMonsterAdditive, TbSummonMonsterFix |
| Trading | 2 | 323 | TbTradingPostItemInfo, TbTradingPostItemInterveneLevelInfo |
| Web | 2 | 173 | TbWebPayGiftInfo, TbWebPayVoucherInfo |
| Weekly | 2 | 680 | TbWeeklyPayGiftGroupInfo, TbWeeklyPayGiftInfo |
| World | 2 | 84 | TbWorldEntityStageTypeSourceOperate, TbWorldStageTypeForestInfo |
| Accumulated | 1 | 75 | TbAccumulatedPayAwardInfo |
| Achievement | 1 | 44 | TbAchievementGroupInfo |
| Activty | 1 | 8 | TbActivtyLinkagePuzzleTaskInfo |
| Arrest | 1 | 148 | TbArrestMonsterInfo |
| Astrological | 1 | 28 | TbAstrologicalSeasonTopAwardInfo |
| Auto | 1 | 24 | TbAutoRecycleItemInfo |
| Avg | 1 | 151 | TbAvgSkillRankInfo |
| Balance | 1 | 314 | TbBalanceValuInfo |
| Bgm | 1 | 83 | TbBgmEventKeyInfo |
| Blind | 1 | 16 | TbBlindBoxGachaActivityViewInfo |
| Client | 1 | 25 | TbClientVersionUpdateChannelInfo |
| Community | 1 | 23 | TbCommunityInfo |
| Container | 1 | 657 | TbContainerInfo |
| Custom | 1 | 2 | TbCustomArgInfo |
| Damage | 1 | 9 | TbDamageTestDifficultyLevel |
| Def | 1 | 127 | TbDefAwardHandlerInfo |
| Destiny | 1 | 126 | TbDestinyScoreAwardInfo |
| Dig | 1 | 15 | TbDigSandSpecialGachaInfo |
| Direct | 1 | 6 | TbDirectPayInfo |
| Douyin | 1 | 156 | TbDouyinPayInfo |
| Ec | 1 | 1 | TbEcEntityFileIndexInfo |
| Editor | 1 | 1 | TbEditorSettings |
| Entry | 1 | 892 | TbEntryInfo |
| First | 1 | 3 | TbFirstPayAwardInfo |
| Freedom | 1 | 24 | TbFreedomProfessionAwardInfo |
| Gameplay | 1 | 35 | TbGameplayTagInfo |
| General | 1 | 312 | TbGeneralActivityShopInfo |
| Gm | 1 | 4 | TbGmRolePrivilegeInfo |
| Honor | 1 | 44 | TbHonorBadgeInfo |
| Hyper | 1 | 3 | TbHyperLinkInfo |
| Ice | 1 | 20 | TbIceCreamFormulaInfo |
| Id | 1 | 4 | TbIdGeneratorInfo |
| Kitchen | 1 | 5 | TbKitchenIngredientInfo |
| Level | 1 | 930 | TbLevelBlessInfo |
| Local | 1 | 1 | TbLocalTimeOffset |
| Mini | 1 | 201 | TbMiniMapMarkInfo |
| Minimap | 1 | 7 | TbMinimapRegionDisplayInfo |
| Money | 1 | 43 | TbMoneyCostInfo |
| Navigate | 1 | 446 | TbNavigateInfo |
| Once | 1 | 5 | TbOnceRewardInfo |
| Option | 1 | 7 | TbOptionMapPeriodicityInteractionInfo |
| Pay | 1 | 6 | TbPayVoucherInfo |
| Performance | 1 | 13 | TbPerformanceInfo |
| Preview | 1 | 4 | TbPreviewActivityInfo |
| Public | 1 | 33 | TbPublicMapEntityRemoveOperInfo |
| Rank | 1 | 163 | TbRankKeepTimeOverrideInfo |
| Reward | 1 | 20 | TbRewardConfigInfo |
| Ruin | 1 | 118 | TbRuinInfo |
| Rule | 1 | 592 | TbRuleTipInfo |
| Screen | 1 | 2 | TbScreenShotPanelInfo |
| Shop | 1 | 2 | TbShopGroupInfo |
| Smart | 1 | 4 | TbSmartGridItemInfo |
| Social | 1 | 24 | TbSocialPlanesMergeInfo |
| Source | 1 | 2 | TbSourceOperateGroupInfo |
| Spine | 1 | 1752 | TbSpineSkinInfo |
| Stair | 1 | 80 | TbStairSpecialGachaInfo |
| State | 1 | 48 | TbStateMutex |
| Step | 1 | 483 | TbStepAwardInfo |
| System | 1 | 276 | TbSystemLevelGapLimitInfo |
| Task | 1 | 56 | TbTaskLimitInfo |
| Third | 1 | 2 | TbThirdPartyPayPopupActivityInfo |
| Tip | 1 | 378 | TbTipDotInfo |
| Void | 1 | 4 | TbVoidFissureLayerMininumInfo |
| Wheel | 1 | 29 | TbWheelRewardInfo |
| Wiki | 1 | 4 | TbWikiInfo |
| Witch | 1 | 14 | TbWitchInfo |
