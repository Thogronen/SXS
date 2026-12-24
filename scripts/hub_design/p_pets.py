import json, glob
from core import *

PD = json.load(open(glob.glob(os.path.join(SXS, 'site/public/data/pets.*.json'))[0], encoding='utf-8'))
PID = {'Falko': 1600, 'Boaro': 1601, 'Mandragora': 1602, 'Zeioletus': 1603, 'Terragon': 1604, 'Sylvaerie': 1605, 'Kels': 1606, 'Armopi': 1607, 'Herbote': 1608,
       'Nyxarchon': 1609, 'Aegiswing': 1610, 'Pandarial': 1611, 'Chomusuke': 1612, 'Cabbage Dog': 1613, 'Prismora': 1614, 'Luminarch Steed': 1615,
       'Yoldra': 1616, 'Brave Duck': 1617, 'Hexitty': 1620, 'Mumpkin': 1622}
PET = {p['name']: p for p in PD['pets']}
OWNED = {'Mumpkin', 'Herbote', 'Kels', 'Terragon', 'Armopi', 'Falko', 'Boaro', 'Sylvaerie'}
ROLE_ICON = {'Attacker': '⚔', 'Tank': '⛨', 'Assistance': '✚'}

def pf(name, size=56, adult=False):
    p = PET[name]
    key = f'companions/pets/{PID[name]}' + ('_adult' if adult else '')
    return frame(key, p['quality'], name, size)

def pet_cell(name):
    own = name in OWNED
    badge = '<span style="position:absolute;left:-4px;top:-6px;background:var(--good);color:var(--card);font:800 10px/16px \'M PLUS Rounded 1c\';padding:0 5px;border-radius:999px">owned</span>' if own else ''
    return (f'<div style="position:relative;display:flex;flex-direction:column;align-items:center;gap:3px;width:80px;text-align:center">{pf(name, 48)}{badge}'
            f'<span class="xs" style="color:var(--ink)">{esc(name)}</span></div>')

def scen(cls='Sorcerer', mode='Bosses'):
    return [s for s in PD['scenarios'] if s['cls'] == cls and s['scen'] == mode]

def lineup_slot(k, name):
    if not name:
        return (f'<div class="card" style="flex:1;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:6px;padding:12px;border:2px dashed var(--line);box-shadow:none;background:transparent">'
                f'<span style="font:900 26px \'M PLUS Rounded 1c\';color:var(--muted)">+</span><b style="font:800 13px \'M PLUS Rounded 1c\'">Slot {k}</b><span class="xs">Add a pet you own</span></div>')
    p = PET[name]; share = '100% level share' if k == 1 else '50% level share'
    return (f'<div class="card" style="flex:1;display:flex;gap:12px;align-items:center;padding:10px 12px;{"box-shadow:inset 0 0 0 2px var(--selRing),0 2px 0 var(--lip);" if k == 1 else ""}">'
            f'<div style="position:relative">{pf(name, 72, adult=True)}<span style="position:absolute;left:-6px;top:-8px" class="t tB"><span style="font-size:12px">{k}</span></span></div>'
            f'<div class="col" style="gap:2px;min-width:0"><b style="font:800 15px \'M PLUS Rounded 1c\'">{esc(name)}</b><span class="xs">{QNAME[p["quality"]] if p["quality"] in QNAME else p["quality"]} · {p["role"]}</span>'
            f'<span class="sm">{esc(p["skill"])}</span><span class="xs">{share}</span></div></div>')

def tier_view(theme):
    S = scen()
    groups = {}
    for s in S: groups.setdefault(s['tier'], []).append(s['pet'])
    rows = ''
    for t in ['S', 'A', 'B', 'C']:
        if t in groups:
            rows += f'<div class="card" style="display:flex;align-items:center;gap:10px;padding:6px 10px">{tier(t, 36)}<div style="display:flex;gap:4px;flex-wrap:wrap">{"".join(pet_cell(n) for n in groups[t])}</div></div>'
    lineup = ''.join(lineup_slot(k + 1, n) for k, n in enumerate(['Mumpkin', 'Herbote', 'Terragon', None]))
    lp = panel('Lineup', f'<div style="display:flex;gap:10px">{lineup}</div>', lab='4 slots · Sorcerer · Bosses',
               right='<button class="rb" style="height:30px;padding:0 14px">Fill from tiers</button>')
    chips = '<div style="display:flex;gap:6px"><span class="chip on">All roles</span><span class="chip">Attacker</span><span class="chip">Tank</span><span class="chip">Assistance</span><span class="chip">Owned only</span></div>'
    tl = panel('Pet tiers', chips + rows, diamonds=False, lab='Sorcerer · Bosses', right=f'<span class="lab">{len(S)} pets with a fight result</span>')
    sel = scen()[0]; p = PET['Mumpkin']
    mx = max(sel['fast'], sel['long'])
    bar = lambda lab, v: f'<div class="col" style="gap:3px"><div style="display:flex;justify-content:space-between" class="xs"><span>{lab}</span><b style="color:var(--ink)">{v}</b></div><div class="pbar"><i style="width:{int(100 * v / mx)}%"></i></div></div>'
    det = (f'<div style="display:flex;gap:12px;align-items:center">{pf("Mumpkin", 80, adult=True)}<div class="col" style="gap:2px"><b style="font:900 19px \'M PLUS Rounded 1c\'">Mumpkin</b>'
           f'<span class="xs">Legendary · Attacker · Sheepfold (wool)</span><span style="display:flex;gap:6px;margin-top:3px">{tier("S", 26)}<span class="chip" style="height:26px">owned</span></span></div></div>'
           f'<div class="card" style="padding:9px 11px"><b style="font:800 13.5px \'M PLUS Rounded 1c\'">{esc(p["skill"])}</b><div class="sm" style="margin-top:3px">{esc(p["text"])}</div></div>'
           f'<div style="display:flex;gap:16px"><div class="col" style="gap:0"><span class="lab">ATK at lv 50</span><b class="num">{p["atk50"]}</b></div><div class="col" style="gap:0"><span class="lab">HP at lv 50</span><b class="num">{p["hp50"]:,}</b></div>'
           f'<div class="col" style="gap:0"><span class="lab">Shards to unlock</span><b class="num">{p["shards"]}</b></div></div>'
           + sh('Fight score', f'short vs long fights {ASSUMED}') + bar('Short fights', sel['fast']) + bar('Long fights', sel['long'])
           + f'<div class="xs">Source: {esc(p["where"])}. Rerun timing unknown.</div>')
    right = panel('Selected pet', det, diamonds=False)
    main = (f'<div class="ph1"><h1>Pets</h1><div class="tabs" role="tablist"><button class="on" role="tab">Tiers &amp; lineup</button><button role="tab">Unlocks &amp; investment</button></div>'
            f'<span class="sub">Tap a pet to see it here; drag it onto a slot</span></div>{lp}'
            f'<div class="row" style="flex:1;min-height:0"><div class="col" style="flex:1">{tl}</div><div class="col" style="flex:0 0 400px">{right}</div></div>')
    return shell('Pets', theme, main, ctx=ctxbar(kit='Fire', mode='Bosses'), note='Pets · tiers and lineup')

def invest_view(theme):
    rows = ''
    for p in PD['pets']:
        if not (p['quality'] == 'Mythic' or p['name'] == 'Kels' or not p['week1']):
            continue
        gate = p['gate'].replace(' [A]', '')
        if gate[:1] == 'S' and ' D' in gate: gate = 'Season ' + gate[1:].replace(' D', ' · day ')
        when = p['when'].replace(' [A]', '')
        a = f' {ASSUMED}' if '[A]' in p['when'] or '[A]' in p['gate'] else ''
        rows += (f'<tr><td style="padding:4px 10px"><div style="display:flex;align-items:center;gap:8px">{pf(p["name"], 34)}<b>{esc(p["name"])}</b></div></td><td>{esc(p["where"])}</td>'
                 f'<td>{esc(gate)}</td><td>{esc(when)}{a}</td></tr>')
    sched = panel('Unlocks and Mythic shop rotation', f'<table class="tbl"><thead><tr><th>Pet</th><th>Where</th><th>Gate</th><th>When</th></tr></thead><tbody>{rows}</tbody></table>'
                  f'<div class="xs">Dates count from server day 1 = {PD["day1"]}. Mythic shop slots rotate; their dates are estimates.</div>', lab='pets not in the week-1 chest')
    steps = [('Fill slot 1 first', 'Kels from the Arena Shop is the fastest free Legendary; Nyxarchon if you spend Summon Crystals.'),
             ('Level the four lineup pets with Treats', 'up to the island pet level cap: slot 1 shares 100%, slots 2 to 4 share 50%.'),
             ('Feed Aptitude Tree pages 1 and 2', 'wool for Attackers, eggs for Tanks, essence for Assistance.'),
             ('Raise the assist skill colour only at colour steps', 'stars inside one colour do not change the skill value.'),
             ('Potential panel', 'opens at Harpadia (level 180); shards spent earlier still count.')]
    st = ''.join(f'<div style="display:flex;gap:10px;align-items:flex-start;margin-bottom:-3px"><span class="t" style="min-width:24px;height:24px;font-size:12px;border-radius:7px;background:var(--bar);color:var(--lime1)">{k + 1}</span>'
                 f'<div class="col" style="gap:1px"><b style="font:800 13.5px \'M PLUS Rounded 1c\'">{a}</b><span class="sm">{b}</span></div></div>' for k, (a, b) in enumerate(steps))
    order = panel('Investment order', st, diamonds=False)
    c = PD['econ']['chest']
    odds = [('Legendary pet', c['whole_legendary']), ('Legendary shards ×3', c['shards_legendary'].split(' ')[0]), ('Epic pet', c['whole_epic']), ('Epic shards ×3', c['shards_epic'].split(' ')[0]), ('Summon Crystal', c['crystal'].split(' ')[0])]
    od = ''.join(f'<div class="card" style="flex:1;padding:6px 9px;display:flex;flex-direction:column;gap:2px"><span class="lab">{a}</span><b class="num">{esc(b)}</b></div>' for a, b in odds)
    src = ''.join(f'<tr><td style="white-space:nowrap"><b>{esc(a)}</b></td><td>{esc(b)}</td><td>{esc(cnd)}</td></tr>' for a, b, cnd in PD['econ']['sources'])
    shop = panel('Fantomon Chest and weekly shops', f'<div style="display:flex;gap:10px;align-items:center">{frame("items/107", "Purple", "Bond Trinket", 36)}<span class="sm">One Bond Trinket per chest pull. Odds per pull:</span></div>'
                 f'<div style="display:flex;gap:8px">{od}</div><table class="tbl"><thead><tr><th>Shop</th><th>What</th><th>Opens at</th></tr></thead><tbody>{src}</tbody></table>', diamonds=False)
    main = (f'<div class="ph1"><h1>Pets</h1><div class="tabs" role="tablist"><button role="tab">Tiers &amp; lineup</button><button class="on" role="tab">Unlocks &amp; investment</button></div>'
            f'<span class="sub">Where each pet comes from, and what to feed first</span></div>'
            f'<div class="row" style="flex:1"><div class="col" style="flex:1">{sched}</div><div class="col" style="flex:0 0 560px">{order}{shop}</div></div>')
    return shell('Pets', theme, main, ctx=ctxbar(cls=None, mode=None), note='Pets · unlocks and investment')

L, D = '', 'dk'
ROWS = [('Pets', [
    ('Pets_Tiers_L.dc.html', 'Pets · tiers and lineup · light', lambda: tier_view(L), 1440, 900),
    ('Pets_Tiers_D.dc.html', 'Pets · tiers and lineup · dark', lambda: tier_view(D), 1440, 900),
    ('Pets_Invest_L.dc.html', 'Pets · unlocks and investment · light', lambda: invest_view(L), 1440, 900),
    ('Pets_Invest_D.dc.html', 'Pets · unlocks and investment · dark', lambda: invest_view(D), 1440, 900)])]
