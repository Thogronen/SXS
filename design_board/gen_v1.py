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
<div style="{root}box-sizing:border-box;background:{BG};color:{INK};font-family:Inter,system-ui,sans-serif;font-size:14px;line-height:1.45">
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
    c = {"T": "#6cbd93", "M": "#72a8e0", "A": "#e8b04a"}[s]
    t = {"T": "from the game's tables", "M": "measured or entered by you", "A": "assumed or modelled"}[s]
    return f'<abbr title="{t}" style="display:inline-block;min-width:16px;padding:0 3px;border:1px solid {c};border-radius:4px;color:{c};font:700 10px/14px Inter,sans-serif;text-align:center;text-decoration:none;vertical-align:2px">{s}</abbr>'


def emblem(name, size=22):
    col = dict(CLS + [("Mage", "#658BFA"), ("Warrior", "#FD6463")])[name]
    return f'<span style="display:inline-flex;align-items:center;justify-content:center;width:{size}px;height:{size}px;border-radius:{max(5, size // 5)}px;background:{col};flex:none"><img src="{u("cls_" + name)}" alt="{name}" style="width:{int(size * .8)}px;height:{int(size * .8)}px"></span>'


def elic(e, size=18):
    return f'<span style="display:inline-flex;width:{size + 4}px;height:{size + 4}px;align-items:center;justify-content:center;border-radius:50%;background:#2a2f3d;flex:none"><img src="{u(e)}" alt="{e}" style="width:{size}px;height:{size}px"></span>'


def nav(active, phone=False):
    items = ["Character", "Relics", "Map", "Daily", "Resources", "Simulator", "Gallery"]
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
<a href="#" style="margin-left:auto;display:flex;align-items:center;gap:8px;padding:6px 12px 6px 6px;border:1px solid {LINE};border-radius:999px;color:{INK}">{emblem("Sorcerer", 26)}<span>Lv 45 · Bronze I</span></a>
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
def stat_row(label, val, s="M"):
    return f'<div style="display:flex;justify-content:space-between;align-items:center;padding:7px 0;border-top:1px solid {LINE}"><span style="color:{DIM}">{label}</span><span style="font-weight:600;font-variant-numeric:tabular-nums">{val} {sure(s)}</span></div>'


def character():
    stats = [("ATK", "6,660"), ("DEF", "4,920"), ("HP", "32,800"), ("SPD", "3,690"), ("Crit Rate", "5.3%"), ("Crit DMG", "54.8%"),
             ("Crit RES", "5.3%"), ("Block", "4.2%"), ("DMG Boost", "2.0%"), ("Healing Boost", "23.4%")]
    half = len(stats) // 2
    statcols = "".join(f'<div style="flex:1 1 200px;min-width:0">{"".join(stat_row(a, b) for a, b in part)}</div>' for part in (stats[:half], stats[half:]))
    gear = [("Weapon", "g_Wand", "Tidal Staff", 38), ("Helmet", "g_Helmet", "Mist Mask", 36), ("Armor", "g_Clothes", "Hadal Armor", 36),
            ("Boots", "g_Boot", "Ocean Greaves", 35), ("Off-hand", "g_Book", "Petra Spellbook", 34), ("Orb", "g_Ball", "Spiritual Rock", 34)]
    gearhtml = "".join(f'''<a href="#" style="display:flex;flex-direction:column;align-items:center;gap:3px;width:104px;padding:10px 6px;border:2px solid {Q["Orange"]};border-radius:12px;background:{Q["Orange"]}1a;color:{INK}">
<span style="font-size:11px;color:{DIM}">{slot}</span><img src="{u(k)}" alt="" style="width:56px;height:56px;object-fit:contain"><span style="font:600 11px/1.2 Inter;text-align:center">{n}</span><span style="font-size:11px;color:{DIM}">Lv {lv}</span></a>''' for slot, k, n, lv in gear)
    relics = "".join(relic_card(i, 104) for i in ["61205", "61007", "61108", "61805"])
    comps = [("Killian", 20, True), ("Hermes", 20, True), ("Qin", 20, True), ("Akane", 17, False), ("Karlos", 2, False), ("Chief", 1, False)]
    comphtml = "".join(f'''<a href="#" style="display:flex;flex-direction:column;align-items:center;gap:3px;width:88px;color:{INK}">
<img src="{u(n)}" alt="" style="width:64px;height:64px;border-radius:50%;object-fit:cover;background:{PANEL2};border:3px solid {GOLD if party else LINE}">
<span style="font-weight:600;font-size:12px">{n}</span><span style="font-size:11px;color:{DIM}">Affinity {lv} {sure("M")}</span></a>''' for n, lv, party in comps)
    pets = "".join(f'''<a href="#" style="display:flex;align-items:center;gap:10px;padding:8px 10px;border:1px dashed {LINE};border-radius:12px;color:{DIM}">
<img src="{u(n)}" alt="" style="width:44px;height:44px;object-fit:contain;opacity:.6"><span><span style="display:block;color:{INK};font-weight:600">{n}</span>Not owned · try as a what-if</span></a>''' for n in ["Falko", "Boaro", "Mandragora"])
    hero = f'''<section style="display:flex;flex-wrap:wrap;gap:18px;align-items:center;background:{PANEL};border:1px solid {LINE};border-radius:16px;padding:18px 20px">
{emblem("Sorcerer", 72)}
<div style="flex:1 1 260px;min-width:0"><div style="font-size:12px;color:{DIM};text-transform:uppercase;letter-spacing:1px">Character</div>
<h1 style="margin:2px 0 4px;font:700 30px Cinzel,serif">Sorcerer</h1>
<div style="display:flex;flex-wrap:wrap;gap:6px 18px;color:{DIM}"><span>Character Level <b style="color:{INK}">45</b> {sure("M")}</span><span>Rank <b style="color:{INK}">Bronze I</b> {sure("M")}</span><span>Region <b style="color:{INK}">Cinder Ridge</b> {sure("M")}</span></div></div>
<div style="text-align:right"><div style="font-size:12px;color:{DIM}">Power</div><div style="font:700 32px Cinzel,serif;color:{GOLD}">48,210 {sure("A")}</div></div>
<div style="display:flex;gap:8px;flex-wrap:wrap;width:100%">{chip("Export profile")}{chip("Import profile")}{chip("Read from screenshots (later)")}</div>
</section>'''
    attrs = panel("Attributes", f'<div style="display:flex;flex-wrap:wrap;column-gap:28px">{statcols}</div><p style="margin:10px 0 0;font-size:12px;color:{DIM}">Copy these from the Attributes screen in the game. Tap a number to change it.</p>')
    relicbox = f'''<div style="display:flex;flex-wrap:wrap;gap:16px;align-items:flex-start"><div><div style="font-size:12px;color:{DIM};margin-bottom:10px">Worn</div><div style="display:flex;gap:12px;flex-wrap:wrap">{relics}</div></div>
<div style="flex:1 1 260px;min-width:0;display:flex;flex-direction:column;gap:8px;padding:12px;border:1px solid {LINE};border-radius:12px"><b>143 relics owned · 312★ in total</b><span style="color:{DIM}">Relic Set progress: 2 sets with 2 of 4</span><a href="#">Open the relic tier list →</a></div></div>'''
    body = f'''{nav("Character")}
<main style="max-width:1240px;margin:0 auto;padding:22px 24px 40px;display:flex;flex-direction:column;gap:16px">
{hero}
<div style="display:flex;flex-wrap:wrap;gap:16px">
<div style="flex:1 1 440px;min-width:0">{attrs}</div>
<div style="flex:1 1 560px;min-width:0">{panel("Gear", f'<div style="display:flex;flex-wrap:wrap;gap:10px">{gearhtml}</div>')}</div>
</div>
{panel("Relics", relicbox)}
<div style="display:flex;flex-wrap:wrap;gap:16px">
<div style="flex:2 1 520px;min-width:0">{panel("Companions", f'<div style="display:flex;flex-wrap:wrap;gap:14px">{comphtml}</div><p style="margin:10px 0 0;font-size:12px;color:{DIM}">Gold ring: in your party.</p>')}</div>
<div style="flex:1 1 300px;min-width:0">{panel("Pets", f'<div style="display:flex;flex-direction:column;gap:8px">{pets}</div>')}</div>
</div>
</main>'''
    return page("Character", body, 1280, 1290)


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
    tabs = "".join(f'<button type="button" style="padding:10px {14 if phone else 18}px;background:none;border:0;border-bottom:3px solid {GOLD if i == 0 else "transparent"};margin-bottom:-2px;color:{INK if i == 0 else DIM};font:700 {15 if phone else 16}px Inter;cursor:pointer">{t}</button>' for i, t in enumerate(["Relics", "Relic Sets", "Gallery"]))
    body = f'''{nav("Relics", phone)}
<main style="max-width:1240px;margin:0 auto;padding:{pad};display:flex;flex-direction:column;gap:14px">
<div style="display:flex;flex-wrap:wrap;align-items:flex-end;gap:6px 12px"><h1 style="margin:0;font:700 {24 if phone else 30}px Cinzel,serif">Relic tier list</h1><span style="color:{DIM};font-size:13px">Relic Stats {sure("T")} · tiers {sure("A")} · your Star Levels {sure("M")}</span></div>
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
</main>'''
    return page("Relic tier list" + (" (phone)" if phone else ""), body, 390 if phone else 1280, 2300 if phone else 1350, fluid=not phone)


# ---------------------------------------------------------------- Map
def mapboard():
    pos = [(90, 290), (240, 180), (410, 270), (580, 140), (730, 250), (870, 120), (1000, 230), (1110, 110)]
    state = ["Cleared", "Current", "Next", "Locked", "Locked", "Locked", "Locked", "Locked"]
    col = {"Cleared": "#6cbd93", "Current": GOLD, "Next": "#72a8e0", "Locked": "#5a6078"}
    def dot(i, x, y, s):
        d = 64 if s == "Current" else 50
        return f'''<a href="#" style="position:absolute;left:{x}px;top:{y}px;transform:translate(-50%,-50%);display:flex;flex-direction:column;align-items:center;gap:4px;color:{INK}">
<span style="width:{d}px;height:{d}px;border-radius:50%;background:radial-gradient(circle at 35% 30%,{col[s]},#1a1f2b 75%);border:3px solid {col[s]};display:flex;align-items:center;justify-content:center;font:700 16px Cinzel">{i + 1}</span>
<span style="font:600 12px Inter;background:#11141bcc;padding:1px 6px;border-radius:6px">{REGIONS[i][0]}</span><span style="font-size:11px;color:{col[s]}">{s}</span></a>'''
    dots = "".join(dot(i, x, y, s) for i, ((x, y), s) in enumerate(zip(pos, state)))
    path = " ".join(f"{'M' if i == 0 else 'L'}{x} {y}" for i, (x, y) in enumerate(pos))
    bosses = [("Aqualis boss 1", "52,000", 71, "Water"), ("Aqualis boss 2", "58,500", 44, "Physical"), ("Explore boss", "61,000", 30, "Dark")]
    grid = "display:grid;grid-template-columns:24px minmax(0,1fr) 96px 64px;gap:8px;align-items:center"
    bhtml = "".join(f'<div style="{grid};padding:8px 0;border-top:1px solid {LINE}">{elic(e, 16)}<span>{n}</span><span style="color:{DIM}">{p} {sure("T")}</span><b style="color:{"#6cbd93" if w > 60 else GOLD}">{w}% {sure("A")}</b></div>' for n, p, w, e in bosses)
    req = "".join(f'<div style="display:flex;justify-content:space-between;gap:8px;padding:7px 0;border-top:1px solid {LINE}"><span>{a}</span><span style="color:{c}">{b}</span></div>' for a, b, c in [("Character Level 50", "45 · 5 to go", GOLD), ("Rank Bronze II", "you: Bronze I", GOLD), ("Clear the Cinder Ridge story", "done", "#6cbd93")])
    bring = "".join(f'<img src="{u(k)}" alt="{k}" style="width:46px;height:46px;object-fit:contain;border-radius:10px;background:{PANEL2};padding:3px">' for k in ["r61007", "r61205", "r61108", "r61405", "Killian", "Hermes", "Qin"])
    body = f'''{nav("Map")}
<main style="max-width:1240px;margin:0 auto;padding:22px 24px 40px;display:flex;flex-direction:column;gap:16px">
<h1 style="margin:0;font:700 30px Cinzel,serif">Map</h1>
<section aria-label="World map" style="position:relative;height:390px;border-radius:16px;border:1px solid {LINE};overflow:hidden;background:radial-gradient(ellipse at 30% 60%,#1d3a4a,#11202c 55%,#0c141c)">
<svg aria-hidden="true" width="1200" height="390" style="position:absolute;left:0;top:0"><path d="{path}" fill="none" stroke="#e2b54a66" stroke-width="3" stroke-dasharray="8 8"/></svg>
{dots}
<span style="position:absolute;right:14px;bottom:10px;font-size:11px;color:{DIM}">Placeholder: the game's world map picture goes here</span>
</section>
<div style="display:flex;flex-wrap:wrap;gap:16px">
<div style="flex:1 1 340px;min-width:0">{panel("Aqualis · next region", f'<p style="margin:-6px 0 8px;color:{DIM}">To enter {sure("T")}</p>{req}<p style="margin:12px 0 0"><b>Fastest way there:</b> 3 days of Stamina in Cinder Ridge II, then Rank Advancement. {sure("A")}</p>')}</div>
<div style="flex:1 1 420px;min-width:0">{panel("Bosses", f'<div style="{grid};font-size:12px;color:{DIM}"><span></span><span>Boss</span><span>Rcmd Power</span><span>Win</span></div>{bhtml}<p style="margin:10px 0 0;font-size:12px;color:{DIM}">Your Power: 48,210 {sure("A")}</p>')}</div>
<div style="flex:1 1 300px;min-width:0">{panel("What to bring", f'<div style="display:flex;flex-wrap:wrap;gap:8px">{bring}</div><p style="margin:10px 0 0;color:{DIM};font-size:12px">From what you own. Cost: 120 Stamina, about 1 day. {sure("A")}</p><a href="#" style="display:inline-block;margin-top:10px;padding:11px 16px;border-radius:10px;background:{GOLD};color:#14161c;font-weight:700">Show the step-by-step plan</a>')}</div>
</div>
</main>'''
    return page("Map", body, 1280, 1000)


# ---------------------------------------------------------------- Daily
def daily():
    items = [(True, "Stamina", "Spend 240 Stamina in Cinder Ridge II", "A"), (True, "Realm", "Realm: Ironvein Pit ×3", "T"),
             (False, "Shop", "Buy 2 Chrono Sand in the Guild Shop", "T"), (False, "Prayer", "Goddess Prayer", "T"),
             (False, "Bed", "Collect from the Bed", "A"), (False, "Save", "Keep 1,200 Dawnium for Saturday's event", "A")]
    rows = "".join(f'''<label style="display:flex;align-items:center;gap:12px;padding:12px 2px;border-top:1px solid {LINE};cursor:pointer">
<input type="checkbox" {"checked" if d else ""} style="width:22px;height:22px;flex:none;accent-color:{GOLD}"><span style="flex:none;width:58px;font-size:11px;letter-spacing:1px;text-transform:uppercase;color:{DIM}">{k}</span><span style="flex:1;min-width:0;{("text-decoration:line-through;color:" + DIM) if d else ""}">{t}</span>{sure(s)}</label>''' for d, k, t, s in items)
    tiles = "".join(f'<div style="flex:1;min-width:0;padding:10px;border:1px solid {LINE};border-radius:12px;background:{PANEL}"><div style="font-size:11px;color:{DIM}">{a}</div><div style="font:700 17px Inter">{b}</div></div>' for a, b in [("Stamina", "212/300"), ("Full in", "17 h 36 m"), ("Done", "2 of 6")])
    body = f'''{nav("Daily", True)}
<main style="padding:16px;display:flex;flex-direction:column;gap:14px">
<h1 style="margin:0;font:700 24px Cinzel,serif">Daily</h1>
<div style="display:flex;gap:8px">{tiles}</div>
{panel("Today's list", rows)}
<p style="margin:0;font-size:12px;color:{DIM}">Made from your Character page. Stamina refills 5 per hour {sure("T")}.</p>
</main>'''
    return page("Daily (phone)", body, 390, 844, fluid=False)


files = {"Main.dc.html": character(), "Relics.dc.html": relics(), "RelicsPhone.dc.html": relics(True), "Map.dc.html": mapboard(), "Daily.dc.html": daily()}
for n, t in files.items():
    open(os.path.join(OUT, n), "w", encoding="utf-8").write(t)
canvas = {"v": 3, "createdOnFiles": {"v": 1, "at": datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")}, "title": "SxS planner pages",
  "launch": {"view": "canvas"}, "pages": [],
  "boards": {"Main.dc.html": {"x": 0, "y": 0, "w": 1280, "h": 1290, "title": "Character", "expand": "fill"},
             "Relics.dc.html": {"x": 1360, "y": 0, "w": 1280, "h": 1350, "title": "Relic tier list", "expand": "fill"},
             "RelicsPhone.dc.html": {"x": 2720, "y": 0, "w": 390, "h": 2300, "title": "Relic tier list, phone"},
             "Map.dc.html": {"x": 0, "y": 1470, "w": 1280, "h": 1000, "title": "Map", "expand": "fill"},
             "Daily.dc.html": {"x": 1360, "y": 1470, "w": 390, "h": 844, "title": "Daily, phone"}},
  "order": ["Main.dc.html", "Relics.dc.html", "RelicsPhone.dc.html", "Map.dc.html", "Daily.dc.html"],
  "notes": {"title": {"x": 0, "y": -300, "text": "SxS Planner: page designs", "kind": "title1", "maxW": 3110},
            "words": {"x": 3190, "y": 0, "w": 380, "text": "Words follow the game's English text: Character, Attributes, Character Level, Rank, Power, Relic, Relic Set, Star Level, Companion, Affinity, Stamina, Realm, Rcmd Power, Gallery, Daily, ATK / DEF / HP / SPD, Crit Rate, Crit DMG, Crit RES, DMG Boost, Elemental Mastery, Wind DMG, Wind RES. Still to check: how the game writes sub-ranks (Bronze I?), its word for pets, and the gear slot names.", "fill": "blue"},
            "marks": {"x": 3190, "y": 620, "w": 380, "text": "Every figure carries T (from the game's tables), M (you entered or measured it) or A (assumed by the model). Tiers, Power, win chances and plans are A. All numbers on these boards are examples, not results.", "fill": "orange"},
            "later": {"x": 1830, "y": 1470, "w": 380, "text": "Not drawn yet: Resources, Simulator (watch-only replay), Gallery (items, skills, monsters, how sure). Same header and panels.", "fill": "gray"}},
  "designSystems": []}
open(os.path.join(OUT, "canvas.json"), "w", encoding="utf-8").write(json.dumps(canvas, indent=1))
print({n: len(t) for n, t in files.items()})
