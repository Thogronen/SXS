r"""Shop value model. Reads data\sxs.db (read-only), writes data\shop_value.csv and data\shop_value_params.json.
Usage: python scripts\shop_value.py
All valuations are at the user's state (Bronze1 x3.35, level 42, server day 4). Change the constants to re-run.
Units: R = Rolla-equivalent at Bronze1.  D = Dawnium.  S = stamina point.
"""
import sqlite3, json, csv, random, collections, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
db = sqlite3.connect(os.path.join(ROOT, 'data', 'sxs.db')); db.row_factory = sqlite3.Row

RANKS = ['Norank','Blackiron1','Blackiron2','Blackiron3','Bronze1','Bronze2','Bronze3','Silver1','Silver2','Silver3',
         'Gold1','Gold2','Gold3','Saint1','Saint2','Saint3','Legend1','Legend2','Legend3','Angel1','Angel2','Angel3',
         'Godtouched1_1','Godtouched1_2','Godtouched1_3']
USER_RANK, USER_DAY, USER_LEVEL, USER_MAPS = 'Bronze1', 4, 42, {11, 12}
MULT = 3.35                       # TbLevelNumber[6] at Bronze1 (table-verified)
D_TO_R = 207.5                    # General shop sells Stellatie for 20,750 Rolla at Bronze1 vs 100 D sticker (table-verified)
D_INCOME_DAY = 437                # 170 dailies + 200 monthly pass (user-measured) + 27 weekly + 40 arena floor
D_INCOME_NOPASS = 237
# Replacement values in R (Rolla-equivalent). Tap yields user-measured, shop sticker prices table-verified.
STAMINA_R = 804                   # 240 x 3.35 (E008 table-verified); taps measured 810
VALUE_R = {57: STAMINA_R, 41300: 10, 41400: 12, 41401: 60, 42200: 8, 1: 1}
# Tools: tables only. Per swing of a mine (TbRewardRuleInfo 13100/13104/13108/13116, x3.35 assumed to apply to mop-up rewards, unverified)
PER_SWING_R = {100: 2680/10, 101: 2680/10, 102: 536*8/10, 103: 257*12/10}   # user-measured per tool HIT (268 ore, 2,680 Rolla, 536 BE, 257 sand at Bronze1, level 42) / 10 so that be_swings() reads as 'ten-swing equivalents'
K_USER = 10   # swings per tool hit: user saw 268 ore on one Raw Ore realm hit = 80 base x 3.35 = 10 swings x 8 ore (user-measured)
SWINGS = None   # swings per realm hit is NOT in the tables (depends on mop-up attack stats): value of a tool stays open
STAM_D = 4.8    # TbItemInfo.Price of stamina, D per S
NEED = {100: 'BUY', 101: 'BUY', 103: 'BUY_IF', 102: 'BUY_IF'}  # which tools are worth it at all (see note)

nm = {r['id']: r['name'] for r in db.execute('select id,name from items')}
itype = {r['id']: r['type'] for r in db.execute('select id,type from items')}
itq = {r['id']: r['quality'] for r in db.execute('select id,quality from items')}
price_ref = {}
for r in db.execute("select ClassId,Price from TbItemInfo where Price is not null and Price not in ('','null','{}')"):
    try:
        p = json.loads(r['Price'])
        if p: price_ref[r['ClassId']] = {int(k): float(v) for k, v in p.items()}
    except Exception: pass
goods = {r['Id']: dict(r) for r in db.execute('select * from TbShopGoodsInfo')}
groups = {r['GroupId']: dict(r) for r in db.execute('select * from TbShopGoodsGroupInfo')}
shops = {r['Id']: dict(r) for r in db.execute('select * from TbShopInfo')}
off = {r['Id']: json.loads(r['PriceOffList']) for r in db.execute('select * from TbShopGoodsPriceOffInfo')}
J = lambda s, d=None: json.loads(s) if s not in (None, '', 'null') else d

def eligible(g):
    c = J(g['Condition'], {}) or {}
    if 'From' in c and 'To' in c:
        if not (RANKS.index(c['From']) <= RANKS.index(USER_RANK) <= RANKS.index(c['To'])): return False
    if 'Day' in c and USER_DAY < c['Day']: return False
    if 'MapClassId' in c and c['MapClassId'] not in USER_MAPS: return False
    if 'Level' in c and USER_LEVEL < c['Level']: return False
    if 'Season' in c or 'PlanesCount' in c or 'Rank' in c: return False
    return True

def wpick(items, ws, k):
    out = []
    items, ws = list(items), list(ws)
    for _ in range(min(k, len(items))):
        t = random.choices(range(len(items)), ws)[0]
        out.append(items.pop(t)); ws.pop(t)
    return out

def simulate(shop_id, n=20000):
    random.seed(1)
    s = shops[shop_id]; cnt = collections.Counter()
    gl, cn = J(s['GroupIdList'], []), J(s['GroupRandomCounts'], [])
    for _ in range(n):
        seen = set()
        for gid, k in zip(gl, cn):
            g = groups[gid]; lst = [goods[x] for x in J(g['ShopGoodsList'], [])]
            if lst:
                el = [x for x in lst if eligible(x)]
                for x in wpick(el, [x['Weight'] for x in el], k): seen.add(x['Id'])
            else:
                cw = J(g['ComplexGroupWeight'], {}) or {}
                for _k in range(k):
                    subs, sw = [], []
                    for sub, w in cw.items():
                        el = [goods[x] for x in J(groups[int(sub)]['ShopGoodsList'], []) if eligible(goods[x])]
                        if el: subs.append(el); sw.append(w)
                    if not subs: continue
                    el = random.choices(subs, sw)[0]
                    seen.add(wpick(el, [x['Weight'] for x in el], 1)[0]['Id'])
        for x in seen: cnt[x] += 1
    return {k: v / n for k, v in cnt.items()}

def shop_goods(sid):
    s = shops[sid]; out = []
    for x in J(s['FixedGoodsList'], []): out.append((x, 'fixed'))
    for gid in J(s['GroupIdList'], []):
        g = groups[gid]
        lst = J(g['ShopGoodsList'], [])
        if not lst:
            for sub in (J(g['ComplexGroupWeight'], {}) or {}):
                for x in J(groups[int(sub)]['ShopGoodsList'], []): out.append((x, f'group {sub} via {gid}'))
        else:
            for x in lst: out.append((x, f'group {gid}'))
    seen, res = set(), []
    for x, w in out:
        if x not in seen: seen.add(x); res.append((x, w))
    return res

SHOP_NAME = {1: 'General shop (Rolla)', 2: 'Vault (Dawnium)', 7: 'Pet shop (Summon Crystal, weekly)', 8: 'Fatum Sigil shop',
             20: 'Legion shop (Guild Token, weekly)', 30: 'Arena shop (Arena Token, weekly)', 31: 'Prestige shop (Medal of Honor, monthly)',
             50: 'Traveling merchant A', 51: 'Traveling merchant B (badges)', 52: 'Traveling merchant C (gifts)', 55: 'Traveling merchant D (relics/Fantomon)',
             56: 'Traveling merchant E (skills)', 58: 'Traveling merchant F (cooking)', 102: 'Demon King ranking shop (Chaos Crystal)',
             4: 'Skill Shard Voucher shop', 5: 'Starfall Echo shop'}
for i in range(111, 170):
    if i in shops and shops[i]['Type'] == 'Normal' and i not in SHOP_NAME: SHOP_NAME[i] = f'Kingdom shop {i}'
KINGDOM = [i for i in shops if 111 <= i <= 164 and shops[i]['Type'] == 'Normal']
CYCLE = {1: 'Daily', 2: 'Daily', 7: 'Weekly', 8: 'None (lifetime stock)', 20: 'Weekly', 30: 'Weekly', 31: 'Monthly', 102: 'Demon invasion (86400 s)'}
for i in (50, 51, 52, 55, 56, 58): CYCLE[i] = 'Traveling merchant: visible 3600 s, trigger not in tables'
for i in KINGDOM: CYCLE[i] = 'None (lifetime stock per shop level)'

def ref_value(item_id, count, currency):
    """game sticker price of the goods in the offer's own currency (None if the item has no reference price)"""
    p = price_ref.get(item_id)
    if not p: return None
    if currency in p: return p[currency] * count
    return None

def to_R(item_id, count, currency, price):
    """(value_R, basis, cost_R) at Bronze1"""
    cost_R = price * D_TO_R if currency == 2 else (price if currency == 1 else None)
    if item_id in VALUE_R: return VALUE_R[item_id] * count, 'replacement (tap/hit yield x shop parity)', cost_R
    p = price_ref.get(item_id)
    if p:
        if 2 in p: return p[2] * count * D_TO_R, 'sticker (TbItemInfo.Price in D x 207.5)', cost_R
        if 1 in p: return p[1] * count, 'sticker (Rolla)', cost_R
    return None, 'none', cost_R

def be_swings(it, cnt, price):
    return (price / STAM_D) * STAMINA_R / (cnt * PER_SWING_R[it])

def verdict(sid, g, prob, off_list, mean_off, best_off):
    it, cur, cnt, pr = g['ItemId'], g['Currency'], g['Count'], g['OriginalPrice']
    name, ty = nm.get(it, str(it)), itype.get(it, '')
    eff = pr * mean_off
    # ---- Vault + traveling merchants (Dawnium) ----
    if it == 57:
        if mean_off == 0: return 'BUY ALWAYS', 'PriceOff list [0] = free: claim the daily 30 stamina (user measured free)'
        return 'BUY IF', 'cheap only at a deep discount'
    if it in (100, 101, 102, 103):
        kbe = be_swings(it, cnt, eff)
        tag = 'BUY ALWAYS' if kbe <= K_USER else 'SKIP'
        why = f'user-measured 10 swings per hit; worth it if one hit gives at least {kbe:.1f} swings (break-even at 4.8 D per stamina; pack costs {eff:.0f} D at the mean discount, best {pr*best_off:.0f} D => {be_swings(it, cnt, pr*best_off):.1f}); swings per hit are not in the tables'
        if it == 103: why += '; Sand Shovel also needs relic levels/bless next (sand is a minor need at Bronze1)'
        if it == 102: why += '; Worn Knuckles also needs skill-slot BE to be the limit'
        if it == 101: why += '; 5% of Gold Pickaxe mines are Dawnium Mines (10 D per swing at 50%, 75 D on break; table weights)'
        return tag, why
    if it == 110 and cur == 2:
        per = eff / cnt
        if mean_off <= 0.5: return 'BUY ALWAYS', f'Stellatie at {per:.0f} D each (half the 100 D sticker; quick-buy always sells it at 100): about {per/8.91:.1f} D per shard (EV unverified). Keep a 100-250 D reserve for it; stop per goddess_prayer.md rule'
        return 'BUY IF', f'Stellatie at {per:.0f} D each: buy only if no 50 D Stellatie is on offer today and the prayer plan still needs shards'
    if it == 110 and cur == 1:
        return 'BUY ALWAYS', f'Stellatie for {pr*mean_off:,.0f} R at the mean discount (= {pr*mean_off/D_TO_R:,.0f} D-par, sticker 100 D); shown only about {prob:.0%} of days'
    if it == 110:
        return 'BUY ALWAYS', 'Stellatie from a free by-product currency: spend the currency here first'
    if it == 118:
        return 'BUY ALWAYS', 'Covenite (Premium prayer, single-class pool) from a free by-product currency'
    if ty == 'GoddessCard':
        return 'SKIP', 'Auroral badges only open relic chests (10 per pull); 7007/7008 already give 40 Rare badges a day; no verified power value'
    if ty == 'KnotRope':
        return 'SKIP', 'Bond Trinket = pet draw ticket (chest 6003); pet value not modelled; sticker price only'
    if ty in ('ActiveSkill', 'PassiveSkill'):
        sh = {'Purple': 30, 'Orange': 90}.get(itq.get(it))
        if sh:
            pd = eff / sh
            tag = 'BUY IF' if pd <= 8 else 'SKIP'
            return tag, f'whole skill = {sh} shards; {pd:.1f} D per shard at the mean discount (best {pr*best_off/sh:.1f}); beats prayers (about 11, unverified) only at discount 0.5 or better, and only if it is in your class pool and you will rank it'
        return 'SKIP', 'skill'
    if ty in ('Cooking', 'CookingFormula', 'CookingMaterial'):
        return 'SKIP', 'cooking: no verified value in power terms'
    if ty == 'NpcGift':
        return 'SKIP', 'Raises your own stats via partner affinity (section 21): buy only 30-40% off for a Special partner with spare Dawnium; never recycle'
    if it == 120:
        return 'SKIP', 'Temporal Crystal (bed speed-up) 400 D = 92% of a day of Dawnium; yield per crystal not decoded (unverified)'
    if it == 112 or it == 115 or it == 117 or it == 3027 or it == 119 or it == 114 or it == 325:
        why = {112: 'Lucky Ticket: wheel/gacha ticket, no table sink', 115: 'Destiny Fruit: no sink found in any table', 117: 'Quest Scroll: no sink found',
               3027: 'Blessing Card: friend home-visit card only', 119: 'Shapeshifting Mirror: appearance only', 114: 'Rename Card: cosmetic',
               325: 'Golden Beetle: key for 2 optional gates + mini-game quick pass; buy one only when a gate blocks you'}[it]
        return 'SKIP', why
    if it == 41301:
        return 'BUY IF', 'Refined Ore (equipment bless material, sticker 1 D each): buy only when the next bless step is short; no replacement value decoded'
    if ty in ('RandomReward',) or ty == 'Treasure':
        return 'SKIP', 'relic/Fantomon random box: 300 to 14,400 D, no verified value'
    # ---- Rolla shop ----
    if sid == 1:
        if it == 41401: return 'BUY ALWAYS', f'Rare Chrono Sand 60 R each, normally only from the Moment Sand mine; relic bless needs thousands. Take any bundle shown (one daily)'
        if it == 41300: return 'BUY IF', f'Raw Ore at {10*mean_off:.1f} R each (tap parity 10 R): buy only when Rolla is spare after the promotion reserve and the discount is 20% or more'
        if it == 41400: return 'BUY IF', f'Chrono Sand at {12*mean_off:.1f} R each (parity 12): relic levels only, same rule as Raw Ore'
        if it == 42200: return 'SKIP', 'Battle Essence is cheap from kills; skill-slot need is covered by kills and Worn Knuckles'
        if it in (42000, 42001): return 'SKIP', 'Stone/Wood: building/cart material, no Bronze1 need decoded'
        if it == 1500: return 'SKIP', 'Basic Treats: pet food, 100 R each, no need decoded'
        if it == 301: return 'SKIP', 'badges: see badge rule'
        if it == 107: return 'SKIP', 'Bond Trinket: pet draw, no pet plan modelled'
        if ty == 'Ingredient' or 8050 <= it <= 8057: return 'SKIP', 'cooking ingredient, quick-buy sells it at the same price when a recipe needs it'
    # ---- Arena/Legion/Prestige/Fatum/Demon/Kingdom ----
    if sid == 30 or cur == 7:
        return 'BUY IF', 'Arena Token is a free by-product (8 tokens per daily Dawnium of arena award); all offers are 10 tokens per sticker D, so pick by need'
    if cur == 5:
        return 'BUY IF', 'Guild Token: only if you are in a legion; priced at sticker x10'
    if cur == 33:
        return 'SKIP', 'Medal of Honor comes only from the Nexus team tournament (Domain Team Challenge); gear is for Legend rank'
    if cur == 31:
        if ty in ('SkillSkin', 'FurnitureSkin', 'MainWeaponAppearance', 'SecondWeaponAppearance'):
            return 'SKIP', 'cosmetic (no power)'
    if cur == 41021:
        return 'BUY IF', 'Chaos Crystal from Demon King ranking; resource carts at 60 each, treasures 600; spend only the free currency'
    if cur == 25:
        return 'N/A', 'Summon Crystal comes from pay events only'
    if sid in KINGDOM:
        return 'BUY IF', 'kingdom currency is a free by-product of kingdom tasks; Stellatie rows first, then Refined Ore'
    if ty == 'Pet' or ty == 'PetPiece' or ty in ('GeneralPetPiece', 'PetAbilityFood'):
        return 'N/A', 'pet content, needs Summon Crystal'
    return 'SKIP', 'no verified use'

rows = []
def add(sid, gid, how, prob):
    g = goods[gid]
    it, cur, cnt, pr = g['ItemId'], g['Currency'], g['Count'], g['OriginalPrice']
    ol = off.get(gid)
    mean_off = sum(ol) / len(ol) if ol else 1.0
    best_off = min(ol) if ol else 1.0
    vR, basis, costR = to_R(it, cnt, cur, pr)
    eff = pr * mean_off
    ref = ref_value(it, cnt, cur)
    ratio = None
    if vR is not None and costR is not None and eff > 0: ratio = vR / (eff * (D_TO_R if cur == 2 else 1))
    rperD = (vR / eff) if (vR is not None and cur == 2 and eff > 0) else None
    v, why = verdict(sid, g, prob or 0, ol, mean_off, best_off)
    c = J(g['Condition'], {}) or {}
    cond = ','.join(f'{k}={v_}' for k, v_ in c.items() if k != 'Jumpable' and v_ is not None)
    rows.append({
        'shop_id': sid, 'shop': SHOP_NAME.get(sid, f'shop {sid}'), 'source': 'TbShopGoodsInfo', 'offer_id': gid, 'where': how,
        'item_id': it, 'item': nm.get(it, str(it)), 'item_type': itype.get(it, ''), 'count': cnt,
        'currency_id': cur, 'currency': nm.get(cur, str(cur)), 'list_price': pr, 'unit_price': round(pr / max(cnt, 1), 4),
        'discount_options': json.dumps(ol) if ol else '', 'mean_discount': round(mean_off, 3), 'best_discount': best_off,
        'expected_price': round(eff, 2), 'best_price': round(pr * best_off, 2),
        'sticker_in_currency': ref if ref is not None else '',
        'stock_per_reset': g['Inventory'], 'lifetime_limit': g['TotalBuyCountLimit'], 'reset': CYCLE.get(sid, ''),
        'availability': cond, 'appear_prob_per_day': round(prob, 3) if prob is not None else '',
        'value_R_bronze1': round(vR) if vR is not None else '', 'value_basis': basis,
        'value_over_cost': round(ratio, 2) if ratio is not None else '', 'R_per_D': round(rperD) if rperD is not None else '',
        'share_of_daily_D': round(eff / D_INCOME_DAY, 3) if cur == 2 else '',
        'verdict': v, 'reason': why,
        'status': 'table-verified price/limit/discount list; value basis as labelled; appearance prob = simulation of group rules (unverified)' if prob is not None else 'table-verified price/limit/discount list; appearance rule not in tables (unverified)'})

probs = {1: simulate(1), 2: simulate(2)}
for sid in (1, 2, 7, 8, 20, 30, 31, 50, 51, 52, 55, 56, 58, 102):
    for gid, how in shop_goods(sid):
        p = probs[sid].get(gid) if sid in probs else None
        if sid in (1, 2) and how == 'fixed': p = 1.0
        add(sid, gid, how, p)
for sid in KINGDOM:
    for gid, how in shop_goods(sid): add(sid, gid, how, None)
# Dawnium offers not mapped to any shop above
mapped = {r['offer_id'] for r in rows}
for gid, g in goods.items():
    if g['Currency'] == 2 and gid not in mapped: add(0, gid, 'not referenced by a shop group', None)

# Quick-buy rows (TbQuickBuyInfo): daily tier price lists
for r in db.execute('select * from TbQuickBuyInfo'):
    it, cur = r['ItemId'], r['CurrencyId']
    pl, pc = J(r['PriceList'], []), J(r['PriceBuyCount'], [])
    base = r['BaseCount'] * (MULT if r['SubRankScaleId'] == 6 else 1)
    for tier, (p, n) in enumerate(zip(pl, pc), 1):
        vR, basis, costR = to_R(it, 1, 2 if cur == 2 else 1, p)
        if it == 1: val = base * 1; basis = 'Rolla'
        elif it in (100, 101, 102, 103): val = None; basis = 'per swing %.0f R, swings per hit not in tables' % PER_SWING_R[it]
        elif it in VALUE_R: val = VALUE_R[it] * base; basis = 'replacement (tap/hit yield x shop parity)'
        else:
            pr_ = price_ref.get(it, {}); val = None
            if 2 in pr_: val = pr_[2] * base * D_TO_R; basis = 'sticker x 207.5'
            elif 1 in pr_: val = pr_[1] * base; basis = 'sticker (Rolla)'
        ratio = (val / (p * D_TO_R)) if (val and cur == 2) else ((val / p) if val else None)
        rperD = val / p if (val and cur == 2) else None
        if it == 1: v, why = ('BUY IF', 'only when Rolla is the blocker (promotion/equipment); tier 1 equals the stamina rate, later tiers are worse') if tier == 1 else ('SKIP', 'worse than stamina value per D')
        elif it in (100, 101, 102, 103):
            kbe = be_swings(it, 5, p)
            v = 'BUY IF' if kbe <= K_USER else 'SKIP'
            why = f'worth it if one hit gives at least {kbe:.1f} swings (break-even 4.8 D per stamina); swings per hit not in tables'
        elif it == 109: v, why = 'SKIP', 'Arena Ticket: extra arena attempt; payoff (rank bracket step is 10 D/day at best) unverified'
        elif it == 110: v, why = 'BUY IF', 'always buyable at 100 D (list price) in the prayer panel: scarce supply does not matter; buy only per the Goddess stop rule'
        elif it == 301: v, why = 'SKIP', 'badge sticker price'
        elif it == 107: v, why = 'SKIP', 'pet draw ticket'
        elif it == 325: v, why = 'SKIP', 'only when a gate blocks you'
        else: v, why = 'SKIP', 'cooking ingredient/food sold at list price; buy only for a recipe'
        rows.append({'shop_id': 'QB', 'shop': 'Quick-buy popup (TbQuickBuyInfo)', 'source': 'TbQuickBuyInfo', 'offer_id': f'{it}/tier{tier}',
                     'where': f'{n if n>0 else "unlimited"} purchases at this tier', 'item_id': it, 'item': nm.get(it, str(it)), 'item_type': itype.get(it, ''),
                     'count': round(base, 1), 'currency_id': cur, 'currency': nm.get(cur, str(cur)), 'list_price': p, 'unit_price': round(p / base, 3),
                     'discount_options': '', 'mean_discount': 1, 'best_discount': 1, 'expected_price': p, 'best_price': p, 'sticker_in_currency': '',
                     'stock_per_reset': n, 'lifetime_limit': r['MaxBuyCount'] or -1, 'reset': r['RefreshType'], 'availability': r['Condition'] or '',
                     'appear_prob_per_day': '', 'value_R_bronze1': round(val) if val else '', 'value_basis': basis,
                     'value_over_cost': round(ratio, 2) if ratio else '', 'R_per_D': round(rperD) if rperD else '',
                     'share_of_daily_D': round(p / D_INCOME_DAY, 3) if cur == 2 else '', 'verdict': v, 'reason': why,
                     'status': 'table-verified price list; that the popup shows these tiers and counts per item are not user-confirmed (unverified)'})

# Aggregated rows for the two huge shops
for sid, txt in ((4, 'Skill Shard Voucher shop: 376 goods, each 1 Skill Shard Voucher (item 4) -> 30 shards of one skill, filtered by your class. Voucher sticker 450 D (= 30 x 15). Vouchers come from Premium prayer points (1 per 50), legion boss first clears, wheel, team challenge, achievements. Spend each on a Legendary skill you will rank up.'),
                 (5, 'Starfall Echo shop: 1,504 goods, 5 skill shards for 50 Starfall Echo (10 Echo per shard); Echo = recycle value of a surplus shard (1 each), so it converts 10 spare shards into 1 chosen shard. Refresh costs 50-200 D (limit 10): never pay D to refresh.')):
    rows.append({'shop_id': sid, 'shop': SHOP_NAME[sid], 'source': 'TbShopInfo', 'offer_id': 'aggregate', 'where': txt, 'item': 'skill shards', 'currency': 'Voucher / Starfall Echo',
                 'reset': 'None' , 'verdict': 'BUY IF' if sid == 4 else 'SKIP', 'reason': txt, 'status': 'table-verified structure; value of a shard unverified'})

fields = ['shop_id','shop','source','offer_id','where','item_id','item','item_type','count','currency_id','currency','list_price','unit_price',
          'discount_options','mean_discount','best_discount','expected_price','best_price','sticker_in_currency','stock_per_reset','lifetime_limit',
          'reset','availability','appear_prob_per_day','value_R_bronze1','value_basis','value_over_cost','R_per_D','share_of_daily_D','verdict','reason','status']
out = os.path.join(ROOT, 'data', 'shop_value.csv')
with open(out, 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.DictWriter(f, fieldnames=fields); w.writeheader()
    for r in rows: w.writerow({k: r.get(k, '') for k in fields})
params = {'user': {'rank': USER_RANK, 'level': USER_LEVEL, 'server_day': USER_DAY, 'maps_assumed_open': sorted(USER_MAPS)},
          'D_to_R_par_bronze1': D_TO_R, 'stamina_R': STAMINA_R, 'rank_multiplier': MULT, 'daily_dawnium_income': D_INCOME_DAY,
          'daily_dawnium_income_no_pass': D_INCOME_NOPASS, 'value_R_per_unit': {str(k): v for k, v in VALUE_R.items()}}
json.dump(params, open(os.path.join(ROOT, 'data', 'shop_value_params.json'), 'w'), indent=1)
print(len(rows), 'rows ->', out)
c = collections.Counter((r['shop_id'], r['verdict']) for r in rows)
for k, v in sorted(c.items(), key=lambda x: str(x[0])): print(k, v)
