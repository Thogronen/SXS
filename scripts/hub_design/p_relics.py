import released
import json, glob
from core import *

RV = json.load(open(glob.glob(os.path.join(SXS, 'site/public/data/relic_values.*.json'))[0], encoding='utf-8'))
AG = json.load(open(released.path('sim_port/data/aeonic_gacha.json'), encoding='utf-8'))
REL = RV['relics']
STAT = {}
for line in open(released.path('data/game_names.csv'), encoding='utf-8-sig'):
    p = line.rstrip('\n').split(',')
    if p[0] == 'stat': STAT[p[1]] = p[2]
OWNED = {'61405', '61004', '61901', '61501', '62013', '62014', '62016', '61913', '61914'}

def ranked(region=2, mode='PvE', cls='Shushi'):
    v = RV['values'][str(region)][mode][cls]
    return sorted(v.items(), key=lambda kv: -kv[1][0])

def relic_cell(rid, size=56):
    r = REL[rid]; own = rid in OWNED
    badge = '<span style="position:absolute;left:-4px;top:-6px;background:var(--good);color:var(--card);font:800 10px/16px \'M PLUS Rounded 1c\';padding:0 5px;border-radius:999px">owned</span>' if own else ''
    dim = '' if own else ''
    return (f'<div style="position:relative;display:flex;flex-direction:column;align-items:center;gap:4px;width:84px;text-align:center;{dim}">{frame("relics/" + rid, r["quality"], r["name"], size, el=r["element"])}{badge}'
            f'<span class="xs" style="color:var(--ink);line-height:1.15">{esc(r["name"])}</span></div>')

def tier_list(theme):
    rk = ranked()
    groups = [('S', rk[0:6]), ('A', rk[6:14]), ('B', rk[14:22]), ('C', rk[22:30])]
    rows = ''
    for t, items in groups:
        cells = ''.join(relic_cell(rid) for rid, _ in items)
        rows += f'<div class="card" style="display:flex;align-items:center;gap:10px;padding:8px 10px">{tier(t, 40)}<div style="display:flex;gap:4px;flex-wrap:wrap">{cells}</div></div>'
    chips = (f'<div style="display:flex;gap:6px;flex-wrap:wrap;align-items:center"><span class="chip on">All elements</span>'
             + ''.join(f'<span class="chip">{el_disc(e, 18)}{e}</span>' for e in ELEMENTS)
             + '<span style="width:8px"></span><span class="chip">Mythic</span><span class="chip">Legendary</span><span class="chip">Epic</span><span class="chip">Owned only</span></div>')
    left = panel('Relic tiers', chips + rows + f'<div class="xs">Ranked by score gain at 0 stars for Sorcerer on Aqualis (PvE). Score is a fight-model value {ASSUMED}. Tap a relic for its star curve.</div>',
                 lab='Sorcerer · Aqualis · PvE', right='<span class="lab">30 of 51 shown</span>')
    # best per element
    best = ''
    for e in ELEMENTS:
        rid, arr = next((rid, a) for rid, a in rk if REL[rid]['element'] == e)
        r = REL[rid]
        best += (f'<div class="card" style="display:flex;align-items:center;gap:10px;padding:5px 10px">{el_disc(e, 26)}{frame("relics/" + rid, r["quality"], r["name"], 44)}'
                 f'<div class="col" style="gap:1px;flex:1"><b style="font:800 13.5px \'M PLUS Rounded 1c\'">{esc(r["name"])}</b><span class="xs">{QNAME[r["quality"]]} · {e}</span></div><b class="num">+{arr[0]}</b></div>')
    # star curve of the selected relic
    rid = '61405'; arr = RV['values']['2']['PvE']['Shushi'][rid]; mx = max(arr)
    bars = ''.join(f'<div style="flex:1;display:flex;flex-direction:column;align-items:center;gap:3px"><span class="xs" style="color:var(--ink)">{v}</span>'
                   f'<div style="width:100%;height:{int(50 * v / mx)}px;border-radius:6px 6px 2px 2px;background:{"linear-gradient(var(--lime1),var(--lime2))" if k == 1 else "var(--chip)"};box-shadow:inset 0 -2px 0 {"var(--limeLip)" if k == 1 else "transparent"}"></div>'
                   f'<span class="xs">{k}★</span></div>' for k, v in enumerate(arr))
    sel = (f'<div style="display:flex;gap:10px;align-items:center">{frame("relics/" + rid, "Gold", "Everburn Throne", 50, el="Fire")}<div class="col" style="gap:1px;flex:1"><b style="font:800 15px \'M PLUS Rounded 1c\'">Everburn Throne</b>'
           f'<span class="xs">Mythic · Fire · owned at 0★ · next copy → 1★</span></div></div><div style="display:flex;gap:6px;align-items:flex-end;height:88px">{bars}</div>'
           f'<div class="xs">Each copy adds a star. Score per star {ASSUMED}</div>')
    right = panel('Best per element', best, diamonds=False) + panel('Selected relic', sel, diamonds=False, lab='star curve')
    main = (f'<div class="ph1"><h1>Relics</h1><div class="tabs" role="tablist"><button class="on" role="tab">Tier list</button><button role="tab">Sets</button></div>'
            f'<span class="sub">Arena uses the PvP values; the other three modes use PvE</span></div>'
            f'<div class="row" style="flex:1"><div class="col" style="flex:1">{left}</div><div class="col" style="flex:0 0 380px">{right}</div></div>')
    return shell('Relics', theme, main, ctx=ctxbar(kit='Fire', mode='Bosses'), note='Relics · tier list')

def sets_view(theme):
    pool = next(p for p in AG['pools'] if p['id'] == 31)
    ids = set(str(i) for i in pool['relic_ids'])
    svals = RV['sets']['2']['PvE']['Shushi']
    cands = []
    for cid, tre, props, ptypes in q('select ClassId, Treasures, Props, PropTypes from TbTreasureSuitInfo'):
        tre = [str(t) for t in json.loads(tre)]
        if all(t in ids for t in tre) and str(cid) in svals:
            cands.append((svals[str(cid)][1], cid, tre, json.loads(ptypes)))
    cands.sort(reverse=True)
    own_ids = set(OWNED)
    for k, n in [(0, 3), (1, 2), (3, 4), (4, 3), (6, 1)]:
        own_ids |= set(cands[k][2][:n])
    cards = ''
    for k, (score, cid, tre, pt) in enumerate(cands[:8]):
        own = sum(t in own_ids for t in tre)
        sp = ''.join(f'<div style="position:relative;opacity:{1 if t in own_ids else .45}">{frame("relics/" + t, REL[t]["quality"], REL[t]["name"], 48, el=REL[t]["element"])}</div>' for t in tre)
        b = [STAT.get(x[0], x[0]) for x in pt]
        bon = ''.join(f'<div style="display:flex;justify-content:space-between" class="sm"><span class="mut">{l}</span><b style="font:800 12.5px \'M PLUS Rounded 1c\'">{s}</b></div>' for l, s in zip(['All 4 owned', 'All at 3★', 'All at max ★'], b))
        q0 = REL[tre[0]]['quality']
        sel = 'box-shadow:inset 0 0 0 2px var(--selRing),0 2px 0 var(--lip);' if k == 0 else ''
        cards += (f'<div class="card" style="padding:10px 12px;display:flex;flex-direction:column;gap:7px;{sel}"><div style="display:flex;align-items:center;gap:8px"><b style="font:800 14.5px \'M PLUS Rounded 1c\';flex:1">{esc(REL[tre[0]]["name"])} set</b>'
                  f'<span class="xs">{QNAME[q0]}</span><span class="chip" style="height:24px">{own}/4</span></div><div style="display:flex;gap:6px">{sp}</div>{bon}'
                  f'<div style="display:flex;align-items:center;gap:8px"><div class="pbar" style="flex:1"><i style="width:{int(own * 25)}%"></i></div><span class="xs">set score <b class="num" style="font-size:12.5px;color:var(--ink)">{score}</b></span></div></div>')
    near = sum(1 for c in cands[:8] if sum(t in own_ids for t in c[2]) == 3)
    grid = f'<div class="g" style="grid-template-columns:repeat(4,minmax(0,1fr))">{cards}</div>'
    left = panel('Sets in Ukiyo Tales', grid + f'<div class="xs">Sets whose four relics all come from the Aqualis pool, ordered by set score for Sorcerer (PvE) {ASSUMED}. Faded relics are not owned yet.</div>',
                 lab='Aqualis Aeonic Gacha pool', right=f'<span class="lab">{len(cands)} sets · {pool["total_relics"]} relics</span>')
    tip = (f'<div class="card" style="padding:10px 12px;display:flex;gap:12px;align-items:center">{frame("items/301", "Blue", "Rare Auroral Badge", 46)}<div class="col" style="gap:2px;flex:1">'
           f'<b style="font:800 14px \'M PLUS Rounded 1c\'">{near} sets are one relic short</b><span class="sm">Pulling Aeonic Gacha badges here still lands new relics often. Odds and pull-vs-save live in Wishes &amp; Gachas.</span></div><a class="db" href="#" style="height:34px">Open Wishes &amp; Gachas →</a></div>')
    main = (f'<div class="ph1"><h1>Relics</h1><div class="tabs" role="tablist"><button role="tab">Tier list</button><button class="on" role="tab">Sets</button></div>'
            f'<span class="sub">Set bonuses unlock when all four relics are owned, then at 3 stars and max stars</span></div>{left}{tip}')
    return shell('Relics', theme, main, ctx=ctxbar(kit='Fire', mode='Bosses'), note='Relics · sets')

L, D = '', 'dk'
ROWS = [('Relics', [
    ('Relics_Tiers_L.dc.html', 'Relics · tier list · light', lambda: tier_list(L), 1440, 900),
    ('Relics_Tiers_D.dc.html', 'Relics · tier list · dark', lambda: tier_list(D), 1440, 900),
    ('Relics_Sets_L.dc.html', 'Relics · sets · light', lambda: sets_view(L), 1440, 900),
    ('Relics_Sets_D.dc.html', 'Relics · sets · dark', lambda: sets_view(D), 1440, 900)])]
