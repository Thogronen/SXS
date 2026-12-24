r"""Build data\shop_wiki.db (the shop 'wiki') from data\shop_value.csv, data\shop_by_rank.csv and the facts below.
Run order: python scripts\shop_value.py ; python scripts\shop_rank_table.py ; python scripts\shop_wiki.py
Query it with: python scripts\shop_q.py <command>   (see its --help)
Labels: T table-verified, C code-verified, M user-measured, F forum (unverified), U unverified / inference.
"""
import csv, os, sqlite3

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = lambda *p: os.path.join(ROOT, 'data', *p)
out = D('shop_wiki.db')
if os.path.exists(out): os.remove(out)
db = sqlite3.connect(out)

def num(v):
    if v is None or v == '': return None
    try: return float(v) if ('.' in v or 'e' in v.lower()) else int(v)
    except ValueError: return v

def load(name, csvfile, extra=None):
    rows = list(csv.DictReader(open(D(csvfile), encoding='utf-8-sig')))
    cols = list(rows[0].keys()) + list((extra or {}).keys())
    db.execute(f'create table {name} (' + ','.join(f'"{c}"' for c in cols) + ')')
    for r in rows:
        r = dict(r); r.update(extra or {})
        db.execute(f'insert into {name} values (' + ','.join('?' * len(cols)) + ')', [num(r[c]) if isinstance(r[c], str) else r[c] for c in cols])
    return len(rows)

n1 = load('offers', 'shop_value.csv', {'for_rank': 'Elite I (Bronze1)'})
n2 = load('rank_table', 'shop_by_rank.csv')

db.executescript("""
create table rank_names (table_name, in_game_name, multiplier, stamina_R, note);
create table measurements (what, value, unit, rank, level, status, note);
create table rules (id, topic, rule, status, source);
create table assumptions (id, assumption, status, effect_if_wrong);
""")
mult = {r[0]: r[1] for r in db.execute('select rank, multiplier from rank_table')}
names = {'Norank': 'No Rank', 'Blackiron': 'Apprentice', 'Bronze': 'Elite', 'Silver': 'Expert', 'Gold': 'Champion', 'Saint': 'Master', 'Legend': 'Paragon', 'Angel': 'Saint'}
rom = {'1': 'I', '2': 'II', '3': 'III'}
for r, m in mult.items():
    base = next((k for k in names if r.startswith(k)), None)
    g = (names[base] + ' ' + rom[r[-1]]) if base else ('Ethereal ' + rom[r[-1]])
    db.execute('insert into rank_names values (?,?,?,?,?)', (r, g, m, round(240 * m), 'stamina value = 240 x multiplier Rolla (T, E008)'))

M = [
 ('Raw Ore realm, one tool hit', 268, 'ore', 'Elite I', 42, 'M', 'table per attack 8 ore x 3.35 = 26.8; hit is about 10 attacks (label, not a game term)'),
 ('Rolla realm, one tool hit', 2680, 'Rolla', 'Elite I', 42, 'M', '80 Rolla x 3.35 = 268 per attack'),
 ('Battle Essence realm, one tool hit', 536, 'BE', 'Elite I', 42, 'M', '10 BE x 3.35 = 33.5 per attack; 16 attacks, or 10.7 at 15 BE (big gnolls)'),
 ('Chrono Sand realm, one tool hit', 257, 'sand', 'Elite I', 42, 'M', '7 sand x 3.35 = 23.5 per attack; about 11 attacks'),
 ('Stamina tap, iron (stamina hit)', 428, 'ore', 'Elite I', 41, 'M', 'table predicts 402 (12 x 10 x 3.35); earlier mislabelled as a realm hit'),
]
db.executemany('insert into measurements values (?,?,?,?,?,?,?)', M)

R = [
 ('R12', 'tools', 'A banked tool pays at the rank of USE. Against spending the same Dawnium on something consumed now at Elite I, break-even at Expert III use is about 2.3x: ore/Rolla 184, sand 212, Battle Essence 294 D. Against buying at that later rank it is unchanged (80/80/92/128); buy now because cheap packs expire daily', 'M+T', 'section 18'),
 ('R01', 'currency', '1 Dawnium = 207.5 Rolla at the shop sticker rate (Elite I); stamina list price 4.8 Dawnium', 'T', 'TbItemInfo.Price, TbShopGoodsInfo'),
 ('R02', 'currency', '1 stamina = 804 Rolla-equivalent at Elite I (240 x 3.35); scales with rank multiplier', 'T', 'E008, TbLevelNumber 6'),
 ('R03', 'discounts', 'Shop discount = random pick from the good\'s PriceOffList; Vault stamina [0] = free; Vault Stellatie [0.5]; tools [0.4,0.5,0.6]', 'T/C', 'TbShopGoodsPriceOffInfo, ShopGoodsPriceOffInfoParser'),
 ('R04', 'tools', 'Tool pack (5) is worth buying while price in Dawnium <= break-even: ore 80, Rolla 80, sand 92, Battle Essence 128 (Elite I)', 'M+T', 'section 13 of notes/shop_value.md'),
 ('R05', 'tools', 'Realm reward rules use the same sub-rank multiplier (table 6) as taps and kills; a banked tool pays the multiplier of the rank at use (Elite I 3.35, Expert III 7.7, Champion I 10)', 'T', 'TbRewardRuleInfo 13100.. SubRankCountId [6]'),
 ('R06', 'tools', 'Tools never expire and have no count limit; cheap packs are perishable (Vault stock 1, quick-buy ladder per day: 60,60,100,100,150,150,200,200,250,300...)', 'T', 'TbItemInfo, TbQuickBuyInfo'),
 ('R07', 'tools', 'Hoard banked tools toward the season-end rank (forum and the table agree); buy only cheap packs daily; Quick mop-up unlocks after entering map 14 (Dragon Country, about day 47)', 'T/F', 'TbFunctionLimitInfo QuickMopUp, forum_crosscheck.md'),
 ('R08', 'refresh', 'General shop (Rolla): refresh while next refresh cost (stamina) < expected saving of a new roll (about 6-8 stamina). Worth it: Elite 1, Expert 2, Champion 3, Master 5, Paragon 6, Saint 7. Needs spare Rolla for the bundles', 'T+sim', 'data/shop_by_rank.csv'),
 ('R09', 'stellatie', 'Stellatie sources by cost: Vault 50 D (1 day in 3), merchant 50 or 80 D, Rolla shop 30-50% of 20,750 R (about 1 day in 10), Fatum Sigil 100, Legion/arena/kingdom tokens (free)', 'T', 'section 2 and facts S007'),
 ('R10', 'season', 'Season 1 = server days 12-46; score weights level 100, equipment 38, relic 57, skill 13, pet 14; season currency = score/100 + 10; bless levels reset at the end', 'T', 'TbAstrologicalSeasonConfig, progression.md'),
 ('R11', 'quest scroll', 'Quest Scroll (item 117) adds one delegate order (TbGameSettings DelegateTaskAddCountItemId). Expected sticker value about 135 D across all order groups, about 87-91 D for the common groups (90% weight); price 96 D mean: roughly break-even, buy only if you want order rewards (its 120 affinity is only 21-33 rating, section 21)', 'T+U', 'scratch estimate, section 19'),
 ('R13', 'affinity', 'Partner affinity adds to your own stats. Gift affinity: journal x2, preferred category x1.25, else x1; 160/800/2400 for 30/150/450 D sticker. Elite I cap level 50. Preferred gift at mean Vault price: about 230 rating per 100 D on a Special partner, 145 on Common. Never recycle a gift', 'T+C, percent part U', 'notes/shop_value.md section 21'),
 ('R12', 'sinks', 'Value per Dawnium (sticker D received / D paid): guild donation at 20 D 3.0x; Vault Stellatie 2.0x; cheap tool packs 1.3-3x; premium battle pass level 1.3x or more (mean 3x); Hard grade S dungeon entry 1.4x; arena 10 D ticket 1-2x; Quick-buy Stellatie 1.0x; Bond Trinket at 160 D 0.7x; missed delegate order 2.5x or more with tools or Stellatie; Normal dungeon 0.9x; guild rental and repeat tickets below 1x', 'T+U', 'notes/shop_value.md section 17'),
]
db.executemany('insert into rules values (?,?,?,?,?)', R)

A = [
 ('A01', 'Tool hit amounts measured once per realm at Elite I, level 42', 'M', 'tool break-even prices move if hits change; re-read after every rank-up or gear change'),
 ('A02', 'Reward per attack x3.35 also applies to realm rewards (table says so; hits are about 10x the per-attack amount, unexplained)', 'T + unexplained factor', 'tool value'),
 ('A03', 'Shop rolls (which goods appear) come from my simulation of the group rules, not live data', 'U', 'appearance odds and refresh value'),
 ('A04', 'Dawnium valued at 4.8 D per stamina (game list price); opportunity cost may be lower for players with spare Dawnium', 'T for the price, U for the use', 'break-even prices'),
 ('A05', 'Dawnium income 437/day = 170 dailies + 200 pass + 27 weekly + 40 arena; 237 without the pass', 'T + U', 'shares of daily Dawnium'),
 ('A06', 'Forum digit patterns (6446 etc.) = purchases per realm per day, costs 60/120/220/320 for 1-4 purchases (user-confirmed unit); realm order unknown', 'M', 'none for our rules'),
 ('A07', 'Stamina banks to 1200 by items; passive regen stops at 300 (user), the game table shows MaxCount 300', 'M', 'stamina vs tool asymmetry'),
 ('A08', 'Quick mop-up not available until map 14; effect on hit size unknown', 'T for the unlock, U for the effect', 'none now'),
 ('A09', 'Every combat room in a daily dungeon drops its ore (the table calls it a surprise award); arena 10 tokens = 1 D sticker; guild token = 0.2 D (Stellatie 500); guild hang-up settles every 60 s', 'U', 'dungeon, arena and guild verdicts'),
]
db.executemany('insert into assumptions values (?,?,?,?)', A)

# --- eligibility for the user's rank and open maps (Elite I, maps 11 and 12 open) ---
RANKS = ['Norank','Blackiron1','Blackiron2','Blackiron3','Bronze1','Bronze2','Bronze3','Silver1','Silver2','Silver3','Gold1','Gold2','Gold3','Saint1','Saint2','Saint3','Legend1','Legend2','Legend3','Angel1','Angel2','Angel3','Godtouched1_1','Godtouched1_2','Godtouched1_3']
USER_RANK, OPEN_MAPS = 'Bronze1', {11, 12}
def eligible(av):
    if not av: return 1
    if av.startswith('MapClassId='): return int(int(av.split('=')[1]) in OPEN_MAPS)
    if av.startswith('From='):
        f, t = av[5:].split(',To=')
        try: return int(RANKS.index(f) <= RANKS.index(USER_RANK) <= RANKS.index(t))
        except ValueError: return 1   # truncated rank name in the CSV: keep, flagged by availability text
    return 1
db.execute('alter table offers add column eligible_now')
for oid, shop, av in db.execute('select rowid, shop, availability from offers').fetchall():
    db.execute('update offers set eligible_now=? where rowid=?', (eligible(av), oid))

db.executescript("""
create table dawnium_income (source, amount_D, period, per_day_D, status, source_note);
create table dawnium_sinks (sink, cost_D, limit_per_period, what_you_get, value_S, value_R, verdict, status, source_note);
create table daily_plan (step, action, cost_D, when_to_do, why, status);
create view v_buy as
  select shop, item, count, currency, expected_price, appear_prob_per_day, verdict, reason, status
  from offers where verdict in ('BUY ALWAYS','BUY IF') and eligible_now=1 order by verdict, appear_prob_per_day desc;
create view v_skip as
  select shop, item, count, currency, expected_price, reason from offers where verdict='SKIP' and eligible_now=1;
""")
INC = [
 ('Daily tasks (11, level/map gated)', 170, 'day', 170, 'T', 'dawnium_income.md; 7007/7009/7010 level gated, 7005/7011/7012 map gated'),
 ('Monthly Pass daily award', 200, 'day', 200, 'T (cadence unverified)', 'TbPeriodicCardPayInfo PeriodicDuration 1'),
 ('Weekly tasks (5)', 190, 'week', 27, 'T', 'dawnium_income.md'),
 ('Arena daily award (rank 5000)', 40, 'day', 40, 'T', 'arena rank table; unlocks level 40; higher ranks pay up to 200'),
 ('Main quest chain (one-time)', 21300, 'once', None, 'T', 'dawnium_income.md'),
 ('Seven-day tasks (one-time)', 8890, 'once', None, 'T', 'dawnium_income.md'),
]
db.executemany('insert into dawnium_income values (?,?,?,?,?,?)', INC)
# value_S / value_R = value of ONE purchase at Elite I: 1 S = 804 R; D-priced items at 4.8 D per S, R-priced items at R/804. Sticker (TbItemInfo.Price) unless noted.
SNK = [
 ('Vault stamina x30', 0, '1/day', '30 stamina (free)', 30, 24120, 'BUY ALWAYS', 'T+C', 'PriceOff [0]'),
 ('Vault Stellatie x2', 100, '1/day, 1 day in 3', '2 Stellatie', 41.7, 33500, 'BUY ALWAYS', 'T', 'section 2'),
 ('Vault tool pack x5 (40-60 D)', 50, '1/day per kind, 2 kinds a day', '5 tools', '16.7-26.7', '13400-21440', 'BUY ALWAYS (Worn Knuckles best)', 'M+T', 'section 13'),
 ('Quick-buy tool pack, tier 1 (60 D)', 60, '2/day per kind', 'same pack', '16.7-26.7', '13400-21440', 'BUY IF (Worn Knuckles first)', 'M+T', 'section 13'),
 ('Quick-buy tool pack, tier 2 (100 D)', 100, '2/day per kind', 'same pack', '16.7-26.7', '13400-21440', 'BUY IF banked for Expert or later and Dawnium is spare (break-even rises with the rank at use)', 'M+T', 'section 18'),
 ('Quick-buy Rolla, tier 1 (30 D)', 30, '5/day', '5,025 Rolla', 6.25, 5025, 'BUY IF Rolla blocks promotion', 'T', 'section 3'),
 ('Quick-buy Stellatie', 100, 'unlimited', '1 Stellatie', 20.8, 16750, 'BUY IF no cheaper source (Vault 50, Rolla shop, Fatum Sigil)', 'T', 'TbQuickBuyInfo'),
 ('Quick-buy Bond Trinket (also Vault 80 D, Rolla shop, task 7009)', 160, 'unlimited (level 41+)', '1 Fantomon draw (chest 6003): 0.8% legendary, 5% epic, 15% legendary shards x3, 9% epic shards x3, 66% materials, 4.2% Summon Crystal; no pity tier', 'about 24', 'about 19400', 'SKIP (keep the free daily one; Vault 80 D only if you want Fantomons and D is spare)', 'T odds, U value', 'rules 20400/20401; about 116 D: Fantomons 92, materials 21, crystal 3 (U); season weight pet 14'),
 ('Daily dungeon extra entry 1 (100 D), Hard at grade S', 100, '1 of 2 paid; max 4 a day', 'one reward claim: set piece 7.5% or 12 set shards, plus about 400-500 Raw Ore (4-5 combat rooms x 99) and possible gear drops', 'about 29', 'about 23000', 'BUY IF you get S on Hard and still need this map\'s set; else SKIP', 'T amounts, U room drops every time', 'TbDailyDungeonMapGroupInfo rules 23035, room rule 25004; 100 shards = 1 piece; gear drops, chance unknown, not counted: rare 10, epic 50, legendary 200, Lavaborn piece 600 D each'),
 ('Daily dungeon extra entry 1 (100 D), Normal at grade S or lower', 100, 'same', 'set piece 5% or 8 shards, plus about 270-335 Raw Ore', 'about 19.5', 'about 15700', 'SKIP (about 94 D of sticker value for 100 D)', 'T amounts, U', 'rules 23025, 25003; grade B/D gives less (60/44 D of shards)'),
 ('Daily dungeon extra entry 2 (150 D)', 150, '2nd paid entry', 'same as above', '19.5-29', '15700-23000', 'SKIP', 'T', 'DailyDungeonBuyCostCountList [100,150]'),
 ('Arena ticket, first of the day (10 D)', 10, '8/day: 10,15,20,30,40,60,80,100', '1 attack: 100 Arena Token on a win, 50 on a loss, plus a chance to climb', '2.1-4.2', '1675-3350', 'BUY IF it lifts your rank bracket (a bracket held a week is about 126 D) or you cannot fill the weekly arena stock', 'T', 'ArenaSetting AttackWinCoinReward; free tickets 1 per 5 h up to 20'),
 ('Arena ticket 2 to 8 (15-100 D)', 15, 'same', 'same', '2.1-4.2', '1675-3350', 'BUY IF it moves you up a bracket you can hold early in the week (worth about 126 D a week); else SKIP', 'T, U holding', 'same'),
 ('Arena opponent refresh', 20, 'per use', 'new opponent list', 0, 0, 'SKIP', 'T', 'ArenaSetting BuyRefreshCountCost'),
 ('Battle pass extra level, premium track owned (levels 1-50)', 100, 'per level', 'that level on both tracks', '27 or more', '21800 or more', 'BUY on the LAST day of the pass (premium owned, user 2026-12-15; every level 1-50 is worth 130+ D sticker, mean about 297); never level 51+ (40 D)', 'T rewards, M premium owned', 'TbBattlePassLevelInfo id 1; premium is a separate paid unlock'),
 ('Battle pass extra level, free track only', 100, 'per level', 'mostly 30 D of goods; levels 15, 25, 45 give 10 Epic badges (150 D sticker)', 'about 8 (31 at 15/25/45)', 'about 6500 (25100)', 'not applicable (you own premium)', 'T', 'same'),
 ('Guild implement (tool) rental', 150, '1 day (up to 7 days); level-3 tool 450', '+25% Guild Token (at most +720 a day) and +20% guild gather rate', 'at most 30', 'at most 24100', 'SKIP (at most 144 D of tokens for 150 D, and only with AFK all day; less once the weekly Stellatie is covered)', 'T rates, C settle = 60 s, U token value', '2 tokens per 60 s, 36 h cap; TbLegionMapHangUpToolInfo'),
 ('Guild donation 2nd time (20 D); 1st is free', 20, '1/day (ladder 0,20,50,100,200)', '300 Guild Token, 10 activity, guild resources', 12.5, 10050, 'BUY ALWAYS if in a guild (60 D of tokens for 20 D)', 'T amounts, U value', 'TbLegionDonateInfo; token = 0.2 D via Stellatie 500'),
 ('Guild donation 3rd time (50 D)', 50, '1/day', '300 Guild Token', 12.5, 10050, 'BUY IF short of the 3 weekly guild Stellatie (1,500 tokens) or doing a spend-token task', 'T', 'same; free donations alone give 2,100 a week'),
 ('Guild donation 4th and 5th (100, 200 D)', 100, '1/day each', '300 Guild Token', 12.5, 10050, 'SKIP', 'T', 'same'),
 ('Home visit shop (one random offer a day)', '50-90% of list', '1/day', 'tools 5 (50-90 D) or 10 (100-180), Stellatie 2-3, Covenite 2-3, badges, Trinket, Destiny Fruit', 'tools 16.7-26.7 per 5; Stellatie 20.8 each', 'tools 13400-21440 per 5; Stellatie 16750 each', 'BUY Stellatie at any discount, Knuckles pack at any, Sand pack to 90%, Hammer/Pickaxe to 80%, Covenite at 50%; SKIP badges, Trinket, Destiny Fruit', 'T, U unlock level', 'TbHomeVisitShopGoodsInfo; not in offers table'),
 ('Missed daily dungeon entry (retrieve)', '100 / 150', 'per missed paid entry', 'the unclaimed reward in full', '19.5-29', '15700-23000', 'same verdict as buying the entry', 'T', 'TbAwardRetrieveInfo 9/10'),
 ('Missed delegate order (retrieve)', 40, 'per missed order', 'that order reward: varies, e.g. 4 tool packs, 1 Stellatie, 2 Destiny Fruit or 5 skill shards, plus materials', '20.8-79', '16750-63650', 'BUY IF the order has tools or a Stellatie', 'T rewards, U that it pays in full', 'TbTaskInfo type Delegate; TbAwardRetrieveInfo 14'),
 ('Guild rename card', 1000, 'per use', 'rename', 0, 0, 'SKIP', 'T', 'TbGameSettings'),
 ('Starfall Echo shop refresh', 50, 'up to 200, 5 shards per 50 Echo', 'a new roll only, no item', 0, 0, 'SKIP', 'T', 'section 2'),
 ('Quest Scroll (Vault)', 96, '1/day', 'one extra delegate order (about 87-91 D sticker in the common groups, 135 D average)', 18.5, 14900, 'BUY IF you want the order (about break-even)', 'T+U', 'section 19'),
 ('Affinity gift, Special partner, preferred category (Vault)', '18-30 blue / 90-150 purple', 'shown about 4-5% of days each', 'affinity 200 / 1,000; about 230 rating per 100 D at mean price, permanent', None, None, 'BUY IF 30-40% off and Dawnium is surplus; never at full price', 'T+C, percent part U', 'section 21'),
 ('Affinity gift, Common partner or non-preferred gift', '30 / 150', 'as above', 'about 115-145 rating per 100 D', None, None, 'SKIP (but always give free gifts, never recycle)', 'T+C, percent part U', 'section 21'),
 ('Merchant skills, Stellatie, badges (maps)', None, 'when a merchant appears', 'varies', None, None, 'see offers table', 'T+sim', 'shop_value.csv'),
]
db.executemany('insert into dawnium_sinks values (?,?,?,?,?,?,?,?,?)', SNK)
PLAN = [
 (1, 'Claim Vault stamina (30, free)', 0, 'every day', 'free stamina', 'T'),
 (2, 'Claim the daily tasks and the pass award', 0, 'every day', '170 + 200 Dawnium income', 'T'),
 (3, 'Vault: Worn Knuckles / any tool pack shown at 40-60 D', 50, 'when shown (about half the days)', 'above break-even, hoard the tools toward the season-end rank', 'M+T'),
 (4, 'Vault: Stellatie x2 at 100 D', 100, 'when shown (1 day in 3)', 'half the sticker price', 'T'),
 (5, 'Rolla shop: Stellatie and Rare Chrono Sand when shown', 0, 'when shown (Stellatie about 1 day in 10)', 'costs Rolla, not Dawnium', 'T+sim'),
 (6, 'Quick-buy tier 1: Worn Knuckles pack at 60 D (then the other kinds only if Dawnium is spare)', 60, 'daily, up to 2 per kind', 'only up to the break-even prices', 'M+T'),
 (7, 'Rolla shop: one refresh only if 8-stamina saving is real (spare Rolla)', 0, 'optional', 'Elite 1, Expert 2, Champion 3', 'T+sim'),
 (8, 'Guild: free donation, then the 20 D one; spend tokens on Stellatie first', 20, 'every day, if in a guild', '300 tokens (60 D of value) for 20 D', 'T+U'),
 (9, 'Arena: use free tickets before they cap at 20, early in the week; buy tickets only to climb a bracket', 10, 'optional', 'points build with time at your rank; higher rank pays more D each day', 'T'),
 (10, 'Daily dungeon: one paid entry only if you clear Hard at S and still need set pieces', 100, 'conditional', 'about 138 D of value; second entry never', 'T+U'),
 (11, 'Home visit shop: take a cheap tool pack or Stellatie', 50, 'when offered', 'same break-evens as the Vault', 'T'),
 (12, 'Last day of a battle pass, buy the remaining levels up to 50 (you own premium)', 100, 'once per pass', 'each level 130+ D of value', 'T+U'),
 (13, 'Everything else: save the rest for events, Stellatie when cheap, and the season-end shortlist (relics, equipment, skills)', 0, 'always', 'Dawnium banks with no expiry; keep at least 1,000 (forum)', 'F'),
]
db.executemany('insert into daily_plan values (?,?,?,?,?,?)', PLAN)
db.executescript("""
create view v_daily_spend as
  select round(sum(coalesce(appear_prob_per_day,1) * expected_price),0) as expected_D_per_day
  from offers where currency='Dawnium' and eligible_now=1 and verdict in ('BUY ALWAYS') and shop like 'Vault%';
""")

# ---------------- per-rank master table (everything that changes with rank) ----------------
import json
STAM_DAY = 190          # S per day: 120 passive regen + 30 Vault + 40 from daily tasks 7005/7012 (table values; Growth Acceleration x2 not counted)
FREE_TOOLS = {'ore': 5, 'rolla': 5, 'be': 5, 'sand': 10}   # per day from daily tasks 7001, 7001, 7003, 7005+7012 (T, dawnium_income.md)
HIT_BASE = {'ore': 80, 'rolla': 800, 'be': 160, 'sand': 76.7}   # per-hit amount / multiplier (M: your hits at Elite I, x3.35)
PRICE_R = {'ore': 10, 'rolla': 1, 'be': 8, 'sand': 12}        # shop prices in Rolla (T)
CART_ROLLA_H, CART_ORE_H, CART_SAND_H = 1000, 100, 80        # base per hour (T, TbHangUpRewardInfo; level growth not resolved)
src = sqlite3.connect(D('sxs.db'))
nextrank_cost = {r[0]: (json.loads(r[1]).get('1') if r[1] else None) for r in src.execute('select SubRank, Items from TbPlayerSubRankInfo')}
db.execute('create table rank_plan (in_game_rank, table_name, multiplier, stamina_R, stamina_per_day_S, stamina_day_in_Rolla_eq, free_tool_hits_per_day, free_tools_value_S_per_day, cart_Rolla_per_day_base, cart_ore_per_day_base, promotion_Rolla_to_next_rank, days_to_afford_promotion_stamina_gold, days_to_afford_promotion_free_gold_tools, vault_stellatie_50D_in_S, rolla_shop_stellatie_S_at_mean, refreshes_worth, tool_pack_breakeven_D_ore_rolla_sand_be, buy, skip)')
rows = db.execute('select r.in_game_name, r.table_name, r.multiplier, k.stellatie_S_at_mean_discount, k.refreshes_worth_all_bundles, k.stellatie_R_list from rank_names r join rank_table k on k.rank = r.table_name').fetchall()
for g, tn, m, stelS, refr, stelL in rows:
    if tn == 'Norank': continue
    SR = 240 * m
    gold_day = STAM_DAY * SR                                       # all stamina into gold taps
    hits = sum(FREE_TOOLS.values())
    tool_S = sum(FREE_TOOLS[k] * HIT_BASE[k] * m * PRICE_R[k] for k in FREE_TOOLS) / SR
    gold_tool_day = FREE_TOOLS['rolla'] * HIT_BASE['rolla'] * m
    i = RANKS.index(tn); nxt = nextrank_cost.get(RANKS[i + 1]) if i + 1 < len(RANKS) else None   # Rolla to promote OUT of this rank
    d1 = round(nxt / gold_day, 1) if nxt else None
    d2 = round(nxt / gold_tool_day, 1) if nxt else None
    vS = 50 * 207.5 / 804 * (SR / SR)   # Dawnium to stamina at the 4.8 D/S list rate (rank independent)
    be = {'ore': 80, 'rolla': 80, 'sand': 92, 'be': 128}
    buy = 'Vault stamina (free); Vault Stellatie 50 D; tool packs at or below break-even (hoard); Rolla-shop Stellatie and Rare Chrono Sand when shown; quick-buy Rolla tier 1 only if Rolla blocks promotion'
    skip = 'Quick-buy tool tiers above break-even; Rolla quick-buy tiers 2+; Battle Essence/Chrono Sand/Treats bundles unless a level needs them; NPC gifts (unless 30-40% off for a Special partner and Dawnium is spare), Destiny Fruit, Quest Scroll, cosmetics'
    db.execute('insert into rank_plan values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)', (g, tn, m, round(SR), STAM_DAY, round(gold_day), hits, round(tool_S, 1), CART_ROLLA_H * 24, CART_ORE_H * 24, nxt, d1, d2, round(50 * 4.8 / 4.8 * 207.5 / SR, 1), stelS, refr, '80/80/92/128', buy, skip))
db.commit()

# ---------------- kingdom shops (shops 111-166): offers and coin sources; writes data\kingdom_offers.csv ----------------
import collections
_J = lambda s: json.loads(s) if s else []
ent = sqlite3.connect(D('entities', 'entities.db'))
# map, level group, coin id, coin name, shopkeeper region, region rank, unlock (T: shopkeeper placement + work\cfg\unlock cells; region_requirements.csv)
KINGDOMS = [
 ('Verdantglade', 11, 11, 11, 'Abundance Leaf', 'Drasilgard', 'Apprentice I', 'open (maps 11/12 assumed open)'),
 ('Cinder Ridge', 12, 12, 12, 'Alloy Gear', 'Fortburg', 'Elite I', 'open (maps 11/12 assumed open)'),
 ('Aqualis', 13, 13, 13, 'Shimmer Scale', 'Onsengo', 'Expert II', 'later: map 13'),
 ('Loong Haven', 14, 14, 14, 'Blade Coin', 'Nimbuville', 'Champion I', 'later: map 14'),
 ('Aethyris', 17, 15, 18, 'Aethyrine Crest', 'Unbroken Camp', 'Master I', 'later: map 17, story FirstMeetFreya'),
 ('Harpadia', 19, 155, 19, 'Points', 'Harpadia II', 'Paragon I', 'later: map 19, story BellTowerAfterBattle and level 160'),
 ('Ignis', 21, 159, 21, 'Frostflame Coin', 'Frostflame City', 'Saint I', 'later: map 21'),
 ('Aeperis', 23, 163, 22, 'coin 22 (no English name)', 'region 101', 'Ethereal I', 'later: map 23, story AperixAct3-3'),
]
OPEN_NOW = {11, 12}
db.execute('create table kingdom_shops (kingdom, map_id, coin, shopkeeper_region, region_rank, unlock, level, shop_id, coins_spent_to_unlock, status)')
db.execute('create table kingdom_coins (kingdom, coin, source, amount_min, amount_max, period, status, note)')

rules_x = collections.defaultdict(list)
for i, c, ids, cn, w, pc in src.execute('select Id,Condition,IdList,CountList,WeightList,Percent from TbRewardRuleInfo'):
    rules_x[i].append((_J(c) or {}, _J(ids), _J(cn), _J(w), pc or 0))
def coin_of(rid, mg, coin):
    t = 0
    for cond, ids, cn, w, pc in rules_x.get(rid, []):
        if cond.get('MapGroupId') not in (None, mg): continue
        tw = sum(w) or 1
        t += sum(cn[k] * pc * w[k] / tw for k, it in enumerate(ids) if it == coin and k < len(cn))
    return t
mon = collections.defaultdict(list)
for g, m, r in src.execute('select GroupId,MonsterId,RuleIds from TbMonsterRewardInfo'): mon[(g, m)] += _J(r)
stage = {r[0]: (_J(r[1]), r[2], _J(r[3])) for r in src.execute('select Id,Awards,MonsterAwardGroupId,WaveMonsterIds from TbStageInfo')}
CHEST = {8200: 717, 8201: 726, 8202: 739, 8203: 749}   # chest class -> reward rule (entity_rewards, T)

weights = json.loads(src.execute('select TaskSettings from TbGameSettings').fetchone()[0])['DelegateTaskRefreshWeights']
if isinstance(weights, str): weights = json.loads(weights)
delegate_coin = collections.defaultdict(float)
for tid, a in src.execute("select row_id,sum(amount_min) from item_flows where item_id in (11,12,13,14,18,19,21,22) and source_table='TbTaskInfo' and role='reward' group by row_id,item_id"):
    delegate_coin[int(tid)] += a
grp = collections.defaultdict(list)
for tid, g in src.execute("select ClassId,GroupId from TbTaskInfo where TaskType='Delegate'"): grp[g].append(delegate_coin.get(tid, 0))

coin_total = {}
for idx, (k, mid, lg, coin, cname, region, rrank, unlock) in enumerate(KINGDOMS):
    for lv, shop, exp in src.execute('select Level,ShopId,ExpBoundary from TbShopLevelGroupInfo where Id=? order by Level', (lg,)):
        db.execute('insert into kingdom_shops values (?,?,?,?,?,?,?,?,?,?)', (k, mid, cname, region, rrank, unlock, lv, shop, exp, 'T thresholds; C exp = coins paid (after discount) per purchase, PlayerServiceProxyImpl.SyncShopLevelGroupPurchase'))
    chests = 0; cn = {}
    for cid, rid in CHEST.items():
        n = ent.execute('select count(*) from placement where class=? and map=?', (cid, mid)).fetchone()[0]
        chests += n * coin_of(rid, mid, coin); cn[cid] = n
    lo = hi = 0
    for (comps,) in ent.execute('select comps from placement where map=?', (mid,)):
        s = json.loads(comps).get('LoStageBehStageComponent')
        if not (isinstance(s, list) and s and isinstance(s[0], list) and s[0]) or s[0][0] not in stage: continue
        aw, g, waves = stage[s[0][0]]; ms = [m for w in waves for m in w]
        base = sum(coin_of(r, mid, coin) for r in aw)
        lo += base + sum(coin_of(r, mid, coin) for m in set(ms) for r in mon.get((g, m), []))
        hi += base + sum(coin_of(r, mid, coin) for m in ms for r in mon.get((g, m), []))
    seven = src.execute("select coalesce(sum(f.amount_min),0) from item_flows f join TbTaskInfo t on t.ClassId=cast(f.row_id as int) where f.item_id=? and f.source_table='TbTaskInfo' and t.TaskType='SevenDayTask'", (coin,)).fetchone()[0]
    wsum = sum(weights.get(str(g), 0) * (sum(v) / len(v)) for g, v in grp.items() if g % 100 == idx)
    den = sum(weights.get(str(g), 0) for g in grp if g % 100 == idx)
    ev = round(wsum / den) if den else 0
    chests, seven = round(chests), round(seven)
    rows = [
     ('treasure chests (S15 M30 L60 XL120)', chests, chests, 'one-time', 'T amounts and placements; U that you can open each once', f'placed S/M/L/XL: {cn[8200]}/{cn[8201]}/{cn[8202]}/{cn[8203]}'),
     ('first clear of stage monsters (normal 1, elite 3, boss 10, holy beast 30 per monster)', round(lo), round(hi), 'one-time', 'T drops; U that cleared placements do not respawn', 'min counts each monster kind once per stage; respawning public mobs drop no kingdom coin (T)'),
     ('seven-day tasks', seven, seven, 'one-time', 'T; U whether still claimable after day 7', ''),
     ('commissions (delegate orders): 150 or 300 per order, mean shown', ev, ev, 'per order of this kingdom', 'T weights and rewards; T text 4 orders a day, hold 10; U how orders split between kingdoms', 'orders arrive 08:00 12:00 16:00 20:00; Quest Scroll adds one (max 10 completions a day); missed order retrieval 40 Dawnium'),
    ]
    for r in rows: db.execute('insert into kingdom_coins values (?,?,?,?,?,?,?,?)', (k, cname) + r)
    coin_total[k] = (round(chests + lo + seven), round(chests + hi + seven), ev)

# verdict rules: (priority, verdict, reason). Lower priority number = buy first.
def judge(iid, itype, off, quality):
    if iid == 110: return (1, 'BUY ALWAYS', 'Stellatie (Sacred Draw); first copy at 90% off') if off <= .1 else (5, 'BUY ALWAYS', 'Stellatie below sticker')
    if iid == 41301: return (2, 'BUY ALWAYS', 'Refined Ore: needed by every equipment upgrade') if off <= .1 else (6, 'BUY ALWAYS', 'Refined Ore below sticker')
    if iid == 304: return (3, 'BUY ALWAYS', 'Mythic badge at 70% off')
    if iid == 118: return (3, 'BUY ALWAYS', 'Covenite (premium prayer) at 70% off') if off <= .3 else (4, 'BUY ALWAYS', 'Covenite at half price')
    if iid == 303: return (4, 'BUY ALWAYS', 'Legendary badge at half price')
    if iid == 302: return (7, 'BUY IF', 'Epic badges at 40% off: after Stellatie and Refined Ore')
    if itype == 'DoorKey': return (8 if off < 1 else 12, 'BUY IF', 'only when this gate key blocks a path you want (each gate = 10 map progress); else only shop-level filler')
    if itype == 'NpcGift': return (9, 'BUY IF', 'spare coins or shop-level filler: give to a partner in its preferred category (permanent stats)')
    if 'Appearance' in itype:
        return (10, 'BUY IF', 'orange weapon look: 100 appearance exp, a small permanent stat; after gifts') if quality == 'Orange' else (14, 'SKIP', 'Blue look: 40 appearance exp for 2,000 coins; only with coins left over')
    if itype == 'CookingFormula': return (11, 'BUY IF', 'only if you cook this dish')
    if iid == 112: return (13, 'BUY IF', 'Lucky Ticket: only while a wheel event you want is running')
    if itype == 'CookingMaterial': return (15, 'SKIP', 'cooking ingredient at sticker price; buy only for a dish you are cooking')
    return (15, 'SKIP', 'no known use')

kcols = ['kingdom', 'map_id', 'coin_id', 'coin', 'shopkeeper_region', 'region_rank', 'reachable_now', 'shop_level', 'coins_spent_to_unlock_level', 'shop_id', 'offer_id', 'item_id', 'item', 'item_type', 'count', 'list_price', 'discount', 'price_coins', 'shop_exp_per_purchase', 'stock_lifetime', 'sticker_D', 'value_S', 'value_R_EliteI', 'sticker_D_per_100_coins', 'times_par', 'priority', 'verdict', 'reason', 'labels']
krows = []
for k, mid, lg, coin, cname, region, rrank, unlock in KINGDOMS:
    q = """select s.Id,g.Id,g.ItemId,i.Name_en,i.ItemType,i.Quality,g.Count,g.OriginalPrice,g.Inventory,
        (select PriceOffList from TbShopGoodsPriceOffInfo p where p.Id=g.Id and p.SubRank=1),i.Price,l.Level,l.ExpBoundary
        from TbShopLevelGroupInfo l join TbShopInfo s on s.Id=l.ShopId, json_each(s.FixedGoodsList) j join TbShopGoodsInfo g on g.Id=j.value
        left join TbItemInfo i on i.ClassId=g.ItemId where l.Id=? order by l.Level, j.key"""
    for shop, oid, iid, name, itype, qual, n, lp, inv, off, price, lv, exp in src.execute(q, (lg,)):
        off = _J(off)[0] if off else 1
        unit = int(round(lp * off))
        std = (_J(price) or {}).get('2') if price else None
        std = std * n if std else None
        pr, verdict, why = judge(iid, itype, off, qual)
        name = name or {317: 'Aeperis gate key 317', 318: 'Aeperis gate key 318'}.get(iid, f'{itype} {iid} (no English name)')
        per100 = round(std / unit * 100, 1) if std else None
        krows.append([k, mid, coin, cname, region, rrank, 'yes' if mid in OPEN_NOW else unlock, lv, exp, shop, oid, iid, name, itype, n, lp, off, unit, unit, 'unlimited' if inv < 0 else inv,
            std, round(std / 4.8, 1) if std else None, round(std * 207.5) if std else None, per100, round(per100 / 10, 2) if per100 else None, pr, verdict, why,
            'T price/discount/stock/sticker; C discount roll and shop exp; U verdict and priority'])
with open(D('kingdom_offers.csv'), 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f); w.writerow(kcols); w.writerows(krows)
load('kingdom_offers', 'kingdom_offers.csv')

# replace the older kingdom rows of `offers` (they missed shops 165/166 and called every Stellatie copy par)
db.execute("delete from offers where shop like 'Kingdom shop %'")
OC = ['shop_id', 'shop', 'source', 'offer_id', 'where', 'item_id', 'item', 'item_type', 'count', 'currency_id', 'currency', 'list_price', 'unit_price', 'discount_options', 'mean_discount', 'best_discount', 'expected_price', 'best_price', 'lifetime_limit', 'reset', 'availability', 'value_R_bronze1', 'value_basis', 'verdict', 'reason', 'status', 'for_rank', 'eligible_now']
ins = 'insert into offers (' + ','.join(f'"{c}"' for c in OC) + ') values (' + ','.join('?' * len(OC)) + ')'
for r in (dict(zip(kcols, x)) for x in krows):
    db.execute(ins, (r['shop_id'], f"Kingdom shop {r['shop_id']} ({r['kingdom']} L{r['shop_level']})", 'TbShopGoodsInfo', r['offer_id'], 'fixed', r['item_id'], r['item'], r['item_type'], r['count'], r['coin_id'], r['coin'],
         r['list_price'], r['price_coins'], f"[{r['discount']}]", r['discount'], r['discount'], r['price_coins'], r['price_coins'], -1 if r['stock_lifetime'] == 'unlimited' else r['stock_lifetime'], 'None (lifetime)',
         f"MapClassId={r['map_id']}", r['value_R_EliteI'], 'sticker', r['verdict'], r['reason'], r['labels'], 'Elite I (Bronze1)', int(r['map_id'] in OPEN_NOW)))

KR = [
 ('K01', 'kingdom', '8 kingdom shops, same template: 4 levels, unlocked by 3,500 / 8,000 / 13,000 total coins paid (C: each purchase adds exactly the coins paid, after discount, as shop exp); lower levels stay buyable; no reset; a coin works only in its own kingdom', 'T/C', 'TbShopLevelGroupInfo, SyncShopLevelGroupPurchase'),
 ('K02', 'kingdom', 'Spend order per kingdom: 100-coin Stellatie and Refined Ore; 300-coin Covenite and Mythic badge (L4); 500 Covenite and Legendary badge (L3); 600-coin Stellatie and Refined Ore; Epic badges; then keys you need and partner gifts as level filler', 'T prices, U order', 'kingdom_offers'),
 ('K03', 'kingdom', '10 coins = 1 Dawnium of sticker value is par; skip cooking ingredients and Blue looks; Lucky Tickets only for a running wheel event', 'T/U', 'kingdom_offers'),
 ('K04', 'kingdom', 'Chests and first clears are one-time; commissions (4 a day, 150 or 300 each) are the only steady coin source', 'T/U', 'kingdom_coins'),
]
db.executemany('insert into rules values (?,?,?,?,?)', KR)
db.commit()
for _t in ('kingdom_shops', 'kingdom_coins'):  # CSVs are what scripts\extra_tables.py loads into sxs.db
    _c = db.execute(f'select * from {_t}')
    with open(D(_t + '.csv'), 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f); w.writerow([d[0] for d in _c.description]); w.writerows(_c.fetchall())
print(f'kingdom_offers {len(krows)}; coins (one-time min, one-time max, mean per commission) {coin_total}')

print(f'offers {n1}, rank_table {n2}, rank_names {len(mult)}, measurements {len(M)}, rules {len(R)}, assumptions {len(A)} -> {out}')
