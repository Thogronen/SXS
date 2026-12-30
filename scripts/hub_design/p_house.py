"""The Bed and the Cart at home: a small panel beside each (level and XP; what every crate makes and what its next level costs).
Numbers: bed_exp_curve.csv, xp_thresholds.csv, cart_priority.csv. Example player: Elite III, level 70, all 35 Goddess Statues of the first two islands (level limit of the crates = statues + 1, facts PL032).
Your statues are one number for both panels; the map counts them, and they can be changed here.
Tapping the Cart, the Bed or the label above them only opens the panel. Collecting is its own button inside it, with Undo; "Collected 34 h ago" can be corrected (user, 27 Dec: "a conscious action, you may just want to check stats").
Relics that add to the income (TbTreasureInfo HangUp*, stars on curve 4005): 10% to 40%, Hero's Handbook 5% to 20%. Two resources have a second relic with no known source: left out."""
import csv, json, os
import released
ON = True
STATUES, LOST, HELD = 35, 38, 222226                  # what the Bed holds: the plan's own number (BED_XP), a full Bed of 36 hours
LV = {'Rolla': 34, 'Wood': 31, 'Stone': 31, 'Raw Ore': 36, 'Enlightenment': 35, 'Chrono Sand': 33, 'Basic Treats': 30}
NAME = {'Enlightenment': 'Battle Essence'}
ICON = {'Rolla': 1, 'Wood': 42001, 'Stone': 42000, 'Raw Ore': 41300, 'Enlightenment': 42200, 'Chrono Sand': 41400, 'Basic Treats': 1500}
REL = {'Rolla': (61010, 'Maneki Neko'), 'Wood': (61011, 'Golden Divine Tree'), 'Stone': (61310, "Philosopher's Stone"), 'Raw Ore': (61410, 'Primal Forge'), 'Enlightenment': (61319, 'Triumph Chime'), 'Chrono Sand': (61110, 'Infinity Hourglass'), 'Basic Treats': (61219, 'Flavor Bonanza'),
       'Stamina': (61311, 'Vitality Elixir'), 'XP': (61211, "Hero's Handbook")}
OWNED = {61011: 0, 61110: 1}                          # example: stars of the ones you own
rows = lambda f: list(csv.DictReader(open(released.path('data/' + f), encoding='utf-8-sig')))


def facts():
    """bed: XP an hour per number of Goddess Statues; xp: what each level from 71 to 80 needs on top of 70; lim: the highest crate level per number of statues; st: statues per map area, so the map can count yours."""
    import sqlite3
    isl = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'map_data.json'), encoding='utf-8'))['isl']
    st = [{r: [a['s']['statue'], a['s']['small']] for r, a in x['areas'].items() if a['s']['statue'] or a['s']['small']} for x in isl]
    G, L = (sum(v[k] for x in st for v in x.values()) for k in (0, 1))
    bed = {int(r['blessing_level']): float(r['base_exp_per_hour']) for r in rows('bed_exp_curve.csv')}; xp = {int(r['level']): int(r['cumulative_exp']) for r in rows('xp_thresholds.csv')}
    lim = dict(sqlite3.connect('file:' + released.path('data/sxs.db').replace('\\', '/') + '?mode=ro', uri=True).execute('select Level, FurnitureLevelUpLimit from TbHomeLevelInfo')); top = lim[G + 1]
    carts = []
    for n in LV:
        q = sorted((r for r in rows('cart_priority.csv') if r['CartName'] == n and int(r['TargetLevel']) <= top), key=lambda r: int(r['TargetLevel'])); assert [int(r['TargetLevel']) for r in q] == list(range(2, top + 1)), n
        carts.append(dict(n=NAME.get(n, n), i=ICON[n], lv=LV[n], step=float(q[0]['DeltaDaily']), r=REL[n][0], rn=REL[n][1], c=[[int(r['WoodCost']), int(r['StoneCost']), int(r['RollaCost'])] for r in q]))
    k = HELD / 36 / (bed[STATUES + 1] * (1 + LOST / 100) * 1.05); assert abs(k - 1) < .0001       # the plan's own number for this example, with the Monthly Pass
    return dict(g=STATUES, l=LOST, G=G, L=L, k=k, bed=[bed[i + 1] for i in range(G + 1)], lim=[lim[i + 1] for i in range(G + 1)], xp=[xp[v] - xp[70] for v in range(70, 81)], st=st, carts=carts, own=OWNED, stam=REL['Stamina'], hand=REL['XP'])


CSS = """
.hsp{position:absolute;z-index:14;background:var(--panel);color:var(--ink);border-radius:16px;overflow:hidden;box-shadow:0 18px 50px rgba(10,14,26,.45);animation:up .18s both}.hsp h2,.hsp h5{margin:0}
.hsp .hh{display:flex;align-items:baseline;gap:10px;padding:15px 20px 12px;border-bottom:1px solid var(--line)}.hsp .hh h2{font:900 21px/28px F1}.hsp .hh em{margin-left:auto;font:600 15px/22px F2;font-style:normal;color:var(--muted)}
.bdp{right:352px;top:76px;width:404px}.bdp .hld{display:grid;grid-template-columns:46px 1fr;column-gap:12px;align-items:center;padding:12px 20px 8px}.bdp .hld .im{width:46px;height:46px;grid-row:1/3}.bdp .hld b{font:900 19px/25px F1}.bdp .hld small{font:500 15px/20px F2;color:var(--muted)}
.bdp .cmp{margin:0 12px;padding:10px 8px 4px;border-top:1px solid var(--line)}.bdp h5{padding:0 0 8px;font:800 15px/20px F1}.bdp .cr{display:grid;grid-template:21px 19px/1fr auto;align-items:center;padding:8px 12px;border-radius:12px}.bdp .cr+.cr{margin-top:4px}.bdp .cr b{font:700 15.5px/21px F2}.bdp .cr strong{grid-column:2;grid-row:1/3;font:900 19px/24px F1}.bdp .cr small{font:500 14.5px/19px F2;color:var(--muted)}.bdp .cr.n{background:#2a2a2a;color:#f3f3ea}.bdp .cr.n small{color:#c9c9c4}.bdp .cr.n strong{color:#e4e793}
.bdp .ft{margin:6px 12px 0;padding:6px 8px 8px;border-top:1px solid var(--line)}.bdp .ft>div{display:flex;align-items:center;height:39px;font:700 15.5px/21px F2}.bdp .ft small{margin-left:8px;font:500 14.5px/20px F2;color:var(--muted)}.bdp .ft .hsq,.bdp .ft .tg{margin-left:auto}
.hsp .tg{width:48px;height:28px;border-radius:14px;background:var(--line);padding:3px;transition:background-color .2s}.hsp .tg i{display:block;width:22px;height:22px;border-radius:50%;background:#fff;box-shadow:0 1px 3px rgba(0,0,0,.35);transition:translate .2s}.hsp .tg.on{background:#6f8a12}.hsp .tg.on i{translate:20px 0}
.ctp{left:690px;top:76px;width:690px}.ctp .rw{display:grid;grid-template:21px 19px/36px 116px 74px 84px 112px 1fr;column-gap:12px;align-items:center;margin:0 10px;padding:5.5px 10px;border-radius:12px}.ctp .rw+.rw{border-top:0}.ctp .rw>.im{width:36px;height:36px;grid-row:1/3}.ctp .rw>b{font:700 15.5px/21px F2;white-space:nowrap}.ctp .rw>small{grid-column:2;font:500 14.5px/19px F2;color:var(--muted);white-space:nowrap}
.ctp .rw .hsq{grid-column:5;grid-row:1/3}.hsp .hsq{width:112px;display:grid;grid-template-columns:32px 1fr 32px;align-items:center;height:32px;border-radius:10px;background:var(--seg);text-align:center}.hsp .hsq b,.hsp .hsq input{font:800 15.5px/32px F1;background:none}.hsp .hsq input{box-sizing:border-box;width:100%;min-width:0;height:32px;padding:0;border:0;color:var(--ink);text-align:center;border-radius:6px}.hsp .hsq button{height:32px;border-radius:10px;color:var(--ink);font:800 18px/30px F1;transition:background-color .2s}.hsp .hsq button:hover{background:var(--line)}.hsp .hsq .z{opacity:.25;pointer-events:none}
.ctp .hh{align-items:center;padding:12px 20px 10px}.ctp .hh>span{margin-left:auto;font:700 15.5px/21px F2}.ctp .up em{margin-right:4px;font:500 14.5px/21px F2;font-style:normal;color:var(--muted)}.ctp .up{grid-column:6;grid-row:1;justify-self:end;white-space:nowrap;font:700 15.5px/21px F2;color:#55690a}.ctp .co{grid-column:6;grid-row:2;justify-self:end;display:flex;gap:9px;font:600 14.5px/19px F2;color:var(--muted)}.ctp .co span,.ctp .fo span{display:flex;align-items:center;gap:3px}.ctp .co .im{width:18px;height:18px}.ctp .mx{grid-column:6;grid-row:1/3;justify-self:end;font:600 15px/20px F2;color:var(--muted)}
.R.dk:not(:has(#nt:checked)) .ctp .up,.R.lt:has(#nt:checked) .ctp .up{color:#dfe55a}
.hsp .cl{box-sizing:content-box;display:flex;align-items:center;gap:10px;height:36px;font:700 15.5px/21px F2;white-space:nowrap}.bdp .cl{padding:6px 20px 14px}.ctp .cl{margin-left:auto}.hsp .cl .hsq{width:148px}.hsp .cl .ck{margin-left:auto;height:36px;padding:0 16px;border-radius:10px;background:#2a2a2a;color:#e4e793;font:800 14.5px/36px F1;transition:background-color .2s}.hsp .cl .ck:hover{background:#434343}.hsp .cl .ck.un{background:var(--seg);color:var(--ink)}.hsp .cl .ck.un:hover{background:var(--line)}.hsp .cl .un+.ck{margin-left:0}
.R.dk:not(:has(#nt:checked)) .hsp .ck:not(.un),.R.lt:has(#nt:checked) .hsp .ck:not(.un){background:linear-gradient(var(--lime1),var(--lime2));color:#262626}
.ctp .th{display:grid;grid-template-columns:36px 116px 74px 84px 112px 1fr;column-gap:12px;margin:0 20px;padding:8px 0 0;font:600 14px/20px F2;color:var(--muted)}.ctp .th span:nth-child(1){grid-column:3;text-align:right}.ctp .th span:nth-child(2){padding-left:8px}.ctp .th span:nth-child(3){text-align:center}.ctp .wt{grid-column:3;grid-row:1/3;justify-self:end;font:800 15px/21px F1}.ctp .wt.z{opacity:.35}
.rlc{display:flex;align-items:center;gap:5px;height:36px;padding:0 6px;border-radius:10px;color:var(--ink);font:700 14.5px/18px F2;text-align:left;transition:background-color .2s}.rlc:hover{background:var(--seg)}.rlc .im{flex:none;width:30px;height:30px}.rlc span{display:grid}.rlc small{font:600 12.5px/15px F2;color:var(--muted)}.rlc.no .im{filter:grayscale(1);opacity:.5}.ctp .rlc{grid-column:4;grid-row:1/3}
.stm{display:flex;align-items:center;gap:10px;margin:8px 8px 0;font:700 15.5px/21px F2}.stm>.im{width:30px;height:30px}.stm em{font:500 15px/21px F2;font-style:normal;color:var(--muted)}.stm .rlc{margin-left:auto}button.tmr{border:0}.bdp .ft .rlc{margin-left:auto}
.ctp .ls{padding:2px 0 6px}.ctp .fo{display:flex;align-items:center;gap:14px;height:52px;padding:0 20px;border-top:1px solid var(--line);font:700 15.5px/24px F2}.ctp .fo>b{margin-left:auto;font:800 15.5px/24px F1}.ctp .fo .im{width:24px;height:24px}
""".replace("F1", "'M PLUS Rounded 1c'").replace("F2", "'Asap Condensed'")


def step(k, name):
    """− number +; the number can be typed"""
    return (f'<div class="hsq"><button class="{{{{{k}.dc}}}}" onClick="{{{{{k}.dn}}}}" aria-label="One {name} less">−</button><input type="text" inputmode="numeric" value="{{{{{k}.v}}}}" onChange="{{{{{k}.ch}}}}" onFocus="{{{{{k}.fo}}}}" onBlur="{{{{{k}.bl}}}}" aria-label="Your {name}s">'
            f'<button class="{{{{{k}.uc}}}}" onClick="{{{{{k}.up}}}}" aria-label="One {name} more">+</button></div>')


CELL = lambda r: f'<a class="{{{{{r}.rc}}}}" href="{{{{{r}.href}}}}" title="{{{{{r}.rn}}}}" aria-label="{{{{{r}.rn}}}}"><i class="{{{{{r}.ri}}}}"></i><sc-if value="{{{{{r}.own}}}}"><span>{{{{{r}.rb}}}}<small>{{{{{r}.rs}}}}</small></span></sc-if></a>'


def collect(k):
    """When you last collected, and the button that says you just did"""
    return (f'<div class="cl">Collected<div class="hsq"><button class="{{{{{k}.dc}}}}" onClick="{{{{{k}.dn}}}}" aria-label="An hour later">−</button><b>{{{{{k}.v}}}}</b><button class="{{{{{k}.uc}}}}" onClick="{{{{{k}.up}}}}" aria-label="An hour earlier">+</button></div>'
            f'<sc-if value="{{{{{k}.un}}}}"><button class="ck un" onClick="{{{{{k}.undo}}}}">Undo</button></sc-if><sc-if value="{{{{{k}.can}}}}"><button class="ck" onClick="{{{{{k}.go}}}}">{{{{{k}.t}}}}</button></sc-if></div>')


def stamina():
    """In the Today panel: what you get a day, with the relic that adds to it"""
    return f'<div class="stm"><i class="im i57"></i>Stamina<em>{{{{stam.d}}}}</em>{CELL("stam")}</div>'


def tags():
    """The labels above the Cart and the Bed: they open the panel, like the thing below them"""
    clock = __import__('p_one').CLOCK; t = lambda k, x, y: f'<button class="{{{{{k}T.c}}}}" onClick="{{{{{k}T.go}}}}" style="left:{x}px;top:{y}px"><sc-if value="{{{{{k}T.k}}}}">{clock}</sc-if>{{{{{k}T.t}}}}</button>'
    return t('ct', 569, 424) + t('bd', 1156, 327)


def panels():
    bed = ('<sc-if value="{{pbd}}"><section class="hsp bdp" aria-label="Level">'
           '<div class="hh"><h2>{{bdL}}</h2><em>{{bdE}}</em></div>'
           '<div class="hld"><i class="im i50"></i><b>{{bdH}} XP waiting</b><small>{{bdS}}</small></div>' + collect("clB") +
           '<div class="cmp"><h5>To level 80 on the Bed alone</h5><div class="cr"><b>As it is</b><small>{{bdR}} XP an hour</small><strong>{{bdD}}</strong></div>'
           '<sc-if value="{{bdJ}}"><div class="cr n"><b>{{bdN}}</b><small>{{bdR2}} XP an hour</small><strong>{{bdD2}}</strong></div></sc-if></div>'
           f'<div class="ft"><div>Goddess Statues{step("sgG", "Goddess Statue")}</div><div>Lost Goddess Statues<small>+1% each</small>{step("sgL", "Lost Goddess Statue")}</div>'
           '<div>Monthly Pass<small>+5%</small><button class="{{mpC}}" onClick="{{mpGo}}" role="switch" aria-checked="{{mpA}}" aria-label="Monthly Pass"><i></i></button></div>'
           f'<div>Hero\'s Handbook{CELL("hand")}</div></div></section></sc-if>')
    cart = ('<sc-if value="{{pct_}}"><section class="hsp ctp" aria-label="Cart">'
            f'<div class="hh"><h2>Cart</h2>{collect("clC")}</div><div class="th"><span>Waiting</span><span>Relic</span><span>Level</span></div><div class="ls"><sc-for list="{{{{crates}}}}" as="r"><div class="rw"><i class="{{{{r.im}}}}"></i><b>{{{{r.n}}}}</b><small>{{{{r.d}}}}</small><span class="{{{{r.wc}}}}">{{{{r.wt}}}}</span>{CELL("r")}'
            '<div class="hsq"><button class="{{r.dc}}" onClick="{{r.dn}}" aria-label="{{r.dl}}">−</button><b>{{r.lv}}</b><button class="{{r.uc}}" onClick="{{r.up}}" aria-label="{{r.ul}}">+</button></div>'
            '<sc-if value="{{r.more}}"><span class="up"><em>{{r.nx}}</em>{{r.pl}}</span><div class="co"><span><i class="im i42001"></i>{{r.w}}</span><span><i class="im i42000"></i>{{r.s}}</span><span><i class="im i1"></i>{{r.g}}</span></div></sc-if><sc-if value="{{r.max}}"><span class="mx">{{r.mxT}}</span></sc-if></div></sc-for></div>'
            f'<div class="fo">Goddess Statues{step("sgG", "Goddess Statue")}' '<sc-if value="{{ctLeft}}"><b>{{ctAll}}</b><span><i class="im i42001"></i>{{ctW}}</span><span><i class="im i42000"></i>{{ctS}}</span><span><i class="im i1"></i>{{ctG}}</span></sc-if></div></section></sc-if>')
    return bed + cart


def js():
    f = facts()
    return ("const CT = " + json.dumps(f, separators=(',', ':')) + ";\n" + r"""
// Your statues. The map counts them from the areas you opened; a number you set yourself holds until the map counts something new
const STMAP = () => { try { if (localStorage.getItem('sxs.mine') !== '1') return null; const o = (JSON.parse(localStorage.getItem('sxs.map')) || {}).open; if (!o) return null; return [0, 1].map(k => CT.st.reduce((n, a, i) => n + Object.keys(o[i] || {}).reduce((m, r) => m + (o[i][r] && a[r] ? a[r][k] : 0), 0), 0)); } catch { return null; } };
const STGET = () => { const m = STMAP(); let o = null; try { o = JSON.parse(localStorage.getItem('sxs.statues')); } catch {} if (o && Number.isInteger(o.g) && Number.isInteger(o.l) && (!m || String(o.m) === String(m))) return { g: o.g, l: o.l, p: !!o.p }; return m ? { g: m[0], l: m[1], p: !!(o && o.p) } : { g: CT.g, l: CT.l, p: true }; };
const RHREF = id => '@RPAGE', RSTARS = () => { try { return { ...CT.own, ...JSON.parse(localStorage.getItem('sxs.income')) }; } catch { return { ...CT.own }; } };
const SMUL = [1, 1.4, 1.8, 2.2, 2.6, 3, 4], STAR_T = v => v + ' ★';
// where the hub thinks you are: hours since you last collected, the XP you already took from the Bed, and whether you ranked up
const COL0 = full => ({ c: full ? 36 : 34, b: 36, c0: !full, xp: 0, up: false, uc: null, ub: null });
const CRATES = (s, me) => { const T = v => Math.round(v).toLocaleString('en-US'), S = s.stu, cap = CT.lim[S.g], tot = [0, 0, 0];
  const save = o => me.setState(z => { const n = { ...z.stu, ...o }; try { localStorage.setItem('sxs.statues', JSON.stringify({ ...n, m: STMAP() })); } catch {} return { stu: n }; });
  const num = (k, max) => { const set = v => save({ [k]: Math.max(0, Math.min(max, v)) }); return { v: s.sdr && s.sdr.k === k ? s.sdr.t : S[k], ch: e => { const t = e.target.value.replace(/\D/g, '').slice(0, 3); me.setState({ sdr: { k, t } }); if (t) set(+t); }, fo: e => e.target.select(), bl: () => me.setState({ sdr: null }), dn: () => set(S[k] - 1), up: () => set(S[k] + 1), dc: S[k] > 0 ? '' : 'z', uc: S[k] < max ? '' : 'z' }; };
  // your relics: no stars in the list = you do not have it
  const RB = (id, base) => id in s.rst && s.rst[id] !== null ? base * SMUL[s.rst[id]] : 0, PCT = v => '+' + Math.round(v * 100) + '%';
  const REL = (id, n, base) => { const b = RB(id, base || .1), own = b > 0; return { rn: n, own, rc: 'rlc' + (own ? '' : ' no'), ri: 'im i' + id, rb: PCT(b), rs: own ? STAR_T(s.rst[id]) : '', href: RHREF(id) }; };
  const col = s.col, ART = n => { const r = document.querySelector('.R'), a = document.getElementById('ct'), b = document.getElementById('bd'); if (a) a.checked = r.classList.contains('full') !== n.c >= 36; if (b) b.checked = n.up && n.b >= 36; }, putC = f => me.setState(z => { const n = { ...z.col, ...f(z.col) }; ART(n); return { col: n }; });
  const AGO = h => h ? h >= 36 ? '36 h ago' : h + ' h ago' : 'just now', LEFT_H = h => h >= 36 ? 'Collect' : 36 - h + ' h', hrs = (k, u) => ({ v: AGO(col[k]), dc: col[k] > 0 ? '' : 'z', uc: col[k] < 36 ? '' : 'z', dn: () => putC(c => ({ [k]: Math.max(0, c[k] - 1), c0: k === 'c' ? false : c.c0, [u]: null })), up: () => putC(c => ({ [k]: Math.min(36, c[k] + 1), c0: k === 'c' ? false : c.c0, [u]: null })) });
  const clC = { ...hrs('c', 'uc'), t: 'Collect', can: col.c > 0, un: !!col.uc, go: () => putC(c => ({ c: 0, c0: false, uc: { c: c.c, c0: c.c0 } })), undo: () => putC(c => ({ ...c.uc, uc: null })) };
  const crates = CT.carts.map((c, i) => { const Q = REL(c.r, c.rn), inc = c.step * (1 + RB(c.r, .1)), wt = Math.floor(inc * ((Math.min(cap, s.ct[i] ?? c.lv)) + 9) / 24 * col.c); const lv = Math.min(cap, s.ct[i] ?? c.lv), more = lv < cap, k = more ? c.c[lv - 1] : [0, 0, 0], go = d => () => me.setState(z => ({ ct: { ...z.ct, [i]: Math.min(cap, Math.max(1, lv + d)) } })); for (let l = lv; l < cap; l++) c.c[l - 1].forEach((v, j) => tot[j] += v);
    return { ...Q, n: c.n, im: 'im i' + c.i, lv, wt: T(wt), wc: 'wt' + (wt ? '' : ' z'), d: T(inc * (lv + 9)) + ' a day', more, max: !more, mxT: S.g < CT.G ? 'Needs 1 more statue' : 'Highest level', nx: 'Level ' + (lv + 1) + ' adds', pl: T(inc) + ' a day', w: T(k[0]), s: T(k[1]), g: T(k[2]), dn: go(-1), up: go(1), dc: lv > 1 ? '' : 'z', uc: more ? '' : 'z', dl: c.n + ', one level down', ul: c.n + ', one level up' }; });
  // the Bed: a full Bed holds 36 hours. Every 18th statue is a big step (x3 or more), the ones between add about 3%
  const hb = CT.hand[0], rate = g => CT.bed[g] * (1 + S.l / 100) * (S.p ? 1.05 : 1) * (1 + RB(hb, .05)) * CT.k, held = Math.round(rate(S.g) * col.b), at = v => CT.xp.filter(x => x <= v).length + 69, now = at(col.xp), to = at(col.xp + held), left = CT.xp[10] - col.xp - held, days = r => { const d = left / r / 24; return d <= 0 ? 'now' : d < 1 ? 'under a day' : Math.round(d) === 1 ? '1 day' : Math.round(d) + ' days'; };
  const clB = { ...hrs('b', 'ub'), t: col.up ? 'Collect' : 'I ranked up', can: col.up ? held > 0 : true, un: !!col.ub, go: () => putC(c => c.up ? { b: 0, xp: Math.min(CT.xp[10], c.xp + held), ub: { b: c.b, xp: c.xp, up: true, ub: { b: c.b, xp: c.xp, up: false, ub: null } } } : { up: true, ub: { b: c.b, xp: c.xp, up: false, ub: null } }), undo: () => putC(c => ({ ub: null, ...c.ub })) };
  const hand = REL(hb, CT.hand[1], .05);
  const open = k => () => me.setState({ open: s.open === k ? '' : k }), ctT = { t: col.c0 ? '2 h 14 m' : LEFT_H(col.c), k: col.c < 36, c: 'tmr' + (col.c < 36 ? '' : ' go'), go: open('cart') }, bdT = { t: col.up ? LEFT_H(col.b) : 'Rank up first', k: col.up && col.b < 36, c: 'tmr' + (col.up && col.b >= 36 ? ' go' : ''), go: open('bed') };
  const stam = { ...REL(CT.stam[0], CT.stam[1]), d: T(120 * (1 + RB(CT.stam[0], .1))) + ' a day' };
  let j = S.g + 1; while (j <= CT.G && CT.bed[j] / CT.bed[j - 1] < 1.5) j++; const J = j <= CT.G && left > 0;
  return { crates, clC, clB, hand, stam, ctT, bdT, bdL: 'Level ' + now, bdE: col.up ? 'Expert I' : 'The limit for Elite III', ctLeft: tot[2] > 0, ctAll: 'All to level ' + cap, ctW: T(tot[0]), ctS: T(tot[1]), ctG: T(tot[2]), sgG: num('g', CT.G), sgL: num('l', CT.L), mpC: 'tg' + (S.p ? ' on' : ''), mpA: String(S.p), mpGo: () => save({ p: !S.p }),
    bdH: T(held), bdS: col.up ? to > now ? 'Takes you to level ' + to : 'Goes toward level ' + (now + 1) : to > now ? 'Rank up, then collect: level ' + to : 'Rank up, then collect', bdR: T(rate(S.g)), bdD: days(rate(S.g)), bdJ: J, bdN: J ? 'With ' + j + ' Goddess Statue' + (j > 1 ? 's' : '') : '', bdR2: J ? T(rate(j)) : '', bdD2: J ? days(rate(j)) : '' }; };
""")
