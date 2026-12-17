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
 r61705="39c77eb4ef05836b944e3ae40b16183b", r61805="fdedead5ca7c003dfb58640fb1580bbc", r62013="3d9f11209fb9e1de22622c7c72eb1003",
 i1="e7234342aa696cbf7f73d9c9dc7d16ca", i2="237bd3af4bccdfaabe3328148e4afd42", i15="f2b75af23922a9106c59f7a5a41d7fec", i41300="223d6b075c1766287cc59f3050cf86fe", i42200="ccbbf576d16e9dd729543f85b58db513", i41400="9de9660e56eb9ee124b00d1443992187", i41401="e9c534d14da5aecb6b4aef9a6e859edc", i43027="836a641605d17ff0099bc6bab6f16c31", i40501="c8170830d0c697e6387a5cf5b3646ebd", i110="f393e02ee9fc9cf374bf7297334abbac", i100="b6a2a8e30ccc79f2971588aaaa9fbd17", i101="6631e5a0bd22347bb79dfce12afaf7d0", i103="d02da50d96d275b20a799e27ff279895", i120="c03781254c957d02d1fb10da8cd6f68e")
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
<nav aria-label="Pages" style="display:flex;justify-content:space-between;padding:0 4px;font-size:13px">{"".join(tab(i, "10px 6px") for i in items)}</nav></header>'''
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
    plan = [("Minion Monster", "11 times", 55, "Battle Essence for skill slots, Depleted Core 3 of 5 for Elite II"),
            ("Steel Ore", "22 times", 110, "Raw Ore: gear to Level 52 needs 41,200, you have 18,600"),
            ("Gold Ore", "5 times", 25, "Rolla for the gear levels above"),
            ("Ironvein Pit (Material Realm)", "25 Iron Hammers", 0, "free tools, no Stamina")]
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
    ("Main", "g_Wand", "Tidal Staff", "Staff", "Legendary", 38, 49, "7.02K", ("ATK", "1,240"), ("Crit Rate", "2.1%"), [("SPD", "86"), ("HP", "4.0%"), ("Crit DMG", "4.4%")], None),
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
    attrs = panel("Stats", f'<div style="display:flex;flex-wrap:wrap;column-gap:28px">{statcols}</div><p style="margin:10px 0 0;font-size:12px;color:{DIM}">Copy these from the Stats screen in the game.</p>')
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
<div style="flex:1 1 300px;min-width:0">{panel("Fantomon", f'<div style="display:flex;flex-direction:column;gap:8px">{pets}</div>')}</div>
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
    tabs = "".join(f'<button type="button" style="padding:10px {14 if phone else 18}px;background:none;border:0;border-bottom:3px solid {GOLD if i == 0 else "transparent"};margin-bottom:-2px;color:{INK if i == 0 else DIM};font:700 {15 if phone else 16}px Inter;cursor:pointer">{t}</button>' for i, t in enumerate(["Relics", "Set"]))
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
    return page("Relic tier list" + (" (phone)" if phone else ""), body, 390 if phone else 1280, 2400 if phone else 1660, fluid=not phone)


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
        r["cy"] = m["h"] - 1 - r["cy"]  # the region grid counts y from the south; draw north up like the game
    w = m["w"]
    m["grid"] = [v for y in range(m["h"] - 1, -1, -1) for v in m["grid"][y * w:(y + 1) * w]]
    return m, byid


TERRDIR = "C:/Github/SXS/data/entities/terrain"


def terrain_paths(n, m):
    """The game's minimap tiles under the regions, as one SVG path per colour, split into land and water."""
    t = json.load(open(f"{TERRDIR}/{MAPS.index(n) if isinstance(n, str) else n}.json", encoding="utf-8"))
    mr, gr, leg = t["minimap_rows"], t["ground_rows"], t["minimap_legend"]
    w, h, g = m["w"], m["h"], m["grid"]
    inside = [(x, y) for y in range(len(mr)) for x, c in enumerate(mr[y]) if c != " "]
    mine = [(x, y) for y in range(h) for x in range(w) if g[y * w + x]]
    dx, dy = min(p[0] for p in inside) - min(p[0] for p in mine), min(p[1] for p in inside) - min(p[1] for p in mine)
    assert all(mr[y + dy][x + dx] != " " for x, y in mine), "terrain does not line up with the region grid"
    kinds = {v["kind"]: v["color"] for v in leg.values()}
    floor, wall = kinds[f"{t['map']}_none" if f"{t['map']}_none" in kinds else "none"], kinds.get("block", "#735944")

    def cell(x, y):
        if not g[y * w + x]:
            return None
        c = mr[y + dy][x + dx]
        if c == "?":  # region cell with no minimap tile: take floor or wall from the walk grid
            f = gr[y + dy][x + dx] in ".,"
            return (floor if f else wall), "floor" if f else "wall"
        return leg[c]["color"], leg[c]["walk"]

    out, paths = {}, set()
    for y in range(h):
        x = 0
        while x < w:
            k, x0 = cell(x, y), x
            while x < w and cell(x, y) == k:
                x += 1
            if k:
                if k[1] == "floor":
                    paths.update((xx, y) for xx in range(x0, x))
                out.setdefault(k, []).append(f"M{x0} {y}h{x - x0}v1h{x0 - x}z")
    return {k: "".join(v) for k, v in out.items()}, paths


REQ = json.load(open("C:/Github/SXS/data/entities/region_requirements.json", encoding="utf-8"))["regions"]
POWER = 98400   # example Power of the player
LEVEL = 45      # example Character Level
CLEARED, OPEN, HIDDEN = "#62c77e", "#2c5a40", "#2a2e39"
TINT = [("cleared", CLEARED, .5, .3), ("open", OPEN, .65, .3), ("hidden", HIDDEN, .55, .12)]  # state, colour, on walls, on paths


def map_state(m, byid, cleared_max=46):
    """Example progress: reachable regions up to cleared_max are cleared, their neighbours are visible but not cleared."""
    st, todo = {}, [0]
    while todo:
        i = todo.pop()
        if i in st:
            continue
        if byid[i][1]["lvl"] <= cleared_max:
            st[i] = "cleared"
            todo += byid[i][1]["adj"]
    for i, (k, r) in byid.items():
        if i not in st:
            st[i] = "open" if any(st.get(a) == "cleared" for a in r["adj"]) else "hidden"
    return st


def rinfo(n, i):
    q = REQ.get(f"{n}:{i}", {})
    cr = q.get("recommended_cr")
    block = ""
    if q.get("limit_level", 0) > LEVEL:
        block = f"Needs Lv {q['limit_level']}"
    elif q.get("open_requirement", "").startswith("story"):
        block = "Needs story"
    g = q.get("gates", "")
    if "Gateway Key" in g:
        block = block or "Needs Gateway Key"
    elif "Golden Beetle" in g:
        block = block or "Needs Golden Beetle"
    return cr, block


UICOL = json.load(open("C:/Github/SXS/data/ui_colors.json", encoding="utf-8"))
PLV = [UICOL["combat_rating"]["themes"]["StageDemonBattlefield"][str(k)] for k in range(5)]  # game's 5 levels
WALL, PATH, WATER, LAVA = "#735944", "#947e62", "#46647b", "#fd9236"  # map 12 minimap tiles


def power_level(n, i):
    tiers = REQ.get(f"{n}:{i}", {}).get("cr_tiers") or []
    k = 0
    while k < len(tiers) and POWER >= tiers[k]:
        k += 1
    return len(tiers) - k


def win_of(cr):
    if not cr:
        return 100
    ratio = POWER / cr
    return 100 if ratio >= .97 else max(3, round(100 * (ratio - .6) / .37))


def kfmt(v):
    return f"{v / 1000:.1f}K".replace(".0K", "K") if v < 100000 else f"{v / 1000:.0f}K"


NUDGE = {"Skyward Watchtower": (-.9, 0), "Vale Settlement": (1.2, 2.6), "Sand Vale": (0, 1.5)}  # keeps small neighbours' labels apart


def map_svg(n, st, sel=None, order=None, width="100%"):
    m, byid = load_map(n)
    w, h, g = m["w"], m["h"], m["grid"]
    key2id = {v[0]: i for i, v in byid.items()}
    cell = lambda x, y: g[y * w + x] if 0 <= x < w and 0 <= y < h else 0
    segs = []
    for y in range(h + 1):
        x = 0
        while x < w:
            if cell(x, y - 1) != cell(x, y):
                x0 = x
                while x < w and cell(x, y - 1) != cell(x, y):
                    x += 1
                segs.append(f"M{x0} {y}h{x - x0}")
            else:
                x += 1
    for x in range(w + 1):
        y = 0
        while y < h:
            if cell(x - 1, y) != cell(x, y):
                y0 = y
                while y < h and cell(x - 1, y) != cell(x, y):
                    y += 1
                segs.append(f"M{x} {y0}v{y - y0}")
            else:
                y += 1
    col = {k: (c, a, b) for k, c, a, b in TINT}
    terr, paths = terrain_paths(n, m)
    land = "".join(f'<path d="{d}" fill="{c}"/>' for (c, walk), d in terr.items() if walk != "water")
    water = "".join(f'<path d="{d}" fill="{c}"/>' for (c, walk), d in terr.items() if walk == "water")
    tints = {}
    for y in range(h):
        x = 0
        while x < w:
            k, f, x0 = g[y * w + x], (x, y) in paths, x
            while x < w and g[y * w + x] == k and ((x, y) in paths) == f:
                x += 1
            if k:
                tints.setdefault((key2id[k], f), []).append(f"M{x0} {y}h{x - x0}v1h{x0 - x}z")
    fills = land + "".join(f'<path d="{"".join(d)}" fill="{col[st[i]][0]}" fill-opacity="{col[st[i]][2 if f else 1]}"><title>{byid[i][1]["nm"]}</title></path>' for (i, f), d in tints.items()) + water
    # connections between regions (from the game's region adjacency)
    links, seen = [], set()
    for i, (k, r) in byid.items():
        for a in r["adj"]:
            if a not in byid or (a, i) in seen:
                continue
            seen.add((i, a))
            b = byid[a][1]
            lit = st[i] != "hidden" and st[a] != "hidden"
            links.append(f'<line x1="{r["cx"]:.1f}" y1="{r["cy"]:.1f}" x2="{b["cx"]:.1f}" y2="{b["cy"]:.1f}" stroke="{"#fff3c4" if lit else "#ffffff"}" stroke-opacity="{.75 if lit else .22}" stroke-width="{.55 if lit else .35}" stroke-dasharray="{"" if lit else "1.2 1"}"/>')
    labels = []
    for i, (k, r) in byid.items():
        x, y = r["cx"], r["cy"]
        cr, block = rinfo(n, i)
        f = max(1.3, min(2.4, (r["cells"] ** .5) / 11))
        lines = [(r["nm"], f, 700, "#ffffff")]
        if cr:
            lines.append((kfmt(cr), f * .85, 800, PLV[power_level(n, i)]))
        if st[i] != "cleared" and block:
            lines.append((block, f * .8, 700, "#ff9a86"))
        elif st[i] == "open":
            wv = win_of(cr)
            if wv < 100:
                lines.append((f"{wv}% to win", f * .8, 800, "#ffcf6a"))
        dx, dy = NUDGE.get(r["nm"], (0, 0)) if n == 12 else (0, 0)
        x, y = x + dx, y + dy
        t = ""
        yy = y - (len(lines) - 1) * f * .55 + f * .35
        top = yy - f
        for txt, fs, fw, c in lines:
            t += f'<text x="{x:.1f}" y="{yy:.1f}" text-anchor="middle" font-size="{fs:.2f}" font-weight="{fw}" fill="{c}" paint-order="stroke" stroke="#0c151d" stroke-width="{fs * .32:.2f}">{txt}</text>'
            yy += fs * 1.1
        if order and i in order:
            t += f'<g><circle cx="{x:.1f}" cy="{top - 1.8:.1f}" r="1.8" fill="{GOLD}"/><text x="{x:.1f}" y="{top - 1:.1f}" text-anchor="middle" font-size="2.3" font-weight="800" fill="#14161c">{order[i]}</text></g>'
        labels.append(t)
    ring = ""
    if sel is not None:
        kk = byid[sel][0]
        seg = [f"M{x} {y}h1" for y in range(h + 1) for x in range(w) if (cell(x, y - 1) == kk) != (cell(x, y) == kk)]
        seg += [f"M{x} {y}v1" for x in range(w + 1) for y in range(h) if (cell(x - 1, y) == kk) != (cell(x, y) == kk)]
        ring = f'<path d="{"".join(seg)}" fill="none" stroke="#ffffff" stroke-width=".9" stroke-linecap="square"/>'
    r0 = byid[0][1]
    entry = f'<g><text x="{r0["cx"]:.1f}" y="{r0["cy"] - 6:.1f}" text-anchor="middle" font-size="2.4" font-weight="800" fill="{GOLD}" paint-order="stroke" stroke="#0c151d" stroke-width=".8">▼ from Verdantglade</text></g>'
    return f'''<svg viewBox="-2 -2 {w + 4} {h + 4}" width="{width}" role="img" aria-label="Map of the regions" style="display:block;font-family:Inter,sans-serif">
<rect x="-2" y="-2" width="{w + 4}" height="{h + 4}" fill="#0c151d"/>
{fills}
<path d="{"".join(segs)}" fill="none" stroke="#0c151d" stroke-width=".5"/>
{"".join(links)}{ring}{"".join(labels)}{entry}
</svg>'''


def map_tabs(active):
    return "".join(f'<button type="button" style="flex:none;display:flex;flex-direction:column;align-items:flex-start;gap:2px;padding:8px 12px;border:1px solid {GOLD if n == active else LINE};border-radius:10px;background:{PANEL2 if n == active else "transparent"};color:{INK if n in MAPPROG else DIM};font:600 13px Inter;cursor:pointer">{n}<span style="font-size:11px;font-weight:500;color:{("#6cbd93" if MAPPROG.get(n) == 100 else GOLD) if n in MAPPROG else DIM}">{(str(MAPPROG[n]) + "% explored") if n in MAPPROG else "not reached"}</span></button>' for n in MAPS)


def legend():
    item = lambda c, t: f'<span style="display:flex;align-items:center;gap:6px"><span style="width:14px;height:14px;border-radius:4px;background:{c}"></span>{t}</span>'
    tint = lambda i: f"color-mix(in srgb,{TINT[i][1]} {TINT[i][2] * 100:.0f}%,{WALL})"
    return f'''<div style="display:flex;flex-wrap:wrap;gap:6px 18px;font-size:12px;color:{DIM}">{item(tint(0), "Cleared")}{item(tint(1), "Reachable, not cleared")}{item(tint(2), "Not reached yet")}
{item(PATH, "Path")}{item(WALL, "Wall")}{item(WATER, "Water")}{item(LAVA, "Lava")}
<span>Rcmd Power, coloured by how you compare:</span>{"".join(f'<span style="color:{c};font-weight:800">{t}</span>' for c, t in zip(PLV, ["above all 4 steps", "3 of 4", "2 of 4", "1 of 4", "below all"]))}<span style="color:#ff9a86">Needs …: what blocks it</span><span style="color:#ffcf6a">% to win: only shown when you would not clear it for sure</span><span>Lines: which regions connect</span></div>'''


def region_panel(n, i, byid, st):
    r = byid[i][1]
    cr, block = rinfo(n, i)
    q = REQ.get(f"{n}:{i}", {})
    wv = win_of(cr)
    sup = r.get("sup", {})
    names = {"elite": "Elites", "boss": "Bosses", "camp": "Monster camps", "public_mob": "Roaming monsters", "tap_small_gold": "Gold Mining", "tap_small_iron": "Iron Mining", "tap_small_sand": "Sand Mining", "chest_S": "Chests", "chest_M": "Chests", "minion": "Monster groups"}
    whats = "".join(f'<span style="padding:4px 9px;border-radius:999px;background:{PANEL2};font-size:12px">{names[k]} <b>{v[0]}</b></span>' for k, v in sup.items() if k in names)
    verdict = (f'<b style="color:#6cbd93">You clear this</b> with your current setup.' if wv == 100 else f'<b style="color:#ffcf6a">{wv}% to win</b> with your current setup. <a href="#">What raises it →</a>')
    neigh = ", ".join(byid[a][1]["nm"] for a in r["adj"] if a in byid)
    return f'''<div style="display:flex;flex-wrap:wrap;gap:16px">
<section style="flex:2 1 460px;min-width:0;background:{PANEL};border:1px solid {LINE};border-radius:14px;padding:16px 18px">
<div style="display:flex;align-items:baseline;gap:10px"><h2 style="margin:0;font:700 20px Cinzel,serif">{r["nm"]}</h2><span style="font-size:12px;color:{DIM}">{r["tag"]} region</span></div>
<div style="display:flex;flex-wrap:wrap;gap:4px 18px;margin:6px 0 10px;font-size:13px;color:{DIM}"><span>Level <b style="color:{INK}">{r["lvl"]}</b></span><span>Rcmd Power <b style="color:{INK}">{cr:,}</b></span><span>Your Power <b style="color:{INK}">{POWER:,}</b></span><span>Progress <b style="color:{INK}">0 / {q.get("progress_total", 0)}</b></span></div>
<p style="margin:0 0 10px;font-size:14px">{verdict}</p>
<div style="display:flex;flex-wrap:wrap;gap:6px">{whats}</div>
<p style="margin:10px 0 0;font-size:12px;color:{DIM}">Connects to: {neigh}</p></section>
<section style="flex:1 1 300px;min-width:0;display:flex;flex-direction:column;gap:8px;background:{PANEL};border:1px solid {LINE};border-radius:14px;padding:16px 18px">
<b>To enter</b><div style="display:flex;justify-content:space-between;padding:6px 0;border-top:1px solid {LINE}"><span>Character Level {q.get("limit_level") or "-"}</span><b style="color:#6cbd93">✓ {LEVEL}</b></div>
<div style="display:flex;gap:8px;margin-top:auto"><a href="#" style="flex:1;text-align:center;padding:11px;border-radius:10px;background:{GOLD};color:#14161c;font-weight:700">Watch the fight</a><button type="button" style="flex:1;padding:11px;border:1px solid {LINE};border-radius:10px;background:{PANEL2};color:{INK};font:600 14px Inter">Mark as cleared</button></div></section>
</div>'''


YIELD = {  # Cinder Ridge V, from placed entities x reward rules x Elite I multiplier 3.35 (scratchpad map/reg_yield.py)
    "once": [("Rolla", "16,415"), ("Chrono Sand", "1,709"), ("Raw Ore", "1,005"), ("Battle Essence", "831"), ("Stone", "402"), ("Wood", "402"),
             ("Basic Treats", "34"), ("Dawnium", "15"), ("Rare Auroral Badge", "6"), ("Refined Ore", "5"), ("Deluxe Treats", "3"), ("Trinket", "3")],
    "drops": [("Detached Tail", "2.7"), ("Chalk Stone Shard", "1.2"), ("Mantis Scythe", "0.6"), ("Scaled Tail", "0.4"), ("Depleted Core", "0.3")],
    "chests": [("Treasure Chest (S)", "1,005 Rolla, 84 Raw Ore, 15 Dawnium, 5 Refined Ore"), ("Ore Chest", "3,350 Rolla, 419 Raw Ore")],
    "again": [("Minion Monster", 5, "503 Battle Essence", 5), ("Gold Ore", 1, "4,020 Rolla", 5), ("Sandstone", 2, "335 Chrono Sand", 5)],
}


RANKMULT = [("Apprentice", [1.6, 2.1, 2.65]), ("Elite", [3.35, 4.15, 4.95]), ("Expert", [5.75, 6.65, 7.7]), ("Champion", [10, 10.8, 11.8]),
            ("Master", [19, 19.5, 20]), ("Paragon", [40, 42.5, 45]), ("Saint", [70, 75, 80]), ("Ethereal", [100, 110, 120])]
SCALED = {"Rolla", "Chrono Sand", "Raw Ore", "Battle Essence", "Stone", "Wood", "Basic Treats", "Deluxe Treats"}
UL = "text-decoration:underline dotted;text-underline-offset:3px;cursor:help"


def rank_popup():
    rows = ""
    for name, ms in RANKMULT:
        for k, m in enumerate(ms):
            me = name == "Elite" and k == 0
            st = f"background:{GOLD}2a;color:{INK};font-weight:800" if me else ""
            rows += f'<tr style="{st}"><td style="padding:2px 6px">{name} {"I" * (k + 1) if k < 3 else ""}</td><td style="padding:2px 6px;text-align:right">×{m:g}</td><td style="padding:2px 6px;text-align:right">{1200 * m:,.0f}</td><td style="padding:2px 6px;text-align:right">{120 * m:,.0f}</td><td style="padding:2px 6px;text-align:right">{100 * m:,.0f}</td><td style="padding:2px 6px;text-align:right">{150 * m:,.0f}</td></tr>'
    head = "".join(f'<th style="padding:2px 6px;text-align:{"left" if i == 0 else "right"};font-weight:600;color:{DIM}">{t}</th>' for i, t in enumerate(["Rank", "", "Gold Ore", "Steel Ore", "Sandstone", "Minion Monster"]))
    return f'''<div role="tooltip" style="position:absolute;right:calc(100% + 10px);bottom:0;width:430px;padding:10px 12px;border-radius:12px;background:#11141bf8;border:1px solid {GOLD}88;box-shadow:0 10px 30px #000b;font-size:11px">
<b style="font-size:12px">Spawns by Rank</b><span style="color:{DIM}"> · Rolla, Raw Ore, Chrono Sand, Battle Essence per 5⚡</span>
<table style="width:100%;border-collapse:collapse;margin-top:6px;font-variant-numeric:tabular-nums"><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table>
<div style="margin-top:6px;color:{DIM}">Your Rank is highlighted. Loot amounts that are underlined scale the same way.</div></div>'''


def hover_card(n, i, byid, st):
    m, _ = load_map(n)
    r = byid[i][1]
    cr, block = rinfo(n, i)
    lv = power_level(n, i)
    sec = lambda t: f'<div style="font-size:10px;letter-spacing:.8px;text-transform:uppercase;color:{GOLD};margin:8px 0 3px">{t}</div>'
    once = "".join(f'<div style="display:flex;justify-content:space-between;gap:8px;padding:1px 0"><span style="color:{DIM}">{a}</span><b style="font-variant-numeric:tabular-nums;{UL if a in SCALED else ""}">{b}</b></div>' for a, b in YIELD["once"])
    drops = "".join(f'<div style="display:flex;justify-content:space-between;gap:8px;padding:1px 0"><span style="color:{DIM}">{a}</span><b>{b}</b></div>' for a, b in YIELD["drops"])
    chests = "".join(f'<div style="padding:2px 0"><b>{a}</b> <span style="color:{DIM}">{b}</span></div>' for a, b in YIELD["chests"])
    again = "".join(f'<div style="display:flex;justify-content:space-between;gap:8px;padding:1px 0"><span style="color:{DIM}">{a} ×{c}</span><b style="white-space:nowrap"><span style="{UL}">{b}</span> <span style="font-weight:500;color:{DIM}">per {d}⚡</span></b></div>' for a, c, b, d in YIELD["again"])
    w, h = m["w"] + 4, m["h"] + 4
    left = (r["cx"] + 2) / w * 100
    top = (r["cy"] + 2) / h * 100
    return f'''<div role="tooltip" style="position:absolute;left:442px;top:0;width:340px;padding:12px 14px;border-radius:12px;background:#11141bf5;border:1px solid {PLV[lv]};box-shadow:0 10px 30px #000b;font-size:12px;line-height:1.35">
<div style="display:flex;align-items:baseline;gap:8px"><b style="font:700 15px Cinzel,serif">{r["nm"]}</b><span style="margin-left:auto;color:{DIM}">Lv {r["lvl"]}</span></div>
<div style="font-weight:800;color:{PLV[lv]}">Rcmd Power {cr:,}</div>
{sec("Loot")}<div style="column-count:2;column-gap:14px">{once}</div>
{sec("Monster drops")}<div style="column-count:2;column-gap:14px">{drops}</div>
{sec("Chests")}{chests}
{sec("Gather")}<div style="display:flex;justify-content:space-between;gap:8px;padding:1px 0"><span style="color:{DIM}">Prickle Pear ×2</span><b>EXP + Prickle Pear 4 or Thorn Pear 2</b></div><div style="display:flex;justify-content:space-between;gap:8px;padding:1px 0"><span style="color:{DIM}">Chestnut ×1</span><b>EXP + Chestnut 2 or Ferrous Chestnut 1</b></div>
<div style="color:{DIM};font-size:11px">How much EXP is set by the server, not the game files. Fill it in once measured.</div>
{sec("Spawns")}{again}
<div style="margin-top:8px;padding-top:6px;border-top:1px solid {LINE};color:{DIM}">Underlined amounts are for your Rank (Elite I); hover one to see every Rank.</div>{rank_popup()}</div>'''


def mapboard():
    m, byid = load_map(12)
    st = map_state(m, byid)
    sel = 12
    body = f'''{nav("Map")}
<main style="max-width:1240px;margin:0 auto;padding:22px 24px 90px;display:flex;flex-direction:column;gap:14px">
<div style="display:flex;flex-wrap:wrap;align-items:flex-end;gap:8px 16px"><h1 style="margin:0;font:700 30px Cinzel,serif">Map</h1>
<span style="color:{DIM}">You are in <b style="color:{INK}">Cinder Ridge IV</b> · Character Level {LEVEL} · Power {POWER:,}</span>
<a href="#" style="margin-left:auto;font-size:13px">Set where you are</a></div>
<div style="display:flex;gap:8px;overflow-x:auto;padding-bottom:2px">{map_tabs("Cinder Ridge")}</div>
<section style="position:relative;background:#0c151d;border:1px solid {LINE};border-radius:16px;overflow:hidden">
{map_svg(12, st, sel=sel)}
<div style="position:absolute;right:12px;top:12px;display:flex;flex-direction:column;gap:6px">{"".join(f'<button type="button" aria-label="{t}" style="width:36px;height:36px;border:1px solid {LINE};border-radius:9px;background:{PANEL};color:{INK};font:700 18px Inter">{s}</button>' for s, t in (("+", "Zoom in"), ("−", "Zoom out")))}</div>
</section>
{legend()}
<div style="margin-top:8px;font-size:12px;color:{DIM}">The hover card, shown here so it does not cover the map (sample: the outlined region):</div>
<div style="position:relative;height:590px">{hover_card(12, sel, byid, st)}</div>
<p style="margin:0;font-size:12px;color:{DIM}">Region shapes, names, links, levels, Rcmd Power and blocks are the game's own. Which regions are cleared and the win chances are examples.</p>
</main>
{fab()}'''
    return page("Map", body, 1280, 2000)


def simboard():
    m, byid = load_map(12)
    st = map_state(m, byid, cleared_max=50)
    seq = sorted([i for i, s in st.items() if s == "cleared" and byid[i][1]["lvl"] > 46], key=lambda i: (byid[i][1]["lvl"], i))
    order = {i: n + 1 for n, i in enumerate(seq)}
    log = [("Day 9 · 07:10", "Cleared Cinder Ridge VI", ""), ("Day 9 · 06:30", "Gear to Level 52", "18,400 Raw Ore"),
           ("Day 8 · 21:00", "Character Level 47", ""), ("Day 8 · 12:40", "Waited: Cinder Ridge VII at 38%", "push tomorrow"),
           ("Day 8 · 08:15", "Cleared Cinder Ridge V", ""), ("Day 7 · 19:30", "Relic: Blight Casket to 5★", "")]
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
<section style="background:#0c151d;border:1px solid {LINE};border-radius:16px;overflow:hidden">{map_svg(12, st, order=order)}</section>
{legend()}
<div style="display:flex;flex-wrap:wrap;gap:16px">
<div style="flex:2 1 460px;min-width:0">{panel("What happened", loghtml)}</div>
<div style="flex:1 1 300px;min-width:0">{panel("Compared with you", f'<p style="margin:0;font-size:13px">The blue mark on the timeline is you today (day 6). By day 6 the plan had cleared <b>2 more regions</b> than you have.</p>')}</div>
</div>
<p style="margin:0;font-size:12px;color:{DIM}">Gold numbers: the order the plan cleared regions in. Same map as the Map page. All numbers are examples.</p>
</main>'''
    return page("Simulator", body, 1280, 1720)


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
    ("Item", "Iron Hammer", "#9a958b", "25", "Ironvein Pit (Material Realm)"),
    ("Item", "Gold Pickaxe", "#9a958b", "8", "Realm"),
    ("Item", "Sand Shovel", "#9a958b", "12", "Realm"),
    ("Item", "Temporal Crystal", "#e8862e", "6", ""),
]


ITEMID = {'Rolla': 1, 'Dawnium': 2, 'Luminium': 15, 'Raw Ore': 41300, 'Battle Essence': 42200, 'Chrono Sand': 41400, 'Rare Chrono Sand': 41401, 'Depleted Core': 43027, 'Copper Rose': 40501, 'Stellatie': 110, 'Iron Hammer': 100, 'Gold Pickaxe': 101, 'Sand Shovel': 103, 'Temporal Crystal': 120}


def inv_tile(tab, n, q, c, use):
    note = f'<span style="font-size:11px;color:{DIM};min-height:15px">{use}</span>'
    return f'''<div style="display:flex;flex-direction:column;align-items:center;gap:5px;padding:10px 8px;border:1px solid {LINE};border-radius:12px;background:{PANEL2};text-align:center">
<span aria-hidden="true" style="width:46px;height:46px;border-radius:10px;border:2px solid {q};background:{q}22;display:flex;align-items:center;justify-content:center;"><img src="{u("i" + str(ITEMID[n]))}" alt="" style="width:40px;height:40px;object-fit:contain"></span>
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
             "Relics.dc.html": {"x": 1360, "y": 0, "w": 1280, "h": 1660, "title": "Relic tier list", "expand": "fill"},
             "RelicsPhone.dc.html": {"x": 2720, "y": 0, "w": 390, "h": 2400, "title": "Relic tier list, phone"},
             "Map.dc.html": {"x": 0, "y": 1820, "w": 1280, "h": 2000, "title": "Map", "expand": "fill"},
             "Daily.dc.html": {"x": 1360, "y": 1820, "w": 390, "h": 844, "title": "Stamina pop-up, phone"},
             "Inventory.dc.html": {"x": 1830, "y": 1820, "w": 1280, "h": 760, "title": "Inventory", "expand": "fill"},
             "Sim.dc.html": {"x": 0, "y": 3940, "w": 1280, "h": 1720, "title": "Simulator", "expand": "fill"}},
  "order": ["Main.dc.html", "Relics.dc.html", "RelicsPhone.dc.html", "Map.dc.html", "Daily.dc.html", "Inventory.dc.html", "Sim.dc.html"],
  "notes": {"title": {"x": 0, "y": -300, "text": "SxS Planner: page designs (round 5)", "kind": "title1", "maxW": 3110},
            "words": {"x": 3190, "y": 0, "w": 380, "text": "Words follow the game's English text: Character, Stats, Character Level, Rank (Apprentice, Elite, Expert, Champion, Master, Paragon, Saint, Ethereal, Ascendant, each I to III), Power, Relic, Relic Set, Star Level, Companion, Class, Affinity, Stamina, Rcmd Power, Weapon / Off-Hand / Helmet / Armor / Boots, Primary Stat, Secondary Stats, ATK / DEF / HP / SPD, Crit Rate, Crit DMG, Effect Hit Rate, Effect RES, Elemental Mastery.", "fill": "blue"},
            "changes": {"x": 3190, "y": 560, "w": 380, "text": "Round 2: boxes you can type in look like inputs; gear shows Primary and Secondary Stats; relics are 4 slots per element; companions show their class; the Daily tab became a Stamina pop-up (bottom right, +5 an hour); Gallery and the T/M/A marks are gone; Map is now a region list with entry needs and boss win chances. All numbers are examples.", "fill": "orange"},
            "open": {"x": 3190, "y": 1060, "w": 380, "text": "Round 3: gear stat names are drop-downs; the Stamina pop-up shows the calculated plan, which needs your Inventory, so Inventory got its own page. Waiting on: the pets screen. Items now show their game icons; the Stamina bolt is still drawn. Maps show the minimap terrain, north up.", "fill": "gray"}},
  "designSystems": []}
open(os.path.join(OUT, "canvas.json"), "w", encoding="utf-8").write(json.dumps(canvas, indent=1))
print({n: len(t) for n, t in files.items()})
