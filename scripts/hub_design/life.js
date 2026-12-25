// Your character at home. Spots, floors, the ladder and which activity plays where come from the game's own home files.
// the picture at home: screen pixels per rig unit, where the feet are in it, and how much sharper than the screen it is drawn
const HU = .4 * 1440 / 4300, HX = @HX, HY = @HY, HB = 2.5;
const LX = w => (w + 26.1) * 33.488, LY2 = w => ((21.95 - w) * 100 - 1212) * .33488;
const FLR = { o: [[-15.97, -4.53], [-9.19, -5.17], [-6.19, -5.29], [-2.52, -5.34], [3.81, -5.21], [4.64, -5.21]], 1: [[7.05, -5.12], [13.6, -5.12]], 2: [[7.18, -2.1], [13.4, -2.1]], 3: [[6.85, 1.045], [10.03, 1.045]] };
const GND = (f, x) => { const p = FLR[f]; for (let i = 1; i < p.length; i++) if (x <= p[i][0]) return p[i - 1][1] + (p[i][1] - p[i - 1][1]) * (x - p[i - 1][0]) / (p[i][0] - p[i - 1][0]); return p[p.length - 1][1]; };
const WAY = [['o', 4.64, '1', 7.05, 'door'], ['1', 9.563, '2', 9.563, 'climb'], ['2', 10.52, '3', 9.6, 'door']], ORD = ['o', '1', '2', '3'];
// key: floor, where you walk to, where the pose sits, clip, what stands in front, name, weight by day, weight by night
const ACT = {
  sleep: ['2', 8.49, 8.274, -1.681, 'sleep1', 'Bed', 'Sleeping', 0, 4], bed: ['2', 8.49, 8.595, -1.575, 'sit1', '', 'Sitting on the bed', 1, 0], read: ['2', 12.19, 12.197, -1.48, 'read2', 'Desk', 'Reading', 2, 1],
  dust: ['2', 10.5, 10.495, -2.1, 'sweep2', '', 'Dusting', 1, 0], stars: ['3', 8.28, 8.278, 1.01, 'telescope1', '', 'Watching the stars', 0, 4], eat: ['1', 11.74, 11.74, -4.363, 'eat1', 'DiningTable', 'Having a drink', 2, 1],
  cook: ['1', 12.45, 12.756, -4.772, 'cook2', '', 'Cooking', 2, 1], sweep: ['1', 10.6, 10.6, -5.107, 'sweep1', '', 'Sweeping', 1, 0], chest: ['1', 8.99, 8.987, -5.12, 'idle1', '', 'At your chest', 0, 0],
  tree: ['o', -6.39, -6.386, -5.177, 'observeTree1', '', 'Looking at the tree', 1, 0], sit: ['o', -5.69, -5.69, -4.971, 'fan2', '', 'Resting under the tree', 2, 0], lie: ['o', -5.69, -5.69, -4.971, 'fan3', '', 'Lying under the tree', 1, 0],
  rope: ['o', -3.26, -3.258, -5.391, 'workingOut3', '', 'Skipping rope', 2, 0], cart: ['o', -7.7, -7.7, -5.25, 'idle1', '', 'At the Cart', 0, 0], statue: ['o', -3.0, -3.0, -5.33, 'observeTree1', '', 'At the Goddess Statue', 0, 0],
  gacha: ['o', -.35, -.35, -5.29, 'idle1', '', 'At the Aeonic Gacha', 0, 0], shop: ['o', 2.4, 2.4, -5.24, 'idle1', '', 'At the Vendor Booth', 0, 0], ship: ['o', -14.2, -14.2, -4.7, 'idle1', '', 'Waiting for the airship', 0, 0], owl: ['3', 7.1, 7.1, 1.045, 'idle1', '', 'Up by the owl', 0, 0] };
// tapping a thing sends you there
const GOTO = { 'Arborisfatum': 'sit', 'Astral Destiny': 'stars', 'Owl': 'owl', 'Workbench': 'read', 'Alchemy Pot': 'cook', 'Telephone': 'eat', 'Storage Chest': 'chest', 'Cart': 'cart', 'Goddess Statue': 'statue', 'Aeonic Gacha': 'gacha', 'Vendor Booth': 'shop', 'Airship': 'ship' };
window.__ACT = ACT;
const HIGH = k => { const a = ACT[k]; return a[3] - GND(a[0], a[1]) > .15; };
class Life {
  // wear: the outfit you have on (you.js)
  constructor(el, night0, wear) { this.el = el; this.night0 = night0; this.wear = wear; this.cv = el.children[0]; this.hit = el.children[1]; this.fig = new Figure(this.cv, HU * HB, HX * HB, HY * HB); this.ct = 0; this.mx = 1; this.lit = -1; this.hw = el.closest('.hw'); this.fr = Object.fromEntries([...this.hw.querySelectorAll('.lfr')].map(e => [e.dataset.k, e])); this.still = matchMedia('(prefers-reduced-motion:reduce)').matches; this.q = []; this.last = '';
    this.tap = e => { const a = e.target.closest('.ob a'); if (!a || (!this.quiet && a.getAttribute('href') !== '#')) return; e.preventDefault(); const n = (a.getAttribute('aria-label') || '').split(':')[0]; const k = n === 'Bed' ? (this.night() ? 'sleep' : 'bed') : GOTO[n]; if (k) this.go(k, true); };
    this.hw.addEventListener('click', this.tap); this.be(this.night() ? 'stars' : 'cook'); this.loop = this.loop.bind(this); this.raf = requestAnimationFrame(this.loop); }
  stop() { cancelAnimationFrame(this.raf); this.fig.free(); this.hw.removeEventListener('click', this.tap); }
  night() { const c = this.hw.parentElement.querySelector('#nt'); return !!this.night0 !== !!(c && c.checked); }
  show(clip, wx, wy, flip, front) { this.clip = clip; this.x = wx; this.y = wy; if (flip !== undefined) this.flip = flip; for (const k in this.fr) this.fr[k].style.visibility = k === front ? 'visible' : 'hidden'; }
  be(k) { const a = ACT[k]; this.act = k; this.f = a[0]; this.at = a[1]; this.show(a[4], a[2], a[3], k === 'stars', a[5]); this.until = performance.now() + (14 + Math.random() * 10) * 1000; this.q = []; }
  pick() { const n = this.night(), L = Object.entries(ACT).filter(([k, a]) => k !== this.act && a[n ? 8 : 7]); let r = Math.random() * L.reduce((s, [, a]) => s + a[n ? 8 : 7], 0); for (const [k, a] of L) if ((r -= a[n ? 8 : 7]) <= 0) return k; return L[0][0]; }
  // the steps to a spot: walk, climb, go through a door, and a short fade to sit, lie or stand up (the game fades there too)
  way(f, x, k) { const a = ACT[k], q = [], to = ORD.indexOf(a[0]); while (ORD.indexOf(f) !== to) { const i = ORD.indexOf(f), up = to > i, w = WAY[up ? i : i - 1], [fx, nf, nx] = up ? [w[1], w[2], w[3]] : [w[3], w[0], w[1]]; q.push(['walk', f, x, fx], [w[4], f, fx, nf, nx]); f = nf; x = nx; }
    q.push(['walk', f, x, a[1]]); if (HIGH(k)) q.push(['hop', f, a[1], f, a[2], GND(f, a[1]), a[3], k]); q.push(['be', k]); return q; }
  off(k) { const a = ACT[k]; return HIGH(k) ? [['hop', a[0], a[2], a[0], a[1], a[3], GND(a[0], a[1]), '']] : []; }
  go(k, fast) { if (k === this.act) return; if (k === 'sleep') { const w = this.wear(); dress(w.g, inBed(w)); } if (this.still) return this.be(k); const c = this.q[0]; this.v = fast ? 3.2 : 1.5; this.sx = null;
    if (!c) this.q = [...this.off(this.act), ...this.way(this.f, this.at, k)];
    else if (c[0] === 'be') this.q = [...this.off(c[1]), ...this.way(ACT[c[1]][0], ACT[c[1]][1], k)];
    else if (c[0] === 'walk') this.q = this.way(this.f, this.x, k);
    else this.q = [c, ...(c[7] ? this.off(c[7]) : []), ...this.way(c[3], c[7] ? ACT[c[7]][1] : c[4], k)];      // finish the ladder, door or chair first
    this.act = k; }
  loop(t) { const dt = Math.max(0, Math.min(.05, (t - (this.pt || t)) / 1000)); this.pt = t; const s = this.q[0];
    if (!s) { if (t > this.until && !this.still) this.go(this.pick()); }
    else if (s[0] === 'be') this.be(s[1]);
    else if (s[0] === 'walk') { if (this.sx == null) { this.sx = s[2]; this.f = s[1]; this.clip = 'walk1'; } const d = s[3] - this.sx, m = this.v * dt; if (Math.abs(d) <= m) { this.sx = null; this.x = s[3]; this.y = GND(s[1], s[3]); this.at = s[3]; this.q.shift(); } else { this.sx += Math.sign(d) * m; this.flip = d < 0; this.x = this.sx; this.at = this.x; this.y = GND(s[1], this.x); } }
    else { this.k = (this.k || 0) + dt / (s[0] === 'climb' ? 2.4 / Math.max(1, this.v / 2) : .7); const hop = s[0] === 'hop', y0 = hop ? s[5] : GND(s[1], s[2]), y1 = hop ? s[6] : GND(s[3], s[4]); if (s[0] === 'climb') { this.clip = 'climbStairs1'; this.flip = false; this.x = s[2]; this.y = y0 + (y1 - y0) * Math.min(1, this.k); } else { const h = this.k < .5; if (hop && !h) { const a = ACT[s[7]]; if (a) this.show(a[4], a[2], a[3], s[7] === 'stars', a[5]); else this.show('idle1', s[4], s[6], this.flip, ''); } else if (!hop) this.clip = 'walk1'; this.x = h ? s[2] : s[4]; this.y = h ? y0 : y1; this.el.style.opacity = Math.abs(1 - 2 * this.k).toFixed(2); } if (this.k >= 1) { this.k = 0; this.el.style.opacity = 1; this.f = s[3]; this.x = s[4]; if (!s[7]) this.at = s[4]; this.q.shift(); } }
    if (!this.quiet) this.draw(dt, t);
    this.raf = requestAnimationFrame(this.loop); }
  // the picture: drawn anew on every screen frame, gliding from one pose into the next
  draw(dt, t) { const F = this.fig, who = this.wear(), faded = +(this.el.style.opacity || 1) < .5; if (this.clip !== this.was) { if (this.was && F.you && F.you.A && !faded && !this.still) { F.you.keep(); this.mx = 0; } else this.mx = 1; this.was = this.clip; this.ct = 0; }
    this.mx = Math.min(1, this.mx + dt / .16); const d = F.dur(this.clip); if (!this.still) this.ct = (this.ct + dt * (this.clip === 'walk1' ? Math.min(1.6, this.v / 1.5) : 1)) % d;
    const n = this.night() ? 1 : 0; this.lit = this.lit < 0 ? n : this.lit + Math.sign(n - this.lit) * Math.min(Math.abs(n - this.lit), dt / .5); const h = this.el.matches(':hover,:focus-visible') ? 1.12 : 1; F.tint = [.6, .66, .9].map(v => h * (1 + (v - 1) * this.lit));
    this.el.style.transform = `translate(${LX(this.x).toFixed(2)}px,${LY2(this.y).toFixed(2)}px)`; const b0 = F.box; F.frame({ who, clip: this.clip, t: this.ct, tw: this.still ? 0 : t / 1000, flip: this.flip, mix: this.mx * this.mx * (3 - 2 * this.mx) });
    if (F.box && F.box !== b0 || this.fl !== this.flip) { this.fl = this.flip; const b = F.box; if (b) { const z = this.hit.style; z.left = b[0] / HB - HX + 'px'; z.top = b[1] / HB - HY + 'px'; z.width = (b[2] - b[0]) / HB + 'px'; z.height = (b[3] - b[1]) / HB + 'px'; } } }
}
// your main pet, moved by its own rig. Young form and size as the game shows it at home: 1.33 x 0.14 of a rig unit where you are 0.4
const PU = HU * .1862 / .4, PB = 3, PX = 40, PY = 66;
class PetFigure extends Figure {
  constructor(cv) { super(cv, PU * PB, PX * PB, PY * PB, 1024); }
  be(id) { if (this.id === id) return; this.id = id; const J = this.J = PETRIG[id]; this.pet = new Rig(J); this.pic = null; this.edge = null; const im = new Image(); im.src = J.im; im.decode().then(() => { if (this.id === id) this.pic = im; }, () => {}); }
  paint(clip, t, mix, flip, sy) { if (!this.pic || !this.begin()) return; const s = this.s; this.pet.pose(clip, t, mix); this.use(this.id, this.pic); this.pet.draw('w', [flip ? -s : s, 0, 0, -s, this.ox, this.oy], this.b, this.tint); if (!this.edge) { const v = this.b.v, e = this.edge = [1e9, 1e9, -1e9, -1e9]; for (let i = 0; i < this.b.n * 8; i += 8) { e[0] = Math.min(e[0], v[i]); e[2] = Math.max(e[2], v[i]); e[1] = Math.min(e[1], v[i + 1]); e[3] = Math.max(e[3], v[i + 1]); } } this.flush(); this.end(); }
}
// It keeps you company, in the yard and in the house: it runs along when you walk, comes after you through a door or up the ladder, potters about near you, and sleeps when you sleep
class Stroller {
  constructor(el, you, which) { this.el = el; this.you = you; this.which = which; this.cv = el.querySelector('canvas'); this.hit = el.querySelector('i'); this.fig = new PetFigure(this.cv); this.f = 'o'; this.x = -1.2; this.side = -1; this.gap = 1.5; this.wait = 6; this.h = 0; this.ct = 0; this.mx = 1; this.v = 0; this.turn = 1; this.o = 1; this.still = matchMedia('(prefers-reduced-motion:reduce)').matches; this.tap = () => { this.cheer = 1.35; el.classList.add('hi'); }; el.addEventListener('click', this.tap); this.first = true; this.loop = this.loop.bind(this); this.raf = requestAnimationFrame(this.loop); }
  stop() { cancelAnimationFrame(this.raf); this.fig.free(); this.el.removeEventListener('click', this.tap); }
  // where it wants to be on this floor: by your side, on the other side when a wall is in the way
  spot(f, x) { const p = FLR[f], lo = p[0][0] + (f === 'o' ? 3 : .55), hi = p[p.length - 1][0] - .55, c = q => Math.max(lo, Math.min(hi, q)); let a = c(x + this.side * this.gap); if (Math.abs(a - x) < .9) { this.side = -this.side; a = c(x + this.side * this.gap); } return a; }
  loop(t) { this.raf = requestAnimationFrame(this.loop); const dt = Math.max(0, Math.min(.05, (t - (this.pt || t)) / 1000)); this.pt = t; const L = this.you(); if (!L || L.x == null) return; const id = this.which(); if (this.fig.id !== id) { this.fig.be(id); this.was = ''; } const J = this.fig.J, fly = J.fly, q = L.q[0], thru = q && !['walk', 'be'].includes(q[0]), f = L.f === '3' && !fly ? '2' : L.f, asleep = L.clip === 'sleep1';
    if (this.first) { this.first = false; this.f = f; this.x = this.spot(f, L.x); }
    // through a door it fades out and in, as in the game
    if (f !== this.f && !thru && !this.still) { this.o -= dt / .3; if (this.o <= 0) { this.o = 0; this.f = f; this.side = L.x > this.x ? -1 : 1; this.x = this.spot(f, L.x); } } else if (f !== this.f && this.still) { this.f = f; this.x = this.spot(f, L.x); } else this.o = Math.min(1, this.o + dt / .3);
    const same = f === this.f, out = same && q && q[0] === 'walk'; if (out) { this.gap = 1.3; this.side = L.flip ? 1 : -1; } else if (!asleep && (this.wait -= dt) <= 0) { this.wait = 7 + Math.random() * 9; this.side = Math.random() < .5 ? -1 : 1; this.gap = 1.1 + Math.random() * (this.f === 'o' ? 3.4 : 1.3); }
    const to = this.spot(same ? f : this.f, same ? L.x : this.x + 2 * this.side), d = same ? to - this.x : 0, go = !this.still && Math.abs(d) > (this.v ? .04 : .3), v = go ? out ? Math.max(1.7, (L.v || 1.5) * 1.12) : 1.5 : 0; this.v = v;
    if (v) { this.x += Math.sign(d) * Math.min(Math.abs(d), v * dt); this.turn = Math.sign(d); } else if (same && !this.still && !asleep && Math.abs(L.x - this.x) > .3) this.turn = Math.sign(L.x - this.x);
    if (this.cheer > 0) { this.cheer -= dt; if (this.cheer <= 0) this.el.classList.remove('hi'); }
    // the clips the game plays at home: run, two idles, a jump, asleep
    if (!v && !asleep && !(this.cheer > 0) && this.clip === 'idle' && J.a.idle2 && this.ct + dt >= J.a.idle.d) this.two = Math.random() < .3; else if (this.clip === 'idle2' && this.ct + dt >= J.a.idle2.d) this.two = false;
    const clip = v ? 'run' : asleep ? 'sleep' : this.cheer > 0 ? J.a.jump ? 'jump' : 'idle2' : this.two && J.a.idle2 ? 'idle2' : 'idle', F = this.fig;
    if (clip !== this.was) { if (this.was && F.pet.A) { F.pet.keep(); this.mx = 0; } else this.mx = 1; this.was = this.clip = clip; this.ct = 0; } this.mx = Math.min(1, this.mx + dt / .16); if (!this.still) this.ct = (this.ct + dt * (v ? Math.max(.75, Math.min(1.3, v / 2)) : 1)) % J.a[clip].d;
    // a flying one hovers at your shoulder and comes down to sleep
    const up = fly && !asleep ? .62 : 0; this.h += (up - this.h) * Math.min(1, dt * 4); if (this.still) this.h = up;
    const hot = this.el.matches(':hover,:focus-visible') ? 1.12 : 1; F.tint = [.6, .66, .9].map(c => hot * (1 + (c - 1) * Math.max(0, L.lit || 0)));
    this.el.style.transform = `translate(${LX(this.x).toFixed(2)}px,${LY2(GND(this.f, this.x) + this.h).toFixed(2)}px)`; this.el.style.opacity = this.o.toFixed(2); const e0 = F.edge; F.paint(clip, this.ct, this.mx * this.mx * (3 - 2 * this.mx), this.turn < 0);
    if (F.edge && F.edge !== e0) { const e = F.edge, z = this.hit.style; z.left = e[0] / PB - PX - 5 + 'px'; z.top = e[1] / PB - PY - 5 + 'px'; z.width = (e[2] - e[0]) / PB + 10 + 'px'; z.height = (e[3] - e[1]) / PB + 10 + 'px'; this.el.querySelector('span').style.top = e[1] / PB - PY - 8 + 'px'; } }
}
// you in the profile, armed and facing us, or turned round
class Portrait {
  constructor(cv, wear, scale = 1.13 * 2, ox = 540, oy = 954) { const sha = cv.parentElement.querySelector('.sha'); let at = 0; this.fig = new Figure(cv, scale, ox, oy); this.wear = wear; const still = matchMedia('(prefers-reduced-motion:reduce)').matches; if (!this.fig.gl) { cv.parentElement.classList.add('nogl'); return; }
    const go = t => { const [who, back, arms] = wear(), clip = back ? 'back1' : arms ? arms[0] + '1' : 'front1'; const to = back || !arms ? 0 : arms[0] === 'sword' ? -30 : 4; if (at !== to) { at = this.set || still ? Math.abs(to - at) < .3 ? to : at + (to - at) * (still ? 1 : .2) : to; this.fig.ox = ox + at * 2; if (sha) sha.style.transform = `translateX(${at}px)`; } this.set = true; this.fig.frame({ who, clip, t: still ? 0 : t / 1000 % this.fig.dur(clip), tw: still ? 0 : t / 1000, wtint: .86, arms }); this.raf = requestAnimationFrame(go); }; this.raf = requestAnimationFrame(go); }
  stop() { cancelAnimationFrame(this.raf); this.fig.free(); }
}
