// The growth card: one list for everything that grows. On top what you have, always open to change. Below a row per star, rarity, aptitude page or level, with the Power it brings under its name and what it changes for you beside every number.
// Tinted row = you. The level on the slider takes the place of the row nearest to it, so the list never jumps. The 'Compare at' slider only looks ahead, from your level to the top, with the ranks that open each stretch.
// s.ci = the rank that sets your highest level (the island you picked), s.at = that island's name. isl = [island, highest rank you can reach there].
// Needs: caps [rank, skill, gear, relic level], rar, star (gold, sixth), rstar (six rarities), nost (a star you do not have, the same for every rarity), rank (yours).
const GROW = (G => {
  const START = [1, 3, 6, 10, 16, 24], CNT = [2, 3, 4, 6, 8, 11], TH = n => Math.abs(n) >= 1e6 ? (n / 1e6).toFixed(2) + 'M' : Math.round(n).toString().replace(/\B(?=(\d{3})+$)/g, ',');
  const RANKS = { Norank: '', Blackiron: 'Apprentice', Bronze: 'Elite', Silver: 'Expert', Gold: 'Champion', Saint: 'Master', Legend: 'Paragon', Angel: 'Saint', Godtouched1_: 'Ethereal' }, rankN = r => { const m = /^(.*?)(\d)$/.exec(r); return m ? RANKS[m[1]] + ' ' + 'I'.repeat(+m[2]) : ''; };
  const stars = n => n === 1 ? '1 star' : n ? n + ' stars' : 'no stars', rk = r => { let q = 5; while (START[q] > r) q--; return [q, r - START[q]]; };
  const PAGE = [, '', 'Expert I', 'Expert I', 'Champion I', 'Champion I', 'Master I', 'Master I', 'Paragon I', 'Saint I', 'Ethereal I'];
  const CI0 = G.caps.findIndex(r => r[0] === G.rank), RI = r => G.caps.findIndex(c => c[0] === r), ISL = (G.isl || []).map(([n, r]) => [n, RI(r)]), onIsl = i => (ISL.find(x => x[1] >= i) || [''])[0];
  const short = v => v < 1e4 ? TH(v) : v < 1e6 ? (v / 1e3).toFixed(v < 99950 ? 1 : 0) + 'K' : (v / 1e6).toFixed(2) + 'M', pc1 = v => (Math.round(v * 10) / 10) + '%', gain = (d, f = TH) => { d = Math.round(d); return d ? { t: (d < 0 ? '−' : '+') + f(Math.abs(d)), c: d < 0 ? 'lo' : 'hi' } : { t: '', c: 'hi' }; };
  const steps = (from, a, to) => a.filter(v => v > from && v <= to), RKI = r => G.caps.findIndex(c => c[0] === r);
  const PGR = k => k > 1 ? G.caps.findIndex(r => rankN(r[0]) === PAGE[k]) : 0;
  // K: what it is and how it grows. s: yours (mx level, mk stars, rank or pages) and what you look at (d, pick, lk). put(f) gives a click handler that saves f(s).
  const card = (K, s, put) => {
    const CI = s.ci ?? CI0, NX = G.caps[CI + 1], relic = K.t === 'relic', pet = K.t === 'pet', npc = K.t === 'npc', rank = !!K.rank, lad = !!K.ladder, ST = K.stats, from = K.from || 0, tbl = ST.length > 0 || !!K.pw, four = pet || npc || (rank && ST.length > 1);
    const pc = t => !!(K.pct && K.pct(t)), val = K.f, fm = (v, t) => K.per && K.per(t) ? pc1(v) : four || v >= 1e5 ? short(v) : TH(v), pre = relic ? '+' : K.pre || '';
    const cap = lad && K.cap0 === undefined ? K.cap : G.caps[CI][K.cap0 ?? K.cap], x = s.d > s.mx ? s.d : s.mx, mine = ST.map((_, t) => val(s.mx, s.mk, t)), pwMe = K.pw ? K.pw(s.mx, s.mk) : 0;
    const clamp = v => Math.max(1, Math.min(Math.max(cap, s.mx), v || 1)), setX = v => put(() => ({ mx: clamp(v), d: 0, pick: null })), setK = k => put(() => ({ mk: k, pick: null, lk: 0 }));
    // what you have
    const step = (n, v, dec, inc, lo, hi, x) => ({ n, v, dec, inc, a: lo ? 'off' : '', b: hi ? 'off' : '', txt: !x, num: !!x, set: x, w: rank && n === 'Rarity' ? 'wd' : '' });
    const own = [step(npc ? 'Affinity' : 'Slot level', s.mx, setX(s.mx - 1), setX(s.mx + 1), s.mx <= 1, s.mx >= cap, e => { const v = parseInt(e.target.value.replace(/\D/g, ''), 10); if (v) setX(v)(); })], [q, n] = rank ? rk(s.mk) : [0, 0];
    if (rank) { const top = START[5] + CNT[5] - 1; own.push(step('Rarity', G.rar[q], setK(START[Math.max(from, q - 1)]), setK(START[Math.min(5, q + 1)]), q <= from, q === 5), step('Stars', n, setK(Math.max(START[from], s.mk - 1)), setK(Math.min(top, s.mk + 1)), s.mk <= START[from], s.mk >= top)); }
    const pmax = pet ? K.lines.filter(k => PGR(k) <= CI).length - 1 : 0; if (pet) own.push(step('Aptitude pages done', s.mk, setK(Math.max(0, s.mk - 1)), setK(Math.min(pmax, s.mk + 1)), !s.mk, s.mk >= pmax));
    const ss = relic ? [1, 2, 3, 4, 5, 6].map(k => ({ cls: 'gst' + (k <= s.mk ? '' : ' no'), im: G.star[k === 6 && s.mk === 6 ? 1 : 0], t: 'Set to ' + stars(k), go: setK(s.mk === k ? k - 1 : k) })) : [];
    // look ahead: from your level to the top, split by the rank that opens each stretch
    const ci = v => K.rkAt ? K.rkAt(v) : G.caps.findIndex(c => c[K.cap0 ?? K.cap] >= v), rkOf = v => rankN(G.caps[ci(v)][0]), main = v => rkOf(v).replace(/ I+$/, ''), aimAt = cap > s.mx ? cap : NX && !npc ? NX[K.cap0 ?? K.cap] : Math.min(K.max, s.mx + 10), sl = lad ? (s.d > s.mx ? s.d : aimAt) : x, span = Math.max(1, K.max - s.mx), pct = v => (v - s.mx) / span * 100, zones = [];
    for (let v = s.mx + 1; v <= K.max; v++) { const n = main(v), z = zones[zones.length - 1]; z && z.n === n ? z.b = v : zones.push({ n, a: v - 1, b: v }); }
    const to = v => put(() => ({ d: Math.max(s.mx, Math.min(K.max, v)) })), cmp = { v: pre + sl, tag: sl === s.mx ? 'Your level' : sl === cap ? (s.at ? 'Max on ' + s.at : 'Your max') : sl > cap ? (onIsl(ci(sl)) ? 'Opens on ' + onIsl(ci(sl)) : 'Needs ' + rkOf(sl)) : '', raw: sl, min: s.mx, max: K.max, set: e => to(+e.target.value)(), dec: to(sl - 1), inc: to(sl + 1), a: sl <= s.mx + (lad ? 1 : 0) ? 'off' : '', b: sl >= K.max ? 'off' : '', moved: !lad && sl > s.mx, still: lad || sl <= s.mx, mx: 'Max ' + pre + cap, back: to(s.mx), fill: `width:${pct(sl)}%`,
      own: `width:${pct(Math.max(cap, s.mx))}%`, zones: zones.map((z, j) => ({ n: (z.b - z.a) / span * 356 > z.n.length * 5.7 + 3 ? z.n : '', st: `left:${pct(z.a)}%;width:${pct(z.b) - pct(z.a)}%`, cls: j % 2 ? 'zo' : '', go: to(z.b), t: `Highest level ${z.n} opens` })) };
    const cell = (v, t, p, show) => { const d = v - mine[t], g = !show ? { t: '', c: 'hi' } : K.per && K.per(t) ? { t: Math.abs(d) < .05 ? '' : (d < 0 ? '−' : '+') + pc1(Math.abs(d)), c: d < 0 ? 'lo' : 'hi' } : gain(d, short); return { v: fm(v, t), p: p || '', g: g.t, c: g.c }; };
    const line = (r, a, k) => { const g = K.pw ? gain(K.pw(a, k) - pwMe, r.you ? short : TH) : { t: '', c: '' }; return { sub: '', st: [], dot: '', stars: [], hasStars: false, nb: false, open: false, more: [], ...r, nt: !r.nb, pick: !!r.go, flat: !r.go, cls: 'tr' + (r.you ? ' me' : r.on ? ' on' : r.via ? ' via' : '') + (r.far ? ' far' : ''), hp: !!K.pw || !!r.you, pw: !K.pw ? '' : g.t || (r.you && a === s.mx ? TH(pwMe) : 'Same'), pn: K.pw ? 'Power' : '', pc: g.t ? g.c : '' }; };
    let rows; const sel = lad ? sl : pet ? s.pick || Math.min(10, s.mk + 1) : 0, pick = v => put(() => ({ pick: v }));
    if (lad) { const g = steps(s.mx, K.grid, K.max), near = g.reduce((a, v) => Math.abs(v - sl) < Math.abs(a - sl) ? v : a, g[0]); rows = [s.mx, ...g.map(v => v === near && sl > s.mx ? sl : v)].map(v => line({ n: pre + v, sub: K.need(v, cap), you: v === s.mx, on: v === sl && sl > s.mx, via: v > s.mx && v < sl, far: v > cap, go: v > s.mx && v !== sl ? to(v) : null, v: ST.map((_, t) => cell(val(v, 0, t), t, '', v === sl || (v > s.mx && !npc))) }, v, 0)); }
    // You stand on top. Below, every rarity you passed on the way to the one you look at has all its stars.
    else if (rank) { const lk = s.lk || s.mk, [lq, ln] = rk(lk), row = (j, a, x, o) => line({ n: G.rar[j], dot: '--c:var(--r' + j + ')', hasStars: true, v: ST.map((_, t) => cell(val(x, START[j] + a, t), t, '', true)), stars: [...Array(CNT[j] - 1)].map((_, m) => ({ st: 'gst' + (m < a ? '' : ' nn'), im: m < a ? G.rstar[j] : G.nost, t: G.rar[j] + ', ' + stars(m + 1), go: o.you ? null : put(() => ({ lk: START[j] + (j === lq && a === m + 1 ? m : m + 1) })) })), nb: !o.you, look: put(() => ({ lk: START[j] })), ...o }, x, START[j] + a);
      rows = [row(q, n, s.mx, { you: true }), ...K.lines.map((_, j) => row(j, j < lq ? CNT[j] - 1 : j === lq ? ln : 0, x, { on: !!s.lk && j === lq })).slice(from)]; }
    else if (pet) { rows = K.lines.filter(k => k >= s.mk).map(k => { const you = k === s.mk, on = k === sel, more = you || on ? K.more(k) : [];
        return line({ via: k > s.mk && k < sel, n: k === 1 ? '1 page' : k ? k + ' pages' : 'No pages', sub: k > s.mk ? PAGE[k] : '', you, on, far: PGR(k) > CI, go: you ? null : pick(k), open: more.length > 0, mc: 'mo' + (you ? ' me' : ''), more, v: ST.map((_, t) => cell(val(x, k, t), t, '', on || (you && x !== s.mx))) }, x, k); }); }
    else rows = K.lines.map(k => line({ n: k ? '' : 'No stars', st: k === 6 ? [G.star[1]] : Array(k).fill(G.star[0]), you: k === s.mk, v: ST.map((_, t) => cell(val(x, k, t), t, pc(t) ? '(' + pc1(K.raw(k, t)) + ')' : '', true)) }, x, k));
    // a companion's extra percents come on top of the stats, so they get a line of their own
    let bon = []; if (npc) { const at = K.bonus, now = at(s.mx), put_ = (L, old) => L.map((e, j) => ({ n: e[0], v: '+' + pc1(e[1]), z: e[1], g: old && e[1] > old[j][1] ? '(+' + pc1(e[1] - old[j][1]) + ')' : '' })).filter(e => e.z);
      bon = [{ n: 'You have', l: put_(now) }, ...(sel ? [{ n: 'At ' + sel, l: put_(at(sel), now) }] : [])]; }
    const cols = rank ? '122px 104px ' + (ST.length ? `repeat(${ST.length},minmax(0,1fr))` : '') : four ? '104px repeat(4,minmax(0,1fr))' : relic && K.pct(0) ? '108px minmax(0,1.5fr) minmax(0,1fr)' : '108px repeat(2,minmax(0,1fr))';
    return { n: K.n, sub: K.sub, pic: K.pic || '', t: K.t, cols: `--cols:${cols}`, kind: 'gc lc' + (four ? ' four' : '') + (own.length + ss.length === 1 ? ' one' : ''), own, relic, ss, tbl, look: tbl && K.max > s.mx, cmp: [cmp], rowsN: relic ? 'Stars' : pet ? 'Done' : rank ? 'Rarity' : npc ? 'Affinity' : 'Level', rank,
      heads: ST.map(n => ({ n })), rows, hasBon: bon.length > 0, bon };
  };
  // the rank a level or a number of pages asks for
  const rankOf = (K, m) => Math.max(0, G.caps.findIndex(c => c[K.cap0 ?? K.cap] >= m.mx), K.t === 'pet' ? PGR(m.mk) : 0);
  return { card, rk, rankN, rankOf, ISL, START, CI: CI0, steps, RKI, pc1, TH, rar: G.rar };
})(GCFG);
