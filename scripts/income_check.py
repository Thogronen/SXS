"""Every table that pays out items must be either read by the planner or have a reason here.

  python scripts\\income_check.py     exits 1 when a paying table has neither

"Read" means planner code names the table. It does not prove that everything in it is counted."""
import os, re, sqlite3, sys

sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CODE = ["sim_port/builder/src", "sim_port/rust/src/planner", "sim_port/rust/src/planner.rs",
        "sim_port/export_data.py", "sim_port/rules/extract_rules.py"]

MISSING = {  # free income the planner does not count yet
    "guild": "TbLegionMapHangUpInfo TbLegionMapHangUpMaterialInfo TbLegionFightRankScoreInfo "
             "TbLegionFightResultAwardInfo TbStagePartInfoLegionBoss",
    "team fights": "TbTeamChallengeAwardInfo TbDomainTeamChallengeAwardInfo",
    "bounties, rankings, mail": "TbArrestMonsterInfo TbDemonKingTopInfo TbDestinyScoreAwardInfo "
                                "TbAstrologicalSeasonTopAwardInfo TbMailSendTimerInfo TbSeasonSignAwardInfo",
    "map extras": "TbMapGalaxyEggInfo TbMapGalaxyLayerInfo TbMapFireworkInfo TbMapWorldAloneInfo",
    "one time": "TbOnceRewardInfo TbQAGameRewardInfo TbQuestionnaireInfo TbCommunityInfo TbRedeemCodeGiftInfo "
                "TbActivitySpecialAwardInfo",
}
OPEN = {  # still to be worked out
    "events: which of these run, and when": "TbActivityAdvertInfo TbActivityAppearanceGiftMapperInfo "
        "TbActivityCelebrationPhotoAlbumTaskInfo TbActivityDreamDanceRewardInfo TbActivityFestivalBossLayerInfo "
        "TbActivityFestivalCollectInfo TbActivityGachaTimesAwardInfo TbActivityGameRewardInfo "
        "TbActivityJumpGameStageInfo TbActivityKnowledgeQuizStageInfo TbActivityMatch3GameStageInfo "
        "TbActivityMiniGameLevelInfo TbActivityMiniGameScoreInfo TbActivityMinigameJigsawInfo "
        "TbActivityMusicLivePopularityRewardInfo TbActivityRandomBossAwardInfo TbActivtyLinkagePuzzleTaskInfo "
        "TbAnniversaryMapBuildInfo TbAnniversaryMapBuildItemInfo TbDoubleKitchenActivityStageInfo "
        "TbGeneralActivityShopInfo TbWheelRewardInfo TbDigSandSpecialGachaInfo TbLuckySpecialGachaInfo "
        "TbFreeRewardInfo TbFixedRewardInfo TbPreviewActivityInfo",
    "map loot: is it already in entity_rewards.csv?": "TbMonsterRewardInfo TbMonsterSegmentRewardInfo "
        "TbAppendEntityAwardInfo TbOptionMapPeriodicityInteractionInfo TbPlayerRobotInvite",
}
NOT_INCOME = {
    "paid with money": "TbAccumulatedPayAwardInfo TbActivePayGiftInfo TbActivityAppearanceGiftInfo "
        "TbActivityLimitedTimeGiftInfo TbActivityLimitedTimeGiftPayItemInfo TbActivityPayGiftFreeAwardInfo "
        "TbActivityPayGiftInfo TbActivityPiggyBankInfo TbActivityPiggyBankLevelInfo TbActivityPrePayGiftInfo "
        "TbActivityPrePayInfo TbDailyPayGiftInfo TbDirectPayInfo TbDouyinPayInfo TbFirstPayAwardInfo "
        "TbLimitedTimeGiftPayItemInfo TbPcPayVoucherInfo TbPeriodicCardPayInfo TbRedeemCodeVoucherInfo "
        "TbWebPayGiftInfo TbWeeklyPayGiftInfo",
    "returning players only": "TbActivityComebackShopInfo TbAwardRetrieveInfo",
    "a pool or recipe, not a source of its own": "TbItemPieceMergeInfo TbLuckyTemplateInfo "
        "TbRandomAwardGuaranteeInfo TbRandomRewardShareInfo TbRandomTreasureExchangeInfo TbRewardConfigInfo "
        "TbFreedomProfessionAwardInfo",
}


def read_tables():
    names = set()
    for c in CODE:
        p = os.path.join(ROOT, c)
        files = [p] if os.path.isfile(p) else [os.path.join(d, f) for d, _, fs in os.walk(p) for f in fs]
        for f in files:
            if f.endswith((".rs", ".py")):
                names.update(re.findall(r"\bTb[A-Z]\w+", open(f, encoding="utf-8").read()))
    return names


db = sqlite3.connect(os.path.join(ROOT, "data", "sxs.db"))
paying = {t for (t,) in db.execute("select distinct source_table from item_flows where role in ('reward','drop','shop_good')")}
read = read_tables()
listed = {t for group in (MISSING, OPEN, NOT_INCOME) for names in group.values() for t in names.split()}
for title, group in (("NOT COUNTED YET", MISSING), ("STILL TO WORK OUT", OPEN)):
    print(title)
    for why, names in group.items():
        left = sorted(t for t in names.split() if t in paying and t not in read)
        if left:
            print(f"  {why} ({len(left)}): {' '.join(left)}")
unknown = sorted(paying - read - listed)
print(f"\n{len(paying)} paying tables: {len(paying & read)} read by the planner, {len((paying - read) & listed)} with a reason, {len(unknown)} with neither")
for t in unknown:
    print("  NEITHER:", t)
sys.exit(1 if unknown else 0)
