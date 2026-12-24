"""Home direction: the player's home is the hub's front door. Each page is a home station, shown with the game's own
home-appearance scene art (data/icons/home, from scripts/extract_home_art.py)."""
from core import *

A = 'home/ActivityFestivalAnniversary_Image_UI_ActivityFestivalAnniversary_HomeAppearance_HomeAppearance_Atlas/ImgAnniversary_HomeAppearance0'
S = 'home/UI_SpringFestival_HomeAppearance_HomeAppearance_Atlas/Img_SpringFestival_HomeAppearance'
SKY = 'home/Home_Dynamic_'
CART = 'home/UI_Furniture_Cart_NoAtlas/ImgItem_Cart_'
scene = lambda k: spr(k, 480)

# page -> (station caption, scene key, one line of what is there)
STATIONS = [
    ('Classes', 'Castle', A + '2', 'Tier list for your kit on this island'),
    ('Gear', 'Workbench', A + '5', 'Sets, upgrade order, resonance'),
    ('Skills', 'Study desk', A + '8', 'Techniques, Charms and best sets'),
    ('Relics', 'Telephone desk', A + '6', 'Relic tiers and sets to finish'),
    ('Pets', 'Arborisfatum', S + '06', 'Lineup, tiers, what to invest in'),
    ('Map &amp; Dishes', 'Alchemy Pot', A + '7', 'Map progress and dishes to eat'),
    ('Wishes &amp; Gachas', 'Telescope', A + '3', 'Odds, wish planner, pull or save'),
    ('Profile', 'Bed', A + '4', 'Your setup, inventory, export'),
]

CSS = """
<style>
.hm-sky{position:absolute;inset:0;z-index:0;overflow:hidden;pointer-events:none}
.hm-sky .grad{position:absolute;inset:0;background:linear-gradient(#a9daf2 0,#d5ecf4 300px,var(--bg) 470px)}
.dk .hm-sky .grad{background:linear-gradient(#0d1b33 0,#152238 300px,var(--bg) 470px)}
.hm-sky .mtn{position:absolute;left:0;right:0;top:40px;height:420px;width:100%;object-fit:cover;opacity:.55;
  -webkit-mask-image:linear-gradient(#000 40%,transparent);mask-image:linear-gradient(#000 40%,transparent)}
.dk .hm-sky .mtn{opacity:.16;filter:saturate(.4) brightness(.7)}
.hm-sky .orb{position:absolute;right:46px;top:46px;width:150px;height:150px}
.hm-sky .orb img{position:absolute;inset:0;width:100%;height:100%}
.hm-main{position:relative;z-index:1;display:flex;flex-direction:column;gap:14px;height:100%}
.hm-hero{display:flex;gap:16px;align-items:stretch}
.hm-house{position:relative;width:600px;height:291px;border-radius:18px;overflow:hidden;flex:none;
  box-shadow:0 0 0 3px var(--card),0 6px 0 var(--lip),0 10px 24px #0002}
.hm-house img{width:100%;height:100%;object-fit:cover;display:block}
.dk .hm-house img,.dk .st img{filter:brightness(.78) saturate(.9)}
.hm-house .tag{position:absolute;left:14px;bottom:14px;display:flex;gap:10px;align-items:center;background:var(--bar);
  color:var(--barInk);border-radius:999px;padding:6px 16px 6px 6px;font:800 15px 'M PLUS Rounded 1c'}
.hm-house .tag small{display:block;font:600 11px 'Asap Condensed';color:var(--lime1);letter-spacing:.04em;text-transform:uppercase}
.hm-today{flex:0 0 560px;display:flex;flex-direction:column}
.hm-today .pbd{gap:8px}
.td{display:flex;gap:12px;align-items:center;padding:8px 12px;background:var(--card);border-radius:12px;box-shadow:0 2px 0 var(--lip)}
.td .tx{flex:1;display:flex;flex-direction:column;gap:1px}
.td .tx b{font:800 14px 'M PLUS Rounded 1c'}
.st-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px}
.st{display:flex;flex-direction:column;background:var(--card);border-radius:16px;overflow:hidden;box-shadow:0 3px 0 var(--lip);text-decoration:none;color:inherit}
.st .pic{position:relative;height:140px;overflow:hidden}
.st .pic img{width:100%;height:100%;object-fit:cover;display:block}
.st .cap{position:absolute;left:10px;top:10px;background:#000a;color:#fff;border-radius:999px;padding:3px 10px;font:600 11px 'Asap Condensed';letter-spacing:.04em;text-transform:uppercase}
.st .lbl{display:flex;align-items:center;gap:10px;padding:9px 13px 10px}
.st .lbl b{font:800 16px 'M PLUS Rounded 1c';display:block}
.st .lbl span{font:500 12px 'Asap Condensed';color:var(--muted)}
.st .go{margin-left:auto;width:30px;height:30px;border-radius:10px;background:var(--bar);color:var(--lime1);display:grid;place-items:center;font:900 15px 'M PLUS Rounded 1c';flex:none}
.st.on{box-shadow:0 0 0 3px var(--lime2),0 3px 0 var(--lip)}
.st.on .go{background:linear-gradient(var(--lime1),var(--lime2));color:#2a2a2a}
.carts{display:flex;gap:6px;align-items:flex-end}
.carts img{width:58px;height:auto}
</style>"""

def sky(theme):
    if theme == 'dk':
        orb = f'<img src="{spr(SKY + "Moon/Moon_8_Glow", 400)}" alt="" style="transform:scale(1.6)"><img src="{spr(SKY + "Moon/Moon_8", 300)}" alt="">'
    else:
        orb = f'<img src="{spr(SKY + "Sun/Sun_Glow", 300)}" alt="" style="transform:scale(1.8)"><img src="{spr(SKY + "Sun/Sun", 300)}" alt="" style="transform:scale(.55)">'
    return f'<div class="hm-sky" aria-hidden="true"><div class="grad"></div><img class="mtn" src="{scene(S + "10")}" alt=""><div class="orb">{orb}</div></div>'

def landing(theme):
    house = (f'<div class="hm-house"><img src="{scene(A + "1")}" alt="Your home">'
             f'<div class="tag">{class_disc("Shushi", 34, "Sorcerer")}<span><small>Your home · Aqualis</small>Sorcerer · Fire, level 90</span></div></div>')
    todo = [
        (frame('equipment/22100', 'Gold', 'Bloodplume Circlet', 44), 'Next upgrade: Bloodplume Circlet', 'Workbench · 90 to 91, best Attack per Raw Ore', 'Gear'),
        (frame('items/110', 'Purple', 'Stellatie', 44), '38 Stellatie ready to wish', 'Telescope · about one Legendary skill per 41 wishes', 'Wishes'),
        (frame('items/301', 'Blue', 'Rare Auroral Badge', 44), 'Aeonic Gacha: keep pulling', 'Telescope · Ukiyo Tales is 37% owned', 'Wishes'),
        (frame('companions/pets/1622', 'Orange', 'Mumpkin', 44), 'One pet slot is empty', 'Arborisfatum · lineup 3 of 4', 'Pets'),
    ]
    rows = ''.join(f'<div class="td">{f}<div class="tx"><b>{t}</b><span class="xs">{d}</span></div><a class="lnk" href="#">{l} →</a></div>' for f, t, d, l in todo)
    today = panel('Today at home', rows, diamonds=False, lab='from your profile')
    cards = ''
    for i, (page, cap, key, line) in enumerate(STATIONS):
        cards += (f'<a href="#" class="st{" on" if i == 1 else ""}"><div class="pic"><img src="{scene(key)}" alt="{cap}"><span class="cap">{cap}</span></div>'
                  f'<div class="lbl"><div><b>{page}</b><span>{line}</span></div><span class="go" aria-hidden="true">→</span></div></a>')
    main = (sky(theme) + '<div class="hm-main">'
            f'<div class="hm-hero">{house}<div class="hm-today">{today}</div></div>'
            f'<div class="st-grid">{cards}</div></div>')
    return CSS + shell('', theme, main, ctx='', note='Home · landing')

def headers(theme):
    """How a page carries its station: a scene strip in the page header, the data below stays in the G panels."""
    out = ''
    for page, cap, key, line in [STATIONS[1], STATIONS[6], STATIONS[7]]:
        tabs = {'Gear': ['Sets', 'Upgrade'], 'Wishes &amp; Gachas': ['Skill wishes', 'Aeonic Gacha'], 'Profile': ['Overview', 'Inventory']}[page]
        tb = ''.join(f'<button class="{"on" if k == 0 else ""}" role="tab">{t}</button>' for k, t in enumerate(tabs))
        out += (f'<div style="position:relative;height:150px;border-radius:18px;overflow:hidden;box-shadow:0 3px 0 var(--lip)">'
                f'<img src="{scene(key)}" alt="" style="position:absolute;right:0;top:0;width:520px;height:100%;object-fit:cover;{"filter:brightness(.78)" if theme == "dk" else ""}">'
                f'<div style="position:absolute;inset:0;background:linear-gradient(90deg,var(--panel) 52%,transparent 78%)"></div>'
                f'<div style="position:relative;display:flex;flex-direction:column;gap:10px;padding:22px 26px">'
                f'<span class="lab">{cap}</span><h1 style="margin:0;font:900 34px \'M PLUS Rounded 1c\'">{page}</h1>'
                f'<div style="display:flex;gap:14px;align-items:center"><div class="tabs" role="tablist">{tb}</div><span class="sub">{line}</span></div></div></div>')
    note = ('<div class="sm mut">Page headers: each page shows its home station on the right, faded into the panel colour. '
            'Tables, odds and steppers below stay in the plain panels so numbers stay easy to read.</div>')
    main = f'<div class="col" style="gap:16px">{out}{note}</div>'
    return CSS + shell('Gear', theme, main, ctx='', note='Home · page headers')

L, D = '', 'dk'
ROWS = [('Home', [
    ('Home_Landing_L.dc.html', 'Home · landing · light (day)', lambda: landing(L), 1440, 900),
    ('Home_Landing_D.dc.html', 'Home · landing · dark (night)', lambda: landing(D), 1440, 900),
    ('Home_Headers_L.dc.html', 'Home · page headers · light', lambda: headers(L), 1440, 900),
    ('Home_Headers_D.dc.html', 'Home · page headers · dark', lambda: headers(D), 1440, 900)])]
