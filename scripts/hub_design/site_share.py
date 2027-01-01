"""Website only: how each page joins the shared memory in me.js. The text runs at the end of the page's own script, so it can use the page's tables (P, D, RKOF ...).
Pages where you set what is yours (profile, relics, pets, spell book, gear) follow your island, class and fight and change them too; pages you only look around on (map, companions, tier list, prayer) open on them."""
import json, re, sqlite3
import released, goals, newstart, timers
import p_setup as PS, p_pets3 as P3, p_growth, p_chest, p_event
START = [1, 3, 6, 10, 16, 24]
PETS = {P3.PETS[n]['id']: START[c] + PS.XP[n][0] for n, c in PS.OWN.items()}      # rarity and stars of the example pets, one number like on the profile


def first():
    """The levels of the example's four pet places: what the profile starts from (SL0)."""
    byid = {P3.PETS[n]['id']: n for n in PS.OWN}; return [PS.XP[byid[p]][1] for p in PS.picks()[0][1][0][0]]



# every count there is, once. The storage chest's example comes first; the pets page, the relic wishes and the event add what the chest does not show
BAG = {1502: 20, 1541: 4, 1542: 0, 1550: 48, 1551: 5, 1552: 0, 1531: 0, 1532: 0, 304: 0, 311: 10, 3006: 420, **{x[0]: x[1] for _, l in p_chest.SHELVES for x in l}}
# the event page's tasks and their row in the home's lists: number there, 1 = the same task, 0 = the home asks for more
DAY = [('0.17', 1), ('0.0', 1), ('0.1', 0), ('0.2', 1), ('0.3', 1), ('0.16', 1)]; ONCE = [('3.0', 0), ('3.0', 1), ('3.1', 1), ('3.2', 1), ('3.3', 1)]
SAME = {'0.17': 'Log in', '0.0': 'Buy 6', '0.1': 'Pray', '0.2': 'Draw once', '0.3': 'Summon a pet', '0.16': 'Open a Wonder', '0.15': 'Fight the Gold Mimic', '3.0': 'Reach the top 4', '3.1': 'Guess right', '3.2': 'Play Savage', '3.3': 'Join Starfrost'}


def links():
    """The same task on both pages: stops the build when one of the two lists changed and the rows no longer match."""
    row = lambda q: {'0': PS.TODAY, '3': PS.EVT}[q.split('.')[0]][int(q.split('.')[1])][0]; L = []
    for k, lst, m in (('day', p_event.DAILY, DAY), ('once', p_event.ONCE, ONCE)):
        assert len(lst) == len(m)
        for i, (q, (h, same)) in enumerate(zip(lst, m)):
            assert q[0].startswith(SAME[h]) and row(h).startswith(SAME[h]), (q[0], row(h)); L.append([k, i, q[1], h, same])
    assert row('0.15').startswith(SAME['0.15']); return L + [['day', 'b', 50, '0.15', 1]]      # one fight with the Gold Mimic a day pays 50


def ranks(): return [dict(n=r["n"], it=r["it"]) for r in newstart.ladder()[1:]]


def tables(js):
    con = sqlite3.connect('file:' + released.path('data/sxs_public.db').replace('\\', '/') + '?mode=ro', uri=True); ids = set(BAG) | {int(i) for r in ranks() for i in r['it']}
    names = {con.execute('select name from items where id=?', (i,)).fetchone()[0]: i for i in sorted(ids)}
    for k, v in (("'BAG0'", BAG), ("'START'", {**newstart.tables(), 'no': newstart.skills()}), ("'NAMES'", names), ("'LINKS'", links())):
        assert js.count(k) == 1; js = js.replace(k, json.dumps(v, ensure_ascii=False, separators=(',', ':')))
    return js


JS = {
    'relics': """
{ const F2V = f => f === 0 ? { f: 0 } : f === 1 ? { f: 1 } : f === ARENA ? { f: 3 } : { f: 2, ev: ME.EV5[f - 2] }, V2F = v => v.f === 3 ? ARENA : v.f === 2 ? 2 + ME.ev5(v.ev) : v.f, BASE = ME.own() ? {} : { ...OWN0 };
  const own = s => { const u = ME.setup(), o = { ...BASE }; Object.entries(RKEEP()).forEach(([x, v]) => { if (v == null) delete o[x]; else o[x] = v; }); Object.entries(u.sk).forEach(([k, v]) => { if (k[0] === 'r' && P[+k.slice(1)]) o[k.slice(1)] = v; }); Object.entries(u.has).forEach(([k, v]) => { if (k[0] === 'r' && P[+k.slice(1)]) { if (!v) delete o[k.slice(1)]; else o[k.slice(1)] ??= 0; } }); return o; };
  ME.join(Component, { on: ['view', 'setup', 'income', 'bag'],
    read(s, how) { const v = ME.view(), u = ME.setup(), l = ME.mine(u, 'r', v), o = own(s), line = {}; if (l) EL.forEach((_, e) => { const q = l.slice(e * 4, e * 4 + 4).filter(x => P[x] && P[x].e === e && o[x] != null); if (q.length === 4) line[e] = q; }); return ME.diff(s, { isl: v.isl, cls: v.cls, f: V2F(v), ...(v.f === 2 ? { ev: V2F(v) } : {}), own: o, line, ...(how === 'first' && ME.own() && !Object.keys(o).length ? { mine: false } : {}), bag: Object.fromEntries(Object.keys(s.bag).map(i => [i, ME.have(i)])) }); },
    write(a, s) { if (a.bag !== s.bag) ME.count(s.bag); if (a.isl !== s.isl || a.cls !== s.cls || a.f !== s.f) ME.look({ isl: s.isl, cls: s.cls, ...F2V(s.f) });
      const ch = [...new Set([...Object.keys(a.own), ...Object.keys(s.own)])].filter(x => a.own[x] !== s.own[x] && !P[x].ob), ln = a.line !== s.line && a.isl === s.isl && a.cls === s.cls && a.f === s.f && Object.keys(s.line).length;
      if (ch.length || ln) ME.save(u => { ch.forEach(x => { const v = s.own[x]; if (v == null) { u.has['r' + x] = 0; delete u.sk['r' + x]; } else { u.sk['r' + x] = v; if (x in BASE) delete u.has['r' + x]; else u.has['r' + x] = 1; } }); if (ln) { const l = EL.flatMap((_, e) => this.four(e)); if (l.length === 20) ME.wear(u, 'r', l); } }); } }); }""",
    'pets': """
{ const MK0 = @PETS, LV0 = @LV0, nodes = t => Object.entries(D.trees[t]).map(([g, l]) => [+g, l.map(x => x[0])]), full = (t, n) => Object.fromEntries(nodes(t).filter(([g]) => g <= n).flatMap(([, l]) => l.map(x => [x, 10]))), pages = (t, m) => { let n = 0; for (const [g, l] of nodes(t).sort((a, b) => a[0] - b[0])) { if (g !== n + 1 || !l.every(x => +(m || {})[x] >= 10)) break; n = g; } return n; };
  ME.join(Component, { on: ['view', 'setup', 'bag'],
    read(s) { const v = ME.view(), u = ME.setup(), mk = {}; const M0 = ME.own() ? {} : MK0; Object.entries(M0).forEach(([x, m]) => { mk[x] = m; }); Object.entries(u.sk).forEach(([k, m]) => { if (k[0] === 's' && P[+k.slice(1)]) mk[k.slice(1)] = m; }); Object.entries(u.has).forEach(([k, h]) => { if (k[0] === 'p' && P[+k.slice(1)]) { if (!h) delete mk[k.slice(1)]; else mk[k.slice(1)] ??= RKS[P[+k.slice(1)].c0]; } });
      const own = Object.fromEntries(Object.entries(mk).map(([x, m]) => [x, RKOF(m)[0]])), l = ME.mine(u, 'p', v), line = l && l.length === 4 && l.every(x => own[x] != null) ? l : null, done = { ...s.done }; Object.keys(own).forEach(x => { const t = P[x].t, n = u.sk['p' + x] ?? (!ME.own() && x in MK0 ? 1 : 0); if (pages(t, done[x]) !== n) done[x] = full(t, n); });
      return ME.diff(s, { isl: v.isl, cls: v.cls, f: v.f, ...(v.f === 2 ? { ev: ME.ev5(v.ev) } : {}), mk, own, line, done, lv: LV0.map((q, j) => u.sl['p' + j] ?? (ME.own() ? 1 : q)), bag: Object.fromEntries(Object.keys(s.bag).map(i => [i, ME.have(i)])) }); },
    write(a, s) { if (a.bag !== s.bag) ME.count(s.bag); if (a.isl !== s.isl || a.cls !== s.cls || a.f !== s.f || s.f === 2 && a.ev !== s.ev) ME.look({ isl: s.isl, cls: s.cls, f: s.f, ...(s.f === 2 ? { ev: ME.EV5[s.ev] } : {}) });
      const M = z => x => z.own[x] == null ? null : z.mk && z.mk[x] && RKOF(z.mk[x])[0] === z.own[x] ? z.mk[x] : RKS[z.own[x]], ma = M(a), mb = M(s), ch = Object.keys({ ...a.own, ...s.own }).filter(x => ma(x) !== mb(x)), dn = a.done !== s.done ? Object.keys(s.done).filter(x => s.done[x] !== a.done[x]) : [], lv = s.lv.map((q, j) => j).filter(j => +s.lv[j] > 0 && s.lv[j] !== a.lv[j]), ln = s.line && a.line !== s.line;
      if (ch.length || dn.length || lv.length || ln) ME.save(u => { ch.forEach(x => { const m = mb(x); if (m == null) { u.has['p' + x] = 0; delete u.sk['s' + x]; } else { u.sk['s' + x] = m; if (x in MK0 && !ME.own()) delete u.has['p' + x]; else u.has['p' + x] = 1; } }); dn.forEach(x => { const n = pages(P[x].t, s.done[x]); u.sk['p' + x] = n; }); lv.forEach(j => { u.sl['p' + j] = +s.lv[j]; }); if (ln && s.line.length === 4) ME.wear(u, 'p', s.line); }); } }); }""",
    'skills': """
{ const L2C = [0, 1, 3, 2]; ME.join(Component, { on: ['view', 'skills'],      // the spell book's classes run Sorcerer, Sage, Duelist, Knight
    read(s, how) { const v = ME.view(), no = LSN(), on = ONS().map(l => l.map(x => no.includes(x) ? 0 : x)), o = how === 'first' && (s.v === 1 || s.ed) ? {} : { i: v.isl, l: L2C[v.isl ? v.cls : v.cls < 2 ? 0 : 2] };\n      // the book opens on the fight picked elsewhere (its tabs: 1 packs, 2 bosses, 3 events, 4 Arena); Overall and 4v4 are its own\n      if (v.f !== this.__vf) { if (how !== 'first' || s.v !== 1 && !s.ed) o.f = [2, 1, 3, 4][v.f]; this.__vf = v.f; } return ME.diff(s, { ...o, no, on, mk: load('sxs.skills.rank', v => v && typeof v === 'object', {}) }); },
    write(a, s) { if (a.i !== s.i || a.l !== s.l) ME.look({ isl: s.i, cls: L2C[s.l] });\n      const f = [undefined, 1, 0, 2, 3][s.f]; if (a.f !== s.f && f !== undefined) { this.__vf = f === 3 && !s.i ? 0 : f; ME.look({ f }); }
      if (a.on !== s.on && String(a.on[s.l]) !== String(s.on[s.l])) { const v = ME.view(), k = ME.key({ ...v, isl: s.i, cls: L2C[s.l] }), m = ME.J('sxs.skills.mine', {}), n = s.on[s.l]; ME.put('sxs.skills.mine', { ...m, [k]: [n.slice(0, 4), n.slice(4)] }); } } }); }""",
    'tier-list': "ME.join(Component, { on: ['view'], read(s) { return ME.diff(s, { i: ME.view().isl }); } });",
    'prayer': "ME.join(Component, { on: ['view'], read(s) { const v = ME.view(); return s.busy || s.res ? {} : ME.diff(s, { i: v.isl, l: [0, 1, 3, 2][v.cls] }); } });",
    'map': """{ const AREAS = @AREAS, vals0 = Component.prototype.renderVals; Component.prototype.renderVals = function () { const V = vals0.call(this); V.byPw = () => { this.mark(); const i = this.state.isl, o = ME.byPower(AREAS, i); this.setState(s => ({ open: s.open.map((x, j) => j === i ? o : x), puff: [] })); }; return V; };
  const KEEPS = ['show', 'aim', 'pick', 'bag', 'eat', 'own', 'grp', 'want', 'fav', 'marks', 'used', 'col'], T = () => new Date().toDateString(), sum = e => { const t = { ATK: 0, DEF: 0, HP: 0, SPD: 0 }; D.dish.forEach(d => Object.entries(d.v).forEach(([k, v]) => { t[k] += v * gain(e[d.id] || 0); })); return t; };
  ME.join(Component, { on: ['view', 'map', 'pw', 'start', 'setup', 'bag'], read(s, how) { const vi = ME.view().isl, go = how === 'first' || vi !== this.vi0; this.vi0 = vi; if (how === 'first') { this.eat0 = s.eat; setTimeout(() => ME.freshPw(), 0); } const o = ME.J('sxs.map', {}), k = {}; KEEPS.forEach(x => { if (o[x] && (o.day === T() || x !== 'marks' && x !== 'used' && x !== 'col')) k[x] = o[x]; }); return ME.diff(s, { ...k, open: ME.areas(AREAS), ...(go ? { isl: vi } : {}), rb: hhave(), meK: ME.level() + '|' + ME.pw() }); },
    write(a, s) { if (a.open !== s.open) s.open.forEach((o, i) => { if (o !== a.open[i]) ME.setAreas(AREAS, i, o); }); if (a.rb !== s.rb) ME.count(s.rb); if (KEEPS.some(k => a[k] !== s[k])) ME.put('sxs.map', { ...ME.J('sxs.map', {}), isl: s.isl, day: T(), ...Object.fromEntries(KEEPS.map(k => [k, s[k]])) });
      if (a.eat !== s.eat) { const x = sum(this.eat0), y = sum(s.eat); ME.put('sxs.adds', { ...ME.J('sxs.adds', {}), dish: Object.fromEntries(Object.keys(y).map(k => [k, y[k] - x[k]])) }); } } }); }""",
    'companions': """{ const give = Component.prototype.give, vals = Component.prototype.renderVals, adds = s => ISL.map((_, j) => { const t = Array(14).fill(0); for (const id in s.lv) { const p = C0[id]; if (!p || p.m > j) continue; const e = exLv(id, j), l = j > s.isl ? Math.max(e, s.lv[id]) : s.lv[id]; CUM[p.cv][l].forEach((v, k) => { t[k] += v - CUM[p.cv][e][k]; }); } return t; });
  // a gift you gave leaves the storage chest; Undo puts it back
  Component.prototype.give = function (id, v, item) { this.gave = item ? ME.take({ [item]: 1 }) : null; give.call(this, id, v); };
  Component.prototype.renderVals = function () { const V = vals.call(this), go = V.ungo; V.ungo = () => { if (this.state.undo) { ME.back(this.gave); this.gave = null; } go(); }; return V; };
  ME.join(Component, { on: ['view', 'people', 'bag'], read(s) { const v = ME.view(), p = ME.J('sxs.people', {}); return ME.diff(s, { isl: v.isl, cls: v.cls, bagn: ME.J('sxs.bag', {}), ...(p.lv ? { lv: p.lv, xp: p.xp || {}, jr: p.jr || {} } : {}) }); },
  write(a, s) { if (a.lv !== s.lv || a.xp !== s.xp || a.jr !== s.jr) ME.put('sxs.people', { lv: s.lv, xp: s.xp, jr: s.jr }); if (a.lv !== s.lv) ME.put('sxs.adds', { ...ME.J('sxs.adds', {}), people: adds(s) }); } }); }""",
    'event': """{ const FIGHT = D.daily.length - 1, day = d => { const { b, ...r } = d; return b ? { ...r, [FIGHT]: 1 } : r; };      // the Gold Mimic is 'b' in the shared ticks
  Component.prototype.tick = function (k, i) { ME.quest(k, k === 'day' && i === FIGHT ? 'b' : i, !this.state[k][i]); };      // ticks the same task on the home; the Crests go to your count
  const KEEP = ['got', 'paid', 'star', 'lv', 'bash'];
  ME.join(Component, { on: ['event', 'bag'], read(s) { const e = ME.event(); return ME.diff(s, { have: ME.have(3006), once: e.once, day: day(e.day), got: e.got || {}, paid: e.paid || {}, star: e.star || [], lv: e.lv, bash: e.bash || 0 }); },
    write(a, s) { if (a.have !== s.have) ME.count({ 3006: s.have }); if (KEEP.some(k => a[k] !== s[k])) ME.put('sxs.event', { ...ME.event(), ...Object.fromEntries(KEEP.map(k => [k, s[k]])) }); } }); }""",
    'storage': """{ const P = Component.prototype, build = P.build, draw = P.draw, set = P.set, RK = @RANKS, T0 = T.map(t => ({ g: t.g, m: t.m, b: t.b, w: t.w }));
  const save = () => { const o = {}; T.forEach(t => { if (t.n !== ME.have(t.id)) o[t.id] = t.n; }); ME.count(o); };
  // your counts, and what the next rank costs: you ranked up on the home, then the one after it counts here
  const load = () => { const u = ME.setup(), r = u.up ? 1 + ((u.gl || {}).r || 0) : 0, R = RK[r]; T.forEach((t, k) => { const z = T0[k]; t.n = ME.have(t.id); t.g = z.g; t.m = z.m; t.b = z.b; t.w = 0;
      const isRank = z.g || (z.m && /^Ranking up/.test(z.m[1])), n = R && R.it[t.id]; if (z.b) { t.b = z.b.map(b => !/^Rank up/.test(b[1]) ? b : n ? [b[0], 'Rank up to ' + R.n, 1, n, 's', '', n, 0] : null).filter(Boolean); if (!t.b.length) t.b = null; }
      if (isRank) { t.g = n ? ['', n] : null; t.m = n ? [n, 'Ranking up to ' + R.n] : null; } if (t.b && z.m && t.b.every(b => b[6])) t.m = [t.b.reduce((a, b) => a + b[6], 0), '']; }); };
  let own = 0; P.build = function () { load(); build.call(this); ['bag', 'setup'].forEach(k => ME.on(k, () => { if (own) return; load(); this.draw(); })); };
  P.set = function (n, i) { set.call(this, n, i); own = 1; save(); own = 0; }; P.draw = function () { own = 1; save(); own = 0; draw.call(this); }; }""",
}
JS['index'] = JS['profile'] = """
{ const CRU = t => { const E = t.evs(t.state); return [E[1][4], E[2][4]]; }, SL = [0, 1, 3, 2];
  const RK = @RANKS, at = s => s.col.up ? 1 + s.gl.r : 0, gvals = Component.prototype.gvals, KN = ['ATK', 'HP', 'DEF', 'SPD'], PN = [, , , , 'ATK', 'HP', 'DEF', 'SPD', 'DMG Boost', 'DMG RES', 'Crit Rate', 'Crit RES', 'Block Rate', 'Accuracy'];
  // your companions and the dishes you ate: what they add on top of the example's, worked out on their own pages
  const ADDED = function (s, o) { const x = s.adds; if (!x) return o; const add = (n, v, p) => { const four = n in D.base4; if (p && four) v = D.base4[n] * v / 100; if (!v || !(n in o)) return; o[n] = Math.max(0, o[n] + v); o.pw += p && !four ? v / 100 * WEI[n] * FOUR() : v * WEI[n]; };
    Object.entries(x.dish || {}).forEach(([n, v]) => add(n, v, 1)); ((x.people || [])[s.isl] || []).forEach((v, k) => k < 4 ? add(KN[k], v) : add(PN[k], v / 100, 1)); return o; };
@STATS
  const BASE0 = Component.prototype.stats; Component.prototype.stats = function (s) { return ADDED.call(this, s, BASE0.call(this, s)); };
  // your level is a number you can type; a level your rank does not reach brings its rank along, without asking for the items
  const setLv = (t, n) => { const r = ME.fit(n), L = ME.J('sxs.paid', {}); for (let i = ME.ri(); i < r; i++) L[i] ||= {}; ME.put('sxs.paid', L); ME.start({ lv: n, xp: 0 }); t.setState(z => ({ lvs: null, rk: Math.max(z.rk, r), col: { ...z.col, up: r > 0, ub: null }, gl: { ...z.gl, r: Math.max(0, r - 1) }, was: null })); };
  const vals = Component.prototype.renderVals; Component.prototype.renderVals = function () { KEEPS(this.state); D.base4 = ME.base4(); const V = vals.call(this), l = ME.level(), s = this.state; V.myLv = l; V.lvT = s.lvs ?? String(l); V.lvCh = e => this.setState({ lvs: e.target.value.replace(/\D/g, '').slice(0, 3) }); V.lvFo = e => e.target.select(); V.lvKey = e => { if (e.key === 'Enter') e.target.blur(); }; V.lvBl = () => { const n = Math.min(ME.top, +(this.state.lvs || 0)); if (n > 0 && n !== l) setLv(this, n); else this.setState({ lvs: null }); }; return V; };
  // what a goal costs, beside what you have of it
  Component.prototype.gvals = function (...a) { const V = gvals.apply(this, a); V.gsteps = V.gsteps.map(x => ({ ...x, it: x.it.map(i => { const m = /^([\\d,]+) (.+)$/.exec(i.t), id = m && ME.NAMES[m[2]]; return id ? { ...i, n: m[2], t: TH(ME.have(id)) + ' / ' + m[1] } : i; }) })); return V; };
  // ranking up uses its items; Undo gives back exactly what it took. Kept under the rank, so two open pages never pay twice
  const pay = (p, n) => { const L = ME.J('sxs.paid', {}); for (let r = p; r < n; r++) if (RK[r] && !L[r]) { L[r] = {}; ME.put('sxs.paid', L); L[r] = ME.take(RK[r].it); ME.put('sxs.paid', L); } for (let r = p - 1; r >= n; r--) if (L[r]) { const t = L[r]; delete L[r]; ME.put('sxs.paid', L); ME.back(t); } };
  @TIMERS
  const LEAD = () => { const o = ME.areas(AREAS); let n = 0; while (n < NUMBERED.length && o[NUMBERED[n][0]][NUMBERED[n][1]]) n++; return n; };      // numbered areas open one after the other: the goals go on from there
  ME.join(Component, { on: ['view', 'bag', 'adds', 'start', 'map', 'pw', 'ct', 'statues'], read(s, how) { if (how === 'first') ME.look({ cru: CRU(this) }); const ld = LEAD(); const v = ME.view(); return ME.diff(s, { bagn: ME.J('sxs.bag', {}), stu: STGET(), ct: ME.J('sxs.ct', {}), ...(ld > s.gl.m ? { gl: { ...s.gl, m: ld } } : {}), lvn: ME.J('sxs.start', {}), adds: ME.J('sxs.adds', null), isl: v.isl, cls: v.cls, f: v.f, ev: v.ev, sel: v.isl !== s.isl || v.cls !== s.cls ? '' : s.sel }); },
    write(a, s) { if (a.ct !== s.ct) ME.put('sxs.ct', s.ct); if (['isl', 'cls', 'f', 'ev', 'srv'].some(k => a[k] !== s[k])) ME.look({ isl: s.isl, cls: s.cls, f: s.f, ev: s.ev, cru: CRU(this) });
      if (a.got !== s.got) Object.keys({ ...a.got, ...s.got }).forEach(k => { if (!!a.got[k] !== !!s.got[k]) ME.home(k, !!s.got[k]); });
      if (at(a) !== at(s)) pay(at(a), at(s));
      if (a.mine !== s.mine && this.key(a) === this.key(s)) { const l = SL[s.isl ? s.cls : s.cls < 2 ? 0 : 2], n = this.want(s).flat(); if (n.length === 8) { ME.put('sxs.skills.on', { ...ME.J('sxs.skills.on', {}), [l]: n }); ME.tell('skills'); } } } }); }"""
JS['recipes'] = JS['gather'] = JS['map']


def join(html, page):
    html = timers.apply(newstart.apply(html, page), page)
    js = JS.get(page)
    if not js: return html
    js = js.replace('@TIMERS', timers.JS.strip()).replace('@AREAS', json.dumps(timers.areas()[0], separators=(',', ':'))).replace('@STATS', newstart.STATS.strip()).replace('@RANKS', json.dumps(ranks(), ensure_ascii=False))
    def once(a, b):
        nonlocal html
        if html.count(a) < 1 or '/*resp*/' not in html and html.count(a) != 1: raise SystemExit(f'{page}: {html.count(a)} times: {a[:60]}')
        html = html.replace(a, b)
    if page == 'companions': once('this.give(pick, v * 1.25)', 'this.give(pick, v * 1.25, id)'); once("t: `Gave ${p.n} 1 ${n}`", "t: `Gave ${p.n} 1 ${n}` + (window.ME.have(id) ? `, you have ${F(window.ME.have(id))}` : '')")
    a = html.rindex('class Component extends '); b = html.index('</script>', a)
    if page == 'pets': js = js.replace('@PETS', json.dumps(PETS)).replace('@LV0', json.dumps(first()))
    return html[:b] + '(ME => {' + js.strip() + '})(window.ME);\n' + html[b:]      # window.ME: the map has a ME of its own
