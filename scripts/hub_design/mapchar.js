// The same character as at home and in the profile, on the map. One loop moves it and draws it, both by the time that really passed, so they cannot run apart.
const CS = .19, CB = 2, CW = 220, CH = 170, CX = 110, CY = 138;      // screen pixels per rig unit, sharpness, size of the picture, where the feet are
class Walker {
  // at: put the character at a square; end: called when it has arrived
  constructor(el, at) { this.el = el; this.at = at; const cv = el.querySelector('canvas'); this.fig = new Figure(cv, CS * CB, CX * CB, CY * CB, 1024); if (!this.fig.gl) el.classList.add('nogl'); this.still = matchMedia('(prefers-reduced-motion:reduce)').matches; this.clip = this.was = 'front1'; this.ct = 0; this.mx = 1; this.go_ = null; this.loop = this.loop.bind(this); this.raf = requestAnimationFrame(this.loop); }
  stop() { cancelAnimationFrame(this.raf); this.fig.free(); }
  // walk a path; px: screen pixels per square. Long ways go faster, legs and all, and never take more than about five seconds
  go(P, px, end) { const L = [0]; for (let k = 1; k < P.length; k++) L.push(L[k - 1] + (P[k][2] === 1 ? 2 : Math.hypot(P[k][0] - P[k - 1][0], P[k][1] - P[k - 1][1]))); const all = L[L.length - 1], T = Math.min(5, Math.max(.35, all * px / 105)); this.go_ = { P, L, all, end, k: 1, d: 0, v: all / T, legs: Math.min(2.1, Math.max(.9, all * px / T / 75)) }; }
  halt() { this.go_ = null; this.el.classList.remove('ph', 'go'); }
  loop(t) { this.raf = requestAnimationFrame(this.loop); const dt = Math.max(0, Math.min(.05, (t - (this.pt || t)) / 1000)); this.pt = t; const g = this.go_;
    if (g) { g.d = Math.min(g.all, g.d + g.v * dt); const { P, L } = g; while (g.k < P.length - 1 && L[g.k] < g.d) g.k++; const a = P[g.k - 1], b = P[g.k], u = Math.max(0, Math.min(1, (g.d - L[g.k - 1]) / (L[g.k] - L[g.k - 1] || 1))), port = b[2] === 1;
      this.el.classList.toggle('ph', port); this.el.classList.add('go'); if (b[0] !== a[0] && !port) this.flip = b[0] < a[0]; this.at(port ? (u < .5 ? a : b) : [a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u - (b[2] === 2 ? Math.sin(Math.PI * u) * 4 : 0)]); if (g.d >= g.all) { this.halt(); g.end(); } }
    this.draw(dt, t); }
  draw(dt, t) { const F = this.fig, clip = this.go_ ? 'walk1' : 'front1'; if (clip !== this.was) { if (F.you && F.you.A && !this.still) { F.you.keep(); this.mx = 0; } this.was = clip; this.ct = 0; } this.mx = Math.min(1, this.mx + dt / .16); if (!this.still) this.ct = (this.ct + dt * (this.go_ ? this.go_.legs : 1)) % F.dur(clip);
    F.frame({ who: YOU.now(), clip, t: this.ct, tw: this.still ? 0 : t / 1000, flip: this.flip, mix: this.mx * this.mx * (3 - 2 * this.mx) }); }
}
