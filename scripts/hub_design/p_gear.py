import released
import json
from core import *

GC = json.load(open(released.path('sim_port/data/gear_curves.json'), encoding='utf-8'))
RANKS = {'Silver': 'Expert', 'Gold': 'Champion', 'Saint': 'Master', 'Legend': 'Paragon', 'Angel': 'Saint', 'Godtouched1': 'Ethereal I'}
REC = {'Repression': '2-piece pick', 'Divination': '4-piece pick', 'Scorch': '4-piece alt'}
LOAD = [('Main', 20600, 90), ('Off-Hand', 25000, 88), ('Helmet', 22100, 90), ('Armor', 22600, 86), ('Boots', 23100, 90)]

def suits():
    out = []
    for sid, name, ranks, b2, b4 in q('select suit_id, name, ranks, bonus2_desc, bonus4_desc from decoded_equip_suits'):
        if name == 'DNT': continue
        icon = q('select raw_icon from decoded_equip_suit_skills where suit_id=?', sid)
        ic = icon[0][0].split('skill_')[-1] if icon and icon[0][0] else None
        if ic and not os.path.exists(os.path.join(ICONS, 'items', ic + '.png')): ic = None
        rk = [RANKS.get(r.strip(), r.strip()) for r in ranks.split(',')]
        out.append((sid, name, rk, b2, b4, ic))
    return out

def clean(t, n=95):
    t = t.replace('**', '')
    import re
    t = re.sub(r'\s*\(\d+\)', '', t)
    t = re.sub(r'\{[^}]*\}', '…', t)
    return t if len(t) <= n else t[:n - 1].rsplit(' ', 1)[0] + '…'

def set_card(s, hl=None):
    sid, name, rk, b2, b4, ic = s
    icon = frame('items/' + ic, 'Orange', name, 44) if ic else frame('equipment/22100', 'Gold', name, 44)
    tag = f'<span class="chip on" style="height:22px;font-size:11px">{hl}</span>' if hl else ''
    sel = 'box-shadow:inset 0 0 0 2px var(--selRing),0 2px 0 var(--lip);' if hl else ''
    return (f'<div class="card" style="padding:9px 11px;display:flex;flex-direction:column;gap:6px;{sel}"><div style="display:flex;gap:9px;align-items:center">{icon}'
            f'<div class="col" style="gap:1px;flex:1;min-width:0"><b style="font:800 14px \'M PLUS Rounded 1c\'">{esc(name)}</b><span class="xs">{" · ".join(rk)}</span></div>{tag}</div>'
            f'<div class="sm"><b class="good" style="font:800 11.5px \'M PLUS Rounded 1c\'">2 pc</b> {esc(clean(b2, 60))}</div>'
            f'<div class="sm"><b class="good" style="font:800 11.5px \'M PLUS Rounded 1c\'">4 pc</b> {esc(clean(b4))}</div></div>')

def piece(slot, iid, lv, size=52):
    nm = item_name(iid)
    return (f'<div class="card" style="display:flex;gap:10px;align-items:center;padding:7px 10px">{frame("equipment/" + str(iid), "Gold", nm, size)}'
            f'<div class="col" style="gap:1px;flex:1"><span class="lab">{slot}</span><b style="font:800 13.5px \'M PLUS Rounded 1c\'">{esc(nm)}</b><span class="xs">Mythic · level {lv}</span></div></div>')

def sets_view(theme):
    S = suits()
    show = [s for s in S if any(r in ('Expert', 'Champion', 'Paragon') for r in s[2])]
    show.sort(key=lambda s: (0 if s[1] in REC else 1, s[0]))
    cards = ''.join(set_card(s, REC.get(s[1])) for s in show[:12])
    chips = ('<div style="display:flex;gap:6px;align-items:center"><span class="lab">Rank tier</span><span class="chip on">Expert</span><span class="chip on">Champion</span><span class="chip">Master</span>'
             '<span class="chip on">Paragon</span><span class="chip">Saint</span><span class="chip">Ethereal I</span><span style="width:10px"></span><span class="chip on">Picks for my kit first</span></div>')
    left = panel('Equipment sets', chips + f'<div class="g" style="grid-template-columns:repeat(3,minmax(0,1fr))">{cards}</div>',
                 lab=f'{len(S)} sets · 2-piece and 4-piece bonuses', right=f'<span class="lab">{len(show)} match · 12 shown</span>')
    load = ''.join(piece(*p) for p in LOAD)
    right = panel('Your loadout', load + '<div class="sm">Set roll: each piece can drop with one of two sets. Kit pick for Sorcerer · Fire: 2-piece Repression, 4-piece Divination or Scorch.</div>'
                  '<a class="db" href="#" style="height:34px">Upgrade priority →</a>', diamonds=True, lab='from your profile')
    main = (f'<div class="ph1"><h1>Gear</h1><div class="tabs" role="tablist"><button class="on" role="tab">Sets</button><button role="tab">Upgrade priority</button></div>'
            f'<span class="sub">Set bonuses by rank tier; your kit&#39;s picks first</span></div>'
            f'<div class="row" style="flex:1"><div class="col" style="flex:1">{left}</div><div class="col" style="flex:0 0 360px">{right}</div></div>')
    return shell('Gear', theme, main, ctx=ctxbar(mode=None), note='Gear · sets')

def cost(lv):
    return GC['upgrade_costs'].get(str(lv), {})

def upgrade_view(theme):
    curve = GC['curves']['1000']
    rows = []
    for slot, iid, lv in LOAD:
        c = cost(lv); gain = (curve[str(lv + 1)]['Attack'] - curve[str(lv)]['Attack']) / curve[str(lv)]['Attack'] * 100
        ore = c.get('41300', 0)
        rows.append((gain / max(ore, 1) * 1000, slot, iid, lv, c, gain))
    rows.sort(reverse=True)
    body = ''
    for k, (eff, slot, iid, lv, c, gain) in enumerate(rows):
        nm = item_name(iid)
        body += (f'<tr class="{"me" if k == 0 else ""}"><td><b>{k + 1}</b></td><td><div style="display:flex;gap:8px;align-items:center">{frame("equipment/" + str(iid), "Gold", nm, 38)}<div class="col" style="gap:0"><b>{esc(nm)}</b><span class="xs">{slot}</span></div></div></td>'
                 f'<td>{lv} → {lv + 1}</td><td><b>{c.get("41300", 0):,}</b></td><td>{c.get("41301", 0):,}</td><td>{c.get("1", 0):,}</td><td class="good"><b>+{gain:.2f}%</b></td></tr>')
    ic = lambda i, n: f'<span style="display:inline-flex;align-items:center;gap:5px">{frame("items/" + str(i), "Blue" if i == 41301 else "White", n, 22)}{n}</span>'
    tbl = (f'<table class="tbl"><thead><tr><th>#</th><th>Piece</th><th>Level</th><th>{ic(41300, "Raw Ore")}</th><th>{ic(41301, "Refined Ore")}</th><th>{ic(1, "Rolla")}</th><th>Main stat</th></tr></thead><tbody>{body}</tbody></table>'
           '<div class="xs">Order = main-stat gain per 1,000 Raw Ore for the next level. Costs and stat curve from game tables.</div>')
    left = panel('Upgrade priority', tbl, lab='next level, cheapest gain first')
    # keep up with EXP level
    caps = [('Expert I', 80), ('Expert II', 90), ('Expert III', 100)]
    ms = ''
    for name, cap in caps:
        tot = {'41300': 0, '41301': 0, '1': 0}
        for _, _, lv in LOAD:
            for l in range(lv, cap):
                for kk in tot: tot[kk] += cost(l).get(kk, 0)
        done = all(lv >= cap for _, _, lv in LOAD)
        st = '<span class="chip on" style="height:24px">reached</span>' if done else ''
        ms += (f'<div class="card" style="flex:1;padding:10px 12px;display:flex;flex-direction:column;gap:5px"><div style="display:flex;align-items:center;gap:8px"><b style="font:800 14.5px \'M PLUS Rounded 1c\';flex:1">Gear to {cap}</b>{st}</div>'
               f'<span class="xs">level cap at {name}</span><div class="sm">Raw Ore <b class="num" style="font-size:13px">{tot["41300"]:,}</b></div><div class="sm">Refined Ore <b class="num" style="font-size:13px">{tot["41301"]:,}</b></div>'
               f'<div class="sm">Rolla <b class="num" style="font-size:13px">{tot["1"]:,}</b></div></div>')
    keep = panel('Keep up with your level', f'<div style="display:flex;gap:10px">{ms}</div><div class="xs">Cost to raise all five pieces to each Aqualis level cap from their current levels.</div>', diamonds=False)
    # resonance
    at90 = sum(1 for _, _, lv in LOAD if lv >= 90)
    res = (f'<div style="display:flex;gap:16px;align-items:center"><div class="col" style="gap:0"><span class="lab">Resonance</span><b style="font:900 30px \'M PLUS Rounded 1c\'">17</b></div>'
           f'<div class="col" style="gap:5px;flex:1"><div style="display:flex;justify-content:space-between" class="xs"><span>Level 18 needs all 5 pieces at 90</span><span>{at90} of 5</span></div>'
           f'<div class="pbar"><i style="width:{at90 * 20}%"></i></div><span class="sm">Next: Base ATK +2%. Raise Off-Hand and Armor to 90.</span></div></div>')
    resp = panel('Resonance', res, diamonds=False)
    lad = ''
    for slot, iid, lv in LOAD:
        w = (lv - 70) / 30 * 100
        lad += (f'<div style="display:flex;gap:10px;align-items:center">{frame("equipment/" + str(iid), "Gold", item_name(iid), 34)}<span class="sm" style="width:64px">{slot}</span>'
                f'<div style="flex:1;position:relative;height:14px;border-radius:999px;background:var(--chip)"><i style="position:absolute;left:0;top:0;bottom:0;width:{w:.0f}%;border-radius:999px;background:linear-gradient(var(--lime1),var(--lime2));box-shadow:inset 0 -2px 0 var(--limeLip)"></i>'
                + ''.join(f'<i style="position:absolute;left:{(c - 70) / 30 * 100:.0f}%;top:-4px;bottom:-4px;width:2px;background:var(--ink);opacity:.5"></i>' for c in (80, 90)) +
                f'</div><b class="num" style="width:28px;text-align:right">{lv}</b></div>')
    axis = '<div style="display:flex;justify-content:space-between;margin-left:118px;margin-right:38px" class="xs"><span>70</span><span>80</span><span>90</span><span>100</span></div>'
    ladder = panel('Pieces against level caps', lad + axis + '<div class="xs">Marks at 80 and 90 are the Expert I and II caps; 100 is Expert III.</div>', diamonds=False)
    main = (f'<div class="ph1"><h1>Gear</h1><div class="tabs" role="tablist"><button role="tab">Sets</button><button class="on" role="tab">Upgrade priority</button></div>'
            f'<span class="sub">What to level next, and what it costs to keep gear at your level cap</span></div>'
            f'<div class="row" style="flex:1"><div class="col" style="flex:1">{left}{resp}</div><div class="col" style="flex:0 0 520px">{keep}{ladder}</div></div>')
    return shell('Gear', theme, main, ctx=ctxbar(mode=None), note='Gear · upgrade priority')

L, D = '', 'dk'
ROWS = [('Gear', [
    ('Gear_Sets_L.dc.html', 'Gear · sets · light', lambda: sets_view(L), 1440, 900),
    ('Gear_Sets_D.dc.html', 'Gear · sets · dark', lambda: sets_view(D), 1440, 900),
    ('Gear_Upgrade_L.dc.html', 'Gear · upgrade priority · light', lambda: upgrade_view(L), 1440, 900),
    ('Gear_Upgrade_D.dc.html', 'Gear · upgrade priority · dark', lambda: upgrade_view(D), 1440, 900)])]
