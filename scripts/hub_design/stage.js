// you on the wardrobe's stage: moving, at the size the camera asks for
class Stage {
  constructor(cv, who, cam) { this.cv = cv; this.box = cv.parentElement; this.fig = new Figure(cv, 3.18, 640, 1384); const still = matchMedia('(prefers-reduced-motion:reduce)').matches; let pt = 0, k = 0, ct = 0; if (!this.fig.gl) return;
    const go = t => { this.raf = requestAnimationFrame(go); const dt = Math.min(.05, Math.max(0, (t - (pt || t)) / 1000)), w = who(), to = cam(); pt = t; k = !k || still ? to : k + (to - k) * (1 - Math.exp(-dt * 9)); if (Math.abs(k - to) < .0005) k = to; const f = this.fig; f.s = 3 * k; f.oy = 2 * (420.5 + 256.5 * k - (k < 1 ? Math.round((1 - k) * 130) : 0)); if (!still) ct = (ct + dt) % f.dur('front1');
      const ok = f.frame({ who: w, clip: 'front1', t: ct, tw: still ? 0 : t / 1000 }); this.box.classList.toggle('live', !!ok && !f.lost); }; this.raf = requestAnimationFrame(go); }
  stop() { cancelAnimationFrame(this.raf); this.fig.free(); }
}
