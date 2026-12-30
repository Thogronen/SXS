// Tier list. One island with every kind of fight, or one kind of fight across all islands. A row opens the card: the ratings per kind of fight are tabs, and under them is the whole setup for the open one.
const D = @DATA, ONE = @ONE, ISL = @ISL, CAP = @CAP, SK = @USED, QUAL = @QUAL, F = ['Overall', 'Map', 'Bosses', 'Events', 'Arena', '4v4'], SET = [0, 0, 1, 2, 4, 3];
const AT = Object.fromEntries(SK.map((x, j) => [x[0], j])), ROWS = Math.ceil((SK.length + 32) / 20), icon = x => `background-position:${AT[x] % 20 * 100 / 19}% ${Math.floor(AT[x] / 20) * 100 / (ROWS - 1)}%`;
const ID = Object.fromEntries(SK.map(x => [x[1], x[0]]));
const tier = v => v == null ? '' : v >= 90 ? 'S' : v >= 80 ? 'A' : v >= 70 ? 'B' : v >= 45 ? 'C' : 'F';
// EXAMPLE ratings until the engine runs: the same ones as the spell book, and made-up ones for Arena and 4v4
const EX = [[81, 72, 66], [58, 61, 55], [70, 66, 62], [64, 69, 60]], PVP = [[74, 83], [66, 71], [82, 64], [61, 78], [93, 88], [79, 95], [68, 92]];
const five = (d, k, i) => { const w = d.w[k], s = w.s[i]; return [...(s && s[0] != null ? s : EX[(k + 2) % 4]), ...PVP[(d.a * 3 + k * 2 + i) % 7]]; };
const rate = (d, k, i, f) => { if (!d.w[k].b[i]) return null; const s = five(d, k, i); return f ? s[f - 1] : Math.round(s.reduce((a, b) => a + b) / 5); };
// What the class is like, chosen by its stats (the same lines as on the old class page)
function about(L, d, i) {
  const r = (d.p[i] || d.p[0])[0], O = L.filter(q => q !== d).map(q => (q.p[i] || q.p[0])[0]), top = k => O.every(v => v[k] < r[k]), low = k => O.every(v => v[k] >= r[k]), second = k => O.filter(v => v[k] > r[k]).length === 1, me = 'The ' + d.k[i];
  if (top(0)) return me + ' hits harder than anyone' + (low(1) || low(2) ? ', but cannot take many hits.' : '.');
  if (top(3)) return me + ' is very fast' + (second(0) ? ' and hits hard' : '') + ', but cannot take many hits.';
  if (top(2)) return me + ' can take a real beating, but ' + (O.every(v => v[3] > r[3]) ? 'is slow and ' : '') + 'does not hit as hard.';
  if (top(1)) return me + ' has HP to spare and is the best healer, but it is not the hardest hitter.';
  return me + ' does a bit of everything and is the best healer.';
}
class Component extends DCLogic {
  constructor(p) { super(p); this.state = { v: 0, i: 2, a: 0, o: null }; }
  renderVals() {
    const s = this.state, V = {}, one = !s.v, i = s.i, L = one && !i ? ONE : D, set = o => () => this.setState(o); V.one = one; V.all = !one;
    V.tabs = ['Tier list', 'Across islands'].map((n, v) => ({ n, c: 'tb' + (s.v === v ? ' on' : ''), on: String(s.v === v), go: set({ v, o: null }) }));
    V.isl = ISL.map((n, k) => ({ n, im: 'im ki' + k, sel: i === k, lv: k ? `Level ${CAP[k - 1]}+` : 'From the start', c: 'ic' + (i === k ? ' on' : ''), go: set({ i: k, o: null }) }));
    V.fi = F.map((n, f) => ({ n, c: s.a === f ? 'on' : '', on: String(s.a === f), go: set({ a: f }) }));
    V.cols = (one ? F : ISL.slice(1)).map(n => ({ n, st: one ? '' : 'font-size:13px;letter-spacing:-.2px' })); const O = s.o, id = (d, k) => d.a + '-' + k;
    // tapping a rating shows the set of that fight on the statue; tapping the name takes the fight it is best at; tapping again puts it down
    const cell = (v, on, go) => ({ v: v == null ? '–' : String(v), t: tier(v), k: 'lt' + (tier(v) === 'F' ? 'C' : tier(v)), has: v != null, c: 'tlv' + (on ? ' on' : ''), go }), pick = (q, f, z = i) => e => { e.stopPropagation(); this.setState({ o: O && O.q === q && O.f === f && O.z === z ? null : { q, f, z } }); };
    const rows = L.map(d => { const R = d.w.map((w, k) => ({ w, k })).filter(q => !one || q.w.b[i]).map(({ w, k }) => { const q = id(d, k), top = z => [1, 2, 3, 4, 5].reduce((a, f) => rate(d, k, z, f) > rate(d, k, z, a) ? f : a, 1);
      const z0 = one ? i : ISL.findIndex((_, z) => z && w.b[z]), t0 = w.b[z0][0][0].map(z => z[1] || z[0]); return { ic: icon(w.g[z0].find(x => t0.includes(x)) || t0[0]), n: `${w.n} ${one ? d.k[i] : d.n}`, o: one ? rate(d, k, i, 0) : 0, c: 'tlr' + (O && O.q === q ? ' on' : ''), go: pick(q, one ? top(i) : s.a || top(1), one ? i : ISL.findIndex((_, z) => z && w.b[z])), v: one ? F.map((_, f) => cell(rate(d, k, i, f), O && O.q === q && O.f === f, pick(q, f || top(i)))) : ISL.slice(1).map((_, z) => cell(rate(d, k, z + 1, s.a), O && O.q === q && O.z === z + 1, w.b[z + 1] ? pick(q, s.a || top(z + 1), z + 1) : null)) }; }); return one ? R.sort((a, b) => b.o - a.o) : R; });
    const n = rows.reduce((a, r) => a + r.length, 0), h = Math.min(46, Math.floor((714 - 57 - 8 * L.length) / n)), pic = d => `background-position-x:${d.a * 100 / 3}%`;
    V.blocks = L.map((d, l) => ({ n: one ? d.k[i] : d.n, sub: one && i > 1 && rows[l].length > 2 ? d.n + ' line' : '', st: `--c:${d.c}`, pic: pic(d), rows: rows[l] }));
    V.pk = !!O; if (O) { const [a, k] = O.q.split('-').map(Number), d = L.find(q => q.a === a), w = d.w[k], B = w.b[O.z], ids = f => B[SET[f]].slice(0, 2).map(t => t.map(z => z[1] || z[0])), base = ids(1), sk = x => ({ n: SK[AT[x]][1], q: 'q qr' + QUAL[x], p: icon(x) });
      // the skills of a fight in the places of the Map setup, so a skill that stays never moves when you switch
      // an alternative is a whole set that differs in one skill, so only one is in use at a time; its small icon sits on the skill it can replace and trades places with it
      const alts = B[SET[O.f]][3] || [], [T, C] = ids(O.f).map((S, t) => { const fresh = S.filter(x => !base[t].includes(x)); return base[t].map(x => { const y = S.includes(x) ? x : fresh.shift() ?? x, j = alts.findIndex(q => q[0] === t && ids(O.f)[t][q[1]] === y), on = j >= 0 && O.alt === j, z = j < 0 ? 0 : alts[j][2]; return { ...sk(on ? z : y), id: on ? z : y, alt: j >= 0, r: j < 0 ? { n: '', q: '', p: '' } : sk(on ? y : z), sw: () => this.setState({ o: { ...O, alt: on ? null : j } }) }; }); }), why = (B[SET[O.f]][2] || '').trim(), text = about(L, d, O.z) + (why ? ' ' + why : '');
      V.d = { n: w.n, k: d.k[O.z], sub: ISL[O.z], pic: pic(d), st: `--c:${d.c}`, art: 'art a' + a, open: () => { const n = `${w.n} ${d.k[O.z]}`; try { localStorage.setItem('sxs.spell.open', JSON.stringify({ i: O.z, l: a, f: O.f, n, s: O.alt == null ? 0 : [...T, ...C].map(q => q.id) })); } catch { } }, x: () => this.setState({ o: null }), say: text.split('*').map((t, j) => ({ t, b: j % 2 === 1, p: j % 2 === 0, ic: j % 2 && ID[t] ? icon(ID[t]) : 'display:none' })), T, C,
        M: [1, 2, 3, 4, 5].map(f => { const v = rate(d, k, O.z, f); return { n: F[f], v: String(v), t: tier(v), k: 'tg lt' + tier(v), c: 'md' + (O.f === f ? ' on' : ''), on: String(O.f === f), go: () => this.setState({ o: { ...O, f, alt: null } }) }; }) }; }
    V.g = `--h:${h}px;--g:` + (one ? 'minmax(0,1fr) repeat(6,78px)' : 'minmax(0,1fr) repeat(7,73px)'); return V;
  }
}
