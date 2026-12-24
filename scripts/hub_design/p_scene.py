"""Home screen built on the player's real in-game home (data/icons/home_scene, from scripts/extract_home_scene.py).
Left to right: Airship, Cart, Arborisfatum, Goddess Statue, Aeonic Gacha, Vendor Booth, then the house."""
import json
from core import *
L, D = '', 'dk'

HS = os.path.join(ICONS, 'home_scene')
LAYOUT = json.load(open(os.path.join(HS, 'layout.json')))
CROP = LAYOUT['strip']['crop']            # panorama px box of the playable band
FULL_W = CROP[2] - CROP[0]


def strip(night, w):
    """The home band (day or night) scaled to width w, saved as JPEG in sprites/. Returns (url, w, h)."""
    flat = f'home_scene_strip_{"night" if night else "day"}_{w}.jpg'
    out = os.path.join(SPRITES, flat)
    src = os.path.join(HS, 'panorama_night.png' if night else 'panorama.png')
    if not os.path.exists(out):
        im = Image.open(src).crop(CROP)
        sky = Image.new('RGBA', im.size)
        top, bot = ((22, 34, 64), (44, 58, 92)) if night else ((120, 184, 232), (205, 232, 246))
        for y in range(im.size[1]):
            t = y / im.size[1]
            sky.paste(tuple(int(a + (b - a) * t) for a, b in zip(top, bot)) + (255,), (0, y, im.size[0], y + 1))
        sky.alpha_composite(im.convert('RGBA'))
        h = round(im.size[1] * w / im.size[0])
        sky.convert('RGB').resize((w, h), Image.LANCZOS).save(out, quality=86, optimize=True)
    h = Image.open(out).size[1]
    NEEDED.add(flat)
    if MODE['canvas']:
        blobs = json.load(open(BLOBS_FILE))
        if flat not in blobs: raise KeyError('not uploaded: ' + flat)
        return blobs[flat], w, h
    return '../../sprites/' + flat, w, h


# piece -> (in-game name, page, one line). Pieces without a page are decoration.
STATIONS = [
    ('Airship', 'Airship', 'Map &amp; Dishes', 'Travel, islands, Airship Market'),
    ('Cart', 'Cart', 'Gear', 'Sets and what to upgrade next'),
    ('FruitTree', 'Arborisfatum', 'Pets', 'Lineup and what to invest in'),
    ('StatueOfGod', 'Goddess Statue', 'Classes', 'Tier list for your kit'),
    ('GachaChest', 'Aeonic Gacha', 'Wishes &amp; Gachas', 'Odds, planner, pull or save'),
    ('VendingMachine', 'Vendor Booth', 'Shops', 'What is worth buying'),
    ('Bed', 'Bed', 'Profile', 'Your setup, export, import'),
    ('StorageBox', 'Storage Chest', 'Inventory', 'Items you have'),
    ('Desk', 'Workbench', 'Relics', 'Relic tiers and sets to finish'),
    ('AstrologicalDestiny', 'Astral Destiny', 'Skills', 'Techniques and Charms'),
    ('DiningTable', 'Telephone', 'Companions', 'Companions and their gifts'),
    ('Danlu', 'Alchemy Pot', 'Dishes', 'Dishes to cook and eat'),
]


def boxes(w, dy=0):
    """Station boxes in strip pixels at width w."""
    s = w / FULL_W
    out = {}
    for p, *_ in STATIONS:
        b = list(LAYOUT['pieces'][p]['box'])
        if p == 'FruitTree': b[1] += round((b[3] - b[1]) * .2)   # the Spine mesh box has empty space above the crown
        out[p] = (round((b[0] - CROP[0]) * s), round((b[1] - CROP[1]) * s) + dy, round((b[2] - CROP[0]) * s), round((b[3] - CROP[1]) * s) + dy)
    return out


CSS_S = """
<style>
.hs{position:absolute;left:0;right:0;overflow:hidden}
.hs>img.band{position:absolute;left:0;top:0;display:block}
.hs .ring{position:absolute;border-radius:16px;border:3px solid transparent}
.hs .ring.on{border-color:var(--lime);box-shadow:0 0 0 4px rgba(223,229,90,.35),0 0 26px rgba(223,229,90,.55)}
.tagp{position:absolute;transform:translateX(-50%);display:flex;align-items:center;gap:8px;white-space:nowrap;
  background:rgba(42,42,42,.92);color:#fff;border-radius:999px;padding:5px 12px 5px 6px;font:700 13px 'Asap Condensed';
  box-shadow:0 3px 0 rgba(0,0,0,.25)}
.tagp b{font:800 13px 'M PLUS Rounded 1c'}
.tagp .pg{background:var(--lime);color:#2a2a2a;border-radius:999px;padding:2px 8px;font:800 11px 'M PLUS Rounded 1c'}
.tagp.deco{background:rgba(42,42,42,.6)}
.tagp:after{content:'';position:absolute;left:50%;bottom:-6px;margin-left:-6px;border:6px solid transparent;border-bottom:0;border-top-color:rgba(42,42,42,.92)}
.tagp.on{outline:3px solid var(--lime)}
.pop{position:absolute;width:300px;background:var(--card);border-radius:16px;padding:14px 16px;box-shadow:0 4px 0 var(--lip),0 10px 30px rgba(0,0,0,.25);
  display:flex;flex-direction:column;gap:8px;color:var(--ink)}
.pop h4{margin:0;font:900 18px 'M PLUS Rounded 1c'}
.pop .row{display:flex;gap:10px;align-items:center;font:600 14px 'Asap Condensed'}
.pop .row span{color:var(--mut)}
.pop .go{align-self:flex-start;background:#2a2a2a;color:#fff;border-radius:999px;padding:6px 14px;font:800 13px 'M PLUS Rounded 1c';text-decoration:none}
.mm{position:absolute;display:flex;align-items:center;gap:12px}
.mm .bar{position:relative;height:40px;border-radius:10px;overflow:hidden;box-shadow:0 0 0 2px rgba(42,42,42,.25)}
.mm .bar img{height:100%;display:block}
.mm .win{position:absolute;top:0;bottom:0;border:3px solid var(--lime);border-radius:10px;box-shadow:0 0 0 999px rgba(0,0,0,.28)}
.mm .arw{width:40px;height:40px;border-radius:50%;background:#2a2a2a;color:#fff;border:0;font:900 20px 'M PLUS Rounded 1c'}
.td-row{display:grid;gap:14px}
.tdc{display:flex;gap:12px;align-items:center;background:var(--card);border-radius:14px;padding:10px 12px;box-shadow:0 3px 0 var(--lip)}
.tdc .tx{display:flex;flex-direction:column;gap:2px;min-width:0;flex:1}
.tdc .tx b{font:800 15px 'M PLUS Rounded 1c'}
.tdc .tx span{font:600 13px 'Asap Condensed';color:var(--mut)}
.tdc .st{font:800 11px 'M PLUS Rounded 1c';background:var(--lime);color:#2a2a2a;border-radius:999px;padding:2px 8px;align-self:flex-start}
.tagp.sm{padding:4px 9px 4px 5px;font-size:11px;gap:5px}.tagp.sm b{font-size:11px}.tagp.sm .pg{font-size:10px;padding:1px 6px}
.chps{display:grid;grid-template-columns:1fr 1fr;gap:6px}
.chp{display:flex;flex-direction:column;background:var(--card);border-radius:12px;padding:6px 10px;box-shadow:0 2px 0 var(--lip);text-decoration:none;color:var(--ink)}
.chp b{font:800 13px 'M PLUS Rounded 1c'}.chp span{font:600 11px 'Asap Condensed';color:var(--mut)}
.edge{position:absolute;background:rgba(42,42,42,.85);color:#fff;border-radius:999px;padding:4px 10px;font:800 11px 'M PLUS Rounded 1c'}
.hsfoot{position:absolute;left:0;right:0;bottom:0;height:34px;display:flex;align-items:center;gap:18px;padding:0 20px;font:600 12px 'Asap Condensed';color:var(--mut)}
</style>
"""

TODO = [
    ('equipment/22100', 'Gold', 'Bloodplume Circlet', 'Cart · Gear', 'Next upgrade: Bloodplume Circlet', '90 to 91, best Attack per Raw Ore'),
    ('items/110', 'Purple', 'Stellatie', 'Aeonic Gacha · Wishes', '38 Stellatie ready to wish', 'About one Legendary skill per 41 wishes'),
    ('items/301', 'Blue', 'Rare Auroral Badge', 'Aeonic Gacha · Wishes', 'Aeonic Gacha: keep pulling', 'Ukiyo Tales is 37% owned'),
    ('companions/pets/1622', 'Orange', 'Mumpkin', 'Arborisfatum · Pets', 'One pet slot is empty', 'Lineup 3 of 4'),
]


def tags(w, dy, on=None, dx=0, vw=None):
    bx = boxes(w, dy)
    out, placed = '', []
    order = sorted(STATIONS, key=lambda s: -bx[s[0]][1])     # lowest stations first, so higher ones move up
    for p, name, page, line in order:
        x0, y0, x1, y1 = bx[p]
        x0 -= dx; x1 -= dx
        cx = (x0 + x1) // 2
        if vw and not (60 < cx < vw - 60): continue
        tw = len(name) * 7.8 + len(page.replace('&amp;', '&')) * 7.2 + 56
        ty = y0 - 40
        while any(not (cx + tw / 2 + 6 < a or cx - tw / 2 - 6 > b or ty + 30 < c or ty > d) for a, c, b, d in placed):
            ty -= 36
        placed.append((cx - tw / 2, ty, cx + tw / 2, ty + 30))
        if y0 - (ty + 36) > 4:
            out += f'<i aria-hidden="true" style="position:absolute;left:{cx - 1}px;top:{ty + 30}px;width:2px;height:{y0 - ty - 32}px;background:rgba(42,42,42,.7)"></i>'
        cls = ' on' if p == on else ''
        out += f'<a href="#" class="tagp{cls}" style="left:{cx}px;top:{ty}px"><b>{name}</b><span class="pg">{page}</span></a>'
        if p == on:
            out += f'<div class="ring on" style="left:{x0 - 8}px;top:{y0 - 6}px;width:{x1 - x0 + 16}px;height:{y1 - y0 + 12}px"></div>'
    return out


def wide(theme):
    """The whole home, every station tagged: the map of the hub."""
    night = theme == D
    W = 2904
    url, w, h = strip(night, W)
    top = 56
    pop_x = boxes(W, top)['GachaChest'][0] - 120
    pop = (f'<div class="pop" style="left:{pop_x}px;top:{top + 40}px"><span class="lab">Aeonic Gacha</span><h4>Wishes &amp; Gachas</h4>'
           f'<div class="row">{frame("items/110", "Purple", "Stellatie", 36)}<div>38 Stellatie<br><span>about one Legendary per 41 wishes</span></div></div>'
           f'<div class="row">{frame("items/301", "Blue", "Rare Auroral Badge", 36)}<div>Keep pulling<br><span>Ukiyo Tales 37% owned</span></div></div>'
           f'<a class="go" href="#">Open Wishes &amp; Gachas →</a></div>')
    body = (f'<div class="R {theme}" style="width:{W}px;height:{top + h + 34}px">{topbar("", theme)}'
            f'<div class="hs" style="top:{top}px;height:{h}px"><img class="band" src="{url}" width="{w}" height="{h}" alt="Your home, left to right: airship, cart, Arborisfatum, Goddess Statue, Aeonic Gacha, Vendor Booth, house">'
            f'</div>{tags(W, top, on="GachaChest")}{pop}'
            f'<div class="hsfoot"><span>Your home, from the game\'s own art at in-game positions</span><span>Tap a station to open its page</span>'
            f'<span style="flex:1"></span><span>Which page each station opens is a proposal</span></div></div>')
    return CSS_S + body, W, top + h + 34


def screen(theme, at='yard'):
    """Desktop home screen: a 1440 window onto the home that scrolls sideways, with a minimap and today's list."""
    night = theme == D
    SW = 2760                       # band width at screen scale (height ~640)
    url, w, h = strip(night, SW)
    top = 56
    scroll = 0 if at == 'yard' else SW - 1440   # opens on the left (airship to Vendor Booth); 'house' = scrolled right
    small, _, sh_ = strip(night, 360)
    tg = tags(SW, top, on='GachaChest' if at == 'yard' else 'Bed', dx=scroll, vw=1440)
    win_l = round(scroll / SW * 360); win_w = round(1440 / SW * 360)
    rows = ''.join(f'<div class="tdc">{frame(k, q, a, 44)}<div class="tx"><span class="st">{st}</span><b>{t}</b><span>{d}</span></div></div>'
                   for k, q, a, st, t, d in TODO)
    body = (f'<div class="R {theme}" style="width:1440px;height:900px">{topbar("", theme)}'
            f'<div class="hs" style="top:{top}px;height:{h}px"><img class="band" src="{url}" width="{w}" height="{h}" alt="Your home" style="left:-{scroll}px"></div>'
            f'{tg}'
            f'<div class="mm" style="left:20px;top:{top + h - 60}px"><button class="arw" aria-label="Scroll left">‹</button>'
            f'<div class="bar"><img src="{small}" alt="Whole home"><div class="win" style="left:{win_l}px;width:{win_w}px"></div></div>'
            f'<button class="arw" aria-label="Scroll right">›</button></div>'
            f'<div style="position:absolute;left:20px;right:20px;top:{top + h + 14}px">{sh("Today at home", "example rows: they come from your profile")}'
            f'<div class="td-row" style="grid-template-columns:repeat(4,1fr)">{rows}</div></div>'
            f'{footer("Home · desktop")}</div>')
    return CSS_S + body


def phone(theme):
    """Phone: the home fills the top and swipes sideways; every station is also a chip below."""
    night = theme == D
    SW = 1900
    url, w, h = strip(night, SW)
    bx = boxes(SW, 56)
    scroll = 470                    # cart, tree, statue, gacha; the airship is one swipe left
    tg = tags(SW, 56, dx=scroll, vw=390).replace('class="tagp', 'class="tagp sm')
    chips = ''.join(f'<a href="#" class="chp"><b>{page}</b><span>{name}</span></a>' for p, name, page, line in STATIONS)
    body = (f'<div class="R {theme}" style="width:390px;height:844px">'
            f'<header class="top" style="padding:0 14px"><div class="brand"><i></i>SxS Hub</div><span style="flex:1"></span>{class_disc("Shushi", 30, "Sorcerer")}</header>'
            f'<div class="hs" style="top:56px;height:{h}px"><img class="band" src="{url}" width="{w}" height="{h}" alt="Your home" style="left:-{scroll}px"></div>{tg}'
            f'<span class="edge" style="left:8px;top:{56 + h - 44}px">‹ Airship</span><span class="edge" style="right:8px;top:{56 + h - 44}px">House ›</span>'
            f'<div style="position:absolute;left:12px;right:12px;top:{56 + h + 10}px;display:flex;flex-direction:column;gap:8px">'
            f'<span class="lab">Swipe the home, or pick a station</span><div class="chps">{chips}</div></div></div>')
    return CSS_S + body


ROWS = [('Home on a phone', [
    ('Home_Phone_L.dc.html', 'Home · phone · day', lambda: phone(L), 390, 844),
    ('Home_Phone_D.dc.html', 'Home · phone · night', lambda: phone(D), 390, 844)])]
