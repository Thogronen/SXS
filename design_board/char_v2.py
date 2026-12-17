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
    """Stamina and the player's own reminders, opened from the button at the bottom right."""
    notes = ["Realm: Ironvein Pit, 3 runs", "Guild Shop: 2 Chrono Sand", "Goddess Prayer", "Save 1,200 Dawnium for Saturday"]
    li = "".join(f'<li style="display:flex;align-items:center;gap:8px;padding:8px 0;border-top:1px solid {LINE}"><span style="flex:1;min-width:0">{n}</span><button type="button" aria-label="Remove" style="width:28px;height:28px;border:0;border-radius:7px;background:{PANEL2};color:{DIM};cursor:pointer">×</button></li>' for n in notes)
    w = "calc(100% - 24px)" if phone else "330px"
    return f'''<div role="dialog" aria-label="Stamina and reminders" style="position:absolute;right:12px;bottom:84px;width:{w};box-sizing:border-box;background:{PANEL};border:1px solid {GOLD}88;border-radius:16px;padding:14px 16px;box-shadow:0 14px 40px #000a;z-index:5">
<div style="display:flex;align-items:center;gap:8px;margin-bottom:10px">{STAMINA_SVG}<b style="font:700 16px Cinzel,serif">Stamina</b><button type="button" aria-label="Close" style="margin-left:auto;width:30px;height:30px;border:0;border-radius:8px;background:{PANEL2};color:{INK};cursor:pointer">×</button></div>
<div style="display:flex;align-items:center;gap:8px">{field("212", 70)}<span style="color:{DIM}">/ 300</span><span style="margin-left:auto;padding:2px 8px;border-radius:999px;background:{GOLD}22;color:{GOLD};font-weight:700;font-size:12px">+5 an hour</span></div>
<div style="margin:6px 0 12px;font-size:12px;color:{DIM}">Full in 17 h 36 m · at 05:12 tomorrow</div>
<b style="font-size:13px">My reminders</b>
<ul style="list-style:none;margin:4px 0 8px;padding:0;font-size:13px">{li}</ul>
<div style="display:flex;gap:6px"><input type="text" placeholder="Add a reminder" style="flex:1;min-width:0;padding:8px 10px;border:1px solid #4a5370;border-radius:8px;background:#0f1219;color:{INK};font:14px Inter"><button type="button" style="padding:0 12px;border:0;border-radius:8px;background:{GOLD};color:#14161c;font-weight:700">Add</button></div>
</div>'''


def fab(open_=False):
    ring = f"box-shadow:0 0 0 3px {GOLD}66," if open_ else "box-shadow:"
    return f'<button type="button" aria-label="Stamina and reminders" style="position:absolute;right:16px;bottom:16px;z-index:6;display:flex;align-items:center;gap:6px;height:56px;padding:0 16px 0 12px;border:1px solid {GOLD};border-radius:999px;background:{PANEL};color:{INK};font:700 14px Inter;cursor:pointer;{ring}0 8px 24px #0009">{STAMINA_SVG}212/300</button>'


COMP_CLASS = {"Killian": "Sage", "Hermes": "Sorcerer", "Qin": "Duelist", "Akane": "Sorcerer", "Karlos": "Duelist", "Chief": "Sage"}

GEAR = [  # slot, art, name, level, Primary Stat, Secondary Stats
    ("Weapon", "g_Wand", "Tidal Staff", 38, "ATK +1,240", ["Crit Rate +2.1%", "SPD +86", "HP +4.0%"]),
    ("Off-Hand", "g_Book", "Petra Spellbook", 34, "ATK +610", ["Elemental Mastery +48", "DEF +3.5%"]),
    ("Helmet", "g_Helmet", "Mist Mask", 36, "HP +3,980", ["Crit DMG +4.2%", "Effect RES +3.0%", "ATK +120"]),
    ("Armor", "g_Clothes", "Hadal Armor", 36, "DEF +860", ["HP +5.5%", "Block +1.8%"]),
    ("Boots", "g_Boot", "Ocean Greaves", 35, "SPD +210", ["ATK +3.2%", "Effect Hit Rate +2.5%", "DEF +95"]),
]


def gear_card(slot, k, n, lv, main, subs):
    subhtml = "".join(f'<div style="display:flex;justify-content:space-between;gap:6px;padding:3px 0"><span style="color:{DIM}">{x.rsplit(" ", 1)[0]}</span><span>{x.rsplit(" ", 1)[1]}</span></div>' for x in subs)
    a, b = main.rsplit(" ", 1)
    return f'''<div style="flex:1 1 210px;min-width:0;max-width:240px;display:flex;flex-direction:column;gap:6px;padding:10px 12px;border:2px solid {Q["Orange"]};border-radius:12px;background:{Q["Orange"]}14">
<div style="display:flex;align-items:center;gap:10px"><img src="{u(k)}" alt="" style="width:52px;height:52px;object-fit:contain;flex:none">
<div style="min-width:0;flex:1"><div style="font-size:11px;color:{DIM}">{slot}</div><div style="font:600 13px/1.2 Inter">{n}</div>
<div style="display:flex;align-items:center;gap:6px;margin-top:3px;font-size:12px;color:{DIM}">Lv {field(lv, 52)}</div></div></div>
<div style="font-size:12px"><div style="font-size:10px;letter-spacing:.8px;text-transform:uppercase;color:{GOLD}">Primary Stat</div>
<div style="display:flex;justify-content:space-between;font-weight:700;padding:3px 0">{a}<span>{b}</span></div>
<div style="font-size:10px;letter-spacing:.8px;text-transform:uppercase;color:{GOLD};margin-top:4px">Secondary Stats</div>{subhtml}
<div style="margin-top:4px;padding:5px 7px;border:1px dashed {LINE};border-radius:7px;color:{DIM};font-size:11px">Additional stats: waiting for a screenshot</div></div>
</div>'''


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
             ("Crit RES", "5.3%"), ("Block", "4.2%"), ("DMG Boost", "2.0%"), ("Healing Boost", "23.4%")]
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
<label style="display:flex;flex-direction:column;align-items:flex-end;gap:4px"><span style="font-size:12px;color:{DIM}">Power</span>{field("48,210", 140, True)}</label>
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


CHAR_H = 1560


