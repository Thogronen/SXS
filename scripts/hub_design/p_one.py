"""One-screen home. Under the island (user's brief, 2026-12-22):
profile card (picture, class, gear, techniques | charms) + a path of targets on the graphite bar, each with its steps in order.
The objects are the buttons: no labels, no outlines. Airship, tree and owl move a little all the time; Bed bubbles and Cart sparkles show when they are full; hover only lights things up.
Everything outside the panels is moved by CSS, so the scene behind is exported without the objects (extract_home_scene.py --bare)."""
import functools, hashlib
import released
import json, math, re, sqlite3
from core import *
from p_scene import LAYOUT, HS
import p_airship as air
from ship_moor import MOOR
L, D = '', 'dk'

W, H = 1440, 900
PAN_R = 4300                            # panorama px shown left to right: 0 .. the far side of the house
S = W / PAN_R
GROUND = 505                            # screen y of the grass
PY0 = round(2720 - GROUND / S)
SKY_DAY, SKY_NIGHT = ((74, 132, 186), (166, 204, 224)), ((18, 28, 56), (46, 62, 96))
EXTRA = json.load(open(os.path.join(HS, 'extra_boxes.json')))
READY = os.path.join(ICONS, 'home', 'ready')
EXTRA['BedFull'] = LAYOUT['pieces']['Bed']['box']


def ready_art():
    """The Bed with its puffed quilt (the game's 'full' state), the owl with a book, and the sparkle as a see-through sprite."""
    p = os.path.join(HS, 'pieces', 'BedFull.png')
    if not os.path.exists(p):
        r = {x['file']: x for x in json.load(open(os.path.join(READY, 'Bed.json'))) if 'off' in x}
        b, qu = r['homeBed.png'], r['bedQuilt_Plump.png']
        im = Image.open(os.path.join(READY, 'homeBed.png')).convert('RGBA'); quilt = Image.open(os.path.join(READY, 'bedQuilt_Plump.png')).convert('RGBA')
        im.alpha_composite(quilt, (round(qu['off'][0] - b['off'][0]), round(b['off'][1] + im.height - qu['off'][1] - quilt.height)))
        x0, y0, x1, y1 = EXTRA['BedFull']; im.resize((x1 - x0, y1 - y0), Image.LANCZOS).save(p)
    p = os.path.join(SPRITES, 'fx_star.png')
    if not os.path.exists(p):
        a = Image.open(os.path.join(READY, 'Fx_GuangDian_0003.png')).convert('L').resize((96, 96), Image.LANCZOS)
        im = Image.new('RGBA', a.size, (255, 246, 205, 0)); im.putalpha(a.point(lambda v: min(255, int(v * 1.5)))); im.save(p)
    p = os.path.join(SPRITES, 'fx_bubble.png')
    if not os.path.exists(p): Image.open(os.path.join(READY, 'Fx_XingZhuang_106.png')).save(p)




def url(flat):
    NEEDED.add(flat)
    if MODE['canvas']:
        blobs = _blobs()
        if flat not in blobs:
            if not MODE.get('site'): raise KeyError('not uploaded: ' + flat)
            blobs[flat] = '/_blob/' + hashlib.md5(flat.encode()).hexdigest()      # the website takes the local file; build_site.py finds it by this name
        return blobs[flat]
    return '../../sprites/' + flat


@functools.lru_cache(None)
def _blobs():
    return json.load(open(BLOBS_FILE))


def scene(night):
    flat = f'home_bare_{"night" if night else "day2"}.jpg'
    out = os.path.join(SPRITES, flat)
    if not os.path.exists(out):
        src = os.path.join(HS, 'panorama' + ('_night' if night else '') + '_bare.png')
        im = Image.open(src).convert('RGBA').crop((0, PY0, PAN_R, PY0 + round(H / S)))
        bg = Image.new('RGBA', im.size)
        top, bot = SKY_NIGHT if night else SKY_DAY
        for y in range(im.size[1]):
            t = min(1, y / (im.size[1] * .6))
            bg.paste(tuple(int(a + (b - a) * t) for a, b in zip(top, bot)) + (255,), (0, y, im.size[0], y + 1))
        bg.alpha_composite(im)
        bg.convert('RGB').resize((W, H), Image.LANCZOS).save(out, quality=88, optimize=True)
    return url(flat)


# piece -> in-game name, what it opens, one line. Drawn back to front.
STATIONS = [
    ('FruitTree', 'Arborisfatum', 'Pets', 'Wishes, your list, tiers and lineup'),
    ('AstrologicalDestiny', 'Astral Destiny', 'Calendar', 'Events, islands and levels to come'),
    ('Owl', 'Owl', 'Wiki', 'Look anything up'),
    ('BedFull', 'Bed', 'Level', 'Level, XP and stats'),
    ('Desk', 'Workbench', 'Relics', 'Relic tiers and sets'),
    ('Danlu', 'Alchemy Pot', 'Dishes', 'Dishes, ingredients, dismantling'),
    ('DiningTable', 'Telephone', 'Companions', 'Affection, tiers, commissions'),
    ('StorageBox', 'Storage Chest', 'Inventory', 'What you are holding'),
    ('CartFull', 'Cart', 'Resources', 'Waiting to be collected'),
    ('StatueOfGod', 'Goddess Statue', 'Skills and classes', 'Skill wishes and class breakdowns'),
    ('GachaChest', 'Aeonic Gacha', 'Relic gacha', 'Odds, and whether to pull or save'),
    ('VendingMachine', 'Vendor Booth', 'Ledger', 'Income, spending, what is worth buying'),
]


def sbox(p):
    x0, y0, x1, y1 = EXTRA[p] if p in EXTRA else LAYOUT['pieces'][p]['box']
    return round(x0 * S), round((y0 - PY0) * S), round(x1 * S), round((y1 - PY0) * S)


CALM = [('Bed',), ('Cart',)]            # the same two while they are still filling up
# short name under or over each object: (text, centre x, top y) in screen px
NAMES = {'FruitTree': ('Pets', 640, 350), 'AstrologicalDestiny': ('Calendar', 1131, 208), 'Owl': ('Wiki', 1051, 325), 'BedFull': ('Level', 1156, 403),
         'Desk': ('Relics', 1279, 332), 'Danlu': ('Dishes', 1313, 392), 'DiningTable': ('Companions', 1251, 505), 'StorageBox': ('Inventory', 1152, 441),
         'CartFull': ('Resources', 569, 503), 'StatueOfGod': ('Skills and classes', 770, 393), 'GachaChest': ('Relic gacha', 846, 510), 'VendingMachine': ('Ledger', 915, 394),
         'Airship': ('News and map', 200, 500)}
CART_LEFT = '2 h 14 m'                  # example: time since the last claim is something only the player's own tap can tell us
Q = 2                                   # sheet resolution against screen px


def sheet(night):
    """All movable objects in one image. Returns (url, {piece: x offset}, sheet w, sheet h) in screen px."""
    flat = f'home_objects3_{"night" if night else "day"}.png'
    ready_art()
    pos, x, h = {}, 0, 0
    for p, *_ in STATIONS + CALM:
        x0, y0, x1, y1 = sbox(p); pos[p] = x; x += x1 - x0 + 4; h = max(h, y1 - y0)
    out = os.path.join(SPRITES, flat)
    if not os.path.exists(out):
        sh_ = Image.new('RGBA', (x * Q, h * Q), (0, 0, 0, 0))
        for p, *_ in STATIONS + CALM:
            x0, y0, x1, y1 = sbox(p)
            im = Image.open(os.path.join(HS, 'pieces', p + '.png')).convert('RGBA').resize(((x1 - x0) * Q, (y1 - y0) * Q), Image.LANCZOS)
            if night:                   # the same tint the extractor gives everything at night
                r, g, b, a = im.split()
                im = Image.merge('RGBA', (r.point(lambda v: v * .52), g.point(lambda v: v * .58), b.point(lambda v: v * .82), a))
            sh_.paste(im, (pos[p] * Q, 0))
        sh_.save(out, optimize=True)
    return url(flat), pos, x, h


# ---------- the plan shown (server day 12 of the engine run, amounts from the tables) ----------
MULT = json.loads(sqlite3.connect('file:' + released.path('data/sxs.db') + '?mode=ro', uri=True).execute('select Nums from TbLevelNumber where Id=6').fetchone()[0])
ELITE3, EXPERT1 = MULT[7], MULT[8]
one = lambda sql: json.loads(q(sql)[0][0])
ESSENCE = 8 * one('select LevelCostItems from TbSkillSlotUpgradeMaterialInfo where Level=70')['42200']      # 8 slots, 70 to 71
ORE = 5 * one('select Items from TbEquipUpgradeMatInfo where UpgradeLevel=49')['41300']                     # 5 pieces, +48 to +49
REFINED = one('select Items from TbEquipUpgradeMatInfo where UpgradeLevel=50')['41301']
ST_FIGHT = 5 * math.ceil(ESSENCE / (150 * EXPERT1))        # facts E001: a kill gives 150 x rank multiplier for 5 Stamina
ST_MINE = 5 * math.ceil(ORE / (120 * EXPERT1))             # an iron vein gives 120 x rank multiplier for 5 Stamina
MORE = round((EXPERT1 / ELITE3 - 1) * 100)
E12 = air.DAY[12]
ITEMS_IN = next(s for s in E12['steps'] if s['id'] == 'promote')['how'].split('. ')[0]
REGIONS = next(s for s in E12['steps'] if s['id'] == 'clear')['how'].split(' ')[0]

BED_XP = re.search(r'[\d,]{4,}', next(s for s in E12['steps'] if s['id'] == 'bed')['how']).group(0)
NEEDS = [(n, *re.match(r'([\d,]+) (.+)', n).groups()) for n in re.split(r', (?=\d)', ITEMS_IN.replace('Hand in ', ''))]
ICON = {'Spiky Ball': 'items/43024', 'Copper Rose': 'items/40501', 'Rolla': 'items/1'}

# picture, size, target, why, steps in order: (what, extra html, small reason)
PLAN = [
    ('skills/CharacterRank_4', 46, 'Expert I', 'Rank up',
     [('Rank up', 'ITEMS', 'on your Character page'), ('Claim the Bed', '', f'{BED_XP} XP, no longer lost to the cap')]),
    ('equipment/20600', 48, 'All gear to +49', '',
     [('Claim the Cart', 'CART', 'its ore goes into this'), ('Mine iron veins', ST_MINE, f'they pay {MORE}% more at Expert I'), ('Upgrade all five pieces', '', '')]),
    ('skills/10028', 43, 'Skills to 71', '',
     [('Fight monsters', ST_FIGHT, f'they pay {MORE}% more at Expert I'), ('Level all eight slots', '', '')]),
    ('home/UI_Home_Home_Atlas/bottombar_world', 46, 'Aqualis III', f'{REGIONS} regions to go',
     [('Clear your way up to Aqualis III', '', '')]),
]
TOOL = 'home/UI_Home_Home_Atlas/bottombar_'
GEAR = [('equipment/20600', 48), ('equipment/25000', 48), ('equipment/22100', 48), ('equipment/22600', 48), ('equipment/23100', 48)]
SKILLS = ['10006', '10035', '10028', '10005', '10512', '10555', '10583', '10550']


def css():
    light = re.search(r'\.R\{(.*?)\}', CSS, re.S).group(1).split('position:relative')[0]
    dark = re.search(r'\.R\.dk\{(.*?)\}', CSS, re.S).group(1)
    n = lambda s: ','.join(f'{a} {s}' for a in ('.R.lt:has(#nt:checked)', '.R.dk:not(:has(#nt:checked))'))
    return air.CSS_A + f"""<style>
.R.lt:has(#nt:checked){{{dark}}}
.R.dk:has(#nt:checked){{{light}}}
.bg,.bg img{{position:absolute;left:0;top:0;width:1440px;height:900px}}
.fade{{transition:opacity 1.6s ease}}
.nite{{opacity:0;pointer-events:none}}
{n('.nite')}{{opacity:1}}
{n('.daysun')}{{opacity:0}}
.sw1{{position:absolute;left:650px;top:22px;width:110px;height:110px;cursor:pointer}}
.sw1 span{{position:absolute;inset:0}}.sw1 img{{position:absolute;inset:0;width:100%;height:100%;object-fit:contain}}
.hid{{position:absolute;opacity:0;width:1px;height:1px}}
.tools{{position:absolute;left:20px;top:20px;display:flex;gap:10px;z-index:5}}
.tl{{position:relative}}
.tl em{{position:absolute;left:50%;top:50px;translate:-50% 0;font:800 13px 'M PLUS Rounded 1c';background:var(--card);color:var(--ink);border-radius:8px;padding:4px 9px;opacity:0;transition:opacity .18s;pointer-events:none}}
.tl:hover em,.tl:focus-within em{{opacity:1}}
.find img{{width:31px;height:31px;object-fit:contain}}
.find{{transition:filter .2s;width:44px;height:44px;border-radius:50%;background:var(--card);color:var(--ink);display:flex;align-items:center;justify-content:center;box-shadow:0 2px 0 var(--lip),0 6px 16px rgba(0,0,0,.22)}}
.ob>a{{position:absolute;display:block;transform-origin:50% 100%;transition:filter .2s}}
.ob>a i{{position:absolute;inset:0;background-repeat:no-repeat;transform-origin:50% 100%}}
.ob:hover>a,.ob:focus-within>a{{filter:brightness(1.16)}}
.sway i{{animation:sway 9s ease-in-out infinite}}
@keyframes sway{{0%,100%{{transform:skewX(-.5deg)}}50%{{transform:skewX(.7deg)}}}}
.hop i{{animation:hop 7s ease-in-out infinite}}
@keyframes hop{{0%,90%,100%{{transform:none}}93%{{transform:translateY(-4px)}}96%{{transform:none}}98%{{transform:translateY(-2px)}}}}
.fx{{position:absolute;pointer-events:none;background-size:contain;background-repeat:no-repeat}}
.bub{{animation:bub 3.6s ease-in-out infinite}}
@keyframes bub{{0%{{opacity:0;transform:translateY(9px) scale(.5)}}25%{{opacity:1}}70%{{opacity:1;transform:translateY(-7px) scale(1)}}84%,100%{{opacity:0;transform:translateY(-11px) scale(1.25)}}}}
.star{{animation:star 2.8s ease-in-out infinite}}
@keyframes star{{0%,55%,100%{{opacity:0;transform:scale(.2)}}22%{{opacity:1;transform:scale(1)}}38%{{opacity:.5;transform:scale(.7)}}}}
.tip{{position:absolute;z-index:6;opacity:0;translate:0 6px;pointer-events:none;transition:opacity .18s,translate .18s;background:var(--card);color:var(--ink);border-radius:12px;box-shadow:0 8px 22px rgba(0,0,0,.28);padding:7px 12px;white-space:nowrap;display:flex;flex-direction:column}}
.tip b{{font:900 15px 'M PLUS Rounded 1c'}}.tip span{{font:600 12.5px 'Asap Condensed';color:var(--muted)}}
.ob:hover .tip,.ob:focus-within .tip{{opacity:1;translate:0 0}}
.drift{{animation:drift 12s ease-in-out infinite}}
@keyframes drift{{0%,100%{{translate:0 0}}50%{{translate:6px -12px}}}}
.moor i{{position:absolute;background-size:100% 100%}}.ob .moor .mr1{{clip-path:polygon(0 0,122px 0,122px 97px,0 97px);transform-origin:132.500px 82.500px;animation:mooa 12s ease-in-out infinite}}.ob .moor .mr2{{clip-path:polygon(0 100px,55.500px 100px,55.500px 100%,0 100%);transform-origin:62px 119px;animation:moob 12s ease-in-out infinite}}.ob .moor .mr3{{clip-path:polygon(122px 0,100% 0,100% 100%,55.500px 100%,55.500px 100px,122px 100px)}}
@keyframes mooa{{0%,100%{{transform:matrix(1,0,0,1,0,0)}}50%{{transform:matrix(.9483,.1034,0,1,0,0)}}}}@keyframes moob{{0%,100%{{transform:matrix(1,0,0,1,0,0)}}50%{{transform:matrix(.8737,.2526,0,1,0,0)}}}}
.under{{position:absolute;left:0;right:0;bottom:22px;display:flex;justify-content:center;align-items:stretch;gap:16px}}
.shade{{position:absolute;left:0;right:0;bottom:0;height:330px;background:linear-gradient(rgba(20,26,34,0),rgba(20,26,34,.42));pointer-events:none}}
.bk{{background:var(--panel);color:var(--ink);border-radius:14px;box-shadow:0 8px 24px rgba(0,0,0,.3);overflow:hidden;height:184px}}
.bar2{{background:#2a2a2a;color:#f2f2f2}}
{n('.bar2')}{{background:#2c312d}}
.pf{{width:452px;display:grid;grid-template-columns:122px 1fr}}
.pic{{position:relative;display:block;background-size:cover;overflow:hidden}}
.pic img{{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}}
.pfr{{display:flex;flex-direction:column;min-width:0}}
.pfr .bar2{{display:flex;align-items:center;gap:8px;height:42px;padding:0 14px}}
.pfr .bar2 b{{font:900 17px 'M PLUS Rounded 1c'}}.pfr .bar2 span{{font:600 13.5px 'Asap Condensed';color:#c4c4bf;flex:1}}.pfr .bar2 em{{font:900 17px 'M PLUS Rounded 1c';color:#e4e793}}
.kitb{{flex:1;display:flex;flex-direction:column;justify-content:space-between;padding:11px 14px 11px}}
.gr{{display:flex;justify-content:space-between}}
.gr a{{position:relative;width:53px;height:53px;border-radius:12px;background:var(--card);box-shadow:inset 0 0 0 2px #d8b23a;display:flex;align-items:center;justify-content:center;transition:filter .2s}}
.gr a:hover,.sk a:hover,.pic:hover img,.find:hover{{filter:brightness(1.14)}}
.gr a img{{width:44px;height:44px;object-fit:contain}}
.gr a i{{position:absolute;right:-4px;bottom:-4px;background:#262626;color:#fff;border-radius:6px;padding:0 4px;font:800 11px/15px 'M PLUS Rounded 1c'}}
.sk{{display:flex;justify-content:space-between}}
.sk div{{display:grid;grid-template-columns:repeat(4,33px);gap:3px 4px}}
.sk small{{grid-column:1/5;font:700 11.5px/1 'Asap Condensed';color:var(--muted)}}
.sk a{{display:block;height:33px;transition:filter .2s}}.sk img{{width:33px;height:33px;display:block}}
.path{{width:716px;display:flex;flex-direction:column}}
.nodes{{display:grid;grid-template-columns:repeat(4,auto);height:78px;flex:0 0 auto}}
.nodes label{{position:relative;display:flex;align-items:center;gap:9px;padding:0 6px 0 16px;cursor:pointer;transition:background-color .2s}}
.nodes label+label::before{{content:'';position:absolute;left:-5px;top:34px;width:8px;height:8px;border:solid #777;border-width:2px 2px 0 0;transform:rotate(45deg)}}
.nodes label:hover{{background:#383838}}
.nodes img{{width:48px;height:48px;object-fit:contain;flex:0 0 auto}}
.nodes div{{display:flex;flex-direction:column;min-width:0}}
.nodes b{{font:800 14.5px/1.25 'M PLUS Rounded 1c';white-space:nowrap}}.nodes span{{font:600 12.5px/1.2 'Asap Condensed';color:#bdbdb8}}
.step{{display:none;flex:1;flex-direction:column;justify-content:center;gap:4px;padding:0 20px;margin:0;list-style:none}}
.step li{{display:flex;align-items:center;gap:12px;min-height:28px}}
.step u{{text-decoration:none;font:900 15px 'M PLUS Rounded 1c';color:var(--muted);width:12px}}
.step b{{font:800 15px 'M PLUS Rounded 1c';white-space:nowrap}}.step small{{font:600 13.5px 'Asap Condensed';color:var(--muted)}}
.it{{display:inline-flex;align-items:center;gap:4px;font:700 14px 'Asap Condensed';white-space:nowrap}}.it img{{width:26px;height:26px;object-fit:contain}}
a.it:hover{{text-decoration:underline}}
.path:has(#s1:checked) .d1,.path:has(#s2:checked) .d2,.path:has(#s3:checked) .d3,.path:has(#s4:checked) .d4,.path:not(:has(.hid:checked)) .d1{{display:flex}}
.path:has(#s1:checked) .n1,.path:has(#s2:checked) .n2,.path:has(#s3:checked) .n3,.path:has(#s4:checked) .n4,.path:not(:has(.hid:checked)) .n1{{box-shadow:inset 0 -4px 0 #dfe55a}}
.path:has(#s1:checked) .n1 b,.path:has(#s2:checked) .n2 b,.path:has(#s3:checked) .n3 b,.path:has(#s4:checked) .n4 b,.path:not(:has(.hid:checked)) .n1 b{{color:#e4e793}}
@property --flash{{syntax:'<number>';inherits:true;initial-value:0}}
@property --on{{syntax:'<number>';inherits:true;initial-value:0}}
@property --move{{syntax:'<number>';inherits:true;initial-value:0}}
.hw{{animation:flash 5.5s .4s both;transition:--on .3s;--on:0}}
@keyframes flash{{0%,100%{{--flash:0}}10%,72%{{--flash:1}}}}
.R:has(#nm:checked) .hw{{--on:1}}
.nm{{position:absolute;z-index:4;translate:-50% 0;pointer-events:none;white-space:nowrap;font:800 13px/20px 'M PLUS Rounded 1c';color:#fff;text-shadow:0 0 3px rgba(20,26,34,.95),0 1px 2px rgba(20,26,34,.9),0 0 9px rgba(20,26,34,.6);opacity:max(var(--flash),var(--on),var(--move))}}
.nmb{{background:none;box-shadow:none;color:#fff;opacity:.72;cursor:pointer}}.nmb svg{{filter:drop-shadow(0 1px 2px rgba(20,26,34,.55))}}.R:has(#nm:checked) .nmb{{opacity:1}}.R:has(#nm:checked) .nmb path{{fill:rgba(255,255,255,.4)}}
.tmr{{position:absolute;z-index:5;translate:-50% 0;cursor:pointer;display:flex;align-items:center;gap:4px;white-space:nowrap;font:800 12px/21px 'M PLUS Rounded 1c';padding:0 8px 0 6px;border-radius:999px;background:var(--card);color:var(--ink);box-shadow:0 2px 6px rgba(0,0,0,.3)}}
.tmr.go{{background:linear-gradient(var(--lime1),var(--lime2));color:#262626;padding:0 9px}}
.when{{font:700 14px 'Asap Condensed'}}
.R:not(.full):not(:has(#ct:checked)) .ctY,.R.full:has(#ct:checked) .ctY,.R:not(.full):has(#ct:checked) .ctN,.R.full:not(:has(#ct:checked)) .ctN,.R:not(:has(#bd:checked)) .bdY,.R:has(#bd:checked) .bdN{{display:none!important}}
.hm .card.rot{{animation:rot3 21s infinite}}
/* the next card fades in over the old one, which stays solid until it is covered */
@keyframes rot3{{0%{{opacity:0;z-index:3}}2%,33.3%{{opacity:1;z-index:3}}33.4%,35.8%{{opacity:1;z-index:1}}35.9%,100%{{opacity:0;z-index:1}}}}
@media (prefers-reduced-motion:reduce){{.hm .card.rot{{animation:none}}.hm .card.rot:first-child{{opacity:1}}.sway i,.hop i,.drift,.moor i{{animation:none}}.bub,.star{{animation:none;opacity:1}}}}
</style>"""


def trim(key, size=112, box=None):
    """An icon with its empty border cut off, so icons side by side carry the same weight."""
    flat = 'trim_' + key.replace('/', '_') + '.png'
    out = os.path.join(SPRITES, flat)
    if not os.path.exists(out):
        im = Image.open(os.path.join(ICONS, key + '.png')).convert('RGBA')
        im = im.crop(box or im.getchannel('A').point(lambda a: 255 if a > 40 else 0).getbbox())
        im.thumbnail((size, size), Image.LANCZOS); im.save(out, optimize=True)
    return url(flat)


def station(sheets, p, name, page, line):
    x0, y0, x1, y1 = sbox(p)
    w, h = x1 - x0, y1 - y0
    cls = {'FruitTree': ' sway', 'Owl': ' hop'}.get(p, '')
    layer = lambda k, c0='': ''.join(f'<i class="{c} {c0}" style="background-image:url({u});background-size:{sw}px {sh_}px;background-position:-{pos[k]}px 0"></i>'
                  for (u, pos, sw, sh_), c in zip(sheets, ('', 'fade nite')))
    if p == 'CartFull':             # the empty Cart is smaller: it stands inside the full one's box, on the same ground
        a0, b0, a1, b1 = sbox('Cart'); part = lambda css: layer('Cart', 'ctN').replace('style="', f'style="left:{a0 - x0}px;top:{b0 - y0}px;right:auto;bottom:auto;width:{a1 - a0}px;height:{b1 - b0}px;{css};')
        calm = part('clip-path:inset(82% 0 0 0)') + part('clip-path:inset(0 0 20% 0);translate:0 5px')      # the picture has the Cart hanging above its own shadow: set it down on it
    lay = layer(p, 'bdY') + layer('Bed', 'bdN') if p == 'BedFull' else layer(p, 'ctY') + calm if p == 'CartFull' else layer(p)
    side = f'right:{W - x1}px' if x0 > 1150 else f'left:{x0}px'
    return (f'<div class="ob{cls}"><a href="#" style="left:{x0}px;top:{y0}px;width:{w}px;height:{h}px" aria-label="{name}: {page}">{lay}</a>'
            f'<div class="tip" style="{side};bottom:{H - y0 + 10}px"><b>{page}</b><span>{name} · {line}</span></div></div>')


def names():
    return ''.join(f'<span class="nm" style="left:{x}px;top:{y}px">{t}</span>' for t, x, y in NAMES.values())


CLOCK = '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>'


def timers():
    """Above the Cart and the Bed: how long until it is time to collect. Tapping flips the state here (on the page: 'I collected it')."""
    t = lambda f, x, y, no, yes: (f'<label class="tmr {f}N" for="{f}" style="left:{x}px;top:{y}px">{no}</label><label class="tmr go {f}Y" for="{f}" style="left:{x}px;top:{y}px">{yes}</label>')
    return t('ct', 569, 424, CLOCK + CART_LEFT, 'Collect') + t('bd', 1156, 327, 'Rank up first', 'Collect')


def ready_fx():
    """Full Bed: the game's bubbles at the game's own spots. Full Cart: its sparkles on the gold."""
    out = ''
    x0, y0, x1, y1 = sbox('BedFull'); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    bubbles = [r for r in json.load(open(os.path.join(READY, 'Bed.json'))) if 'desk_more' in r['path'] and 'file' in r]
    for k, r in enumerate(bubbles):
        z = r['sx'] * 83 * S * 1.25                       # a touch larger than life so they read at this size
        out += f'<span class="fx bub bdY" style="background-image:url({url("fx_bubble.png")});width:{z:.1f}px;height:{z:.1f}px;left:{cx + r["x"] * 100 * S - z / 2:.1f}px;top:{cy - r["y"] * 100 * S * .8 - z / 2:.1f}px;animation-delay:{-k * 1.37 % 3.6 - 3.6:.2f}s"></span>'
    x0, y0, x1, y1 = sbox('CartFull'); w, h = x1 - x0, y1 - y0
    for k, (fx, fy, z) in enumerate([(.36, .1, 28), (.2, .36, 21), (.62, .66, 30), (.82, .8, 21), (.48, .9, 18)]):
        out += f'<span class="fx star ctY" style="background-image:url({url("fx_star.png")});width:{z}px;height:{z}px;left:{x0 + w * fx - z / 2:.1f}px;top:{y0 + h * fy - z / 2:.1f}px;animation-delay:{-k * .83 % 2.8 - 2.8:.2f}s"></span>'
    return out


def cards():
    ends = next(n for n in air.DAY[14]['notices'] if 'Battle Pass' in n['text'])['ends_day'] - 12
    return [air.c_push(12), air.msg('red', 'rewards', 'Battle Pass', f'ends in {ends} days', 'Claim your rewards'), air.FETE]


def airship(turn=None):
    x0, y0, x1, y1 = sbox('Airship')
    faces = ''.join(air.card(c, i) for i, c in enumerate(turn or cards()))
    # the post and its plank stand on the ground; the rope and the inner plank hinge there and follow the ship (ship_moor.py)
    mx, my, mr, mb = MOOR
    moor = '<div class="moor">' + ''.join(f'<i class="{c}{f}" style="left:{mx}px;top:{my}px;width:{mr - mx}px;height:{mb - my}px;background-image:url({url(f"ship_moor_{t}.png")})"></i>' for t, f in (('day', ''), ('night', ' fade nite')) for c in ('mr1', 'mr2', 'mr3')) + '</div>'
    return (f'<div class="ob"><a href="#" style="left:{x0}px;top:{y0}px;width:{x1 - x0}px;height:{y1 - y0}px" aria-label="Airship: news, map and market">'
            f'<div class="stage hm" style="left:0;top:0;scale:{(x1 - x0) / air.SHIP_W:.4f}">{moor}<div class="drift stage" style="left:0;top:0"><div class="scr">{faces}</div>'
            f'<img src="{url("ship_free_day.png")}" alt=""><img class="fade nite" src="{url("ship_free_night.png")}" alt=""></div></div></a>'
            f'<div class="tip" style="left:{x0 + 90}px;bottom:{H - y0 + 4}px"><b>News and map</b><span>Airship · Notices, travel, market and auction</span></div></div>')


def profile():
    gear = ''.join(f'<a href="#" aria-label="Gear, +{n}"><img src="{trim(k)}" alt=""><i>+{n}</i></a>' for k, n in GEAR)
    sk = lambda ids: ''.join(f'<a href="#" aria-label="{esc(item_name(int(i)))}"><img src="{spr("skills/" + i)}" alt=""></a>' for i in ids)
    return (f'<section class="bk pf" aria-label="Your profile"><a class="pic" href="#" aria-label="Change your picture"><img src="{trim("skills/ImgProfessionBg_Blue", 400, (30, 170, 290, 562))}" alt="Mage"></a>'
            f'<div class="pfr"><div class="bar2"><b>Mage</b><span>Elite III · Level {E12["level"]}</span><em>96.4K</em></div>'
            f'<div class="kitb"><div class="gr">{gear}</div><div class="sk"><div><small>Techniques</small>{sk(SKILLS[:4])}</div><div><small>Charms</small>{sk(SKILLS[4:])}</div></div></div></div></section>')


def when():
    return f'<span class="when ctN">ready in {CART_LEFT}</span><span class="when ctY">ready now</span>'


def path():
    def extra(x):
        if x == 'CART': return when()
        if x == 'ITEMS': return ''.join(f'<a class="it" href="#" title="Where to find it"><img src="{trim(ICON[n])}" alt="">{c} {n}</a>' for _, c, n in NEEDS)
        return f'<span class="it"><img src="{trim("items/57")}" alt="">{x} Stamina</span>' if x else ''
    ins = ''.join(f'<input type="radio" class="hid" name="step" id="s{i}">' for i in range(1, 5))
    nodes = ''.join(f'<label class="n{i}" for="s{i}"><img src="{trim(k)}" alt="" style="width:{z}px;height:{z}px"><div><b>{esc(t)}</b>{f"<span>{esc(w)}</span>" if w else ""}</div></label>' for i, (k, z, t, w, _) in enumerate(PLAN, 1))
    steps = ''.join(f'<ol class="step d{i}">' + ''.join(f'<li><u>{j}</u><b>{esc(a)}</b>{extra(x)}{f"<small>{esc(r)}</small>" if r else ""}</li>' for j, (a, x, r) in enumerate(st, 1)) + '</ol>' for i, (*_, st) in enumerate(PLAN, 1))
    return f'<section class="bk path" aria-label="Targets and what to do">{ins}<div class="nodes bar2">{nodes}</div>{steps}</section>'


def world(turn=None):
    """The scene with everything alive in it, 1440 x 900. Phone and desktop share it."""
    sheets = (sheet(False), sheet(True))
    return (f'<div class="bg"><img src="{scene(False)}" alt="Your home"><img class="fade nite" src="{scene(True)}" alt=""></div>'
            f'{airship(turn)}{"".join(station(sheets, *s) for s in STATIONS)}{ready_fx()}{names()}{timers()}')


def sun():
    return (f'<label class="sw1" for="nt" aria-label="Switch day or night"><span class="daysun fade"><img src="{spr("home/Home_Dynamic_Sun/Sun_Glow", 300)}" alt="" style="scale:1.4"><img src="{spr("home/Home_Dynamic_Sun/Sun", 300)}" alt="" style="scale:.55"></span>'
            f'<span class="nite fade"><img src="{spr("home/Home_Dynamic_Moon/Moon_8_Glow", 400)}" alt="" style="scale:1.4"><img src="{spr("home/Home_Dynamic_Moon/Moon_8", 300)}" alt="" style="scale:.8"></span></label>')


SWITCHES = ''.join(f'<input type="checkbox" class="hid" id="{i}">' for i in ('nt', 'nm', 'ct', 'bd'))
TAG = '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M3.5 12.6V5a1.5 1.5 0 0 1 1.5-1.5h7.6L20.5 11.4a1.5 1.5 0 0 1 0 2.1l-7 7a1.5 1.5 0 0 1-2.1 0z"/><circle cx="8.3" cy="8.3" r="1.1" fill="currentColor"/></svg>'


def tools():
    return (f'<nav class="tools" aria-label="Search, wiki and map">'
            f'<div class="tl"><a class="find" href="#" aria-label="Search everything"><svg width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.8" stroke-linecap="round"><circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.5 15.5 21 21"/></svg></a><em>Search</em></div>'
            f'<div class="tl"><a class="find" href="#" aria-label="Wiki"><img src="{trim(TOOL + "note")}" alt=""></a><em>Wiki</em></div>'
            f'<div class="tl"><a class="find" href="#" aria-label="Map"><img src="{trim(TOOL + "world")}" alt=""></a><em>Map</em></div></nav>'
            f'<div class="tools" style="left:auto;right:20px"><div class="tl"><label class="find nmb" for="nm" aria-label="Show or hide names">{TAG}</label><em>Names</em></div></div>')


def home(theme):
    return css() + (f'<div class="R {theme or "lt"}{" full" if theme else ""}" style="width:1440px;height:900px">{SWITCHES}'
                    f'<div class="hw">{world()}</div>{sun()}{tools()}<div class="shade"></div><div class="under">{profile()}{path()}</div></div>')


ROWS = [('Home one screen', [
    ('Home_Path_L.dc.html', 'Home · day', lambda: home(L), 1440, 900),
    ('Home_Path_D.dc.html', 'Home · night', lambda: home(D), 1440, 900)])]
