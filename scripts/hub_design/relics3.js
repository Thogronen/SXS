@KIT
// Relics page. One brain for the computer and the phone layout. Every relic you own gives its stats; the four per element on display count 20% more.
const D = @DATA, OWN0 = @OWN;
const P = {}; D.relics.forEach(p => { P[p.id] = p; });
const EL = ['Wind', 'Water', 'Fire', 'Light', 'Dark'], QN = ['Rare', 'Epic', 'Legendary', 'Mythic'], FIGHT = ['Monsters', 'Arena'], FSAY = ['against monsters', 'in the Arena'], VIEWS = ['No stars', 'As I have them', 'All stars'];
const MUL = [1, 1.2, 1.4, 1.6, 1.8, 2, 4], MUE = [1, 1.1, 1.2, 1.3, 1.4, 1.5, 2];
const fmt = n => String(Math.round(n)).replace(/\B(?=(\d{3})+$)/g, ',');
const pct = v => { const p = 100 * (Math.exp(v / 1e4) - 1); return (p < 9.95 ? p.toFixed(1) : String(Math.round(p))) + '%'; };
const stars = k => k + (k === 1 ? ' star' : ' stars');
const shutF = (isl, f) => !isl && f === 1;
const row5 = k => k === 6 ? [{ cls: 'rsx p6' }] : [...Array(5)].map((_, i) => ({ cls: 'rsx' + (i < k ? '' : ' no') }));
class Component extends DCLogic {
  constructor(props) { super(props); this.state = { tab: 0, isl: 1, cls: 0, f: 0, el: 0, rel: null, pv: null, own: { ...OWN0 }, line: {}, view: 0, edit: false, snap: null, mine: false, pick: false }; }
  reg(x) { return P[x].r === 99 ? 0 : P[x].r; }
  val(x, i, c, f, k) { const a = D.vals[x][i]; return a && a !== 1 && a[f][c] ? a[f][c][k] : 0; }
  stars(x, own = this.state.own, view = this.state.view) { return view === 2 ? 6 : view === 1 && own[x] != null ? own[x] : 0; }
  // rated against the best relic of the same element: without stars, or with all of them when you look at "All stars"
  rate(x, i, c, f, k, view = this.state.view) { return this.val(x, i, c, f, k) / D.top[P[x].e][i][f][c][view === 2 ? 1 : 0]; }
  tier(x, i, c, f = this.state.f, k = this.stars(x)) { return this.reg(x) > i || shutF(i, f) ? '–' : LETTER(this.rate(x, i, c, f, k)); }
  setOwn(x, v) { const o = { ...this.state.own }, e = P[x].e, ln = { ...this.state.line }; if (v == null) { delete o[x]; delete ln[e]; } else o[x] = v; this.setState({ own: o, line: ln }); }
  mine(e, i) { const s = this.state; return Object.keys(s.own).map(Number).filter(x => P[x].e === e && this.reg(x) <= i); }
  auto(e) { const s = this.state, v = x => this.val(x, s.isl, s.cls, s.f, s.own[x]); return this.mine(e, s.isl).sort((a, b) => v(b) - v(a)).slice(0, 4); }
  four(e) { const l = this.state.line[e]; return l && l.every(x => this.reg(x) <= this.state.isl) ? l : this.auto(e); }
  show(x) { const s = this.state, e = P[x].e, l = this.four(e).slice(), v = y => this.val(y, s.isl, s.cls, s.f, s.own[y]); if (l.length < 4) l.push(x); else l[l.indexOf(l.slice().sort((a, b) => v(a) - v(b))[0])] = x; this.setState({ line: { ...s.line, [e]: l } }); }
  gives(x, i, k) { const p = P[x], v = p.v[Math.max(i, this.reg(x))]; return [[p.a, p.pc ? (v[0] * MUL[k]).toFixed(1) + '%' : fmt(v[0] * MUL[k])], [p.b, fmt(v[1] * MUE[k])]]; }
  card(x, o) {
    const s = this.state, p = P[x], own = s.own[x], k = o.k == null ? this.stars(x) : o.k, g = this.gives(x, s.isl, k), late = this.reg(x) > s.isl;
    const kc = kitCard({ n: p.n, im: 'rs r' + x, l1: g[0].join(' '), l2: g[1].join(' '), kind: 'stars', q: p.q, own, isl: s.isl, cls: s.cls, rates: late ? null : D.isl.slice(0, 4).map((_, c) => this.tier(x, s.isl, c, s.f, k)), note: 'Opens on ' + D.isl[this.reg(x)].n,
      where: [[p.r === 99 ? 'cal' : 'ki' + p.r, p.r === 99 ? 'From an event' : D.isl[p.r].n + ' chests']], pick: v => this.setOwn(x, v), remove: () => this.setOwn(x, null), ...o });
    return { ...kc, cls: kc.cls + (p.n.length > 20 ? ' lg4' : p.n.length > 17 ? ' lg3' : ''), id: x, st: row5(own == null ? 0 : own), has: own != null && !o.edit, l: g.map(q => q.join(' ').replace(/ /g, '\u00a0')).join(' · '), rw: 'rw' + (own == null ? ' un' : ''), ric: 'ric g' + p.q, noEdit: !o.edit };
  }
  renderVals() {
    const s = this.state, I = D.isl[s.isl], set = o => () => this.setState(o), open = x => set({ rel: x, el: P[x].e, pv: null, tab: 0, edit: false, snap: null, pick: false }), home = { rel: null, pv: null };
    const F4 = EL.map((_, e) => this.four(e)), un = Object.keys(s.own).map(Number).filter(x => this.reg(x) <= s.isl), on = F4.flat();
    const total = un.reduce((a, x) => a + this.val(x, s.isl, s.cls, s.f, s.own[x]) / (on.includes(x) ? 1 : 1.2), 0);
    const V = {
      shelves: EL.map((n, e) => ({ n, im: 'el' + e, cls: 'shf sh' + e + (e === s.el ? ' on' : ''), tab: e === s.el ? 'on' : '', go: set({ el: e, ...home, tab: 0, pick: false }), items: [0, 1, 2, 3].map(j => { const x = F4[e][j]; return x ? { im: 'im rs r' + x, n: P[x].n, cls: 'rel' + (x === s.rel ? ' now' : ''), st: row5(s.own[x]).filter(q => !q.cls.includes(' no')), go: open(x) } : { im: 'mt', n: 'Empty place', cls: 'rel', st: [], go: set({ el: e, ...home, tab: 0 }) }; }) })),
      total: pct(total), notBest: EL.some((_, e) => F4[e].slice().sort().join() !== this.auto(e).sort().join()), useBest: set({ line: {} }),
      tab0: s.tab === 0 ? 'on' : '', tab1: s.tab === 1 ? 'on' : '', go0: set({ tab: 0, ...home }), go1: set({ tab: 1, edit: false, snap: null, ...home }),
      classes: CLSON(s.isl).map(c => ({ im: CLSIM(s.isl, c), n: I.cls[c], cls: c === CLSAT(s.isl, s.cls) ? 'on' : '', go: set({ cls: c }) })),
      islands: D.isl.map((x, i) => ({ n: x.n, max: '', im: 'ki' + i, cls: i === s.isl ? 'on' : '', go: () => this.setState({ isl: i, f: shutF(i, s.f) ? 0 : s.f }) })),
      fights: FIGHT.map((n, f) => ({ n, tip: shutF(s.isl, f) ? 'Opens on Cinder Ridge' : '', cls: shutF(s.isl, f) ? 'shut' : f === s.f ? 'on' : '', go: shutF(s.isl, f) ? NOP : set({ f }) })),
      views: VIEWS.map((n, v) => ({ n, cls: v === s.view ? 'on' : '', go: set({ view: v }) })),
      islIm: 'ki' + s.isl, islN: I.n, clsIm: CLSIM(s.isl, s.cls), clsN: I.cls[s.cls], fN: FIGHT[s.f], picking: s.pick, openPick: set({ pick: true }), shutPick: set({ pick: false }), stay: e => { if (e && e.stopPropagation) e.stopPropagation(); },
      edit: s.edit, canEdit: s.tab === 0 && s.rel == null && !s.edit, startEdit: set({ edit: true, snap: { own: s.own } }), stopEdit: set({ edit: false, snap: null }),
      canMine: !s.edit && s.rel == null, mineCls: 'otg' + (s.mine ? ' on' : ''), minePr: String(s.mine), flipMine: set({ mine: !s.mine }),
      isList: s.tab === 0 && s.rel == null, isRel: s.tab === 0 && s.rel != null, isSets: s.tab === 1, toList: set(home), elN: EL[s.el], elIm: 'el' + s.el, one: s.shelf,
      bands: [], sets: [], none: false, d: {}
    };
    V.sh = V.shelves[s.el];
    if (V.isList) {
      const o = s.snap ? s.snap.own : s.own, k = x => this.stars(x, o), sc = x => this.rate(x, s.isl, s.cls, s.f, k(x));
      const all = D.relics.filter(p => p.e === s.el && this.reg(p.id) <= s.isl).map(p => p.id).sort((a, b) => sc(b) - sc(a)), see = all.filter((x, i) => s.mine && !s.edit ? s.own[x] != null : i < 12 || o[x] != null);
      V.bands = ['SS', 'S', 'A', 'B', 'C'].map(t => ({ t, tc: 'lt' + t, cards: see.filter(x => this.tier(x, s.isl, s.cls, s.f, k(x)) === t).map(x => this.card(x, { edit: s.edit, go: open(x) })) })).filter(b => b.cards.length); V.none = !V.bands.length;
    }
    if (V.isRel) V.d = this.detail(s.rel, I, set, open);
    if (V.isSets) {
      const v = q => { const a = q.v[s.isl]; return a ? a[s.f][s.cls] : 0; }, n = q => q.p.filter(x => s.own[x] != null).length;
      V.sets = D.sets.filter(q => v(q) && (!s.mine || n(q))).sort((a, b) => v(b)[0] - v(a)[0]).filter((q, i) => i < 8 || n(q) > 1).map(q => { const h = n(q), lo = h === 4 ? Math.min(...q.p.map(x => s.own[x])) : -1;
        return { n: q.n, im: q.e < 0 ? 'mt' : 'el' + q.e, worth: pct(v(q)[0]), have: h + ' of 4', items: q.p.map(x => ({ im: 'im rs r' + x, n: P[x].n, cls: 'sri' + (s.own[x] == null ? ' un' : ''), st: s.own[x] == null ? [] : row5(s.own[x]).filter(z => !z.cls.includes(' no')), go: open(x) })), steps: ['All four', 'All at 3 stars', 'All at 6 stars'].map((t, i) => ({ t, b: q.b[i].join(', '), cls: lo >= [0, 3, 6][i] ? 'stp3 ok' : 'stp3' })) }; });
      V.none = !V.sets.length;
    }
    return V;
  }
  detail(x, I, set, open) {
    const s = this.state, p = P[x], own = s.own[x], base = own == null ? 0 : own, k = s.pv == null ? base : s.pv, r0 = this.reg(x), late = r0 > s.isl, on = this.four(p.e).includes(x), v = q => this.val(x, s.isl, s.cls, s.f, q), ORD = ['–', 'C', 'B', 'A', 'S', 'SS'];
    const rows = FIGHT.map((n, f) => ({ n, cells: D.isl.map((_, i) => { const t = this.tier(x, i, s.cls, f, k), d = ORD.indexOf(t) - ORD.indexOf(this.tier(x, i, s.cls, f, base)); return { t, a: d > 0 ? 'hi' : d < 0 ? 'lo' : 'no', cls: i === s.isl && f === s.f ? 'on' : r0 > i || shutF(i, f) ? 'na' : '', go: shutF(i, f) ? NOP : set({ isl: i, f }) }; }) }));
    const rk = q => q === x ? k : this.stars(q, s.own, s.view === 2 ? 2 : 1), sc = q => this.val(q, s.isl, s.cls, s.f, rk(q)), every = D.relics.filter(q => q.e === p.e && this.reg(q.id) <= s.isl).map(q => q.id).sort((a, b) => sc(b) - sc(a)), at = every.indexOf(x), top = at < 6 ? every.slice(0, 6) : every.slice(0, 5).concat([x]);
    const c = this.card(x, { edit: true, where: null, own: k, k, word: k === own ? stars(k) : 'Preview: ' + stars(k), pick: q => this.setState({ pv: q }), remove: null });
    const co = D.cost[p.q], uni = D.uni[p.q] + ' ' + QN[p.q] + ' Universal Relic Shards', from = own == null ? -1 : own, need = k > from ? [Math.min(k, 5) > from ? fmt(co[Math.min(k, 5)] - (from < 0 ? 0 : co[from])) + ' of its shards' : '', k === 6 ? uni : ''].filter(Boolean).join(' and ') : '';
    const g = this.gives(x, s.isl, k), S = D.sets.find(q => q.p.includes(x)), small = this.val(x, s.isl, s.cls, s.f, k) === 0;
    return { c, n: p.n, food: 'el' + p.e, kind: QN[p.q] + ' ' + EL[p.e] + ' relic', whIm: p.r === 99 ? 'cal' : 'ki' + p.r, wh: p.r === 99 ? 'From an event' : D.isl[p.r].n + ' relic chests',
      st1: own == null ? 'You don’t own it.' : k === own ? 'This is yours.' : 'You have ' + stars(own) + '.', st2: need ? (own == null && k === 0 ? 'It takes ' : 'That takes ') + need + '.' : k === own && own < 6 ? 'Tap a star to see what it would do.' : '',
      canSet: k !== own, setText: own == null ? k ? 'I have it with ' + stars(k) : 'I have it' : 'Mine has ' + stars(k), setMine: () => { this.setOwn(x, k); this.setState({ pv: null }); }, canDrop: own != null && k === own, dropMine: () => { this.setOwn(x, null); this.setState({ pv: null }); },
      gv: g.map(q => ({ n: q[0], v: q[1] })), lvT: 'At level ' + D.isl[Math.max(s.isl, r0)].lv + ' (assumed for ' + D.isl[Math.max(s.isl, r0)].n + ') with ' + (k ? stars(k) : 'no stars') + '.', hasTask: !!p.task, task: 'It gets a little stronger ' + p.task.replace(/^For every time/, 'every time').replace(/^[FE]/, c => c.toLowerCase()) + ', up to the number above.',
      mT: late ? 'It opens on ' + D.isl[r0].n : on ? 'It’s on display' : own == null ? 'Not yours yet' : 'In your collection', wa: late || small ? '–' : pct(v(k)), wb: late || small ? '–' : pct(v(k) / 1.2), canShow: own != null && !on && !late, showIt: () => this.show(x), mS: 'Stronger ' + FSAY[s.f] + ' as ' + (/^[AEIOU]/.test(I.cls[s.cls]) ? 'an ' : 'a ') + I.cls[s.cls] + ' on ' + I.n + '.',
      heads: D.isl.map((q, i) => ({ n: q.n, im: 'ki' + i, cls: i === s.isl ? 'on' : '' })), rows,
      hasSet: !!S, sn: S ? S.n : '', si: S ? S.p.map(q => ({ im: 'im rs r' + q, n: P[q].n, cls: 'sri' + (s.own[q] == null ? ' un' : ''), st: s.own[q] == null ? [] : row5(s.own[q]).filter(z => !z.cls.includes(' no')), go: q === x ? NOP : open(q) })) : [], sb: S ? ['All four', 'All at 3 stars', 'All at 6 stars'].map((t, i) => ({ t, b: S.b[i].join(', ') })) : [],
      rkT: 'Best ' + EL[p.e] + ' relics ' + FSAY[s.f] + ' on ' + I.n, rkS: s.view === 2 ? 'All with six stars.' : 'Yours with their stars, the rest without.', rk: late ? [] : top.map(q => ({ n: P[q].n, im: 'im rs r' + q, t: (every.indexOf(q) + 1) + '. ' + this.tier(q, s.isl, s.cls, s.f, rk(q)), cls: q === x ? 'on' : '', go: q === x ? NOP : open(q) })) };
  }
}
