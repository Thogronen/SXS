from core import *

TECH = [(10031, 5, 62), (10028, 6, 62), (10034, 4, 60), (10072, 6, 62), (10070, 3, 58), (10098, 4, 58), (10061, 6, 60), (10068, 5, 56),
        (10026, 6, 55), (10094, 2, 50), (10064, 3, 52), (10041, 2, 48), (10030, 1, 40), (10075, 0, 0), (10055, 0, 0), (10037, 0, 0)]
CHARM = [(10520, 6, 60), (10500, 4, 58), (10503, 3, 56), (10543, 5, 55), (10510, 6, 52), (10555, 3, 50), (10554, 1, 40), (10518, 2, 44),
         (10505, 6, 50), (10542, 4, 45), (10559, 0, 0), (10545, 0, 0)]
EQUIP_T = [10031, 10028, 10034, 10072]
EQUIP_C = [10520, 10500, 10503, 10543]

def pips(rank, mx=6):
    return '<span style="display:inline-flex;gap:2px">' + ''.join(f'<i style="width:7px;height:7px;transform:rotate(45deg);border-radius:1.5px;background:{"var(--lime2)" if k < rank else "var(--chip)"};box-shadow:{"inset 0 -1px 0 var(--limeLip)" if k < rank else "inset 0 0 0 1px var(--line)"}"></i>' for k in range(mx)) + '</span>'

def scard(i, rank, lv, equipped=False):
    nm, qq = q('select name, quality from items where id=?', i)[0]
    own = rank > 0
    eq = '<span style="position:absolute;left:-4px;top:-6px;background:var(--bar);color:var(--lime1);font:800 10px/16px \'M PLUS Rounded 1c\';padding:0 5px;border-radius:999px">equipped</span>' if equipped else ''
    sub = f'{pips(rank)}<span class="xs">Lv {lv}</span>' if own else '<span class="xs">not owned</span>'
    return (f'<div class="card" style="position:relative;display:flex;flex-direction:column;align-items:center;gap:4px;padding:8px 6px 7px;text-align:center;{"" if own else "opacity:.55;"}">'
            f'{eq}{frame("items/" + str(i), qq, nm, 52)}<b style="font:800 12.5px \'M PLUS Rounded 1c\';line-height:1.15">{esc(nm)}</b><div style="display:flex;gap:6px;align-items:center">{sub}</div></div>')

def my_skills(theme):
    tc = ''.join(scard(i, r, l, i in EQUIP_T) for i, r, l in TECH)
    cc = ''.join(scard(i, r, l, i in EQUIP_C) for i, r, l in CHARM)
    chips = ('<div style="display:flex;gap:6px;align-items:center"><span class="chip on">All</span>' + ''.join(f'<span class="chip">{el_disc(e, 18)}{e}</span>' for e in ['Fire', 'Light', 'Dark'])
             + '<span class="chip">Owned</span><span class="chip">Equipped</span><span style="flex:1"></span><span class="chip" style="min-width:220px;color:var(--muted)">⌕ Search Techniques and Charms</span></div>')
    left = panel('Techniques', chips + f'<div class="g" style="grid-template-columns:repeat(8,minmax(0,1fr))">{tc}</div>', lab=f'{sum(1 for t in TECH if t[1])} owned · rank and level',
                 right='<button class="gb" style="height:30px;color:var(--barInk);box-shadow:inset 0 0 0 2px #ffffff30">Import screenshot · later</button>')
    left2 = panel('Charms', f'<div class="g" style="grid-template-columns:repeat(8,minmax(0,1fr))">{cc}</div>', diamonds=False, lab=f'{sum(1 for t in CHARM if t[1])} owned')
    nm = 'Blazing Fire Ring'
    det = (f'<div style="display:flex;gap:12px;align-items:center">{frame("items/10031", "Orange", nm, 64, el="Fire")}<div class="col" style="gap:2px"><b style="font:900 18px \'M PLUS Rounded 1c\'">{nm}</b>'
           f'<span class="xs">Legendary Technique · Fire · equipped</span></div></div>'
           f'<div style="display:flex;gap:14px;align-items:center"><div class="col" style="gap:3px"><span class="lab">Rank</span><span class="stp"><button aria-label="Lower rank">−</button><b>5</b><button aria-label="Raise rank">+</button></span></div>'
           f'<div class="col" style="gap:3px"><span class="lab">Level</span><span class="stp"><button aria-label="Lower level">−</button><b>62</b><button aria-label="Raise level">+</button></span></div></div>'
           f'<div class="card" style="padding:8px 10px"><span class="lab">Next rank</span><div class="sm">Ranks use this Technique&#39;s shards. Shards come from Skill Wishes.</div></div>'
           f'<div class="col" style="gap:6px">{sh("Used in")}<span class="sm">Sorcerer · Fire kit (all four modes) · 3 of 4 Technique sets</span></div>'
           '<div style="display:flex;gap:8px"><a class="db" href="#" style="height:34px;white-space:nowrap">Technique sets →</a><a class="gb" href="#" style="height:34px;white-space:nowrap">Wishes</a></div>')
    right = panel('Selected', det, diamonds=False)
    main = (f'<div class="ph1"><h1>Skills</h1><div class="tabs" role="tablist"><button class="on" role="tab">My skills</button><button role="tab">Technique sets</button></div>'
            f'<span class="sub">Mark what you own; set rank and level with the steppers</span></div>'
            f'<div class="row" style="flex:1;min-height:0"><div class="col" style="flex:1">{left}{left2}</div><div class="col" style="flex:0 0 320px">{right}</div></div>')
    return shell('Skills', theme, main, ctx=ctxbar(mode=None), note='Skills · my skills')

def slot_row(ids, label):
    cells = ''
    for i in ids:
        nm, qq = q('select name, quality from items where id=?', i)[0]
        cells += f'<div style="display:flex;flex-direction:column;align-items:center;gap:3px;width:82px;text-align:center">{frame("items/" + str(i), qq, nm, 50)}<span class="xs" style="color:var(--ink);line-height:1.1">{esc(nm)}</span></div>'
    return f'<div style="display:flex;align-items:center;gap:10px"><span class="lab" style="width:74px">{label}</span>{cells}</div>'

def sets_view(theme):
    sits = ['Default · mobs', 'Boss fights', 'Endurance', 'Co-op']
    sit = '<div class="tabs">' + ''.join(f'<button class="{"on" if k == 1 else ""}">{s}</button>' for k, s in enumerate(sits)) + '</div>'
    fight = (f'<div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap">{sit}<span class="chip">Fight: Aqualis III boss<span class="mut">▾</span></span>'
             f'<span class="chip">Power 48,200 {ASSUMED}</span><button class="rb" style="height:32px">Run set search</button></div>')
    now = panel('Equipped now', slot_row(EQUIP_T, 'Techniques') + slot_row(EQUIP_C, 'Charms')
                + '<div style="display:flex;gap:18px"><div class="col" style="gap:0"><span class="lab">Win rate</span><b class="num">71%</b></div><div class="col" style="gap:0"><span class="lab">Mean turns</span><b class="num">14.2</b></div></div>', diamonds=False)
    res = [('Best with what you own', [10031, 10028, 10034, 10070], [10520, 10500, 10503, 10543], 88, 12.6, 'Swap Flame Jet → Meteoric Flames'),
           ('Fewest swaps', [10031, 10028, 10034, 10072], [10520, 10500, 10503, 10554], 79, 13.4, 'Swap Blazing Momentum → Mana Surge'),
           ('If you get one more', [10031, 10028, 10034, 10037], [10520, 10500, 10503, 10543], 93, 11.9, 'Needs Divine Wrath (not owned)')]
    rc = ''
    for k, (t, ts, cs, w, tu, sw) in enumerate(res):
        icons = ''.join(frame('items/' + str(i), q('select quality from items where id=?', i)[0][0], item_name(i), 40) for i in ts)
        ic2 = ''.join(frame('items/' + str(i), q('select quality from items where id=?', i)[0][0], item_name(i), 34) for i in cs)
        sel = 'box-shadow:inset 0 0 0 2px var(--selRing),0 2px 0 var(--lip);' if k == 0 else ''
        rc += (f'<div class="card" style="padding:10px 12px;display:flex;gap:14px;align-items:center;{sel}"><span class="t" style="background:var(--bar);color:var(--lime1);min-width:28px;height:28px;font-size:13px">{k + 1}</span>'
               f'<div class="col" style="gap:6px;flex:1"><div style="display:flex;gap:8px;align-items:baseline"><b style="font:800 14.5px \'M PLUS Rounded 1c\'">{t}</b><span class="xs">{sw}</span></div>'
               f'<div style="display:flex;gap:6px;align-items:center">{icons}<span style="width:10px"></span>{ic2}</div></div>'
               f'<div class="col" style="gap:0;align-items:flex-end"><span class="lab">Win rate</span><b style="font:900 22px \'M PLUS Rounded 1c\'" class="good">{w}%</b><span class="xs">{tu} turns</span></div>'
               f'<button class="{"rb" if k == 0 else "gb"}" style="height:32px">Use</button></div>')
    results = panel('Ranked sets', rc + '<div class="xs">Win rates here are example numbers for the layout; the real ones come from the fight sim in your browser, using ranks and levels from My skills.</div>', lab='Boss fights · Aqualis III · example results')
    main = (f'<div class="ph1"><h1>Skills</h1><div class="tabs" role="tablist"><button role="tab">My skills</button><button class="on" role="tab">Technique sets</button></div>'
            f'<span class="sub">Four Techniques and four Charms per situation</span></div>{fight}'
            f'<div class="row" style="flex:1;min-height:0"><div class="col" style="flex:0 0 460px">{now}</div><div class="col" style="flex:1">{results}</div></div>')
    return shell('Skills', theme, main, ctx=ctxbar(mode=None), note='Skills · technique sets')

L, D = '', 'dk'
ROWS = [('Skills', [
    ('Skills_Mine_L.dc.html', 'Skills · my skills · light', lambda: my_skills(L), 1440, 900),
    ('Skills_Mine_D.dc.html', 'Skills · my skills · dark', lambda: my_skills(D), 1440, 900),
    ('Skills_Sets_L.dc.html', 'Skills · technique sets · light', lambda: sets_view(L), 1440, 900),
    ('Skills_Sets_D.dc.html', 'Skills · technique sets · dark', lambda: sets_view(D), 1440, 900)])]
