import json, os, datetime
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "root", "project")
os.makedirs(OUT, exist_ok=True)
B = "/_blob/"
A = dict(
 cls_Duelist="12fc41fa54e3bb8bc4341cd7c2431897", cls_Mage="1fcd08e2a4dee4fb8405abe681ccc257", cls_Knight="3ce0c121995175c34db8fcf7c84e362e",
 cls_Sorcerer="1d67f483dfdcf6de92f1a1dfc9bf0dd0", cls_Sage="3f32c23b5361baf39bf5b17289ae3220", cls_Warrior="e1ce6733887b8c6b8fddf9ac7299866c",
 Dark="7f5c540f0f52e5462f7d31cd011b0430", Fire="25d7acd1baf0ce6d05dfea53b7754fb3", Physical="89e8e94ce7aa9750f9c4aee158bce3ca",
 Light="1b966f9186c567263dbfdd75a5cde810", Water="1a909120eba190fce70cb1a3d2eefbc6", Wind="f16875178340311b9f877a2e263ce541",
 g_Wand="32faaeb5c698e1bfa786b3a2557e9235", g_Helmet="96e04cbcbb476d00369405f3f4731274", g_Clothes="0fb73966b2f35ccb09e1d0c730303161",
 g_Boot="c6323561d4eaab7fc08ae252f5baf030", g_Book="6d1d907a50bc7188b4d3e3484f234f17", g_Ball="6bd4fd47d17cd1a190baa74842700efe",
 Akane="116878b36242bcfbc0642ad1384b26c7", Chief="40b00ebd11a88cc4d5dfdb1082f78ba0", Hermes="52528367a7a5a965baf2911701a37613",
 Karlos="a55e93aa37aa078930973ae205cbc465", Killian="df6ebc279bbc71d21ddd344dc537299e", Qin="1124795926a413fa04c4aa83f8437213",
 Falko="f0a0e8da79c96130f7be0aa290edab1d", Boaro="8400f271925ae7802a3c7a04830c1fe5", Mandragora="7ea62699ef9fc7ff898871684ad59eef",
 r61005="5194175485ece74d60b174f6c582425d", r61007="91ff0afd47bb6d7e73a4ff8d2999f065", r61107="80c409fad11de62b7f37e74a19dfd6ea",
 r61108="517eb2b7a31d7e74e46874cf78290f33", r61205="4ab37de7687636e96a6a22fda785d168", r61206="cbf1795acb942b0e4070e48ba50b6c02",
 r61301="0d37cac437ab3596d78a8101999d4412", r61304="0fbf522b5f5330977e3472a77cf4bc24", r61402="032928122bfdb67974554e34ca602954",
 r61403="8d7f7129e5c870529dfcdef7c7814018", r61405="115522368c3673fc5a5b148d7db29760", r61605="155f0f25efa240d25faaafc1c8feaf96",
 r61705="39c77eb4ef05836b944e3ae40b16183b", r61805="fdedead5ca7c003dfb58640fb1580bbc", r62013="3d9f11209fb9e1de22622c7c72eb1003")
def u(k): return B + A[k]
Q = dict(Blue="#4a90e2", Purple="#a66ee0", Orange="#e8862e", Gold="#e2b54a")
TIER = dict(SSS="#b99bff", SS="#f07ab8", S="#f0735c", A="#e8b04a", B="#6cbd93", C="#72a8e0", D="#9a958b")
CLS = [("Sorcerer", "#658BFA"), ("Sage", "#41D0AA"), ("Knight", "#FE8900"), ("Duelist", "#FD6463")]
BG, PANEL, PANEL2, LINE, INK, DIM, GOLD = "#11141b", "#1a1f2b", "#222838", "#2e3548", "#eee9dd", "#a9a398", "#e2b54a"
FONTS = '<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Cinzel:wght@600;700&family=Inter:wght@400;500;600;700&display=swap">'


def page(title, body, w, h, fluid=True):
    root = (f'min-height:{h}px;' if fluid else f'width:{w}px;height:{h}px;overflow:hidden;')
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{title}</title>
<script src="./support.js"></script>
</head>
<body>
<x-dc>
<helmet>
{FONTS}
<style>
body{{margin:0;background:{BG}}}
a{{color:{GOLD};text-decoration:none}}a:hover{{color:#f3d488}}
</style>
</helmet>
<div style="{root}position:relative;box-sizing:border-box;background:{BG};color:{INK};font-family:Inter,system-ui,sans-serif;font-size:14px;line-height:1.45">
{body}
</div>
</x-dc>
<script type="text/x-dc" data-dc-script data-props='{{"$preview":{{"width":{w},"height":{h}}}}}'>
class Component extends DCLogic {{
renderVals() {{ return {{}}; }}
}}
</script>
</body>
</html>
'''


def sure(s):
    return ""  # marks dropped (user, 2026-12-16)
    c = {"T": "#6cbd93", "M": "#72a8e0", "A": "#e8b04a"}[s]
    t = {"T": "from the game's tables", "M": "measured or entered by you", "A": "assumed or modelled"}[s]
    return f'<abbr title="{t}" style="display:inline-block;min-width:16px;padding:0 3px;border:1px solid {c};border-radius:4px;color:{c};font:700 10px/14px Inter,sans-serif;text-align:center;text-decoration:none;vertical-align:2px">{s}</abbr>'


def emblem(name, size=22):
    col = dict(CLS + [("Mage", "#658BFA"), ("Warrior", "#FD6463")])[name]
    return f'<span style="display:inline-flex;align-items:center;justify-content:center;width:{size}px;height:{size}px;border-radius:{max(5, size // 5)}px;background:{col};flex:none"><img src="{u("cls_" + name)}" alt="{name}" style="width:{int(size * .8)}px;height:{int(size * .8)}px"></span>'


def elic(e, size=18):
    return f'<span style="display:inline-flex;width:{size + 4}px;height:{size + 4}px;align-items:center;justify-content:center;border-radius:50%;background:#2a2f3d;flex:none"><img src="{u(e)}" alt="{e}" style="width:{size}px;height:{size}px"></span>'


def nav(active, phone=False):
    items = ["Character", "Inventory", "Relics", "Map", "Simulator"]
    def tab(i, pad):
        on = i == active
        return f'<a href="#" style="flex:none;padding:{pad};color:{INK if on else DIM};font-weight:{700 if on else 500};border-bottom:3px solid {GOLD if on else "transparent"}">{i}</a>'
    if phone:
        return f'''<header style="background:{PANEL};border-bottom:1px solid {LINE}">
<div style="display:flex;align-items:center;gap:10px;padding:12px 16px 4px"><span style="font:700 18px Cinzel,serif;color:{GOLD}">SxS Planner</span><span style="margin-left:auto;display:flex;align-items:center;gap:6px;font-size:12px;color:{DIM}">{emblem("Sorcerer", 20)} Lv 45</span></div>
<nav aria-label="Pages" style="display:flex;overflow-x:auto;padding:0 6px;font-size:14px">{"".join(tab(i, "10px 12px") for i in items)}</nav></header>'''
    return f'''<header style="background:{PANEL};border-bottom:1px solid {LINE}">
<div style="max-width:1240px;margin:0 auto;padding:0 24px;display:flex;align-items:center;gap:8px;flex-wrap:wrap">
<span style="font:700 20px Cinzel,serif;color:{GOLD};margin-right:18px">SxS Planner</span>
<nav aria-label="Pages" style="display:flex;flex-wrap:wrap">{"".join(tab(i, "18px 14px") for i in items)}</nav>
<a href="#" style="margin-left:auto;display:flex;align-items:center;gap:8px;padding:6px 12px 6px 6px;border:1px solid {LINE};border-radius:999px;color:{INK}">{emblem("Sorcerer", 26)}<span>Lv 45 · Elite I</span></a>
</div></header>'''


def panel(title, inner, extra=""):
    return f'<section style="background:{PANEL};border:1px solid {LINE};border-radius:14px;padding:16px 18px;{extra}"><h2 style="margin:0 0 12px;font:700 16px Cinzel,serif;letter-spacing:.3px;color:{INK}">{title}</h2>{inner}</section>'


def chip(label, on=False, pre="", post=""):
    st = f"background:{INK};color:{BG};border-color:{INK}" if on else f"background:{PANEL2};color:{INK};border-color:{LINE}"
    return f'<button type="button" style="display:inline-flex;align-items:center;gap:6px;min-height:38px;padding:4px 13px;border:1px solid;border-radius:999px;font:500 13px Inter,sans-serif;cursor:pointer;{st}">{pre}{label}{post}</button>'


RELICS = {  # id: name, quality, element, stats in the game's words, example tier, your stars (None = not owned)
 "61205": ("Stormcaller's Lyre", "Gold", "Wind", ["ATK +12.5%", "Wind DMG +350"], "SS", 3),
 "61705": ("Fate's Grand Banner", "Orange", "Wind", ["Elemental Mastery +295", "Wind DMG +210"], "S", None),
 "61206": ("Eternal Gale Wheel", "Gold", "Wind", ["DEF +12.5%", "Wind RES +350"], "A", 0),
 "61301": ("Nymph's Sword Hilt", "Gold", "Water", ["Crit Rate +5.0%", "Water DMG +350"], "S", None),
 "61805": ("Mirror of Reflections", "Orange", "Water", ["Elemental Mastery +295", "Water DMG +210"], "A", 1),
 "61304": ("Genesis Dew", "Gold", "Water", ["Block +5.0%", "Water RES +350"], "B", None),
 "61405": ("Everburn Throne", "Gold", "Fire", ["ATK +614", "Fire DMG +350"], "S", None),
 "61403": ("Dragonheart Inferno", "Gold", "Fire", ["HP +12.5%", "Fire RES +350"], "A", None),
 "61402": ("Ignis Oculus", "Gold", "Fire", ["DEF +12.5%", "Fire RES +350"], "B", None),
 "61007": ("Pinnacle Radiance", "Gold", "Light", ["Crit DMG +7.5%", "Light DMG +350"], "SS", 6),
 "61005": ("Horn of Abundance", "Gold", "Light", ["DMG Boost +2.5%", "Light DMG +350"], "S", None),
 "62013": ("Gold Seeker", "Purple", "Light", ["ATK +5.0%", "Light DMG +140"], "C", 2),
 "61107": ("Clockwork Arcanum", "Gold", "Dark", ["HP +12.5%", "Dark DMG +350"], "A", None),
 "61108": ("Blight Casket", "Gold", "Dark", ["SPD +12.5%", "Dark DMG +350"], "S", 4),
 "61605": ("Pandemonium Ingot", "Orange", "Dark", ["HP +1,842", "Dark DMG +210"], "B", None),
}


def relic_card(i, w=112, need=None):
    n, q, e, st, t, s = RELICS[i]
    have = "" if s is None else f'<span style="position:absolute;right:-6px;top:-7px;padding:0 6px;border-radius:9px;background:{INK};color:{BG};font:800 11px/18px Inter,sans-serif">{s}★</span>'
    need = "" if not need else f'<span style="font:700 11px Inter,sans-serif;color:{GOLD}">at {need}★</span>'
    lines = "".join(f'<span>{x}</span>' for x in st)
    return f'''<button type="button" aria-label="{n}, tier {t}" style="position:relative;width:{w}px;display:flex;flex-direction:column;align-items:center;gap:2px;padding:6px 4px 8px;border:2px solid {Q[q]};border-radius:12px;background:{Q[q]}1f;color:{INK};cursor:pointer;font-family:Inter,sans-serif">
<span style="position:absolute;left:-7px;top:-7px;min-width:22px;padding:0 4px;border-radius:9px;background:{TIER[t]};color:#14161c;font:800 11px/18px Inter,sans-serif">{t}</span>{have}
<img src="{u("r" + i)}" alt="" style="width:56px;height:56px;object-fit:contain">
<span style="display:flex;align-items:center;gap:3px;font:700 10px Inter,sans-serif;color:{DIM}">{elic(e, 11)}{e}</span>
<span style="font:600 11px/1.2 Inter,sans-serif;text-align:center;min-height:27px">{n}</span>
<span style="display:flex;flex-direction:column;align-items:center;font:10px/13px Inter,sans-serif;color:{DIM}">{lines}</span>{need}
</button>'''


# ---------------------------------------------------------------- Character
def field(val, w=78, big=False):
    """A number the player types: looks like an input box."""
    f = "700 22px Cinzel,serif" if big else "600 14px Inter,sans-serif"
    return f'<input type="text" inputmode="numeric" value="{val}" aria-label="value" style="width:{w}px;box-sizing:border-box;padding:{"4px 8px" if big else "5px 8px"};border:1px solid #4a5370;border-bottom:2px solid {GOLD}99;border-radius:7px;background:#0f1219;color:{INK};font:{f};text-align:right;font-variant-numeric:tabular-nums">'


def select(val, w=120):
    return f'<span style="position:relative;display:inline-block"><select aria-label="value" style="appearance:none;width:{w}px;padding:5px 26px 5px 9px;border:1px solid #4a5370;border-bottom:2px solid {GOLD}99;border-radius:7px;background:#0f1219;color:{INK};font:600 14px Inter,sans-serif"><option>{val}</option></select><span style="position:absolute;right:9px;top:50%;transform:translateY(-50%);pointer-events:none;color:{DIM};font-size:10px">▼</span></span>'


def stat_row(label, val, s="M"):
    return f'<div style="display:flex;justify-content:space-between;align-items:center;gap:8px;padding:5px 0;border-top:1px solid {LINE}"><label style="color:{DIM}">{label}</label>{field(val, 96)}</div>'


STAMINA_SVG = f'<svg aria-hidden="true" width="22" height="22" viewBox="0 0 24 24"><path d="M13 2 4 14h7l-1 8 9-12h-7z" fill="{GOLD}" stroke="#8a6a1c" stroke-width="1"/></svg>'


def popover(phone=False):
    """Stamina and today's calculated Stamina plan, opened from the button at the bottom right."""
    plan = [("Defeat monsters", "11 times", 55, "Battle Essence for skill slots, Depleted Core 3 of 5 for Elite II"),
            ("Iron Mining", "22 times", 110, "Raw Ore: gear to Level 52 needs 41,200, you have 18,600"),
            ("Gold Mining", "5 times", 25, "Rolla for the gear levels above"),
            ("Realm: Ironvein Pit", "25 Iron Hammers", 0, "free tools, no Stamina")]
    li = "".join(f'''<li style="display:grid;grid-template-columns:minmax(0,1fr) auto;gap:2px 8px;padding:8px 0;border-top:1px solid {LINE}">
<b style="font-weight:600">{a} <span style="font-weight:500;color:{DIM}">× {b.split()[0]}</span></b><span style="color:{GOLD};font-weight:700">{c if c else "free"}{" ⚡" if c else ""}</span>
<span style="grid-column:1/3;font-size:11px;color:{DIM}">{d}</span></li>''' for a, b, c, d in plan)
    w = "calc(100% - 24px)" if phone else "340px"
    return f'''<div role="dialog" aria-label="Stamina plan" style="position:absolute;right:12px;bottom:84px;width:{w};box-sizing:border-box;background:{PANEL};border:1px solid {GOLD}88;border-radius:16px;padding:14px 16px;box-shadow:0 14px 40px #000a;z-index:5">
<div style="display:flex;align-items:center;gap:8px;margin-bottom:10px">{STAMINA_SVG}<b style="font:700 16px Cinzel,serif">Stamina</b><button type="button" aria-label="Close" style="margin-left:auto;width:30px;height:30px;border:0;border-radius:8px;background:{PANEL2};color:{INK};cursor:pointer">×</button></div>
<div style="display:flex;align-items:center;gap:8px">{field("212", 70)}<span style="color:{DIM}">/ 300</span><span style="margin-left:auto;padding:2px 8px;border-radius:999px;background:{GOLD}22;color:{GOLD};font-weight:700;font-size:12px">+5 an hour</span></div>
<div style="margin:6px 0 12px;font-size:12px;color:{DIM}">Full in 17 h 36 m · at 05:12 tomorrow</div>
<div style="display:flex;align-items:baseline;gap:8px"><b style="font-size:13px">Today's plan</b><span style="margin-left:auto;font-size:12px;color:{DIM}">190 Stamina</span></div>
<ol style="list-style:none;margin:4px 0 8px;padding:0;font-size:13px">{li}</ol>
<div style="padding:8px 10px;border-radius:10px;background:{PANEL2};font-size:12px;color:{DIM}">Worked out from your Character, gear and Inventory. <a href="#">Update Inventory →</a></div>
</div>'''


def fab(open_=False):
    ring = f"box-shadow:0 0 0 3px {GOLD}66," if open_ else "box-shadow:"
    return f'<button type="button" aria-label="Stamina plan" style="position:absolute;right:16px;bottom:16px;z-index:6;display:flex;align-items:center;gap:6px;height:56px;padding:0 16px 0 12px;border:1px solid {GOLD};border-radius:999px;background:{PANEL};color:{INK};font:700 14px Inter;cursor:pointer;{ring}0 8px 24px #0009">{STAMINA_SVG}212/300</button>'


COMP_CLASS = {"Killian": "Sage", "Hermes": "Sorcerer", "Qin": "Duelist", "Akane": "Sorcerer", "Karlos": "Duelist", "Chief": "Sage"}

GEAR = [  # slot, art, name, level, Primary Stat, Secondary Stats
    ("Weapon", "g_Wand", "Tidal Staff", "Staff", "Legendary", 38, 49, "7.02K", ("ATK", "1,240"), ("Crit Rate", "2.1%"), [("SPD", "86"), ("HP", "4.0%"), ("Crit DMG", "4.4%")], None),
    ("Off-Hand", "g_Book", "Gear Codex", "Spellbook", "Legendary", 37, 49, "6.51K", ("ATK", "774"), ("ATK", "308"), [("DEF", "11.3%"), ("Effect Hit Rate", "203"), ("Block Rate", "3.64%")], "Summon: Gnoll Flinger"),
    ("Helmet", "g_Helmet", "Mist Mask", "Helmet", "Legendary", 36, 48, "5.80K", ("HP", "3,980"), ("DEF", "212"), [("Crit DMG", "4.2%"), ("Effect RES", "3.0%"), ("ATK", "120")], None),
    ("Armor", "g_Clothes", "Hadal Armor", "Armor", "Legendary", 36, 48, "5.92K", ("DEF", "860"), ("HP", "1,120"), [("HP", "5.5%"), ("Block Rate", "1.8%"), ("SPD", "40")], None),
    ("Boots", "g_Boot", "Ocean Greaves", "Boots", "Legendary", 35, 47, "5.41K", ("SPD", "210"), ("ATK", "160"), [("ATK", "3.2%"), ("Effect Hit Rate", "150"), ("DEF", "95")], None),
]


def gear_card(slot, k, n, kind, qual, plus, lv, power, main, second, extra, effect):
    row = lambda a, b, hi=False: f'<div style="display:flex;justify-content:space-between;align-items:center;gap:6px;padding:3px 4px;border-radius:6px;background:{"#ffffff14" if hi else "transparent"}">{statsel(a, hi)}{field(b, 66)}</div>'
    eff = "" if not effect else f'<div style="margin-top:6px;font-size:11px;line-height:1.35;color:{DIM}">Triggers <span style="color:{Q["Orange"]}">&lt;{effect}&gt;</span> before battle starts. <a href="#" style="font-size:11px">change</a></div>'
    return f'''<div style="flex:1 1 190px;box-sizing:border-box;min-width:0;display:flex;flex-direction:column;border:2px solid {Q["Orange"]};border-radius:12px;background:{PANEL2};overflow:hidden">
<div style="padding:7px 10px;background:linear-gradient(90deg,#b8692a,#7a4420);display:flex;align-items:center;gap:4px;font:700 13px/1.2 Inter;color:#fff6e8"><span style="min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">{n}</span><span style="display:flex;align-items:center;margin-left:auto">+{field(plus, 42)}</span></div>
<div style="display:flex;align-items:center;gap:8px;padding:8px 10px;background:#2a2320">
<div style="flex:1;min-width:0"><div style="font-size:11px;color:{DIM}">{slot if slot == kind else slot + " · " + kind}</div><div style="font-size:11px;font-weight:700;color:{Q["Orange"]}">{qual}</div><div style="font:700 17px Inter">⚔ {power}</div></div>
<div style="display:flex;flex-direction:column;align-items:flex-end;gap:3px"><img src="{u(k)}" alt="" style="width:48px;height:48px;object-fit:contain"><span style="display:flex;align-items:center;gap:4px;font-size:11px;color:{DIM}">Level {field(lv, 44)}</span></div></div>
<div style="padding:8px 8px 10px;font-size:12px;display:flex;flex-direction:column;gap:1px">{row(*main, True)}{row(*second)}
<div style="font-size:11px;color:{DIM};margin:6px 6px 2px">Additional Stats</div>{"".join(row(a, b) for a, b in extra)}{eff}</div>
</div>'''


def statsel(name, hi=False):
    return f'<span style="position:relative;flex:1;min-width:0"><select aria-label="Stat" style="appearance:none;width:100%;padding:4px 20px 4px 7px;border:1px solid #4a5370;border-radius:6px;background:#0f1219;color:{INK if hi else DIM};font:{700 if hi else 500} 12px Inter"><option>{name}</option></select><span style="position:absolute;right:7px;top:50%;transform:translateY(-50%);pointer-events:none;color:{DIM};font-size:9px">▼</span></span>'


RELIC_SLOTS = [("Wind", ["61205", "61705", "61206"]), ("Light", ["61007", "61005", "62013"]), ("Dark", ["61108", "61107", "61605"]),
               ("Water", ["61301", "61805", "61304"]), ("Fire", ["61405", "61403", "61402"])]


def relic_slot(i):
    if i is None:
        return f'<button type="button" aria-label="Empty slot" style="width:58px;height:58px;border:2px dashed {LINE};border-radius:12px;background:none;color:{DIM};font-size:22px;cursor:pointer">+</button>'
    n, q, e, st, t, s = RELICS[i]
    star = "" if s is None else f'<span style="position:absolute;right:-5px;bottom:-6px;padding:0 5px;border-radius:8px;background:{INK};color:{BG};font:800 10px/16px Inter">{s}★</span>'
    return f'<button type="button" title="{n}" aria-label="{n}" style="position:relative;width:58px;height:58px;padding:3px;border:2px solid {Q[q]};border-radius:12px;background:{Q[q]}1f;cursor:pointer"><img src="{u("r" + i)}" alt="" style="width:100%;height:100%;object-fit:contain">{star}</button>'


def character():
    stats = [("ATK", "6,660"), ("DEF", "4,920"), ("HP", "32,800"), ("SPD", "3,690"), ("Crit Rate", "5.3%"), ("Crit DMG", "54.8%"),
             ("Crit RES", "5.3%"), ("Block Rate", "4.2%"), ("DMG Boost", "2.0%"), ("Healing Boost", "23.4%")]
    half = len(stats) // 2
    statcols = "".join(f'<div style="flex:1 1 200px;min-width:0">{"".join(stat_row(a, b) for a, b in part)}</div>' for part in (stats[:half], stats[half:]))
    gearhtml = "".join(gear_card(*g) for g in GEAR)
    relicrows = "".join(f'<div style="display:flex;align-items:center;gap:10px;padding:7px 0;border-top:1px solid {LINE}"><span style="display:flex;align-items:center;gap:6px;width:74px;flex:none;font-weight:600;font-size:13px">{elic(e, 15)}{e}</span><div style="display:flex;gap:8px">{"".join(relic_slot(i) for i in ids + [None])}</div></div>' for e, ids in RELIC_SLOTS)
    comphtml = "".join(f'''<a href="#" style="display:flex;flex-direction:column;align-items:center;gap:4px;width:100px;color:{INK}">
<img src="{u(n)}" alt="" style="width:64px;height:64px;border-radius:50%;object-fit:cover;background:{PANEL2};border:2px solid {LINE}">
<span style="font-weight:600;font-size:13px">{n}</span><span style="display:flex;align-items:center;gap:5px;font-size:12px;color:{DIM}">{emblem(COMP_CLASS[n], 18)}{COMP_CLASS[n]}</span>
<span style="display:flex;align-items:center;gap:5px;font-size:11px;color:{DIM}">Affinity {field(lv, 46)}</span></a>''' for n, lv in [("Killian", 20), ("Hermes", 20), ("Qin", 20), ("Akane", 17), ("Karlos", 2), ("Chief", 1)])
    pets = "".join(f'''<a href="#" style="display:flex;align-items:center;gap:10px;padding:8px 10px;border:1px dashed {LINE};border-radius:12px;color:{DIM}">
<img src="{u(n)}" alt="" style="width:44px;height:44px;object-fit:contain;opacity:.6"><span><span style="display:block;color:{INK};font-weight:600">{n}</span>Not owned · try as a what-if</span></a>''' for n in ["Falko", "Boaro", "Mandragora"])
    hero = f'''<section style="display:flex;flex-wrap:wrap;gap:18px;align-items:center;background:{PANEL};border:1px solid {LINE};border-radius:16px;padding:18px 20px">
{emblem("Sorcerer", 72)}
<div style="flex:1 1 260px;min-width:0"><div style="font-size:12px;color:{DIM};text-transform:uppercase;letter-spacing:1px">Character</div>
<h1 style="margin:2px 0 8px;font:700 30px Cinzel,serif">Sorcerer</h1>
<div style="display:flex;flex-wrap:wrap;align-items:center;gap:8px 20px;color:{DIM}"><label style="display:flex;align-items:center;gap:8px">Character Level {field("45", 58)}</label><label style="display:flex;align-items:center;gap:8px">Rank {select("Elite I", 116)}</label><label style="display:flex;align-items:center;gap:8px">Region {select("Cinder Ridge", 150)}</label></div></div>
<label style="display:flex;flex-direction:column;align-items:flex-end;gap:4px"><span style="font-size:12px;color:{DIM}">Power</span>{field("98,400", 140, True)}</label>
<div style="display:flex;gap:8px;flex-wrap:wrap;width:100%">{chip("Export profile")}{chip("Import profile")}{chip("Read from screenshots (later)")}</div>
</section>'''
    attrs = panel("Attributes", f'<div style="display:flex;flex-wrap:wrap;column-gap:28px">{statcols}</div><p style="margin:10px 0 0;font-size:12px;color:{DIM}">Copy these from the Attributes screen in the game.</p>')
    relicbox = panel("Relics", f'<p style="margin:-6px 0 4px;font-size:12px;color:{DIM}">Four slots per element. Tap a slot to pick a relic; the badge is its Star Level.</p>{relicrows}<a href="#" style="display:inline-block;margin-top:10px">Open the relic tier list →</a>')
    body = f'''{nav("Character")}
<main style="max-width:1240px;margin:0 auto;padding:22px 24px 90px;display:flex;flex-direction:column;gap:16px">
{hero}
<div style="display:flex;flex-wrap:wrap;gap:16px">
<div style="flex:1 1 480px;min-width:0">{attrs}</div>
<div style="flex:1 1 420px;min-width:0">{relicbox}</div>
</div>
{panel("Gear", f'<div style="display:flex;flex-wrap:wrap;gap:12px">{gearhtml}</div>')}
<div style="display:flex;flex-wrap:wrap;gap:16px">
<div style="flex:2 1 520px;min-width:0">{panel("Companions", f'<div style="display:flex;flex-wrap:wrap;gap:14px">{comphtml}</div>')}</div>
<div style="flex:1 1 300px;min-width:0">{panel("Pets", f'<div style="display:flex;flex-direction:column;gap:8px">{pets}</div>')}</div>
</div>
</main>
{popover()}{fab(True)}'''
    return page("Character", body, 1280, CHAR_H)


CHAR_H = 1650


# ---------------------------------------------------------------- Relics
REGIONS = [("Verdantglade", ["Physical", "Dark", "Water", "Wind"], 4), ("Cinder Ridge", ["Physical", "Light", "Fire", "Wind"], 7),
           ("Aqualis", ["Water", "Physical", "Dark"], 10), ("Loong Haven", ["Dark", "Wind"], 13), ("Aethyris", ["Physical", "Light", "Dark"], 16),
           ("Harpadia", ["Light", "Dark", "Water", "Fire", "Physical"], 19), ("Ignis", ["Fire", "Water", "Physical"], 22),
           ("Aeperis", ["Dark", "Physical", "Wind", "Water", "Fire"], 25)]


def relics(phone=False):
    if phone:
        reg = f'<label style="display:flex;flex-direction:column;gap:4px;font-size:12px;color:{DIM}">Region<select style="font:16px Inter;padding:10px;border-radius:10px;background:{PANEL2};color:{INK};border:1px solid {LINE}"><option>2 · Cinder Ridge (Relic Lv 7)</option></select></label>'
    else:
        reg = "".join(chip(f'{i + 1} · {n}', i == 1, "", '<span style="display:inline-flex;gap:1px">' + "".join(elic(e, 13) for e in es) + "</span>") for i, (n, es, lv) in enumerate(REGIONS))
    cls = chip("Any class") + "".join(chip(n, n == "Sorcerer", emblem(n, 20)) for n, c in CLS)
    order = ["All", "Wind", "Light", "Dark", "Water", "Fire"]
    elems = "".join(f'<button type="button" style="flex:none;display:flex;align-items:center;gap:6px;padding:10px 12px;background:none;border:0;border-bottom:3px solid {GOLD if e == "All" else "transparent"};margin-bottom:-2px;color:{INK if e == "All" else DIM};font:600 14px Inter;cursor:pointer">{"" if e == "All" else elic(e, 14)}{e if i < 2 else f"{i} {e}"}</button>' for i, e in enumerate(order))
    rows = [("SS", [("61205", None)]), ("S", [("61705", None), ("61206", "5")]), ("A", [("61206", None)])]
    rows = [("SS", [("61205", None), ("61007", None)]), ("S", [("61705", None), ("61108", None), ("61405", None), ("61206", "4")]),
            ("A", [("61206", None), ("61805", None), ("61403", None)]), ("B", [("61304", None), ("61605", None)])]
    cols = ["Damage", "HP", "DEF and RES", "SPD"]
    def kind(i):
        s = RELICS[i][3][0]
        return 3 if "SPD" in s else 1 if "HP" in s else 2 if ("DEF" in s or "RES" in s or "Block" in s) else 0
    if phone:
        grid = "".join(f'<div style="display:flex;gap:8px;padding:14px 0;border-top:1px solid {LINE}"><div style="width:30px;flex:none;font:800 18px Cinzel;color:{TIER[t]};padding-top:20px">{t}</div><div style="display:flex;flex-wrap:wrap;gap:16px 10px;flex:1">{"".join(relic_card(i, 128, n) for i, n in items)}</div></div>' for t, items in rows)
    else:
        head = f'<div style="display:grid;grid-template-columns:44px repeat(4,minmax(0,1fr));gap:8px;padding:0 0 6px;font-size:12px;font-weight:700;color:{DIM}"><span></span>{"".join(f"<span>{c}</span>" for c in cols)}</div>'
        def cell(items, k):
            return '<div style="display:flex;flex-wrap:wrap;gap:16px 10px">' + "".join(relic_card(i, 112, n) for i, n in items if kind(i) == k) + "</div>"
        grid = head + "".join(f'<div style="display:grid;grid-template-columns:44px repeat(4,minmax(0,1fr));gap:8px;padding:14px 0;border-top:1px solid {LINE}"><div style="font:800 20px Cinzel;color:{TIER[t]};padding-top:24px;text-align:center">{t}</div>{"".join(cell(items, k) for k in range(4))}</div>' for t, items in rows)
    wear = [("Wind", ["61205", "61705", "61206"]), ("Light", ["61007", "61005", "62013"]), ("Dark", ["61108", "61107", "61605"])]
    wearhtml = "".join(f'<div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;padding:8px 0;border-top:1px solid {LINE}">{elic(e, 16)}' + "".join(f'<span style="display:flex;align-items:center;gap:6px;min-width:0;flex:1 1 {120 if phone else 180}px;font-size:{12 if phone else 13}px"><img src="{u("r" + i)}" alt="" style="width:34px;height:34px;object-fit:contain">{RELICS[i][0]}</span>' for i in ids) + "</div>" for e, ids in wear)
    pad = "16px" if phone else "22px 24px 40px"
    lab = lambda t: "" if phone else f'<span style="width:64px;flex:none;padding-top:11px;font-size:11px;letter-spacing:1px;text-transform:uppercase;color:{DIM}">{t}</span>'
    tabs = "".join(f'<button type="button" style="padding:10px {14 if phone else 18}px;background:none;border:0;border-bottom:3px solid {GOLD if i == 0 else "transparent"};margin-bottom:-2px;color:{INK if i == 0 else DIM};font:700 {15 if phone else 16}px Inter;cursor:pointer">{t}</button>' for i, t in enumerate(["Relics", "Relic Sets"]))
    body = f'''{nav("Relics", phone)}
<main style="max-width:1240px;margin:0 auto;padding:{pad};padding-bottom:90px;display:flex;flex-direction:column;gap:14px">
<div style="display:flex;flex-wrap:wrap;align-items:flex-end;gap:6px 12px"><h1 style="margin:0;font:700 {24 if phone else 30}px Cinzel,serif">Relic tier list</h1></div>
<div style="display:flex;border-bottom:2px solid {LINE}">{tabs}</div>
<div style="display:flex;flex-direction:column;gap:8px">
<div style="display:flex;gap:8px">{lab("Region")}<div style="display:flex;flex-wrap:wrap;gap:6px;flex:1;min-width:0">{reg}</div></div>
<div style="display:flex;gap:8px">{lab("Class")}<div style="display:flex;flex-wrap:wrap;gap:6px;flex:1;min-width:0">{cls}</div></div>
<div style="display:flex;gap:8px">{lab("Fight")}<div style="display:flex;flex-wrap:wrap;gap:6px;flex:1;min-width:0">{chip("Bosses", True)}{chip("Arena")}{chip("Only mine (143)")}{chip("Mark Star Levels")}</div></div>
</div>
{panel("What to wear", f'<p style="margin:-4px 0 6px;font-size:12px;color:{DIM}">Sorcerer at Cinder Ridge, from your relics at your Star Levels</p>{wearhtml}')}
<div style="display:flex;flex-wrap:wrap;border-bottom:2px solid {LINE}">{elems}</div>
<p style="margin:-6px 0 0;font-size:12px;color:{DIM}">Numbers on the tabs: the order to fill your relic slots as a Sorcerer here.</p>
<section aria-label="All relics" style="background:{PANEL};border:1px solid {LINE};border-radius:14px;padding:{"10px 12px" if phone else "14px 18px"}">{grid}</section>
<p style="margin:0;font-size:12px;color:{DIM}"><b style="color:{INK}">S</b>: as good as your fourth best of its element. <b style="color:{INK}">SS, SSS</b>: 1.5 and 2.5 times that. <b style="color:{INK}">A B C</b>: 75, 50, 25 percent. “at 4★”: reaches this tier at Star Level 4.</p>
</main>
{fab()}'''
    return page("Relic tier list" + (" (phone)" if phone else ""), body, 390 if phone else 1280, 2400 if phone else 1350, fluid=not phone)


# ---------------------------------------------------------------- Map (real Cinder Ridge regions)
MAPDIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "map")
MAPS = ["Originisle", "Verdantglade", "Cinder Ridge", "Aqualis", "Loong Haven", "Whaleback", "Aethyris", "Harpadia", "Ignis", "Aeperis"]
MAPPROG = {"Originisle": 100, "Verdantglade": 100, "Cinder Ridge": 21}


def load_map(n):
    m = json.load(open(os.path.join(MAPDIR, f"m{n}.json"), encoding="utf-8"))
    byid = {r["id"]: (int(k), r) for k, r in m["regions"].items()}
    for k, r in byid.values():
        r["adj"] = [a - 1 for a in r.get("adj0", r["adj"])]  # adjacency in the file uses grid keys (id + 1)
        r["adj0"] = [a + 1 for a in r["adj"]]
    return m, byid


def map_state(m, byid, cleared_max=44, open_max=52, keep_open=()):
    """Example progress: everything reachable up to level cleared_max is cleared."""
    st = {}
    todo = [0]
    while todo:
        i = todo.pop()
        if i in st:
            continue
        k, r = byid[i]
        if r["lvl"] <= cleared_max and i not in keep_open:
            st[i] = "cleared"
            todo += r["adj"]
    for i, (k, r) in byid.items():
        if i in st:
            continue
        if any(st.get(a) == "cleared" for a in r["adj"]) and r["lvl"] <= open_max:
            st[i] = "open"
        else:
            st[i] = "locked"
    return st


def win_pct(lvl):
    return max(4, min(97, round(100 - (lvl - 43) * 9)))


def win_col(w):
    return "#5fc58a" if w >= 70 else "#e2b54a" if w >= 40 else "#e0705c"


def map_svg(n, st, sel=None, wall=None, order=None, width="100%"):
    m, byid = load_map(n)
    w, h, g = m["w"], m["h"], m["grid"]
    key2id = {v[0]: i for i, v in byid.items()}
    runs = {}
    for y in range(h):
        x = 0
        while x < w:
            k = g[y * w + x]
            x0 = x
            while x < w and g[y * w + x] == k:
                x += 1
            if k:
                runs.setdefault(key2id[k], []).append(f"M{x0} {y}h{x - x0}v1h{x0 - x}z")
    # borders between different cells
    hs, vs = [], []
    for y in range(h + 1):
        x = 0
        while x < w:
            a = g[(y - 1) * w + x] if y > 0 else 0
            b = g[y * w + x] if y < h else 0
            if a != b:
                x0 = x
                while x < w and ((g[(y - 1) * w + x] if y > 0 else 0) != (g[y * w + x] if y < h else 0)):
                    x += 1
                hs.append(f"M{x0} {y}h{x - x0}")
            else:
                x += 1
    for x in range(w + 1):
        y = 0
        while y < h:
            a = g[y * w + x - 1] if x > 0 else 0
            b = g[y * w + x] if x < w else 0
            if a != b:
                y0 = y
                while y < h and ((g[y * w + x - 1] if x > 0 else 0) != (g[y * w + x] if x < w else 0)):
                    y += 1
                vs.append(f"M{x} {y0}v{y - y0}")
            else:
                y += 1
    fills = []
    for i, d in runs.items():
        r = byid[i][1]
        s = st[i]
        if s == "cleared":
            c, op = "#4f6a5d", 1
        elif s == "open":
            c, op = win_col(win_pct(r["lvl"])), .55
        else:
            c, op = "#232838", 1
        fills.append(f'<path d="{"".join(d)}" fill="{c}" fill-opacity="{op}"><title>{r["nm"]} · Level {r["lvl"]}</title></path>')
    labels = []
    for i, (k, r) in byid.items():
        x, y = r["cx"], r["cy"]
        s = st[i]
        if s == "open":
            wv = win_pct(r["lvl"])
            labels.append(f'<g><rect x="{x - 9:.1f}" y="{y - 4.6:.1f}" width="18" height="8" rx="4" fill="#11141b" stroke="{win_col(wv)}" stroke-width=".7"/><text x="{x:.1f}" y="{y + 1.6:.1f}" text-anchor="middle" font-size="5.2" font-weight="800" fill="{win_col(wv)}">{wv}%</text></g>')
            if r["tag"] == "Main":
                labels.append(f'<text x="{x:.1f}" y="{y + 9.5:.1f}" text-anchor="middle" font-size="3.6" font-weight="600" fill="#eee9dd" paint-order="stroke" stroke="#11141b" stroke-width="1.2">{r["nm"]}</text>')
        elif r["tag"] == "Main":
            fillc = "#c9d6cf" if s == "cleared" else "#7d8499"
            icon = "✓ " if s == "cleared" else "🔒 "
            labels.append(f'<text x="{x:.1f}" y="{y + 1.2:.1f}" text-anchor="middle" font-size="3.4" font-weight="600" fill="{fillc}" paint-order="stroke" stroke="#11141b" stroke-width="1.1">{icon}{r["nm"]}</text>')
        if order and i in order:
            labels.append(f'<g><circle cx="{x:.1f}" cy="{y - 7:.1f}" r="3.4" fill="{GOLD}"/><text x="{x:.1f}" y="{y - 5.6:.1f}" text-anchor="middle" font-size="3.8" font-weight="800" fill="#14161c">{order[i]}</text></g>')
    def outline(i):
        kk = [k for k, v in key2id.items() if v == i][0]
        cell = lambda x, y: g[y * w + x] if 0 <= x < w and 0 <= y < h else 0
        seg = []
        for y in range(h + 1):
            for x in range(w):
                if (cell(x, y - 1) == kk) != (cell(x, y) == kk):
                    seg.append(f"M{x} {y}h1")
        for x in range(w + 1):
            for y in range(h):
                if (cell(x - 1, y) == kk) != (cell(x, y) == kk):
                    seg.append(f"M{x} {y}v1")
        return "".join(seg)
    ring = ""
    for i, c, wdt in ((sel, "#ffffff", 1.2), (wall, "#e0705c", 1.0)):
        if i is None:
            continue
        ring += f'<path d="{outline(i)}" fill="none" stroke="{c}" stroke-width="{wdt}" stroke-linecap="square"/>'
    wl = ""
    if wall is not None:
        r = byid[wall][1]
        wl = f'<g><rect x="{r["cx"] - 14:.1f}" y="{r["cy"] - 15.5:.1f}" width="28" height="7" rx="3.5" fill="#e0705c"/><text x="{r["cx"]:.1f}" y="{r["cy"] - 10.6:.1f}" text-anchor="middle" font-size="4.4" font-weight="800" fill="#14161c">YOUR WALL</text></g>'
    return f'''<svg viewBox="-2 -2 {w + 4} {h + 4}" width="{width}" role="img" aria-label="Map of the regions" style="display:block;font-family:Inter,sans-serif">
<rect x="-2" y="-2" width="{w + 4}" height="{h + 4}" fill="#0c151d"/>
{"".join(fills)}
<path d="{"".join(hs + vs)}" fill="none" stroke="#0c151d" stroke-width=".55"/>
{ring}{"".join(labels)}{wl}
</svg>'''


def map_tabs(active):
    return "".join(f'<button type="button" style="flex:none;display:flex;flex-direction:column;align-items:flex-start;gap:2px;padding:8px 12px;border:1px solid {GOLD if n == active else LINE};border-radius:10px;background:{PANEL2 if n == active else "transparent"};color:{INK if n in MAPPROG else DIM};font:600 13px Inter;cursor:pointer">{n}<span style="font-size:11px;font-weight:500;color:{("#6cbd93" if MAPPROG.get(n) == 100 else GOLD) if n in MAPPROG else DIM}">{(str(MAPPROG[n]) + "% explored") if n in MAPPROG else "🔒 locked"}</span></button>' for n in MAPS)


def legend():
    item = lambda c, t, op=1: f'<span style="display:flex;align-items:center;gap:6px"><span style="width:14px;height:14px;border-radius:4px;background:{c};opacity:{op}"></span>{t}</span>'
    return f'<div style="display:flex;flex-wrap:wrap;gap:6px 16px;font-size:12px;color:{DIM}">{item("#4f6a5d", "Cleared")}{item("#5fc58a", "Open: likely win", .7)}{item("#e2b54a", "Open: close", .7)}{item("#e0705c", "Open: likely loss", .7)}{item("#232838", "Locked")}<span>% = your win chance with your current setup</span></div>'


def mapboard():
    m, byid = load_map(12)
    st = map_state(m, byid, cleared_max=46, open_max=52)
    opens = [i for i, s in st.items() if s == "open"]
    mains = [i for i in opens if byid[i][1]["tag"] == "Main"]
    wall = min(mains, key=lambda i: win_pct(byid[i][1]["lvl"]) * 100 - i) if mains else None
    sel = 12  # Cinder Ridge V
    r = byid[sel][1]
    wv = win_pct(r["lvl"])
    here = "".join(relic_slot(i) for i in ["61205", "61007", "61108", "61805"])
    comps = "".join(f'<img src="{u(n)}" alt="{n}" title="{n}" style="width:40px;height:40px;border-radius:50%;object-fit:cover;background:{PANEL2}">' for n in ["Killian", "Hermes", "Qin"])
    ups = [("+2 Character Levels", 73), ("Gear to Level 52", 68), ("Horn of Abundance instead of Gold Seeker", 61)]
    upshtml = "".join(f'<div style="display:flex;justify-content:space-between;gap:8px;padding:6px 0;border-top:1px solid {LINE}"><span>{a}</span><b style="color:{win_col(b)}">{b}%</b></div>' for a, b in ups)
    whats = [("Elites", "2"), ("Monster camps", "2"), ("Roaming monsters", "5"), ("Gold Mining", "1"), ("Sand Mining", "2"), ("Chests", "1")]
    whatshtml = "".join(f'<span style="padding:4px 9px;border-radius:999px;background:{PANEL2};font-size:12px">{a} <b>{b}</b></span>' for a, b in whats)
    side = f'''<aside style="flex:0 0 360px;min-width:0;display:flex;flex-direction:column;gap:12px">
<section style="background:{PANEL};border:1px solid {LINE};border-radius:14px;padding:16px 18px">
<div style="display:flex;align-items:baseline;gap:8px"><h2 style="margin:0;font:700 20px Cinzel,serif">{r["nm"]}</h2><span style="margin-left:auto;font-size:12px;color:{DIM}">Main region</span></div>
<div style="display:flex;flex-wrap:wrap;gap:4px 16px;margin:6px 0 12px;font-size:13px;color:{DIM}"><span>Level <b style="color:{INK}">48</b></span><span>Rcmd Power <b style="color:{INK}">107,000</b></span><span>Progress <b style="color:{INK}">0 / 530</b></span></div>
<div style="display:flex;align-items:center;gap:14px;padding:12px;border-radius:12px;background:{win_col(wv)}1f;border:1px solid {win_col(wv)}66">
<div style="font:800 40px Cinzel,serif;color:{win_col(wv)}">{wv}%</div><div style="font-size:13px">likely to win with this setup<div style="font-size:12px;color:{DIM}">Your Power 98,400 · 1,000 simulated fights against its elites</div></div></div>
<div style="display:flex;align-items:center;gap:8px;margin-top:12px">{here}</div>
<div style="display:flex;align-items:center;gap:8px;margin-top:8px">{comps}<a href="#" style="margin-left:auto;font-size:13px">Change setup →</a></div>
</section>
{panel("What raises your chance", upshtml)}
{panel("To enter", f'<div style="display:flex;justify-content:space-between;padding:6px 0;border-top:1px solid {LINE}"><span>Character Level 44</span><b style="color:#6cbd93">✓ 45</b></div>')}
{panel("What is here", f'<div style="display:flex;flex-wrap:wrap;gap:6px">{whatshtml}</div><p style="margin:10px 0 0;font-size:12px;color:{DIM}">Drops: Detached Tail, Chalk Stone Shard</p>')}
<div style="display:flex;gap:8px"><a href="#" style="flex:1;text-align:center;padding:11px;border-radius:10px;background:{GOLD};color:#14161c;font-weight:700">Watch the fight</a><button type="button" style="flex:1;padding:11px;border:1px solid {LINE};border-radius:10px;background:{PANEL2};color:{INK};font:600 14px Inter">Mark as cleared</button></div>
</aside>'''
    body = f'''{nav("Map")}
<main style="max-width:1240px;margin:0 auto;padding:22px 24px 90px;display:flex;flex-direction:column;gap:14px">
<div style="display:flex;flex-wrap:wrap;align-items:flex-end;gap:8px 16px"><h1 style="margin:0;font:700 30px Cinzel,serif">Map</h1>
<span style="color:{DIM}">You are in <b style="color:{INK}">Cinder Ridge IV</b> · Character Level 45 · Power 98,400</span>
<a href="#" style="margin-left:auto;font-size:13px">Set where you are</a></div>
<div style="display:flex;gap:8px;overflow-x:auto;padding-bottom:2px">{map_tabs("Cinder Ridge")}</div>
<div style="display:flex;flex-wrap:wrap;gap:16px;align-items:flex-start">
<section style="flex:1 1 640px;min-width:0;position:relative;background:#0c151d;border:1px solid {LINE};border-radius:16px;overflow:hidden">
{map_svg(12, st, sel=sel, wall=wall)}
<div style="position:absolute;right:12px;top:12px;display:flex;flex-direction:column;gap:6px">{"".join(f'<button type="button" aria-label="{t}" style="width:36px;height:36px;border:1px solid {LINE};border-radius:9px;background:{PANEL};color:{INK};font:700 18px Inter">{s}</button>' for s, t in (("+", "Zoom in"), ("−", "Zoom out")))}</div>
<div style="position:absolute;left:12px;top:12px;display:flex;gap:4px;padding:3px;border-radius:10px;background:{PANEL}">{"".join(f'<button type="button" style="padding:6px 10px;border:0;border-radius:7px;background:{INK if i == 0 else "transparent"};color:{BG if i == 0 else DIM};font:600 12px Inter">{t}</button>' for i, t in enumerate(["Win chance", "Region level", "What opens it"]))}</div>
</section>
{side}
</div>
{legend()}
<p style="margin:0;font-size:12px;color:{DIM}">Region shapes, names, levels and Rcmd Power are the game's own. Which regions are cleared, the win chances and your Power are examples.</p>
</main>
{fab()}'''
    return page("Map", body, 1280, 1120)


# ---------------------------------------------------------------- Simulator: same map, clears by itself
def simboard():
    m, byid = load_map(12)
    st = map_state(m, byid, cleared_max=50, open_max=56)
    # order in which the sim cleared regions beyond level 44 (example)
    seq = sorted([i for i, s in st.items() if s == "cleared" and byid[i][1]["lvl"] > 44], key=lambda i: (byid[i][1]["lvl"], i))
    order = {i: n + 1 for n, i in enumerate(seq)}
    log = [("Day 9 · 07:10", "Cleared Cinder Ridge V", "win 71%"), ("Day 9 · 06:30", "Gear to Level 52", "18,400 Raw Ore"),
           ("Day 8 · 21:00", "Character Level 47", ""), ("Day 8 · 12:40", "Waited: Fortburg at 38%", "push tomorrow"),
           ("Day 8 · 08:15", "Cleared Fortburg", "win 66%"), ("Day 7 · 19:30", "Relic: Blight Casket to 5★", "")]
    loghtml = "".join(f'<div style="display:grid;grid-template-columns:96px minmax(0,1fr);gap:2px 8px;padding:7px 0;border-top:1px solid {LINE};font-size:13px"><span style="color:{DIM};font-size:12px">{t}</span><span>{a}{f" <span style=color:{DIM}>· {b}</span>" if b else ""}</span></div>' for t, a, b in log)
    tiles = "".join(f'<div style="flex:1 1 120px;min-width:0;padding:10px 12px;border:1px solid {LINE};border-radius:12px;background:{PANEL}"><div style="font-size:11px;color:{DIM}">{a}</div><div style="font:700 18px Inter">{b}</div><div style="font-size:11px;color:{"#6cbd93" if c.startswith("+") else DIM}">{c}</div></div>' for a, b, c in [("Day", "9 of 30", ""), ("Character Level", "47", "+2"), ("Power", "104,800", "+6,400"), ("Stamina", "86 / 300", "+5 an hour"), ("Raw Ore", "2,150", "−16,450"), ("Rolla", "198,600", "−213,700")])
    controls = f'''<div style="display:flex;flex-wrap:wrap;align-items:center;gap:10px;padding:12px 14px;background:{PANEL};border:1px solid {LINE};border-radius:14px">
<button type="button" aria-label="Back one day" style="width:40px;height:40px;border:1px solid {LINE};border-radius:10px;background:{PANEL2};color:{INK};font-size:16px">⏮</button>
<button type="button" aria-label="Pause" style="width:48px;height:48px;border:0;border-radius:50%;background:{GOLD};color:#14161c;font-size:18px">❚❚</button>
<button type="button" aria-label="Forward one day" style="width:40px;height:40px;border:1px solid {LINE};border-radius:10px;background:{PANEL2};color:{INK};font-size:16px">⏭</button>
<div style="flex:1 1 300px;min-width:0;position:relative;height:8px;border-radius:4px;background:{PANEL2}"><div style="width:30%;height:100%;border-radius:4px;background:{GOLD}"></div><div style="position:absolute;left:30%;top:50%;transform:translate(-50%,-50%);width:18px;height:18px;border-radius:50%;background:{INK};border:3px solid {GOLD}"></div><div style="position:absolute;left:20%;top:-6px;width:2px;height:20px;background:#72a8e0" title="You today"></div></div>
<span style="font-size:13px;color:{DIM}">Speed</span>{"".join(chip(s, s == "1 day/s") for s in ["1 day/s", "1 week/s"])}
<label style="display:flex;align-items:center;gap:6px;font-size:13px;color:{DIM}">Plan {select("Balanced", 130)}</label></div>'''
    body = f'''{nav("Simulator")}
<main style="max-width:1240px;margin:0 auto;padding:22px 24px 40px;display:flex;flex-direction:column;gap:14px">
<div style="display:flex;flex-wrap:wrap;align-items:flex-end;gap:8px 16px"><h1 style="margin:0;font:700 30px Cinzel,serif">Simulator</h1>
<span style="color:{DIM}">Your character plays itself from today with the chosen plan. Watch only.</span></div>
{controls}
<div style="display:flex;gap:10px;flex-wrap:wrap">{tiles}</div>
<div style="display:flex;flex-wrap:wrap;gap:16px;align-items:flex-start">
<section style="flex:1 1 640px;min-width:0;background:#0c151d;border:1px solid {LINE};border-radius:16px;overflow:hidden">{map_svg(12, st, order=order)}</section>
<aside style="flex:0 0 360px;min-width:0;display:flex;flex-direction:column;gap:12px">
{panel("What happened", loghtml)}
{panel("Compared with you", f'<p style="margin:0;font-size:13px">The blue mark on the timeline is you today (day 6). By day 6 the plan had cleared <b>2 more regions</b> than you have.</p>')}
</aside></div>
{legend()}
<p style="margin:0;font-size:12px;color:{DIM}">Gold numbers: the order the plan cleared regions in. Same map and same win chances as the Map page. All numbers are examples.</p>
</main>'''
    return page("Simulator", body, 1280, 1120)


# ---------------------------------------------------------------- Stamina pop-up on a phone
def daily():
    body = f'''{nav("Relics", True)}
<main style="padding:16px;display:flex;flex-direction:column;gap:12px;opacity:.35">
<h1 style="margin:0;font:700 24px Cinzel,serif">Relic tier list</h1>
<div style="height:120px;border-radius:14px;background:{PANEL}"></div><div style="height:300px;border-radius:14px;background:{PANEL}"></div></main>
{popover(True)}{fab(True)}'''
    return page("Stamina pop-up (phone)", body, 390, 844, fluid=False)


# ---------------------------------------------------------------- Inventory
INV = [  # tab, name, quality colour, count, used for
    ("Currency", "Rolla", "#9a958b", "412,300", "gear and relic levels"),
    ("Currency", "Dawnium", "#72a8e0", "1,840", "shop, tools"),
    ("Currency", "Luminium", "#a66ee0", "260", ""),
    ("Material", "Raw Ore", "#9a958b", "18,600", "gear levels"),
    ("Material", "Battle Essence", "#9a958b", "52,400", "skill slots"),
    ("Material", "Chrono Sand", "#9a958b", "3,950", "relic levels"),
    ("Material", "Rare Chrono Sand", "#4a90e2", "120", "relic levels"),
    ("Material", "Depleted Core", "#9a958b", "3", "Elite II needs 5"),
    ("Material", "Copper Rose", "#9a958b", "30", "Elite II"),
    ("Material", "Stellatie", "#a66ee0", "14", ""),
    ("Item", "Iron Hammer", "#9a958b", "25", "Realm: Ironvein Pit"),
    ("Item", "Gold Pickaxe", "#9a958b", "8", "Realm"),
    ("Item", "Sand Shovel", "#9a958b", "12", "Realm"),
    ("Item", "Temporal Crystal", "#e8862e", "6", ""),
]


def inv_tile(tab, n, q, c, use):
    letters = "".join(w[0] for w in n.split()[:2])
    note = f'<span style="font-size:11px;color:{DIM};min-height:15px">{use}</span>'
    return f'''<div style="display:flex;flex-direction:column;align-items:center;gap:5px;padding:10px 8px;border:1px solid {LINE};border-radius:12px;background:{PANEL2};text-align:center">
<span aria-hidden="true" style="width:46px;height:46px;border-radius:10px;border:2px solid {q};background:{q}22;display:flex;align-items:center;justify-content:center;font:700 16px Cinzel">{letters}</span>
<span style="font:600 12px/1.2 Inter;min-height:29px;display:flex;align-items:center">{n}</span>{field(c, 104)}{note}</div>'''


def inventory():
    tabs = "".join(f'<button type="button" style="padding:10px 16px;background:none;border:0;border-bottom:3px solid {GOLD if i == 0 else "transparent"};margin-bottom:-2px;color:{INK if i == 0 else DIM};font:700 15px Inter;cursor:pointer">{t}</button>' for i, t in enumerate(["All", "Currency", "Material", "Item"]))
    tiles = "".join(inv_tile(*x) for x in INV)
    body = f'''{nav("Inventory")}
<main style="max-width:1240px;margin:0 auto;padding:22px 24px 90px;display:flex;flex-direction:column;gap:14px">
<div><h1 style="margin:0;font:700 30px Cinzel,serif">Inventory</h1><p style="margin:4px 0 0;color:{DIM}">Type in what your Inventory holds. The Stamina plan, gear and relic costs and the Map use these counts.</p></div>
<div style="display:flex;flex-wrap:wrap;align-items:center;gap:10px"><div style="display:flex;border-bottom:2px solid {LINE};flex:1 1 400px">{tabs}</div>
<input type="search" placeholder="Find an item" style="flex:0 1 260px;padding:9px 12px;border:1px solid #4a5370;border-radius:10px;background:#0f1219;color:{INK};font:14px Inter">
{chip("Only items the planner uses", True)}</div>
<section aria-label="Items" style="display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:10px">{tiles}</section>
<p style="margin:0;font-size:12px;color:{DIM}">Last updated today 14:20. Counts you leave empty count as zero. Reading them from a screenshot comes later.</p>
</main>
{fab()}'''
    return page("Inventory", body, 1280, 760)


files = {"Inventory.dc.html": inventory(), "Main.dc.html": character(), "Relics.dc.html": relics(), "RelicsPhone.dc.html": relics(True), "Map.dc.html": mapboard(), "Daily.dc.html": daily(), "Sim.dc.html": simboard()}
for n, t in files.items():
    open(os.path.join(OUT, n), "w", encoding="utf-8").write(t)
canvas = {"v": 3, "createdOnFiles": {"v": 1, "at": datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")}, "title": "SxS planner pages",
  "launch": {"view": "canvas"}, "pages": [],
  "boards": {"Main.dc.html": {"x": 0, "y": 0, "w": 1280, "h": CHAR_H, "title": "Character", "expand": "fill"},
             "Relics.dc.html": {"x": 1360, "y": 0, "w": 1280, "h": 1350, "title": "Relic tier list", "expand": "fill"},
             "RelicsPhone.dc.html": {"x": 2720, "y": 0, "w": 390, "h": 2400, "title": "Relic tier list, phone"},
             "Map.dc.html": {"x": 0, "y": 1820, "w": 1280, "h": 1120, "title": "Map", "expand": "fill"},
             "Daily.dc.html": {"x": 1360, "y": 1820, "w": 390, "h": 844, "title": "Stamina pop-up, phone"},
             "Inventory.dc.html": {"x": 1830, "y": 1820, "w": 1280, "h": 760, "title": "Inventory", "expand": "fill"},
             "Sim.dc.html": {"x": 0, "y": 3080, "w": 1280, "h": 1120, "title": "Simulator", "expand": "fill"}},
  "order": ["Main.dc.html", "Relics.dc.html", "RelicsPhone.dc.html", "Map.dc.html", "Daily.dc.html", "Inventory.dc.html", "Sim.dc.html"],
  "notes": {"title": {"x": 0, "y": -300, "text": "SxS Planner: page designs (round 4)", "kind": "title1", "maxW": 3110},
            "words": {"x": 3190, "y": 0, "w": 380, "text": "Words follow the game's English text: Character, Attributes, Character Level, Rank (Apprentice, Elite, Expert, Champion, Master, Paragon, Saint, Ethereal, Ascendant, each I to III), Power, Relic, Relic Set, Star Level, Companion, Class, Affinity, Stamina, Rcmd Power, Weapon / Off-Hand / Helmet / Armor / Boots, Primary Stat, Secondary Stats, ATK / DEF / HP / SPD, Crit Rate, Crit DMG, Effect Hit Rate, Effect RES, Elemental Mastery.", "fill": "blue"},
            "changes": {"x": 3190, "y": 560, "w": 380, "text": "Round 2: boxes you can type in look like inputs; gear shows Primary and Secondary Stats; relics are 4 slots per element; companions show their class; the Daily tab became a Stamina pop-up (bottom right, +5 an hour); Gallery and the T/M/A marks are gone; Map is now a region list with entry needs and boss win chances. All numbers are examples.", "fill": "orange"},
            "open": {"x": 3190, "y": 1060, "w": 380, "text": "Round 3: gear stat names are drop-downs; the Stamina pop-up shows the calculated plan, which needs your Inventory, so Inventory got its own page. Waiting on: the pets screen. No item icons in the extracted art yet, so items show letters, and the Stamina bolt is drawn.", "fill": "gray"}},
  "designSystems": []}
open(os.path.join(OUT, "canvas.json"), "w", encoding="utf-8").write(json.dumps(canvas, indent=1))
print({n: len(t) for n, t in files.items()})
