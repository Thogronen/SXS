@KIT
@KICK
const D = @DATA;
const P = {}; D.pets.forEach(p => { P[p.id] = p; });
const FOODS = [[1540, 1541, 1542], [1550, 1551, 1552], [1530, 1531, 1532]], FN = ['wool', 'eggs', 'essence'];
const FOODN = [['Magic Wool', 'Bronze Wool', 'Silver Wool'], ['Brown Egg', 'Bronze Egg', 'Silver Egg'], ['Fresh Essence', 'Focus Essence', 'Inspiration Essence']];
const RAR = ['Epic', 'Legendary', 'Mythic'], KIND = ['Attack', 'Tank', 'Support'];
const TREAT = [[1502, 2000, 'Deluxe'], [1501, 400, 'Premium'], [1500, 50, 'Basic']];
const id = n => D.pets.find(p => p.n === n).id;
const fmt = n => String(Math.round(n)).replace(/\B(?=(\d{3})+$)/g, ',');
const val = v => parseInt(v, 10) || 0;
const digits = (e, max) => { const s = String(e.target.value).replace(/\D/g, '').slice(0, 7); return s === '' ? '' : Math.min(max, parseInt(s, 10)); };
const an = w => (/^[AEIOU]/.test(w) ? 'an ' : 'a ') + w;
const FIGHT = ['Bosses', 'Map', 'Events', 'Arena'], FSAY = ['against bosses', 'on the map', 'in events', 'in the Arena'], VIEWS = ['As they come', 'As I have them', 'Fully upgraded'];
const GL = s => ['Attack', 'Defence', 'MaxHp', 'Speed'].includes(s) ? s : 'Other';

// the Arena opens on Cinder Ridge
const shutF = (isl, f) => !isl && f === 3;
class Component extends DCLogic {
  constructor(props) {
    super(props); this.trv = null; this.trk = '';
    const own = {}; own[id('Terragon')] = 1; own[id('Kels')] = 2; own[id('Armopi')] = 1; own[id('Falko')] = 0; own[id('Boaro')] = 1; own[id('Mandragora')] = 0; for (const n of ['Cabbage Dog', 'Herbote', 'Sylvaerie', 'Zeioletus']) own[id(n)] = 1;      // the same ten as on the profile (p_setup.OWN)
    const done = {}; const fill = (n, k) => { const p = P[id(n)]; done[p.id] = {}; D.trees[p.t][1].slice(0, k).forEach(x => { done[p.id][x[0]] = 10; }); };
    fill('Terragon', 6); fill('Kels', 3);
    this.state = { tab: 0, isl: 1, cls: 0, f: 0, ev: 0, pet: null, slot: null, pv: null, up: null, nd: null, pg: null, hist: [], full: false, line: null, lv: [62, 58, 50, 50], own, done, bagOpen: false, got: {}, haul: false, busy: false, view: 1, edit: false, snap: null, mine: false, hop: 0,
      bag: { 1502: 20, 1501: 35, 1500: 120, 1540: 60, 1541: 4, 1542: 0, 1550: 48, 1551: 5, 1552: 0, 1530: 30, 1531: 0, 1532: 0 } };
    const q = +(/pet=(\d+)/.exec(location.hash) || [])[1]; if (P[q]) this.state.pet = q;      // a link to one pet (from your profile)
  }
  // fight value of a pet: [faster %, longer %, score], at the colour it comes with, or at yours
  // an event has its own monsters, and only damage counts there
  fd(f) { return f === 2 ? D.evr[this.state.ev] : D.res[f] || D.res[0]; }
  val(pid, i, c, mine, f = this.state.f) { const r = this.fd(f)[i][D.cl[c]][pid]; const k = mine && this.state.own[pid] != null ? this.state.own[pid] : P[pid].c0; const v = r[k] || r[P[pid].c0]; return f === 2 ? [v[0], v[1], v[0]] : v; }
  fsay() { const s = this.state; return s.f === 2 ? 'in ' + D.evs[s.ev][2] : FSAY[s.f]; }
  here(i) { return D.pets.filter(p => p.late <= i); }
  best(i, c, f) { return Math.max(...this.here(i).filter(p => !p.ev).map(p => this.val(p.id, i, c, false, f)[2])); }
  at(pid, i, c, f, k) { const r = this.fd(f)[i][D.cl[c]][pid], v = r[k] || r[P[pid].c0]; return f === 2 ? v[0] : v[2]; }
  rank(pid, own = this.state.own, view = this.state.view) { return view === 2 ? 5 : view === 1 && own[pid] != null ? own[pid] : P[pid].c0; }
  tier(pid, i, c, f = this.state.f, k = this.rank(pid)) { return P[pid].late > i || shutF(i, f) ? '–' : LETTER(this.at(pid, i, c, f, k) / this.best(i, c, f)); }
  own(pid, v) { const o = { ...this.state.own }; if (v == null) delete o[pid]; else o[pid] = v; const keep = this.state.line && !(v == null && this.state.line.includes(pid)); this.setState({ own: o, line: keep ? this.state.line : null }); }
  // main: strongest skill and stats. Others: one of each food first, then the rarest left
  auto(i, c) {
    const ids = Object.keys(this.state.own).map(Number).filter(x => this.state.own[x] != null);
    const sc = x => this.val(x, i, c, true)[2], byR = (a, b) => P[b].q - P[a].q || sc(b) - sc(a);
    if (!ids.length) return [];
    const out = [ids.slice().sort((a, b) => sc(b) - sc(a))[0]];
    let left = ids.filter(x => x !== out[0]).sort(byR); const got = new Set([P[out[0]].t]), rest = [];
    left.forEach(x => { if (!got.has(P[x].t)) { got.add(P[x].t); rest.push(x); } });
    left.filter(x => !rest.includes(x)).forEach(x => rest.push(x));
    return out.concat(rest.slice(0, 3));      // the order of the profile, so a pet has the level of the same place on both pages
  }
  lineup() { const s = this.state; return s.line || this.auto(s.isl, s.cls); }
  put(k, pid) { const l = this.lineup().slice(), o = l.indexOf(pid); if (o >= 0) l[o] = l[k]; l[k] = pid; this.setState({ line: l, slot: null }); }
  setLv(k, v) { const lv = this.state.lv.slice(); lv[k] = v; this.setState({ lv }); }
  // one step at once, then repeat while held: slow at first, then faster
  hold(k, d) { return this.repeat(() => { const v = Math.min(250, Math.max(1, val(this.state.lv[k]) + d)); if (v !== val(this.state.lv[k])) this.setLv(k, v); }); }
  repeat(step) { return e => { if (e && e.preventDefault) e.preventDefault(); this.stopHold(); const t0 = Date.now();
    step(); const tick = () => { step(); const t = Date.now() - t0; this.timer = setTimeout(tick, t < 1100 ? 150 : t < 2200 ? 75 : 30); }; this.timer = setTimeout(tick, 380); }; }
  stopHold() { clearTimeout(this.timer); }
  // the tree scrolls like the game's own: it opens at the first point you still have to fill
  view = el => { this.trv = el; this.trk = ''; this.aim(); };
  aim() { const el = this.trv, a = this.trAim; if (!el || !a || a.k === this.trk || !el.clientHeight) return; this.trk = a.k; el.scrollTop = a.y - el.clientHeight * .62; }
  componentDidUpdate() { this.aim(); }
  // the table: every prize you can get, grey until you got it
  haulT(got) {
    const sum = petSum(got);
    const n = Object.values(got).reduce((a, b) => a + b, 0), say = n + (n === 1 ? ' summon' : ' summons');
    return { pulled: n, hasGot: n > 0, pullT: say, haulH: n ? 'Results in ' + say : 'Results',
      odds: D.odds.map((o, i) => { const c = PRIZE[i][2].reduce((a, k) => a + (got[k] || 0), 0); return { n: o[0], v: o[1], g: n ? String(c) : '', cls: c ? 'hv' : '', items: PRIZE[i][2].map(k => { const q = SUM.fx[k], z = 46 / 120, g = got[k] || 0, S = k >= 1600 && k < 1700 ? petAt(k, sum[k] || 0) : null, bg = `background-position:${-(q[0] + 4) * z}px ${-(q[1] + 4) * z}px`; if (S) return { t: D.pz[k] + (S.r < 0 ? '' : ', ' + RANKS[S.r]), cls: 'hi' + (S.r < 0 ? '' : ' hv'), g: sum[k] && S.need ? S.left + '/' + S.need : '', bg, dt: S.r < 0 ? '' : (c0 => { const m = 6 - c0; return `width:${m * 8 + 6}px;background-image:` + Array.from({ length: m }, (_, i) => `radial-gradient(circle at ${7 + i * 8}px 6px,${c0 + i <= S.r ? RKC[c0 + i] : '#6a6d74'} 2.6px,transparent 3.2px)`).join(',') })(P[k].c0) }; return { t: D.pz[k] + (g ? ', ' + g + (g === 1 ? ' time' : ' times') : ''), cls: 'hi' + (g ? ' hv' : ''), g: g ? '\u00d7' + g : '', bg }; }) }; }) };
  }
  componentWillUnmount() { this.stopHold(); if (this.kick) this.kick.stop(); }
  // the summon scene draws itself; it only reports what you got and when the buttons may come back
  scene = cv => { if (this.kick) { this.kick.stop(); this.kick = null; } if (cv) this.kick = new Kick(cv, @NIGHT, m => { if (m.all) { const g = { ...this.state.got }; m.all.forEach(k => { g[k] = (g[k] || 0) + 1; }); this.state.got = g; this.setState({ got: g, busy: false }); } else if (m.home) this.setState({ hop: this.state.hop === 1 ? 2 : 1 }); else if (m.got) { const g = { ...this.state.got }; g[m.got] = (g[m.got] || 0) + 1; this.state.got = g; this.setState({ got: g }); } else this.setState({ busy: m.busy }); }); if (cv) this.kick.sum = petSum(this.state.got); }
  // aptitude: a point needs every point before it (and every earlier page) to be full. Lowering one empties what comes after it.
  links(t) { if (!this.LK) this.LK = {}; if (!this.LK[t]) { const by = {}, prev = {}; Object.entries(D.trees[t]).forEach(([pg, xs]) => xs.forEach(x => { by[x[0]] = { x, pg: +pg }; x[4].forEach(n => { (prev[n] = prev[n] || []).push(x[0]); }); })); this.LK[t] = { by, prev }; } return this.LK[t]; }
  setNode(pid, n, v) {
    const { by, prev } = this.links(P[pid].t), m = { ...(this.state.done[pid] || {}) };
    const fill = q => (prev[q] || []).forEach(o => { if (val(m[o]) < 10) { m[o] = 10; fill(o); } }), empty = q => by[q].x[4].forEach(o => { if (by[o] && m[o] != null) { delete m[o]; empty(o); } });
    if (v === '' || v > 0) { fill(n); Object.values(by).forEach(o => { if (o.pg < by[n].pg) m[o.x[0]] = 10; }); }
    if (val(v) < 10) { empty(n); Object.values(by).forEach(o => { if (o.pg > by[n].pg) delete m[o.x[0]]; }); }
    if (v === 0) delete m[n]; else m[n] = v;
    this.setState({ done: { ...this.state.done, [pid]: m }, nd: n });
  }
  // undo: remembers the tree before each press, so a hold is one step
  mark(pid) { this.setState({ hist: this.state.hist.concat([[pid, this.state.done[pid] || {}]]).slice(-60) }); }
  same(a, b) { const f = o => JSON.stringify(Object.keys(o).filter(k => val(o[k])).sort().map(k => [k, val(o[k])])); return f(a) === f(b); }
  undo(pid) { const h = this.state.hist.slice(), now = this.state.done[pid] || {}; for (let i = h.length - 1; i >= 0; i--) if (h[i][0] === pid) { const m = h[i][1]; h.splice(i, 1); if (!this.same(m, now)) { this.setState({ hist: h, nd: null, done: { ...this.state.done, [pid]: m } }); return; } } this.setState({ hist: h }); }
  addTo(pid, n, d) { const v = val((this.state.done[pid] || {})[n]) + d; if (v >= 0 && v <= 10) this.setNode(pid, n, v); }
  // tap: one level. Hold: fills up to 10
  press(pid, n) { return e => { if (e && e.preventDefault) e.preventDefault(); this.stopHold(); this.mark(pid); this.held = false; const tick = () => { this.held = true; if (val((this.state.done[pid] || {})[n]) < 10) { this.addTo(pid, n, 1); this.timer = setTimeout(tick, 45); } }; this.timer = setTimeout(tick, 320); }; }
  let(pid, n) { return () => { this.stopHold(); if (!this.held) this.tap(pid, n); this.held = false; }; }
  tap(pid, n) { if (val((this.state.done[pid] || {})[n]) < 10) this.addTo(pid, n, 1); else this.setState({ nd: n }); }
  // stats of a pet: level stats, plus the points, times what its place counts for
  points(pid, m) { const p = P[pid], k = [1, 1.1, 1.2][p.q], r = Array(14).fill(0); Object.keys(m).forEach(n => { const l = val(m[n]); if (l) D.st.pats[D.st.idx[p.t][n]][l - 1].forEach((v, i) => { r[i] += v * k; }); }); return r; }
  stats(pid, lv, m, share) { const raw = D.st.base[P[pid].q][Math.min(250, Math.max(1, lv)) - 1], a = this.points(pid, m); return raw.map((v, i) => (v * (1 + a[4 + i]) + a[i]) * share).concat(a.slice(8).map(v => v * share * 100)); }
  // what changes when this pet becomes your main: [kills faster %, lasts longer %]. Same level for both, because levels stay with the place
  swap(pid, k) {
    const s = this.state, L = this.lineup(), M = L[0]; if (!M || M === pid) return null;
    const f = s.f, F = D.swap[s.isl][f === 1 ? 1 : f === 3 ? 2 : 0][s.cls], res = (q, r) => { const o = this.fd(f)[s.isl][D.cl[s.cls]][q]; return o[r] || o[P[q].c0]; };
    const c = res(pid, k), m = res(M, s.own[M] == null ? P[M].c0 : s.own[M]), inTeam = L.includes(pid), was = s.own[pid] == null ? null : F[P[pid].q][inTeam ? 1 : 2], then = F[P[M].q][inTeam ? 1 : 2];
    return { M, inTeam, v: this.per([0, 1].map(i => (1 + c[i] / 100) / (1 + m[i] / 100) * (1 + then[i] / 100) / (1 + (was ? was[i] : 0) / 100))) };
  }
  // from [kill speed, how long you last] to [% faster, % more damage taken in one fight]: a faster kill means fewer hits on you
  per(r) { return [100 * (r[0] - 1), 100 * (1 / (r[0] * r[1]) - 1)]; }
  card(pid, x) {
    const s = this.state, p = P[pid], late = p.late > s.isl;
    return kitCard({ n: p.n, im: 'p' + pid, food: 'i' + FOODS[p.t][0], l1: p.l1, l2: p.l2, kind: 'rank', c0: p.c0, own: s.own[pid], isl: s.isl, cls: s.cls, rates: late ? null : D.cl.map((_, c) => this.tier(pid, s.isl, c)), note: 'Arrives on ' + D.isl[p.late].n,
      where: p.where.map(w => [w[0] ? 'i' + w[0] : 'cal', w[1]]).concat(late ? [['', 'later (assumed)']] : []), pick: v => this.own(pid, v), remove: () => this.own(pid, null), ...x });
  }
  renderVals() {
    const s = this.state, I = D.isl[s.isl], L = this.lineup(), A = this.auto(s.isl, s.cls), set = o => () => this.setState(o);
    const open = pid => set({ tab: 0, pet: pid, pv: null, slot: null, edit: false, snap: null }), home = { pet: null, slot: null };
    const same = L[0] === A[0] && L.slice(1).sort().join() === A.slice(1).sort().join();
    const px = (k, i) => L[k] ? Math.round(D.size[L[k]][i] * (k ? 1 : 1.5)) + 'px' : '60px';
    const spot = k => ({ w: px(k, 0), h: px(k, 1), n: L[k] ? P[L[k]].n : 'Empty', im: L[k] ? 'p' + L[k] : '', lv: s.lv[k], setLv: e => this.setLv(k, digits(e, 250)), dn: this.hold(k, -1), up: this.hold(k, 1), k1: e => { if (!e.detail) this.setLv(k, Math.max(1, val(s.lv[k]) - 1)); }, k2: e => { if (!e.detail) this.setLv(k, Math.min(250, val(s.lv[k]) + 1)); }, minus: () => this.setLv(k, Math.max(1, val(s.lv[k]) - 1)), plus: () => this.setLv(k, Math.min(250, val(s.lv[k]) + 1)), pick: set({ tab: 0, slot: k, pet: null, edit: false, snap: null }) });
    const V = {
      team: [0, 1, 2, 3].map(k => ({ ...spot(k), role: k ? '' : 'Main', cls: 'me2 f' + k + (k ? '' : ' mn') + (s.slot === k ? ' pkd' : '') })),
      notBest: !same, useBest: set({ line: null }), bestText: 'Back to the best lineup ' + this.fsay(),
      bagOpen: s.bagOpen, bagCls: 'bgb' + (s.bagOpen ? ' on' : ''), toggleBag: set({ bagOpen: !s.bagOpen }),
      bagRows: [['Treats', [1500, 1501, 1502], ['Basic Treats', 'Premium Treats', 'Deluxe Treats']], ['Attack', FOODS[0], FOODN[0]], ['Tank', FOODS[1], FOODN[1]], ['Support', FOODS[2], FOODN[2]]].map(([n, a, nn]) => ({ n, items: a.map((x, j) => ({ im: 'i' + x, n: nn[j], v: s.bag[x], set: e => this.setState({ bag: { ...this.state.bag, [x]: digits(e, 9999999) } }) })) })),
      tab0: s.tab === 0 ? 'on' : '', tab1: s.tab === 1 ? 'on' : '', tab2: s.tab === 2 ? 'on' : '', go0: set({ tab: 0, edit: false, snap: null, ...home }), go1: set({ tab: 1, up: s.pet != null ? s.pet : s.tab === 1 ? s.up : null, nd: null, pg: null, edit: false, snap: null, ...home }), go2: set({ tab: 2, busy: false, edit: false, snap: null, ...home }),
      classes: CLSON(s.isl).map(c => ({ im: CLSIM(s.isl, c), n: I.cls[c], cls: c === CLSAT(s.isl, s.cls) ? 'on' : '', go: set({ cls: c }) })),
      islands: D.isl.map(x => ({ n: x.n, max: 'max ' + x.cap, im: 'ki' + x.i, cls: x.i === s.isl ? 'on' : '', go: () => this.setState({ isl: x.i, f: shutF(x.i, s.f) ? 0 : s.f, pg: s.tab === 1 ? this.pgNow : null, nd: null }) })), showIsl: s.tab !== 2, views: VIEWS.map((n, v) => ({ n, cls: v === s.view ? 'on' : '', go: set({ view: v, snap: s.edit ? { own: s.own } : null }) })), edit: s.edit, canEdit: s.tab === 0 && !s.edit && s.slot === null && s.pet === null, notEdit: !s.edit, canMine: !s.edit && s.slot === null, mineCls: 'otg' + (s.mine ? ' on' : ''), minePr: String(s.mine), flipMine: set({ mine: !s.mine }), stop: () => this.stopHold(), ed: s.tab === 2 ? 'smn' : s.edit ? 'ed' : '', startEdit: set({ tab: 0, pet: null, slot: null, edit: true, snap: { own: s.own } }), stopEdit: set({ edit: false, snap: null }),
      fights: FIGHT.map((n, f) => ({ n, tip: shutF(s.isl, f) ? 'Opens on Cinder Ridge' : '', cls: shutF(s.isl, f) ? 'shut' : f === s.f ? 'on' : '', go: shutF(s.isl, f) ? () => {} : set({ f, snap: s.edit ? { own: s.own } : null }) })),
      isList: s.tab === 0 && s.pet === null && s.slot === null, isPet: s.tab === 0 && s.pet !== null, isSlot: s.tab === 0 && s.slot !== null, isUp: s.tab === 1, isSummon: s.tab === 2, toList: set(home),
      scene: this.scene, skip: () => { if (this.kick) this.kick.skip(); }, one: () => { if (this.kick) this.kick.pull(1); }, ten: () => { if (this.kick) this.kick.pull(10); }, hundred: () => { if (this.kick) this.kick.pull(100); }, sumb: 'sumb' + (s.busy ? ' off' : ''), sback: 'sbk' + (s.busy ? ' off' : ''), hbtn: 'hbt' + (s.busy ? ' wait' : '') + (s.hop ? ' hop' + s.hop : ''), haul: s.haul && !s.busy, openHaul: () => { if (!this.state.busy) this.setState({ haul: true }); }, shutHaul: set({ haul: false }), stay: e => { if (e && e.stopPropagation) e.stopPropagation(); }, again: () => { if (this.kick) this.kick.sum = {}; this.state.got = {}; this.setState({ got: this.state.got }); },
      ...this.haulT(s.got),
      bands: [], events: [], later: [], hasLater: false, hasEvents: false, none: false, d: {}, sl: {}, ups: [], u: {}
    };
    if (V.isList) {
      // while editing, cards stay where they were: only their own ratings change until Done
      const o = s.snap ? s.snap.own : s.own, k = p => this.rank(p.id, o), sc = p => this.at(p.id, s.isl, s.cls, s.f, k(p)), all = this.here(s.isl).slice().sort((a, b) => sc(b) - sc(a));
      // owned only, like on every page. While editing you always see all of them, or you could not add one
      const see = p => s.edit || !s.mine || s.own[p.id] != null, mk = p => this.card(p.id, { edit: s.edit, go: open(p.id) });
      V.bands = ['SS', 'S', 'A', 'B', 'C'].map(t => ({ t, tc: 'lt' + t, cards: all.filter(p => see(p) && !p.ev && this.tier(p.id, s.isl, s.cls, s.f, k(p)) === t).map(mk) })).filter(b => b.cards.length);
      V.events = all.filter(p => p.ev && see(p)).map(mk); V.hasEvents = V.events.length > 0; V.later = D.pets.filter(p => p.late > s.isl && see(p)).map(mk); V.early = s.isl === 0; V.none = !V.bands.length && !V.hasEvents && V.later.length === 0; V.hasLater = V.later.length > 0;
      V.count = D.pets.filter(p => s.own[p.id] != null).length + ' of ' + D.pets.length + ' owned';
    }
    if (V.isPet) V.d = this.detail(s.pet, I, set, open);
    if (V.isSlot) {
      const k = s.slot, ids = Object.keys(s.own).map(Number).filter(x => s.own[x] != null), sc = x => this.val(x, s.isl, s.cls, true)[2];
      ids.sort(k === 0 ? (a, b) => sc(b) - sc(a) : (a, b) => P[b].q - P[a].q || sc(b) - sc(a));
      V.sl = { title: k === 0 ? 'Pick your main' : 'Pick a support', cards: ids.map(x => this.card(x, { go: () => this.put(k, x), sel: L[k] === x, where: k ? null : this.arrows(this.swap(x, s.own[x])), ...(k ? { rates: null, note: 'Only its stats count here' } : {}) })),
        say: k === 0 ? 'Best first, for ' + an(I.cls[s.cls]) + ' on ' + I.n + ' ' + this.fsay() + '. Your main fights with its skill and gives you all its stats. A support gives you half, and no skill. ' + (L[0] ? 'The arrows compare with ' + P[L[0]].n + (s.f === 2 ? ': how fast you kill.' : ': how fast you kill, and how much damage you take in a fight.') : '') : 'Rarest first. A support only adds stats, and pets of the same rarity start with the same ones. Keep one of each food in your lineup, so nothing you farm is left over.' };
    }
    if (V.isUp) this.upgrades(V, L, I, set, open);
    // the bar on top, the same one as on Relics
    const shut = g => () => { this.setState({ menu: '' }); g(); }, dim = s.edit || s.slot !== null;
    V.pages = [['Pets', V.go0], ['Upgrades', V.go1], ['Summon', V.go2]].map(([n, go], i) => ({ n, cls: i === s.tab ? 'on' : '', go: shut(go) }));
    V.isl = V.islands.map((x, i) => ({ n: x.n, lv: 'Level ' + D.isl[i].cap, im: 'im ' + x.im, sel: i === s.isl, cls: i === s.isl ? 'cp on' : 'cp', go: shut(x.go) })); V.bcls = V.classes.map(x => ({ n: x.n, im: 'im ' + x.im, sel: !!x.cls, cls: x.cls ? 'cp on' : 'cp', go: shut(x.go) }));
    V.evN = s.f === 2 ? D.evs[s.ev][0] : 'Events'; V.evCls = 'fbt ev2' + (s.f === 2 ? ' on' : ''); V.mF = s.menu === 'F'; V.goF = set({ menu: V.mF ? '' : 'F' }); V.evs = D.evs.map((e, j) => ({ n: e[0], d: e[1], im: 'im em' + j, cls: s.f === 2 && s.ev === j ? 'on' : '', go: set({ f: 2, ev: j, menu: '', snap: s.edit ? { own: s.own } : null }) }));
    V.fts = V.fights.filter((x, i) => i !== 2).map(x => ({ n: x.n, tip: x.tip, cls: 'fbt ' + x.cls, go: shut(x.go) })); V.views = V.views.map(x => ({ n: x.n, cls: 'fbt ' + x.cls, go: shut(x.go) })); V.cR = VIEWS[s.view]; V.mR = s.menu === 'R'; V.kR = 'vch' + (V.mR ? ' vup' : ''); V.goR = set({ menu: V.mR ? '' : 'R' }); V.mAny = !!s.menu; V.mShut = set({ menu: '' });
    V.rated = !V.isUp; V.mineCls = 'otg' + (s.mine && !dim ? ' on' : '') + (dim ? ' vno2' : ''); V.flipMine = dim ? () => {} : V.flipMine; V.edCls = 'ved' + (s.edit ? ' on' : ''); V.edN = s.edit ? 'Done' : 'Edit pets'; V.goEd = s.edit ? V.stopEdit : V.startEdit; V.bagCls = 'vbg' + (s.bagOpen ? ' on' : '');
    return V;
  }
  arrows(w) {
    if (!w) return [['', 'Your main now']];
    const one = (v, n) => { const r = Math.round(Math.abs(v)); return r ? ['cv ' + (v > 0 ? 'hi' : 'lo'), r + '% ' + n[v > 0 ? 0 : 1]] : ['', n[2]]; }, K = ['faster', 'slower', 'As fast'], T = ['riskier', 'safer', 'as safe'];
    const flip = o => [o[0].includes('hi') ? 'cv lo' : o[0].includes('lo') ? 'cv hi' : '', o[1]];
    return this.state.f === 2 ? [one(w.v[0], K)] : [one(w.v[0], K), flip(one(w.v[1], T))];
  }
  detail(pid, I, set, open) {
    const s = this.state, p = P[pid], own = s.own[pid], base = own == null ? p.c0 : own, k = s.pv == null ? this.rank(pid) : s.pv, sh = D.shards[p.q], late = p.late > s.isl, L = this.lineup();
    const ORD = ['–', 'C', 'B', 'A', 'S', 'SS']; let up = 0, down = 0;
    const rows = FIGHT.map((n, f) => ({ n: f === 2 ? D.evs[s.ev][0] : n, cells: D.isl.map(x => { const t = this.tier(pid, x.i, s.cls, f, k), d = ORD.indexOf(t) - ORD.indexOf(this.tier(pid, x.i, s.cls, f, base)); if (d > 0) up++; if (d < 0) down++;
      return { t, a: d > 0 ? 'hi' : d < 0 ? 'lo' : 'no', cls: x.i === s.isl && f === s.f ? 'on' : p.late > x.i || shutF(x.i, f) ? 'na' : '', go: shutF(x.i, f) ? () => {} : set({ isl: x.i, f }) }; }) }));
    const w = late ? null : this.swap(pid, k), say = (v, a, b, c) => { const r = Math.round(Math.abs(v)); return r ? { a: v > 0 ? 'hi' : 'lo', t: 'You ' + a + ' about ' + r + '% ' + (v > 0 ? b : c) } : { a: 'no', t: 'You ' + a + ' just as ' + (a === 'last' ? 'long' : 'fast') }; };
    const hurt = v => { const r = Math.round(Math.abs(v)); return r ? { a: v > 0 ? 'lo' : 'hi', t: 'You take about ' + r + '% ' + (v > 0 ? 'more' : 'less') + ' damage per fight' } : { a: 'no', t: 'You take just as much damage' }; };
    // who does better: everyone here in order, this pet at the rank you are looking at
    const rk = q => q === pid ? k : this.rank(q), every = this.here(s.isl).map(q => ({ q, v: this.at(q.id, s.isl, s.cls, s.f, rk(q.id)) })).sort((a, b) => b.v - a.v), all = every.filter(o => !s.mine || s.own[o.q.id] != null || o.q.id === pid), at = all.findIndex(o => o.q.id === pid), show = at < 6 ? all.slice(0, 6) : all.slice(0, 5).concat(at < 0 ? [] : [all[at]]);
    const c = this.card(pid, { edit: true, where: null, own: k, mine: own, word: k === own ? null : 'Preview: ' + RANKS[k], pick: v => this.setState({ pv: v }), remove: null, rates: late ? null : D.cl.map((_, q) => this.tier(pid, s.isl, q, s.f, k)) });
    const cost = own != null && k > own ? fmt(sh[k] - sh[own]) + ' more shards.' : '';
    return { c, kind: RAR[p.q] + ' pet, eats ' + FN[p.t], n: p.n, food: 'i' + FOODS[p.t][0], skill: p.skill, text: p.text, why: p.why, less: p.less,
      st1: own == null ? 'You don’t own it.' : k === own ? 'This is yours.' : 'You have ' + RANKS[own] + '.', st2: own == null ? 'Tap a rank to try it.' : k === own ? own < 5 ? fmt(sh[own + 1] - sh[own]) + ' more shards for ' + RANKS[own + 1] + '.' : 'It is at the highest rank.' : cost,
      canSet: k !== own, setText: own == null ? 'I have it at ' + RANKS[k] : 'Mine is ' + RANKS[k] + ' now', setMine: () => { this.own(pid, k); this.setState({ pv: k }); }, canDrop: own != null && k === own, dropMine: () => { this.own(pid, null); this.setState({ pv: null }); },
      mT: late ? 'It arrives on ' + D.isl[p.late].n + ' (assumed)' : !w ? L[0] === pid ? 'It is your main' : 'You have no main yet' : 'As your main instead of ' + P[w.M].n,
      mx: w ? [say(w.v[0], s.f === 3 ? 'win' : 'kill', 'faster', 'slower')].concat(s.f === 2 ? [] : [hurt(w.v[1])]) : [],
      mS: late ? 'Pick that island below to see how it does there.' : !w ? L[0] === pid ? 'It fights with its skill and gives you all its stats.' : '' : ['Versus bosses', 'On the map', 'In ' + D.evs[s.ev][2], 'In the Arena'][s.f] + ' on ' + I.n + '.',
      canMain: !!w && own != null, makeMain: () => this.put(0, pid),
      heads: D.isl.map(x => ({ n: x.n, im: 'ki' + x.i, cls: x.i === s.isl ? 'on' : '' })), rows,
      moved: k === base ? 'Tap a rating to see who does better there. Tap another rank at the top to see what changes.' : up + down ? 'At ' + RANKS[k] + ', ' + (up + down) + (up + down === 1 ? ' rating goes ' : ' ratings go ') + (up ? 'up' : 'down') + ' compared with ' + RANKS[base] + '.' : 'At ' + RANKS[k] + ', no rating changes compared with ' + RANKS[base] + '.',
      rkT: 'Best ' + this.fsay() + ' on ' + I.n, rkS: ['As they come.', s.mine ? 'Your pets, at the rank you have them. The number is their place among all pets.' : 'The ones you own at your rank, the rest as they come.', 'All fully upgraded.'][s.view] + (late ? ' ' + p.n + ' is not here yet.' : ''),
      rk: show.map(o => ({ n: o.q.n, im: 'p' + o.q.id, t: (every.indexOf(o) + 1) + '. ' + this.tier(o.q.id, s.isl, s.cls, s.f, rk(o.q.id)) + (o.q.ev ? ', event' : s.isl > 1 && o.q.late === s.isl ? ', new here' : ''), cls: o.q.id === pid ? 'on' : '', go: o.q.id === pid ? NOP : open(o.q.id) })),
      where: p.where.map(q => ({ im: q[0] ? 'i' + q[0] : 'cal', t: q[2], d: q[3] })) };
  }
  // the ten pages: done, open or locked. Only the first locked one says where it opens
  picker(TR, page, last, L10, set) {
    const isle = n => D.isl.find(x => D.pages[x.i].includes(n)), nums = Object.keys(TR).map(Number), top = nums[nums.length - 1], go = n => set({ pg: n, nd: null });
    const pages = nums.map(n => { const full = TR[n].filter(x => L10(x) >= 10).length, done = full === TR[n].length, lock = n > last, gate = n === last + 1; return { n: lock ? '' : String(n), tip: 'Page ' + n + (lock ? ', opens on ' + isle(n).n : done ? ', done' : ', ' + full + ' of ' + TR[n].length + ' full'), full, of: TR[n].length, w: full / TR[n].length * 100 + '%', gate, opens: gate ? 'Opens on ' + isle(n).n : '', cls: (n === page ? 'on ' : '') + (lock ? 'lk ' : done ? 'ok ' : '') + (gate ? 'gt ' : '') + (n > 8 ? 'end' : ''), go: go(n) }; });
    const c = pages[page - 1], g = nums.find(n => n > last);
    return { pages, up10: pages.slice().reverse(), pgN: 'Page ' + page, pgS: page > last ? 'Opens on ' + isle(page).n : c.full === c.of ? 'Done' : c.full + ' of ' + c.of + ' full', gateT: g ? 'Page ' + g + ' opens on ' + isle(g).n : 'All ten pages are open', prev: go(Math.max(1, page - 1)), next: go(Math.min(top, page + 1)), pc: page === 1 ? 'off' : '', nc: page === top ? 'off' : '' };
  }
  upgrades(V, L, I, set, open) {
    const s = this.state, team = L.filter(Boolean), pid = s.up != null ? s.up : team[0] || D.pets[0].id, p = P[pid], k = L.indexOf(pid), has = s.own[pid] != null, next = D.isl[s.isl + 1];
    const rest_ = D.pets.filter(q => !team.includes(q.id)), mineQ = rest_.filter(q => s.own[q.id] != null), noQ = rest_.filter(q => s.own[q.id] == null && (!s.mine || q.id === pid)), pick = (q, c) => ({ n: P[q].n, im: 'p' + q, cls: (q === pid ? 'on' : '') + c, go: set({ up: q, nd: null, pg: null }) });
    V.ups = team.map(q => pick(q, '')).concat(mineQ.map((q, j) => pick(q.id, j ? '' : ' gp')), noQ.map((q, j) => pick(q.id, ' no' + (j ? '' : ' gp'))));
    // level: belongs to the place. Pets outside the team copy your lowest one
    const low = Math.min(...s.lv.slice(0, Math.max(1, team.length)).map(v => Math.max(1, val(v)))), lv = k >= 0 ? Math.max(1, val(s.lv[k])) : low, cap = I.cap, need = lv >= cap ? 0 : D.exp[cap] - D.exp[lv], have = TREAT.reduce((a, t) => a + val(s.bag[t[0]]) * t[1], 0), miss = Math.max(0, need - have), go = cap - lv;
    const last = D.pages[s.isl][D.pages[s.isl].length - 1], mine = s.done[pid] || {}, TR = D.trees[p.t], L10 = x => val(mine[x[0]]), opened = n => TR[n].some(x => L10(x) < 10);
    const nums = Object.keys(TR).map(Number), firstOpen = nums.find(n => n <= last && opened(n)) || last, page = s.pg || firstOpen, T = TR[page], from = n => D.isl.find(x => D.pages[x.i].includes(n)).n;
    const F = FOODS[p.t], stock = F.map(f => val(s.bag[f])), cost = (x, a) => { const c = [0, 0, 0]; D.pat[x[5]].slice(a).forEach(q => q.forEach((v, j) => { c[j] += v; })); return c; };
    const chips = c => c.map((v, j) => ({ im: 'i' + F[j], v: fmt(v), raw: v, cls: v > stock[j] ? 'short' : '' })).filter(x => x.raw > 0);
    const todo = T.filter(x => L10(x) < 10), rest = [0, 0, 0]; todo.forEach(x => cost(x, L10(x)).forEach((v, j) => { rest[j] += v; }));
    const sel = T.find(x => x[0] === s.nd) || todo[0] || null;
    const role = k === 0 ? 0 : k > 0 ? 1 : 2, share = [1, .5, .2][role], shp = k < 0 ? 1 : share, full = {}; nums.filter(n => n <= last).forEach(n => TR[n].forEach(x => { full[x[0]] = 10; })); Object.keys(mine).forEach(n => { if (!full[n]) full[n] = mine[n]; });
    const SN = ['HP', 'ATK', 'DEF', 'SPD'].concat(D.st.ex.map(e => D.stat[e])), f2 = (v, i) => i < 4 ? fmt(v) : (Math.round(v * 10) / 10) + '%', show = [1, .5, .2].map(q => s.full ? this.stats(pid, Math.max(lv, cap), full, q) : this.stats(pid, lv, mine, q)), ever = this.points(pid, full), locked = page > last, lisl = D.isl.find(x => D.pages[x.i].includes(page));
    const plus = (x, y) => x.map((v, i) => [v - y[i], i]).filter(q => q[0] > (q[1] < 4 ? .5 : .004)).map(q => SN[q[1]] + ' +' + (q[1] < 4 ? fmt(q[0]) : (Math.round(q[0] * 100) / 100) + '%')).join(', ');
    // spacing from the game: between two rows there is a whole icon of empty space, and lines only run straight up or across
    const rows = Math.max(...T.map(x => x[1])), ROW = 76, TH = (rows - 1) * ROW + 84, X = x => 27 + x[2] * 43, Y = x => TH - 42 - (x[1] - 1) * ROW, by = {}; T.forEach(x => { by[x[0]] = x; });
    this.pgNow = page; // another island keeps the page you were looking at
    this.trAim = { k: pid + '/' + page, y: todo.length && page <= last ? Math.max(...todo.map(Y)) : TH };
    const selv = sel ? L10(sel) : 0, only = sel ? plus(this.stats(pid, lv, { ...mine, [sel[0]]: 10 }, shp), this.stats(pid, lv, { ...mine, [sel[0]]: selv < 10 ? selv : 0 }, shp)) : '';
    const hv = i => V.bagRows[i].items;
    V.u = { hav0: hv(0), hav1: hv(p.t + 1), n: p.n, food: 'i' + F[0], toPet: open(pid), slotted: k >= 0, lv: s.lv[k], cap, capText: 'max on ' + I.n, setLv: e => this.setLv(k, digits(e, 250)), dn: this.hold(k, -1), up: this.hold(k, 1), k1: e => { if (!e.detail) this.setLv(k, Math.max(1, lv - 1)); }, k2: e => { if (!e.detail) this.setLv(k, Math.min(250, lv + 1)); },
      need: k < 0 ? 'Level ' + lv + '. Pets outside your team copy the lowest level in your team, so there is nothing to feed here.' : lv >= cap ? 'Done for ' + I.n + '.' + (next ? ' ' + next.n + ' takes you to ' + next.cap + '.' : '') : miss === 0 ? 'You have enough treats for the last ' + go + (go === 1 ? ' level.' : ' levels.') : go + (go === 1 ? ' level' : ' levels') + ' to go. ' + (have > 0 ? 'On top of what you have, you still need:' : 'You still need:'),
      more: k >= 0 && miss > 0, treats: TREAT.map((t, j) => ({ im: 'i' + t[0], v: fmt(Math.ceil(miss / t[1])), or: j < 2 ? 'or' : '' })),
      whens: ['Now', 'When full'].map((n, q) => ({ n, cls: +s.full === q ? 'on' : '', go: set({ full: !!q }) })), whenT: s.full ? 'At level ' + Math.max(lv, cap) + ', with ' + (last > 1 ? 'pages 1 to ' + last : 'page 1') + ' of the tree filled. That is the most you can get on ' + I.n + '.' : 'At level ' + lv + ', with the tree as you have it.',
      roles: ['Main', 'Support', 'Not in team'].map((n, q) => ({ n, cls: 'h' + (has && q === role ? ' me3' : '') })), stats: SN.map((n, i) => ({ n, v: show.map((o, q) => ({ t: f2(o[i], i), cls: has && q === role ? 'me3' : '' })), on: i < 4 || ever[i + 4] > 0 })).filter(x => x.on),
      hasPt: !!sel && !locked, ptT: locked ? 'Page ' + page + ' is locked' : !sel ? 'This page is full' : selv >= 10 ? 'This point' : sel === todo[0] ? 'Next point' : 'This point', pbg: sel ? 'n' + GL(sel[3]) : '', pgl: sel ? 'g' + GL(sel[3]) : '', pn: sel ? (T.indexOf(sel) + 1) + '. ' + D.stat[sel[3]] : '', pgain: selv >= 10 ? (k < 0 ? 'Full. As your main it gives you ' : 'Full. It gives you ') + only : only ? (k < 0 ? 'Full, as your main it adds ' : 'Full, it adds ') + only : '',
      plv: sel ? (mine[sel[0]] === '' ? '' : selv) : '', pset: e => { this.mark(pid); this.setNode(pid, sel[0], digits(e, 10)); }, pdn: e => { this.mark(pid); this.repeat(() => this.addTo(pid, sel[0], -1))(e); }, pup: e => { this.mark(pid); this.repeat(() => this.addTo(pid, sel[0], 1))(e); }, pk1: e => { if (!e.detail) this.addTo(pid, sel[0], -1); }, pk2: e => { if (!e.detail) this.addTo(pid, sel[0], 1); }, pcan: !!sel && selv < 10, pcost: sel ? chips(cost(sel, selv)) : [],
      restText: locked ? 'To fill it later' : todo.length ? 'To fill page ' + page : 'Page ' + page + ' is done.', rest: chips(rest), any: !locked && T.some(x => L10(x) > 0), canUndo: s.hist.some(h => h[0] === pid && !this.same(h[1], mine)), undo: () => this.undo(pid), clear: () => { this.mark(pid); const m = {}; nums.filter(n => n < page).forEach(n => TR[n].forEach(x => { if (mine[x[0]] != null) m[x[0]] = mine[x[0]]; })); this.setState({ done: { ...s.done, [pid]: m }, nd: null, pg: page }); },
      ...this.picker(TR, page, last, L10, set),
      locked, lockT: 'Page ' + page + ' opens on ' + lisl.n, lockB: 'Switch to ' + lisl.n, lockGo: set({ isl: lisl.i, pg: page, nd: null }), trc: 'tr' + (locked ? ' lk' : ''), trh: TH + 'px', view: this.view, hint: locked ? 'Locked for now' : 'Tap to add a level, or hold to fill.',
      lines: T.flatMap(x => x[4].filter(n => by[n]).flatMap(n => { const y = by[n], a = X(x), b = X(y), t = Y(y), c = Y(x), m = (t + c) / 2, f = L10(x) >= 10 && L10(y) >= 10, q = (l, u, w, h) => ({ x: l - 2 + 'px', y: u - 2 + 'px', w: w + 4 + 'px', h: h + 4 + 'px', f, cls: 'ln' + (f ? ' f' : '') }); return a === b ? [q(a, t, 0, c - t)] : [q(a, m, 0, c - m), q(Math.min(a, b), m, Math.abs(b - a), 0), q(b, t, 0, m - t)]; })).sort((a, b) => a.f - b.f),
      nodes: T.map((x, j) => { const l = L10(x), f = l >= 10; return { x: X(x) + 'px', y: Y(x) + 'px', k: j + 1, num: !f, bg: l ? 'n' + GL(x[3]) : 'nOff', gl: 'g' + GL(x[3]), a: f ? '0%' : l * 10 + '%', tip: D.stat[x[3]] + ', ' + l + ' of 10', cls: 'nd' + (l ? '' : ' off') + (x === sel && !locked ? ' pkn' : ''), down: locked ? NOP : this.press(pid, x[0]), up: locked ? NOP : this.let(pid, x[0]), key: e => { if (!e.detail && !locked) this.tap(pid, x[0]); } }; }) };
  }
}
