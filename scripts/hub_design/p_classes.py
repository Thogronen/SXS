from core import *

KITS = [('Sorcerer_Fire', 'Sorcerer', 'Shushi', 'Fire'), ('Sorcerer_Light', 'Sorcerer', 'Shushi', 'Light'), ('Sage_Summon', 'Sage', 'Xianzhe', 'Summon'),
        ('Sage_Debuff', 'Sage', 'Xianzhe', 'Debuff'), ('Sage_Healer', 'Sage', 'Xianzhe', 'Healer'), ('Duelist', 'Duelist', 'Doushi', ''), ('Knight', 'Knight', 'Huwei', '')]
SKILL_IDS = {'Blazing Fire Ring': 10031, 'Fireball': 10028, 'Fiery Star Trail': 10034, 'Flame Jet': 10072}
RANK_TIER = {'Norank': 'No Rank', 'Blackiron': 'Apprentice', 'Bronze': 'Elite', 'Silver': 'Expert', 'Gold': 'Champion', 'Saint': 'Master', 'Legend': 'Paragon', 'Angel': 'Saint', 'Godtouched': 'Ethereal'}
SUIT_IDS = {}

def tiers(region):
    d = {}
    for k, s, t, dps, pct in q('select kit_key, scenario, tier, dps, pct_vs_avg from decoded_class_region_tiers where region_id=?', region):
        d[(k, s)] = (t, dps, pct)
    return d

def cell(t, dps, pct, on):
    a = f'<span class="xs">{pct:+.1f}% vs avg</span>' if dps != 3000 else ASSUMED
    st = 'background:var(--sel);' if on else ''
    return f'<td style="{st}"><div style="display:flex;align-items:center;gap:8px">{tier(t, 32)}{a}</div></td>'

def kit_label(cls, f, kit, size=34):
    k = f'<span class="xs">{kit} kit</span>' if kit else '<span class="xs">one kit</span>'
    return f'<div style="display:flex;align-items:center;gap:9px">{class_disc(f, size, cls)}<div class="col" style="gap:0"><b style="font:800 14px \'M PLUS Rounded 1c\'">{cls}</b>{k}</div></div>'

def tier_board(theme):
    T = tiers(2); mode = 'Packs'
    head = ''.join(f'<th style="{"background:var(--bar);color:var(--lime1);border-radius:10px 10px 0 0" if k == mode else ""}">{v}</th>' for k, v in MODES)
    body = ''
    for key, cls, f, kit in KITS:
        me = key == 'Sorcerer_Fire'
        cells = ''.join(cell(*T[(key, k)], k == mode) for k, v in MODES)
        body += f'<tr class="{"me" if me else ""}"><td>{kit_label(cls, f, kit)}</td>{cells}</tr>'
    tbl = f'<table class="tbl" style="font-size:13px"><thead><tr><th>Class · kit</th>{head}</tr></thead><tbody>{body}</tbody></table>'
    note = ('<div class="xs">Mage and Warrior are the two starting classes: Mage promotes to Sorcerer or Sage, Warrior to Duelist or Knight (class level 18). '
            'Kits are variants of a promoted class: the hub stores class + optional kit.</div>')
    # across islands for the selected kit
    isl = ''
    for r in range(8):
        t, dps, pct = tiers(r)[('Sorcerer_Fire', 'Packs')]
        cur = 'box-shadow:inset 0 0 0 2px var(--selRing);background:var(--sel);' if r == 2 else ''
        isl += f'<div class="card" style="flex:1;display:flex;flex-direction:column;align-items:center;gap:4px;padding:8px 4px;{cur}">{tier(t, 30)}<b style="font:800 12px \'M PLUS Rounded 1c\'">{ISLANDS[r]}</b><span class="xs">{r + 1}</span></div>'
    left = panel('Tier board', tbl + note, lab='Aqualis · all kits × modes', right='<span class="lab">sorted by kit</span>') + panel('Sorcerer · Fire across islands', f'<div style="display:flex;gap:6px">{isl}</div>', diamonds=False, lab='Packs')
    # right: kit detail
    skills, suit, prio = q("select skills_desc, suit_rec, stat_priority from decoded_class_region_tiers where region_id=2 and kit_key='Sorcerer_Fire' and scenario='Packs'")[0]
    sk = ''
    for n in skills.split(', '):
        i = SKILL_IDS[n]; qn = q('select quality from items where id=?', i)[0][0]
        sk += f'<div style="display:flex;flex-direction:column;align-items:center;gap:4px;width:76px;text-align:center">{frame("items/" + str(i), qn, n, 54)}<span class="xs" style="color:var(--ink)">{n}</span></div>'
    pr = ''.join(f'<div style="display:flex;gap:8px;align-items:baseline"><span class="t tB" style="min-width:20px;height:20px;font-size:11px;border-radius:6px;background:var(--bar);color:var(--lime1)">{k + 1}</span><span class="sm">{esc(p)}</span></div>' for k, p in enumerate(prio.split(' > ')))
    suits = suit.replace('2pc ', '').replace('4pc ', '').split(' / ')
    sc = f'<div style="display:flex;gap:6px;flex-wrap:wrap"><span class="chip">2-piece · {suits[0]}</span><span class="chip on">4-piece · {suits[1]}</span></div>'
    links = '<div style="display:flex;gap:8px;flex-wrap:wrap"><a class="db" href="#" style="height:34px">Stat breakpoints →</a><a class="gb" href="#" style="height:34px">Relics for this kit</a><a class="gb" href="#" style="height:34px">Pets</a></div>'
    hero = (f'<div style="display:flex;align-items:center;gap:12px">{class_disc("Shushi", 54, "Sorcerer")}<div class="col" style="gap:2px;flex:1"><b style="font:900 20px \'M PLUS Rounded 1c\'">Sorcerer · Fire</b>'
            f'<span class="xs">Aqualis · Packs (map clear: packs + elites)</span></div>{tier("A", 48)}</div>'
            f'<div class="card" style="padding:8px 12px;display:flex;gap:16px"><div class="col" style="gap:0"><span class="lab">Sim DPS</span><b class="num">3,120</b></div><div class="col" style="gap:0"><span class="lab">vs kit average</span><b class="num good">+1.3%</b></div>'
            f'<div class="col" style="gap:0"><span class="lab">Bosses</span><span style="display:flex;gap:6px;align-items:center">{tier("C", 22)}{ASSUMED}</span></div></div>')
    right = panel('Your kit', hero + sh('Skills in the sim') + f'<div style="display:flex;gap:6px">{sk}</div>' + sh('Gear set') + sc + sh('Stat priority') + pr + links, diamonds=True, lab='from your profile')
    main = (f'<div class="ph1"><h1>Classes</h1><div class="tabs" role="tablist"><button class="on" role="tab">Tier board</button><button role="tab">Stat breakpoints</button></div>'
            f'<span class="sub">Tiers from fight sims per island and mode. Cells without a real sim result are marked assumed.</span></div>'
            f'<div class="row" style="flex:1"><div class="col" style="flex:1">{left}</div><div class="col" style="flex:0 0 400px">{right}</div></div>')
    return shell('Classes', theme, main, note='Classes · tier board')

def breakpoints(theme):
    rows = q("select stage_tier, level_min, level_max, enemy_crit_avoid_pct, enemy_block_pct, target_crit_pct, target_block_pierce_pct from decoded_stage_stat_targets where class_line='Sorcerer' order by level_min, level_max")
    body = ''
    for st, lo, hi, eca, eb, tc, tbp in rows:
        me = st == 'Silver' and lo == 70
        name = RANK_TIER[st]
        body += (f'<tr class="{"me" if me else ""}"><td><b>{name}</b>{" <span class=\"xs\">(current)</span>" if me else ""}</td><td>{lo} to {hi}</td><td>{eca:.2f}%</td><td>{eb:.2f}%</td>'
                 f'<td><b>{tc:.2f}%</b></td><td><b>{tbp:.2f}%</b></td></tr>')
    tbl = (f'<table class="tbl"><thead><tr><th>Rank tier</th><th>Levels</th><th>Enemy Crit RES</th><th>Enemy Block</th><th>Crit you need</th><th>Block Pierce you need</th></tr></thead><tbody>{body}</tbody></table>'
           '<div class="xs">Crit you need = 95% + enemy Crit RES (100% effective crit). Block Pierce you need = enemy Block. Sorcerer line shown; switch class in the bar above.</div>')
    left = panel('Stage-by-stage breakpoints', tbl, lab='Sorcerer · all rank tiers')
    # drop cards
    sk = [(10051, 'Boiling Bloodlust', 'Crit Rate +30%', 'Drop once gear Crit reaches 99.57% on Expert.', 'keep'),
          (10500, 'Insightful Eye', 'Crit Rate +12%', 'Drop with Boiling Bloodlust: same 99.57% target.', 'keep'),
          (10510, 'Feline Dance', 'SPD', 'Drop if you still reach your even-turn SPD step without it.', 'check'),
          (10520, 'Heart of Flame', 'Fire DMG +100%', 'Keep while your kit is Fire.', 'keep'),
          (10507, 'Block Awareness', 'Block +12%', 'Knight only: drop once gear Block reaches 100% + enemy Block RES.', 'drop'),
          (10514, 'Healing Mastery', 'Healing +50.4%', 'Sage: swap out above the +500% healing soft cap.', 'drop')]
    cards = ''
    for i, n, eff, rule, st in sk:
        qn = q('select quality from items where id=?', i)[0][0]
        lab = {'keep': ('Keep for now', 'good'), 'check': ('Check SPD', 'mut'), 'drop': ('Not for this kit', 'bad')}[st]
        cards += (f'<div class="card" style="display:flex;gap:10px;align-items:center;padding:8px 10px">{frame("items/" + str(i), qn, n, 46)}'
                  f'<div class="col" style="gap:2px;flex:1"><div style="display:flex;gap:8px;align-items:baseline"><b style="font:800 14px \'M PLUS Rounded 1c\'">{n}</b><span class="xs">{eff}</span></div>'
                  f'<span class="sm">{rule}</span></div><span class="chip" style="height:24px;font-size:11.5px"><span class="{lab[1]}">{lab[0]}</span></span></div>')
    right = panel('When to drop stat skills', cards + '<div class="xs">Uses the Expert row (Aqualis, levels 70 to 100) for the selected class and kit.</div>', diamonds=False)
    main = (f'<div class="ph1"><h1>Classes</h1><div class="tabs" role="tablist"><button role="tab">Tier board</button><button class="on" role="tab">Stat breakpoints</button></div>'
            f'<span class="sub">What each rank tier asks of your gear, and when a stat skill stops paying off</span></div>'
            f'<div class="row" style="flex:1"><div class="col" style="flex:1">{left}</div><div class="col" style="flex:0 0 470px">{right}</div></div>')
    return shell('Classes', theme, main, ctx=ctxbar(mode=None), note='Classes · stat breakpoints')

def mobile(theme):
    T = tiers(2)
    cards = ''
    for key, cls, f, kit in KITS:
        me = key == 'Sorcerer_Fire'
        ts = ''.join(f'<div style="display:flex;flex-direction:column;align-items:center;gap:2px">{tier(T[(key, k)][0], 28)}<span class="xs" style="font-size:10.5px">{v}</span></div>' for k, v in MODES)
        sel = 'box-shadow:inset 0 0 0 2px var(--selRing);background:var(--sel);' if me else ''
        cards += f'<div class="card" style="display:flex;align-items:center;gap:8px;padding:7px 10px;{sel}"><div style="flex:1">{kit_label(cls, f, kit, 30)}</div>{ts}</div>'
    nav = ''.join(f'<a href="#" style="padding:7px 12px;border-radius:999px;font:700 13px \'M PLUS Rounded 1c\';white-space:nowrap;{"background:linear-gradient(var(--lime1),var(--lime2));color:#262626" if n == "Classes" else "color:var(--barInk);opacity:.85"}">{esc(n)}</a>' for n in NAV)
    ctx = ''.join(f'<button class="chip" style="height:34px;flex:1;justify-content:center">{a}<span class="mut">▾</span></button>' for a in [f'<span class="lab">Isl</span>Aqualis', f'{class_disc("Shushi", 22, "Sorcerer")}Fire', 'Packs'])
    return (f'<div class="R {theme}" style="width:390px;height:844px">'
            f'<header class="top" style="height:52px;padding:0 10px 0 14px;gap:8px"><div class="brand" style="flex:1"><i></i>SxS Hub</div><span class="ts"><span class="sw" style="width:40px"><span class="kn"></span></span></span>{class_disc("Shushi", 34, "Profile")}</header>'
            f'<nav style="background:var(--bar);display:flex;gap:2px;padding:0 8px 8px;overflow:hidden" aria-label="Pages">{nav}</nav>'
            f'<div style="display:flex;gap:6px;padding:10px 12px;border-bottom:1px solid var(--line)">{ctx}</div>'
            f'<div style="padding:12px;display:flex;flex-direction:column;gap:8px"><div style="display:flex;align-items:center;justify-content:space-between"><h1 style="margin:0;font:900 22px \'M PLUS Rounded 1c\'">Classes</h1>'
            f'<div class="tabs"><button class="on">Tiers</button><button>Breakpoints</button></div></div><span class="xs">Aqualis · each kit across the four modes. Tap a kit for its skills, set and stat order.</span>{cards}</div></div>')

L, D = '', 'dk'
ROWS = [('Classes', [
    ('Classes_Tiers_L.dc.html', 'Classes · tier board · light', lambda: tier_board(L), 1440, 900),
    ('Classes_Tiers_D.dc.html', 'Classes · tier board · dark', lambda: tier_board(D), 1440, 900),
    ('Classes_Breakpoints_L.dc.html', 'Classes · stat breakpoints · light', lambda: breakpoints(L), 1440, 900),
    ('Classes_Breakpoints_D.dc.html', 'Classes · stat breakpoints · dark', lambda: breakpoints(D), 1440, 900),
    ('Classes_M_L.dc.html', 'Classes · mobile light', lambda: mobile(L), 390, 844),
    ('Classes_M_D.dc.html', 'Classes · mobile dark', lambda: mobile(D), 390, 844)])]
