"""Event page on a phone (30 Dec), the template for every event: what to do today, what to buy, the fight. First one: Starfrost Fete, with the facts of p_event.py.
The top always answers one question: how far do my Crests go by the last day. The buying order is by value; a star puts something first. A tab without content is left out. It closes on 8 January at 07:00 (503 hours), so 7 January is the last day to spend."""
import json, os, re
import p_event as E, p_setup as S, phonelist as L, p_phonehome as P
from p_one import css, trim, url
from p_relics3 import each, when

X = '<button class="x" onClick="{{pkX}}" aria-label="Close">×</button>'; CR = '<i class="im i3006"></i>'
AR = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="{}"/></svg>'
SHORT = {23: 'Companion gifts and Auroral Badges', 24: 'Realm tools, maybe a Visage', 1: 'If you have leftover Crests'}
# what one of each gives on average, from the pools of gacha 2060, 2061 and 2062 (TbSpecialGachaInfo, TbSpecialGachaAwardGroupInfo, TbRewardRuleInfo; guarantees left out). Gifts and badges of every rarity counted together
GIFT, BADGE, DAWN, TOOL, FOOD = range(5)
GIVES = {3007: {GIFT: 1 / 6, BADGE: 5 / 24 * 2 + 1 / 3, DAWN: 20}, 23: {GIFT: .947 * 6326 / 9470, BADGE: .947 * (250 * 5 + 500 * 10 + 1394 * 5) / 9470}, 24: {GIFT: .97 * 16 / 15, TOOL: .97 * 12 / 15, FOOD: .97 * 18 / 15}}
WHAT = [(53001, 'Companion gifts'), (303, 'Auroral Badges'), (2, 'Dawnium'), (101, 'Realm tools'), (1550, 'Pet food'), (36326, 'Visages')]


def data():
    F = E.facts(); F['goods'] = [[*g[:4], SHORT.get(g[1], g[4])] for g in F['goods']]
    F['once'] = [[n + ' in Savage Epoch' if n == 'Reach the top 4 twice' else n, *r] for n, *r in F['once']]
    F['daily'] = [[*q] for q in F['daily']] + [['Fight Gold Mimic', 50, 7]]      # one fight a day (TbActivityDomainBossInfo)
    F['bash'] = [750, 1500, 14]      # Starfrost Bash: Crests in all, 1,500 from 1 January (TbActivityAwardLimitInfo, 8th of its 14 days)
    F['gives'] = [[round(GIVES.get(g[1], {}).get(k, 0), 3) for k in range(5)] + [1 if 'hand Visage' in g[4] or 'Hand Visage' in g[4] else .1 if g[1] == 24 else 0] for g in F['goods']]; F['what'] = [list(x) for x in WHAT]
    return F


def setup():
    """The setup for this fight: Sorcerer on Cinder Ridge, the example of every phone page. The same sets, pets and relics as on the You page. Rows of [title, [[class, name, what it does]]]"""
    A = S.facts(); t, c = A['sets'][1][0][2]; rel = A['rel'][1][2][0][0]; nm = lambda x: A['names'][x]
    return [['Techniques', [[f'x{x}', nm(x), A['say'][x]] for x in t]], ['Charms', [[f'x{x}', nm(x), A['say'][x]] for x in c]], ['Pets', [[f'x{x}', nm(x), A['pp'][x]['tx']] for x in A['pets'][1][2][0][0]]],
            ['Relics', [[f'x{e[k]}', nm(e[k]), 'Raises ' + ' and '.join(A['gives'][e[k]][:2]) + '.'] for k in range(4) for e in rel]]]


JS = """
const D = @DATA, SET = @SET;
// the page you came from, for the way back
const FROM = (() => { try { return localStorage.getItem('sxs.from'); } catch { return ''; } })();
@DAYS
const N = n => String(Math.round(n)).replace(/\\B(?=(\\d{3})+$)/g, ','), num = (v, m) => Math.min(m, +String(v).replace(/\\D/g, '') || 0), ROLLA = D.goods.length - 1;
class Component extends DCLogic {
  constructor(p) { super(p); this.state = { pg: 0, have: 420, day: { 0: 1, 2: 1 }, once: { 0: 1, 3: 1 }, bash: 600, got: { 0: 5, 1: 4 }, paid: {}, star: [], amt: {}, dr: null, lv: 6, tip: null }; }
  // still to earn if you do everything: today's tasks and every day after, the one-time tasks, the party. Boss levels come on top
  earn() { const s = this.state, d = D.daily.reduce((a, q, i) => a + q[1] * (21 - Math.max(q[2], EDAY)) - (s.day[i] ? q[1] : 0), 0), o = D.once.reduce((a, q, i) => a + (s.once[i] ? 0 : q[1]), 0); return d + o + Math.max(0, D.bash[1] - s.bash); }
  tick(k, i, v) { const s = this.state, m = { ...s[k], [i]: s[k][i] ? 0 : 1 }; this.setState({ [k]: m, have: Math.max(0, s.have + (m[i] ? v : -v)) }); }
  // your starred things first, then by value. In that order as far as the money goes; what is left becomes Rolla
  order() { const s = this.state; return [...s.star, ...D.goods.map((_, i) => i).filter(i => !s.star.includes(i))]; }
  reach(money) { const s = this.state, R = {}; let left = money, stop = -1; for (const i of this.order()) { if (i === ROLLA) continue; const g = D.goods[i], need = g[3] - (s.got[i] || 0); if (!need) continue; if (stop < 0) { const k = Math.min(need, Math.floor(left / g[2])); R[i] = k; left -= k * g[2]; if (k < need) stop = i; } } R[ROLLA] = Math.floor(left / D.goods[ROLLA][2]); R.stop = stop; return R; }
  // two ways to get to "bought": the field says what you had already and leaves your Crests alone; the button buys and takes the price off. Lower the field and only what was paid here comes back
  had(i, v) { const s = this.state, g = D.goods[i], a = s.got[i] || 0, k = Math.max(0, Math.min(g[3], v)), was = s.paid[i] || 0, p = Math.min(Math.max(0, a - k), was); this.setState({ got: { ...s.got, [i]: k }, paid: { ...s.paid, [i]: was - p }, have: s.have + p * g[2], dr: null }); }
  can(i) { const s = this.state, g = D.goods[i]; return Math.min(g[3] - (s.got[i] || 0), Math.floor(s.have / g[2])); }
  buy(i, n) { const s = this.state, k = Math.min(n, this.can(i)); if (k > 0) this.setState({ got: { ...s.got, [i]: (s.got[i] || 0) + k }, paid: { ...s.paid, [i]: (s.paid[i] || 0) + k }, have: s.have - k * D.goods[i][2], amt: { ...s.amt, [i]: undefined }, dr: null }); }
  // a field keeps what you type until you leave it
  field(id, v, save) { const d = this.state.dr; return { v: d && d.id === id ? d.v : String(v), ch: e => this.setState({ dr: { id, v: e.target.value.replace(/\\D/g, '').slice(0, 3) } }), bl: e => { const x = this.state.dr; if (x && x.id === id) { x.v === '' ? this.setState({ dr: null }) : save(+x.v); } }, fo: e => e.target.select(), ky: e => { if (e.key === 'Enter') e.target.blur(); } }; }
  renderVals() {
    const s = this.state, V = {}, end = s.have + this.earn(), R = this.reach(end), now = this.reach(s.have), go = pg => () => { this.setState({ pg, tip: null }); setTimeout(() => { const e = document.querySelector('.scp,.evq'); if (e) e.scrollTop = 0; }, 0); };
    V.pages = ['Today', 'Shop', 'Boss'].map((n, i) => ({ n, cls: s.pg === i ? 'on' : '', go: go(i) })); [V.p0, V.p1, V.p2] = [0, 1, 2].map(i => s.pg === i);
    V.left = LEFTS[0].toUpperCase() + LEFTS.slice(1); V.have = String(s.have); V.setHave = e => this.setState({ have: num(e.target.value, 99999) }); V.end = N(end);
    // what that buys, in pictures
    const buys = this.order().filter(i => R[i] > 0), open = D.goods.some((g, i) => i !== ROLLA && (s.got[i] || 0) < g[3]); V.buys = buys.slice(0, buys.length > 7 ? 6 : 7).map(i => ({ im: 'im i' + D.goods[i][1], k: R[i] > 1 ? '×' + N(R[i]) : '', n: R[i] + ' ' + D.goods[i][0] })); V.rest = '+' + (buys.length - 6); V.hr = buys.length > 7;
    V.goShop = go(1); V.warn = LEFT <= 3; V.warnT = LEFT === 1 ? 'Ends today. Buy your stuff, leftover Crests are gone tomorrow.' : LEFT + ' days left to spend your Crests.'; V.fromC = FROM === 'calendar'; V.fromH = !V.fromC;
    // today
    const row = (L, k) => L.map((q, i) => { const w = EDAY < q[2], on = !!s[k][i]; return { n: q[0], v: N(q[1]), w: w ? 'Opens ' + inDays(q[2] - EDAY) : '', hw: w, on, o: w ? 1 : on ? 2 : 0, cls: 'tkr' + (w ? ' wt' : on ? ' on' : ''), go: w ? () => {} : () => this.tick(k, i, q[1]), pr: String(on) }; }).sort((a, b) => a.o - b.o), sum = (L, k) => L.reduce((a, q, i) => a + (s[k][i] ? q[1] : 0), 0);
    V.daily = row(D.daily, 'day'); V.dS = sum(D.daily, 'day') + ' of ' + D.daily.reduce((a, q) => a + (EDAY >= q[2] ? q[1] : 0), 0); V.once = row(D.once, 'once');
    const cap = D.bash[EDAY >= D.bash[2] ? 1 : 0]; V.bOn = EDAY >= 7; V.bV = String(s.bash); V.bM = 'of ' + N(cap); V.bW = EDAY < D.bash[2] ? N(D.bash[1]) + ' from ' + DATE(D.bash[2]) : 'In all'; V.bSet = e => { const v = num(e.target.value, cap); this.setState({ bash: v, have: Math.max(0, s.have + v - s.bash) }); };
    const last = D.sign.length - 1, sg = [...new Set([EDAY, EDAY + 1, last])].filter(i => i <= last && i >= EDAY); V.hasS = sg.length > 0; V.sign = sg.map(i => ({ im: 'im i' + D.sign[i][0], n: D.sign[i][2] + (D.sign[i][1] > 1 ? ' ×' + D.sign[i][1] : ''), d: i === EDAY ? 'Today' : i === EDAY + 1 ? 'Tomorrow' : 'Day ' + (i + 1), c: 'sgt' + (i === EDAY ? ' now' : '') }));
    // the shop: what to buy, top to bottom
    const line = i => { const g = D.goods[i], k = s.got[i] || 0, roll = i === ROLLA, r = R[i] || 0, done = k >= g[3], st = s.star.includes(i), one = g[3] === 1, need = g[3] - k, n = one ? 1 : Math.min(need, s.amt[i] ?? now[i] ?? 0), cost = n * g[2], sh = done || roll ? 0 : Math.max(0, cost - s.have), over = sh > 0 && !one, set = v => this.setState({ amt: { ...s.amt, [i]: Math.max(0, Math.min(need, v)) }, dr: null });
      const F1 = this.field('b' + i, k, v => this.had(i, v)), F2 = this.field('n' + i, n, set), buy = n > 0 && !sh;
      return { i, n: g[0], w: g[4], im: 'im i' + g[1], p: N(!roll && n > 1 ? cost : g[2]), pc: 'prc' + (over ? ' ov' : ''), un: sh ? N(sh) + ' short' : N(g[2]) + ' each', hu: sh > 0 || !roll && n > 1, done, c: 'gdr' + (done ? ' dn' : !roll && !r ? ' far' : ''), row: !roll, many: !roll && !one, one, of: 'of ' + g[3], open: !done, bv: F1.v, bch: F1.ch, bbl: F1.bl, bfo: F1.fo, bky: F1.ky, nv: F2.v, nch: F2.ch, nbl: F2.bl, nfo: F2.fo, nky: F2.ky,
        t: done || one || roll || !r ? '' : N(r) + ' to buy', ht: !done && !one && !roll && r > 0, step: !roll && !one && !done, hb: !roll && !done, up: () => set(n + 1), dn: () => set(n - 1), buy: () => this.buy(i, one ? 1 : n), by: 'byb' + (buy ? '' : over ? ' ov' : ' no'), pl: n >= need ? 'no' : '', mi: n < 1 ? 'no' : '', dis: !buy, flip: () => this.had(i, done ? 0 : 1), bc: 'bgt' + (done ? ' on' : ''), bp: String(done),
        sc: 'str' + (st ? ' on' : ''), hs: !roll && !done, ns: roll || done, sp: String(st), sg: () => this.setState({ star: st ? s.star.filter(x => x !== i) : [...s.star, i] }) }; };
    // in between the ones you can pay and the rest: roughly what those buys give you
    const G = this.order().map(line), todo = G.filter(g => !g.done && g.i !== ROLLA), cut = todo.findIndex(g => g.i === R.stop), at = R.stop < 0 ? todo.length : R[R.stop] > 0 ? cut + 1 : cut; V.goods = todo.slice(0, at); V.later = todo.slice(at); V.rolla = [G.find(g => g.i === ROLLA)]; V.bought = G.filter(g => g.done); V.hb = V.bought.length > 0;
    V.gets = D.what.map(([id, n], j) => { const a = D.gives.reduce((t, x, i) => t + x[j] * (R[i] || 0), 0); return { im: 'im i' + id, n, v: '~' + N(j === 2 ? Math.round(a / 10) * 10 : a), a }; }).filter(x => x.a >= .5); V.hg = V.gets.length > 0;
    // the boss
    const bo = EDAY >= 7; V.lvT = bo ? s.lv + ' of 14' : '';
    V.levels = Array.from({ length: 14 }, (_, i) => ({ n: String(i + 1), al: 'Level ' + (i + 1), cls: !bo ? 'no' : i < s.lv ? 'on' : i === s.lv ? 'nx' : '', go: !bo ? () => {} : () => { const v = i + 1 === s.lv ? i : i + 1; this.setState({ lv: v, have: Math.max(0, s.have + 100 * (v - s.lv)) }); } }));
    V.fgt = V.daily.filter(q => q.n === 'Fight Gold Mimic');
    // the setup, tap a picture to see what it does
    V.sets = SET.map(([t, L], a) => ({ t, c: 'su' + (L.length > 4 ? '5' : '4'), l: L.map((x, b) => ({ im: 'im ' + x[0], n: x[1], big: L.length < 5, c: s.tip === a + '.' + b ? 'on' : '', go: () => this.setState({ tip: s.tip === a + '.' + b ? null : a + '.' + b }) })) })); V.tip = !!s.tip && s.pg === 2; const z = V.tip ? SET[s.tip.split('.')[0]][1][s.tip.split('.')[1]] : ['', '', '']; V.tI = 'im ' + z[0]; V.tN = z[1]; V.tT = z[2]; V.tX = () => this.setState({ tip: null }); V.bsC = 'scp ebs' + (V.tip ? ' pad2' : ''); return V;
  }
}
"""

TICK = lambda l: each(l, 't', f'<button class="{{{{t.cls}}}}" onClick="{{{{t.go}}}}" aria-pressed="{{{{t.pr}}}}"><i class="bx"></i><span class="cx1"><b>{{{{t.n}}}}</b>' + when('t.hw', '<small>{{t.w}}</small>') + f'</span><em>{CR}{{{{t.v}}}}</em></button>')
BACK = ''.join(when(k, f'<a class="bk" href="#" aria-label="{a}">' + AR.format('M15 5l-7 7 7 7') + t + '</a>') for k, a, t in (('fromH', 'Back to the home', 'Home'), ('fromC', 'Calendar', 'Calendar')))
STAR = '<svg width="22" height="22" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2.2" stroke-linejoin="round"><path d="M12 3.4l2.7 5.500 6 .9-4.400 4.200 1.100 6L12 17.200 6.600 20l1.100-6L3.300 9.800l6-.9z"/></svg>'
CHK = '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3.6" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12.500l4.500 4.500L19 7"/></svg>'


def good(l):
    inp = lambda k, a: f'<input inputmode="numeric" value="{{{{g.{k}v}}}}" onChange="{{{{g.{k}ch}}}}" onBlur="{{{{g.{k}bl}}}}" onFocus="{{{{g.{k}fo}}}}" onKeyDown="{{{{g.{k}ky}}}}" aria-label="{a} {{{{g.n}}}}">'
    had = f'<label class="had">Bought{inp("b", "Already bought:")}<small>{{{{g.of}}}}</small></label>'
    step = f'<span class="spr"><button class="{{{{g.mi}}}}" onClick="{{{{g.dn}}}}" aria-label="One less {{{{g.n}}}}">{L.MIN}</button>{inp("n", "Buy now:")}<button class="{{{{g.pl}}}}" onClick="{{{{g.up}}}}" aria-label="One more {{{{g.n}}}}">{L.PLUS}</button></span>'
    return each(l, 'g', '<div class="{{g.c}}">' + when('g.hs', f'<button class="{{{{g.sc}}}}" onClick="{{{{g.sg}}}}" aria-pressed="{{{{g.sp}}}}" aria-label="Want {{{{g.n}}}} first">{STAR}</button>') + when('g.ns', '<span class="str"></span>')
                + '<i class="{{g.im}}"></i><span class="cx1"><b>{{g.n}}' + when('g.ht', '<em>{{g.t}}</em>') + '</b>' + when('g.open', '<small>{{g.w}}</small>') + '</span>' + when('g.open', f'<span class="{{{{g.pc}}}}"><span>{CR}{{{{g.p}}}}</span>' + when('g.hu', '<small>{{g.un}}</small>') + '</span>')
                + when('g.row', '<span class="row2">' + when('g.many', had) + when('g.one', f'<button class="{{{{g.bc}}}}" onClick="{{{{g.flip}}}}" aria-pressed="{{{{g.bp}}}}"><i class="bx"></i>Bought</button>') + when('g.step', step) + when('g.hb', '<button class="{{g.by}}" onClick="{{g.buy}}" disabled="{{g.dis}}" aria-label="Buy {{g.n}}">Buy</button>') + '</span>') + '</div>')


def parts(th):
    """What the phone and the computer share: the pictures' css, every piece of the page and the script."""
    F = data(); ST = setup(); im = S.images()
    def rule(k): m = re.search(r'\.' + k + r'\{background[^}]*\}', im); assert m, k; return m[0]
    ic = ''.join(f'.i{i}{{background-image:url({trim(f"items/{i}")})}}' for i in sorted({g[1] for g in F['goods']} | {x[0] for x in F['sign'][7:]} | {x[0] for x in F['sign'][:7]} | {x[0] for x in WHAT} | {3006})) + rule('m3651') + ''.join(rule(x[0]) for _, R in ST for x in R)
    js = JS.replace('@DATA', json.dumps(F, ensure_ascii=False, separators=(',', ':'))).replace('@DAYS', S.DAYS).replace('@SET', json.dumps(ST, ensure_ascii=False, separators=(',', ':')))
    gives = '</em><em><i class="im i3007"></i>1</em><em><i class="im i23"></i>1</em>'
    return dict(ic=ic, js=js,
        prs=f'<section class="prs"><div class="pr2"><label><span class="pnw">{CR}<input inputmode="numeric" value="{{{{have}}}}" onChange="{{{{setHave}}}}" aria-label="Your Starfrost Crests"></span><small>Your Crests now</small></label>{AR.format("M4 12h15M13 6l6 6-6 6")}<div><b>{CR}{{{{end}}}}</b><small>If you do it all</small></div></div>'
            + '<button class="buy" onClick="{{goShop}}" aria-label="What that buys"><span>Buys you</span>' + each('buys', 'b', '<span class="by1" title="{{b.n}}"><i class="{{b.im}}"></i><b>{{b.k}}</b></span>') + when('hr', '<span class="by1">{{rest}}</span>') + '</button></section>',
        warn=when('warn', '<p class="wrn">{{warnT}}</p>'), day='<h3>Today<span>{{dS}}</span></h3>' + TICK('daily'),
        sign=when('hasS', '<h3 class="m">Sign-in gifts</h3><div class="sgs">' + each('sign', 'g', '<div class="{{g.c}}"><small>{{g.d}}</small><i class="{{g.im}}"></i><b>{{g.n}}</b></div>') + '</div>'),
        once='<h3>One time</h3>' + when('bOn', f'<div class="tkr bsh"><span class="cx1"><b>Win Crests in Starfrost Bash</b><small>{{{{bW}}}}</small></span><label>{CR}<input inputmode="numeric" value="{{{{bV}}}}" onChange="{{{{bSet}}}}" aria-label="Crests you won in Starfrost Bash">{{{{bM}}}}</label></div>') + TICK('once'),
        gets=when('hg', '<section class="gts"><h4>All this gets you, roughly</h4><div>' + each('gets', 'w', '<span><i class="{{w.im}}"></i><b>{{w.v}}</b><small>{{w.n}}</small></span>') + '</div></section>'),
        fight=TICK('fgt').replace('</em>', gives).replace('<i class="bx"></i>', '<i class="bx"></i><i class="im m3651"></i>') + '<h3 class="m">Levels beaten<span>{{lvT}}</span></h3><div class="lv7">' + each('levels', 'l', '<button class="{{l.cls}}" onClick="{{l.go}}" aria-label="{{l.al}}">{{l.n}}</button>') + f'</div><div class="rwt"><b>Each new level</b><em>{CR}100{gives}</div>',
        setup='<h3>Setup</h3><section class="sup">' + each('sets', 'q', '<h4>{{q.t}}</h4><div class="{{q.c}}">' + each('q.l', 'z', '<button class="{{z.c}}" onClick="{{z.go}}" aria-label="{{z.n}}"><i class="{{z.im}}"></i>' + when('z.big', '<span>{{z.n}}</span>') + '</button>') + '</div>') + '<a class="stp1" href="#" aria-label="Open your profile">Change it</a></section>',
        tip=when('tip', '<div class="wht"><i class="{{tI}}"></i><div><b>{{tN}}</b><p>{{tT}}</p></div><button onClick="{{tX}}" aria-label="Close">×</button></div>'))


def board(th=''):
    A = parts(th)
    head = '<div class="epc"></div><div class="tpp">' + BACK + '<span class="gr1"></span></div>' + L.TABS + '<div class="ent"><h2>Starfrost Fete</h2><span>{{left}}</span></div>' + A['prs']
    today = '<div class="scp">' + A['warn'] + A['day'] + A['sign'] + A['once'] + '</div>'
    shop = '<div class="scp esh">' + A['warn'] + good('goods') + A['gets'] + good('later') + good('rolla') + when('hb', '<h3>Bought</h3>' + good('bought')) + '</div>'
    boss = '<div class="{{bsC}}">' + A['fight'] + A['setup'] + '</div>'
    c = L.css('event_phone.css', th, EPIC=url('event_209_head.jpg'), ESNOW=url('event_209_snow.png'))
    return css() + f'<style>{A["ic"]}{c}</style><div class="R {th or "lt"} fh phl evp">{head}' + when('p0', today) + when('p1', shop) + when('p2', boss) + A['tip'] + P.rest('', 'Event_Phone', th) + '</div><!--SCRIPT-->' + P.FACEJS + A['js']


HOME = '<nav class="tools"><div class="tl"><a class="find" href="#" aria-label="Back to the home"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 11.5 12 4.5l8 7"></path><path d="M6.5 10.5V19h11v-8.5"></path></svg></a><em>Home</em></div></nav>'


def desk(th=''):
    """The same page on a computer: the painting with your Crests and what they get you on the left, the tabs on the right. p_event.py makes the boards from it."""
    import kit, p_pets3 as P3
    A = parts(th); read = lambda f: open(os.path.join(L.HERE, f), encoding='utf-8').read(); sc = lambda t: f'<div class="sc evq">{t}</div>'; shp = lambda t: f'<div class="shp">{t}</div>'
    c = read('event_phone.css') + read('event_desk.css')
    for a, b in (('EPIC', url('event_209_head.jpg')), ('ESNOW', url('event_209_snow.png')), ('EVB', url('event_209_bg.jpg')), ('F1', L.F1), ('F2', L.F2)): c = c.replace(a, b)
    body = (HOME + '<div class="evn"><h1>Starfrost Fete</h1><p>{{left}}</p></div><div class="lc">' + A['prs'] + A['gets'] + '</div><section class="pn"><nav class="bar2 tb3">' + each('pages', 'x', '<button class="{{x.cls}}" onClick="{{x.go}}">{{x.n}}</button>') + '</nav>'
            + when('p0', sc(A['warn'] + '<div class="two"><div>' + A['day'] + '</div><div>' + A['once'] + '</div></div>' + A['sign']))
            + when('p1', sc(A['warn'] + shp(good('goods')) + shp(good('later') + good('rolla')) + when('hb', '<h3 class="m">Bought</h3>' + shp(good('bought')))))
            + when('p2', sc('<div class="two ebs"><div>' + A['fight'] + A['tip'] + '</div><div>' + A['setup'] + '</div></div>')) + '</section>')
    new = P3.NEW.replace('FXS', '').replace('SHT', '1').replace('SKY', '#22404d')
    return css() + P3.OLD.replace('REEL', '') + f'<style>{kit.CSS}{new}{A["ic"]}{c}</style><div class="R {th or "lt"} evp evd" style="width:1440px;height:900px"><div class="ebg"></div>{body}</div><!--SCRIPT-->' + A['js'].replace('tip: null }; }', "tip: '0.0' }; }").replace('tip: null }); setTimeout', "tip: '0.0' }); setTimeout")      # there is room, so the first piece of the setup is open


BOARDS = [(f'Event_Phone_{s}.dc.html', f'Event page · phone · {n} (new)', (lambda th=th: board(th)), 390, 844) for th, s, n in (('', 'L', 'day'), ('dk', 'D', 'night'))]
