"""Storage chest (25 Dec, sixth picture): what you own that has no page of its own, in the game's own painted storeroom (out/storeroom.png, Trade/Auction/BgFollow). Tiles with a ring like the dishes; what you pick lies in the copper bowl.
Gear, gems and set shards are on the Gear page, ingredients and dishes at the Alchemy Pot (user, 25 Dec). A full ring = what the account can use now (FULL), orange = twice that or more.
Amounts are an example: the Sorcerer on Cinder Ridge from the home. Prices: TbTradingPostItemInfo (standard, lowest, highest), first tax band 10%. Logic in chest.js."""
import released
import json, os, sqlite3
import p_setup as S, p_shrine as A, p_one as ONE
from p_relics3 import HOME
from p_cabinet import F1, F2
HERE = A.HERE if hasattr(A, 'HERE') else os.path.dirname(os.path.abspath(__file__))
UP = ['Rank up to Expert I']
# shelf: item, amount, what it is for, where it comes from, page it is used on, [goal, amount]
SHELVES = [
    ('Currency', [
        (1, 41260, 'Upgrades, ranking up and shops', 'Quests, monsters and the Cart', None, [UP[0], 64800]),
        (2, 420, 'Shops and the Trading Post', 'Daily tasks and selling', None, None),
        (15, 820, 'Auction House, dishes and gift boxes. Swaps 1 to 1 for Dawnium', 'Packs and passes', None, None),
        (11, 640, "Verdantglade's shop", 'Verdantglade', None, None),
        (12, 1180, "Cinder Ridge's shop", 'Cinder Ridge', None, None),
        (5, 2300, 'Guild shop', 'Your guild', None, None),
        (7, 3400, 'Arena shop', 'Arena, every day', None, None),
        (3, 85, 'Affection Chests, 25 each', 'Commissions and helping friends', None, None),
        (25, 12, 'Fantomon shop', 'Fantomon Chests', 'Pets', None)]),
    ('Upgrades', [
        (40501, 38, 'Ranking up', 'Cinder Ridge', 'Map', [UP[0], 50]),
        (43024, 3, 'Ranking up', 'Monsters', 'Map', [UP[0], 5]),
        (41300, 8420, 'Gear levels', 'Mines, dungeons and the Cart', 'Gear', None),
        (41301, 1860, 'Gear levels', 'Quests, dungeons and island shops', 'Gear', None),
        (42200, 15210, 'Skill levels', 'Monsters and the Cart', None, None),
        (41400, 4300, 'Relic levels', 'Quests and the Cart', 'Relics', None),
        (41401, 120, 'Relic levels', '5 Chrono Sand make one', 'Relics', None),
        (354, 34, 'Sorcerer class level', 'Skill wishes', None, None),
        (42000, 22400, 'Cart levels', 'The Cart', None, None),
        (42001, 19800, 'Cart levels', 'The Cart', None, None)]),
    ('Wishes and shards', [
        (110, 46, 'Skill wishes', 'Quests, ranking up and shops', None, None),
        (118, 8, 'Premium skill wishes', 'Class ranks and island shops', None, None),
        (301, 140, 'Relic wishes, 10 each', 'Island shops and quests', 'Relics', None),
        (302, 22, 'Relic wishes, 10 each', 'Island shops and quests', 'Relics', None),
        (303, 3, 'Relic wishes, 10 each', 'Island shops and quests', 'Relics', None),
        (107, 9, 'Fantomon Chests', 'Adventures and shops', 'Pets', None),
        (730, 14, 'Stars on any Rare relic', 'Events and shops', 'Relics', None),
        (731, 5, 'Stars on any Epic relic', '6 Rare ones make one', 'Relics', None)]),
    ('Pets and gifts', [
        (1500, 64, 'Pet levels', 'The Cart and dungeons', 'Pets', None),
        (1501, 12, 'Pet levels', 'Dungeons and shops', 'Pets', None),
        (1530, 18, 'Pet Potential', 'Dungeons and events', 'Pets', None),
        (1540, 22, 'Pet Potential', 'Dungeons and events', 'Pets', None),
        (1542, 2, 'Pet Potential', '4 Bronze Wool make one', 'Pets', None),
        (1799, 4, 'Stars on any Epic pet', 'Events', 'Pets', None),
        (1114, 6, 'Affinity', 'Commissions and companions', 'Companions', None),
        (1124, 9, 'Affinity', 'Commissions and companions', 'Companions', None),
        (1134, 5, 'Affinity', 'Commissions and companions', 'Companions', None)]),
    ('Unopened', [
        (9152, 4, 'Raw Ore', 'Events and quests', None, None),
        (721, 6, 'A random Epic relic shard', 'Events and quests', 'Relics', None),
        (741, 3, 'A random Epic skill shard', 'Events and quests', None, None),
        (58206, 1, 'A weapon look', 'Drops and events', 'Wardrobe', None),
        (58200, 2, 'A weapon look', 'Drops and events', 'Wardrobe', None)]),
    ('Tools', [
        (100, 12, 'Material Realm: Raw Ore', 'Daily tasks and the Vault', None, None),
        (101, 9, 'Material Realm: Rolla', 'Daily tasks and the Vault', None, None),
        (102, 7, 'Material Realm: Battle Essence', 'Daily tasks and the Vault', None, None),
        (103, 10, 'Material Realm: Chrono Sand', 'Daily tasks and the Vault', None, None),
        (117, 3, 'One more commission', 'Quests and the Vault', 'Companions', None),
        (120, 5, '2 hours of Bed XP at once', 'Passes, or 400 Dawnium', None, None),
        (115, 55, 'Lucky Bingo, 20 for a draw', 'Affection Chests', None, None),
        (320, 1, 'Opens a locked gate', 'Shops and passes', 'Map', None)])]
# left over in this example: more than you can use
SPARE = {58200: 2, 58206: 1, 1542: 2}
# what "full" is: amount, why. From the tables (level 70, the example player): gear, skills, relics, class, Cart, ranks. The others are an example until the engine fills them in
FULL = {1: (64800, 'Ranking up to Expert I'), 40501: (50, 'Ranking up to Expert I'), 43024: (5, 'Ranking up to Expert I'),
        41300: (26900, 'One more level on all your gear'), 41301: (1950, 'One more level on all your gear'), 42200: (24200, 'One more level on all your skills'),
        41400: (3750, 'One more relic level'), 41401: (750, 'One more relic level'), 354: (35, 'Your next Sorcerer level'),
        42000: (26935, 'One more level on your whole Cart'), 42001: (26870, 'One more level on your whole Cart'),
        110: (10, 'Ten skill wishes'), 118: (10, 'Ten premium skill wishes'), 301: (100, 'Ten relic wishes'), 302: (100, 'Ten relic wishes'), 303: (100, 'Ten relic wishes'), 107: (10, 'Ten Fantomon Chests'),
        730: (40, 'The next star on a Rare relic'), 731: (60, 'The next star on an Epic relic'),
        2: (545, ''), 15: (1000, 'Example'), 11: (3900, 'Shop Lv. 3'), 12: (2100, 'Shop Lv. 2'), 115: (80, 'Lucky Bingo'), 5: (3000, 'Six Stellatie a week'), 7: (1500, 'Three Covenite a week'), 3: (25, 'One Affection Chest'), 25: (18, 'A Legendary Fantomon'),
        1500: (60, 'Example'), 1501: (40, 'Example'), 1530: (30, 'Example'), 1540: (30, 'Example'), 1542: (4, 'Example'), 1799: (10, 'Example'), 1114: (10, 'Example'), 1124: (10, 'Example'), 1134: (10, 'Example')}
# what each currency is for, first things first (user, 25 Dec: "give everything a little slice of the pie"): picture, name, how many, cost, 's' = save it for this, where or when, what the slice takes this week (None = not in the pie, only on the list)
# The Vault and the Shop draw their goods and discounts daily: a list to buy whenever it is there, with the most it is worth paying per offer ('?'). With game data read, TODAY gives the real price instead
# Rank: planner hold. Lucky Bingo: only Destiny Fruit counts (task 11601, 20 a draw, 80 fill it, PL096); no released Bingo uses the Dawnium task 11600. Buys: shop_buy_guide.md, kingdom_offers.csv, TbShopGoodsInfo, TbShopGoodsPriceOffInfo. The weekly amounts and "in 5 days" are examples; the planner fills this in later
RK, BG = 'skills/CharacterRank_4', 'items/3000'
def rank(n, line=''): return (RK, 'Rank up to Expert I', 1, n, 's', line, n)
def bingo(n): return (BG, 'Lucky Bingo', 1, n, 's', 'in 5 days', n)
PIE = {1: [rank(64800), (41401, None, 120, 5760, '?', 'Shop', 5760)],
       2: [(110, None, 2, 100, '?', 'Vault', 200), (102, None, 5, 100, '?', 'Vault', 240), (1112, None, 1, 105, '?', 'Vault', 105), (103, None, 5, 92, '?', 'Vault', None)],
       25: [(1798, 'Legendary Fantomon', 1, 18, 's', 'Fantomon shop', 18)],
       11: [(110, None, 1, 600, '', "Verdantglade's shop", 600), (302, None, 10, 900, '', "Verdantglade's shop", 900)],
       12: [(41301, None, 200, 1200, '', "Cinder Ridge's shop", 1200)],
       5: [(110, None, 6, 3000, '', 'Guild Shop', 3000), (301, None, 30, 1200, '', 'Guild Shop', 1200)],
       7: [(118, None, 3, 1500, '', 'Arena Shop', 1500), (110, None, 3, 3000, '', 'Arena Shop', 3000)],
       3: [(6001, None, 1, 25, '', 'Refined Ore, Raw Ore and gifts', 25)], 115: [bingo(80)],
       **{i: [rank(None, 'they give more after that')] for i in (100, 101, 102, 103)}}
TODAY = {(2, 110): 100, (2, 102): 50, (2, 1112): 135, (2, 103): None, (1, 41401): 5040}   # an example of a day read from the game: None = not on sale
# island shops: spent there so far (example), next shop level, spent in all for it, what it opens (TbShopLevelGroupInfo, data/kingdom_offers.csv)
SHOP = {11: (4100, 3, 8000, 'Covenite at half price'), 12: (1400, 2, 3500, 'More Stellatie and Epic badges')}
LAST = {40501: 'Expert I is the last rank that needs them. After that they have no use.'}   # TbPlayerSubRankInfo
INSIDE = {9152: (41300, 530), 58200: (38200, 1), 58206: (38206, 1)}   # TbChestInfo
NEW = {1: 3200, 2: 90, 41300: 530, 40501: 8, 42200: 1240, 301: 10, 1500: 6, 721: 1}   # example: since the last scan
QN = {'White': 0, 'Blue': 1, 'Purple': 2, 'Orange': 3, 'Gold': 4, 'Red': 5}


EYE = {25: 1.45}   # by eye: thin leaves around a small crystal; from 1.4 up fewer lie side by side


def body(i):
    """How large the thing itself is drawn inside its icon: [factor to make all cover the same area, middle x, middle y (0 to 1)]. Loose sparkles don't count."""
    from PIL import Image; from scipy import ndimage; import numpy as np
    S.trim(f'items/{i}'); im = Image.open(os.path.join(ONE.SPRITES, f'trim_items_{i}.png')).convert('RGBA'); w, h = im.size; k = max(w, h); a = np.array(im.getchannel('A')) > 150
    lab, n = ndimage.label(a); big = max(range(1, n + 1), key=lambda j: (lab == j).sum()); m = lab == big; ys, xs = np.where(m)
    f = (m.sum() / (k * k)) ** .5; return [EYE.get(i) or round(min(1.39, .74 / f), 2), round(((xs.min() + xs.max()) / 2 + (k - w) / 2) / k, 3), round(((ys.min() + ys.max()) / 2 + (k - h) / 2) / k, 3)]


def inside(con, i):
    if i not in INSIDE: return None
    j, n = INSIDE[i]; return [S.trim(f'items/{j}'), con.execute('select name from items where id=?', (j,)).fetchone()[0], n]


def pie(con, i):
    if i not in PIE: return None
    o = []
    for a, n, c, p, k, line, w in PIE[i]:
        nm = n or con.execute('select name from items where id=?', (a,)).fetchone()[0]
        o.append([S.trim(a if isinstance(a, str) else f'items/{3 if a == 6001 else a}'), nm, c, p, k, line, w, TODAY.get((i, a), 0)])
    return o


def full(i):
    c = [x[6] for x in PIE.get(i, []) if x[3] is None or x[6]]; return (sum(c), '') if c and all(c) else FULL.get(i)


def shelves():
    """On the website everything a rank ever asks for has its own shelf at the end; the example's two stand among the upgrades."""
    import core, map_hunt
    if not core.MODE.get('site'): return SHELVES
    H = json.load(open(os.path.join(HERE, 'map_hunt.json'), encoding='utf-8')); need = {}
    for r in H['ranks']:
        for i, q in r['it']: need.setdefault(i, (q, 'Ranking up to ' + r['n']))
    FULL.update(need); L = [(n, [x for x in l if x[0] not in need]) for n, l in SHELVES]
    return L + [('Ranking up', [(i, 0, 'Ranking up', map_hunt.source(i), 'Map', ['', q]) for i, (q, _) in need.items()])]


def data():
    con = sqlite3.connect('file:' + released.path('data/sxs_public.db') + '?mode=ro', uri=True); T = []
    from newstart import ZH; SH = shelves()
    for _, l in SH:
        for i, n, use, src, page, goal in l:
            name, q = con.execute('select name,quality from items where id=?', (i,)).fetchone(); name = ZH.get(i, name); p = con.execute('select StandardPrice,MinPrice,MaxPrice,TradeFixedCount from TbTradingPostItemInfo where ClassId=? and IsObsolete=0', (i,)).fetchone()
            T.append(dict(id=i, n=n, t=name, q=QN[q], u=use, f=src, p=page, g=goal, c=p, s=SPARE.get(i, 0), a=S.trim(f'items/{i}'), m=full(i), l=LAST.get(i), w=NEW.get(i, 0), v=inside(con, i), z=body(i), o=SHOP.get(i), b=pie(con, i)))
    k = 0; sh = []
    for n, l in SH: sh.append([n, list(range(k, k + len(l)))]); k += len(l)
    return dict(T=T, sh=sh, dw=S.trim('items/2'))


CSS = A.CSS[A.CSS.index('.sh *'):A.CSS.index('/* the stone wall */')] + open(os.path.join(HERE, 'chest.css'), encoding='utf-8').read()


def moon(day, f):
    """The same room by night: moonlit blue, what shines stays warm."""
    from PIL import Image; import numpy as np
    o = os.path.join(A.SPRITES if hasattr(A, 'SPRITES') else ONE.SPRITES, f)
    if not os.path.exists(o):
        a = np.asarray(Image.open(day).convert('RGB')).astype(float) / 255; g = a.mean(2, keepdims=True); lit = np.clip((g - .74) / .26, 0, 1) ** 1.5
        n = (a * .72 + g * .28) * np.array([.36, .37, .60]) + np.array([.012, .014, .045]); n = n * (1 - lit * .45) + a * np.array([.95, .74, .52]) * lit * .45
        Image.fromarray((n.clip(0, 1) * 255).astype('uint8')).save(o, quality=90)
    return ONE.url(f)


def room(th=''):
    from PIL import Image
    f = 'storeroom.webp'; o = os.path.join(A.SPRITES if hasattr(A, 'SPRITES') else ONE.SPRITES, f)
    if not os.path.exists(o): im = Image.open(os.path.join(HERE, 'out', 'storeroom.png')).convert('RGB').crop((0, 0, 1452, 1000)); im.save(o, quality=90)
    return moon(o, 'storeroom_night.webp') if th else ONE.url(f)


def page(th='', live=False):
    css = CSS.replace('F1', F1).replace('F2', F2)
    head = '<div class="sbar one"><div><a class="hm" href="#" aria-label="Back to the home">' + HOME + '</a><div class="gps"></div><div class="en"></div></div></div>'
    return f'<style>{css}</style><div class="cst sh {th}"><div class="rm" style="background-image:url({room(th)})"></div><div class="shd"></div>{head}<div class="in" ref="{{{{root}}}}"></div></div><!--SCRIPT-->const D = {json.dumps(dict(data(), live=live), ensure_ascii=False, separators=(",", ":"))};\n' + open(os.path.join(HERE, 'chest.js'), encoding='utf-8').read()


def phone(th=''):
    """The same storage on a phone (29 Dec): groups as pictures on top, three tiles in a row, tap one and it slides up with the bowl. Same data and logic; the bar and More come from p_phonehome."""
    import p_phonehome as P
    rd = lambda n: open(os.path.join(HERE, n), encoding='utf-8').read(); d = data(); st = room(th)
    d['ic'] = [S.trim(f'items/{i}') for i in (1, 41300, 110, 1500, 721, 103, 40501)]      # the seventh: Ranking up, on the website
    css = (CSS + rd('chest_phone.css')).replace('F1', F1).replace('F2', F2)
    js = rd('chest.js').replace('class Component extends', 'class Chest extends') + rd('chest_phone.js')
    return (f'<style>{css}{P.shell_css(th)}</style><div class="cst sh fh ph {th}"><div class="pbg" style="background-image:url({st})"></div><div class="tp"><h1>Storage</h1><div class="en"></div></div><div class="gps"></div>'
            f'<div class="in" ref="{{{{root}}}}" data-room="{st}"></div>{P.rest("storage", "Chest_Phone", th)}</div>'
            f'<!--SCRIPT-->{P.FACEJS}const D = {json.dumps(dict(d, live=False), ensure_ascii=False, separators=(",", ":"))};\n' + js)


BOARDS = [('Chest_Phone_L.dc.html', 'Storage · phone · day', phone, 390, 844), ('Chest_Phone_D.dc.html', 'Storage · phone · night', lambda: phone('dk'), 390, 844),
          ('Chest_L.dc.html', 'Storage chest · day', page, 1440, 900), ('Chest_D.dc.html', 'Storage chest · night', lambda: page('dk'), 1440, 900)]
