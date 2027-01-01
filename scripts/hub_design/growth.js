// One card per thing you can upgrade. x = level (or base ATK), k = the line (stars, rarity or aptitude pages). Hover or drag the graph, tap a line below it.
const START = [1, 3, 6, 10, 16, 24], RC = NIGHT ? ['#6f9ee6', '#b184e8', '#ec9445', '#e3c04b', '#e8695c', '#6fd1b4'] : ['#2f66b8', '#7a48b8', '#b85c0c', '#8f7000', '#b93226', '#14795c'];
const TH = n => Math.abs(n) >= 1e6 ? (n / 1e6).toFixed(2) + 'M' : Math.round(n).toString().replace(/\B(?=(\d{3})+$)/g, ','), SH = n => n >= 1e6 ? (n / 1e6).toFixed(n < 1e7 ? 1 : 0) + 'M' : n >= 1e4 ? Math.round(n / 1e3) + 'K' : n >= 1e3 ? (n / 1e3).toFixed(1) + 'K' : Math.round(n) + '';
const mix = (a, b, t) => '#' + [1, 3, 5].map(i => Math.round(parseInt(a.slice(i, i + 2), 16) * (1 - t) + parseInt(b.slice(i, i + 2), 16) * t).toString(16).padStart(2, '0')).join('');
const SC = [...Array(6)].map((_, i) => NIGHT ? mix('#7d7c70', '#f0bd4a', i / 5) : mix('#9a968a', '#a87100', i / 5)).concat(NIGHT ? '#a99cff' : '#5a48c8');
const RANKS = { Norank: '', Blackiron: 'Apprentice', Bronze: 'Elite', Silver: 'Expert', Gold: 'Champion', Saint: 'Master', Legend: 'Paragon', Angel: 'Saint', Godtouched1_: 'Ethereal' };
const rankN = r => { const m = /^(.*?)(\d)$/.exec(r); return m ? RANKS[m[1]] + ' ' + 'I'.repeat(+m[2]) : ''; };
const STATN = { Attack: 'ATK', BaseAttackPercent: 'ATK', WindDamageAdd: 'Wind Affinity', DarkDamageAdd: 'Dark Affinity', Defence: 'DEF', MaxHp: 'HP' };
const stars = n => n === 1 ? '1 star' : n ? n + ' stars' : 'no stars', rk = r => { let q = 5; while (START[q] > r) q--; return [q, r - START[q]]; }, rkN = r => { const [q, n] = rk(r); return G.rar[q] + (n ? ', ' + stars(n) : ''); };
// what every kind needs: tabs (what you look at), lines, top level, where you are, value(x, k, tab)
const relic = (id, el) => { const R = G.relic[id], P = Object.keys(R), at = G.relicAt[id]; return { n: G.names[id], sub: el + ' relic', tabs: P.map(p => STATN[p]), x: at[0], k: at[1], max: 25, lines: [0, 1, 2, 3, 4, 5, 6], col: k => SC[k], near: [4, 4], sign: '+', kn: stars, xs: x => '+' + x, xn: 'Level', cap: 3,
  pct: t => /Percent$/.test(P[t]), f: (x, k, t) => R[P[t]].v[/Percent$/.test(P[t]) ? 0 : x - 1] * R[P[t]].star[k] / (/Percent$/.test(P[t]) ? 1e4 : 1) * (/Percent$/.test(P[t]) ? x : 1), raw: (k, t) => R[P[t]].v[0] * R[P[t]].star[k] / 100 }; };
const KIND = {
  r1: relic('61713', 'Wind'), r2: relic('62113', 'Dark'),
  tech: { n: G.tech.n, sub: 'Technique, damage per hit', tabs: ['damage per hit'], x: G.tech.at[2], k: START[G.tech.at[0]] + G.tech.at[1], max: 250, rank: true, lines: START, col: k => RC[rk(k)[0]], near: [10, 30], sign: '', kn: rkN, xs: x => 'Level ' + x, xn: 'Level', cap: 1, f: (x, k) => G.tech.r[k - 1][0] * G.tech.atk + G.tech.r[k - 1][1] * G.tech.fx[x - 1], note: 'With your ATK of ' + TH(G.tech.atk) + '. More ATK lifts every line.' },
  charm: { n: G.charm.n, sub: 'Charm, ' + STATN[G.charm.p], tabs: [STATN[G.charm.p]], x: G.charm.at[2], k: START[G.charm.at[0]] + G.charm.at[1], max: 250, rank: true, lines: START, col: k => RC[rk(k)[0]], near: [10, 30], sign: '+', kn: rkN, xs: x => 'Level ' + x, xn: 'Level', cap: 1, f: (x, k) => G.charm.v[x - 1] * G.charm.r[k - 1] },
  gear: { n: G.gear.n, sub: 'Weapon, ' + STATN[G.gear.p], tabs: [STATN[G.gear.p]], x: G.gear.at[1], k: G.gear.at[0], max: 250, lines: [0, 1, 2, 3, 4, 5], col: k => [NIGHT ? '#a7aaa2' : '#74746d', '#4f8fe0', '#a070dc', '#e08a3a', '#d4ae35', '#e0604f'][k], near: [18, 32], sign: '', kn: k => ['Common', 'Rare', 'Epic', 'Legendary', 'Mythic', 'Divine'][k], xs: x => '+' + x, xn: 'Upgrade', cap: 2, f: (x, k) => Math.floor(G.gear.base * G.gear.up[x - 1] * G.gear.q[k]) },
  pet: { n: G.pet.n, sub: 'Pet, your main', tabs: ['HP', 'ATK', 'DEF', 'SPD'], tab: 1, x: G.pet.at[0], k: G.pet.at[1], max: 250, lines: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10], col: k => mix(NIGHT ? '#73796e' : '#8f958b', NIGHT ? '#8fe0a0' : '#1d7a3a', k / 10), near: [20, 40], sign: '+', kn: k => k ? k + (k > 1 ? ' aptitude pages done' : ' aptitude page done') : 'no aptitude yet', xs: x => 'Level ' + x, xn: 'Level', cap: 1, f: (x, k, t) => (G.pet.lv[x - 1][t] + G.pet.pages[k][t]) * (1 + G.pet.pages[k][4 + t]) },
};
const EXN = { DmgAddPercent: 'DMG Boost', DmgReducePercent: 'DMG RES', CritRatePercent: 'Crit Rate', CritAvoidPercent: 'Crit RES', BlockPercent: 'Block Rate', BlockAvoidPercent: 'Accuracy' }, YOU = 9600, MYRANK = 'Bronze3';
// the rank that opens each aptitude page (TbPetAbilityInfo, facts PT050)
const PAGE = [, '', 'Expert I', 'Expert I', 'Champion I', 'Champion I', 'Master I', 'Master I', 'Paragon I', 'Saint I', 'Ethereal I'];
class Component extends DCLogic {
  constructor(p) { super(p); this.state = { c: KEYS.map(k => { const K = KIND[k]; return { t: K.tab || 0, x: K.x, k: K.k, b: YOU, full: false }; }) }; }
  set(i, o) { this.setState(s => ({ c: s.c.map((c, j) => j === i ? { ...c, ...o } : c) })); }
  card(i) {
    const K = KIND[KEYS[i]], s = this.state.c[i], set = o => this.set(i, o), pc = K.pct && K.pct(s.t), v = (x, k) => K.f(x, k, s.t);
    const x = pc ? s.b : s.x, me = pc ? YOU : K.x, max = pc ? 6e4 : K.max, w = pc ? s.full ? [0, 6e4] : [0, 2e4] : s.full ? [1, K.max] : [Math.max(1, K.x - K.near[0]), Math.min(K.max, K.x + K.near[1])];
    // the graph
    const W = 392, H = 212, L = 44, R = W - 54, T = 8, B = H - 26, lines = K.lines.includes(s.k) ? K.lines : [...K.lines, s.k], hi = Math.max(...lines.map(k => v(w[1], k))), X = a => L + (a - w[0]) / (w[1] - w[0]) * (R - L), Y = a => B - a / hi * (B - T), xs = pc ? [w[0], w[1]] : [...Array(w[1] - w[0] + 1)].map((_, j) => w[0] + j);
    const path = k => xs.map((a, j) => (j ? 'L' : 'M') + X(a).toFixed(1) + ' ' + Y(v(a, k)).toFixed(1)).join(''), raw = hi / 3, p10 = 10 ** Math.floor(Math.log10(raw)), step = [1, 2, 2.5, 5, 10].map(q => q * p10).filter(q => q <= raw).pop(), gr = []; for (let g = step; g <= hi; g += step) gr.push(g);
    const span = w[1] - w[0], xst = pc ? (s.full ? 2e4 : 5e3) : span > 100 ? 50 : span > 30 ? 10 : span > 12 ? 5 : 1, tk = []; for (let a = Math.ceil(w[0] / xst) * xst; a <= w[1]; a += xst) tk.push(a);
    const ci = G.caps.findIndex(r => r[0] === MYRANK) + 1, cx = pc || s.full ? 0 : G.caps[ci - 1][K.cap] + .5, showCap = cx && cx > w[0] && cx < w[1];
    const ends = [s.k, ...(K.lines.length > 8 ? [10, 0, 5] : K.lines.length === 7 ? [6, 0, 5, 3] : [5, 4, 3, 2, 1, 0].map(j => K.lines[j]))].filter((k, j, a) => a.indexOf(k) === j), used = [], lab = [];
    const nm = k => KEYS[i][0] === 'r' ? (k ? '★ ' + k : '0') : K.rank ? G.rar[rk(k)[0]] : KEYS[i] === 'pet' ? (k ? 'page ' + k : 'none') : K.kn(k);
    for (const k of ends) { if (lab.some(l => nm(l[0]) === nm(k))) continue; const y = Y(v(w[1], k)); if (used.every(u => Math.abs(u - y) > 14)) { used.push(y); lab.push([k, y]); } }
    const cur = v(x, s.k), mine = v(me, K.k), moved = x !== me || s.k !== K.k;
    const svg = `<svg viewBox="0 0 ${W} ${H}" aria-hidden="true">${gr.map(g => `<path d="M${L} ${Y(g)}H${R}" stroke="var(--gl)"/><text x="${L - 7}" y="${Y(g) + 4}" text-anchor="end">${SH(g)}</text>`).join('')}<path d="M${L} ${B}H${R}" stroke="var(--dim)"/>${tk.map(a => `<text x="${X(a)}" y="${H - 7}" text-anchor="middle">${pc ? SH(a) : a}</text>`).join('')}`
      + (showCap ? `<path d="M${X(cx)} ${T}V${B}" stroke="var(--dim)" stroke-dasharray="3 4"/><text class="rk" x="${X(cx) + 5}" y="${T + 9}">${rankN(G.caps[ci][0])}</text>` : '')
      + lines.filter(k => k !== s.k).map(k => `<path d="${path(k)}" fill="none" stroke="${K.col(k)}" stroke-width="1.8" stroke-linejoin="round" opacity=".62"/>`).join('') + `<path d="${path(s.k)}" fill="none" stroke="${K.col(s.k)}" stroke-width="4" stroke-linejoin="round" stroke-linecap="round"/>`
      + lab.map(([k, y]) => `<text class="tl" x="${R + 7}" y="${y + 4}" style="fill:${K.col(k)}">${nm(k)}</text>`).join('') + `<path d="M${X(x)} ${Y(cur)}V${B}" stroke="var(--ink)" stroke-width="1.5"/>`
      + (moved && me >= w[0] && me <= w[1] ? `<circle cx="${X(me)}" cy="${Y(mine)}" r="5" fill="var(--gc)" stroke="var(--ink)" stroke-width="2.4"/>` : '') + `<circle cx="${X(x)}" cy="${Y(cur)}" r="7" fill="var(--ink)" stroke="var(--gc)" stroke-width="2.5"/></svg>`;
    const at = e => { const r = e.currentTarget.getBoundingClientRect(), q = Math.max(0, Math.min(1, ((e.clientX - r.left) / r.width * W - L) / (R - L))), a = w[0] + q * (w[1] - w[0]); set(pc ? { b: Math.max(100, Math.round(a / 100) * 100) } : { x: Math.round(a) }); };
    const fmt = a => K.sign + (KEYS[i] === 'none' ? '' : TH(a)), up = d => '+' + TH(d), nextK = K.rank ? s.k < 34 ? s.k + 1 : 0 : s.k < K.lines[K.lines.length - 1] ? s.k + 1 : 0, mv = o => () => set(o), todo = [];
    if (!pc && s.x < K.max) todo.push({ n: KEYS[i] === 'gear' ? 'One upgrade more' : 'One level more', v: up(v(s.x + 1, s.k) - v(s.x, s.k)), go: mv({ x: s.x + 1 }) });
    if (pc) todo.push({ n: '1,000 more base ATK', v: up(v(1000, s.k)), go: mv({ b: Math.min(max, s.b + 1000) }) });
    if (nextK) todo.push({ n: KEYS[i][0] === 'r' ? 'One star more' : KEYS[i] === 'pet' ? 'One aptitude page more' : K.rank ? 'One star more: ' + rkN(nextK) : 'The same piece in ' + K.kn(nextK), v: up(v(x, nextK) - cur), go: mv({ k: nextK }) });
    const img = (n, on) => ({ st: 'st' + (on ? '' : ' no'), im: n }), [q, n] = K.rank ? rk(s.k) : [0, 0], cnt = [2, 3, 4, 6, 8, 11];
    const pick = KEYS[i][0] === 'r' ? K.lines.map(k => k ? { n: '', t: stars(k), cls: '', ...img(G.star[k === 6 ? 1 : 0], k <= s.k && (s.k < 6 || k === 6)), go: mv({ k }) } : { n: 'None', t: 'No stars', cls: 'none' + (s.k ? '' : ' on'), go: mv({ k: 0 }) })
      : KEYS[i] === 'pet' ? K.lines.map(k => ({ n: k, t: K.kn(k), cls: 'pg' + (k === s.k ? ' on' : ''), go: mv({ k }) })) : K.lines.map((k, j) => ({ n: K.rank ? G.rar[j] : K.kn(k), t: K.kn(k), cls: 'rr' + ((K.rank ? q === j : k === s.k) ? ' on' : ''), go: mv({ k }) }));
    const pick2 = K.rank ? [...Array(cnt[q] - 1)].map((_, j) => ({ ...img(G.rstar[q], j < n), t: stars(j + 1), go: mv({ k: START[q] + (n === j + 1 ? j : j + 1) }) })) : [];
    const ex = KEYS[i] === 'pet' ? G.pet.ex.map((e, j) => [EXN[e], G.pet.pages[s.k][8 + j]]).filter(e => e[1]).map(e => ({ n: e[0], v: '+' + (e[1] * 100).toFixed(1) + '%' })) : [];
    const top = Math.max(...K.lines.map(k => v(x, k)));
    return { n: K.n, sub: K.sub, pic: G.pics[KEYS[i]], many: K.tabs.length > 1, tabs: K.tabs.map((t, j) => ({ n: t, cls: j === s.t ? 'on' : '', go: mv({ t: j, b: YOU, x: K.x }) })), moved, now: fmt(mine), val: fmt(cur), gain: moved ? (cur < mine ? '−' : '+') + TH(Math.abs(Math.round(cur) - Math.round(mine))) : '',
      at: (moved ? '' : 'You now: ') + (pc ? K.raw(s.k, s.t).toFixed(1) + '% of ' + TH(x) + ' base ATK' : K.xs(x)) + ', ' + K.kn(s.k), back: mv({ x: K.x, k: K.k, b: YOU }), down: at, move: e => { if (e.pointerType === 'mouse' || e.buttons) at(e); }, ref: e => { if (e) e.innerHTML = svg; }, xn: pc ? 'Your base ATK' : K.xn, nearC: s.full ? '' : 'on', fullC: s.full ? 'on' : '', nearGo: mv({ full: false, x: K.x, b: YOU }), fullGo: mv({ full: true }), fullN: pc ? 'Later on' : 'All levels',
      pick, two: pick2.length > 0, pick2, todo, note: pc ? 'Levels do not raise this one. It grows with you, and with stars.' : KEYS[i] === 'pet' && s.k > 1 ? 'Page ' + s.k + ' opens at ' + PAGE[s.k] + '.' : K.note || '', hasEx: ex.length > 0, ex, x: s.x, xmax: K.max, xv: K.xs(x), kv: s.k || 'None', slide: e => set({ x: +e.target.value }), dec: mv({ x: Math.max(1, s.x - 1) }), inc: mv({ x: Math.min(K.max, s.x + 1) }),
      rows: K.lines.map(k => ({ n: k ? '' : 'No stars', st: k === 6 ? [G.star[1]] : Array(k > 6 ? 0 : k).fill(G.star[0]), cls: k === s.k ? 'on' : '', go: mv({ k }), bar: `width:${Math.max(3, v(x, k) / top * 100)}%;--c:${K.col(k)}`, v: fmt(v(x, k)) })) };
  }
  renderVals() { return Object.fromEntries(KEYS.map((_, i) => ['c' + i, [this.card(i)]])); }
}
