// The relic gacha: the game's own machine, capsules, island scenery and timings (gacha.py). Ours: the wide layout, the rows of ten and a hundred, sparks, and what a tap skips.
(() => {
@RIG
const D = @DATA, AT = @ART, PH = @PHONE;      // PH: the phone page (p_gachaphone.py)
const $ = s => document.querySelector(s), cl = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), key = (K, t) => { if (t <= K[0][0]) return K[0][1]; for (let i = 1; i < K.length; i++) if (t <= K[i][0]) { const [a, x] = K[i - 1], [b, y] = K[i], u = (t - a) / (b - a); return x + (y - x) * u * u * (3 - 2 * u); } return K[K.length - 1][1]; };
const root = $(PH ? '.gph' : '#dc-root'), NIGHT = root.classList.contains('n');
const Q = ['Gold', 'Orange', 'Purple', 'Blue'], QN = { Blue: 'Rare', Purple: 'Epic', Orange: 'Legendary', Gold: 'Mythic' }, CAP = { Blue: 2, Purple: 3, Orange: 4, Gold: 5 };
const TINT = { Blue: '88,156,235', Purple: '200,129,245', Orange: '255,160,84', Gold: '255,222,92' }, SOFT = { Blue: '#8cc8ff', Purple: '#d0a5ff', Orange: '#ffb27c', Gold: '#ffe27a' };
const ELS = ['Fire', 'Water', 'Wind', 'Light', 'Dark'], BADGES = [...['Blue', 'Purple', 'Orange', 'Gold'].map(q => ({ k: q + 'Treasure', q })), ...ELS.map(e => ({ k: e + 'Treasure', e }))];
// how the ten capsules in the machine are coloured, by badge (1 plain, 2 rare ... 5 mythic): the game's own mix
const MIX = { Blue: [1, 1, 1, 2, 2, 2, 2, 3, 3, 4], Purple: [3, 3, 3, 3, 3, 3, 3, 4, 4, 5], Orange: [4, 4, 4, 4, 4, 4, 4, 4, 5, 5], Gold: [5, 5, 5, 5, 5, 5, 5, 5, 5, 5], el: [3, 3, 3, 3, 3, 3, 3, 4, 4, 5] };
// the draw: the machine closes in and shakes, light gathers in the chute, a flash, then the capsules come out
const FLASH = 2.25, OUT = 2.5, SHAKE = [0, -1.52, 2.43, -4.02, 5.16, -7.32, 6.86, -9.71, 9.71, -12, 12, -12, 12, -12, 13.6, -12, 12, -12, 12, -10, 9, -7, 5, -3, 0], SPIN = 1, OPEN = 1.333, POP = .62;
const PIC = {}, pic = n => { let p = PIC[n]; if (!p) { p = PIC[n] = new Image(); p.src = AT(n); p.ok = p.decode().then(() => p.on = true, () => {}); } return p; };

// the capsules, all in one go on a canvas of their own
class Capsules {
  constructor(J, im) { this.rig = new Rig(J); this.J = J; this.im = im; this.cv = document.createElement('canvas'); this.b = { v: new Float32Array(8 * 40000), i: new Uint16Array(180000), n: 0, k: 0 }; }
  start() {
    const gl = this.gl = this.cv.getContext('webgl', { premultipliedAlpha: true, antialias: true, alpha: true }); if (!gl) return;
    const sh = (t, s) => { const o = gl.createShader(t); gl.shaderSource(o, s); gl.compileShader(o); return o; }, P = gl.createProgram();
    gl.attachShader(P, sh(gl.VERTEX_SHADER, 'attribute vec2 p,u;attribute vec4 c;uniform vec2 z;varying vec2 v;varying vec4 k;void main(){v=u;k=c;gl_Position=vec4(p.x/z.x*2.-1.,1.-p.y/z.y*2.,0.,1.);}')); gl.attachShader(P, sh(gl.FRAGMENT_SHADER, 'precision mediump float;varying vec2 v;varying vec4 k;uniform sampler2D t;void main(){gl_FragColor=texture2D(t,v)*k;}'));
    gl.linkProgram(P); gl.useProgram(P); this.z = gl.getUniformLocation(P, 'z'); gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer());
    [['p', 2, 0], ['u', 2, 8], ['c', 4, 16]].forEach(([n, c, o]) => { const l = gl.getAttribLocation(P, n); gl.enableVertexAttribArray(l); gl.vertexAttribPointer(l, c, gl.FLOAT, false, 32, o); }); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    const c = document.createElement('canvas'); c.width = c.height = 2048; c.getContext('2d').drawImage(this.im, 0, 0, 2048, 2048); gl.bindTexture(gl.TEXTURE_2D, gl.createTexture()); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, c);
    gl.generateMipmap(gl.TEXTURE_2D); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T].forEach(k => gl.texParameteri(gl.TEXTURE_2D, k, gl.CLAMP_TO_EDGE)); }
  // L: [look, movement, moment, middle x, middle y, size]
  draw(L, w, h, r) { if (!this.gl || this.gl.isContextLost()) { this.cv = document.createElement('canvas'); this.start(); if (!this.gl) return this.cv; } const gl = this.gl, cv = this.cv, b = this.b; if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; }
    gl.viewport(0, 0, w, h); gl.uniform2f(this.z, w, h); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT); b.n = b.k = 0;
    for (const [look, clip, t, x, y, s] of L) { this.rig.pose(clip, Math.min(t, this.J.a[clip].d)); this.rig.draw(look, [s * r, 0, 0, -s * r, x * r, y * r], b, [1, 1, 1]); }
    if (b.k) { gl.bufferData(gl.ARRAY_BUFFER, b.v.subarray(0, b.n * 8), gl.DYNAMIC_DRAW); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, b.i.subarray(0, b.k), gl.DYNAMIC_DRAW); gl.drawElements(gl.TRIANGLES, b.k, gl.UNSIGNED_SHORT, 0); } return cv; }
}

class Scene {
  constructor(cv, tell) { this.cv = cv; this.x = cv.getContext('2d'); this.tell = tell; this.sp = []; this.caps = Array.from({ length: 10 }, () => '16'); this.tShake = this.tSwitch = 0; this.calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
    this.mote = Array.from({ length: 34 }, () => ({ x: Math.random(), y: Math.random(), v: .015 + Math.random() * .035, s: 1.2 + Math.random() * 2.4, p: Math.random() * 6 }));
    const im = ['back', 'front', 'caps', 'star', 'beam', 'flare', 'piece', 'piecerim', 'stripe'].map(pic); Promise.all([@RIGJSON, ...im.map(p => p.ok)]).then(([J]) => { this.C = new Capsules(J, pic('caps')); this.ready = true; });
    const loop = () => { this.draw(); requestAnimationFrame(loop); }; requestAnimationFrame(loop); }
  now() { return performance.now() / 1000; }
  // where: the pictures of the place; mix: colours in the machine; rune: the mark on the capsules
  async show(place, mix, rune) { const n = this.want = place, L = [place.bg, place.ground, ...place.orn.map(o => o[0])].map(pic); await Promise.all(L.map(p => p.ok)); if (this.want !== n) return; if (!this.place || this.place.bg !== place.bg) this.tSwitch = this.now(); this.place = place;
    const o = mix.map(q => q); for (let i = 9; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [o[i], o[j]] = [o[j], o[i]]; } this.caps = o.map(q => `${q}${rune}`); this.shake(); }
  shake() { if (!this.got || this.gone) this.tShake = this.now(); }
  pull(got, sheet) { const t = this.now(); if (!this.ready) return false; const again = this.got && !this.gone; this.t0 = t - (again ? 1.1 : 0); this.dim0 = again ? t : 0; this.sheet = sheet; this.got = got.map(g => ({ ...g })); this.gone = 0; this.told = false; this.sp = []; this.gap = got.length > 10 ? .025 : .16; this.lag = got.length > 10 ? .012 : .06; this.end = OUT + SPIN + (got.length - 1) * this.gap + OPEN + (got.some(g => g.flip || g.star > 0) ? 1.05 : .15); if (this.calm) this.t0 = t - this.end; return true; }
  click(x, y) { const t = this.now(); if (!this.got || this.gone) { const { cx, oy, s } = this.box(); if (Math.abs(x - cx) < 340 * s && y > oy - 1250 * s) this.shake(); return; }
    const P = t - this.t0; if (P < OUT) this.t0 = t - OUT; else if (P < this.end) { this.t0 = t - this.end; this.sp = []; } else this.shut(); }
  shut() { if (this.got && !this.gone && this.told) { this.gone = this.now(); this.tShake = this.gone; this.tell('shut'); } }
  box() { if (PH) { const W = this.cv.clientWidth, H = this.cv.clientHeight, oy = H - this.foot, s = Math.min((oy - 128) / 1290, W * .7 / 690); return { W, H, oy, s, cx: W / 2 }; } const W = this.cv.clientWidth, H = this.cv.clientHeight, oy = H - 78, s = (oy - 160) / 1252; return { W, H, oy, s, cx: W / 2 }; }
  add(f) { this.x.globalCompositeOperation = 'lighter'; f(); this.x.globalCompositeOperation = 'source-over'; }
  glow(x, y, r, c, a) { if (a <= 0 || r <= 0) return; const g = this.x.createRadialGradient(x, y, 0, x, y, r); g.addColorStop(0, `rgba(${c},${cl(a)})`); g.addColorStop(.35, `rgba(${c},${cl(a) * .5})`); g.addColorStop(1, `rgba(${c},0)`); this.x.fillStyle = g; this.x.beginPath(); this.x.arc(x, y, r, 0, 7); this.x.fill(); }
  star(x, y, w, a, rot = 0) { if (a <= 0) return; const c = this.x; c.save(); c.globalAlpha *= cl(a); c.translate(x, y); c.rotate(rot); c.drawImage(pic('star'), -w / 2, -w / 2, w, w); c.restore(); }
  // the game's lens flare in the colour of the relic
  flare(q) { this.fl = this.fl || {}; if (!this.fl[q]) { const im = pic('flare'), c = this.fl[q] = document.createElement('canvas'); c.width = im.naturalWidth; c.height = im.naturalHeight; const g = c.getContext('2d'); g.drawImage(im, 0, 0); g.globalCompositeOperation = 'source-atop'; g.fillStyle = `rgba(${TINT[q]},.72)`; g.fillRect(0, 0, c.width, c.height); } return this.fl[q]; }
  burst(x, y, c, n, v) { for (let i = 0; i < n; i++) { const a = Math.random() * 6.3, q = v * (.35 + Math.random() * .65); this.sp.push({ x, y, a: Math.cos(a) * q, b: Math.sin(a) * q, t: this.now(), l: .4 + Math.random() * .5, s: 1.6 + Math.random() * 2.6, c }); } }
  draw() {
    const cv = this.cv, W = cv.clientWidth, H = cv.clientHeight, r = Math.min(2, devicePixelRatio || 1); if (!W || !this.ready || !this.place || cv.offsetParent === null) return; const w = Math.round(W * r), h = Math.round(H * r); if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; }
    const x = this.x, t = this.now(), P = this.got && !this.gone ? t - this.t0 : -1; x.setTransform(r, 0, 0, r, 0, 0); x.globalAlpha = 1; x.globalCompositeOperation = 'source-over'; x.imageSmoothingQuality = 'high';
    const back = this.gone ? 1 - cl((t - this.gone) / .3) : 1; if (this.gone && back <= 0) { this.got = null; this.gone = 0; }
    const dim = !this.got ? 0 : this.gone ? back : this.dim0 && P < OUT ? 1 - cl((t - this.dim0) / .25) : cl((P - FLASH - .05) / .25);
    this.world(x, W, H, w, h, r, t, P);
    if (dim > 0) { x.globalAlpha = dim; x.fillStyle = 'rgba(0,0,0,.74)'; x.fillRect(0, 0, W, H); if (!this.bias) { const c = document.createElement('canvas'), g = c.getContext('2d'); c.width = c.height = 12; g.drawImage(pic('stripe'), 0, 0, 12, 12); g.globalCompositeOperation = 'source-in'; g.fillStyle = '#222'; g.fillRect(0, 0, 12, 12); this.bias = x.createPattern(c, 'repeat'); } x.globalAlpha = dim * .4; x.fillStyle = this.bias; x.fillRect(0, 0, W, H); x.globalAlpha = 1;      // the game's: the place under black at 74%, with its stripes
    }
    if (this.got && (P >= FLASH || this.gone)) { x.globalAlpha = back; this.result(x, W, H, w, h, r, t, this.gone ? this.end + 1 : P - OUT, back); x.globalAlpha = 1; }
    this.add(() => { this.sp = this.sp.filter(s => t - s.t < s.l); this.sp.forEach(s => { const d = t - s.t, u = d / s.l; this.glow(s.x + s.a * d * (1 - u * .4), s.y + s.b * d * (1 - u * .4) + 90 * d * d, s.s * 3.6 * (1 - u * .5), s.c, 1 - u); }); });
    if (P >= this.end && !this.told) { this.told = true; this.tell('done'); }
  }
  world(x, W, H, w, h, r, t, P) {
    const { cx, oy, s } = this.box(), p = this.place, S = t - this.tSwitch, still = this.calm, chute = oy - 343 * s, T = P < 0 ? -1 : P;
    x.save();
    // the game goes in to 138%; here the window is wide, so less, and towards the chute
    const z = T < 0 ? 1 : key([[0, 1], [.25, 1.24], [FLASH + .2, 1.24], [FLASH + .4, 1]], T); let sx = 0; if (T > .42 && !still) { const q = (T - .42) / .0667, i = Math.floor(q); if (i < SHAKE.length - 1) sx = (SHAKE[i] + (SHAKE[i + 1] - SHAKE[i]) * (q - i)) * .8; }
    x.translate(cx + sx, chute); x.scale(z, z); x.translate(-cx, -chute);
    const bg = pic(p.bg), k = Math.max(W / 1016 * .74, H / 1344), bw = 1016 * k, bh = bg.height * bw / bg.width, by = PH ? Math.min(0, Math.max(H - bh, oy + 60 * s - bh * .86)) : p.el ? H - bh * .96 : H - bh * .9;
    for (const q of [-1, 0, 1]) { x.save(); x.translate(cx + q * (bw - 1), by); if (q) x.scale(-1, 1); x.drawImage(bg, -bw / 2, 0, bw, bh); x.restore(); }
    // ground: wide, its middle under the foot of the machine
    const g = pic(p.ground), gz = (still ? 1 : key([[0, 1.24], [.5, 1]], S)), oval = /Lgnis|GameS6|Toy/.test(p.ground), gw = (PH ? W * (oval ? 1.5 : 2.3) : oval ? W * .84 : W * 1.16) * gz, gh = gw * g.height / g.width * (oval ? .92 : 1), gm = p.el ? .4 : /Feathers/.test(p.ground) ? .3 : /Toy/.test(p.ground) ? .3 : oval ? .5 : .44; x.drawImage(g, cx - gw / 2, oy - 26 * s - gh * gm, gw, gh);
    const fz = still ? 1 : key([[0, 1.28], [.67, 1]], S), n = p.orn.length;
    for (const [name, side, mid, foot, size, sway] of p.orn) { const im = pic(name), u = s * 1.42 * size * fz, iw = im.width * u, ih = im.height * u, X = side < 0 ? iw * mid : W - iw * mid, Y = H + foot * s, a = still ? 0 : key([[0, 0], [1.77, 1], [3.15, 0], [4.5, 1], [5.97, 0]], (t + (side > 0 ? .3 : 0)) % 5.97) * sway + (S < 2.2 ? key([[0, 0], [.42, 0], [.83, 1], [1.25, 0], [1.67, .26], [2.08, 0]], S) * sway : 0);
      x.save(); x.translate(X, Y); x.rotate(-a * RAD); x.drawImage(im, -iw / 2, -ih, iw, ih); x.restore(); }
    if (NIGHT) { x.globalCompositeOperation = 'multiply'; x.fillStyle = '#5a64a6'; x.fillRect(-W, -H, W * 3, H * 3); x.globalCompositeOperation = 'source-over'; }
    // the game's two beams of light
    const b = pic('beam'), u = t % 5.97; this.add(() => { const f = s * 1.5; x.globalAlpha = key([[0, 1], [1.5, .34], [3.48, .5], [5.97, 1]], u) * (NIGHT ? .5 : .62); x.drawImage(b, cx - 760 * f + 83 * f * key([[0, 0], [3.93, 1], [5.97, 0]], u), 60 - 285 * s * (1 - cl(S / .47)), 990 * f, 1218 * f); x.globalAlpha = key([[0, 0], [1.9, .27], [5.97, 0]], u); x.drawImage(b, cx - 640 * f - 158 * f * key([[0, 0], [2.77, 1], [5.97, 0]], u), -40, 1340 * f, 1648 * f); x.globalAlpha = 1; });
    // the machine: back, capsules, front
    const m = still ? 1 : key([[0, 1.11], [.5, 1]], S); x.save(); x.translate(cx, oy); x.scale(m, m); x.translate(-cx, -oy);
    x.fillStyle = NIGHT ? 'rgba(8,10,30,.4)' : 'rgba(30,26,20,.3)'; x.beginPath(); x.ellipse(cx, oy + 14 * s, 330 * s, 62 * s, 0, 0, 7); x.fill();
    const q = n => x.drawImage(pic(n), cx - 345 * s, oy - 1260 * s, 690 * s, 1315 * s); q('back'); this.add(() => this.glow(cx, oy - 740 * s, 400 * s, p.tint || '225,235,255', NIGHT ? .3 : .16));
    const run = T >= .2 && T < OUT + 1, L = []; for (let i = 10; i > 0; i--) L.push([this.caps[10 - i], run ? `qiu_${String(i).padStart(2, '0')}` : `shock_${String(i).padStart(2, '0')}`, still ? 9 : run ? (T - .2) * 1.15 : t - this.tShake, cx, oy - 28 * s, s * .94]);
    x.save(); x.setTransform(1, 0, 0, 1, 0, 0); const caps = this.C.draw(L, w, h, r); x.restore(); x.drawImage(caps, 0, 0, W, H); q('front');
    if (NIGHT) this.add(() => { this.glow(cx, oy - 700 * s, 520 * s, '150,170,255', .14); [[-226, 432], [-131, 426], [131, 426], [226, 432]].forEach(([a, c]) => this.glow(cx + a * s, oy - c * s, 46 * s, '120,240,255', .5)); });
    x.restore();
    this.add(() => this.mote.forEach(e => { const y = 1 - ((e.y + t * e.v) % 1); this.glow(W * (.18 + e.x * .64) + Math.sin(t * .7 + e.p) * 16, y * H, e.s * 2.6, p.tint || '255,250,225', Math.sin(y * Math.PI) * (.4 + .3 * Math.sin(t * 2 + e.p))); }));
    // light gathers in the chute, then flashes
    if (T > .9 && T < FLASH + .7) this.add(() => { const g = cl((T - .9) / (FLASH - .9)), c = p.tint || '190,225,255'; if (T < FLASH) { this.glow(cx, chute, (60 + 170 * g) * s, c, g * .9); this.glow(cx, chute, 60 * s, '255,255,255', g); for (let i = 0; i < 16; i++) { const v = (T * 1.5 + i * .37) % 1, a = i * 2.4 + v * 1.4, R = (1 - v) * 330 * s; this.star(cx + Math.cos(a) * R, chute + Math.sin(a) * R, 40 * s * (1 + v), v * g, a); } }
      else { const f = T - FLASH; this.star(cx, chute, 345 * s * key([[0, .95], [.05, 2.95], [.533, 3.21]], f), 1 - cl(f / .533), 1.16 * (1 - cl(f / .25))); this.glow(cx, chute, 350 * s * key([[0, 1.31], [.05, 5.02], [.533, 7.95]], f), '255,255,255', .9 * (1 - cl(f / .533))); } });
    x.restore();
    const black = still ? 0 : .9 * (1 - cl(S)); if (black > 0) { x.fillStyle = `rgba(10,11,22,${black})`; x.fillRect(0, 0, W, H); }
  }
  // a relic's shard: the game's cut-out of its picture with the rim on it
  shard(g) { const S = this.sh = this.sh || {}, n = this.sheet + g.at; if (!S[n]) { const c = S[n] = document.createElement('canvas'), q = c.getContext('2d'); c.width = c.height = 136; q.drawImage(pic('piece'), 6, 5.5, 124, 121); q.globalCompositeOperation = 'source-in'; q.fillStyle = `rgba(${TINT[g.q]},.42)`; q.fillRect(0, 0, 136, 136);
    const a = document.createElement('canvas'), p = a.getContext('2d'); a.width = a.height = 136; p.drawImage(pic('piece'), 6, 5.5, 124, 121); p.globalCompositeOperation = 'source-in'; p.drawImage(pic(this.sheet), g.at % D.cols * D.cell, Math.floor(g.at / D.cols) * D.cell, D.cell, D.cell, -2, -4, 140, 140); q.globalCompositeOperation = 'source-over'; q.drawImage(a, 0, 0); q.drawImage(pic('piecerim'), 3, 3.5, 130, 127); } return S[n]; }
  // a phone: ten in two columns, a hundred in eight
  tall(W, H) { const n = this.got.length, y0 = 26, h = H - y0 - 92; if (n === 1) return [[W / 2, y0 + h * .46, .86]]; const C = n > 10 ? W > 480 ? 12 : 8 : W > 480 ? 5 : 2, R = Math.ceil(n / C), dx = Math.min((W - 20) / C, n > 10 ? 64 : 190), dy = Math.min(h / R, n > 10 ? 62 : 142), k = n > 10 ? Math.min(dx, dy) / 235 : Math.min(.42, dy / 340);
    return this.got.map((_, i) => [W / 2 + (i % C - (C - 1) / 2) * dx, y0 + h / 2 + (Math.floor(i / C) - (R - 1) / 2) * dy - (n > 10 ? 0 : 18), k]); }
  spots(W, H) { if (PH) return this.tall(W, H); const n = this.got.length; if (n === 1) return [[W / 2, H * .5, 1]]; if (n > 10) { const C = 20, R = Math.ceil(n / C), dx = Math.min((W - 90) / C, 72), dy = Math.min((H - 300) / R, 98); return this.got.map((_, i) => [W / 2 + (i % C - (C - 1) / 2) * dx, H * .515 + (Math.floor(i / C) - (R - 1) / 2) * dy, dx / 290]); } const dx = Math.min(232, W * .155); return this.got.map((_, i) => [W / 2 + (i % 5 - 2) * dx, i < 5 ? H * .335 : H * .655, .58]); }
  result(x, W, H, w, h, r, t, T, back) {
    const { cx, oy, s } = this.box(), spots = this.spots(W, H), one = this.got.length === 1, many = this.got.length > 10, L = [], face = this.gone;
    this.got.forEach((g, i) => { const [X, Y, k] = spots[i], open = T - SPIN - i * this.gap, big = g.whole ? { Blue: 1, Purple: 1.15, Orange: 1.4, Gold: 1.6 }[g.q] : .7, d = T - i * this.lag; g.X = X; g.Y = Y; g.k = k; g.o = open; if (d < 0) return;
      const u = 1 - (1 - cl(d / .42)) ** 3, px = cx + (X - cx) * u, py = oy - 343 * s + (Y - oy + 343 * s) * u - Math.sin(u * Math.PI) * 70, z = k * (.25 + .75 * u);
      // the light behind a capsule already hints at what is in it
      if (!face && open < POP) this.add(() => this.glow(px, py, 210 * z, TINT[g.q], (.25 + .5 * cl(open / POP)) * u));
      if (open < OPEN && !face) L.push([g.look, open < 0 ? 'obtain_02' : 'obtain_03', open < 0 ? d : open, px, py + 81 * z * .9, z * .9]);
      if (open > POP) { const p = open - POP; if (many && !g.whole && p > .45) return; if (!g.hit) { g.hit = true; if (this.got && T < this.end - OUT && (!many || g.whole && big > 1.3)) this.burst(X, Y, TINT[g.q], Math.round((g.whole ? 26 : 8) * big), 460 * k * big); }
        this.add(() => { if (p < .45) { this.glow(X, Y, 170 * k * (1 + p * 3.4) * big, TINT[g.q], 1 - p / .45); x.strokeStyle = `rgba(${TINT[g.q]},${.9 * (1 - p / .45)})`; x.lineWidth = 5 * k * (1 - p / .45); x.beginPath(); x.arc(X, Y, 90 * k * (1 + p * 4) * big, 0, 7); x.stroke(); }
          if (g.whole) { const a = cl(p / .3); this.glow(X, Y, 200 * k * (1 + .05 * Math.sin(t * 2 + i)), TINT[g.q], .62 * a); if (many && big < 1.3) return; const f = this.flare(g.q), z = (one ? 860 : 700) * k * (big > 1.3 ? 1.1 : .92) * key([[0, 1.21], [.45, 1]], p); x.save(); x.globalAlpha *= a * (big > 1.3 ? .95 : .7); x.translate(X, Y); x.rotate(Math.sin(t * .35 + i) * .05); x.drawImage(f, -z / 2, -z * .4455, z, z * f.height / f.width); x.restore(); } else this.glow(X, Y, 130 * k, TINT[g.q], .22); }); } });
    if (L.length) x.drawImage(this.C.draw(L, w, h, r), 0, 0, W, H);
    const sheet = pic(this.sheet);
    if (!sheet.on) return; const chip = (t, X, y, F, c = '#2a2a2a', k = '#f4f4f0') => { x.font = `800 ${F}px 'M PLUS Rounded 1c',sans-serif`; const q = x.measureText(t).width + F * 1.1; x.fillStyle = c; x.beginPath(); x.roundRect(X - q / 2, y, q, F * 1.45, F * .73); x.fill(); x.fillStyle = k; x.fillText(t, X, y + F * 1.09); };
    this.got.forEach((g, i) => { const p = g.o - POP; if (p < 0) return; const e = key([[0, .43], [.13, 1.21], [.26, 1]], p), a = cl(p / .16), v = g.flip ? cl((p - .75) / .3) : 0, piece = v > .5 ? g.whole : !g.whole, z = (piece ? one ? 196 : many ? 200 : 178 : 208) * g.k * e * (g.flip ? 1 - .55 * Math.sin(v * Math.PI) : 1), n = piece ? g.n5 : 0;
      x.textAlign = 'center'; x.textBaseline = 'alphabetic'; x.globalAlpha = a * back;
      // what reaches a star shows as the relic with its stars, the rest as shards
      if (v > 0 && v < 1) this.add(() => this.glow(g.X, g.Y, 190 * g.k * (.6 + v), '255,255,255', Math.sin(v * Math.PI) * .9));
      if (piece) x.drawImage(this.shard(g), g.X - z / 2, g.Y - z / 2, z, z); else x.drawImage(sheet, g.at % D.cols * D.cell, Math.floor(g.at / D.cols) * D.cell, D.cell, D.cell, g.X - z / 2, g.Y - z / 2, z, z);
      if (n) chip('\u00d7' + n, g.X, g.Y + z * .36, one ? 20 : many ? 12.5 : 15);
      const late = p - (g.flip ? 1.05 : .6);
      if (!piece && g.star > 0 && late > 0) { const im = pic('rstar'), q = one ? 40 : many ? 15 : Math.min(26, z * .21), y = g.Y + z * (many ? .42 : .44); x.globalAlpha = cl(late / .12) * back;
        if (many) { x.font = "800 12.5px 'M PLUS Rounded 1c',sans-serif"; x.fillStyle = '#2a2a2a'; x.beginPath(); x.roundRect(g.X - 15, y - 9, 30, 18, 9); x.fill(); x.fillStyle = '#ffe27a'; x.fillText(g.star, g.X + 7, y + 4.5); if (im.on) x.drawImage(im, g.X - 13, y - q / 2, q, q); }
        else if (im.on) for (let j = 0; j < g.star; j++) { const w = q * key([[0, .2], [.12, 1.45], [.24, 1]], late - j * .07); if (late > j * .07) x.drawImage(im, g.X + (j - (g.star - 1) / 2) * q * .92 - w / 2, y - w / 2, w, w); } }
      x.globalAlpha = cl(late / .2) * back; if (g.fresh) chip('New', g.X + (one ? 78 : many ? 17 : PH && g.k < .37 ? 56 : 44), g.Y - (one ? 92 : many ? 32 : PH && g.k < .37 ? 20 : 56), one ? 16 : many ? 10 : 12.5, '#e4e793', '#2a2a2a');
      if (many) return; const under = g.Y + (one ? 164 : PH ? 64 * g.k + 39 : 92);
      x.fillStyle = SOFT[g.q]; x.font = one ? "900 30px 'M PLUS Rounded 1c',sans-serif" : `700 ${g.whole ? 17 : 15}px 'Asap Condensed',sans-serif`; x.fillText(g.n, g.X, under);
      if (one || !piece && (!PH || g.k > .36)) { x.fillStyle = '#d5d8e6'; x.font = `600 ${one ? 17 : 14}px 'Asap Condensed',sans-serif`; x.fillText(QN[g.q] + (g.el && g.el !== 'None' && one ? `, ${g.el}` : ''), g.X, under + (one ? 28 : 19)); }
      // shards: the stars you have and how far the next one is
      if (piece) { const F = one ? 19 : 14, y = under + (one ? 62 : 19), im = pic('rstar'), k = Math.max(0, g.star), z = F * 1.15, s = g.need ? `${g.left}/${g.need}` : ''; x.font = `700 ${F}px 'Asap Condensed',sans-serif`; x.fillStyle = '#ffe27a'; const w = k * z * .9 + (s ? x.measureText(s).width + (k ? 5 : 0) : 0); let X = g.X - w / 2; if (im.on) for (let j = 0; j < k; j++, X += z * .9) x.drawImage(im, X, y - F * .36 - z / 2, z, z); x.textAlign = 'left'; x.fillText(s, X + (k ? 5 : 0), y); x.textAlign = 'center'; } });
  }
}

const view = (() => { try { return JSON.parse(localStorage.getItem('sxs.view')) || {}; } catch { return {}; } })(), isles = [...new Set(D.pools.map(p => p[0]))];
let isl = Number.isInteger(view.isl) && isles[view.isl] ? view.isl : 1, pool = D.pools.findIndex(p => p[0] === isles[isl]), badge = 0, busy = false, last = null, draws = 0, got = {};
const B = () => BADGES[badge], inPool = () => D.pools[pool][2].filter(x => !B().e || D.relics[x][2] === B().e);
// what a badge can give here: [whole, rarity, chance]; a rarity the pool does not hold goes to the rest
const table = () => { const ids = inPool(), out = []; for (const kind of ['Treasure', 'TreasurePiece']) for (const [q, v] of Object.entries(D.badges[B().k][kind] || {})) if (v && ids.some(x => D.relics[x][1] === q)) out.push([kind === 'Treasure', q, v]); const t = out.reduce((a, o) => a + o[2], 0); out.forEach(o => o[2] /= t); return out; };
const roll = T => { let r = Math.random(), o = T[T.length - 1]; for (const e of T) if ((r -= e[2]) < 0) { o = e; break; } const ids = inPool().filter(x => D.relics[x][1] === o[1]), id = ids[Math.floor(Math.random() * ids.length)], [n, q, el] = D.relics[id]; return { id, n, q, el, whole: o[0], at: D.pools[pool][2].indexOf(id), look: `${CAP[q]}${o[0] && D.rune[el] || 6}` }; };
// everything you draw goes straight into stars here: shards and second copies count alike, as many as the game asks per star
const STEPS = [1, 2, 4, 7, 11, 16], stars = (q, n) => STEPS.filter(s => n >= s * D.again[q]).length - 1;
const pc = v => v >= .1 ? Math.round(v * 100) + '%' : (v * 100).toFixed(1) + '%';
const ETINT = { Fire: '255,150,110', Water: '130,205,255', Wind: '150,255,215', Light: '255,235,160', Dark: '205,150,255' };
const scene = new Scene($('#scene'), m => { if (m === 'done') { last.forEach(g => { got[g.id] = (got[g.id] || 0) + g.n5; }); draws += last.length; busy = false; ui(); } else ui(); });
if (PH) { const m = () => scene.foot = scene.cv.clientHeight - $('#left').offsetTop - $('#cards').offsetTop + 22; m(); addEventListener('phonefit', () => requestAnimationFrame(m)); }
const place = () => { const e = B().e; if (e) return { bg: 'Bg' + e, ground: `Img${e}Forest`, orn: [], el: e, tint: ETINT[e] }; const [bg, ground, orn] = D.isl[isles[isl]]; return { bg, ground, orn }; };
const look = () => { scene.show(place(), MIX[B().q || 'el'], B().e ? D.rune[B().e] : 6); pic('pool' + pool); };
function ui() {
  $('#isl').innerHTML = isles.map((n, i) => `<button class="ic${i === isl ? ' on' : ''}" data-isl="${i}" title="${n}" aria-label="${n}" aria-pressed="${i === isl}"><i class="im" style="background-image:url(${AT(`isl${i}`)})"></i>${PH || i === isl ? `<span>${n}</span>` : ''}</button>`).join('');
  $('#sets').innerHTML = D.pools.map((p, i) => p[0] === isles[isl] ? `<button class="${i === pool ? 'on' : ''}" data-pool="${i}" aria-pressed="${i === pool}">${p[1]}</button>` : '').join('');
  document.querySelectorAll('[data-badge]').forEach((b, i) => { const on = +b.dataset.badge === badge; b.classList.toggle('on', on); b.setAttribute('aria-pressed', on); });
  const T = table(), of = (w, q) => { const o = T.find(x => x[0] === w && x[1] === q); return o ? pc(o[2]) : ''; }, sh = T.some(o => !o[0]);
  $('#odds').innerHTML = `<div class="oh"><span></span><b>Relic</b>${sh ? `<b>Shards \u00d7${D.drop[B().k]}</b>` : ''}</div>` + Q.filter(q => T.some(o => o[1] === q)).map(q => `<div><img src="${AT(`cap${CAP[q]}`)}" alt=""><span style="color:${SOFT[q]}">${QN[q]}</span><b>${of(true, q)}</b>${sh ? `<b>${of(false, q)}</b>` : ''}</div>`).join('');
  const after = !!(scene.got && !scene.gone && scene.told), hide = busy || after; document.querySelectorAll('.gof').forEach(x => x.classList.toggle('off', hide)); $('#left').classList.toggle('off', hide); $('#odds').classList.toggle('off', hide); $('#go').classList.toggle('off', busy); $('#close').hidden = !after;
  const [item, c] = D.cost[B().k]; document.querySelectorAll('[data-n]').forEach(b => { b.innerHTML = `Draw ${b.dataset.n}<small><img src="${AT(`badge${item}`)}" alt="badges">${(b.dataset.n * c).toLocaleString('en-US')}</small>`; b.disabled = !T.length; }); $('#inside').textContent = PH ? draws ? 'Results' : 'Odds' : draws ? `Results, ${draws} draw${draws > 1 ? 's' : ''}` : "What's inside"; if (PH) $('#where').innerHTML = `<i class="im" style="background-image:url(${AT('isl' + isl)})"></i>${isles[isl]}`;
}
const panel = () => { const ids = D.pools[pool][2], n = k => got[k] || 0;
  $('#rows').innerHTML = Q.map(q => { const L = ids.filter(x => D.relics[x][1] === q).sort((a, b) => D.relics[a][0] < D.relics[b][0] ? -1 : 1), w = L.filter(x => stars(q, n(x)) >= 0).length, s = L.reduce((a, x) => a + Math.max(0, stars(q, n(x))), 0); if (!L.length) return '';
    return `<div class="gr"><b><img src="${AT(`cap${CAP[q]}`)}" alt="">${QN[q]}</b><div>${L.map(x => { const i = ids.indexOf(x), st = stars(q, n(x)), hit = st >= 0; return `<span class="gk${draws && !hit ? ' no' : ''}" title="${D.relics[x][0]}, ${D.relics[x][2]}${st > 0 ? `, ${st} star${st > 1 ? 's' : ''}` : ''}${n(x) && st < 5 ? `, ${n(x)} of ${STEPS[st + 1] * D.again[q]} shards for ${st < 0 ? 'the relic' : `${st + 1} star${st ? 's' : ''}`}` : ''}"><i style="background-image:url(${AT(`pool${pool}`)});background-size:${D.cols * 100}% auto;background-position:${i % D.cols * 100 / (D.cols - 1)}% ${Math.floor(i / D.cols) * 100 / Math.max(1, Math.ceil(ids.length / D.cols) - 1)}%"></i>${st > 0 ? `<u class="s">${st}</u>` : st < 0 && n(x) ? `<u class="p">${n(x)}/${D.again[q]}</u>` : ''}</span>`; }).join('')}</div><em>${draws ? `${w} relic${w === 1 ? '' : 's'}${s ? `${PH ? ', ' : '<br>'}${s} star${s === 1 ? '' : 's'}` : ''}` : L.length}</em></div>`; }).join('');
  $('#ph').textContent = D.pools[pool][1]; $('#again').hidden = !draws; $('#panel').hidden = false; $('#shut').focus(); };
$('#cards').innerHTML = BADGES.slice(0, 4).map((b, i) => `<button data-badge="${i}" class="cd" aria-label="${QN[b.q]} badge"><img src="${AT(`card_${b.q.toLowerCase()}`)}" alt=""><span>${QN[b.q]}</span></button>`).join('');
$('#els').innerHTML = BADGES.slice(4).map((b, i) => `<button data-badge="${i + 4}" class="st" title="${b.e} badge" aria-label="${b.e} badge"><i style="background-image:url(${AT(`el${b.e}`)})"></i><i style="background-image:url(${AT(`on${b.e}`)})"></i></button>`).join('');
const wipe = () => { draws = 0; got = {}; };
addEventListener('click', e => {
  if (e.target.id === 'scene') { const q = e.target.getBoundingClientRect(), z = e.target.clientWidth / q.width; return scene.click((e.clientX - q.left) * z, (e.clientY - q.top) * z); }
  if (e.target.id === 'panel' || e.target.closest('#shut')) { $('#panel').hidden = true; return; }
  const b = e.target.closest('button'); if (!b) return; if (PH && b.id === 'where') return busy ? 0 : $('#pick').hidden = false; if (PH && b.id === 'pickx') return $('#pick').hidden = true; if (PH && b.dataset.isl) $('#pick').hidden = true; if (b.id === 'inside') return busy ? 0 : panel(); if (b.id === 'again') { wipe(); ui(); return panel(); } if (b.id === 'close') return scene.shut(); if (busy) return;
  if (b.dataset.n) { const T = table(); if (!T.length) return; const sum = { ...got }, L = Array.from({ length: +b.dataset.n }, () => { const g = roll(T), was = stars(g.q, sum[g.id] || 0); g.n5 = g.whole ? D.again[g.q] : D.drop[B().k]; sum[g.id] = (sum[g.id] || 0) + g.n5; g.star = stars(g.q, sum[g.id]); g.left = sum[g.id] - (g.star < 0 ? 0 : STEPS[g.star] * D.again[g.q]); g.need = g.star < 5 ? (STEPS[g.star + 1] - (g.star < 0 ? 0 : STEPS[g.star])) * D.again[g.q] : 0; g.fresh = was < 0 && g.star >= 0; g.flip = g.whole === (g.star === was); return g; }); if (scene.pull(L, 'pool' + pool)) { last = L; busy = true; ui(); } return; }
  if (b.dataset.isl) { isl = +b.dataset.isl; pool = D.pools.findIndex(p => p[0] === isles[isl]); wipe(); } else if (b.dataset.pool) { pool = +b.dataset.pool; wipe(); } else if (b.dataset.badge) badge = +b.dataset.badge; else return;
  scene.shut(); ui(); look();
});
addEventListener('keydown', e => { if (e.key === 'Escape') { if (PH && !$('#pick').hidden) $('#pick').hidden = true; else if (!$('#panel').hidden) $('#panel').hidden = true; else scene.shut(); } });
ui(); look(); window.GACHA = scene;
})();
