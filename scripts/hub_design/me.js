// Website only. What is yours, in one place: a change on any page shows on every page that uses it.
//   sxs.view   the island, class and fight you chose: { isl, cls, f, ev }  f 0 bosses, 1 packs, 2 event (ev = its number on the profile), 3 Arena; cru = the Crucible's boss of today and the next
//   sxs.setup  what you have and wear (the profile writes it too): sk stars and ranks, sl slot levels, my your own picks per island, class and fight, has what you added (1) or do not have (0)
//   sxs.gear*  the bags (gear_store.js) · sxs.skills.* (the spell book) · sxs.rest (your stats without gear) · sxs.income (the income relics) · sxs.people, sxs.event
//   sxs.bag    how many you have of everything: one count per item, whichever page shows it. What you never set is the example's (BAG0, from the storage chest)
//   sxs.today  what you ticked in the lists on the home; the event page ticks the same tasks · sxs.map (map and recipes) · sxs.adds (what your companions and dishes add to your stats)
// A page joins with ME.join(Component, { read(state, how), write(before, now) }) (site_share.py). What a page only shows it follows; it never changes what you chose by being looked at.
const ME = window.ME = (() => {
  // everybody starts at level 1 with nothing. What an older version of the site kept was laid over an example player and means nothing without it: put aside once, under old.sxs
  const T0 = 'START'; try { const L = localStorage; if ((JSON.parse(L.getItem('sxs.start')) || {}).v !== 3) { const mine = L.getItem('sxs.mine') === '1', o = {}; Object.keys(L).filter(k => k.startsWith('sxs.') && k !== 'sxs.server.start' && k !== 'sxs.mine' && !(mine && k === 'sxs.map')).forEach(k => { o[k] = L.getItem(k); }); if (Object.keys(o).length) L.setItem('old.sxs', JSON.stringify(o)); Object.keys(o).forEach(k => L.removeItem(k)); L.setItem('sxs.start', JSON.stringify({ v: 3, lv: 1, xp: 0 })); L.setItem('sxs.skills.no', JSON.stringify(T0.no)); } } catch { }
  const J = (k, d) => { try { const v = JSON.parse(localStorage.getItem(k)); return v && typeof v === 'object' ? v : d; } catch { return d; } }, put = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch { } };
  const fns = {}, tell = k => (fns[k] || []).forEach(f => f()), on = (k, f) => { (fns[k] ||= []).push(f); return () => { fns[k] = fns[k].filter(x => x !== f); }; };
  const int = (x, n, d) => Number.isInteger(x) && x >= 0 && x < n ? x : d;
  const view = () => { const v = J('sxs.view', {}), isl = int(v.isl, 8, 0), f = int(v.f, 4, 0); return { isl, cls: int(v.cls, 4, 0), f: f === 3 && !isl ? 0 : f, ev: int(v.ev, 6, 0), cru: Array.isArray(v.cru) ? v.cru : [1, 0] }; };
  const look = o => { const a = view(), b = { ...a, ...o }; if (JSON.stringify(a) !== JSON.stringify(b)) { put('sxs.view', b); tell('view'); } };
  const setup = () => { const s = J('sxs.setup', {}), o = x => x && typeof x === 'object' && !Array.isArray(x) ? x : {}; return { ...s, sl: o(s.sl), sk: o(s.sk), my: o(s.my), myb: o(s.myb), has: o(s.has) }; };
  const save = f => { const s = setup(); f(s); put('sxs.setup', s); tell('setup'); };
  // the name a pick is kept under, the same as on the profile: island, class (two on Verdantglade), fight; the Crucible per boss
  const key = (v = view()) => v.isl + '|' + (v.isl ? v.cls : v.cls < 2 ? 0 : 1) + '|' + (v.f === 2 && (v.ev === 1 || v.ev === 2) ? 'b' + v.cru[v.ev - 1] : v.f);
  const mine = (s, part, v) => { const k = part + '|' + key(v), l = s.my[k]; return Array.isArray(l) && !s.myb[k] ? l : null; };
  const wear = (s, part, l, v) => { const k = part + '|' + key(v); s.my[k] = l; s.myb[k] = 0; };
  window.addEventListener('storage', e => { if (!e.key) return; if (e.key.startsWith('sxs.')) tell(e.key.slice(4).split('.')[0]); });
  // your stats without your gear, worked out by the profile for every island, class and fight. Changed something elsewhere since? Then the profile works it out again, out of sight
  const mark = () => { let h = 5381; const t = 'BUILD' + ['sxs.start', 'sxs.setup', 'sxs.adds', 'sxs.skills.on', 'sxs.skills.mine', 'sxs.skills.rank'].map(k => localStorage.getItem(k)).join('|'); for (let i = 0; i < t.length; i++) h = h * 33 + t.charCodeAt(i) | 0; return h; };
  const rest = k => (J('sxs.rest', {}).v || {})[k]; let fr = null; on('rest', () => { if (fr) { fr.remove(); fr = null; } });
  let asked = false; on('view', () => { if (asked) fresh(); });      // another island: its stats too
  const fresh = () => { asked = true; const R = J('sxs.rest', {}); if (window.name === 'merest' || fr || R.m === mark() && Object.keys(R.v || {}).some(k => k.startsWith(view().isl + '|'))) return; fr = document.createElement('iframe'); fr.name = 'merest'; fr.src = 'profile.html'; fr.hidden = true; fr.tabIndex = -1; fr.setAttribute('aria-hidden', 'true'); document.body.appendChild(fr); };
  // your Power as the profile counts it, for the map. It is counted again (by the profile, out of sight) when you, your gear or your pick changed
  const pmark = () => { let h = mark(); const t = Object.keys(localStorage).filter(k => k.startsWith('sxs.gear') || k === 'sxs.view').sort().map(k => localStorage.getItem(k)).join('|'); for (let i = 0; i < t.length; i++) h = h * 33 + t.charCodeAt(i) | 0; return h; };
  const pw = () => J('sxs.pw', {}).v || 0, setPw = v => { const o = J('sxs.pw', {}), m = pmark(); if (o.v !== v || o.m !== m) { put('sxs.pw', { v, m }); tell('pw'); } };
  let pf = null; const freshPw = () => { if (window.name === 'merest' || pf || J('sxs.pw', {}).m === pmark()) return; pf = document.createElement('iframe'); pf.name = 'merest'; pf.src = 'profile.html'; pf.hidden = true; pf.tabIndex = -1; pf.setAttribute('aria-hidden', 'true'); document.body.appendChild(pf); };
  // how the pages number the events: the profile lists today's and the next Crucible boss apart, the others one Crucible
  const EV5 = [0, 1, 3, 4, 5], ev5 = e => [0, 1, 1, 2, 3, 4][e];
  const join = (C, a) => {
    const P = C.prototype, render = P.renderVals, did = P.componentDidUpdate, up = P.componentDidMount, off = P.componentWillUnmount;
    P.renderVals = function () { if (!this.__me) { this.__me = 1; this.state = { ...this.state, ...a.read.call(this, this.state, 'first') }; this.__was = this.state; } return render.call(this); };
    P.componentDidMount = function () { if (up) up.call(this); const go = () => { const o = a.read.call(this, this.state, 'again'); if (o && Object.keys(o).length) { this.__quiet = 1; this.setState(o); } }; this.__off = (a.on || ['view', 'setup']).map(k => on(k, () => { if (!this.__own) go(); })); };
    P.componentDidUpdate = function (p) { if (did) did.call(this, p); const w = this.__was, s = this.state; if (w === s) return; this.__was = s; if (this.__quiet) { this.__quiet = 0; return; } if (a.write) { this.__own = 1; try { a.write.call(this, w, s); } finally { this.__own = 0; } } };
    P.componentWillUnmount = function () { if (off) off.call(this); (this.__off || []).forEach(f => f()); };
  };
  // your level and rank. A rank opens the next levels, so your level is never below what your rank asks for, nor above what it allows. ri = number of your rank, 0 = none yet
  const ri = () => { const s = setup(); return s.up ? Math.min(T0.cap.length - 1, 1 + ((s.gl || {}).r || 0)) : 0; }, cap = (i = ri()) => T0.cap[i], start = o => { put('sxs.start', { v: 3, ...o }); tell('start'); };
  const level = () => { const i = ri(); return Math.max(i ? cap(i - 1)[0] : 1, Math.min(cap(i)[0], J('sxs.start', {}).lv || 1)); }, xp = () => { const l = level(), s = J('sxs.start', {}); return T0.xp[l - 1] + (s.lv === l && s.xp || 0); }, xpto = () => T0.xp.slice(level() - 1, cap()[0]), xpone = () => { const l = level(); return l < T0.xp.length ? T0.xp[l] - T0.xp[l - 1] : 0; };
  const gain = n => { const v = Math.min(xp() + n, T0.xp[cap()[0] - 1]), l = T0.xp.filter(x => x <= v).length; start({ lv: l, xp: v - T0.xp[l - 1] }); }, fit = l => { const i = ri(); return l <= cap(i)[0] && (!i || l >= cap(i - 1)[0]) ? i : T0.cap.findIndex(c => c[0] >= l); };
  // the four stats a character has bare, and an empty bag: five places with nothing in them
  const fourAt = (l, r) => T0.lv[l - 1].map((v, j) => v + T0.rk[r][j]), four = () => fourAt(level(), ri()), base4 = () => (([HP, ATK, DEF, SPD]) => ({ HP, ATK, DEF, SPD }))(four()), gbase = () => (([MaxHp, Attack, Defence, Speed]) => ({ MaxHp, Attack, Defence, Speed }))(four());
  // what Elemental Mastery and the like are measured against at your level, and the ore and Rolla a day brings at your rank (above Master: Master's)
  const mb = () => T0.mb[level() - 1], inc = () => T0.inc[ri()];
  const rest0 = () => ({ ElementMaster: 0, ElementResistance: 0, KongFuResistance: 0, CritRatePercent: 0, CritPowerPercent: 5000, BlockPercent: 0, BlockAvoidPercent: 0, DmgAddPercent: 0, DmgReducePercent: 0, ...gbase() });
  const bag0 = () => ({ items: [0, 1, 2, 3, 4].map(s => ({ id: 0, s, n: 'Empty slot', q: 0, lv: 1, set: 0, mu: 1, mu2: 1, mc: 0, cc: 0, m: [['Attack', 'Attack', 'MaxHp', 'Defence', 'Speed'][s], 0], c: ['MaxHp', 0], l: [] })), worn: [0, 1, 2, 3, 4], plus: [0, 0, 0, 0, 0], gems: [null, null, null, null, null], weeks: {}, mine: false });
  // how many you have. count sets numbers, take uses things up (never below none) and says what it took
  const BAG0 = 'BAG0', NAMES = 'NAMES', own = () => true, have = i => { const v = J('sxs.bag', {})[i]; return Number.isFinite(v) ? v : 0; };
  const count = o => { const b = J('sxs.bag', {}); let ch = 0; for (const i in o) { const v = Math.max(0, Math.min(99999999, Math.round(+o[i] || 0))); if (v !== have(i)) { b[i] = v; ch = 1; } } if (ch) { put('sxs.bag', b); tell('bag'); } };
  const take = o => { const t = {}; for (const i in o) { const n = Math.min(have(i), o[i]); if (n > 0) t[i] = n; } count(Object.fromEntries(Object.entries(t).map(([i, n]) => [i, have(i) - n]))); return t; }, back = t => count(Object.fromEntries(Object.entries(t || {}).map(([i, n]) => [i, have(i) + n])));
  // the server's clock: whole hours from UTC, worked out from the time you typed (sxs.zone). A new day starts at 08:00 there; nothing typed: at midnight UTC
  const zone = () => { const z = parseInt(localStorage.getItem('sxs.zone'), 10); return z >= -11 && z <= 12 ? z : null; }, off = () => zone() === null ? 0 : (zone() - 8) * 36e5, dayn = (t = Date.now()) => Math.floor((t + off()) / 864e5);
  const at8 = d => zone() === null ? +new Date(d + 'T08:00') : Date.parse(d + 'T08:00:00Z') - zone() * 36e5, clock = () => zone() === null ? '' : new Date(Date.now() + zone() * 36e5).toISOString().slice(11, 16);
  const setClock = v => { const m = /^(\d\d):(\d\d)/.exec(v || ''); if (!m) return; const n = new Date(); let z = Math.round((+m[1] * 60 + +m[2] - n.getUTCHours() * 60 - n.getUTCMinutes()) / 60); z = ((z + 11) % 24 + 24) % 24 - 11; localStorage.setItem('sxs.zone', z); location.reload(); };
  window.addEventListener('storage', e => { if (e.key === 'sxs.zone') location.reload(); });
  // Which areas are open: what your Power and level can beat, one after the other. An area that needs an item stays closed until you open it; what you open or close yourself (sxs.map, hand) always holds.
  // A: per island { f: first area, a: { number: [Power, level it asks for, areas to finish first, needs an item, next to, level of its monsters, 1 = numbered] } }
  const hand = () => { const o = J('sxs.map', {}); if (Array.isArray(o.hand)) return Array.from({ length: 8 }, (_, i) => o.hand[i] || {}); const h = Array.from({ length: 8 }, (_, i) => Object.fromEntries(Object.keys((o.open || [])[i] || {}).filter(k => o.open[i][k]).map(k => [k, 1]))); put('sxs.map', { ...o, hand: h }); return h; };
  // no Power in the game's list: as much as the numbered areas with monsters up to that level
  const needs = A => A.nd ||= (L => A.map(I => Object.fromEntries(Object.entries(I.a).map(([k, a]) => [k, a[0] || L.reduce((m, q) => q[5] <= a[5] ? Math.max(m, q[0]) : m, 0)]))))(A.flatMap(I => Object.values(I.a).filter(a => a[6])));
  const reach = (A, i, h) => { const I = A[i], N = needs(A)[i], o = {}, lv = level(), p = pw(), K = Object.keys(I.a); for (let go = true; go;) { go = false; for (const k of K) { if (o[k] || h[k] === 0) continue; const a = I.a[k]; if (h[k] || !a[3] && N[k] <= p && a[1] <= lv && a[2].every(q => o[q]) && (+k === I.f || a[4].some(q => o[q]))) { o[k] = 1; go = true; } } } return o; };
  const areas = A => hand().map((h, i) => reach(A, i, h)), same = (a, b) => { const x = Object.keys(a).filter(k => a[k]), y = Object.keys(b).filter(k => b[k]); return x.length === y.length && x.every(k => b[k]); };
  const setAreas = (A, i, want) => { const H = hand(), h = { ...H[i] }; for (let n = 0; n < 9; n++) { const o = reach(A, i, h), d = Object.keys(A[i].a).filter(k => !!o[k] !== !!want[k]); if (!d.length) break; d.forEach(k => { h[k] = want[k] ? 1 : 0; }); } for (const k of Object.keys(h)) { const v = h[k]; delete h[k]; if (!same(reach(A, i, h), want)) h[k] = v; } H[i] = h; put('sxs.map', { ...J('sxs.map', {}), hand: H }); };
  const byPower = (A, i) => { const H = hand(); H[i] = {}; put('sxs.map', { ...J('sxs.map', {}), hand: H }); return reach(A, i, {}); };
  // the event's tasks and the home's lists are the same tasks. LINKS: [list, number, Crests, the home's row, 1 = the same task, 0 = the home asks for more of it]
  const LINKS = 'LINKS', CREST = 3006, day = () => dayn(), week = () => Math.floor((day() + 3) / 7);
  const got = () => { const k = J('sxs.today', {}); return Object.fromEntries(Object.entries(k.got || {}).filter(([q]) => { const g = parseFloat(q.slice(0, q.lastIndexOf('.'))); return g === 0 || g === 3.5 || g === 7 ? k.d === day() : g === 1 || g === 8 ? k.w === week() : true; })); };
  const event = () => { const e = J('sxs.event', {}); return { ...e, once: { ...e.once }, day: e.d === day() ? { ...e.day } : {}, lv: e.lv || 0, d: day() }; };
  const ticks = (L, on, g) => { const e = event(); let c = 0; L.forEach(([k, i, v]) => { if (!!e[k][i] !== on) { e[k][i] = on ? 1 : 0; c += on ? v : -v; } }); if (g) put('sxs.today', { d: day(), w: week(), got: g }); if (c) put('sxs.event', e); if (c) { count({ [CREST]: have(CREST) + c }); tell('event'); } };
  const quest = (k, i, on) => { const l = LINKS.find(x => x[0] === k && x[1] === i), g = got(); if (l[4] || !on) g[l[3]] = on; ticks(on ? l[4] ? LINKS.filter(x => x[3] === l[3]) : [l] : l[4] ? [l] : [l, ...LINKS.filter(x => x[3] === l[3] && x[4])], on, g); };
  const home = (q, on) => { const L = LINKS.filter(x => x[3] === q); if (L.length) ticks(L, on); };
  // only what differs, so a page that already shows it does not draw again
  const diff = (s, o) => Object.fromEntries(Object.entries(o).filter(([k, v]) => JSON.stringify(v) !== JSON.stringify(s[k])));
  return { zone, dayn, at8, clock, setClock, areas, setAreas, byPower, own, top: T0.xp.length, level, ri, cap, xp, xpto, xpone, gain, fit, start, base4, fourAt, gbase, mb, inc, pw, setPw, freshPw, rest0, bag0, J, put, on, tell, view, look, setup, save, key, mine, wear, mark, rest, fresh, join, diff, EV5, ev5, NAMES, have, count, take, back, event, quest, home };
})();
