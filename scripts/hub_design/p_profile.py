from core import *
from p_wish import dish_free_ring

def sec_card(title, page, pct, lines, icons, assumed=False):
    ic = ''.join(icons)
    ln = ''.join(f'<div class="sm" style="display:flex;justify-content:space-between;gap:8px"><span class="mut">{a}</span><b style="font:800 12.5px \'M PLUS Rounded 1c\';text-align:right">{b}</b></div>' for a, b in lines)
    return (f'<a href="#" class="card" style="padding:11px 13px;display:flex;flex-direction:column;gap:7px"><div style="display:flex;align-items:center;gap:10px">{dish_free_ring(pct, 50)}'
            f'<div class="col" style="gap:0;flex:1"><b style="font:800 15px \'M PLUS Rounded 1c\'">{title}</b><span class="xs">{int(pct * 100)}% filled in</span></div><span class="lnk">{page} →</span></div>'
            f'<div style="display:flex;gap:5px">{ic}</div>{ln}</a>')

def overview(theme):
    char = (f'<div style="display:flex;gap:14px;align-items:center">{class_disc("Shushi", 64, "Sorcerer")}<div class="col" style="gap:2px;flex:1"><b style="font:900 22px \'M PLUS Rounded 1c\'">Sorcerer · Fire</b>'
            f'<span class="sm">Level 90 · Expert II · Aqualis</span><span class="xs">Island set from your level {ASSUMED}</span></div>'
            f'<span class="chip">Character 1 of 2<span class="mut">▾</span></span></div>'
            f'<div style="display:flex;gap:10px;align-items:center"><span class="lab">Profile filled in</span><div class="pbar" style="flex:1;height:10px"><i style="width:64%"></i></div><b class="num">64%</b></div>')
    head = panel('Character', char, lab='first-run setup done', right='<button class="gb" style="height:30px;color:var(--barInk);box-shadow:inset 0 0 0 2px #ffffff30">Edit setup</button>')
    R = lambda k, qq, n: frame(k, qq, n, 34)
    cards = [
        sec_card('Classes', 'Classes', .9, [('Class · kit', 'Sorcerer · Fire'), ('Mode you play most', 'Packs')], [class_disc('Shushi', 34, 'Sorcerer')]),
        sec_card('Relics', 'Relics', .37, [('Owned', '26 of 70 in Ukiyo Tales'), ('Stars entered', '9 relics')],
                 [R('relics/61405', 'Gold', 'Everburn Throne'), R('relics/61004', 'Gold', 'Yata Luminary Mirror'), R('relics/61901', 'Orange', 'Crimson Agate'), R('relics/61501', 'Orange', 'Crown of Unbinding')]),
        sec_card('Pets', 'Pets', .4, [('Owned', '8 of 20'), ('Lineup', '3 of 4 slots')],
                 [R('companions/pets/1622', 'Orange', 'Mumpkin'), R('companions/pets/1608', 'Orange', 'Herbote'), R('companions/pets/1604', 'Orange', 'Terragon')]),
        sec_card('Gear', 'Gear', 1.0, [('Pieces', '5 of 5 · Mythic'), ('Resonance', '17')],
                 [R('equipment/20600', 'Gold', 'Rubywind Scepter'), R('equipment/25000', 'Gold', 'Flawed Ruby Orb'), R('equipment/22100', 'Gold', 'Bloodplume Circlet'), R('equipment/22600', 'Gold', 'Vermilion Scale Mail'), R('equipment/23100', 'Gold', 'Bloodtide Treads')]),
        sec_card('Skills', 'Skills', .72, [('Techniques', '13 owned · 4 equipped'), ('Charms', '10 owned · 4 equipped')],
                 [R('items/10031', 'Orange', 'Blazing Fire Ring'), R('items/10028', 'Purple', 'Fireball'), R('items/10520', 'Blue', 'Heart of Flame')]),
        sec_card('Map &amp; Dishes', 'Map', .3, [('Dish eat counts', '14 dishes'), ('Map areas opened', 'Aqualis 42%')],
                 [R('items/7604', 'Purple', 'Fruit-Glazed Stew'), R('items/7608', 'Orange', 'Solar Halo'), R('items/7609', 'Orange', 'Curry Feast')]),
        sec_card('Inventory', 'Inventory', .55, [('Items entered', '12 of 22'), ('Last change', 'today')],
                 [R('items/110', 'Purple', 'Stellatie'), R('items/301', 'Blue', 'Rare Auroral Badge'), R('items/41300', 'White', 'Raw Ore')]),
    ]
    grid = f'<div class="g" style="grid-template-columns:repeat(4,minmax(0,1fr))">{"".join(cards)}</div>'
    io = (f'<div class="sm">Everything stays in this browser. Export a file to move it to another device.</div>'
          f'<div style="display:flex;gap:8px;flex-wrap:wrap"><button class="rb">Export JSON</button><button class="db">Import JSON</button></div>'
          f'<div class="card" style="padding:9px 11px;display:flex;gap:10px;align-items:center;border:2px dashed var(--line);box-shadow:none;background:transparent"><span style="font:900 20px \'M PLUS Rounded 1c\';color:var(--muted)">⇪</span>'
          f'<span class="sm">Screenshot import (read on your device) · later</span></div><button class="gb" style="color:var(--bad);box-shadow:inset 0 0 0 2px var(--line)">Reset local data</button>')
    side = panel('Save and move', io, diamonds=False)
    main = (f'<div class="ph1"><h1>Profile</h1><div class="tabs" role="tablist"><button class="on" role="tab">Overview</button><button role="tab">Inventory</button></div>'
            f'<span class="sub">An overview only: every card opens the page where you enter it</span></div>'
            f'<div class="row"><div class="col" style="flex:1">{head}</div><div class="col" style="flex:0 0 360px">{side}</div></div>{grid}')
    return shell('Profile', theme, main, ctx='', note='Profile · overview')

INV = [(1, 'White', 'Rolla', '1.28M', 'Gear'), (2, 'Purple', 'Dawnium', '3,450', 'Shops'), (15, 'Orange', 'Luminium', '820', 'Market'), (57, 'Blue', 'Stamina', '214', 'Map'),
       (110, 'Purple', 'Stellatie', '38', 'Wishes'), (118, 'Orange', 'Covenite', '4', 'Wishes'), (120, 'Purple', 'Temporal Crystal', '12', ''), (41400, 'Purple', 'Chrono Sand', '65', ''),
       (41401, 'Orange', 'Rare Chrono Sand', '3', ''), (41300, 'White', 'Raw Ore', '18,400', 'Gear'), (41301, 'Blue', 'Refined Ore', '960', 'Gear'), (42200, 'Purple', 'Battle Essence', '5,210', ''),
       (107, 'Purple', 'Bond Trinket', '11', 'Pets'), (3, 'Blue', 'Affection Token', '140', 'Wishes'), (301, 'Blue', 'Rare Auroral Badge', '27', 'Wishes'), (302, 'Purple', 'Epic Auroral Badge', '6', 'Wishes'),
       (303, 'Orange', 'Legendary Auroral Badge', '1', 'Wishes'), (304, 'Gold', 'Mythic Auroral Badge', '0', 'Wishes'), (311, 'Purple', 'Auroral Elemental Badge', '2', 'Wishes'),
       (112, 'Orange', 'Lucky Ticket', '—', ''), (115, 'Orange', 'Destiny Fruit', '—', ''), (53001, 'Purple', 'Random Epic Gift', '—', '')]

def inventory(theme):
    cells = ''
    for i, qq, n, v, use in INV:
        empty = v == '—'
        tag = f'<span class="chip" style="height:20px;font-size:10.5px;padding:0 7px">{use}</span>' if use else ''
        cells += (f'<div class="card" style="padding:9px 10px;display:flex;gap:10px;align-items:center;{"opacity:.6;" if empty else ""}">{frame("items/" + str(i), qq, n, 46)}'
                  f'<div class="col" style="gap:4px;flex:1;min-width:0"><b style="font:800 13px \'M PLUS Rounded 1c\';line-height:1.15">{n}</b>'
                  f'<div style="display:flex;gap:6px;align-items:center"><span class="stp" style="padding:2px"><button style="width:22px;height:22px;line-height:22px;font-size:13px" aria-label="Less">−</button><b style="min-width:46px;font-size:12.5px">{v}</b><button style="width:22px;height:22px;line-height:22px;font-size:13px" aria-label="More">+</button></span>{tag}</div></div></div>')
    chips = '<div style="display:flex;gap:6px"><span class="chip on">All</span><span class="chip">Currencies</span><span class="chip">Upgrade materials</span><span class="chip">Wish and gacha items</span><span class="chip">Not entered</span></div>'
    p = panel('Inventory', chips + f'<div class="g" style="grid-template-columns:repeat(4,minmax(0,1fr));gap:8px">{cells}</div>'
              '<div class="xs">Counts you type here feed the pages tagged on each item (for example badges feed the Aeonic Gacha pull-or-save advice). Dashes are not entered yet.</div>',
              lab='22 items the hub uses')
    main = (f'<div class="ph1"><h1>Profile</h1><div class="tabs" role="tablist"><button role="tab">Overview</button><button class="on" role="tab">Inventory</button></div>'
            f'<span class="sub">Only items the hub uses. Type a number or use the steppers.</span></div>{p}')
    return shell('Profile', theme, main, ctx='', note='Profile · inventory')

def setup(theme):
    base = overview(theme)
    cls = ''.join(f'<button style="display:flex;flex-direction:column;align-items:center;gap:6px;padding:10px 6px;border-radius:12px;background:{"var(--sel)" if n == "Sorcerer" else "var(--card)"};box-shadow:{"inset 0 0 0 2px var(--selRing)" if n == "Sorcerer" else "0 2px 0 var(--lip)"}">'
                  f'{class_disc(f, 44, n)}<b style="font:800 13px \'M PLUS Rounded 1c\'">{n}</b></button>' for n, f in CLASSES)
    kit = ''.join(f'<button class="chip {"on" if k == "Fire" else ""}" style="height:34px">{k}</button>' for k in ['Fire', 'Light', 'No kit yet'])
    steps = ''.join(f'<span style="display:flex;align-items:center;gap:6px"><span class="t" style="min-width:24px;height:24px;font-size:12px;border-radius:7px;{"background:var(--bar);color:var(--lime1)" if k <= 2 else "background:var(--chip);color:var(--muted)"}">{k}</span>'
                    f'<span class="sm" style="{"" if k <= 2 else "color:var(--muted)"}">{t}</span></span>' for k, t in [(1, 'Class'), (2, 'Kit'), (3, 'Level'), (4, 'Island')])
    dlg = (f'<div style="position:absolute;inset:0;background:#0009;z-index:8;display:flex;align-items:center;justify-content:center">'
           f'<div role="dialog" aria-label="First-run setup" style="width:640px;background:var(--panel);border-radius:16px;box-shadow:0 20px 50px #0007;border:1px solid var(--hair);overflow:visible;position:relative">'
           f'<header class="phd" style="border-radius:16px 16px 0 0"><i class="cb c1"></i><i class="cb c2"></i><h2>Set up your profile</h2><span class="lab">about 30 seconds</span><span class="sp"></span><button class="arw" aria-label="Close">×</button></header>'
           f'<div class="pbd" style="padding:16px 18px;gap:14px"><div style="display:flex;gap:18px">{steps}</div>'
           f'{sh("Your class")}<div class="g" style="grid-template-columns:repeat(6,minmax(0,1fr));gap:8px">{cls}</div>'
           f'{sh("Kit", "promoted classes play one of these variants")}<div style="display:flex;gap:8px">{kit}</div>'
           f'{sh("Level", "sets your island; change it later")}<div style="display:flex;gap:12px;align-items:center"><span class="stp"><button aria-label="Lower">−</button><b>90</b><button aria-label="Raise">+</button></span>'
           f'<span class="sm">→ Aqualis · Expert II</span>{ASSUMED}</div>'
           f'<div class="sm mut">Anything you skip is guessed and shows the assumed marker until you confirm it on its page.</div>'
           f'<div style="display:flex;gap:10px;justify-content:flex-end"><button class="gb">Skip, fill in as I go</button><button class="rb">Next: island</button></div></div></div></div>')
    return base[:-6] + dlg + '</div>'

L, D = '', 'dk'
ROWS = [('Profile', [
    ('Profile_Overview_L.dc.html', 'Profile · overview · light', lambda: overview(L), 1440, 900),
    ('Profile_Overview_D.dc.html', 'Profile · overview · dark', lambda: overview(D), 1440, 900),
    ('Profile_Inventory_L.dc.html', 'Profile · inventory · light', lambda: inventory(L), 1440, 900),
    ('Profile_Inventory_D.dc.html', 'Profile · inventory · dark', lambda: inventory(D), 1440, 900),
    ('Profile_Setup_L.dc.html', 'Profile · first-run setup · light', lambda: setup(L), 1440, 900),
    ('Profile_Setup_D.dc.html', 'Profile · first-run setup · dark', lambda: setup(D), 1440, 900)])]
