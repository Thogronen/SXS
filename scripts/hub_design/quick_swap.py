"""Swapping gear, relics and pets on the profile (user, 28 Dec: a slimmed-down panel with just quick swaps, and a way on to the full page; best for you first, not by Power: how much better you fight, then which stats change, Power small beside it).
Same panel and same rules as skill_pick.py: what you see is Best until you change it, a change is yours for that island, class and fight. Gear is one bag per class, the same one the Gear page works on (gear_store.js, gear_bags.py).
How much better: gear by gear_core.js (the Gear page's own rule), relics and pets by the figures of their own pages (relic_data.js, me_more.js), loaded when a panel opens or when what you own differs from the example.
swap(s, th) works on a built board after skill_pick.swap: (css, board)."""
import json, os
import core, p_setup as PS, p_pets3 as P3, p_forge as PF, p_armory as G
from p_one import url
import strips
def relic_strips(): h = strips.Image.open(os.path.join(strips.SP, 'relic_sheet3.webp')).height // 92; u, per = strips.cut('relic_sheet3.webp', h, 4); return json.dumps([u, 24, per])
from p_cabinet import F1, F2
HERE = os.path.dirname(os.path.abspath(__file__))


def once(s, a, b, n=1):
    assert s.count(a) == n, (s.count(a), a[:90]); return s.replace(a, b)


CSS = """<style>.whl .skp .swl.off{display:none!important}
.whl .swh .swp{margin-left:auto;height:30px;padding:0 11px;border-radius:9px;background:#2a2a2a;color:#e4e793;font:700 13.5px/30px F2;text-decoration:none;white-space:nowrap;transition:background-color .2s}.whl .swh .swp:hover{background:#434343}.whl .swh .swp+.swx{margin-left:0}
.whl .skp .ob{flex:none;display:block;width:50px;height:50px;margin-left:2px}.whl .skp .ob>.im{width:100%;height:100%;display:block}.whl .skp .swk .ob{width:36px;height:36px;margin:0}
.whl .swg .swk.swb{height:auto;min-height:50px;padding:5px 10px 5px 8px}.swk.swb>span:not(.ob){flex:1;font:700 14px/18px F2}.swk.swb em{font:600 12.5px/16px F2}.swk.swb q{quotes:none;float:right;margin-left:8px;font:700 13px/18px F2;color:var(--mut)}.swk.swb q.up{color:#4c7a10}.swk.swb q.dn{color:#b3372f}.whl .swk.swb.cur q{color:#e4e793}
.whl .swg .swk.swb s{display:inline-block;width:auto;height:auto;flex:none;text-decoration:none;margin-left:7px;padding:1px 7px;border-radius:7px;background:rgba(47,125,91,.17);color:color-mix(in srgb,#2f9d6b 70%,var(--ink));font:700 11.5px/16px F2}
.swk.swb.cur s{background:rgba(228,231,147,.2);color:#e4e793}
.R.dk:not(:has(#nt:checked)) .swk.swb q.up,.R.lt:has(#nt:checked) .swk.swb q.up{color:#b5d65c}.R.dk:not(:has(#nt:checked)) .swk.swb q.dn,.R.lt:has(#nt:checked) .swk.swb q.dn{color:#f08a80}
.mid .bys{display:inline-flex;gap:2px;margin:-3px 0 -3px 8px;padding:2px;border-radius:10px;background:var(--g2);vertical-align:middle}.mid .bys button{height:22px;padding:0 10px;border-radius:8px;font:700 12.5px/22px F2;color:var(--mut)}.mid .bys button.on{background:#2a2a2a;color:#e4e793}
.whl .skp q{quotes:none}.whl .skp q:empty,.whl .skp q.nil{display:none}.swk.swb q{text-align:right}.swk.swb q small{display:block;font:600 12px/15px F2;color:color-mix(in srgb,var(--ink) 62%,transparent)}.whl .swk.swb.cur q small{color:inherit}
.qx{display:flex;align-items:center;gap:1px;min-height:16px;font:700 12px/16px F2;color:var(--mut)}.qx i{flex:none;display:block;width:14px;height:14px;background-position:50%;background-size:contain;background-repeat:no-repeat}.qx b{font:inherit;white-space:nowrap}.qx i+b{margin-left:5px}.swk.cur .qx{color:inherit}.swt .qx i{width:16px;height:16px}
.qc{display:flex;flex-wrap:wrap;gap:0 10px;margin-top:1px;font:700 12.5px/16px F2}.qc u{text-decoration:none;color:#4c7a10}.qc u.dn{color:#b3372f}.R.dk:not(:has(#nt:checked)) .qc u,.R.lt:has(#nt:checked) .qc u{color:#b5d65c}.R.dk:not(:has(#nt:checked)) .qc u.dn,.R.lt:has(#nt:checked) .qc u.dn{color:#f08a80}
.swk.swb s.nx{background:rgba(128,128,128,.2);color:var(--mut)}
@ART</style>"""

LOGIC = """
  // your own relics, pets and gear, next to your own skills (this.key: island, class and fight)
  myk(s, part) { return part + '|' + this.key(s); }
  mine_(s, part) { const k = this.myk(s, part), y = (s.my || {})[k]; if (!y || (s.myb || {})[k]) return null; const own = part === 'r' ? OWNR(s) : OWNP(s), n = part === 'r' ? 20 : 4; if (y.length !== n || !y.every(x => !x || D.names[x])) return null; return y.map(x => own[x] == null ? 0 : x); }
  pick0(s) { const n = this.pickEx(s); if (!OTHER(s)) return n; if (!MORE.ok) { MORE.load(() => this.forceUpdate()); return n; } return { ...n, rels: BESTR(s, FIGHT(s, this.evs(s))), pets: BESTP(s, FIGHT(s, this.evs(s))) }; }
  pick(s) { const n = this.pick0(s), r = this.mine_(s, 'r'), p = this.mine_(s, 'p'); return { ...n, ...(r ? { rels: r } : {}), ...(p ? { pets: p } : {}) }; }
  byss(s, part, N, ST) { const k = this.myk(s, part); return ['Best', 'Yours'].map((n, i) => ({ n, c: ((s.myb || {})[k] ? 0 : 1) === i ? 'on' : '', go: () => this.setState({ myb: { ...s.myb, [k]: i ? 0 : 1 }, main: -1, old: N, n: s.n + 1, was: ST }) })); }
  swap2(s, N, ST) { const k = s.sel[0], j = +s.sel.slice(1); if (s.sh || !k || !'rpg'.includes(k)) return null;
    const lv = s.stab === 'lv', tab = [['sw', 'Swap'], ['lv', k === 'g' ? 'Level' : k === 'p' ? 'Level and skill' : 'Level and stars']];
    const base = { lv, tabs: tab.map(([v, n]) => ({ n, c: (lv ? 'lv' : 'sw') === v ? 'on' : '', go: () => this.setState({ stab: v }) })), shut: () => this.setState({ sel: '', lk: null }), hc: 'swt', rc: 'ob', sts: [], text: '', meta: '', pill: '', pc: 'swl off', on: 'false', flip: NOP }, done = o => ({ ...o, main: -1, old: N, n: s.n + 1, was: ST });
    if (lv) return base; if (!MORE.ok && k !== 'g') MORE.load(() => this.forceUpdate());
    const F = FIGHT(s, this.evs(s)), say = ['bosses', 'packs', F.ev, 'the Arena'][s.f], row = (o, cur) => ({ st: [], lt: '', ch: [], tag: '', mark: '', mc: '', ...o, c: 'swk swb' + (cur ? ' cur' : ''), rc: 'ob', sts: [], pill: '', pc: 'swl off', on: 'false', al: '', flip: NOP, hm: false, tip: o.n });
    // what another choice does: how much better you fight, which stats change, and your Power
    const what = (o, g) => { const A = this.stats({ ...s, ...o }), L = []; Object.keys(ST).forEach(n => { if (n === 'pw') return; const d = A[n] - ST[n], x = D.more.find(q => q[0] === n), p = x && PC(x[1]); if (Math.abs(d) < (p ? .05 : .5)) return; L.push({ t: (d > 0 ? '+' : '−') + (p ? Math.abs(d).toFixed(1) + '%' : TH(Math.abs(d))) + ' ' + n, c: d > 0 ? 'up' : 'dn', w: Math.abs(d) * (p ? (WEI[n] || 1) / 100 * FOUR : WEI[n] ?? 2.5) }); }); const d = Math.round(A.pw - ST.pw);
      return { g, d: g == null ? '' : Math.abs(g) < .05 ? 'Same' : (g > 0 ? '+' : '−') + Math.abs(g).toFixed(1) + '%', dc: g > .05 ? 'up' : g < -.05 ? 'dn' : '', pw: d ? (d > 0 ? '+' : '−') + TH(Math.abs(d)) + ' Power' : '', ch: L.sort((a, b) => b.w - a.w).slice(0, 5) }; };
    // the one you wear on top, then what helps you most; the first of those is the best other choice, also after a swap
    const order = (L, cur) => { const a = L.filter(x => x.id === cur), w = L.filter(x => x.id !== cur && x.worn), o = L.filter(x => x.id !== cur && !x.worn).sort((x, y) => (y.g ?? 0) - (x.g ?? 0)); if (o[0] && o[0].g != null) { o[0].mark = o[0].g > .05 ? 'Best' : 'Next best'; o[0].mc = o[0].g > .05 ? '' : 'nx'; o[0].hm = true; } return [...a, ...o, ...w]; };
    if (k === 'r') { const e = j >> 2, id = N.rels[j], own = OWNR(s), rv = x => x ? RVAL(x, F, SMK(s, 'r', x)) : 0, kk = this.myk(s, 'r'), set = x => { const r = [...N.rels], at = r.indexOf(x); if (at >= 0) r[at] = id; r[j] = x; return { my: { ...s.my, [kk]: r }, myb: { ...s.myb, [kk]: 0 } }; };
      const say_ = x => { const K = KFOR('r', x), l = SLV(s, 'r', j, x), m = SMK(s, 'r', x); return K.stats.map((n, t) => ({ a: n, b: K.per(t) ? K.f(l, m, t).toFixed(1) + '%' : TH(K.f(l, m, t)) })); }, face = x => { const m = SMK(s, 'r', x); return x ? { st: RST(m), lt: (m ? '' : 'No stars, ') + (m ? 'Lv ' : 'Lv ') + SLV(s, 'r', j, x) } : { st: [], lt: '' }; };
      const L = Object.keys(own).map(Number).filter(x => RELEM(x) === e && RREG(x) <= s.isl);
      return { ...base, n: D.names[id], ic: 'im x' + id, sub: D.el[e] + ' relic' + (id ? ', ' + D.rar[D.gives[id][2]] : ''), ...face(id), nums: say_(id), groups: [{ n: 'Your ' + D.el[e] + ' relics, best for ' + say + ' first', L: order(L.map(x => { const at = N.rels.indexOf(x); return row({ id: x, n: D.names[x], ic: 'im x' + x, ...face(x), ...(x === id ? { d: 'Wearing', dc: '' } : at >= 0 ? { worn: 1, d: 'In slot ' + (at % 4 + 1), dc: '' } : what(set(x), MORE.ok ? 100 * (Math.exp((rv(x) - rv(id)) / 1e4) - 1) : null)), go: x === id ? NOP : () => this.setState(done(set(x))) }, x === id); }), id) }] }; }
    if (k === 'p') { const id = N.pets[j], q = D.pp[id], ty = p => D.pp[p].t, own = OWNP(s), kk = this.myk(s, 'p'), set = x => { const r = [...N.pets], at = r.indexOf(x); if (at >= 0) r[at] = id; r[j] = x; return { my: { ...s.my, [kk]: r }, myb: { ...s.myb, [kk]: 0 }, main: -1 }; }, face = x => { if (!x) return { st: [], lt: '' }; const [c, n] = GROW.rk(SMK(s, 's', x)), at = N.pets.indexOf(x); return { st: Array(n).fill('qs' + c), lt: D.rar[c] + ', Lv ' + SLV(s, 'p', at >= 0 ? at : j, x) }; }, team = MORE.ok ? PTEAM(s, F, N.pets) : 0;
      return { ...base, n: D.names[id], ic: 'im x' + id, sub: j ? 'Sub, gives you half its stats' : 'Main, fights with its skill', ...face(id), text: j ? '' : q.sk + ': ' + q.tx, nums: ((K, l, m) => K.stats.map((n, t) => ({ a: n, b: TH(K.f(l, m, t)) })))(KFOR('p', id, j), SLV(s, 'p', j, id), SMK(s, 'p', id)), groups: [{ n: 'Your pets, best for ' + say + ' first', L: order(Object.keys(own).map(Number).map(x => { const at = N.pets.indexOf(x), o = set(x), w = x === id ? 0 : what(o, MORE.ok ? 100 * (Math.exp(PTEAM(s, F, o.my[kk]) - team) - 1) : null); return row({ id: x, n: D.names[x], ic: 'im x' + x, ...face(x), tag: ty(x) + ', ' + D.pp[x].sk, ...(x === id ? { d: j ? 'In this slot' : 'Your main', dc: '' } : j && at > 0 ? { worn: 1, d: 'In slot ' + (at + 1), dc: '' } : { ...w, ...(at >= 0 ? { pw: at ? 'In slot ' + (at + 1) : 'Your main' } : {}) }), go: x === id ? NOP : () => this.setState(done(o)) }, x === id); }), id) }] }; }
    const B = GBAG(s), cur = B.worn[j], put = i => ({ ...B, worn: B.worn.map((w, z) => z === j ? i : w) }), lines = t => [t.m, t.c, ...t.l].map(GSAY).map(([a, b]) => ({ a, b })), t0 = B.items[cur], face = t => ({ st: [], lt: GRAR(t) + ', Lv ' + t.lv + ', +' + B.plus[j] }), G5 = GGAIN(s, F, B, GREST(s, ST, B, this));
    return { ...base, n: t0.n, ic: 'im y' + t0.id, sub: (j ? D.slots[j] : 'Weapon') + (t0.set ? ', ' + GSET.sets[t0.set][0] + ' set' : ''), ...face(t0), nums: lines(t0), groups: [{ n: 'In your bag, best for ' + say + ' first', L: order(B.items.map((t, i) => ({ t, i })).filter(x => x.t.s === j).map(({ t, i }) => row({ id: i, n: t.n, ic: 'im y' + t.id, ...face(t), tag: t.set ? GSET.sets[t.set][0] + ' set' : '', ...(i === cur ? { d: 'Wearing', dc: '' } : what({ gv: put(i) }, G5(put(i).worn))), go: i === cur ? NOP : () => { GEAR.put(GKEY(s), put(i), this); this.setState({ gw: Date.now(), old: N, n: s.n + 1, was: ST }); } }, i === cur)), cur) }] }; }
"""

HEAD = """
const GSET = @GSET, FULLP = @FULLP, GDATA = @GDATA, REL_E = @REL_E, REL_N = @REL_N /* their order, for relics that help equally */;
// ---- gear: one bag per class, shared with the Gear page; what a set of five is worth is worked out by the Gear page's own core
const GCORE = (D => { @CORE
  return { gain(isl, cls, rest, v, f) { const b = useBag(isl, cls, rest); loadBag(v); const now = stats(v.worn, D.plus); return w => power(stats(w, D.plus), now, f); } }; })(GDATA);
const GKEY = s => GEAR.bag(s.isl, s.cls), GEXB = s => { const k = GKEY(s); return k === 'sxs.gear' ? GDATA.bag0 : GDATA.bags.bags[+k.slice(-1)]; }, GBAG = s => s.gv || GEAR.get(GKEY(s)) || GEXB(s), GNO = s => !s.isl;
const GRAR = t => ['Common', ...D.rar][t.q] || 'Mythic', GREAL = id => id >= 9e6 ? GVI[id].id : id, GVI = {};
const GSAY = ([k, v]) => [GSET.n[k] || k, /Percent$/.test(k) ? (v / 100).toFixed(1) + '%' : TH(v)];
// the pieces you wear as numbers the rest of the page can look up (names, stats, how they grow); on Verdantglade there is no off-hand yet
const GOF = s => { const B = GBAG(s), k = GKEY(s), n = k === 'sxs.gear' ? 4 : +k.slice(-1); return B.worn.map((i, j) => { if (j === 1 && GNO(s)) return 0; const v = 9e6 + n * 1e4 + i, t = B.items[i]; if (GVI[v] !== t) { GVI[v] = t; D.names[v] = t.n; const [m, c, ...l] = [t.m, t.c, ...t.l].map(GSAY); D.dt.gear[v] = { main: m, sec: c, subs: l }; const cv = D.gr.gear[Object.keys(D.gr.gear)[0]][0][3]; D.gr.gear[v] = [t.m, t.c].map(([p, x]) => /Percent$/.test(p) ? [GSET.n[p] || p, x / 100, 1, cv] : [GSET.n[p] || p, x, 1, cv]); for (const q in KMEMO) if (q === 'g' + v) delete KMEMO[q]; } return v; }); };
// what a whole set of five gives: pieces with their slot levels, lines, set and level bonuses, gems
const GSUM = (v, base, no) => { const o = {}, n = {}, add = (k, x) => { const b = GSET.basep[k]; if (b) o[b] = (o[b] || 0) + base[b] * x / 1e4; else o[k] = (o[k] || 0) + x; }; v.worn.forEach((i, j) => { if (no && j === 1) return; const t = v.items[i], u = 1 + GSET.up[v.plus[j]]; add(t.m[0], Math.floor(t.m[1] * u)); add(t.c[0], Math.floor(t.c[1] * u)); t.l.forEach(x => add(...x)); if (t.set) n[t.set] = (n[t.set] || 0) + 1; }); for (const q in n) if (n[q] > 1) for (const k in GSET.sets[q][1]) add(k, GSET.sets[q][1][k]);
  GDATA.res.filter(([l]) => v.plus.filter(p => p >= l).length >= (l < 50 ? 4 : 5)).forEach(([, k, x]) => add(k, x)); v.gems.forEach((g, j) => { if (g && v.plus[j] >= 100) GDATA.gems[g.g].v[g.t - 1].forEach(x => add(...x)); }); return o; };
const GBASE = s => GKEY(s) === 'sxs.gear' ? GDATA.base : GDATA.bags.base;
// everything you have besides gear, for the Gear page: your stats here less what this bag gives (the Archmage on Aqualis: that page's own figures plus what you changed)
const GREST0 = (s, ST, B) => { const g = GSUM(B, GBASE(s), GNO(s)), o = {}; GDATA.stats.forEach(([k, n]) => { o[k] = Math.max(0, Math.round((ST[n] * (/Percent$/.test(k) ? 100 : 1) - (g[k] || 0)) * 100) / 100); }); return o; };
const GREST = (s, ST, B, t) => { const o = GREST0(s, ST, B); if (GKEY(s) !== 'sxs.gear') return o; const z = { ...s, sl: {}, sk: {}, my: {}, myb: {}, has: {}, mine: {}, main: -1, adds: null, gv: GEXB(s) }, a = GREST0(z, t.stats(z), GEXB(s)); GDATA.stats.forEach(([k]) => { o[k] = Math.max(0, GDATA.rest[k] + o[k] - a[k]); }); return o; };
const GGAIN = (s, F, B, rest) => GCORE.gain(s.isl, s.cls, rest, B, F.g);
// kept for the Gear page (me.js: rest, fresh), every class and fight of the island you look at: a few milliseconds
let GT_ = 0; const GTELL = t => { if (!window.ME || !ME.rest) return; clearTimeout(GT_); GT_ = setTimeout(() => { const s0 = t.state, m = ME.mark(), R0 = ME.J('sxs.rest', {}), at = ME.view().isl, v = R0.m === m ? { ...R0.v } : {}; if (Object.keys(v).some(k => k.startsWith(at + '|'))) return; if (OTHER(s0) && !MORE.ok) return MORE.load(() => GTELL(t)); const ask = OTHER(s0) && typeof PART === 'function' && (PART.some('relic.one', Object.keys(OWNR(s0)).filter(x => +x)) || PART.some('me.fight', [0, 1, 3].map(f => f + '.' + at)) || PART.some('me.event', [0, 1, 2, 3, 4].map(f => f + '.' + at))); if (ask) return ask.then(() => GTELL(t), () => 0);
  for (const isl of [at]) for (const cls of isl ? [0, 1, 2, 3] : [0, 2]) for (const [f, ev] of [[0, 0], [1, 0], [3, 0], ...[0, 1, 2, 3, 4, 5].map(e => [2, e])]) { if (!isl && f === 3) continue; const s = { ...s0, isl, cls, f, ev, gv: null, main: -1 }; v[isl + '|' + cls + '|' + FIGHT(s, t.evs(s)).g] = Object.values(GREST(s, t.stats(s), GBAG(s), t)); }
  ME.put('sxs.rest', { m, v }); ME.tell('rest'); }, 250); };
// ---- relics and pets: which are yours, how many stars, and which are best with those
const FIGHT = (s, E) => { const e = s.f === 2 ? E[s.ev] : null, b = e ? e[4] : -1; return { f: s.f, isl: s.isl, ri: b < 0 ? s.isl : b, rf: s.f === 0 ? 0 : s.f === 1 ? 1 : s.f === 3 ? 7 : 2 + e[3], pe: e ? e[3] : 0, c: s.cls, ev: e ? e[5] : '', g: s.f === 0 ? 'boss' : s.f === 1 ? 'packs' : s.f === 3 ? 'arena' : b >= 0 ? 'cru' + b : ['starfrost', 'cru0', 'conquest', 'tyrant', 'invasion'][e[3]] }; };
const XR0 = Object.keys(D.xr).map(Number), OWN_ = [...D.own], owns = (s, k, l) => { const o = {}, h = s.has || {}; l.forEach(x => { if (h[k + x] !== 0) o[x] = 1; }); for (const q in h) if (q[0] === k && h[q] && D.names[q.slice(1)]) o[q.slice(1)] = 1; return o; }, OWNR = s => owns(s, 'r', XR0), OWNP = s => owns(s, 'p', OWN_);
const OTHER = s => Object.keys(s.has || {}).length > 0 || Object.keys(s.sk || {}).some(k => k[0] === 'r' || k[0] === 's'), RELEM = x => x in REL_E ? REL_E[x] : MORE.R[x] ? MORE.R[x].e : -1, RREG = x => MORE.ok ? (r => r === 99 ? 0 : r)(MORE.R[x].r) : 0, RST = m => m === 6 ? ['qr6'] : Array(m).fill('qry');
const NONE = (() => { D.names[0] = 'Empty slot'; D.xr[0] = [1, 0]; D.gives[0] = ['', '', 0]; D.gr.rel[0] = []; D.dt.rel[0] = { now: [], up: [] }; D.pp[0] = { sk: '', tx: '', c: 0, s: 0, lv: 1, t: '', n: '' }; D.gr.pet[0] = ['z', 'z']; D.gr.lv.z = Array(250).fill([0, 0, 0, 0]); D.gr.pg.z = Array(11).fill(Array(14).fill(0)); D.gr.sk[14400] = []; D.dt.pet[0] = { now: [], sk: { now: [], up: [] } }; })();
const MORE = { ok: false, js: @MOREJS, wait: [], R: {}, load(f) { if (this.ok || !this.js.length) return; if (!this.wait.includes(f)) this.wait.push(f); if (this.go) return; this.go = 1; let n = this.js.length; this.js.forEach(u => { const e = document.createElement('script'); e.src = u; e.onload = () => { if (!--n) { this.fill(); this.ok = true; this.wait.splice(0).forEach(q => q()); } }; document.head.appendChild(e); }); },
  fill() { const M = window.ME_MORE, G = D.gr, P0 = G.P.length, known = new Set([...D.mains, ...D.more].map(x => x[0])), num = (v, p) => p ? '+' + v + '%' : '+' + v; G.P.push(...M.P);
    window.RELIC_DATA.relics.forEach(x => { this.R[x.id] = x; if (x.id in G.rel) return; const g = G.rel[x.id] = M.rel[x.id].filter(r => known.has(r[0]) || /Affinity|Aegis/.test(r[0])).map(r => [r[0], r[1], r[2] + P0, r[3] + P0]); D.names[x.id] = x.n; D.gives[x.id] = [x.a, x.b, x.q]; D.xr[x.id] = [6, 0]; D.dt.rel[x.id] = { now: g.map(r => [r[0], num(G.P[r[2]][5] * G.P[r[3]][0], r[1])]), up: [] }; RPICS.push(x); });
    this.pi = {}; M.pets.forEach((p, i) => { const id = p[0]; this.pi[id] = { i, q: p[2], t: p[3], c0: p[4], late: p[7] }; if (!p[8]) return; D.names[id] = p[1]; D.pp[id] = { n: p[1], sk: p[5], tx: p[6], c: p[4], s: 0, lv: 60, t: M.types[p[3]] }; G.pet[id] = M.gpet[id]; G.lv[p[2]] ??= M.lv[p[2]]; const y = M.gpet[id][1]; G.pg[y] ??= M.pg[y]; G.sk[16000 + id - 1600] = M.sk[16000 + id - 1600].map(h => [h[0], h[1], h[2], h[3] + P0, h[4], h[5] + P0, h[6] + P0]); const K = KFOR('p', id, 0); D.dt.pet[id] = { now: [...K.stats.map((n, t) => [n, '+' + K.f(60, 1, t)]), ...K.more(1).map(e => [e.n, e.v])], sk: { now: [], up: [] } }; });
    const c = document.createElement('style'); c.textContent = RPICS.map(x => `.im.x${x.id}{${cellAt(@SHEET, x.s).replace(/;|$/g, '!important;')}}`).join(''); document.head.appendChild(c); } };
const RPICS = [];
// a relic's worth in a fight, as on the Relics page: hundredths of a percent, added up
const RVAL = (x, F, k) => { const R = window.RELIC_DATA, s = R.vals[x] && R.vals[x][F.ri], n = F.ri ? (F.rf * 4 + F.c) * 7 + k : (F.rf * 2 + (F.c > 1 ? 1 : 0)) * 7 + k; return s ? R.abc.indexOf(s[n * 2]) * R.abc.length + R.abc.indexOf(s[n * 2 + 1]) - 400 : 0; };
const BESTR = (s, F) => { const own = Object.keys(OWNR(s)).map(Number), v = {}; own.forEach(x => { v[x] = RVAL(x, F, SMK(s, 'r', x)); }); return [0, 1, 2, 3, 4].flatMap(e => { const l = own.filter(x => RELEM(x) === e && RREG(x) <= F.ri).sort((a, b) => v[b] - v[a] || (REL_N[a] ?? 99) - (REL_N[b] ?? 99)).slice(0, 4).sort((a, b) => D.gives[b][2] - D.gives[a][2] || SMK(s, 'r', b) - SMK(s, 'r', a) || b - a); while (l.length < 4) l.push(0); return l; }); };
const PVAL = (s, F, x) => { const M = window.ME_MORE, p = MORE.pi[x], r = (F.f === 2 ? M.evr[F.pe] : M.res[F.f] || M.res[0])[F.isl][F.c][p.i]; return r[GROW.rk(SMK(s, 's', x))[0]] || r[p.c0]; };
// how strong a line-up is, as a logarithm: the main by its skill, the others and the rest of your collection by their stats, more for a higher class of pet
const PTEAM = (s, F, L) => { const M = window.ME_MORE, W = M.swap[F.isl][F.f === 1 ? 1 : F.f === 3 ? 2 : 0][F.c], ln = v => Math.log(1 + v[0] / 100) + (F.f === 2 ? 0 : .71 * Math.log(1 + v[1] / 100)); let t = 0; Object.keys(OWNP(s)).map(Number).forEach(x => { const at = L.indexOf(x), w = W[MORE.pi[x].q]; if (at) t += ln(w[at > 0 ? 1 : 2]); else { const v = PVAL(s, F, x); t += F.f === 2 ? ln(v) : Math.log(1 + v[2] / 100); } }); return t; };
const BESTP = (s, F) => { const ids = Object.keys(OWNP(s)).map(Number), sc = x => { const v = PVAL(s, F, x); return F.f === 2 ? v[0] : v[2]; }, P = MORE.pi; if (!ids.length) return [0, 0, 0, 0]; const first = ids.slice().sort((a, b) => sc(b) - sc(a))[0], got = new Set([P[first].t]), rest = []; let left = ids.filter(x => x !== first).sort((a, b) => P[b].q - P[a].q || sc(b) - sc(a)); left.forEach(x => { if (!got.has(P[x].t)) { got.add(P[x].t); rest.push(x); } }); left.forEach(x => { if (!rest.includes(x)) rest.push(x); }); const o = [first, ...rest.slice(0, 3)]; while (o.length < 4) o.push(0); return o; };
"""


def swap(s, th=''):
    F = PF.more(PF.data()); side = 'D' if th else 'L'; site = not core.MODE['canvas'] or core.MODE.get('site')
    gset = dict(up=F['up'], basep=F['basep'], sets=F['sets'], n={**dict(F['stats']), 'BaseAttackPercent': 'ATK', 'BaseMaxHpPercent': 'HP', 'BaseDefencePercent': 'DEF', 'BaseSpeedPercent': 'SPD', 'CureAddPercent': 'Healing Boost', 'EffectRate': 'Effect Hit Rate', 'EffectDodge': 'Effect RES', 'KongFuMaster': 'Physical Mastery', 'CritAvoidPercent': 'Crit RES'})
    gd = {k: F[k] for k in ('stats', 'basep', 'base', 'mb', 'rest', 'inc', 'minlv', 'res', 'up', 'gems', 'gem0', 'sets', 'sw', 'spr', 'plus', 'bag0')}; gd['bags'] = {k: v for k, v in F['bags'].items() if k != 'pool'}
    pages = dict(g=f'Gear_Forge_{side}.dc.html', r=f'Relics_Page_{side}.dc.html', p=f'Pets_Case_{side}.dc.html', t=f'Spell_Book_{side}.dc.html', c=f'Spell_Book_{side}.dc.html')
    dump = lambda x: json.dumps(x, ensure_ascii=False, separators=(',', ':'))
    more = [url('me_more.js'), url('relic_data.js')] if site else []
    head = strips.JS + HEAD.replace('@GSET', dump(gset)).replace('@FULLP', dump(pages)).replace('@GDATA', dump(gd)).replace('@REL_N', dump({r: i for e in PS.ELEM for i, r in enumerate(PS.BYEL[e])})).replace('@REL_E', dump({r: i for i, e in enumerate(PS.ELEM) for r in PS.BYEL[e]})).replace('@MOREJS', dump(more)).replace('@SHEET', relic_strips() if site else '0').replace('@CORE', open(os.path.join(HERE, 'gear_core.js'), encoding='utf-8').read())
    s = once(s, 'class Component extends DCLogic {', head.lstrip('\n') + 'class Component extends DCLogic {')
    # gear, relics and pets can be yours, everywhere the page reads what you wear
    s = once(s, '  pick(s) { return { pets:', LOGIC.lstrip('\n') + '  pickEx(s) { return { pets:')
    s = once(s, 'const N0 = this.pick(this.state);', 'const N0 = this.pickEx({ isl: 1, cls: 0, f: 0, ev: 0, mine: {}, no: [], bst: {} });')
    # what you own counts a fifth when it stays home; the bag counts instead of the example's gear
    s = once(s, 'D.own.forEach(p => {', 'Object.keys(OWNP(s)).map(Number).forEach(p => {')
    s = once(s, 'N.rels.forEach(r => D.dt.rel[r].now.forEach(x => add(x[0], x[1], 1 / 6))); return o; };',
             "N.rels.forEach(r => D.dt.rel[r].now.forEach(x => add(x[0], x[1], 1 / 6)));\n  const RO = OWNR(s); Object.keys(s.has || {}).forEach(q => { const x = +q.slice(1); if (q[0] === 'r' && D.dt.rel[x] && !!RO[x] !== XR0.includes(x)) D.dt.rel[x].now.forEach(y => add(y[0], (RO[x] ? '' : '-') + String(y[1]).replace(/[+,]/g, ''), 5 / 6)); });\n"
             "  { const a = GSUM(GEXB(s), GBASE(s), GNO(s)), b = GSUM(GBAG(s), GBASE(s), GNO(s)); new Set([...Object.keys(a), ...Object.keys(b)]).forEach(k => { const d = (b[k] || 0) - (a[k] || 0); if (d && GSET.n[k]) add(GSET.n[k], /Percent$/.test(k) ? (d / 100).toFixed(4) + '%' : String(d), 1); }); } return o; };")
    s = once(s, 'W = D.gear[K].map(', 'W = GOF(s).map(')
    s = once(s, 'p: N.pets, g: D.gear[K] }[k][j]', 'p: N.pets, g: GOF(s) }[k][j]')
    s = once(s, "img: 'im x' + id,", "img: k === 'g' ? 'im y' + GREAL(id) : 'im x' + id,")
    s = once(s, "(j ? q.slot : 'Weapon') + ', Mythic'", "(j ? q.slot : 'Weapon') + ', ' + GRAR(GVI[id])")
    # a click on a piece of gear opens its panel here, also when it is your own
    s = once(s, "if (!w.box) { w.box = on('g' + j, ''); w.go = pick('g' + j); } else w.go = () => {};", "if (w.box !== 'no') { w.box = on('g' + j, w.box); w.go = pick('g' + j); } else w.go = () => {};")
    # the panel: the same one the Techniques have
    s = once(s, "if (s.sh || (t !== 't' && t !== 'c')) return null;", "if (s.sh || !t) return null; if (t !== 't' && t !== 'c') return this.swap2(s, N, ST);")
    s = once(s, "fig ? [['sw', 'Skill'], ['lv', 'Level and stars']]", "fig ? [['sw', 'Swap'], ['lv', 'Level and stars']]")
    s = once(s, '<button class="swx" onClick="{{sw.shut}}">', '<a class="swp" href="{{swPage}}" title="{{swPageT}}">Full page</a><button class="swx" onClick="{{sw.shut}}">', 2)
    QX = lambda q: f'<span class="qx"><sc-for list="{{{{{q}.st}}}}" as="z"><i class="{{{{z}}}}"></i></sc-for><b>{{{{{q}.lt}}}}</b></span>'
    s = once(s, '<small>{{sw.meta}}</small></span>', '<small>{{sw.meta}}</small>' + QX('sw') + '</span>')
    s = once(s, '<span>{{q.n}}<em>{{q.tag}}</em></span></button>', '<span><q class="{{q.dc}}">{{q.d}}<small>{{q.pw}}</small></q>{{q.n}}<sc-if value="{{q.hm}}"><s class="{{q.mc}}">{{q.mark}}</s></sc-if>' + QX('q') + '<em>{{q.tag}}</em><span class="qc"><sc-for list="{{q.ch}}" as="z"><u class="{{z.c}}">{{z.t}}</u></sc-for></span></span></button>')
    s = once(s, '<h4 class="swf">Replace with</h4>', '<h4 class="swf">{{swH}}</h4>')
    # skills: their level and stars in words, and which of them the best set for this fight has
    s = once(s, "tag: off ? '' : x === inS ? 'In this slot' : at >= 0 ? 'In slot ' + (at + 1) : '',", "tag: off ? '' : x === inS ? 'In this slot' : at >= 0 ? 'In slot ' + (at + 1) : '', st: off ? [] : STARQ(...GROW.rk(SMK(s, t, x))), lt: off ? '' : D.rar[GROW.rk(SMK(s, t, x))[0]], hm: !off && at < 0 && this.raw(s)[m].includes(x), mark: 'Best',")
    s = once(s, "meta: c[4], text: c[1],", "meta: c[4], st: STARQ(...GROW.rk(SMK(s, t, id))), lt: D.rar[GROW.rk(SMK(s, t, id))[0]] + (fig ? ', Lv ' + SLV(s, t, j, id) : ''), text: c[1],")
    s = once(s, "|| []).map(([a, b]) => ({ a, b })), groups,", "|| []).map(([a, b]) => ({ a, b })), groups: (B => [...(B.length ? [{ n: 'Best for ' + ['bosses', 'packs', FIGHT(s, this.evs(s)).ev, 'the Arena'][s.f], L: B.map(q => ({ ...q, hm: false })) }] : []), ...groups.map(g => ({ ...g, L: g.L.filter(q => !q.hm) })).filter(g => g.L.length)])(groups.flatMap(g => g.L.filter(q => q.hm))),")
    s = once(s, 'const GKEY = s =>', "const STARQ = (q, n) => Array(n).fill('qs' + q);\nconst GKEY = s =>")
    s = once(s, 'return { gcs, sw: SWP,', "const SK_ = s.sel[0] || 'g', SID = { r: N.rels, p: N.pets, t: N.techs, c: N.charms }[SK_], HASH = @HASH ? { g: '#slot=' + s.sel.slice(1), r: '#relic=' + (SID || [])[+s.sel.slice(1)], p: '#pet=' + (SID || [])[+s.sel.slice(1)] }[SK_] || '' : ''; GTELL(this);\n    return { gcs, swPage: FULLP[SK_] + HASH, swPageT: { g: 'Open the Gear page', r: 'Open the Relics page', p: 'Open the Pets page' }[SK_] || 'Open My skills', swH: 'Replace with', hasR: !!(s.my || {})[this.myk(s, 'r')], hasP: !!(s.my || {})[this.myk(s, 'p')], bysR: this.byss(s, 'r', N, ST), bysP: this.byss(s, 'p', N, ST), sw: SWP && SWP.groups ? { st: [], lt: '', ...SWP, groups: SWP.groups.map(g => ({ ...g, L: g.L.map(q => ({ d: '', dc: 'nil', pw: '', hm: false, mark: '', mc: '', st: [], lt: '', ch: [], ...q })) })) } : SWP,".replace('@HASH', 'true' if site else 'false'))
    pic = ''.join(f'.y{i}{{background-image:url({G.art(i)})}}' for i in sorted({t['id'] for t in F['bag0']['items']} | {p['id'] for q in F['pool'] for p in q} | set(PF.bag_ids())))
    pic += ''.join(f'.x{p["id"]}{{background-image:url({P3.pic(p["n"])})}}' for p in P3.data()['pets'] if p['n'] not in PS.OWN) if site else ''
    pic += ''.join(f'.k{p["id"]}{{background-image:url({PS.trim("items/%d" % (p["id"] - 1600 + 16000))})}}' for p in P3.data()['pets'] if p['n'] not in PS.OWN and os.path.exists(os.path.join(HERE, '../../data/icons/items/%d.png' % (p['id'] - 1600 + 16000)))) if site else ''
    return CSS.replace('@ART', pic).replace('F1', F1).replace('F2', F2), s


def toggles(s):
    """Best or Yours beside the Pets and Relics headings, once you changed something. After p_life.doors, which makes the headings links."""
    for label, k in (('Your pets', 'P'), ('Your relics', 'R')):
        a = s.index(f'aria-label="{label}"'); b = s.index('</h3>', a)
        s = s[:b] + f'<sc-if value="{{{{has{k}}}}}"><span class="bys"><sc-for list="{{{{bys{k}}}}}" as="q"><button class="{{{{q.c}}}}" onClick="{{{{q.go}}}}">{{{{q.n}}}}</button></sc-for></span></sc-if>' + s[b:]
    return s
