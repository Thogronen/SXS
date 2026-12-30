// What a set of five gives and what it is worth: one core for the Gear page and the profile (quick_swap.py), so both always name the same best piece.
// D = p_forge.data() or the part of it the profile needs. useBag(isl, cls) picks whose gear it is, loadBag(v) puts that bag in.
const IT = [], KS = D.stats.map(s => s[0]), ALL = [0, 1, 2, 3, 4], fixG = t => t.q > 3;
let CAP = 100, WR = null, BKEY = '';
const OWN0 = { base: D.base, mb: D.mb, rest: D.rest, inc: D.inc, pool: D.pool }, curveOf = (t, w) => Math.round(D.cv[w === 'm' ? t.mc : t.cc][t[w][0]][t.lv - D.minlv] * (w === 'c' ? t.mu2 : t.mu));
// every stat of a set of five: everything else you have + main and second stat x slot level + lines + base percents (lines, sets, resonance)
const add = (o, k, v) => { const b = D.basep[k]; b ? o[b] += D.base[b] * v / 1e4 : k in o && (o[k] += v); };
const mk = t => { const o = Object.fromEntries(KS.map(k => [k, 0])); for (const [k, v] of t.l) add(o, k, v); return o; }, part = [];
const reson = pl => D.res.filter(([l]) => pl.filter(p => p >= l).length >= (l < 50 ? 4 : 5));
const GEM = D.gem0.map(x => x && { ...x }); let CL = 0; const gv = x => D.gems[x.g].v[x.t - 1];
function stats(five, pl, more = []) {
  const o = { ...D.rest }, n = {}; five.forEach((i, s) => { const t = IT[i], u = 1 + D.up[pl[s]]; o[t.m[0]] += Math.floor(t.m[1] * u); o[t.c[0]] += Math.floor(t.c[1] * u); for (const k of KS) o[k] += part[i][k]; if (t.set) n[t.set] = (n[t.set] || 0) + 1; });
  for (const s in n) if (n[s] > 1) for (const k in D.sets[s][1]) add(o, k, D.sets[s][1][k]); for (const [, k, v] of reson(pl)) add(o, k, v); GEM.forEach((x, s) => { if (x && pl[s] >= 100) for (const [k, v] of gv(x)) add(o, k, v); }); for (const [k, v] of more) add(o, k, v); o.n = n; return o;
}
// how much stronger o is than r, about in percent; goals first: what is missing weighs more than anything else
// Arena is a fight against someone who hits back: what you deal and what you take by the game's damage formula against your own double (half his hits elemental, half physical),
// turns by speed, and the Power gap, which PvP always applies (about 2.6% per 1% Power near an even match; flat stats are 58% of Power). Heals and shields are not counted
const DU = (o, r) => { const L = Math.log, B = D.mb, c = 1e4, hit = (a, d) => L(a.Attack * a.Attack / (a.Attack + d.Defence)) + L(1 + a.DmgAddPercent / c) - L(1 + d.DmgReducePercent / c) + L((b => b / 1.5 + (1 - b) * (1 + Math.min(1, .05 + a.CritRatePercent / c) * (Math.max(1.3, 1 + a.CritPowerPercent / c) - 1)))(Math.max(0, Math.min(1, (d.BlockPercent - a.BlockAvoidPercent) / c))));
  return 100 * (hit(o, r) + L(1 + o.ElementMaster / B) - hit(r, o) + .5 * L(1 + o.ElementResistance / B) + .5 * L(1 + o.KongFuResistance / B) + L(o.MaxHp) + .5 * L(o.Speed) + 2.6 * L(1 + .58 * (rate(o) - rate(r)) / rate(r))); };
let RB = 0; const rbase = () => RB = D.base.Attack * 2.5 + D.base.Defence * 2.5 + D.base.MaxHp * .5 + D.base.Speed * 3.125, rate = o => 2.5 * (o.Attack + o.Defence + o.ElementMaster + o.ElementResistance + o.KongFuResistance) + .5 * o.MaxHp + 3.125 * o.Speed + RB * (.625 * (o.CritRatePercent + o.BlockPercent + o.BlockAvoidPercent) + .416 * o.CritPowerPercent + 1.25 * (o.DmgAddPercent + o.DmgReducePercent)) / 1e4;
// four pieces of a set do more than their stats: measured in fights (Arena not measured)
const f4 = (o, f) => { let t = 0; const w = D.sw[CL][f]; if (w && o.n) for (const s in o.n) if (o.n[s] > 3) t += Math.min(30, Math.max(0, w[1][s - 1] - w[0][s - 1])); return t; };
// what a stat sheet is worth in a fight: a rule fitted on thousands of fights (spread_fit.py); more never hurts, some stats flatten out
const SPR = D.spr[CL], F7 = SPR.cols.slice(0, 7), P6 = SPR.cols.slice(7), rf = Object.fromEntries(SPR.cols.map((k, i) => [k, SPR.ref[i]])), crt = o => Math.log(1 + Math.min(1, .05 + o.CritRatePercent / 1e4) * o.CritPowerPercent / 1e4);
// every other class and island: how much a fight improves with more of each stat, from the fight engine (stat_worth.json), kind of fight by kind of fight
const WK = f => f === 'arena' ? 'arena' : f === 'packs' || f === 'invasion' ? 'packs' : 'boss', VW = (o, f) => { const w = WR[WK(f)], L = Math.log; let t = 0; KS.forEach((k, i) => { const g = L(1 + w[i] / 100); t += i < 4 ? g / L(1.1) * L(Math.max(1, o[k])) : g * o[k] / (i < 7 ? D.mb * .05 : 500); }); return 100 * t; };
const V = (o, f) => { if (WR) return VW(o, f); const w = SPR.fights[f].w; let t = w[13] * (crt(o) - crt(rf)); F7.forEach((k, i) => { const x = i < 4 ? Math.log(o[k] / rf[k]) : Math.log((1 + o[k] / D.mb) / (1 + rf[k] / D.mb)); t += w[i] * x + w[14 + i] * Math.min(x, SPR.mid[i]); }); P6.forEach((k, i) => t += w[7 + i] * (o[k] - rf[k]) / 1e4); return 100 * t; };
let du0 = [null, 0]; const power = (o, r, f) => { if (f === 'arena' && !WR) { if (du0[0] !== r) du0 = [r, DU(r, r)]; return DU(o, r) - du0[1]; } return f4(o, f) - f4(r, f) + V(o, f) - V(r, f); };
const score = (o, r, s, hard = 1e4) => { let t = power(o, r, s.fight); for (const k in s.goal) if (s.goal[k]) t -= hard * Math.max(0, 1 - o[k] / s.goal[k]); return t; };
const BY = ALL.map(() => []); rbase();
function best(s, plus = D.plus) { const r = stats(s.worn, plus); let b = -1e9, w = s.worn; const go = (i, five) => { if (i === 5) { const v = score(stats(five, plus), r, s); if (v > b + 1e-9) { b = v; w = five.slice(); } return; } for (const j of BY[i]) { five[i] = j; go(i + 1, five); } }; go(0, []); return w; }
function useBag(isl, cls, rest) { const key = GEAR.bag(isl, cls), own = key === 'sxs.gear', c = own ? 0 : +key.slice(-1), B = D.bags; BKEY = key; CL = c; CAP = own ? 100 : B.cap; WR = own ? null : Object.fromEntries(['boss', 'packs', 'arena'].map(f => [f, B.worth[isl + '|' + c + '|' + f]]));
  Object.assign(D, own ? { ...OWN0, rest: rest || OWN0.rest } : { base: B.base, mb: B.mb, rest: rest || B.rest, inc: B.inc, pool: B.pool && B.pool[c] }); rbase(); du0 = [null, 0]; return { key, own, c, v: GEAR.get(key) || (own ? D.bag0 : B.bags[c]) }; }
function loadBag(v) { IT.length = part.length = 0; v.items.forEach(t => { IT.push({ ...t, m: [...t.m], c: [...t.c], l: t.l.map(x => [...x]) }); const n = IT[IT.length - 1]; if (fixG(n) && n.lv !== CAP && D.cv) { n.lv = CAP; for (const w of ['m', 'c']) n[w][1] = curveOf(n, w); } part.push(mk(n)); }); ALL.forEach(s => { BY[s] = IT.map((t, i) => i).filter(i => IT[i].s === s); GEM[s] = v.gems[s] && { ...v.gems[s] }; D.plus[s] = v.plus[s]; }); }
