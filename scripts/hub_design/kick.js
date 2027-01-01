// The summon scene: close up to the tree, hit it, prizes land at its foot. Layout, delays, tree shake, zoom and moves are the game's own (kick/README.md).
// Units: pixels of the background picture (1016 x 1344). UK turns the game's interface units into those.
const SUM = @SUM, UK = 1 / 1.512, ux = v => 508 + v * UK, uy = v => 671.3 - v * UK;
const SLOT = [[-332, -146.9, .23], [-182.8, -270.8, .51], [-50, -340.4, .65], [178, -198.4, .75], [331.4, -225.4, .9], [390, -395.2, .95], [-397, -380.6, 1], [-252.8, -421.9, 1.05], [217.2, -418.9, 1.1], [57.9, -431.2, 1.15]].map(a => [ux(a[0]), uy(a[1]), a[2]]);
// a hundred: the game rains down its 60 best prizes in 1.8 s inside this shape, then opens the results. Ours are spread out so they never touch, and stay clear of the buttons
const AREA = [[-184.2, -154.8], [170.5, -152.3], [507.8, -292.4], [509.5, -383.9], [514.7, -553], [-513, -556], [-509.9, -343.7], [-412, -231.3]].map(a => [ux(a[0]), uy(a[1])]), MANY = 60, SMALL = .48;
const inside = (x, y) => AREA.reduce((r, a, i) => { const b = AREA[(i + 1) % AREA.length]; return (a[1] > y) !== (b[1] > y) && x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) + a[0] ? !r : r; }, false);
const PILE = (() => { for (let d = 60; ; d -= .5) { const o = []; for (let r = 0, y = uy(-168); y <= uy(-431); y += d * .866, r++) for (let x = 508 - 9.5 * d + (r % 2) * d / 2; x < 860; x += d) if (inside(x, y)) o.push([x, y]); if (o.length >= MANY) return o; } })();
const mix = a => { for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };
const PRIZE = [[1.96, 'o', [1603, 1604, 1605, 1607, 1608], '', 1], [6.37, 'p', [1600, 1601, 1602], '', 1], [13.27, 'o', [1703, 1704, 1705, 1707, 1708], '\u00d73'], [7.96, 'p', [1700, 1701, 1702], '\u00d73'], [12.04, 'o', [25], ''], [14.16, 'p', [1541, 1551, 1531], ''], [44.24, 'b', [1540, 1550, 1530], '\u00d73']];
const FALL = .5, REST = 2.2, FLY = .6, any = a => a[Math.floor(Math.random() * a.length)];
const roll = () => { let r = Math.random() * 100, i = 0; while (i < PRIZE.length - 1 && r >= PRIZE[i][0]) r -= PRIZE[i++][0]; const p = PRIZE[i]; return { row: i, c: p[1], im: String(any(p[2])), txt: p[3], pet: !!p[4] }; };
// every summon goes straight into the pet (user, 30 Dec; the game wants a press): a repeat counts as the shards that unlock it, then the game's shards per skill colour
const UNL = [30, 60, 120], RKC = ['#4f91dd', '#9a63d8', '#e08a35', '#d8b23a', '#d0493f', '#ff9ad5'], petOf = im => /^1[67]\d\d$/.test(im) ? 1600 + im % 100 : 0;
const petAt = (id, n) => { const p = P[id], U = UNL[p.q], S = D.shards[p.q]; if (n < U) return { r: -1, left: n, need: U }; let k = p.c0; while (k < 5 && n - U >= S[k + 1]) k++; return { r: k, left: n - U - S[k], need: k < 5 ? S[k + 1] - S[k] : 0 }; };
const petSum = got => { const o = {}; for (const [im, c] of Object.entries(got)) { const id = petOf(im); if (id) o[id] = (o[id] || 0) + c * (+im < 1700 ? UNL[P[id].q] : 3); } return o; };
class Kick {
  constructor(cv, night, tell) {
    this.cv = cv; this.x = cv.getContext('2d'); this.night = night; this.tell = tell; this.on = true; this.slots = SLOT.map(() => null); this.fly = []; this.fx = []; this.leaf = []; this.turn = 0; this.act = null; this.ten = false; this.zoom = [0, 0, 0]; this.wait = []; this.sum = {};
    for (let i = 0; i < 12; i++) this.leaf.push(this.petal(-Math.random() * 6));
    const go = k => new Promise(y => { const m = new Image(); m.onload = () => { this[k] = m; y(); }; m.src = SUM.url[k]; });
    Promise.all(['scene', 'hero', 'fxs'].map(go)).then(() => { this.ready = true; });
    this.calm = typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches;
    this.loop = () => { if (!this.on) return; this.draw(); this.raf = requestAnimationFrame(this.loop); }; this.raf = requestAnimationFrame(this.loop);
  }
  stop() { this.on = false; cancelAnimationFrame(this.raf); }
  now() { return performance.now() / 1000; }
  petal(t0, x, y) { return { t: this.now() + t0, x: x == null ? Math.random() * 1016 : x, y: y == null ? 330 + Math.random() * 120 : y, v: 45 + Math.random() * 40, w: 14 + Math.random() * 22, p: Math.random() * 6, s: 11 + Math.random() * 9, once: x != null }; }
  busy() { return this.ten; }
  roll() { const g = roll(), id = petOf(g.im); if (!id) return g; const a = this.sum[id] || 0, n = g.pet ? UNL[P[id].q] : 3, A = petAt(id, a), Z = petAt(id, this.sum[id] = a + n); g.st = { ...Z, up: Z.r > A.r, fresh: A.r < 0 && Z.r >= 0 }; if (g.pet && A.r >= 0) g.txt = '\u00d7' + n; return g; }
  pull(n) {
    if (this.ten || !this.ready) return; const t = this.now(); if (this.act && t < this.act.t + .15) return;
    let free = this.slots.map((s, i) => s ? -1 : i).filter(i => i >= 0);
    if (free.length < n || this.slots.length > 10) { this.collect(t); free = SLOT.map((_, i) => i); }
    const one = n === 1; this.ten = !one; this.out = one ? t + .1 + FALL + REST : 0; this.batch = [];
    this.act = { t, a: one ? 'p' + (this.turn++ % 4 + 1) : 'ten', hits: one ? [[.04, 128, 58, 1]] : [[.23, 120, 30, 1], [.48, 120, 24, 1.25], [.8, 120, 27, 1.9]], shake: one ? [[.083, 20]] : [[.283, 15], [.633, 15], [.967, 30]] };
    if (!one) this.zoom = [t, 0, 1];
    this.all = null;
    if (n > 10) { // every prize counts, the 60 rarest are shown, in the order they were drawn
      const got = Array.from({ length: n }, () => this.roll()), show = new Set(got.map((g, q) => [q, 'bpo'.indexOf(g.c) * 2 + (g.pet ? 1 : 0)]).sort((a, b) => b[1] - a[1] || a[0] - b[0]).slice(0, MANY).map(a => a[0])), P = mix(PILE.slice());
      this.all = got.map(g => g.im); this.slots = [];
      got.filter((_, q) => show.has(q)).forEach((g, j) => { const s = { ...g, x: P[j][0], y: P[j][1], z: SMALL, txt: '', told: true, t: t + .23 + j * 1.8 / MANY }; s.open = s.land = s.t + FALL; this.slots.push(s); this.batch.push(s); });
    } else for (let j = 0; j < n; j++) { const i = one ? any(free) : j, s = { ...this.roll(), x: SLOT[i][0], y: SLOT[i][1], z: 1, t: t + (one ? .1 : SLOT[i][2]) }; s.land = s.t + FALL; s.open = one || !s.pet ? s.land : 0; this.slots[i] = s; this.batch.push(s); }
    this.act.hits.forEach(h => { for (let q = 0; q < (one ? 5 : 9); q++) this.leaf.push(this.petal(h[0] + Math.random() * .25, 330 + Math.random() * 420, 360 + Math.random() * 130)); });
    if (this.calm) this.skip(); this.tell({ busy: this.ten });
  }
  // everything on the ground flies into the Results button
  collect(t) { const L = this.slots.filter(Boolean), q = Math.min(.03, .5 / L.length); L.sort((a, b) => a.y - b.y).forEach((s, i) => { this.settle(s, t); this.fly.push({ ...s, f: t + i * q, end: i === L.length - 1 }); }); this.slots = SLOT.map(() => null); this.out = 0; }
  settle(s, t) { if (!s.told) { s.told = true; this.tell({ got: s.im }); } }
  skip() { if (!this.batch || !this.batch.some(s => !s.open || s.open > this.now())) return; const t = this.now(); this.batch.forEach(s => { if (s.land > t) { s.t = t - FALL; s.land = t; if (s.open) s.open = t; } }); this.act = null; }
  // one frame
  spr(k, cx, cy, s, a = 1, rot = 0, sy = 1) { if (a <= 0 || s <= 0) return; const x = this.x, q = SUM.fx[k]; x.save(); x.globalAlpha *= Math.min(1, a); x.translate(cx, cy); if (rot) x.rotate(rot); if (sy !== 1) x.scale(1, sy); x.drawImage(this.fxs, q[0], q[1], 128, 128, -s / 2, -s / 2, s, s); x.restore(); }
  view(W, H, t) {
    // the picture always covers the screen. For ten the menus go away and the view moves in, like in the game (1.22x there), as far as his jump and all ten prizes still fit
    const s = Math.max(W / 3048, H / 1344, Math.min(W / 1016, H / 800)), k = Math.min(1, Math.max(0, (t - this.zoom[0]) / .133)), e = k * k * (3 - 2 * k), q = this.zoom[1] + (this.zoom[2] - this.zoom[1]) * e, z = 1 + Math.max(0, Math.min(.22, (H - 24) / (s * 536) - 1)) * q;
    const half = H / 2 / (s * z), base = Math.max(H / 2 / s, Math.min(1344 - H / 2 / s, Math.max(752, 1004 - (H / 2 - 104) / s))), f = Math.max(half, Math.min(1344 - half, base + (738 - base) * q)); return { s: s * z, x: W / 2 - 508 * s * z, y: H / 2 - f * s * z };
  }
  // a screen wider than the picture: it runs on to both sides, mirrored and out of focus, so nobody sees it repeat
  wide() {
    if (this.wd) return this.wd; const mk = (w, h) => Object.assign(document.createElement('canvas'), { width: w, height: h }), sc = this.scene, far = mk(1524, 672), f = far.getContext('2d');
    // the whole row first and the blur over it once: part by part it shows a line where they meet. No blur in the browser: a tiny copy drawn large looks much the same
    const row = mk(1524, 672), g0 = row.getContext('2d'); g0.scale(.5, .5); [[2031, -1], [1, -1], [0, 1]].forEach(([at, d]) => { g0.save(); g0.translate(1016 + at, 0); g0.scale(d, 1); g0.drawImage(sc, 0, 0); g0.restore(); });
    f.imageSmoothingQuality = 'high'; if ('filter' in f) { f.drawImage(row, 0, 0); f.filter = 'blur(9px)'; f.drawImage(row, 0, 0); } else { const a = mk(381, 168), b = mk(95, 42); a.getContext('2d').drawImage(row, 0, 0, 381, 168); b.getContext('2d').drawImage(a, 0, 0, 95, 42); f.drawImage(b, 0, 0, 1524, 672); }
    const mid = mk(1016, 1344), m = mid.getContext('2d'), g = m.createLinearGradient(0, 0, 1016, 0); m.drawImage(sc, 0, 0); [[0, 0], [.13, 1], [.87, 1], [1, 0]].forEach(([p, a]) => g.addColorStop(p, `rgba(0,0,0,${a})`)); m.globalCompositeOperation = 'destination-in'; m.fillStyle = g; m.fillRect(0, 0, 1016, 1344);
    const all = mk(3048, 1344), o = all.getContext('2d'); o.imageSmoothingQuality = 'high'; o.drawImage(far, 0, 0, 3048, 1344); o.drawImage(mid, 1016, 0); return this.wd = all;
  }
  draw() {
    const cv = this.cv, W = cv.clientWidth, H = cv.clientHeight, r = Math.min(2, devicePixelRatio || 1); if (!W || !this.ready) return;
    if (cv.width !== Math.round(W * r) || cv.height !== Math.round(H * r)) { cv.width = Math.round(W * r); cv.height = Math.round(H * r); }
    const t = this.now(), x = this.x, V = this.view(W, H, t), A = this.act, _tiny = this.tiny = V.s < .8 ? 12 / V.s : 0, at = A ? t - A.t : 9;
    this.step(t);
    let sh = 0; if (A) A.shake.forEach(([p, v]) => { const d = Math.abs(at - p); if (d < .05) sh = v * UK * (.5 + .5 * Math.cos(d / .05 * Math.PI)); });
    x.setTransform(r, 0, 0, r, 0, 0); x.globalAlpha = 1; x.globalCompositeOperation = 'source-over'; x.imageSmoothingQuality = 'high';
    x.setTransform(r * V.s, 0, 0, r * V.s, r * V.x, r * V.y);
    x.save(); x.translate(sh, 0); if (W > 1016 * V.s + 1) x.drawImage(this.wide(), -1016, 0, 3048, 1344); else x.drawImage(this.scene, 0, 0); x.restore();
    if (this.night) { x.globalCompositeOperation = 'multiply'; x.fillStyle = '#5a66a8'; x.fillRect(-1016, 0, 3048, 1344); x.globalCompositeOperation = 'source-over'; }
    // the hero, standing on the big root
    const hx = ux(-99), hy = uy(-97.2); x.fillStyle = 'rgba(24,12,30,.34)'; x.beginPath(); x.ellipse(hx + 4, hy - 1, 46, 7, 0, 0, 7); x.fill();
    const an = A && at < SUM.a[A.a].f.length / SUM.a[A.a].fps ? SUM.a[A.a] : SUM.a.idle, f = an === SUM.a.idle ? an.f[Math.floor(t * an.fps) % an.f.length] : an.f[Math.floor(at * an.fps)], k = UK / SUM.sc;
    x.drawImage(this.hero, f[0], f[1], f[2], f[3], hx + f[4] * k, hy + f[5] * k, f[2] * k, f[3] * k);
    if (this.night) { x.fillStyle = 'rgba(16,20,52,.2)'; x.fillRect(-1016, 0, 3048, 1344); }
    // hits on the trunk
    x.globalCompositeOperation = 'lighter';
    if (A) A.hits.forEach(([h, px, py, z], q) => { const d = at - h, X = ux(px), Y = uy(py); if (d < 0 || d > .5) return; if (d < .15) { this.spr('hit', X, Y, (90 + d * 500) * z, 1 - d / .15); this.spr('og', X, Y, 170 * z, .5 * (1 - d / .15)); } if (d < .22) this.spr('ring', X, Y, (50 + d * 700) * z, 1 - d / .22); if (z > 1.5 && d < .2) this.spr('boom', X, Y, 130 + d * 600, 1 - d / .2);
      for (let m = 0; m < 5; m++) { const g = m * 1.3 + q; this.spr('dust', X + Math.cos(g) * d * 130 * z, Y + Math.sin(g) * d * 80 * z, (20 + d * 60) * z, .32 * (1 - d / .5)); } });
    x.globalCompositeOperation = 'source-over';
    this.leaf.forEach(l => { const d = t - l.t; if (d < 0) return; const Y = l.y + d * l.v * (l.once ? 1.7 : 1), a = Math.min(1, d * 3, (930 - Y) / 130); this.spr('leaf', l.x - d * l.w + Math.sin(d * 1.8 + l.p) * 16, Y, l.s, a * .85, d * 1.4 + l.p); });
    this.slots.map(s => s).filter(Boolean).sort((a, b) => a.y - b.y).forEach(s => this.prize(s, t));
    const gx = (W - 78 - V.x) / V.s, gy = (46 - V.y) / V.s;
    this.fly.forEach(s => { const u = Math.min(1, Math.max(0, (t - s.f) / FLY)), e = u * u * (3 - 2 * u), X = s.x, Y = s.y - 3, cx = X + (gx - X) * e, cy = Y + (gy - Y) * e - Math.sin(u * Math.PI) * 60, z = s.z * (1 - .62 * e); x.globalCompositeOperation = 'lighter'; this.spr(s.c + 'g', cx, cy, 120 * z, .5); x.globalCompositeOperation = 'source-over'; this.spr(s.im, cx, cy, 80 * z, u > .92 ? (1 - u) / .08 : 1); });
  }
  prize(s, t) { if (t < s.t) return; if (s.z === 1) { this.item(s, t); return; } const x = this.x; x.save(); x.translate(s.x, s.y); x.scale(s.z, s.z); x.translate(-s.x, -s.y); this.item(s, t); x.restore(); }
  item(s, t) {
    const x = this.x, X = s.x, Y = s.y, c = s.c, dark = { b: '#0d4f8c', p: '#48109c', o: '#a05a08' }[c];
    if (!s.open || t < s.open) { // the orb, falling or waiting to open
      const u = Math.min(1, (t - s.t) / FALL), pos = v => Y - 1000 / s.z * (1 - v * v), cy = pos(u), wob = u < 1 || !s.shake ? 0 : Math.sin((t - s.shake) * 24) * 3.5;
      x.globalCompositeOperation = 'lighter'; if (u < 1) for (let q = 1; q < 9; q++) { const v = u - q * .035; if (v > 0) this.spr(c + 'g', X, pos(v), 78 - q * 6, .5 * (1 - q / 9)); }
      this.spr(c + 'g', X, cy, 130, .5); x.globalCompositeOperation = 'source-over'; x.globalAlpha = .9; x.fillStyle = dark; x.beginPath(); x.arc(X + wob, cy, 24, 0, 7); x.fill(); x.globalAlpha = 1;
      x.globalCompositeOperation = 'lighter'; this.spr(c + 'g', X + wob, cy, 60, .7); this.spr(c + 'b', X + wob, cy, 56, .95); this.spr(c + 'c', X + wob, cy, 58, .95, t * 1.6); this.spr(c + 'q', X + wob, cy, 64, .8, t * 4); x.globalCompositeOperation = 'source-over'; return;
    }
    // open: the game's own item icon. Disc, picture and count are one thing and float together
    const d = t - s.open, big = s.pet ? 1.06 : 1, p = Math.min(1, d / .2), z = 80 * big * (p < 1 ? .3 + .7 * p + Math.sin(p * Math.PI) * .28 : 1), bob = this.calm ? 0 : Math.sin(d * 2.2) * 3.2 * Math.min(1, d), cy = Y - 3 + bob;
    x.fillStyle = `rgba(10,14,30,${.34 - bob * .02})`; x.beginPath(); x.ellipse(X, Y + 42 * big, (30 + bob) * big * p, 5 * big, 0, 0, 7); x.fill();
    x.globalCompositeOperation = 'lighter'; this.spr(c + 'g', X, cy, 132 * big, .55); if (c !== 'b') this.spr(c + 'q', X, cy, 100 * big, .75, t * 1.5);
    x.globalCompositeOperation = 'source-over'; const S = s.st, flip = S && S.up && d > .6, own = S && S.r >= 0 && (s.pet || !S.fresh || flip); if (flip && d < 1.1) { x.globalCompositeOperation = 'lighter'; this.spr(c + 's', X, cy, 80 + (d - .6) * 220, 1 - (d - .6) / .5); x.globalCompositeOperation = 'source-over'; }
    this.spr(flip && !s.pet ? String(s.im - 100) : s.im, X, cy, z * (flip && d < .8 ? 1 + .25 * Math.sin((d - .6) / .2 * Math.PI) : 1));
    const pill = (t, px, py, bg, fg) => { const F = this.tiny ? this.tiny * (t.length > 7 ? .84 : 1) : 9.6; x.font = `800 ${F}px 'M PLUS Rounded 1c',sans-serif`; const w = x.measureText(t).width + F; x.fillStyle = bg; x.beginPath(); x.roundRect(px - w / 2, py, w, F * 1.4, F * .7); x.fill(); x.fillStyle = fg; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText(t, px, py + F * .75); };
    // the circle is the pet's own rarity; its skill colour is a row of dots under it (user, 30 Dec)
    if (own && s.z === 1 && p === 1) { const lo = P[petOf(s.im)].c0, m = 6 - lo, g = this.tiny ? 11.5 : 9.5, R = this.tiny ? 4.1 : 3.4, Y = cy + (this.tiny ? 33 : 37), w = m * g + g * .7; x.fillStyle = 'rgba(20,22,34,.86)'; x.beginPath(); x.roundRect(X - w / 2, Y - g * .75, w, g * 1.5, g * .75); x.fill();
      for (let i = 0; i < m; i++) { const on = lo + i <= (flip || !S.up || S.fresh ? S.r : S.r - 1), nw = flip && lo + i === S.r && d < 1.1; x.fillStyle = on ? RKC[lo + i] : 'rgba(255,255,255,.2)'; x.beginPath(); x.arc(X + (i - (m - 1) / 2) * g, Y, R * (nw ? 1 + 1.4 * Math.sin((d - .6) / .5 * Math.PI) : 1), 0, 7); x.fill(); } }
    if (S && s.z === 1 && p === 1) { if (flip && S.fresh) pill('New', X + 32, cy - 44, '#e4e793', '#2a2a2a'); if (S.need && !(this.tiny && own)) pill(S.left + '/' + S.need, X, cy + (this.tiny ? 27 : 46), 'rgba(20,22,34,.82)', '#ffe27a'); }
    if (own) { } else if (this.tiny && s.txt && p === 1) { if (!S) pill(s.txt, X, cy + 27, '#2a2a2a', '#f4f4f0'); } else
    if (s.txt && p === 1) { const F = 9.6; x.font = '800 ' + F + "px 'M PLUS Rounded 1c',sans-serif"; const w = x.measureText(s.txt).width + 10; x.fillStyle = '#2a2a2a'; x.beginPath(); x.roundRect(X - w / 2, cy + 29, w, 13.5, 6.75); x.fill(); x.fillStyle = '#f4f4f0'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText(s.txt, X, cy + 36.2); }
    if (d < .35) { x.globalCompositeOperation = 'lighter'; this.spr(c + 's', X, cy, (90 + d * 620) * big, 1 - d / .35); this.spr('ring', X, cy, (60 + d * 420) * big, .8 * (1 - d / .35)); this.spr('hit', X, cy, 110 * big, 1 - d / .2); x.globalCompositeOperation = 'source-over'; }
  }
  step(t) {
    const home = this.fly.some(s => s.end && t >= s.f + FLY); this.fly = this.fly.filter(s => t < s.f + FLY); if (home) this.tell({ home: true }); if (this.out && !this.ten && t >= this.out) this.collect(t); this.leaf = this.leaf.filter(l => !l.once || t - l.t < 9).map(l => !l.once && l.y + (t - l.t) * l.v > 930 ? this.petal(0) : l);
    const b = this.batch; if (!b) return;
    if (this.ten && this.zoom[2] === 1 && b.every(s => t >= s.land)) { this.zoom = [t, 1, 0]; let q = 0; b.forEach(s => { if (!s.open) { s.shake = t; s.open = t + .5 + q++ * .3; } }); }
    b.forEach(s => { if (s.open && t >= s.open) this.settle(s, t); });
    if (this.ten && b.every(s => s.open && t >= s.open + (this.all ? .7 : .3))) { this.ten = false; this.out = t + REST; if (this.all) this.tell({ all: this.all }); else this.tell({ busy: false }); }
  }
}
