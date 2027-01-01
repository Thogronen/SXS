@KIT
// The relic cabinet. Overview: a shelf per element with your four on display and the best ones to get. Element: a shelf per tier. Whatever you tap opens in the panel on the right.
const D = @DATA, OWN0 = @OWN, EVS = @EVS;
const P = {}; D.relics.forEach(p => { P[p.id] = p; });
const EL = ['Wind', 'Water', 'Fire', 'Light', 'Dark'], QN = ['Rare', 'Epic', 'Legendary', 'Mythic'], VIEWS = ['No stars', 'My stars', 'All stars'], ARENA = 7;
const FG = [['Bosses', 'against bosses'], ['Map', 'on the map'], ...EVS.map(e => [e[0], 'in ' + e[2]]), ['Arena', 'in the Arena']];
const MUL = [1, 1.2, 1.4, 1.6, 1.8, 2, 4], MUE = [1, 1.1, 1.2, 1.3, 1.4, 1.5, 2], B = D.abc.length;
const fmt = n => String(Math.round(n)).replace(/\B(?=(\d{3})+$)/g, ',');
const big = n => n >= 1e5 ? fmt(n / 1000) + 'K' : fmt(n);
const pct = v => { const p = 100 * (Math.exp(v / 1e4) - 1); return (p < 9.95 ? p.toFixed(1) : String(Math.round(p))) + '%'; };
const stars = k => k + (k === 1 ? ' star' : ' stars');
const row5 = k => k === 6 ? [{ cls: 'rsx p6' }] : [...Array(k)].map(() => ({ cls: 'rsx' }));
class Component extends DCLogic {
  constructor(props) { super(props); this.state = { tab: 0, isl: 1, cls: 0, f: 0, ev: 2, el: -1, rel: null, pv: null, own: { ...OWN0 }, line: {}, view: 1, mine: false, drop: false, edit: false }; }
  reg(x) { return P[x].r === 99 ? 0 : P[x].r; }
  val(x, i, f, c, k) { const s = D.vals[x][i]; if (!s || (!i && f === ARENA)) return 0; const n = i ? (f * 4 + c) * 7 + k : (f * 2 + (c > 1 ? 1 : 0)) * 7 + k; return D.abc.indexOf(s[n * 2]) * B + D.abc.indexOf(s[n * 2 + 1]) - 400; }
  seen(x, own = this.state.own) { const v = this.state.view; return v === 2 ? 6 : v === 1 && own[x] != null ? own[x] : 0; }
  rate(x, i, f, c, k) { return this.val(x, i, f, c, k) / D.top[i][f][c][P[x].e][this.state.view === 2 ? 1 : 0]; }
  tier(x, i, f, c, k) { return this.reg(x) > i || (!i && f === ARENA) ? '–' : LETTER(this.rate(x, i, f, c, k)); }
  gives(x, i, k) { const p = P[x], v = p.v[Math.max(i, this.reg(x))]; return [v[0] * MUL[k], v[1] * MUE[k]]; }
  // Power by the game's own rules: a price per point, or a share of your base stats. On display counts 20% more
  power(x, i, c, k) { const p = P[x], g = this.gives(x, i, k), w = p.pw, a = w[0] === 2 ? w[1] * g[0] : g[0] / 100 * w[1] * (w[0] === 1 ? D.base[i][c] : D.eff[i][c][w[2]]); return 1.2 * (a + g[1]); }
  setOwn(x, v) { const o = { ...this.state.own }, ln = { ...this.state.line }; if (v == null) { delete o[x]; delete ln[P[x].e]; } else o[x] = v; this.setState({ own: o, line: ln }); }
  auto(e) { const s = this.state, v = x => this.val(x, s.isl, s.f, s.cls, s.own[x]); return Object.keys(s.own).map(Number).filter(x => P[x].e === e && this.reg(x) <= s.isl).sort((a, b) => v(b) - v(a)).slice(0, 4); }
  four(e) { const l = this.state.line[e]; return l && l.every(x => this.reg(x) <= this.state.isl) ? l : this.auto(e); }
  show(x) { const s = this.state, e = P[x].e, l = this.four(e).slice(), v = y => this.val(y, s.isl, s.f, s.cls, s.own[y]); if (l.length < 4) l.push(x); else l[l.indexOf(l.slice().sort((a, b) => v(a) - v(b))[0])] = x; this.setState({ line: { ...s.line, [e]: l } }); }
  item(x, on) { const s = this.state, o = s.own[x], k = s.view === 1 && o != null ? o : this.seen(x), v = this.val(x, s.isl, s.f, s.cls, k); return { n: P[x].n, cls: 'rcl g' + P[x].q + (o == null ? ' un' : '') + (x === on ? ' now' : ''), im: 'im rs r' + x, st: o == null ? [] : row5(o), v: v > 0 ? '+' + pct(v) : '–', go: () => this.setState({ rel: x, pv: null, drop: false }) }; }
  renderVals() {
    const s = this.state, I = D.isl[s.isl], set = o => () => this.setState(o), evOn = s.f > 1 && s.f < ARENA, cl = CLSAT(s.isl, s.cls), avail = CLSON(s.isl), here = p => p.r % 99 <= s.isl;
    const v0 = x => this.val(x, s.isl, s.f, s.cls, 0), lines = EL.map((_, e) => this.four(e));
    const ok = x => x != null && this.reg(x) <= s.isl, rel = ok(s.rel) ? s.rel : null;
    const V = {
      isl: D.isl.map((x, i) => ({ n: x.n, im: 'im ki' + i, sel: i === s.isl, cls: i === s.isl ? 'cp on' : 'cp', go: () => this.setState({ isl: i, f: !i && s.f === ARENA ? 0 : s.f, drop: false }) })),
      classes: [0, 1, 2, 3].map(j => avail[j]).map(c => c != null ? { im: 'im ' + CLSIM(s.isl, c), n: I.cls[c], sel: c === cl, cls: c === cl ? 'cp on' : 'cp', go: set({ cls: c, drop: false }) } : { im: 'mt', n: '', sel: false, cls: 'cp gone', go: NOP }),
      f0: s.f === 0 ? 'fbt on' : 'fbt', f1: s.f === 1 ? 'fbt on' : 'fbt', f2: 'fbt ev2' + (evOn ? ' on' : ''), f3: !s.isl ? 'fbt shut' : s.f === ARENA ? 'fbt on' : 'fbt', f3t: s.isl ? 'Arena' : 'Opens on Cinder Ridge', goF0: set({ f: 0, drop: false }), goF1: set({ f: 1, drop: false }), goF2: () => this.setState(evOn ? { drop: !s.drop } : { f: s.ev, drop: true }), goF3: s.isl ? set({ f: ARENA, drop: false }) : NOP,
      evN: evOn ? FG[s.f][0] : 'Events', drop: s.drop, shut: set({ drop: false }), evs: EVS.map((e, j) => ({ n: e[0], d: e[1], im: 'im em' + j, cls: s.f === j + 2 ? 'on' : '', go: set({ f: j + 2, ev: j + 2, drop: false }) })),
      views: VIEWS.map((n, v) => ({ n, cls: v === s.view ? 'fbt on' : 'fbt', go: set({ view: v }) })),
      tabs: [['All', 'mt', -1], ...EL.map((n, e) => [n, 'el' + e, e])].map(([n, im, e]) => ({ n, im: 'im ' + im, cls: (s.tab === 0 && s.el === e ? 'on' : '') + (e < 0 ? ' all' : ''), go: set({ tab: 0, el: e, rel: null, pv: null }) })).concat([{ n: 'Sets', im: 'im mt', cls: 'all' + (s.tab ? ' on' : ''), go: set({ tab: 1 }) }]),
      mineCls: 'otg' + (s.mine ? ' on' : ''), minePr: String(s.mine), flipMine: set({ mine: !s.mine }), editCls: 'cbt' + (s.edit ? ' dn' : ''), editT: s.edit ? 'Done' : 'Edit', flipEdit: set({ edit: !s.edit, pv: null }),
      over: s.tab === 0 && s.el < 0, one: s.tab === 0 && s.el >= 0, isSets: s.tab === 1, rows: [], tiers: [], sets: [], none: false, capA: 'On display', capB: 'Best ones to get', notBest: EL.some((_, e) => lines[e].slice().sort().join() !== this.auto(e).sort().join()), useBest: set({ line: {} })
    };
    const un = Object.keys(s.own).map(Number).filter(ok), on = lines.flat(); V.open = rel != null; V.shutD = !V.open; V.closeD = set({ rel: null, pv: null }); V.t = this.totals(un.filter(x => V.isSets || s.el < 0 || P[x].e === s.el), on, un, V.one ? EL[s.el] : '');
    if (V.over) V.rows = EL.map((n, e) => { const get = D.relics.filter(p => p.e === e && here(p) && s.own[p.id] == null).sort((a, b) => v0(b.id) - v0(a.id)).slice(0, 3), have = un.filter(x => P[x].e === e).length;
      return { n, im: 'im el' + e, t: have + ' of ' + D.count[s.isl][e], go: set({ el: e, rel: null, pv: null }), on: lines[e].map(x => this.item(x, rel)), gap: [...Array(4 - lines[e].length)].map(() => ({})), get: s.mine ? [] : get.map(p => this.item(p.id, rel)) }; });
    if (V.one) { const k = x => this.seen(x), r = x => this.rate(x, s.isl, s.f, s.cls, k(x)), all = D.relics.filter(p => p.e === s.el && here(p)).map(p => p.id).sort((a, b) => r(b) - r(a)), see = s.mine ? all.filter(x => s.own[x] != null) : all.filter((x, i) => i < 27 || s.own[x] != null);
      ['SS', 'S', 'A', 'B', 'C'].forEach(t => { const l = see.filter(x => this.tier(x, s.isl, s.f, s.cls, k(x)) === t); for (let i = 0; i < l.length; i += 8) V.tiers.push({ t: i ? '' : t, tc: i ? 'tl nil' : 'tl lt' + t, items: l.slice(i, i + 8).map(x => this.item(x, rel)) }); }); V.none = !V.tiers.length; }
    if (V.isSets) { const val = q => { const a = q.v[s.isl]; return a ? a[s.f][s.cls] : 0; }, n = q => q.p.filter(x => s.own[x] != null).length;
      V.sets = D.sets.filter(q => q.v[s.isl] && (!s.mine || n(q))).sort((a, b) => val(b) - val(a)).filter((q, i) => i < 8 || n(q) > 1).map(q => { const h = n(q), lo = h === 4 ? Math.min(...q.p.map(x => s.own[x])) : -1; return { n: q.n, im: q.e < 0 ? 'mt' : 'im el' + q.e, t: h + ' of 4', items: q.p.map(x => this.item(x, rel)), steps: this.steps(q, lo) }; }); V.none = !V.sets.length; }
    V.d = V.open ? this.detail(rel, I, set) : { pick: [], nums: [], heads: [], rows: [], si: [], ss: [] }; return V;
  }
  // everything these relics add up to: on display counts 20% more, plus the sets you have complete
  totals(ids, on, un, el) {
    const s = this.state, sum = {}, add = (n, v) => { sum[n] = (sum[n] || 0) + v; }, k = x => on.includes(x) ? 1.2 : 1; let pw = 0, v = 0;
    ids.forEach(x => { const p = P[x], g = this.gives(x, s.isl, s.own[x]); add(p.a + (p.pc ? '%' : ''), g[0] * k(x)); add(p.b, g[1] * k(x)); pw += this.power(x, s.isl, s.cls, s.own[x]) * k(x) / 1.2; v += this.val(x, s.isl, s.f, s.cls, s.own[x]) * k(x) / 1.2; });
    D.sets.forEach(q => { if (q.v[s.isl] && (!el || EL[q.e] === el) && q.p.every(x => un.includes(x))) { const lo = Math.min(...q.p.map(x => s.own[x])); q.b.forEach((b, i) => { if (lo >= [0, 3, 6][i]) b.forEach(t => { const m = t.match(/^(.*) \+([\d.]+)%$/); if (m) add(m[1] + '%', +m[2]); }); }); } });
    // flat and percent as one number, on top of a usual character for the island (D.body)
    if (D.body) ['ATK', 'HP', 'DEF', 'SPD'].forEach((n, i) => { const p = (sum[n + '%'] || 0) / 100; if (p) { sum[n] = (sum[n] || 0) * (1 + p) + D.body[s.isl][i] * p; delete sum[n + '%']; } });
    const isE = n => /^(Wind|Water|Fire|Light|Dark) (Affinity|Aegis)$/.test(n), ORDER = ['ATK', 'HP', 'DEF', 'SPD'], at = n => { const i = ORDER.indexOf(n.replace('%', '')); return (i < 0 ? 9 : i) + (n.endsWith('%') ? .5 : 0); }, show = n => n.endsWith('%') ? '+' + sum[n].toFixed(1) + '%' : '+' + big(sum[n]), names = Object.keys(sum).filter(n => !isE(n)).sort((a, b) => at(a) - at(b) || a.localeCompare(b));
    const dmg = s.f > 1 && s.f < ARENA;
    return { title: el ? 'Your ' + el + ' relics give you' : 'Your relics give you', sub: ids.length + ' relics, all at level ' + D.isl[s.isl].rl, main: names.filter(n => at(n) < 9).map(n => ({ n: n.replace('%', ''), v: show(n) })), rest: names.filter(n => at(n) >= 9).map(n => ({ n: n.replace('%', ''), v: show(n) })), has: ids.length > 0, no: !ids.length,
      els: EL.map((n, e) => ({ im: 'im el' + e, n, a: big(sum[n + ' Affinity'] || 0), b: big(sum[n + ' Aegis'] || 0) })).filter(x => !el || x.n === el), pw: '+' + big(pw), fl: dmg ? 'More damage ' + FG[s.f][1] : 'Kill faster and last longer ' + FG[s.f][1], fv: '+' + pct(v) };
  }
  steps(q, lo) { return ['All four', 'All at 3 stars', 'All at 6 stars'].map((t, i) => ({ t, b: q.b[i].join(', '), cls: 'sstp' + (lo >= [0, 3, 6][i] ? ' ok' : '') })); }
  detail(x, I, set) {
    if (D.see) D.see(x);      // website: this relic over all islands at once (parts.py)
    const s = this.state, p = P[x], own = s.own[x], base = own == null ? 0 : own, k = s.pv == null ? base : s.pv, on = this.four(p.e).includes(x), ORD = ['–', 'C', 'B', 'A', 'S', 'SS'], g = this.gives(x, s.isl, k), g0 = this.gives(x, s.isl, base), v = q => this.val(x, s.isl, s.f, s.cls, q), pw = q => this.power(x, s.isl, s.cls, q), ch = k !== base;
    const co = D.cost[p.q], from = own == null ? -1 : own, need = k > from ? [Math.min(k, 5) > from ? fmt(co[Math.min(k, 5)] - (from < 0 ? 0 : co[from])) + ' shards' : '', k === 6 ? D.uni[p.q] + ' ' + QN[p.q] + ' Universal Shards' : ''].filter(Boolean).join(' and ') : '', num = q => p.pc ? q.toFixed(1) + '%' : big(q), up = (a, b, f) => ch && a !== b ? (a > b ? '+' : '−') + f(Math.abs(a - b)) : '';
    const S = D.sets.find(q => q.p.includes(x)), C = D.coll[p.g], sel = i => i === s.isl ? ' me2' : '', ro = [0, 1, s.f > 1 && s.f < ARENA ? s.f : s.ev, ARENA];
    const tap = q => () => { if (s.edit) { this.setOwn(x, q); this.setState({ pv: null }); } else this.setState({ pv: q === base && own != null ? null : q }); };
    return { n: p.n, sub: QN[p.q] + ' ' + EL[p.e], im: 'im rs r' + x, pic: 'dpic g' + p.q, el: 'im el' + p.e, prev: ch || own == null, tag: own == null ? (s.pv == null ? 'Not yours' : 'Preview') : 'Preview',
      pick: [0, 1, 2, 3, 4, 5, 6].map(q => ({ tip: stars(q), t: q ? '' : '0', cls: q ? 'bst' : 'bst bz' + (k === 0 && (own != null || s.pv === 0) ? ' on' : ''), im: q ? 'rsx' + (q === 6 ? ' p6' : '') + ((k === 6 ? q === 6 : q <= k) ? '' : ' no') : 'nil', go: tap(q) })),
      cost: need ? 'Costs ' + need : own === 6 ? 'All stars reached' : own != null && k === own ? (own < 5 ? fmt(co[own + 1] - co[own]) + ' shards to the next star' : D.uni[p.q] + ' ' + QN[p.q] + ' Universal Shards to the last star') : ' ',
      btn: own == null ? 'I have it' + (k ? ' with ' + stars(k) : '') : ch ? 'Mine has ' + stars(k) : on ? 'Remove from my relics' : 'Put it on display', bc: 'dbt' + (own != null && !ch && on ? ' quiet' : ''), act: () => { if (own == null || ch) { this.setOwn(x, k); this.setState({ pv: null }); } else if (on) { this.setOwn(x, null); this.setState({ pv: null, rel: x }); } else this.show(x); },
      nums: [{ n: p.a, v: num(g[0]), u: up(g[0], g0[0], num) }, { n: p.b, v: big(g[1]), u: up(g[1], g0[1], big) }, { n: 'Stronger ' + FG[s.f][1], v: v(k) > 0 ? pct(v(k)) : '–', u: ch && v(k) !== v(base) ? (v(k) > v(base) ? '+' : '−') + pct(Math.abs(v(k) - v(base))) : '' }, { n: 'Power (estimate)', v: big(pw(k)), u: up(pw(k), pw(base), big) }],
      hasTask: !!p.task, task: 'Grows ' + p.task.replace(/^For every time/, 'every time').replace(/^[FE]/, c => c.toLowerCase()) + '. Shown at its highest.',
      heads: D.isl.map((q, i) => ({ n: q.n, im: 'im ki' + i, cls: sel(i) })), rows: ro.map(f => ({ n: FG[f][0], cells: D.isl.map((_, i) => { const t = this.tier(x, i, f, s.cls, k), d = ORD.indexOf(t) - ORD.indexOf(this.tier(x, i, f, s.cls, base)); return { t, cls: 'gc' + (i === s.isl && f === s.f ? ' on' : t === '–' ? ' na' : d > 0 ? ' up3' : d < 0 ? ' dn3' : ''), go: !i && f === ARENA ? NOP : set({ isl: i, f, pv: s.pv }) }; }) })),
      hasSet: !!S, sn: S ? S.n : '', sh: S ? S.p.filter(q => s.own[q] != null).length + ' of 4' : '', si: S ? S.p.map(q => ({ ...this.item(q, x), cls: 'scl' + (s.own[q] == null ? ' un' : '') + (q === x ? ' now' : ''), go: () => this.setState({ rel: q, pv: null }) })) : [], ss: S ? this.steps(S, S.p.every(q => s.own[q] != null) ? Math.min(...S.p.map(q => s.own[q])) : -1) : [],
      ban: 'ban b' + C.m, coll: C.t, cisl: p.r === 99 ? 'Limited event relic' : D.isl[p.r].n, chIm: 'chi c' + p.ch, chN: p.q > 1 ? 'Random ' + QN[p.q] + ' Relic Chest' : 'Relic chests', hasPick: !!p.pk, pkIm: p.pk ? 'chi c' + p.pk[0] : 'nil', pkN: p.pk ? p.pk[1].replace(/ - .*/, '') : '' };
  }
}
