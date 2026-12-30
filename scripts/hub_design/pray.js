// Prayer at the Goddess Statue. Temple, statue, light beam, the ten star flights and the timing of a single prayer are the game's own (extract_pray.py). Ours: the lead-in on the statue, two rows for ten on a wide screen, the page of a hundred, sparks.
const ISL = @ISL, CAP = @CAP, LINES = @LINES, SK = @SK, AT = @AT, SH = @SH, COLS = 20, ART = @ART, NIGHT = @NIGHT;
// what one prayer gives. The table's odds hold with the guarantees counted in: these are the odds before them, fitted to land on the table's (assumed; the game rolls on its server)
const RAR = [['Legendary', 'o', '2.41%'], ['Epic', 'p', '7.90%'], ['Rare', 'b', '24.00%'], ['Shards', 'w', '65.69%']], BASE = [.0169, .0705, .2236], SURE = [70, 30, 10];
// every draw goes straight into the skill (user, 30 Dec; the game wants a press): the table's shards per step, a repeat counts as its first step's shards
const STEP = @STEP, FIRST = [1, 3, 6, 10, 16, 24], VAL = { b: 10, p: 30, o: 90 }, RN = ['Rare', 'Epic', 'Legendary', 'Mythic', 'Divine', 'Chroma'], RC = ['#4f91dd', '#9a63d8', '#e08a35', '#d8b23a', '#d0493f', '#ff9ad5'];
const at = (id, n) => { const v = VAL[SK[id][2]]; if (n < v) return { r: 0, q: 0, s: 0, left: n, need: v }; const r = STEP.filter(x => x <= n).length - 1, q = FIRST.filter(x => x <= r).length - 1; return { r, q, s: r - FIRST[q], left: n - STEP[r], need: r < STEP.length - 1 ? STEP[r + 1] - STEP[r] : 0 }; };
const TINT = { w: [171, 171, 171], b: [73, 136, 204], p: [200, 129, 233], o: [255, 199, 90] }, SOFT = { w: '#dfe3f2', b: '#7cc4ff', p: '#c79bff', o: '#ffc45e' };
// a star's way to its place, as the game draws it: cubic x and y over a quarter second, from below the screen
const STAR = [[42842.137, -32263.527, 5388.248, -11876.719, -22157.641, 13305.705, 0, 568], [-9175.296, 10043.648, -3301.456, -243014.25, 81001.461, 1374.025, -341, 421], [-61050.332, 11590.071, 2282.127, -146657.172, 30435.799, 7993.124, 341, 421], [-63162.598, 33015.75, -4306.275, 158085.547, -104352.102, 21943.678, 0, 246], [141862.797, -65475.398, 6138.425, 70971.438, -55661.719, 14523.715, -341, 73], [-107060.438, 48074.219, -3963.277, -8877.234, -15737.383, 9533.173, 341, 73], [70434.297, -35217.141, 4402.142, -25088.814, -4623.604, 7015.952, 0, -110], [-1123.384, 6017.694, -2798.212, 33906.445, -31577.227, 9431.153, -341, -274], [28760.57, -24306.312, 5643.042, 32242.641, -28566.855, 8782.549, 341, -274], [-20727.18, 27596.488, -5603.673, 24696.547, -27115.143, 8151.251, 0, -459]];
const GAP = .1333, FLY = .25, LEAD = .55, MANY = .02;
const cl = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), key = (K, t) => { if (t <= K[0][0]) return K[0][1]; for (let i = 1; i < K.length; i++) if (t <= K[i][0]) { const [a, x] = K[i - 1], [b, y] = K[i], u = (t - a) / (b - a); return x + (y - x) * u * u * (3 - 2 * u); } return K[K.length - 1][1]; };
class Pray {
  constructor(cv, tell) {
    this.cv = cv; this.x = cv.getContext('2d'); this.tell = tell; this.on = true; this.got = null; this.kind = 0; this.mix = 0;
    this.mote = Array.from({ length: 46 }, () => ({ x: Math.random(), y: Math.random(), v: .02 + Math.random() * .045, s: 1.2 + Math.random() * 2.6, p: Math.random() * 6 }));
    this.calm = typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches;
    const go = (k, u) => new Promise(y => { const m = new Image(); m.onload = () => { this[k] = m; y(); }; m.src = u; });
    Promise.all(Object.entries(ART).map(([k, u]) => go(k, u))).then(() => { this.ready = true; });
    this.loop = () => { if (!this.on) return; this.draw(); this.raf = requestAnimationFrame(this.loop); }; this.raf = requestAnimationFrame(this.loop);
  }
  stop() { this.on = false; cancelAnimationFrame(this.raf); }
  now() { return performance.now() / 1000; }
  // got: [[skill, colour, is shards], ...]
  pull(got) { if (!this.ready) return false; const t = this.now(), again = !!this.got && !this.gone; this.t0 = t - (again ? LEAD : 0); this.dim = again; this.got = got.map(([id, c, sh, st]) => ({ id, c, sh, st })); this.gone = 0; this.told = false; this.sp = [];
    const n = got.length; this.end = n === 1 ? (got[0][2] ? .6 : 1.6) : n === 10 ? 1.45 + .45 : n * MANY + .4; if (this.calm) this.t0 = t - LEAD - this.end; return true; }
  // a click: first to the end, then back to the statue
  click() { if (!this.got || this.gone) return; const t = this.now(); if (t - this.t0 < LEAD + this.end) { this.t0 = t - LEAD - this.end; this.sp = []; } else { this.gone = t; this.tell({ shut: true }); } }
  spr(k, x, y, w, a = 1, rot = 0) { if (a <= 0 || w <= 0) return; const c = this.x, q = AT[k]; c.save(); c.globalAlpha *= cl(a); c.translate(x, y); if (rot) c.rotate(rot); c.drawImage(this.fx, q[0], q[1], q[2], q[3], -w / 2, -w * q[3] / q[2] / 2, w, w * q[3] / q[2]); c.restore(); }
  glow(x, y, r, c, a) { if (a <= 0 || r <= 0) return; const g = this.x.createRadialGradient(x, y, 0, x, y, r); g.addColorStop(0, `rgba(${c},${cl(a)})`); g.addColorStop(.35, `rgba(${c},${cl(a) * .5})`); g.addColorStop(1, `rgba(${c},0)`); this.x.fillStyle = g; this.x.beginPath(); this.x.arc(x, y, r, 0, 7); this.x.fill(); }
  add(f) { this.x.globalCompositeOperation = 'lighter'; f(); this.x.globalCompositeOperation = 'source-over'; }
  // d: how long it has been there. Its ring and stars are where the skill stands after this draw; a star that is new pops in
  skill(g, x, y, z, a = 1, d = 9) { const c = this.x, j = SK[g.id][0], b = 112, S = g.st, big = z > 56, late = d - .4; c.save(); c.globalAlpha *= S.up ? 1 : cl(a);
    if (S.up && !S.fresh && late > 0 && late < .5) this.add(() => this.glow(x, y, z * (.7 + late * 1.5), '255,226,140', .8 * (1 - late / .5)));
    if (S.r) c.drawImage(this['qr' + S.q], x - z * .59, y - z * .59, z * 1.18, z * 1.18);
    c.drawImage(this.sk, j % COLS * b, Math.floor(j / COLS) * b, b, b, x - z / 2, y - z / 2, z, z);
    const chip = (t, X, Y, F, bg = '#2a2a2a', fg = '#f4f4f0') => { c.font = '800 ' + F + "px 'M PLUS Rounded 1c',sans-serif"; const w = c.measureText(t).width + F; c.fillStyle = bg; c.beginPath(); c.roundRect(X - w / 2, Y, w, F * 1.45, F * .72); c.fill(); c.fillStyle = fg; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText(t, X, Y + F * .76); };
    if (g.sh) chip('\u00d73', x, y + z * .36, Math.max(11, z * .19));
    if (big) for (let i = 0; i < S.s; i++) { const k = S.up && i === S.s - 1 ? key([[0, 0], [.12, 1.6], [.26, 1]], late) : 1, w = z * .27 * k, v = Math.PI + ((S.s - 1) / 2 - i) * Math.min(.42, 2.9 / S.s); if (w > 0) c.drawImage(this['qs' + S.q], x + Math.cos(v) * z * .57 - w / 2, y + Math.sin(v) * z * .57 - w / 2, w, w); }
    else if (S.up && S.s && late > 0) { const F = 11, X = x - z * .34, Y = y - z * .52; c.fillStyle = '#2a2a2a'; c.beginPath(); c.roundRect(X - 13, Y - 8, 26, 16, 8); c.fill(); c.drawImage(this['qs' + S.q], X - 12, Y - 7, 14, 14); c.font = '800 ' + F + "px 'M PLUS Rounded 1c',sans-serif"; c.fillStyle = '#ffe27a'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText(S.s, X + 7, Y + .5); }
    if (S.fresh && late > 0) { c.globalAlpha *= cl(late / .2); chip('New', x + z * .42, y - z * .62, big ? 12.5 : 10, '#e4e793', '#2a2a2a'); } c.restore(); }
  burst(x, y, c, n, v) { for (let i = 0; i < n; i++) { const a = Math.random() * 6.3, q = v * (.35 + Math.random() * .65); this.sp.push({ x, y, a: Math.cos(a) * q, b: Math.sin(a) * q, t: this.now(), l: .35 + Math.random() * .4, s: 1.5 + Math.random() * 2.5, c }); } }
  draw() {
    const cv = this.cv, W = cv.clientWidth, H = cv.clientHeight, r = Math.min(2, devicePixelRatio || 1); if (!W || !this.ready) return;
    if (cv.width !== Math.round(W * r) || cv.height !== Math.round(H * r)) { cv.width = Math.round(W * r); cv.height = Math.round(H * r); }
    const x = this.x, t = this.now(), P = this.got ? t - this.t0 : -1, T = P - LEAD; x.setTransform(r, 0, 0, r, 0, 0); x.globalAlpha = 1; x.globalCompositeOperation = 'source-over'; x.imageSmoothingQuality = 'high';
    this.mix = cl(this.mix + (this.kind ? .07 : -.07)); this.scene(x, W, H, t, P);
    if (!this.got) return;
    // the game covers the temple with black at 74%
    const back = this.gone ? 1 - cl((t - this.gone) / .28) : 1, sheet = (this.dim ? 1 : cl((P - LEAD + .22) / .22)) * back; if (this.gone && back <= 0) { this.got = null; return; }
    x.globalAlpha = sheet; x.fillStyle = 'rgba(6,7,16,.78)'; x.fillRect(0, 0, W, H); x.globalAlpha = back;
    if (T >= 0) { const n = this.got.length; if (n === 1) this.one(x, W, H, T, t); else if (n === 10) this.ten(x, W, H, T, t); else this.many(x, W, H, T); }
    this.add(() => { this.sp = this.sp.filter(s => t - s.t < s.l); this.sp.forEach(s => { const d = t - s.t, u = d / s.l; this.glow(s.x + s.a * d * (1 - u * .4), s.y + s.b * d * (1 - u * .4) + 60 * d * d, s.s * 3.4 * (1 - u * .5), TINT[s.c], 1 - u); }); });
    x.globalAlpha = 1; if (!this.told && T >= (this.got.length === 1 ? (this.got[0].sh ? .05 : 1) : this.end)) { this.told = true; this.tell({ done: true }); }
  }
  scene(x, W, H, t, P) {
    // the full statue between the bar and the buttons; the picture goes on mirrored to the sides
    const s = Math.max(H * .92 / 900, W * .72 / 1440), ox = W / 2 - 508 * s, oy = 150 - 212 * s, her = (k, a) => { const im = this['her' + k]; x.globalAlpha = a; x.drawImage(im, 508 - 282.7, 561.5 - 345.7, 565.4, 691.4); x.globalAlpha = 1; }, bg = (k, a) => { const im = this['bg' + k]; x.globalAlpha = a; for (const q of [-1, 0, 1]) { x.save(); if (q) { x.translate(q < 0 ? .5 : 2031.5, 0); x.scale(-1, 1); } x.drawImage(im, 0, 0, 1016.5, 1344); x.restore(); } x.globalAlpha = 1; };
    x.save(); x.translate(ox, oy); x.scale(s, s); if (this.mix < 1) bg(1, 1); if (this.mix > 0) bg(2, this.mix);
    if (NIGHT) { x.globalCompositeOperation = 'multiply'; x.fillStyle = '#5a66a8'; x.fillRect(-1016, 0, 3048, 1344); x.globalCompositeOperation = 'source-over'; }
    const up = P < 0 || this.gone ? 0 : P < LEAD ? P / LEAD : 1 - cl((P - LEAD) / .5), br = .5 + .5 * Math.sin(t * 1.1);
    this.add(() => { this.glow(508, 470, 430, NIGHT ? '150,170,255' : '255,255,255', (NIGHT ? .3 : .2) + br * .08 + up * (NIGHT ? .35 : .15)); this.spr('beam', 508, 560.5, 761, (NIGHT ? .55 : .5) + br * .15 + up * .3); });
    her(1, 1); if (this.mix > 0) her(2, this.mix);
    if (NIGHT) { x.globalCompositeOperation = 'source-atop'; x.fillStyle = 'rgba(40,48,110,.18)'; x.fillRect(-1016, 0, 3048, 1344); x.globalCompositeOperation = 'source-over'; }
    // her hands light up
    if (up) this.add(() => { this.glow(508, 446, 40 + 210 * up * up, this.mix > .5 ? '255,214,130' : '190,210,255', up * .4); this.spr(this.mix > .5 ? 'flareo' : 'flare', 508, 446, 120 + 760 * up * up, up * .6); });
    x.restore();
    this.add(() => this.mote.forEach(m => { const y = 1 - ((m.y + t * m.v * (1 + up)) % 1), a = Math.sin(y * Math.PI) * (.45 + .35 * Math.sin(t * 2 + m.p)); this.glow(W / 2 + (m.x - .5) * H * .95 + Math.sin(t * .7 + m.p) * 14, y * H, m.s * 2.6, this.mix > .5 ? '255,226,160' : '235,240,255', a); }));
  }
  one(x, W, H, T, t) {
    const g = this.got[0], c = g.c, X = W / 2, Y = H * .43, u = .78, pop = g.sh ? T : T - .917, z = 160 * u;
    if (!g.sh) {
      // a small light draws together, flashes in the colour of what you got, and leaves a flare behind it
      const S = key([[.1, .67], [.333, .17], [.85, .08], [.933, 3.17], [1.6, 3.54]], T), A = T < .1 ? 0 : T < .933 ? cl((T - .1) / .35) : key([[.933, 1], [1.6, 0]], T), q = cl((T - .333) / .517), C = TINT[c].map(v => Math.round(171 + (v - 171) * q));
      this.add(() => { this.glow(X, Y, 424 * u * S * .75, C, A); if (T < .95) this.glow(X, Y, 30 * u, '255,255,255', A * .9);
        const L = cl((T - 1.133) / .15) * (c === 'b' ? .55 : c === 'p' ? .7 : .9), rot = Math.max(0, .36 * (1 - cl((T - 1.133) / .45))) + Math.sin(t * .35) * .05; this.glow(X, Y, 330 * u, TINT[c], cl((T - 1.083) / .17) * .42); this.spr(c === 'o' ? 'flareo' : 'flare', X, Y, 880 * u * key([[1.133, 1.21], [1.583, 1]], T), L, rot); });
    } else this.add(() => this.glow(X, Y, 240 * u, TINT.w, cl(T / .2) * .3));
    if (pop < 0) return; if (!g.hit) { g.hit = true; if (T < this.end) this.burst(X, Y, c, c === 'o' ? 60 : c === 'p' ? 38 : g.sh ? 10 : 24, c === 'o' ? 560 : 420); }
    const e = key([[0, .43], [.133, 1.21], [.267, 1]], pop); this.spr(c, X, Y, z * e * 1.8, cl(pop / .16)); this.skill(g, X, Y, z * e, cl(pop / .16), pop);
  }
  place(W, H) { return W > 860 ? STAR.map((_, i) => { const q = i % 5; return [W / 2 + (q - 2) * Math.min(196, W * .15), H * .5 + (i < 5 ? -1 : 1) * 108 + (q % 2 ? 18 : -18)]; }) : STAR.map(a => [W / 2 + a[6] * W / 1080, H * .42 - (a[7] - 54) * H * .62 / 1140]); }
  ten(x, W, H, T, t) {
    const L = this.place(W, H), z = W > 860 ? 104 : 74, k = H / 1400;
    this.got.forEach((g, i) => { const d = T - i * GAP, [X, Y] = L[i], S = STAR[i]; if (d < 0) return;
      if (d < FLY) { const at = v => { const px = ((S[0] * v + S[1]) * v + S[2]) * v, py = ((S[3] * v + S[4]) * v + S[5]) * v, u = v / FLY; return [W / 2 + (px - S[6] * u) * k + (X - W / 2) * u, H + 60 + (Y - H - 60) * py / (S[7] + 1188)]; };
        this.add(() => { for (let q = 11; q >= 0; q--) { const v = d - q * .011; if (v < 0) continue; const [a, b] = at(v); this.glow(a, b, (q ? 26 - q * 1.7 : 34), q ? SOFTN[g.c] : '255,255,255', q ? .55 * (1 - q / 12) : .95); } }); return; }
      const p = d - FLY, big = g.c === 'o' ? 1.35 : g.c === 'p' ? 1.12 : 1; if (!g.hit) { g.hit = true; if (T < this.end) this.burst(X, Y, g.c, g.c === 'o' ? 34 : g.c === 'p' ? 20 : 9, 260 * big); }
      this.lit(g, X, Y, z, p, t, big); const e = p < .1 ? .3 + 9 * p : p < .22 ? 1.2 - (p - .1) / .12 * .2 : 1; if (!g.sh) this.spr(g.c, X, Y, z * e * 1.8); this.skill(g, X, Y, z * e, 1, p);
      x.globalAlpha *= cl((p - .15) / .2); x.font = "700 14px 'Asap Condensed',sans-serif"; x.textAlign = 'center'; x.textBaseline = 'alphabetic'; x.fillStyle = g.sh ? '#aeb2c2' : SOFT[g.c]; if (W > 860) x.fillText(SK[g.id][1], X, Y + z * .5 + 32); if (g.st.need) { x.fillStyle = '#ffe27a'; x.fillText(g.st.left + '/' + g.st.need, X, Y + z * .5 + (W > 860 ? 50 : 43)); } x.globalAlpha = this.gone ? 1 - cl((t - this.gone) / .28) : 1; });
  }
  lit(g, X, Y, z, p, t, big) { this.add(() => { if (p < .35) { this.glow(X, Y, z * (.7 + p * 4) * big, TINT[g.c], 1 - p / .35); this.x.strokeStyle = `rgba(${TINT[g.c]},${.9 * (1 - p / .35)})`; this.x.lineWidth = 3 * (1 - p / .35); this.x.beginPath(); this.x.arc(X, Y, z * (.5 + p * 2.4) * big, 0, 7); this.x.stroke(); } if (g.sh) return; this.glow(X, Y, z * 1.05 * big, TINT[g.c], .42); if (g.c === 'o' || g.c === 'p') this.spr(g.c === 'o' ? 'flareo' : 'flare', X, Y, z * 2.9 * big, cl(p / .2) * (g.c === 'o' ? .95 : .4), Math.sin(t * .5 + X) * .12); }); }
  many(x, W, H, T) {
    const n = this.got.length, C = W > 860 ? 20 : 10, R = Math.ceil(n / C), st = Math.min((W - 90) / C, (H - 300) / R, 72), z = st * .8, x0 = W / 2 - (C - 1) / 2 * st, y0 = H * .5 - (R - 1) / 2 * st * 1.1;
    const at = i => [x0 + i % C * st, y0 + Math.floor(i / C) * st * 1.1]; this.got.forEach((g, i) => { const p = T - i * MANY; if (p < 0) return; const [X, Y] = at(i), e = p < .08 ? .4 + 10 * p : p < .18 ? 1.2 - (p - .08) * 2 : 1; if (!g.hit) { g.hit = true; if (T < this.end && g.c === 'o') this.burst(X, Y, 'o', 26, 220); }
      if (!g.sh) this.add(() => this.glow(X, Y, z * (g.c === 'o' ? 1.25 : .95), TINT[g.c], (g.c === 'o' ? .75 : g.c === 'p' ? .5 : .3) + Math.max(0, .5 - p * 2))); if (!g.sh) this.spr(g.c, X, Y, z * e * 1.8); this.skill(g, X, Y, z * e, g.sh ? .55 : 1, p); });
  }
}
const SOFTN = { w: '220,226,245', b: '110,190,255', p: '200,140,255', o: '255,196,90' };
const css = id => { const j = SK[id][0]; return `background-position:${j % COLS * 100 / (COLS - 1)}% ${Math.floor(j / COLS) * 100 / (SH - 1)}%`; };
class Component extends DCLogic {
  constructor(p) { super(p); this.state = { i: 1, l: 0, sn: 0, got: {}, n: 0, busy: false, res: null, haul: false }; this.pity = [[0, 0, 0], [0, 0, 0]]; }
  componentWillUnmount() { if (this.pr) this.pr.stop(); }
  scene = cv => { if (this.pr) { this.pr.stop(); this.pr = null; } if (cv) { this.pr = new Pray(cv, m => { if (m.shut) this.setState({ res: null }); else this.count(); }); this.pr.kind = this.state.sn; } };
  // Standard: your class and the ones before it. Premium: only your class
  pool(s) { return LINES[s.l].q.filter(([, z]) => s.sn ? z === s.i : z <= s.i).map(q => q[0]); }
  roll(P, n) { const c = this.pity[this.state.sn], by = ['o', 'p', 'b'].map(k => P.filter(id => SK[id][2] === k)), any = a => a[Math.floor(Math.random() * a.length)];
    return Array.from({ length: n }, () => { const r = Math.random(); c.forEach((_, k) => c[k]++); const k = c[0] >= SURE[0] || r < BASE[0] ? 0 : c[1] >= SURE[1] || r < BASE[0] + BASE[1] ? 1 : c[2] >= SURE[2] || r < BASE[0] + BASE[1] + BASE[2] ? 2 : 3; if (k < 3) { c[k] = 0; if (by[k].length) return [any(by[k]), RAR[k][1], 0]; } return [any(P), 'w', 1]; }); }
  pray(n) { if (this.state.busy || !this.pr) return; const sum = {}, L = this.roll(this.pool(this.state), n).map(([id, c, sh]) => { const a = id in sum ? sum[id] : this.tot(id), b = sum[id] = a + (sh ? 3 : VAL[SK[id][2]]), A = at(id, a), Z = at(id, b); return [id, c, sh, { ...Z, up: Z.r > A.r, fresh: !A.r && Z.r > 0 }]; }); if (this.pr.pull(L)) { this.last = L; this.setState({ busy: true, res: null }); } }
  tot(id) { const g = this.state.got; return (g[id] || 0) * VAL[SK[id][2]] + (g['s' + id] || 0) * 3; }
  count() { const g = { ...this.state.got }; this.last.forEach(([id, , sh]) => { const k = (sh ? 's' : '') + id; g[k] = (g[k] || 0) + 1; }); this.setState({ got: g, n: this.state.n + this.last.length, busy: false, res: this.last }); }
  to(o) { if (this.state.busy) return; const s = { ...this.state, ...o }; if (this.pr) { this.pr.kind = s.sn; if (this.state.res) this.pr.click(); } this.setState({ ...o, got: {}, n: 0, res: null }); }
  renderVals() {
    const s = this.state, set = o => () => this.setState(o), V = {}, P = this.pool(s), r = s.res && s.res.length === 1 ? s.res[0] : null, y = r && SK[r[0]];
    V.isl = ISL.map((n, k) => ({ n, im: 'im ki' + k, sel: s.i === k, lv: k ? `Level ${CAP[k - 1]}+` : 'From the start', c: 'ic' + (s.i === k ? ' on' : ''), go: () => this.to({ i: k }) }));
    V.cls = LINES.filter((q, k) => s.i || k % 2 === 0).map(q => { const k = LINES.indexOf(q), on = s.i ? k === s.l : k === s.l - s.l % 2; return { n: q.k[s.i], sel: on, st: `background-position:${q.e[s.i] % COLS * 100 / (COLS - 1)}% ${Math.floor(q.e[s.i] / COLS) * 100 / (SH - 1)}%`, c: 'ic' + (on ? ' on' : ''), go: () => this.to({ l: k }) }; });
    V.kinds = ['Standard', 'Premium'].map((n, k) => ({ n, c: s.sn === k ? 'on' : '', on: String(s.sn === k), go: () => this.to({ sn: k }) }));
    V.scene = this.scene; V.tap = () => { if (this.pr) this.pr.click(); }; V.wrap = 'prb' + (s.busy ? ' off' : ''); V.btns = [1, 10, 100].map((n, k) => ({ n: 'Pray ' + n, c: 'pbt' + (k ? '' : ' s1'), im: 'pco' + s.sn, go: () => this.pray(n) }));
    V.one = !!r; V.r = r ? { n: y[1], c: `color:${SOFT[r[1]]}`, k: (z => [r[2] ? '3 shards' : '', z.r ? RN[z.q] + (z.s ? `, ${z.s} star${z.s > 1 ? 's' : ''}` : '') : '', z.need ? `${z.left}/${z.need}` : ''].filter(Boolean).join(' \u00b7 '))(r[3]), t: (r[0] >= 10500 ? 'Charm' : 'Technique') + ', ' + LINES[s.l].k[LINES[s.l].q.find(q => q[0] === r[0])[1]], d: y[3] } : {};
    V.haul = s.haul; V.rn = s.n ? 'Results' : 'Odds'; V.open = set({ haul: true }); V.shut = set({ haul: false }); V.stay = e => e.stopPropagation(); V.has = s.n > 0; V.again = () => { this.pity[s.sn] = [0, 0, 0]; this.setState({ got: {}, n: 0 }); }; V.hh = s.n ? `Results in ${s.n} prayer${s.n > 1 ? 's' : ''}` : 'What you can get';
    const shards = P.reduce((a, id) => a + (s.got['s' + id] || 0), 0);
    V.rows = RAR.map(([n, k, o]) => { const L = k === 'w' ? [] : P.filter(id => SK[id][2] === k).sort((a, b) => SK[a][1] < SK[b][1] ? -1 : 1), c = k === 'w' ? shards : L.reduce((a, id) => a + (s.got[id] || 0), 0); return { n, o, c: s.n ? String(c) : '', st: `color:${{ o: '#d98315', p: '#9a5fe0', b: '#3d8fd6', w: 'inherit' }[k]}`, w: k === 'w', say: shards ? `${shards * 3} shards of ${P.filter(id => s.got['s' + id]).length} skills` : '3 shards of one skill', L: L.map(id => { const n = this.tot(id), z = at(id, n); return { st: css(id) + (z.r ? `;box-shadow:0 0 0 3px ${RC[z.q]}` : ''), t: SK[id][1], c: 'psk' + (z.r || !s.n ? '' : ' no') + (z.r && z.s ? ' sx sx' + z.q : ''), g: z.r ? z.s || '' : n ? `${n}/${z.need}` : '' }; }) }; });
    return V;
  }
}
