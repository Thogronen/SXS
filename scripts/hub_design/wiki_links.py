"""The links the wiki export does not hold yet, worked out from the released tables: gear through its drop pools, who drops what and where it lives,
island shops, promotion costs, what skills cause, and the gear stat numbers. p_wiki.py turns them into pages. Checks: python wiki_links.py"""
import base64, collections, csv, json, os, re, sqlite3, struct, zlib
import released
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
MAPS = [11, 12, 13, 14, 17, 19, 21, 23]; COINS = [11, 12, 13, 14, 18, 19, 21, 22]; TIERS = ['Blackiron', 'Bronze', 'Silver', 'Gold', 'Saint', 'Legend', 'Angel', 'Godtouched1']      # the class tier of each island, in order
con = sqlite3.connect('file:' + released.path('data/sxs_public.db') + '?mode=ro', uri=True)
rd = lambda p: json.load(open(released.path(p), encoding='utf-8')); cs = lambda p: list(csv.DictReader(open(released.path(p), encoding='utf-8-sig')))
KEYS = rd('data/text/resolved_keys.json')['keys']; js = lambda s, e='[]': json.loads(s or e)
GAME = {(r['group'], r['file_name']): r['game_name'] for r in cs('data/game_names.csv')}


def text(key):
    """The English the game prints for a key, tags removed, or None."""
    t = (KEYS.get(key) or {}).get('5eaa2fd3')
    if not t or t.startswith('DNT'): return None
    return clean(t)


def clean(t):
    return re.sub(r'[ \t]+', ' ', re.sub(r'<[^>]*>', '', t.replace('<line-height=150%>\n</line-height>', '\n'))).strip()


def linked(i, terms):
    """A skill's description with the words the game itself explains marked: \ue000word\ue001n\ue002, n counting into terms {(name, words): n}."""
    t = (KEYS.get(f'item_{i}_func_desc') or {}).get('5eaa2fd3')
    if not t or t.startswith('DNT'): return None
    ids = [re.search(r'EntryId:(\d+)', x) for x in js(con.execute('select HyperLinkDatas from TbSkillInfo where ClassId=?', (i,)).fetchone()[0])] if con.execute('select 1 from TbSkillInfo where ClassId=?', (i,)).fetchone() else []
    def mark(m):
        e = ids[int(m[1])] if int(m[1]) < len(ids) else None; n, w = (text(f'entry_{e[1]}_name'), text(f'entry_{e[1]}_desc')) if e else (None, None)
        return f'\ue000{m[2]}\ue001{terms.setdefault((n, w), len(terms))}\ue002' if n and w and '{' not in w else m[2]
    return clean(re.sub(r'<link=(\d+)>(.*?)</link>', mark, t, flags=re.S))


# where a table's rewards come from, in the game's words. Paid packs stay out on purpose
WAY = {'TbHangUpRewardInfo': 'AFK Rewards', 'TbDailyDungeonMapGroupInfo': 'Daily Dungeon', 'TbDailyDungeonRoomInfo': 'Daily Dungeon', 'TbAchievementRawInfo': 'Achievements', 'TbBattlePassLevelInfo': 'Battle Pass',
       'TbTaskInfo': 'Quests and commissions', 'TbSevenDayTaskScoreRewardInfo': 'Seven-day tasks', 'TbStageInfo': 'Stage clears', 'TbNpcDialogueInfo': 'Talking to characters', 'TbNpcAdventureTravelInfo': 'Companion travel',
       'TbFreedomProfessionAwardInfo': 'Class promotion', 'TbMopUpMaterialInfo': 'Mines', 'TbDomainTeamChallengePlanesAwardInfo': 'Domain Team Challenge', 'TbItemPieceMergeInfo': 'Its own shards', 'TbDemonKingTopInfo': 'Demon King ranking',
       'TbMailSendTimerInfo': 'Mail', 'TbLegionFightResultAwardInfo': 'Guild battles', 'TbLegionMapHangUpInfo': 'Guild', 'TbHomeRandomRewardGroupInfo': 'Your home', 'TbTreasureGachaInfo': 'Relic wish', 'TbGachaInfo': 'Wishes',
       **{t: 'Events' for t in ('TbActivitySignDaysInfo', 'TbActivityFestivalStageInfo', 'TbActivityFestivalBossLayerInfo', 'TbActivityFestivalCollectInfo', 'TbActivityMinigameJigsawInfo', 'TbActivityMatch3GameStageInfo', 'TbActivityJumpGameStageInfo',
                               'TbActivityPuzzleInfo', 'TbActivityMiniGameScoreInfo', 'TbActivityDomainBossInfo', 'TbActivityDomainBossDifficultyInfo', 'TbBingoActivityInfo', 'TbBingoActivityLineInfo', 'TbBingoActivityGridInfo', 'TbWheelRewardInfo',
                               'TbStepAwardInfo', 'TbSpecialGachaAwardGroupInfo', 'TbActivitySpecialGachaInfo', 'TbDigSandSpecialGachaInfo', 'TbGeneralActivityShopInfo', 'TbScratchCardActivityRewardInfo', 'TbJointStrikePhaseInfo', 'TbAnniversaryMapBuildInfo')}}
WAY.update({t: 'Paid packs' for t in ('TbAccumulatedPayAwardInfo', 'TbActivityPrePayGiftInfo', 'TbWeeklyPayGiftInfo', 'TbActivityPayGiftInfo', 'TbLimitedTimeGiftPayItemInfo', 'TbWebPayGiftInfo', 'TbFirstPayAwardInfo')})
WAY.update({t: 'Events' for t in ('TbLuckyTemplateInfo', 'TbLuckySpecialGachaInfo', 'TbActivityComebackShopInfo')})
FLOWS = con.execute("select item_id, source_table, row_id, note from item_flows where role in ('reward','drop','shop_good')").fetchall()
# the released database still holds the ledger's false rows (facts WK011): amounts that were read as reward pools
FALSE = {tuple(x.split('.')) for x in ('TbAccumulatedPayAwardInfo.CoreAward', 'TbActivityAppearanceGiftInfo.AwardDict', 'TbActivityGrowthFundRewardInfo.Rewards', 'TbStagePartInfoLegionBoss.FirstPassReward', 'TbChestInfo.OptionalRewards',
                                      'TbSeasonSignAwardInfo.Rewards', 'TbBingoActivityInfo.RoundAwardDict', 'TbFirstPayAwardInfo.FirstAwardItems', 'TbDailyRewardInfo.Reward', 'TbFreedomProfessionAwardInfo.AwardItem', 'TbActivityPiggyBankLevelInfo.RewardDict')}
FLOWS = [r for r in FLOWS if not (' via rule ' in (r[3] or '') and (r[1], r[3].split(' via ')[0].split('.')[0]) in FALSE)]
POOL = {i: js(l) for i, l in con.execute('select Id, IdList from TbRandomRewardInfo') if js(l)}
INPOOL = collections.defaultdict(set)
for p, l in POOL.items():
    for i in l: INPOOL[i].add(p)
# ledger fault: how many you get from a pick-one chest was read as a reward rule (EXP, Battle Essence); those lines are not real
NOTREAL = {(int(r), i) for i, t, r, n in FLOWS if t == 'TbChestInfo' and (n or '').startswith('OptionalRewards via rule')}
_direct = collections.defaultdict(set)
for i, t, r, n in FLOWS:
    if t in WAY: _direct[i].add(WAY[t])


def ways(i):
    """Every place that gives an item, straight or through a pool it is drawn from."""
    out = set(_direct.get(i, ()))
    for p in INPOOL.get(i, ()): out |= _direct.get(p, set())
    return out


def gear_found(ids):
    """-> {gear: {place: set(islands)}}. A pool is drawn per rank or per dungeon; both say which island the piece belongs to."""
    sub = {}
    for c, t in con.execute('select ClassId, Condition from TbConditionInfo'):
        m = re.search(r'"SubRank":"(\w+)"', t or '')
        if m: sub[c] = m[1]
    isle = lambda s: next((k for k, t in enumerate(TIERS) if s and s.startswith(t)), None)
    grade = {}                                                          # reward rule -> island of its Daily Dungeon, by the highest level it drops
    caps = [40, 70, 100, 130, 160, 190, 220, 250]
    for lv, rules in con.execute('select DifficultyEquipDropLevelDict, DifficultyGradeAndRewardRulesDict from TbDailyDungeonMapGroupInfo'):
        top = max(x for v in js(lv, '{}').values() for x in v); k = next((n for n, c in enumerate(caps) if top <= c), None)          # above the last cap: an island the hub does not draw yet
        for g in js(rules, '{}').values():
            for l in g.values():
                for r in l: grade.setdefault(r, set()).add(k)
    CHEST = {716: 'Treasure Chest (S)', 725: 'Treasure Chest (M)', 738: 'Treasure Chest (L)', 748: 'Treasure Chest (XL)', 11100: 'AFK Rewards'}
    assert all(text(k) == v for k, v in (('entity_8200_name', CHEST[716]), ('entity_5014_name', CHEST[725]), ('entity_5013_name', CHEST[738]), ('entity_5012_name', CHEST[748]), ('MessagePush_HangUp_SettingName', CHEST[11100])))
    out = collections.defaultdict(lambda: collections.defaultdict(set))
    for r, cond, pc, l, w in con.execute('select Id, Condition, Percent, IdList, WeightList from TbRewardRuleInfo'):
        if r not in CHEST and r not in grade: continue
        c = js(cond, '{}'); s = c.get('SubRank') or next((sub[x] for x in c.get('Ids', []) if x in sub), None)
        at = {isle(s)} if r in CHEST else grade[r]
        for x, wt in zip(js(l), js(w) or [1] * 99):
            if not wt or not pc: continue
            for i in POOL.get(x, [x]):
                if i in ids: out[i][CHEST.get(r, 'Daily Dungeon')] |= {a for a in at if a is not None}
    for i, t, r, n in FLOWS:
        if i in ids and t == 'TbFreedomProfessionAwardInfo': out[i]['Class promotion']
    return out


def monsters():
    """-> {name: dict(ids, icon, drops, at={(map, region): how many}, weak, resist)}; one entry per in-game name."""
    M = json.load(open(os.path.join(HERE, 'out', 'mapref', 'MAPS.json'), encoding='utf-8')); ent = sqlite3.connect('file:' + os.path.join(ROOT, 'data', 'entities', 'entities.db').replace('\\', '/') + '?mode=ro', uri=True)
    wave = {i: [y for x in js(w) for y in x] for i, w in con.execute('select Id, WaveMonsterIds from TbStageInfo')}
    icon = {i: str(k) for i, k in con.execute('select Id, IconId from TbMonsterInfo')}; kind = dict(con.execute('select Id, MonsterType from TbMonsterInfo')); at = collections.defaultdict(collections.Counter)
    stage = {i: (a, g) for i, a, g in con.execute('select Id, MonsterAwardGroupId, MonsterGroupNo from TbStageInfo')}; used = collections.defaultdict(set)    # the reward group and variant a map fight takes
    for m in MAPS:
        mp = M[str(m)]; w, h = mp['w'], mp['h']; raw = zlib.decompress(base64.b64decode(mp['grid'])); g = struct.unpack('<%dH' % (len(raw) // 2), raw); ids = {int(i): r['id'] for i, r in mp['regions'].items()}; y0 = mp['gh'] - mp['y0'] - h
        for x, y, st in ent.execute("select x, y, stage_ids from placement where map=? and stage_ids not in ('', '[]')", (m,)):
            px, py = int(x - mp['x0']), int(mp['gh'] - y - 1 - y0)
            near = next((g[(py + b) * w + px + a] for d in range(5) for a in range(-d, d + 1) for b in range(-d, d + 1) if 0 <= px + a < w and 0 <= py + b < h and g[(py + b) * w + px + a]), None)
            for s in re.findall(r'\d+', st):
                for i in wave.get(int(s), []):
                    if near: at[i][(m, ids[near])] += 1; used[i].add(stage[int(s)])
    drop = collections.defaultdict(set)
    for i, t, r, n in FLOWS:
        if t == 'TbMonsterRewardInfo' and i not in POOL: drop[int(r.split('/')[1])].add(i)
    card = {}
    for r in csv.DictReader(open(released.path('data/monster_resistances.csv'), encoding='utf-8-sig')):          # only what the monster's own card says
        if r['card']: card[int(r['monster_id'])] = r
    out = {}
    for i in at:
        n = text(f'monster_{i}')
        if not n: continue
        e = out.setdefault(n, dict(ids=[], icon=None, drops=set(), at=collections.Counter(), weak='', resist='', kind=set(), used=set())); e['ids'].append(i); e['used'] |= {(i, a, g) for a, g in used[i]}; e['drops'] |= drop[i]; e['at'] += at[i]; e['kind'].add(kind.get(i))
        if not e['icon'] and os.path.exists(os.path.join(ROOT, 'data', 'icons', 'monsters', icon.get(i, '') + '.png')): e['icon'] = icon[i]
        if i in card: e['weak'], e['resist'], e['immune'], e['hits'] = (card[i][k].replace(' ', ', ') for k in ('weak_to', 'resists', 'immune_to', 'attacks_with'))
    return out


def monster_skills(used):
    """-> [(skill, passive)] of the variants these fights take, in the table's order."""
    out = {}
    for i, _, g in sorted(used):
        for a, p in con.execute('select ActiveSkills, PassiveSkills from TbMonsterGroupInfo where MonsterId=? and GroupNo=?', (i, g)):
            for s, passive in [(s, False) for s in js(a)] + [(s, True) for s in js(p)]: out.setdefault(s, passive)
    return list(out.items())


def monster_drops(used, maps):
    """-> {item: note} from the reward rules of these fights: a fixed count or a fixed chance is written, anything drawn is only named."""
    out = {}
    for i, a, _ in sorted(used):
        for (rules,) in con.execute('select RuleIds from TbMonsterRewardInfo where GroupId=? and MonsterId=?', (a, i)):
            for r in js(rules):
                for cond, pc, l, w, c, rank in con.execute('select Condition, Percent, IdList, WeightList, CountList, SubRankCountId from TbRewardRuleInfo where Id=?', (r,)):
                    k = js(cond, '{}') or {}
                    if not pc or (k and k.get('MapGroupId') not in maps): continue
                    l, c = js(l), js(c or '[]') or []
                    for x in l:
                        note = ''
                        if len(l) == 1 and x not in POOL:
                            note = f'{pc * 100:g}%' if pc < 1 else f'×{c[0]}' if c and c[0] > 1 and not (rank and js(rank)) else ''
                        for t in POOL.get(x, [x]): out.setdefault(t, note)
    return out


def clear_pay(public=False):
    """-> {(map, region): [things that give XP, {item: how many}, region rank, items whose amount is not certain]}: what clearing a region once pays.
    Every one-time object and fight. An amount is certain only when nothing about it is chance, a range, a condition or a rank multiplier. Nodes that grow back are left out."""
    M = json.load(open(os.path.join(HERE, 'out', 'mapref', 'MAPS.json'), encoding='utf-8')); ent = sqlite3.connect('file:' + os.path.join(ROOT, 'data', 'entities', 'entities.db').replace('\\', '/') + '?mode=ro', uri=True)
    ranks = ['None', 'Norank'] + [t + n for t in TIERS[:7] for n in '123'] + [f'Godtouched{a}_{b}' for a in '123' for b in '123']; mult = js(con.execute('select Nums from TbLevelNumber where Id=6').fetchone()[0])
    tap = {r['class_id']: r['stage_type'] for r in cs('data/entities/entity_caps.csv')}; byclass, bystage = collections.defaultdict(list), collections.defaultdict(list)
    for r in cs('data/entities/entity_rewards.csv'):
        if r['source'] == 'class_rule': byclass[int(r['class_id'])].append(r)
        elif r['source'] in ('stage', 'stage_monster') and r['extra'].startswith('stage '): bystage[int(r['class_id']), int(r['extra'].split()[1])].append(r)
    sub = {(m, r): s for m, r, s in con.execute('select ClassId, Region, SubRank from TbMapRegionInfo')}; out = {}
    for m in MAPS:
        mp = M[str(m)]; w, h = mp['w'], mp['h']; raw = zlib.decompress(base64.b64decode(mp['grid'])); g = struct.unpack('<%dH' % (len(raw) // 2), raw); ids = {int(i): r['id'] for i, r in mp['regions'].items()}; y0 = mp['gh'] - mp['y0'] - h
        for x, y, c, name, st in ent.execute('select x, y, class, name, stage_ids from placement where map=? and x is not null', (m,)):
            px, py = int(x - mp['x0']), int(mp['gh'] - y - 1 - y0); at = g[py * w + px] if 0 <= px < w and 0 <= py < h else 0
            sids = re.findall(r'\d+', st or ''); sid = int(sids[0]) if sids else 0; fight = sid and c in (5001, 5002, 5003, 5004, 5005, 5006, 8600, 8601, 8602, 8606, 5013, 5014, 5015, 6026, 6320, 6321)
            obj = 8000 <= c < 9000 and c not in (8601, 8602, 8606) and not tap.get(str(c), '').startswith(('Tap', 'Touch'))
            if not at or not (fight or obj): continue
            grows = '公' in (name or '')
            if grows and not public: continue
            key = (m, ids[at]); rank = ranks.index(sub[key]); o = out.setdefault(key, [0, collections.Counter(), sub[key], set()]); o[0] += not grows
            for r in byclass[c] + (bystage[c, sid] if sid else []):
                cond = js(r['condition'], '{}') if r['condition'] else {}
                if not r['item_id'] or (cond and cond.get('MapGroupId') != m): continue
                try: v = float(r['prob']) * float(r['count'])
                except ValueError: continue
                if float(r['prob']) < 1 or (r['roll_min'] and r['roll_max'] and r['roll_min'] != r['roll_max']) or 'subrank' in r['mult'] or any(b for a, b in cond.items() if a != 'MapGroupId'):
                    o[3].add(int(r['item_id']))
                if r['roll_min'] and r['roll_max']: v *= (float(r['roll_min']) + float(r['roll_max'])) / 2
                o[1][int(r['item_id'])] += v * (mult[min(rank, len(mult) - 1)] if 'subrank:6' in r['mult'] else 1)
    return out


def island_shops():
    """-> [(island, shop level, item, count, coin, price, stock)]"""
    fixed = {i: js(l) for i, l in con.execute('select Id, FixedGoodsList from TbShopInfo')}; good = {r[0]: r[1:] for r in con.execute('select Id, ItemId, Count, Currency, OriginalPrice, Inventory from TbShopGoodsInfo')}
    return [(MAPS.index(m), lv, *good[g]) for m, lv, s in ((int(r['map_id']), int(r['level']), int(r['shop_id'])) for r in cs('data/kingdom_shops.csv')) for g in fixed.get(s, []) if g in good]


def promotions():
    """-> {item: [(rank name, how many)]}: what a rank up asks for, on the released islands."""
    out = collections.defaultdict(list)
    for s, it in con.execute('select SubRank, Items from TbPlayerSubRankInfo'):
        if any(s.startswith(t) for t in TIERS):
            for i, n in js(it, '{}').items(): out[int(i)].append((GAME[('rank', s)], n))
    return out


def skills(ids):
    """-> {skill: dict(cd, tags, fx)}, {effect: (name, words)}"""
    cd = {i: js(p, '{}').get('CD', 0) // 10000 for i, p in con.execute('select EntityId, PropFactors from TbEntityProp')}; S, F = {}, {}
    cls = collections.defaultdict(list)
    for p, r, l in con.execute('select Profession, Rank, Skills from TbProfessionBaseInfo order by Rank'):
        for i in js(l):
            if ('class', p) in GAME: cls[i].append(GAME[('class', p)])
    for i, e, d, tags in con.execute('select ClassId, EcEntityId, HyperLinkDatas, Tags from TbSkillInfo'):
        if i not in ids: continue
        fx = []
        for x in re.findall(r'EntryId:(\d+)', d or ''):
            n, w = text(f'entry_{x}_name'), text(f'entry_{x}_desc')
            if n and w and '{' not in w: F.setdefault(n, w); fx.append(n)
        S[i] = dict(cd=cd.get(e, 0), tags=[t for t in (text('ui_skill_tag_' + x) for x in js(tags)) if t], fx=list(dict.fromkeys(fx)), cls=cls.get(i, []))
    return S, F


def gear_stats():
    """-> f(gear id, level) = (main stat, value, second stats): the game's own sum, without upgrades (CalcEquipMainProps, as in setup_details.py)."""
    info = {r[0]: r[1:] for r in con.execute('select ClassId, MainPropType, MainPropId, MainRankPropId from TbEquipInfo')}; want = {str(x) for r in info.values() for x in r[1:]}; C = {}
    for l in open(released.path('data/level_props.csv'), encoding='utf-8'):
        a = l.split(',')
        if a[0] in want: C.setdefault((a[0], a[1]), {})[a[2]] = int(a[3])
    def f(i, lv):
        p, c, r = info[i]; b = C.get((str(c), str(lv)), {}).get(p)
        return b and int(b * (1 + C.get((str(r), '1'), {}).get(p, 0) / 1e4))
    return f


if __name__ == '__main__':
    E = {e['key']: e for e in json.load(open(os.path.join(ROOT, 'data', 'wiki', 'public', 'entities.json'), encoding='utf-8'))}
    G = {int(k[5:]) for k, e in E.items() if e['kind'] == 'gear'}; f = gear_found(G); left = G - set(f)
    print('gear with a place:', len(f), 'of', len(G), collections.Counter(p for v in f.values() for p in v)); print('left', collections.Counter(E[f'item:{i}']['quality'] for i in left), [E[f'item:{i}']['name'] for i in left][:8])
    M = monsters(); print('monsters', len(M), 'no picture', [n for n, e in M.items() if not e['icon']][:9], sum(bool(e['drops']) for e in M.values()), 'with drops', sum(bool(e['weak']) for e in M.values()), 'with a weakness')
    print('island shop lines', len(island_shops())); print('promotion items', len(promotions())); S, F = skills({int(k[5:]) for k, e in E.items() if e['kind'] == 'skill'}); print('skills', len(S), 'effects', len(F), 'with class', sum(bool(s['cls']) for s in S.values()), collections.Counter(c for s in S.values() for c in s['cls']))
    print('tags', collections.Counter(t for s in S.values() for t in s['tags']), 'cooldowns', collections.Counter(s['cd'] for s in S.values())); g = gear_stats(); print('main stat', g(20039, 100), g(20051, 130))
    for k in ('gear', 'gear_shard', 'gem', 'material', 'currency', 'dish', 'skill', 'pet', 'recipe', 'chest'): l = [e for e in E.values() if e['kind'] == k]; print(k, len(l), 'no source before', sum(not e['sources'] for e in l), 'now', sum(not e['sources'] and not ways(int(e['key'][5:])) for e in l))
