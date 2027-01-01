"""The Ledger (home door "Vendor Booth: Ledger"): the general guide to what is worth getting; the chest is your own plan (user, 25 Dec). The chest's layout: tiles left, the picked thing right, on the ledger page that shows the sum behind the advice.
Tabs Market, Shops, Packs. Market is split by what you pay with (Dawnium, Luminium), then by kind. Packs are real money; "Free only" leaves the free rewards.
Every reason is a sum from the game's tables. Limits: notes/market_guide.md, market_timing.md, shop_buy_guide.md, region_shop_strategy.md; which things stand in the short lists is hand-picked for Cinder Ridge until data/buy_limits.csv exists."""
import released
import csv, hashlib, json, os, sqlite3, collections
import p_setup as S, p_one as ONE, p_chest as C
from p_relics3 import HOME
from p_cabinet import F1, F2
HERE = os.path.dirname(os.path.abspath(__file__)); ISL = 1; D2, LU = 2, 15
SHOPS = dict(always=[(57, 30, 0), (110, 2, 100), (107, 1, 80)], upto=[(102, 5, 100), (103, 5, 92), (100, 5, 80), (101, 5, 80), (1112, 1, 105)], skip=[301, 302, 120])   # kept for the chest: Vault item, how many, Dawnium
ORDER = {D2: ['Gear', 'Ingredients', 'Fantomons', 'Gems'], LU: ['Gear', 'Recipes', 'Dishes', 'Looks']}
KIND = {'CommonEquipPiece': 'Gear', 'Cooking': 'Dishes', 'CookingMaterial': 'Ingredients', 'CookingRecipe': 'Recipes', 'PetAbilityFood': 'Fantomons', 'AppendAppearance': 'Looks', 'Gem': 'Gems'}
STAT = {'BaseSpeedPercent': 'Speed', 'BaseAttackPercent': 'ATK', 'BaseMaxHpPercent': 'HP', 'BaseDefensePercent': 'DEF'}
# what a thing costs in Dawnium when it is on sale; packs are measured with this
SALE = {2: 1, 15: 1, 110: 50, 118: 50, 107: 80, 301: 4, 302: 9, 303: 27, 304: 60, 41301: .6, 57: 4.8, 115: 30, 100: 8, 101: 8, 102: 8, 103: 8, 120: 400, 325: 50,
        1: 30 / 5025, 41300: 8 * 30 / 5025, 41400: 9.6 * 30 / 5025, 42200: 6.4 * 30 / 5025, 41401: 48 * 30 / 5025, 53000: 18, 53001: 90, 53002: 270}   # materials: 20% off in the Rolla shop, Rolla at 5,025 for 30 Dawnium (Elite)
# phone shop rows: what the first, second, third one costs (TbShopGoodsInfo.Inventory, TbShopGoodsPriceOffInfo; Shop Lv. 3). Not listed = one, at the price shown
STEPS = {'Cinder Ridge': {110: [100, 600, 600], 41301: [100, 600, 600], 118: [500, 500], 303: [450, 450], 304: [300, 300]}, 'Guild': {110: [500] * 3, 301: [400] * 3}, 'Arena': {118: [500] * 3, 110: [1000] * 3}}
CYCLE = {'Vault': 'a day', 'Rolla shop': 'a day', 'Guild': 'a week', 'Arena': 'a week'}
net = lambda v: int(v * .9 + 1e-6)          # 10% tax, up to 5,000 a sale


def room(th=''):
    from PIL import Image, ImageOps
    o = os.path.join(ONE.SPRITES, 'ledger_room.webp')
    if not os.path.exists(o): ImageOps.mirror(Image.open(os.path.join(HERE, 'out', 'ledger_room.png')).convert('RGB')).save(o, quality=92)
    return C.moon(o, 'ledger_room_night.webp') if th else ONE.url('ledger_room.webp')


# every item picture on one sheet: the page holds 300 of them, too many to load (and upload) one by one
CELL, COLS = 116, 18
def sheet(pics):
    from PIL import Image
    im = Image.new('RGBA', (COLS * CELL, -(-len(pics) // COLS) * CELL))
    for k, i in enumerate(pics):
        a = Image.open(os.path.join(ONE.SPRITES, f'trim_items_{i}.png')).convert('RGBA'); z = min((CELL - 4) / a.width, (CELL - 4) / a.height); a = a.resize((max(1, round(a.width * z)), max(1, round(a.height * z))), Image.LANCZOS)
        im.alpha_composite(a, (k % COLS * CELL + (CELL - a.width) // 2, k // COLS * CELL + (CELL - a.height) // 2))
    flat = f'ledger_sheet_{hashlib.sha256(im.tobytes()).hexdigest()[:8]}.webp'; o = os.path.join(ONE.SPRITES, flat)
    if not os.path.exists(o):               # pages build side by side: nobody may see a half-written sheet
        t = f'{o}.{os.getpid()}'; im.save(t, 'WEBP', quality=90, method=6)
        try: os.replace(t, o)
        except PermissionError: os.remove(t)
    import strips; return strips.cut(flat, im.height // CELL, 3)


class Book:
    def __init__(s):
        s.con = sqlite3.connect('file:' + released.path('data/sxs_public.db') + '?mode=ro', uri=True); s.N = dict(s.con.execute('select id,name from items')); s.T = []; s.pics = []; s.isl = S.P3.data()['isl']
        s.usd = {i: json.loads(c)['USD'] for i, c in s.con.execute('select Id,CurrencyCost from TbMoneyCostInfo')}; s.dish = {}
        for r in csv.DictReader(open(os.path.join(HERE, '..', '..', 'data', 'dish_values.csv'), encoding='utf-8-sig')):
            if r['quality'] in ('Orange', 'Gold'): s.dish[int(r['dish_id'])] = dict(t=r['dish'], sum=int(float(r['ingredient_value_dawnium'])), v=int(r['dish_value_dawnium']), st=f"+{float(r['pct_per_use']):g}% {STAT.get(r['stat'], '')}", m={n: int(k) for k, n in (x.split('x', 1) for x in r['ingredients'].split(';'))})
        s.rows = {}
        for r in csv.DictReader(open(os.path.join(HERE, '..', '..', 'data', 'market_guide_table.csv'), encoding='utf-8-sig')):
            if int(r['ItemId']) in s.N and s.N[int(r['ItemId'])].isascii(): s.rows.setdefault(int(r['ItemId']), r)
        s.lock = {i for i, in s.con.execute("select ClassId from TbTradingPostItemInfo where RankLimitOp='='")}; s.gems = s.con.execute("select ClassId,MinPrice,StandardPrice,MaxPrice from TbTradingPostItemInfo where Type='Gem' and IsObsolete=0").fetchall()
    def img(s, i):
        if i not in s.pics:
            if not os.path.exists(os.path.join(ONE.SPRITES, f'trim_items_{i}.png')): S.trim(f'items/{i}')   # makes the file
            s.pics.append(i)
        return s.pics.index(i)
    def add(s, i, **k): s.T.append(dict(a=s.img(i), t=k.pop('t', None) or s.N[i], **k)); return len(s.T) - 1
    # one thing on the market, told for one list: now, early, sell, all
    def deal(s, i, ls='all'):
        if i in {g[0] for g in s.gems}: _, lo, st, hi = next(g for g in s.gems if g[0] == i); k, q, lot = 'Gems', 3, 1
        else: r = s.rows[i]; k, q, lot, lo, st, hi = KIND[r['Category']], C.QN[r['Quality']], int(r['LotSize'] or 1), int(r['MinPrice']), int(r['StandardPrice']), int(r['MaxPrice'])
        cur = LU if k in ('Recipes', 'Dishes', 'Looks') else D2; buy = sell = None; why = []; till = None; fix = 0; n = s.N[i]; W = lambda t, v=None, c=D2, o='': why.append([t, v, c, o]); low = round((lo + (hi - lo) / 3) / 5) * 5
        back = lambda p=None: W(f'{f"{lot} s" if lot > 1 else "S"}old at the usual price, after tax', net(st), D2, 'g')
        if k == 'Gear' and i in s.lock:
            buy, sell = low, st; p = n.replace(' Shard', '')
            if ls == 'sell': W(f'{lot} sold at the usual price', st); W('Left after tax', net(st), D2, 'g'); W('The highest it can go', hi)
            else: W(f'100 shards make one {p} piece', buy * 100 // lot); W('The same piece at the usual price', st * 100 // lot, D2, 'r'); back()
            till = [ISL + 1, 'Sell before you rank up to Expert', 'After that you can only trade Expert shards'] if i == 701 else [None, 'Sell before you rank up', 'Then you can only trade the next shards']
        elif k == 'Gear':
            buy, sell = low, st; W('100 pay for one Refinement, at this price', buy * 100 // lot); W('The same at the usual price', st * 100 // lot, D2, 'r'); back(); till = [3, 'Useful from Loong Haven on', 'Older gear has no Refinement']
        elif k == 'Ingredients':
            use = [(d['v'] - d['sum'], j) for j, d in s.dish.items() if n in d['m']]; use = sorted(use, key=lambda x: (x[1] not in (7608, 7609, 7658, 7659), -x[0])); buy = low if ls == 'early' else st
            if ls == 'early': buy = 30
            if use:
                d = s.dish[use[0][1]]; W(f'All {sum(d["m"].values())} ingredients for {d["t"]}, usual price', d['sum'], D2, 'r'); W(f'{d["t"]} sells for, after tax', net(d['v']), D2, 'g')
                if ls != 'early': W('What cooking it earns you' if net(d['v']) > d['sum'] else 'Pay more and cooking it loses money', net(d['v']) - d['sum'] or None, D2, 'g')
            else: back()
            if ls == 'early': W('You save on each one', st - buy, D2, 'g'); till = [ISL + 1, 'You cook with it on Aqualis', 'It costs the same everywhere, so wait for a low price']
        elif k == 'Fantomons':
            buy, sell = st, max(st, round((lo + (hi - lo) * 2 / 3) / 5) * 5); W("Raises a Fantomon's Potential"); W('The highest it can go', hi, D2, 'r'); W('Sold again from this list, after tax', net(sell), D2, 'g')
        elif k == 'Gems': sell = st; W('Left after tax', net(st), D2, 'g'); W('The highest it can go', hi)
        elif k == 'Dishes':
            fix = 1; sell = st; d = s.dish.get(i)
            if d: W('The dish sells for, after tax', net(st), D2, 'g'); W('Its ingredients sell for, after tax', net(d['sum']), D2, 'r'); W(f'Eat the first 10 yourself: {d["st"]} each')
            else: W('Left after tax', net(st), D2, 'g')
        elif k == 'Looks': fix = 1; sell = st; W('You get after tax', net(st), D2, 'g'); W('A buyer pays', st, LU, 'r'); W('Buying one to resell loses money')
        else:
            if q >= 3: buy = round(st * .625 / 100) * 100; W('The Mysterious Merchant asks', st, D2, 'r'); W('You save', st - buy, D2, 'g'); d = s.dish.get(i + 500); d and W(f'The dish gives {d["st"]}, 10 times in full')
            else: W('Never worth an auction'); W('Region shops and commissions have it')
            if ls == 'early': till = [ISL + 1, 'You cook it on Aqualis', 'Only if you see it cheap']
        v = {'sell': ['Sell', 's'], 'early': ['Buy early', 'b'], 'now': ['Good buy', 'b']}.get(ls) or (['Buy low', 'b'] if buy else ['Sell', 's'] if sell else ['Skip', 'x'])
        show = sell if ls == 'sell' or not buy else buy; tl = ['from' if show == sell and not (buy and ls != 'sell') else 'up to', cur if buy and ls != 'sell' else D2, show] if show else None
        if fix: tl = ['for', D2, st]
        return s.add(i, k=k, cu=cur, v=v, p=tl, lot=lot, bar=None if fix or k == 'Recipes' else [lo, hi, buy, sell, st], cap=[['Buy up to', buy, cur]] if k == 'Recipes' and buy else [['Fixed price', st, LU]] if fix else None, why=why, till=till, pin=till[0] if i in s.lock and ls != 'sell' and till[0] is not None else None)
    def junk(s):
        w = [['Dismantled it gives 20 shards', None, D2, ''], ['20 shards sell for', 500, D2, ''], ['Left after tax', 450, D2, 'g'], ['Luminium swaps one for one, so below that you gain', None, D2, '']]
        return s.add(20527, t='Any Mythic piece', k='Gear', cu=LU, v=['Good buy', 'b'], p=['up to', LU, 450], lot=1, bar=None, cap=[['Bid up to', 450, LU]], why=w, till=[ISL + 1, 'Sell the shards before you rank up to Expert', 'After that you can only trade Expert shards'], pin=ISL + 1)
    def shop(s, i, n, cur, price, v, why, cap=None, t=None, till=None): return s.add(i, id=i, t=t, k='', cu=cur, v=v, n=n, p=['', cur, price], lot=1, bar=None, cap=[[cap or ('Buy up to' if v[0] == 'Up to a price' else 'Price'), price, cur]], why=why, till=till, pin=None)
    # a pack: its contents, what they cost on sale in the game, and what the same money buys as a top-up
    def pack(s, i, t, money, has, note=None, times=None):
        usd = s.usd.get(money, 0); has = [(int(a), b) for a, b in has.items()] if isinstance(has, dict) else has; val = sum(SALE.get(a, 0) * b for a, b in has); rest = [s.N[a] for a, _ in has if a not in SALE]; top = usd * 345 / 4.99; x = val / top if usd else 0
        w = [['What is in it, at sale prices', round(val), D2, 'g']] + ([['A top-up for the same money', round(top), D2, 'r']] if usd else []) + ([[('Not counted: ' + ', '.join(rest[:2]) + (f' and {len(rest) - 2} more' if len(rest) > 2 else '')), None, D2, '']] if rest else [])
        v = ['Free', 'b'] if not usd else ['Best value', 'b'] if x >= 5 else ['Fair', 's'] if x >= 1.5 else ['It depends', 's'] if rest else ['Poor value', 'x']
        return s.add(i, t=t, k='', cu=0, v=v, usd=usd, x=round(x, 1) if x < 3 else round(x), p=None, lot=1, bar=None, has=[[s.img(a), s.N[a], b] for a, b in has][:8], why=w, till=[None, *note] if note else None, pin=None)


def market(B):
    now = {D2: [('Gear', [701]), ('Ingredients', [8144, 8148, 8149, 8002]), ('Fantomons', [1532, 1542, 1552])], LU: [('Gear', ['junk']), ('Recipes', [7109, 7108])]}
    early = {D2: [('For Aqualis', [8161, 8166, 8165, 8127], 2), ('For Loong Haven', [41302], 3)], LU: [('For Aqualis', [7158, 7159], 2)]}
    sell = [('Before you rank up to Expert', [701], 2), ('Any time', [41302, 1532, 1542, 1552], None), ('Dishes, once you ate 10', [7609, 7608, 7610], None), ('Looks', [58200, 58201, 58206], None)]
    mk = lambda gs, ls: [dict(h=g[0], ic=g[2] if len(g) > 2 else None, i=[B.junk() if i == 'junk' else B.deal(i, ls) for i in g[1]]) for g in gs]
    every = {c: [(k, [i for i in ([g[0] for g in B.gems] if k == 'Gems' else [i for i, r in B.rows.items() if KIND.get(r['Category']) == k])]) for k in ORDER[c]] for c in (D2, LU)}
    two = lambda d, ls: [dict(n='Dawnium', c=D2, g=mk(d[D2], ls)), dict(n='Luminium', c=LU, g=mk([x for x in d[LU] if x[1]], ls))]
    return [dict(n='Buy now', s=two(now, 'now')), dict(n='Buy early', s=two(early, 'early')), dict(n='Sell', s=[dict(n='You get Dawnium', c=D2, g=mk(sell, 'sell'))]), dict(n='Everything', all=1, s=two(every, 'all'))]


def shops(B):
    A, U, X = ['Always buy', 'b'], ['Up to a price', 's'], ['Skip', 'x']; w = lambda *r: [[x[0], x[1] if len(x) > 1 else None, x[2] if len(x) > 2 else D2, x[3] if len(x) > 3 else ''] for x in r]; G, AR, IS = 5, 7, 12
    tool = lambda i, st, worth, p: B.shop(i, 5, D2, p, U, w((f'5 save you about {st} Stamina',), (f'{st} Stamina costs, in the same shop', worth, D2, 'g'), ('The usual price', 100)), till=[None, 'Only while you need what it digs up', 'The offers change every day'])
    vault = [('Always', [B.shop(57, 30, D2, 0, A, w(('Free, once a day',), ('Usual price', 144, D2, 'g'))), B.shop(110, 2, D2, 100, A, w(('Two here', 100, D2, 'g'), ('Two anywhere else', 200, D2, 'r')), till=[None, 'Here about one day in three', 'It pays for skill prayers'])]),
             ('Up to a price', [tool(102, 27, 128, 100), tool(103, 19, 92, 92), tool(100, 17, 80, 80), tool(101, 17, 80, 80), B.shop(107, 1, D2, 80, U, w(('Half off', 80, D2, 'g'), ('The usual price', 160, D2, 'r'), ('One draw for a Fantomon',)))]),
             ('Skip', [B.shop(301, 20, D2, 160, X, w(('You get 40 a day for free',), ('20 on sale', 80))), B.shop(302, 5, D2, 75, X, w(('Island shops sell them for coins you can spend nowhere else',))), B.shop(325, 1, D2, 50, X, w(('Only opens a few side gates',), ('Buy one when a gate stops you',)))])]
    rolla = [('Always', [B.shop(110, 1, 1, 8300, A, w(('The usual sale price here', 8300, 1, 'g'), ('Full price here', 20750, 1, 'r'), ('With Dawnium', 100))), B.shop(41401, 100, 1, 6000, A, w(('Full price for 100', 6000, 1), ('Relics take thousands of it',), ('Hardly sold anywhere else',)))]),
             ('Only at 20% off or more', [B.shop(41300, 400, 1, 3200, U, w(('Full price for 400', 4000, 1, 'r'), ('At 20% off', 3200, 1, 'g'), ('Keep the Rolla for your next rank first',))), B.shop(41400, 400, 1, 3840, U, w(('Full price for 400', 4800, 1, 'r'), ('At 20% off', 3840, 1, 'g'), ('Keep the Rolla for your next rank first',)))])]
    isle = [('Always, from Shop Lv. 1', [B.shop(110, 1, IS, 100, A, w(('The first one', 100, IS, 'g'), ('The next two, each', 600, IS), ('With Dawnium', 100))), B.shop(41301, 100, IS, 100, A, w(('The first 100', 100, IS, 'g'), ('The next two hundreds, each', 600, IS), ('Every gear upgrade needs it',)))]),
            ('Always, from Shop Lv. 3', [B.shop(118, 1, IS, 500, A, w(('Two at this price', 500, IS, 'g'), ('Two more at Shop Lv. 4', 300, IS, 'g'))), B.shop(303, 2, IS, 450, A, w(('Half price', 450, IS, 'g'), ('With Dawnium', 90))), B.shop(304, 1, IS, 300, A, w(('70% off', 300, IS, 'g'), ('With Dawnium', 100)), t=None, till=[None, 'Needs Shop Lv. 4', 'Every coin you spend raises the shop'])]),
            ('Skip', [B.shop(8144, 1, IS, 450, X, w(('On the market it costs', 45), ('Coins buy better things here',))), B.shop(322, 1, IS, 1800, X, w(('Only opens side gates',), ('Buy one when a gate stops you',))), B.shop(1112, 1, IS, 1500, X, w(('Only with coins to spare',), ('A gift for a companion who likes it',)))])]
    guild = [('Always', [B.shop(110, 1, G, 500, A, w(('Three a week, each', 500, G), ('With Dawnium', 100)))]), ('Up to a price', [B.shop(301, 10, G, 400, U, w(('After the Stellatie',), ('With Dawnium', 80)), cap='Price'), B.shop(107, 1, G, 400, U, w(('Half off', 400, G, 'g'), ('Full price', 800, G, 'r')))]), ('Skip', [B.shop(112, 1, G, 1500, X, w(('Costs as much as three Stellatie',), ('Only while a wheel event runs',)))])]
    arena = [('Always', [B.shop(118, 1, AR, 500, A, w(('Three a week, each', 500, AR, 'g'), ('Full price', 1000, AR, 'r'))), B.shop(110, 1, AR, 1000, A, w(('Three a week, each', 1000, AR), ('With Dawnium', 100)))]), ('Skip', [B.shop(301, 10, AR, 800, X, w(('Buy the Covenite and Stellatie first',), ('You get 40 a day for free',))), B.shop(7609, 1, AR, 6000, X, w(('The market sells it for', 600, LU), ('The same tokens buy 6 Stellatie',)))])]
    mer = [('Always', [B.shop(110, 3, D2, 150, A, w(('Three here', 150, D2, 'g'), ('Three anywhere else', 300, D2, 'r')), till=[None, 'The merchant stays one hour', ''])]), ('Skip', [B.shop(7109, 1, D2, 800, X, w(('At auction you can get it for', 500, LU, 'g'), ('Commissions sometimes give it for free',))), B.shop(7108, 1, D2, 800, X, w(('At auction you can get it for', 500, LU, 'g'), ('Commissions sometimes give it for free',)))])]
    def one(n, c, gs):
        for h, l in gs:
            if h == 'Skip': continue
            for i in l: B.T[i]['seq'] = STEPS.get(n, {}).get(B.T[i]['id']) or [B.T[i]['p'][2]]
        return dict(n=n, cy=CYCLE.get(n, ''), s=[dict(n=B.N[c], c=c, g=[dict(h=h, ic=None, i=l) for h, l in gs])])
    return [one('Vault', D2, vault), one('Rolla shop', 1, rolla), one('Cinder Ridge', IS, isle), one('Guild', G, guild), one('Arena', AR, arena), one('Merchant', D2, mer)]


def packs(B):
    con = B.con; js = lambda t, k, i, c: json.loads(con.execute(f'select {c} from {t} where {k}=?', (i,)).fetchone()[0] or '{}'); add = lambda *d: dict(sum((collections.Counter(x) for x in d), collections.Counter()))
    def fund(f, c):
        o = collections.Counter()
        for r, in con.execute(f'select {c} from TbActivityGrowthFundRewardInfo where FundId=?', (f,)): o.update(json.loads(r or '{}'))
        return dict(o)
    def bp(c):
        o = collections.Counter()
        for l, in con.execute(f'select {c} from TbBattlePassLevelInfo where Id=1'):
            for i in json.loads(l or '[]'):
                for ids, n, p in con.execute('select IdList,CountList,Percent from TbRewardRuleInfo where Id=?', (i,)):
                    ids, n = json.loads(ids), json.loads(n)
                    if len(ids) == 1 and n: o[str(ids[0])] += int(n[0] * p)
        return dict(sorted(((a, b) for a, b in o.items() if int(a) in B.N), key=lambda x: -SALE.get(int(x[0]), 0) * x[1]))
    P = B.pack; g = lambda *l: [dict(h=h, ic=None, i=i) for h, i in l if i]
    def split(l):
        by = collections.OrderedDict((k, []) for k in ('Best value', 'Fair', 'It depends', 'Poor value'))
        for i in sorted(l, key=lambda i: -B.T[i]['x']): by[B.T[i]['v'][0]].append(i)
        return g(('Best value', by['Best value']), ('Fair', by['Fair']), ('Depends on whether you need it', by['It depends']), ('Poor value', by['Poor value']))
    two = lambda n, paid, free: dict(n=n, s=[dict(n='Paid', c=0, g=split(paid)), dict(n='Free', c=0, g=g(('Free for everyone', free)))])
    pas = [P(2, 'Monthly Pass', 3002, {'2': 6000, '15': 300}, ['200 Dawnium a day for 30 days', 'You have to log in to get it']), P(110, '7-Day Prayer', 6801, {'15': 680, '110': 70}, ['10 Stellatie a day for 7 days', 'You have to log in to get it']), P(118, 'Pilgrimage Pass', 6801, bp('AdvancedReward'), ['Only if you finish all the levels', 'You keep the free rewards either way'])]
    fun = [P(2, 'Season Fund', 9801, fund(2002, 'PayRewards'), ['Paid out bit by bit', 'As you get further in the season']), P(107, 'Growth Fund: Fantomons', 12801, fund(1001, 'PayRewards'), ['Paid out from level 40 to 70', '10 more every two levels']), P(301, 'Growth Fund: Badges', 12801, fund(2001, 'PayRewards'), ['Paid out from level 5 to 160', 'You wait a long time for the last ones'])]
    wk = [(json.loads(a), m) for a, m in con.execute('select Award,MoneyCostId from TbWeeklyPayGiftInfo where GroupId=1 order by GiftId')]; nm = ['', 'Battle Essence Pack', 'Forging Pack', 'Chrono Sand Pack', 'Affinity Pack', 'Prayer Pack', 'Premium Prayer Pack']; pic = [2, 42200, 41301, 41400, 53002, 110, 118]
    day = [json.loads(a) for a, in con.execute('select Award from TbDailyPayGiftInfo where GroupId=1 order by GiftId')]; dm = [m for m, in con.execute('select MoneyCostId from TbDailyPayGiftInfo where GroupId=1 order by GiftId')]
    top = con.execute('select MoneyCostId,FixAward,FirstExtraAward,NotFirstExtraAward from TbDirectPayInfo order by Id').fetchall()
    first = [P(15, f'{json.loads(f)["15"]} Luminium, first time', m, add(json.loads(f), json.loads(x)), ['Every size doubles once', 'Later you get far less extra']) for m, f, x, l in top]; later = [P(15, f'{json.loads(f)["15"]} Luminium', m, add(json.loads(f), json.loads(l))) for m, f, x, l in top]
    return [two('Passes', pas, [P(2, 'Pilgrimage, free side', 0, bp('NormalReward'), ['For everyone', 'If you finish all the levels'])]), two('Funds', fun, [P(107, 'Growth Fund, free side', 0, fund(1001, 'Rewards')), P(2, 'Season Fund, free side', 0, fund(2002, 'Rewards'))]),
            two('Weekly', [P(pic[k], nm[k], m, a) for k, (a, m) in enumerate(wk) if m], [P(2, 'Weekly gift', 0, wk[0][0], ['Once a week', 'In the shop, with the weekly packs'])]), dict(n='Daily', s=[dict(n='Paid', c=0, g=split([P([742, 722, 723][k], ['Skill Pack', 'Relic Pack', 'Mythic Relic Pack'][k], dm[k], a) for k, a in enumerate(day)]))]),
            dict(n='Top up', s=[dict(n='Paid', c=0, g=g(('First time', first), ('After that', later)))])]


def data():
    B = Book(); tabs = [dict(n='Market', l=market(B)), dict(n='Shops', l=shops(B)), dict(n='Packs', l=packs(B))]
    cu = {c: B.img(c) for c in (1, 2, 5, 7, 12, 15)}; u, rows = sheet(B.pics)
    return dict(T=B.T, tabs=tabs, sh=[u, COLS, rows], cu=cu, cn={c: B.N[c] for c in (1, 2, 5, 7, 12, 15)})


def page(th=''):
    I = S.P3.data()['isl']; D = data(); u, c, n = D['sh']; css = S.kit.images() + C.CSS.replace('F1', F1).replace('F2', F2) + open(os.path.join(HERE, 'market.css'), encoding='utf-8').read().replace('F1', F1).replace('F2', F2)
    ic = lambda i: f'<div class="ic{" on" if i == ISL else ""}"><i class="im ki{i}"></i>' + (f'<span>{I[i]["n"]}<small>Level {I[i]["cap"]}</small></span>' if i == ISL else '') + '</div>'
    head = f'<div class="sbar"><div><a class="hm" href="#" aria-label="Back to the home">{HOME}</a><div class="tbs"></div><div class="en"><input class="fnd" type="search" placeholder="Find an item" aria-label="Find an item"></div></div><div>{"".join(map(ic, range(8)))}<u class="ln"></u><div class="sg lsts"></div></div></div>'
    css += f'.mkt .im.pic{{background-size:{c * 100}% {n * 100}%}}'
    return f'<style>{css}</style><div class="cst sh mkt {th}"><div class="lrm" style="background-image:url({room(th)})"></div>{head}<div class="in" ref="{{{{root}}}}"></div></div><!--SCRIPT-->const D = {json.dumps(D, ensure_ascii=False, separators=(",", ":"))};\n' + __import__('strips').JS + open(os.path.join(HERE, 'market.js'), encoding='utf-8').read()


def phone(th=''):
    """The Ledger on a phone (30 Dec): the same lists as rows, tap one and its ledger page slides up. In the shops you tick off what you bought, with the row of the event shop."""
    import p_phonehome as P
    rd = lambda n: open(os.path.join(HERE, n), encoding='utf-8').read(); D = data(); u, c, n = D['sh']; D['have'] = HAVE
    css = S.kit.images() + (C.CSS + rd('market.css') + rd('market_phone.css')).replace('F1', F1).replace('F2', F2) + f'.mkt .im.pic{{background-size:{c * 100}% {n * 100}%}}' + P.shell_css(th)
    js = __import__('strips').JS + rd('market.js').replace('class Component extends', 'class Ledger extends') + rd('market_phone.js')
    find = '<label class="fdl"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.8" stroke-linecap="round" aria-hidden="true"><circle cx="10.500" cy="10.500" r="6.500"/><path d="M15.500 15.500 21 21"/></svg><input class="fnd" type="search" placeholder="Find an item" aria-label="Find an item" enterkeyhint="search"></label>'
    return (f'<style>{css}</style><div class="cst sh fh mkt mkp {th}"><div class="pbg" style="background-image:url({room(th)})"></div><div class="tp"><h1>Ledger</h1>{find}</div><div class="tbs"></div><div class="lsts"></div>'
            f'<div class="in" ref="{{{{root}}}}"></div>{P.rest("", "Ledger_Phone", th)}</div><!--SCRIPT-->{P.FACEJS}const D = {json.dumps(D, ensure_ascii=False, separators=(",", ":"))};\n' + js)


HAVE = {2: 420, 1: 41260, 12: 1180, 5: 2300, 7: 3400}      # example amounts, the same as on the Storage page
BOARDS = [('Ledger_Phone_L.dc.html', 'Ledger · phone · day', phone, 390, 844), ('Ledger_Phone_D.dc.html', 'Ledger · phone · night', lambda: phone('dk'), 390, 844), ('Market_L.dc.html', 'Ledger · day', page, 1440, 900), ('Market_D.dc.html', 'Ledger · night', lambda: page('dk'), 1440, 900)]
