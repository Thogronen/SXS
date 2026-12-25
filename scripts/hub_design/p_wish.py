import released
import json
from math import comb
from core import *

AG = json.load(open(released.path('sim_port/data/aeonic_gacha.json'), encoding='utf-8'))

def wd(gt):
    return q('select drop_category, quality_or_item, count, effective_prob_pct, ev_shards_per_wish from decoded_wish_drop_tables where gacha_type=?', gt)

def binom(n, p, k):
    return comb(n, k) * p ** k * (1 - p) ** (n - k)

def wish_view(theme):
    rows = wd('Skill')
    qmap = {'Blue': 'Rare', 'Purple': 'Epic', 'Orange': 'Legendary', 'White': 'Common'}
    trs = ''
    ev = 0
    for cat, ql, cnt, p, e in rows:
        ev += e
        what = f'{qmap[ql]} Technique or Charm' if cat == 'Skill' else f'{cnt} Common shards'
        trs += f'<tr><td><span style="display:inline-flex;align-items:center;gap:8px"><i style="width:10px;height:10px;border-radius:3px;background:var(--{QCLS[ql]})"></i>{what}</span></td><td><b>{p:.2f}%</b></td><td>{e:.2f}</td></tr>'
    odds = (f'<table class="tbl"><thead><tr><th>Result</th><th>Chance</th><th>Shards per wish</th></tr></thead><tbody>{trs}'
            f'<tr><td><b>Expected per wish</b></td><td></td><td><b>{ev:.2f}</b></td></tr></tbody></table>'
            '<div class="xs">Shard value: Rare 10, Epic 30, Legendary 90 (whole skills counted as shards). Stellatie and Covenite use the same odds table.</div>')
    cur = (f'<div style="display:flex;gap:10px">'
           + ''.join(f'<div class="card" style="flex:1;display:flex;gap:10px;align-items:center;padding:9px 11px;{"box-shadow:inset 0 0 0 2px var(--selRing),0 2px 0 var(--lip);" if k == 0 else ""}">{frame("items/" + str(i), qq, n, 46)}'
                     f'<div class="col" style="gap:1px"><b style="font:800 14px \'M PLUS Rounded 1c\'">{n}</b><span class="xs">{d}</span></div></div>'
                     for k, (i, qq, n, d) in enumerate([(110, 'Purple', 'Stellatie', 'Skill Wish'), (118, 'Orange', 'Covenite', 'Senior Skill Wish')]))
           + '</div>')
    left = panel('Skill wishes', cur + odds, lab='odds from game tables')
    n = 50; pL = 0.0241
    P = [binom(n, pL, k) for k in range(4)] + [1 - sum(binom(n, pL, k) for k in range(4))]
    dist = ''.join(f'<div style="flex:1;display:flex;flex-direction:column;align-items:center;gap:4px"><span class="xs" style="color:var(--ink)">{P[k] * 100:.0f}%</span>'
                   f'<div style="width:100%;height:{int(120 * P[k] / 0.37)}px;border-radius:6px 6px 2px 2px;background:{"linear-gradient(var(--lime1),var(--lime2))" if k else "var(--chip)"};box-shadow:inset 0 -2px 0 {"var(--limeLip)" if k else "transparent"}"></div>'
                   f'<span class="xs">{k}{"+" if k == 4 else ""}</span></div>' for k in range(5))
    exp = ''.join(f'<div class="card" style="flex:1;padding:8px 10px;display:flex;flex-direction:column;gap:1px"><span class="lab">{a}</span><b class="num" style="font-size:18px">{b}</b></div>'
                  for a, b in [('Rare', f'{n * .24:.1f}'), ('Epic', f'{n * .079:.1f}'), ('Legendary', f'{n * pL:.1f}'), ('Shards', f'{n * ev:.0f}')])
    atleast = (1 - (1 - pL) ** n) * 100
    sim = (f'<div style="display:flex;gap:12px;align-items:center"><span class="lab">Wishes</span><span class="stp"><button aria-label="Fewer">−</button><b>{n}</b><button aria-label="More">+</button></span>'
           f'<span class="chip">10</span><span class="chip on">50</span><span class="chip">100</span><span class="chip">200</span></div>'
           f'{sh("Expected from " + str(n) + " wishes")}<div style="display:flex;gap:8px">{exp}</div>'
           f'{sh("Legendary skills in " + str(n) + " wishes", "chance of each count")}<div style="display:flex;gap:10px;align-items:flex-end;height:170px">{dist}</div>'
           f'<div class="card" style="padding:9px 12px;display:flex;gap:10px;align-items:center"><b style="font:900 24px \'M PLUS Rounded 1c\'" class="good">{atleast:.0f}%</b>'
           f'<span class="sm">chance of at least one Legendary Technique or Charm in {n} wishes.</span></div>')
    mid = panel('Wish planner', sim, diamonds=False, lab='Stellatie')
    other = [(107, 'Purple', 'Bond Trinket', 'Fantomon Chest', 'Legendary pet 1.96% · Epic pet 6.37%', 'Pets'),
             (3, 'Blue', 'Affection Token', 'Friendship wish', 'Stellatie 1.6% · Destiny Fruit 8.0%', None),
             (301, 'Blue', 'Rare Auroral Badge', 'Aeonic Gacha', 'Rare relic 12.46% · shards 73.55%', 'Aeonic tab')]
    oc = ''.join(f'<div class="card" style="display:flex;gap:10px;align-items:center;padding:8px 10px">{frame("items/" + str(i), qq, n, 42)}<div class="col" style="gap:1px;flex:1">'
                 f'<b style="font:800 13.5px \'M PLUS Rounded 1c\'">{t}</b><span class="xs">{n}</span><span class="sm">{d}</span></div>{f"<a class=lnk href=#>{l} →</a>" if l else ""}</div>' for i, qq, n, t, d, l in other)
    right = panel('Other gachas', oc, diamonds=False)
    main = (f'<div class="ph1"><h1>Wishes &amp; Gachas</h1><div class="tabs" role="tablist"><button class="on" role="tab">Skill wishes</button><button role="tab">Aeonic Gacha</button></div>'
            f'<span class="sub">Odds, expected results and what a number of pulls gets you</span></div>'
            f'<div class="row" style="flex:1"><div class="col" style="flex:0 0 470px">{left}</div><div class="col" style="flex:1">{mid}</div><div class="col" style="flex:0 0 330px">{right}</div></div>')
    return shell('Wishes & Gachas', theme, main, ctx=ctxbar(cls=None, mode=None), note='Wishes · skill wishes')

def aeonic_view(theme):
    bad = [(301, 'Blue', 'Rare Auroral Badge', 'BlueTreasure'), (302, 'Purple', 'Epic Auroral Badge', 'PurpleTreasure'), (303, 'Orange', 'Legendary Auroral Badge', 'OrangeTreasure'),
           (304, 'Gold', 'Mythic Auroral Badge', 'GoldTreasure'), (311, 'Purple', 'Auroral Elemental Badge', 'FireTreasure')]
    trs = ''
    for i, qq, n, gt in bad:
        bp = AG['badge_probs'][gt]
        whole = ' · '.join(f'{QNAME[k]} {v * 100:.2f}%' for k, v in bp['Treasure'].items())
        sh_ = ' · '.join(f'{QNAME[k]} {v * 100:.2f}%' for k, v in bp.get('TreasurePiece', {}).items()) or '—'
        trs += f'<tr><td><div style="display:flex;gap:8px;align-items:center">{frame("items/" + str(i), qq, n, 34)}<b>{n}</b></div></td><td>{whole}</td><td>{sh_}</td></tr>'
    odds = panel('Badge odds', f'<table class="tbl"><thead><tr><th>Badge</th><th>Whole relic</th><th>Relic shards</th></tr></thead><tbody>{trs}</tbody></table>'
                 '<div class="xs">Elemental badge: one element pool per badge (Fire shown; the other four are the same).</div>', lab='per pull')
    pools = ''
    for isl in ISLANDS:
        ps = [p for p in AG['pools'] if p['island'] == isl]
        cur = isl == 'Aqualis'
        names = ''.join(f'<div class="col" style="gap:0"><span class="sm">{esc(p["name"])}</span><span class="xs">{p["total_relics"]} relics · {p["sets_total"]} sets</span></div>' for p in ps)
        st = 'box-shadow:inset 0 0 0 2px var(--selRing),0 2px 0 var(--lip);background:var(--sel);' if cur else ''
        pools += f'<div class="card" style="padding:7px 10px;{st}"><div style="display:flex;gap:8px;align-items:center"><b style="font:800 13px \'M PLUS Rounded 1c\';flex:1">{isl}</b>{"<span class=xs>current</span>" if cur else ""}</div>{names}</div>'
    pb = panel('Pools by island', f'<div class="g" style="grid-template-columns:repeat(4,minmax(0,1fr));gap:7px">{pools}</div>', diamonds=False, lab='17 pools')
    owned, total = 26, 70
    pct = owned / total
    rate_here = 0.1358 * (1 - pct); rate_next = 0.1358
    bar = lambda lab, v, mx, cls='': (f'<div class="col" style="gap:3px"><div style="display:flex;justify-content:space-between" class="sm"><span>{lab}</span><b class="num" style="font-size:13px">{v:.3f}</b></div>'
                                      f'<div class="pbar" style="height:12px"><i style="width:{int(100 * v / mx)}%;{cls}"></i></div></div>')
    pvs = (f'<div style="display:flex;gap:14px;align-items:center">{dish_free_ring(pct)}<div class="col" style="gap:2px"><span class="lab">Ukiyo Tales owned</span><b style="font:900 22px \'M PLUS Rounded 1c\'">{owned} of {total}</b>'
           f'<span class="xs">from your Relics page</span></div></div>'
           + sh('New whole relics per Rare or Epic badge')
           + bar('Pull now in Ukiyo Tales (Aqualis)', rate_here, 0.14) + bar('Save for Celestial Crafts (Loong Haven, fresh pool)', rate_next, 0.14)
           + f'<div class="card" style="padding:10px 12px;display:flex;gap:10px;align-items:center"><span class="t tB" style="min-width:auto;padding:0 10px;height:30px;font-size:13px">Pull</span>'
             f'<span class="sm">At {pct * 100:.0f}% owned a badge here still gives {rate_here / rate_next * 100:.0f}% of a fresh pool. Keep pulling Rare and Epic badges until about 50 to 65% owned, then save for the next island.</span></div>'
           + '<div class="xs">New relics per pull fall in a straight line with the share you already own (game-table odds).</div>')
    right = panel('Pull or save', pvs, lab='Rare and Epic badges')
    main = (f'<div class="ph1"><h1>Wishes &amp; Gachas</h1><div class="tabs" role="tablist"><button role="tab">Skill wishes</button><button class="on" role="tab">Aeonic Gacha</button></div>'
            f'<span class="sub">Relic badges: odds, pools per island, and whether to pull now</span></div>'
            f'<div class="row" style="flex:1;min-height:0"><div class="col" style="flex:1">{odds}{pb}</div><div class="col" style="flex:0 0 480px">{right}</div></div>')
    return shell('Wishes & Gachas', theme, main, ctx=ctxbar(cls=None, mode=None), note='Wishes · Aeonic Gacha')

def dish_free_ring(p, size=74):
    import math
    r = size / 2 - 6; c = size / 2; a = 2 * math.pi * r
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 {size} {size}" aria-hidden="true"><circle cx="{c}" cy="{c}" r="{r}" fill="none" stroke="var(--ringOff)" stroke-width="9"/>'
            f'<circle cx="{c}" cy="{c}" r="{r}" fill="none" stroke="var(--ringOn)" stroke-width="9" stroke-dasharray="{a * p:.1f} {a:.1f}" transform="rotate(-90 {c} {c})" stroke-linecap="round"/>'
            f'<text x="{c}" y="{c + 5}" text-anchor="middle" style="font:900 15px \'M PLUS Rounded 1c\';fill:var(--ink)">{p * 100:.0f}%</text></svg>')

L, D = '', 'dk'
ROWS = [('Wishes & Gachas', [
    ('Wishes_Skill_L.dc.html', 'Wishes · skill wishes · light', lambda: wish_view(L), 1440, 900),
    ('Wishes_Skill_D.dc.html', 'Wishes · skill wishes · dark', lambda: wish_view(D), 1440, 900),
    ('Wishes_Aeonic_L.dc.html', 'Wishes · Aeonic Gacha · light', lambda: aeonic_view(L), 1440, 900),
    ('Wishes_Aeonic_D.dc.html', 'Wishes · Aeonic Gacha · dark', lambda: aeonic_view(D), 1440, 900)])]
