"""Calendar on a phone (30 Dec): the month, what is coming up, and the whole plan season by season. Dates, bars and levels are p_calendar.py's own, so the phone and the home panel agree.
Six seasons and the first days. A season that is not out yet is not here at all: it comes with the release (notes/release_gate.md)."""
import json, os
import kit, p_calendar as K, p_setup as S, phonelist as L, p_phonehome as P
from p_one import css, trim, url
from p_relics3 import each, when

X = '<button class="x" onClick="{{pkX}}" aria-label="Close">×</button>'
AR = lambda d: f'<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="{d}"/></svg>'
TK = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12.500l4.500 4.500L19 7"/></svg>'
# the last days of a season (game text): extra levels become Primostars, unclaimed Bed EXP and Stamina are cleared, the worn gear is locked in the Season Gear Showcase
END = [('items/61', 'Keep levelling past @', 'Extra levels turn into Primostars'), ('items/57', 'Collect your Bed EXP and Stamina', 'What you leave there is gone'), ('equipment/20600', 'Wear your best gear', 'It stays on show and gives bonus stats')]
BG = lambda k: f'background-image:url({k})'


def data():
    return dict(isl=[dict(n=x['n'], cls=x['cls']) for x in S.P3.data()['isl']], srv=S.SERVER, cru=S.crucible(), end=[dict(st=BG(trim(i)), n=n, w=w) for i, n, w in END],
                art={k: BG(url(f'poster_{k}.jpg')) for k in ('fete', 'isle12', 'isle13', 'isle14', 'rank')})


JS = """
const D = @DATA, DAYMS = 864e5, TODAY_ = Math.floor(Date.now() / DAYMS), SDAY = v => Date.parse(v + 'T00:00:00Z') / DAYMS, SKEY = 'sxs.server.start';
@DAYS
try { localStorage.setItem('sxs.from', 'calendar'); } catch {}
const SGET = () => { try { const v = localStorage.getItem(SKEY); return /^\\d{4}-\\d\\d-\\d\\d$/.test(v || '') && SDAY(v) <= TODAY_ ? v : D.srv; } catch { return D.srv; } };
@CRUC
@CAL
const FMT = (d, o) => new Date(d * DAYMS).toLocaleDateString('en-GB', { ...o, timeZone: 'UTC' }), LONG = d => FMT(d, { day: 'numeric', month: 'short', year: 'numeric' }), YM = d => { const x = new Date(d * DAYMS); return x.getUTCFullYear() * 12 + x.getUTCMonth(); }, M1 = m => Date.UTC(Math.floor(m / 12), m % 12, 1) / DAYMS;
// name, first and last server day, island, rank you reach first, painting
const SEAS = [['First days', 1, 11, 1, 'isle12'], ['Witching Hours', 12, 46, 2, 'isle13'], ['Crossed Paths', 47, 113, 3, 'isle14'], ['Season 3', 114, 214, 4], ['Season 4', 215, 315, 5], ['Season 5', 316, 416, 6], ['Season 6', 417, 0, 7]];
const CAP = [40, 70, 100, 130, 160, 190, 220, 250], CIM = (i, c) => i > 1 ? 'im kem ke' + i + c : 'im kc' + (i ? c : c < 2 ? 4 : 5);
class Component extends DCLogic {
  constructor(p) { super(p); const srv = SGET(), sd = TODAY_ - SDAY(srv) + 1; this.state = { pg: 0, m: YM(TODAY_), day: 0, cls: 0, srv, pan: false, sea: SEAS.findIndex(s => sd >= s[1] && (!s[2] || sd <= s[2])) };
    this.srvIn = e => { if (!e || e.srv_) return; e.srv_ = 1; e.addEventListener('change', () => { if (!/^\\d{4}-\\d\\d-\\d\\d$/.test(e.value) || SDAY(e.value) > TODAY_) { e.value = this.state.srv; return; } try { localStorage.setItem(SKEY, e.value); } catch {} this.setState({ srv: e.value, m: YM(TODAY_) }); }); };
    this.swp = e => { if (!e || e.swp_) return; e.swp_ = 1; this.el = e; this.top(); let x = 0, y = 0; e.addEventListener('touchstart', t => { x = t.touches[0].clientX; y = t.touches[0].clientY; }, { passive: true }); e.addEventListener('touchend', t => { const q = t.changedTouches[0], dx = q.clientX - x; if (Math.abs(dx) > 60 && Math.abs(dx) > 2 * Math.abs(q.clientY - y)) this.step(dx < 0 ? 1 : -1); }); }; }
  // the month opens on this week, with the week before still in sight
  top() { setTimeout(() => { const e = this.el, L = e ? [...e.querySelectorAll('.cwk')] : [], n = L[L.findIndex(x => x.classList.contains('nw')) - 1]; if (e) e.scrollTop = n ? n.offsetTop - 29 : 0; }, 0); }
  all() { const s = this.state, k = s.srv + s.cls; if (this.k === k) return this.c; this.k = k; const C = CALX(s.srv, s.cls), CR = CRUC(s.srv), ch = TODAY_ + (CHAOS >= EDAY ? CHAOS - EDAY : 14); for (const e of [...C.big, ...C.ev]) { e.im = e.im.replace('im pi ', 'im rnd '); if (e.a <= TODAY_ && e.tip) e.tip = e.tip.replace(/^Save/, 'Use'); } C.day = [...C.big.map(b => ({ ...b, big: 1, tip: b.s })), ...C.ev, ...C.lv.map(l => ({ ...l, b: l.a, lv: 1 }))];
    C.more = [...(CR[1] ? [{ n: D.cru.n[CR[1][0]], im: 'im m' + D.cru.im[CR[1][0]], a: CR[1][1], b: CR[1][2], tip: 'Crucible of Hieromon' }] : []), { n: 'Chaos Tyrant', im: 'im m3803', a: ch, b: ch, tip: 'With the Chaos Invasion' }]; return this.c = C; }
  lim() { return [YM(SDAY(this.state.srv)), YM(Math.max(...this.all().big.map(b => b.a)))]; }
  step(n) { const [a, b] = this.lim(), m = this.state.m + n; if (m >= a && m <= b) { this.setState({ m, day: 0 }); this.top(); } }
  weeks() { const s = this.state, C = this.all(), a = M1(s.m), z = M1(s.m + 1) - 1, w0 = a - (a + 3) % 7, out = [], s0 = SDAY(s.srv);
    for (let w = Math.max(w0, s0 - (s0 + 3) % 7); w <= z; w += 7) {
      const inW = [...C.big.map(b => ({ ...b, k: 9, b: b.a + 6 })), ...C.lv.map(e => ({ ...e, k: 8, b: e.a, lv: 1 })), ...C.ev].filter(e => e.b >= w && e.a < w + 7), ord = [9, 5, 8, 2, 0, 3, 1, 4].filter(k => inW.some(e => e.k === k));
      const bars = inW.map(e => { const p = Math.max(0, e.a - w), q = Math.min(6, e.b - w); return { im: e.im, n: q - p >= 2 ? e.n : '', cls: 'cbr k' + e.k + (e.a < w ? ' nl' : '') + (e.b > w + 6 ? ' nr' : '') + (q - p < 2 ? ' s1' : ''), st: `grid-column:${p + 1}/${q + 2};grid-row:${ord.indexOf(e.k) + 2}` }; });
      out.push({ c: 'cwk' + (bars.length ? '' : ' em') + (w <= TODAY_ && w + 6 >= TODAY_ ? ' nw' : ''), bars, days: [...Array(7).keys()].map(i => { const d = w + i, o = d < a || d > z; return { n: new Date(d * DAYMS).getUTCDate(), al: FMT(d, { weekday: 'long', day: 'numeric', month: 'long' }), cls: 'cdy' + (o ? ' o' : d < TODAY_ ? ' p' : '') + (d === TODAY_ ? ' t' : '') + (d === s.day ? ' on' : ''), st: `grid-column:${i + 1};grid-row:1/${ord.length + 2}`, go: () => this.setState({ day: d }) }; }) }); }
    return out; }
  renderVals() {
    const s = this.state, C = this.all(), s0 = SDAY(s.srv), SD = TODAY_ - s0 + 1, [lo, hi] = this.lim(), V = {}, y1 = d => d - TODAY_ > 330;
    V.pages = ['Month', 'Coming up', 'Seasons'].map((n, i) => ({ n, cls: s.pg === i ? 'on' : '', go: () => this.setState({ pg: i, day: 0 }) })); [V.p0, V.p1, V.p2] = [0, 1, 2].map(i => s.pg === i);
    const isl = Math.max(0, SEAS.findIndex(q => SD >= q[1] && (!q[2] || SD <= q[2]))); V.wC = CIM(SEAS[isl][3], s.cls); V.wN = 'Server day ' + SD; V.back = s.pg === 0 && s.m !== YM(TODAY_); V.toNow = () => { this.setState({ m: YM(TODAY_), day: 0 }); this.top(); };
    V.pick = s.pan; V.veil = s.pan || !!s.day; V.pkG = () => this.setState({ pan: !s.pan, day: 0 }); V.pkX = () => this.setState({ pan: false, day: 0 }); V.srvV = s.srv; V.srvM = new Date().toISOString().slice(0, 10); V.srvR = this.srvIn; V.swp = this.swp;
    V.oC = [0, 1, 2, 3].map(c => ({ n: D.isl[1].cls[c], im: 'im kc' + c, c: s.cls === c ? 'on' : '', go: () => this.setState({ cls: c }) }));
    // the month and its painting: the island that opens in it, the event of the day, else the season's own
    const m1 = M1(s.m), open = C.big.find(b => YM(b.a) === s.m), art = open && open.n === 'Loong Haven' ? 'isle14' : s.m === YM(D0 / DAYMS) ? 'fete' : !open && m1 < s0 + 47 ? 'isle13' : !open && m1 < s0 + 114 ? 'isle14' : 'rank';
    V.mn = FMT(m1, { month: 'long' }); V.my = FMT(m1, { year: 'numeric' }); V.art = D.art[s.pg ? 'rank' : art]; V.pv = 'arw' + (s.m > lo ? '' : ' no'); V.nx = 'arw' + (s.m < hi ? '' : ' no'); V.goP = () => this.step(-1); V.goN = () => this.step(1); V.weeks = V.p0 ? this.weeks() : [];
    // one day
    V.dOn = !!s.day; V.rows = [];
    if (s.day) { const d = s.day, r = C.day.filter(e => e.big ? e.a === d : e.a <= d && e.b >= d).sort((a, b) => !!b.big - !!a.big || !!b.lv - !!a.lv || a.b - b.b); V.dN = FMT(d, { weekday: 'long', day: 'numeric', month: 'long' }); V.dS = d >= s0 ? 'Server day ' + (d - s0 + 1) : ''; V.dT = d === TODAY_; V.dE = !r.length && !C.more.some(e => e.a <= d && e.b >= d);
      V.rows = [...r, ...C.more.filter(e => e.a <= d && e.b >= d)].map(e => ({ im: e.im, n: e.big ? e.n + ' opens' : e.n, d: e.big || e.lv || e.a === e.b ? '' : e.b === d ? 'Last day' : e.a === d ? 'Starts, until ' + SHD(e.b) : 'Until ' + SHD(e.b), s: e.lv ? 'The target ' + e.tip : e.tip || '', hs: !!(e.tip), lk: e.n === 'Starfrost Fete' && !e.big, nl: e.n !== 'Starfrost Fete' || !!e.big }));
      const lim = [M1(lo), M1(hi + 1) - 1], mv = n => () => { const q = d + n; if (q >= lim[0] && q <= lim[1]) this.setState({ day: q, m: YM(q) }); }; V.dP = mv(-1); V.dNx = mv(1); }
    // what comes next, every event once
    const seen = {}, soon = V.p1 ? [...[...C.big.map(b => ({ ...b, tip: b.s })), ...C.ev].filter(e => e.a > TODAY_).sort((a, b) => a.a - b.a).filter(e => !seen[e.n] && (seen[e.n] = 1)), ...C.more.filter(e => e.a > TODAY_)].sort((a, b) => a.a - b.a) : [], ms = [...new Set(soon.map(e => YM(e.a)))];
    V.months = ms.map(m => ({ n: FMT(M1(m), { month: 'long', ...(m - YM(TODAY_) > 11 || Math.floor(m / 12) > new Date().getUTCFullYear() ? { year: 'numeric' } : {}) }), rows: soon.filter(e => YM(e.a) === m).map(e => ({ im: e.im, n: e.n, s: e.tip || '', hs: !!e.tip, d: e.b && e.b !== e.a ? RNG(e) : SHD(e.a), w: INN(e.a - TODAY_), go: () => this.setState({ pg: 0, m, day: e.a }) })) }));
    // the whole plan. Levels are the planner's days
    V.seas = !V.p2 ? [] : SEAS.map(([n, a, b, i, art], j) => { const A = s0 + a - 1, B = b ? s0 + b - 1 : 0, now = SD >= a && (!b || SD <= b), past = !!b && SD > b, on = s.sea === j, era = C.big.find(x => x.n === D.isl[i].n);
      const lv = C.lv.filter(l => l.a >= A && (!B || l.a <= B)).map(l => ({ im: l.im, n: l.n, s: l.tip, d: (l.a < TODAY_ ? '' : 'about ') + SHD(l.a), c: l.a < TODAY_ ? 'slv dn' : 'slv' }));
      return { n, i: D.isl[i].n, im: 'im ki' + i, c: 'sea' + (now ? ' now' : past ? ' past' : '') + (on ? ' op' : ''), d: (B ? SHD(A) + ' – ' : 'From ') + (YM(A) - YM(TODAY_) > 11 ? LONG(B || A) : SHD(B || A)), t: now ? B ? B - TODAY_ + 1 + ' days left' : 'Now' : past ? 'Done' : INN(A - TODAY_), on, ex: on ? 'true' : 'false', go: () => this.setState({ sea: on ? -1 : j }),
        ha: !!art, art: art ? D.art[art] : '', ci: CIM(i, s.cls), cn: D.isl[i].cls[s.cls], cf: CAP[i - 1], cp: CAP[i], nd: era ? era.s : '', hn: !!era, xs: (era && era.xs || []).slice(1).map(x => ({ im: x.im.replace(' ti', ''), n: x.n })), hx: !!(era && era.xs.length > 1), lv, hl: lv.length > 0,
        end: now && i > 1 ? D.end.map(q => ({ st: q.st, n: q.n.replace('@', CAP[i]), w: q.w })) : [], he: now && i > 1 }; });
    return V;
  }
}
"""


def board(th=''):
    src = S.LOGIC; a = src.index('const CRUC = '); cruc = src[a:src.index('\n', a)]
    cs = K.CSS; sheet = cs[cs.index('.im.cs{'):cs.index('\n.ti{')].replace('SHEET', f'url({url("calendar_sheet.webp")})')
    ic = kit.images() + sheet + f'.im.whl_{{background-image:url({url("isle_whaleback.png")})}}.im.kem.kem{{background-image:url({url("class_emblems.webp")});background-size:400% 600%!important}}' + ''.join(f'.im.ke{r + 2}{c}{{background-position:{c / 3 * 100:.3f}% {r * 20}%!important}}' for r in range(6) for c in range(4))
    ic += ''.join(f'.i{i}{{background-image:url({trim(f"items/{i}")})}}' for i in (17, 58, 261, 262, 3000, 3002, 3006, 3007, 74003)) + mons()
    row = lambda r, w='': f'<i class="{{{{{r}.im}}}}"></i><span class="cx1"><b>{{{{{r}.n}}}}</b>' + when(r + '.hs', f'<small>{{{{{r}.s}}}}</small>') + f'</span><span class="cdt"><b>{{{{{r}.d}}}}</b>{w}</span>'
    month = ('<div class="scp cmo" ref="{{swp}}"><div class="cdn"><i>Mon</i><i>Tue</i><i>Wed</i><i>Thu</i><i>Fri</i><i>Sat</i><i>Sun</i></div>'
             + each('weeks', 'w', '<div class="{{w.c}}">' + each('w.days', 'd', '<button class="{{d.cls}}" style="{{d.st}}" onClick="{{d.go}}" aria-label="{{d.al}}"><span>{{d.n}}</span></button>') + each('w.bars', 'b', '<div class="{{b.cls}}" style="{{b.st}}"><i class="{{b.im}}"></i><b>{{b.n}}</b></div>') + '</div>') + '</div>')
    soon = '<div class="scp csn">' + each('months', 'm', '<h3>{{m.n}}</h3>' + each('m.rows', 'r', '<button class="crw" onClick="{{r.go}}">' + row('r', '<small>{{r.w}}</small>') + '</button>')) + '</div>'
    sea = ('<div class="scp cse">' + each('seas', 'q', '<section class="{{q.c}}"><button class="shd" onClick="{{q.go}}" aria-expanded="{{q.ex}}"><i class="{{q.im}}"></i><span class="cx1"><b>{{q.n}}</b><small>{{q.i}}</small></span><span class="cdt"><b>{{q.t}}</b><small>{{q.d}}</small></span></button>'
           + when('q.on', '<div class="sbd">' + when('q.ha', '<div class="spc" style="{{q.art}}"></div>')
                  + '<div class="sgo"><span><i class="{{q.ci}}"></i><span class="sg2"><small>You become</small><em>{{q.cn}}</em></span></span><span class="sg2"><small>Highest level</small><em>{{q.cf}}<i>→</i>{{q.cp}}</em></span></div>'
                  + when('q.hx', '<h4>New to play</h4><div class="snw">' + each('q.xs', 'x', '<span><i class="{{x.im}}"></i>{{x.n}}</span>') + '</div>')
                  + when('q.hl', '<h4>Levels to reach</h4>' + each('q.lv', 'l', '<div class="{{l.c}}"><i class="{{l.im}}"></i><b>{{l.n}}</b><small>{{l.s}}</small><em>{{l.d}}</em></div>'))
                  + when('q.he', '<h4>Before it ends</h4>' + each('q.end', 'x', '<div class="sen"><i class="pi" style="{{x.st}}"></i><span class="cx1"><b>{{x.n}}</b><small>{{x.w}}</small></span></div>')) + '</div>') + '</section>') + '</div>')
    day = when('dOn', f'<aside class="crd cdc">{X}<div class="chd"><h2>{{{{dN}}}}</h2><small>{{{{dS}}}}</small></div><div class="cdl">' + when('dT', '<a class="ctd" href="#" aria-label="Back to the home">Today’s list</a>') + each('rows', 'r', when('r.lk', '<a class="crw" href="#" aria-label="Event page">' + row('r') + AR('M9 5l7 7-7 7') + '</a>') + when('r.nl', '<div class="crw">' + row('r') + '</div>')) + when('dE', '<p>Nothing special. Your daily list as usual.</p>')
               + f'</div><div class="cnv"><button onClick="{{{{dP}}}}" aria-label="The day before">{AR("M15 5l-7 7 7 7")}</button><button onClick="{{{{dNx}}}}" aria-label="The day after">{AR("M9 5l7 7-7 7")}</button></div></aside>')
    pick = when('pick', '<section class="sht pks"><h4>Your plan is for</h4>' + L.IC('oC') + '<h4>Your server opened on</h4><input type="date" value="{{srvV}}" max="{{srvM}}" ref="{{srvR}}" aria-label="The day your server opened"></section>')
    c = L.css('cal_phone.css', th)
    top = '<div class="tpp"><button class="wh" onClick="{{pkG}}" aria-label="Class and server day"><i class="{{wC}}"></i><span>{{wN}}</span></button><span class="gr1"></span>' + when('back', '<button onClick="{{toNow}}">Today</button>') + '</div>'
    head = '<div class="cpt2 {{hc}}" style="{{art}}"></div>' + when('p0', f'<div class="cmh"><h2>{{{{mn}}}} <em>{{{{my}}}}</em></h2><button class="{{{{pv}}}}" onClick="{{{{goP}}}}" aria-label="The month before">{AR("M15 5l-7 7 7 7")}</button><button class="{{{{nx}}}}" onClick="{{{{goN}}}}" aria-label="The month after">{AR("M9 5l7 7-7 7")}</button></div>')
    js = JS.replace('@DATA', json.dumps(data(), ensure_ascii=False)).replace('@DAYS', S.DAYS).replace('@CRUC', cruc).replace('@CAL', K.JS)
    return css() + f'<style>{ic}{c}</style><div class="R {th or "lt"} fh phl clp">{head.replace(" {{hc}}", "")}{top}{L.TABS}' + when('p0', month) + when('p1', soon) + when('p2', sea) + L.VEIL + pick + day + P.rest('', 'Calendar_Phone', th) + '</div><!--SCRIPT-->' + P.FACEJS + js


def mons():
    """The bosses' faces, the same as in the fights at home."""
    import re
    s = S.images(); o = ''
    for k in ['3803'] + [str(x) for x in S.crucible()['im']]:
        m = re.search(r'\.m' + k + r'\{[^}]*\}', s); assert m, k; o += m[0]
    return o


BOARDS = [(f'Calendar_Phone_{s}.dc.html', f'Calendar · phone · {n}', (lambda th=th: board(th)), 390, 844) for th, s, n in (('', 'L', 'day'), ('dk', 'D', 'night'))]
