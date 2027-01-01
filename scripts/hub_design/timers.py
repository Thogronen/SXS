"""Website only (user, 1 Jan): Stamina, XP and Cart as three small rings, on the home and as one row in the to-do list. Each says when to act and when it is full.
Also here: the server's clock (a new day is 08:00 there, facts AH014b) on every page, the areas your Power opens, and no hunt prize on the calendar before the plan can say whether you buy it."""
import json, os, re
import p_house
HERE = os.path.dirname(os.path.abspath(__file__))
F1, F2 = "'M PLUS Rounded 1c'", "'Asap Condensed'"
each = lambda l, v, x: f'<sc-for list="{{{{{l}}}}}" as="{v}">{x}</sc-for>'
when = lambda c, x: f'<sc-if value="{{{{{c}}}}}">{x}</sc-if>'

TILE = '<button class="{{t.c}}" onClick="{{t.go}}" aria-label="{{t.al}}"><span class="rgx" style="{{t.fl}}"><s style="{{t.nt}}"></s><i class="im {{t.im}}"></i></span><span class="tqt"><b>{{t.a}}</b><small>{{t.b}}</small></span></button>'
TILES = lambda side: each('tm' + side, 't', TILE)

CSS = """
.tq{display:flex;align-items:center;gap:7px;min-width:0;border:0;padding:0;background:none;color:inherit;text-align:left;white-space:nowrap;cursor:pointer}.tqt{display:block;min-width:0}.tqt b{display:block;width:max-content;font:800 14.5px/17px F1}.tqt small{display:block;font:600 13px/15px F2;color:var(--muted)}
.rgx{position:relative;flex:none;display:grid;place-items:center;width:36px;height:36px;border-radius:50%;background:conic-gradient(var(--rg,#767b72) var(--fl,0%),var(--rt,#d3d3cc) 0)}.rgx:before{content:"";position:absolute;inset:3.5px;border-radius:50%;background:var(--in,var(--panel))}.rgx .im{position:relative;width:24px;height:24px}.rgx s{position:absolute;left:50%;top:-.5px;z-index:1;width:3px;height:5px;margin-left:-1.5px;border-radius:2px;background:var(--ink);transform-origin:50% 18.5px}
.tq.go{--rg:#a9b526}.tq.go .tqt b{margin-left:-5px;padding:0 6px;border-radius:7px;background:#dfe55a;color:#2a2a2a}
.tqr{display:grid;grid-template-columns:repeat(3,1fr);gap:6px}.tqr .tq{height:52px;padding-left:8px;border-radius:12px;background:var(--tc);--in:var(--tc)}
.hsp.tqp{z-index:30;width:336px;padding:13px 14px 12px;border-radius:18px;overflow:visible}.tqp .hsq{width:150px!important;height:36px!important;display:grid;grid-template-columns:36px 1fr 36px!important;align-items:center;border-radius:10px;background:var(--seg);color:var(--ink);text-align:center;white-space:nowrap}.tqp .hsq b,.tqp .hsq input{font:800 15px/36px F1;background:none}.tqp .hsq input{box-sizing:border-box;width:100%;min-width:0;padding:0;border:0;color:var(--ink);text-align:center}.tqp .hsq button{border-radius:10px;color:var(--ink);font:800 18px/34px F1}.tqp .hsq .z{opacity:.25;pointer-events:none}.tqp .hsq button,.tqp .hsq b,.tqp .hsq input{height:36px!important;line-height:36px!important}.tqp .a{display:flex;align-items:center;gap:10px;min-height:42px}.tqp .a>.im{flex:none;width:36px;height:36px}.tqp .a>div:not(.hsq){flex:1;min-width:0}.tqp .a b{font:800 16px/21px F1}.tqp .a>div>b{display:block}.tqp .a small{display:block;font:600 14px/18px F2;color:var(--muted)}
.tqp .a .ck{flex:none;height:42px;padding:0 18px;border-radius:13px;background:#2a2a2a;color:#e4e793;font:800 15px/42px F1}.tqp .a .ck.un{background:var(--seg);color:var(--ink);padding:0 14px}
.tqp .g{display:flex;align-items:center;gap:8px;min-height:36px;margin-top:8px;font:600 15px/20px F2;color:var(--muted)}.tqp .g.l{margin-top:10px;padding-top:10px;border-top:1px solid var(--line)}.tqp .g>:last-child{margin-left:auto}.tqp .g small{font:500 14px/18px F2}.tqp .g .xpi{display:flex;align-items:center;gap:6px;color:var(--ink);font:800 15px/36px F1}.tqp .xpi input{box-sizing:border-box;width:92px;height:36px;padding:0 10px;border:0;border-radius:10px;background:var(--seg);color:var(--ink);font:800 15px F1;text-align:right}
.tqp .cw{display:grid;grid-template-columns:30px 1fr auto 124px;gap:4px 9px;align-items:center;margin-top:10px;padding-top:10px;border-top:1px solid var(--line);font:600 15px/20px F2}.tqp .cw .im{width:28px;height:28px}.tqp .cw b{font:800 15px/20px F1}.tqp .cw .wt.z{opacity:.35}.tqp .cw .hsq{width:118px!important;height:34px!important;grid-template-columns:34px 1fr 34px!important}.tqp .cw .hsq>*{height:34px!important;line-height:34px!important}.tqp .cw>.h{font:600 13.5px/18px F2;color:var(--muted)}
.tqv{position:absolute;inset:0;z-index:29;width:100%;height:100%;border:0;background:none;cursor:default}
.R{--tc:var(--seg,#e2e2dc);--rt:#c9c9c2}.R.fh{--tc:var(--chip);--seg:var(--chip);--line:#0000001c}.R.fh.dk{--line:#ffffff1f}
.R.dk:not(:has(#nt:checked)),.R.lt:has(#nt:checked){--rt:#474d49;--rg:#9ba196}
.mdd,.mdn{display:contents}.R.lt:not(:has(#nt:checked)) .mdn,.R.dk:has(#nt:checked) .mdn,.R.dk:not(:has(#nt:checked)) .mdd,.R.lt:has(#nt:checked) .mdd{display:none}
""".replace('F1', F1).replace('F2', F2)
# the computer: one white pill in the row of round buttons; the phone: a bar under the top one
WIDE = """.R>.tools{translate:0 2px}.evw{translate:-52px 0}.hud{position:absolute;z-index:6;left:256px;top:24px;height:44px;border-radius:22px;background:var(--panel);color:var(--ink);display:flex;gap:20px;padding:0 18px 0 4px;box-shadow:0 2px 0 rgba(0,0,0,.13),0 6px 16px rgba(0,0,0,.22)}.hsp.tqp{left:256px;top:80px}.hsp.tqp.r{left:auto;right:470px;top:300px}.tdl .tqr{margin:6px 0 2px}.yp input[type=time]{position:absolute;inset:0;width:100%;height:100%;padding:0;border:0;opacity:0;cursor:pointer}"""
PHONE = """.fh .hud{position:absolute;z-index:6;left:12px;right:12px;top:73px;height:44px;border-radius:22px;background:var(--panel);color:var(--ink);box-shadow:0 3px 10px rgba(0,0,0,.22);display:flex;justify-content:space-between;padding:0 16px 0 4px}.fh .tqr{margin:0 8px 8px}.fh .hsp.tqp{left:12px;right:12px;top:125px;width:auto;max-height:calc(var(--H,844px) - 200px);overflow-y:auto}.fh .hsp.tqp.r{top:330px;max-height:calc(var(--H,844px) - 405px)}.fh .lst{top:125px}"""


def pop():
    st = p_house.step; C = p_house.CELL
    last = lambda k: (f'<div class="g l">Collected<div class="hsq"><button class="{{{{{k}.dc}}}}" onClick="{{{{{k}.dn}}}}" aria-label="An hour later">−</button><b>{{{{{k}.v}}}}</b><button class="{{{{{k}.uc}}}}" onClick="{{{{{k}.up}}}}" aria-label="An hour earlier">+</button></div></div>')
    btn = lambda k: when(k + '.un', f'<button class="ck un" onClick="{{{{{k}.undo}}}}">Undo</button>') + when(k + '.can', f'<button class="ck" onClick="{{{{{k}.go}}}}">{{{{{k}.t}}}}</button>')
    s = '<div class="a"><i class="im i57"></i><div><b>Stamina</b><small>{{stW}}</small></div>' + st('stN', 'Stamina') + '</div><div class="g l">Vitality Elixir<span>' + C('stam') + '</span></div>'
    b = ('<div class="a"><i class="im i50"></i><div><b>{{bdH}} XP waiting</b><small>{{bdS}}</small></div>' + btn('clB') + '</div>' + last('clB')
         + '<div class="g"><span>XP in level {{myLv}}</span><span class="xpi"><input type="text" inputmode="numeric" aria-label="Your XP in this level" value="{{xpV}}" onChange="{{xpCh}}" onFocus="{{lvFo}}" onBlur="{{xpBl}}" onKeyDown="{{lvKey}}">/ {{xpN}}</span></div>'
         + '<div class="g l">Goddess Statues' + st('sgG', 'Goddess Statue') + '</div><div class="g">Lost Goddess Statues' + st('sgL', 'Lost Goddess Statue') + '</div>'
         + '<div class="g">Monthly Pass<button class="{{mpC}}" onClick="{{mpGo}}" role="switch" aria-checked="{{mpA}}" aria-label="Monthly Pass"><i></i></button></div><div class="g">Hero\'s Handbook<span>' + C('hand') + '</span></div>')
    c = ('<div class="a"><i class="im i42001"></i><div><b>Cart</b><small>{{ctN}}</small></div>' + btn('clC') + '</div>' + last('clC')
         + '<div class="cw"><span class="h" style="grid-column:3;text-align:right">Waiting</span><span class="h" style="text-align:center">Level</span>' + each('crates', 'r', '<i class="{{r.im}}"></i><span>{{r.n}}</span><b class="{{r.wc}}">{{r.wt}}</b><div class="hsq"><button class="{{r.dc}}" onClick="{{r.dn}}" aria-label="{{r.dl}}">−</button><b>{{r.lv}}</b><button class="{{r.uc}}" onClick="{{r.up}}" aria-label="{{r.ul}}">+</button></div>') + '</div>')
    return when('tqO', '<button class="tqv" onClick="{{tqX}}" aria-label="Close"></button><section class="{{tqC}}" aria-label="{{tqN}}">' + when('tqS', s) + when('tqB', b) + when('tqT', c) + '</section>')


def areas():
    """What me.js needs to open areas by your Power: see ME.areas. Also where the numbered areas are, in the order of the goals."""
    I = json.load(open(os.path.join(HERE, 'map_data.json'), encoding='utf-8'))['isl']; num = lambda x, a: int(bool(re.fullmatch(re.escape(x['n']) + ' [IVX]+', a['n'])))
    A = [dict(f=x['first'], a={k: [a['pw'], max([q[1] for q in a['rq'] if q[0] == 'lv'], default=0), [q[1] for q in a['rq'] if q[0] == 'clear'], int(bool(a['it'])), a['adj'], a['lv'], num(x, a)] for k, a in x['areas'].items()}) for x in I]
    return A, [[i, int(k)] for i, x in enumerate(I) for k, a in x['areas'].items() if num(x, a)][1:]


JS = r"""
  // when to act and when it is full. tk: every half minute the rings move on
  const TQ = ['', 's', 'b', 'c'], HM = h => h <= 0 ? '' : h < 1 ? Math.max(1, Math.round(h * 60)) + ' min' : Math.round(h) + ' h', FULL = h => h <= 0 ? 'full' : 'full in ' + HM(h), TQR = { v: null };
  const STV = r => { const o = ME.J('sxs.stam', null); return o && o.v >= 0 ? o.v >= 300 ? o.v : Math.min(300, o.v + Math.max(0, Date.now() - o.t) / 36e5 * r) : null; };
  const vals1 = Component.prototype.renderVals, mount1 = Component.prototype.componentDidMount;
  Component.prototype.componentDidMount = function () { if (mount1) mount1.call(this); if (window.name === 'merest') return; const go = () => { const c = COLNOW(); this.setState(z => ({ col: { ...z.col, c: c.c, b: c.b }, tk: Date.now() })); }; setInterval(go, 30000); ME.on('col', go); ME.on('stam', go); setTimeout(() => ME.freshPw(), 1500); };
  Component.prototype.timeIn = function (e) { if (!e || e.tm_) return; e.tm_ = 1; e.addEventListener('click', () => { try { e.showPicker(); } catch {} }); e.addEventListener('change', () => ME.setClock(e.value)); };
  Component.prototype.renderVals = function () {
    const V = vals1.call(this), s = this.state, col = s.col, tq = s.tq || '', need = ME.xpto(), one = ME.xpone(), have = ME.xp() - need[0], rb = id => id in s.rst && s.rst[id] !== null ? .1 * SMUL[s.rst[id]] : 0;
    const open = (k, r) => () => this.setState({ tq: tq === k + r ? '' : k + r, sdr: null, open: r ? s.open : '' });
    const tile = (k, im, n, fill, act, a, b, now) => r => ({ c: 'tq' + (now ? ' go' : ''), im, a, b, al: n + ': ' + a + ', ' + b, fl: `--fl:${Math.round(Math.max(0, Math.min(1, fill)) * 100)}%`, nt: act === null ? 'display:none' : `rotate:${Math.round(act * 360)}deg`, go: open(k, r) });
    // Stamina
    const sr = 5 * (1 + rb(CT.stam[0])), sv = STV(sr), sl = sv === null ? 0 : Math.floor(sv), sf = sv === null ? 0 : (300 - sv) / sr;
    const T1 = sv === null ? tile('s', 'i57', 'Stamina', 0, null, 'Stamina', 'set yours') : tile('s', 'i57', 'Stamina', sv / 300, null, String(sl), FULL(sf), sf <= 0);
    V.stW = sv === null ? 'How much do you have?' : sf <= 0 ? 'Full. It stops growing at 300' : 'Full in ' + HM(sf) + ', at ' + new Date(Date.now() + sf * 36e5).toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' });
    const setS = v => { ME.put('sxs.stam', { v: Math.max(0, Math.min(1200, v)), t: Date.now() }); this.setState({ tk: Date.now() }); };
    V.stN = { v: s.sdr && s.sdr.k === 'st' ? s.sdr.t : sv === null ? '' : sl, ch: e => { const t = e.target.value.replace(/\D/g, '').slice(0, 4); this.setState({ sdr: { k: 'st', t } }); if (t) setS(+t); }, fo: e => e.target.select(), bl: () => this.setState({ sdr: null }), dn: () => setS(sl - 5), up: () => setS(sl + 5), dc: sl > 0 ? '' : 'z', uc: '' };
    // XP: what waits in the Bed, against what the next level still needs
    const br = CRX.rate, left = one - have, cap = ME.level() >= ME.cap()[0], ba = cap || !br ? null : Math.min(36, left / br), bn = ba !== null && col.b >= ba, bf = 36 - col.b;
    const T2 = tile('b', 'i50', 'XP', col.b / 36, ba === null ? null : ba / 36, cap ? ME.level() >= ME.top ? 'Top level' : 'Rank up' : bn ? 'Now' : HM(ba - col.b), FULL(bf), bn);
    // Cart: until it and your storage pay for the next crate level. Nothing left to buy, or not within a full Cart: when it is full
    const R = {}, W = {}; CT.carts.forEach((c, i) => { R[c.i] = V.crates[i].rt; W[c.i] = V.crates[i].wn; }); let ca = 36, cn = '';
    V.crates.forEach((c, i) => { if (!c.more) return; const k = CT.carts[i].c[c.lv - 1], m = [42001, 42000, 1].map((id, j) => Math.max(0, k[j] - ME.have(id)) / (R[id] || 1e-9)), h = Math.max(...m); if (h > 0 && h < ca) { ca = h; cn = c.n + ' to level ' + (c.lv + 1); } });
    const cd = col.c >= ca - 1e-6, T3 = tile('c', 'i42001', 'Cart', col.c / 36, ca / 36, cd ? 'Now' : HM(ca - col.c), FULL(36 - col.c), cd);
    V.ctN = cn ? (cd ? 'Enough for ' : 'Next: ') + cn : 'Collect when it is full';
    V.tmL = [T1(''), T2(''), T3('')]; V.tmR = [T1('r'), T2('r'), T3('r')];
    const k = tq[0]; V.tqO = !!k; V.tqS = k === 's'; V.tqB = k === 'b'; V.tqT = k === 'c'; V.tqN = { s: 'Stamina', b: 'XP', c: 'Cart' }[k] || ''; V.tqC = 'hsp tqp' + (tq[1] ? ' r' : ''); V.tqX = () => this.setState({ tq: '', sdr: null }); V.hudOn = s.hpos !== 'up';
    // XP inside your level, and the server's clock
    V.xpV = s.xps ?? TH(have); V.xpN = TH(one); V.xpCh = e => this.setState({ xps: e.target.value.replace(/\D/g, '').slice(0, 9) }); V.xpBl = () => { const x = this.state.xps; if (x) ME.start({ lv: ME.level(), xp: Math.max(0, Math.min(one - 1, +x)) }); this.setState({ xps: null }); };
    V.svT = ME.clock() || 'Set'; V.svV = ME.clock(); V.timeIn = this.timeIn;
    return V; };
"""


def house(html, page):
    """The Cart and Bed by the clock: when you last collected is a moment, kept in this browser"""
    def line(start, new):
        nonlocal html
        a = html.index(start); assert html.count(start) == 1, start; b = html.index('\n', a); html = html[:a] + new + html[b:]
    A, N = areas()
    a = html.index('const CT = '); html = html[:a] + 'const AREAS = ' + json.dumps(A, separators=(',', ':')) + ', NUMBERED = ' + json.dumps(N, separators=(',', ':')) + ', CRX = {};\n' + html[a:]
    line('const STMAP = ', "const STMAP = () => { const o = window.ME.areas(AREAS); return [0, 1].map(k => CT.st.reduce((n, a, i) => n + Object.keys(o[i]).reduce((m, r) => m + (a[r] ? a[r][k] : 0), 0), 0)); };")
    html = html.replace('const COL0 = ', "// hours since you last collected, from the clock\nconst COLNOW = () => { let o = window.ME.J('sxs.col', null); if (!o || !(o.c > 0 && o.b > 0)) { o = { c: Date.now(), b: Date.now() }; window.ME.put('sxs.col', o); } const h = t => Math.max(0, Math.min(36, (Date.now() - t) / 36e5)); return { c: h(o.c), b: h(o.b), tc: o.c, tb: o.b }; };\nconst COL0 = ", 1)
    html, n = re.subn(r"\(\{ c: 0, b: 0, c0: false,", "({ c: COLNOW().c, b: COLNOW().b, c0: false,", html); assert n == 1, n
    a = html.index("  const AGO = h => "); b = html.index('\n', a)
    html = html[:a] + ("  const AGO = h => h < .02 ? 'just now' : h < 1 ? Math.round(h * 60) + ' min ago' : Math.floor(h + .01) + ' h ago', LEFT_H = h => h >= 36 ? 'Collect' : Math.ceil(36 - h) + ' h', SETC = (k, t, x) => { window.ME.put('sxs.col', { ...window.ME.J('sxs.col', {}), [k]: t }); putC(() => ({ [k]: Math.max(0, Math.min(36, (Date.now() - t) / 36e5)), c0: false, ...x })); };\n"
                       "  const hrs = (k, u) => ({ v: AGO(col[k]), dc: col[k] > .02 ? '' : 'z', uc: col[k] < 35.99 ? '' : 'z', dn: () => SETC(k, Date.now() - Math.max(0, Math.ceil(col[k] - .01) - 1) * 36e5, { [u]: null }), up: () => SETC(k, Date.now() - Math.min(36, Math.floor(col[k] + .01) + 1) * 36e5, { [u]: null }) });") + html[b:]
    line("  const clC = ", "  const clC = { ...hrs('c', 'uc'), t: 'Collect', can: col.c > .02, un: !!col.uc, go: () => { const got = Object.fromEntries(crates.map((c, i) => [CT.carts[i].i, c.wn])), t = COLNOW().tc; window.ME.back(got); SETC('c', Date.now(), { uc: { t, got } }); }, undo: () => { window.ME.take(col.uc.got); SETC('c', col.uc.t, { uc: null }); } };")
    line("const clB = ", "const clB = { ...hrs('b', 'ub'), t: UP ? 'Collect' : RUF, can: UP && col.b > .02 && held > 0, un: !!col.ub, go: () => { const was = ME.J('sxs.start', {}), t = COLNOW().tb; ME.gain(held); SETC('b', Date.now(), { ub: { t, was } }); }, undo: () => { const u = col.ub; ME.start(u.was); SETC('b', u.t, { ub: null }); } }; CRX.rate = rate(S.g);")
    a = "wt: T(wt), wc:"; assert html.count(a) == 1; html = html.replace(a, "wt: T(wt), wn: wt, rt: inc * (lv + 9) / 24, wc:")
    return html


def apply(html, page):
    def once(a, b, n=1):
        nonlocal html
        if html.count(a) != n: raise SystemExit(f'timers, {page}: {html.count(a)} times: {a[:80]}')
        html = html.replace(a, b)
    # the game's day on every page
    for a, b in (('Math.floor(Date.now() / DAYMS)', 'window.ME.dayn()'), ('Math.floor(Date.now() / 864e5)', 'window.ME.dayn()'), ('Math.floor((Date.now() - D0) / 864e5)', '(window.ME.dayn() - D0 / 864e5)'), ('Math.floor((Date.now() - Date.UTC(2026, 11, 18)) / 864e5)', '(window.ME.dayn() - Date.UTC(2026, 11, 18) / 864e5)'),
                 ("Math.floor((Date.now() - Date.parse(SERVER + 'T00:00:00Z')) / 864e5)", "(window.ME.dayn() - Date.parse(SERVER + 'T00:00:00Z') / 864e5)"), ("+new Date(a + 'T08:00')", 'window.ME.at8(a)'), ("+new Date(b + 'T08:00')", 'window.ME.at8(b)'), ('new Date().toDateString()', "'d' + window.ME.dayn()")): html = html.replace(a, b)
    if "im === 'i17' ? HTOP[i][0]" in html: once("im === 'i17' ? HTOP[i][0]", "im === 'i17' ? ''"); once("im === 'i17' ? HTOP[i][1]", "im === 'i17' ? ''")      # the plan is not on the site yet: it cannot say whether you buy the prize
    from p_setup import PEN, DAYIN
    if page in ('index', 'profile'):
        html = house(html, page); html = re.sub(r'<button class="\{\{(ct|bd)T\.c\}\}".*?</button>', '', html, flags=re.S)
        html, n = re.subn(r'<div class="stm">.*?</div>', lambda m: '<div class="tqr">' + TILES('R') + '</div>', html, flags=re.S); assert n == 1, n
        import responsive
        base = '\n'.join(l for l in p_house.CSS.split('\n') if not l.startswith(('.bdp', '.ctp'))).replace("F1", F1).replace("F2", F2)
        html = html.replace('</head>', f'<style>{CSS}@media {responsive.PHONE}{{{base}{PHONE}}}\n@media {responsive.WIDE}{{{WIDE}}}</style></head>', 1)
        once('<div class="srp"><label>Your server opened on', '<div class="srp"><label>Time on the server now<input type="time" value="{{svV}}" ref="{{timeIn}}"></label><label>Your server opened on')
        once('<b>{{srvD}}</b>' + PEN + DAYIN + '</label></span><sc-if value="{{foO}}">', '<b>{{srvD}}</b>' + PEN + DAYIN + '</label><label class="yp">Server time <b>{{svT}}</b>' + PEN + '<input type="time" aria-label="Time on the server now" value="{{svV}}" ref="{{timeIn}}"></label></span><sc-if value="{{foO}}">')
        # the computer's home: the pill beside the round buttons, which stand level with the pills on the right
        once('<div class="evw"><button class="cal1"', '<div class="hud">' + TILES('L') + '</div>' + pop() + '<div class="evw"><button class="cal1"')
    if page == 'index':
        once('<section class="sheet" ', when('hudOn', '<div class="hud">' + TILES('L') + '</div>') + '<section class="sheet" '); once('<div class="bd">' + when('fin', '<div class="fin">')[:18], '<div class="bd"><div class="tqr">' + TILES('R') + '</div>' + when('fin', '')[:18])
        i = html.index('<button class="veil2" onClick="{{shutP}}"'); i = html.rindex('<sc-if', 0, i); html = html[:i] + pop() + html[i:]
        i = html.index('<div class="sun ybs">'); j = html.index('</div>', i)
        html = html[:j] + '<label class="sg yb"><small>XP</small><input class="xpx" type="text" inputmode="numeric" aria-label="Your XP in this level" value="{{xpV}}" onChange="{{xpCh}}" onFocus="{{lvFo}}" onBlur="{{xpBl}}" onKeyDown="{{lvKey}}">' + PEN + '</label><label class="sg yb"><small>Server time</small><b>{{svT}}</b>' + PEN + '<input type="time" aria-label="Time on the server now" value="{{svV}}" ref="{{timeIn}}"></label>' + html[j:]
        html = html.replace('</head>', '<style>.fh .yb input[type=time]{position:absolute;inset:0;width:100%;height:100%;padding:0;border:0;opacity:0;cursor:pointer}.fh .yb input.xpx[type=text]{width:84px}</style></head>', 1)
    if page in ('map', 'recipes', 'gather'):
        A, _ = areas(); a = html.index('const KEEPS = [') if 'const KEEPS = [' in html else None
        html = html.replace('Tap an area on the map to open it. Tap it again to close it. Drag to do several at once.</p>', 'Your Power opens areas by itself. Tap to open or close one yourself, like those that need an item. Drag to do several at once.</p>')
        html = html.replace('Tap an area to open it. Tap it again to close it.</p>', 'Your Power opens areas by itself. Tap to open or close one yourself, like those that need an item.</p>')
        html = html.replace('<button onClick="{{allShut}}">Close all</button>', '<button onClick="{{allShut}}">Close all</button><button onClick="{{byPw}}" style="grid-column:1/-1">Follow my Power</button>')
    return html
