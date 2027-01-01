"""The game's own "how to get it" lists. The game builds them in code (decompiled ItemSource*Agent.cs), each rule reading one
table; these are the same rules over the released database. Stage clears and island shops are left to the wiki, which has them."""
import collections, json, re

REALM = {'1': 'Dread Hollow', '2': 'Ironvein Pit', '3': 'Dustfall Dune', '4': 'Gilded Depths'}   # MaterialDungeonType
TYPES = {'DelegateTask': 'Commissions', 'DailyDungeon': 'Daily Dungeon', 'PetGacha': 'Fantomon draws', 'Gacha': 'Wishes', 'LegionShop': 'Guild shop',
         'LegionMapFarming': 'Guild map', 'LegionMapFishing': 'Guild map', 'LegionMapBreeding': 'Guild map', 'LegionMapGather': 'Guild map',
         'FurnitureHangUp': 'Your home', 'FantasyLadder': 'Fantasy Ladder'}


def build(con, text):
    """con: the released database; text(key): the game's English or None -> {item: set of places}"""
    q = lambda s: con.execute(s).fetchall()
    out = collections.defaultdict(set)
    def add(i, w):
        if i: out[int(i)].add(w)
    for i, t, p in q('select Id, ItemSourceType, Param from TbItemSourceInfo'):
        if t == 'NormalMaterial': add(i, 'Realm: ' + REALM[p])
        elif t == 'Navigate':
            key = p.split("'DescKey':'")[1].split("'")[0]
            add(i, text(key) or ('Limited-time events' if 'activity' in key else 'Battle Pass' if 'battlepass' in key else 'Events'))
        else: add(i, TYPES[t])
    for i, in q('select Id from TbCookingInfo'): add(i, 'Cooking')
    for i, in q("select ClassId from TbItemInfo where ItemType in ('ActiveSkill', 'PassiveSkill', 'ActiveSkillPiece', 'PassiveSkillPiece')"): add(i, 'Skill draws')
    for i, in q('select ProductId from TbItemMergeInfo'): add(i, 'Merging')
    for i, in q('select ItemId from TbItemMapLocationInfo'): add(i, 'Gathered on the map')
    for i, in q('select ItemId from TbQuickBuyInfo'): add(i, 'Quick buy')
    for i, in q("select ClassId from TbTradingPostItemInfo where ShowItemSource in (1, '1', 'true', 'True')"): add(i, 'Trading Post')

    piece = {t: p for t, p in q('select ClassId, TreasurePieceId from TbTreasureInfo')}; whole = {p: t for t, p in piece.items()}
    def relic(i, w):   # a relic and its shards come from the same place
        t = whole.get(i, i)
        add(t, w); add(piece.get(t), w)
    for l, in q('select ChestGachaItems from TbTreasureGachaInfo'):
        for i in json.loads(l or '[]'): relic(int(i), 'Relic wish')
    for l, in q("select DropItems from TbMapRegionInfo where DropItems not in ('', '[]', '{}')"):
        for i in json.loads(l):
            if int(i) in piece or int(i) in whole: relic(int(i), 'Exploring the map')
    for l, in q('select SlotItemIds from TbArenaSeasonLimitedTreasureInfo'):
        for slot, w in (('LimitedTreasurePiece', 'Arena, in a limited season'), ('CommonTreasurePiece', 'Arena')):
            i = int(json.loads(l).get(slot, 0))
            if i: relic(i, w)

    # story steps hand out fixed rewards; the Golden Loong Token also comes from story (seen in game, in no table)
    for l, in q("select Reward from TbFixedRewardInfo where SourceOperate = 'GuideReward'"):
        for i in json.loads(l):
            if i.isdigit(): relic(int(i), 'Story')
    relic(61927, 'Story')

    # two placed extra large chests hold a relic each (data/entities: class 8203, map override rules 782 and 784)
    relic(61925, 'Treasure chest at Mount Molten in Cinder Ridge')
    relic(61927, "Treasure chest at Loong's Perch in Loong Haven")

    # what stands in a material realm (mines, gnolls, chests): each realm has its own block of ten ids
    realm = {'RoughRefineStone': 'Ironvein Pit', 'SilverCoin': 'Gilded Depths', 'SkillSeniorMaterial': 'Dread Hollow', 'SandsOfTime': 'Dustfall Dune'}
    block = {json.loads(new)[0] // 10: realm[t] for t, new in q('select Type, NewbieRewardMaterials from TbMopUpDungeonInfo')}
    for i, in q("select ClassId from TbItemInfo where ItemType = 'MopUpMaterial'"):
        if int(i) // 10 in block: add(i, 'Realm: ' + block[int(i) // 10])

    for quality, s in json.loads(q('select TreasureSettings from TbGameSettings')[0][0])['PieceSplitSetting'].items():
        for i in s['Award']: add(i, f"Splitting spare {dict(Blue='Rare', Purple='Epic', Orange='Legendary', Gold='Mythic', Red='Divine')[quality]} relic shards")

    # the chest a wish opens is that wish's own
    for i, in q('select ChestId from TbGachaInfo'): add(i, 'Wishes')

    # currencies whose only givers are reward columns the game has no "where to get" rule for; points: their own description
    for t, col, place, items in (('TbArenaDailyAwardInfo', 'Award', 'Arena daily rewards', 'Arena Token'),
            ('TbDomainTeamChallengeAwardInfo', 'Awards', 'Team challenges', 'Medal of Honor'),
            ('TbBingoActivityInfo', 'RoundAwardDict', 'Events', 'Arena Token|Medal of Honor|Iridescent Seashell|Like Token|Voucher|EXP'),
            ('TbSeasonSignAwardInfo', 'Rewards', 'Season sign-in', 'Frostflame Key'),
            ('TbRedeemCodeVoucherInfo', 'ExtraAwards', 'Redeem codes', 'Voucher'),
            ('TbActivityPayGiftInfo', 'Award', 'Paid packs', 'Fantomon Shard Selection Chest'),
            ('TbTaskInfo', 'Reward', 'Quests and commissions', 'EXP')):
        given = {int(k) for r, in q(f'select {col} from {t}') for k in re.findall(r'"(\d+)"\s*:', str(r))}
        for i, n in q('select id, name from items'):
            if n in items.split('|') and int(i) in given: add(i, place)
    for i, n in q("select id, name from items where name in ('EXP', 'Research Point', 'Building Point', 'Chronergy')"):
        add(i, 'AFK Rewards' if n == 'EXP' else 'Guild')

    for i, in q('select IgnoreSourceItemIdList from TbGameSettings'):
        for x in json.loads(i or '[]'): out.pop(int(x), None)
    return out
