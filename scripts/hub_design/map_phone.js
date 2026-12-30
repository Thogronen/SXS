
// the phone: the map fills the screen, one sheet at the bottom. One finger moves the map, two make it bigger
class Component extends Page {
  constructor(p) { super(p); Object.assign(this.state, { vw: 390, vh: 844, up: false, pan: false, rd: null }); this.fp = new Map(); this.mbox = el => { this.mb = el; }; this.home(this.state.isl, o => Object.assign(this.state, o)); const box = this.box; this.box = el => { box(el); if (el && !el.cm) { el.cm = 1; el.addEventListener('contextmenu', ev => ev.preventDefault()); } }; }
  // start close to where you stand, so the signs do not lie on top of each other
  home(i, put) { const I = D.isl[i], w = this.where(i), z = 2.6, Z = z * this.fit(); put({ z, ...this.keepIn((I.w / 2 - w[0]) * K * Z, (I.h / 2 - w[1]) * K * Z, z) }); }
  // the map goes along with the character, then rests on the place you asked for. Touching the map stops it
  focus(x, y) { if (!this.wk || this.wk.still || window.__still) { super.focus(x, y); return; } this.roam(x, y, Math.max(2.2, this.state.z)); }
  walkTo(P, i) { super.walkTo(P, i); const g = this.wk && this.wk.go_, s = this.state; if (g && s.z > 1 && !s.dd && !this.d && !this.pin) { const e = P[P.length - 1], t = this.dst; this.roam(...(t && this.raf ? t : [e[0], e[1]]), s.z); } }
  roam(x, y, z) { this.dst = [x, y]; this.dz = z; if (this.raf) return; const s = this.state, isl = s.isl, t0 = performance.now(); let t = t0; this.cm = { x: s.x, y: s.y, z: s.z };
    const step = n => { const c = this.cm; if (!c || this.state.isl !== isl || !this.el) { this.raf = 0; this.cm = null; return; } const dt = Math.min(.05, Math.max(0, n - t) / 1000); t = n; const on = this.wk && this.wk.go_, I = this.I(), q = on && this.cur ? this.cur.slice(1) : this.dst, k = 1 - Math.exp(-dt * (on ? 6 : 5)); if (n - t0 > 90) { const o = c.z; c.z += (this.dz - c.z) * k; c.x *= c.z / o; c.y *= c.z / o; const Z = this.dz * this.fit(), g = this.keepIn((I.w / 2 - q[0]) * K * Z, (I.h / 2 - q[1]) * K * Z, this.dz); c.x += (g.x - c.x) * k; c.y += (g.y - c.y) * k; this.put(c);
        if (!on && Math.hypot(g.x - c.x, g.y - c.y) < .6 && Math.abs(this.dz - c.z) < .004) { this.raf = 0; this.cm = null; c.z = this.dz; this.put(c); this.setState({ x: g.x, y: g.y, z: this.dz }); return; } } this.raf = requestAnimationFrame(step); };
    this.raf = requestAnimationFrame(step); }
  put(c) { const S = this.el.style, Z = c.z * this.fit(); S.transform = this.tf(c); S.setProperty('--iz', (1 / Z).toFixed(4)); S.setProperty('--sw', (c.z ** -.65).toFixed(3)); }
  tf(c) { return `translate(${c.x.toFixed(1)}px,${c.y.toFixed(1)}px) scale(${(c.z * this.fit()).toFixed(4)})`; }
  hold() { const c = this.cm; cancelAnimationFrame(this.raf); this.raf = 0; this.cm = null; if (c) { Object.assign(this.state, c); this.setState(c); } return c; }
  zoom(f, e) { this.hold(); super.zoom(f, e); }
  high() { const s = this.state; return s.tab === 2 ? 0 : s.edit ? 172 : s.tab === 0 && s.sel != null ? 372 : s.tab === 1 ? 178 : 176; }
  see(i) { const a = this.I().areas[i]; this.setState({ sel: i, hov: null, up: false }); this.focus(a.x, a.y); }
  flip(to) { if (this.mb) this.mb.scrollTop = 0; const l = this.bx && this.bx.parentNode.querySelector('.yll'); if (l) l.scrollTop = 0; this.setState(s => s.dd ? { dd: false } : { up: to ?? !s.up }); }
  renderVals() {
    const V = super.renderVals(), s = this.state, on = x => /\bon\b/.test(x.cls || '') ? 'on' : '', shut = { pan: false, rd: null };
    const tr = V.ga && V.dd, h = tr ? 92 + Math.ceil(V.ddG.length / 3) * 120 + 70 : this.high(), up = s.up && V.noMenu && !s.edit && !tr, cy = (118 + s.vh - 62 - h) / 2; V.sh = h + 'px'; if (this.cm) V.sst = V.sst.replace(/translate\([^)]*\) scale\([^)]*\)/, this.tf(this.cm)); V.sst += `;top:${cy}px`; V.upA = String(up); V.mbox = this.mbox;
    V.shc = 'wp mst' + (V.ga ? ' yg' : '') + (V.area ? ' ar' : '') + (up ? ' up' : ''); V.root = (V.menu ? 'rcp' : '') + (s.edit ? ' edt' : ''); V.tip = false; V.pHov = '';
    // the sheet: tap or swipe its top
    V.gd = e => { this.gy = e.clientY; this.gx = false; }; V.gu = e => { const d = e.clientY - (this.gy ?? e.clientY); if (Math.abs(d) > 16) { this.gx = true; if (V.area && d > 0 && !s.up) this.setState({ sel: null }); else this.flip(d < 0); } }; V.gk = () => { if (this.gx) { this.gx = false; return; } if (!s.edit) this.flip(); }; if (s.z < 1.7) V.labels = [];
    // two fingers
    const { dn, mv, upp, lv } = V, two = () => { const [a, b] = [...this.fp.values()]; return { d: Math.hypot(a[0] - b[0], a[1] - b[1]) || 1, x: (a[0] + b[0]) / 2, y: (a[1] + b[1]) / 2 }; };
    V.dn = e => { const c = this.hold(); this.fp.set(e.pointerId, [e.clientX, e.clientY]); if (this.fp.size === 2) { this.letGo(); this.d = null; this.pin = two(); return; } if (this.fp.size === 1) { dn(e); if (c && this.d) { this.d.sx = c.x; this.d.sy = c.y; } } };
    V.mv = e => { if (this.fp.has(e.pointerId)) this.fp.set(e.pointerId, [e.clientX, e.clientY]); if (this.pin) { if (this.fp.size < 2) return; const q = two(), p = this.pin; this.pin = q; this.zoom(q.d / p.d, { clientX: q.x, clientY: q.y }); this.setState(t => t.z > 1 ? this.keepIn(t.x + q.x - p.x, t.y + q.y - p.y, t.z) : null); return; } if (this.d || e.pointerType !== 'mouse') mv(e); };
    V.upp = e => { this.fp.delete(e.pointerId); if (this.pin) { if (!this.fp.size) { this.pin = null; this.slid = true; setTimeout(() => { this.slid = false; }, 0); } return; } upp(e); }; V.lv = e => { this.fp.delete(e.pointerId); if (!this.fp.size) this.pin = null; lv(e); };
    // the pill and what it opens
    V.oI = V.isl.map(x => ({ n: x.n, im: x.im, c: x.sel ? 'on' : '', go: () => { x.go(); this.setState({ pan: false, up: false }); setTimeout(() => this.home(this.state.isl, o => this.setState(o)), 0); } })); V.wI = V.oI.find(x => x.c).im; const sw = l => l.map(x => ({ n: x.n, im: x.im || '', st: x.st || '', c: on(x) + (x.im ? '' : ' t'), on: x.on, go: x.go })); V.oS = sw(V.show || []); V.oQ = sw(V.qfl || []); V.oL = sw(V.rfl || []);
    V.pick = s.pan; V.pkG = () => this.setState({ pan: !s.pan, rd: null, pop: null, card: null, ing: null }); V.pkX = () => this.setState(shut); V.veil = s.pan || s.rd != null; V.vei = !!(V.ic || V.dc); V.veiX = () => this.setState({ ing: null, card: null, pop: null });
    V.pages = V.pages.map(x => ({ ...x, go: () => { this.setState({ ...shut, up: false, dd: false }); x.go(); } })); V.edC = s.edit ? 'dn' : ''; V.edT = s.edit ? 'Done' : 'Unlock areas'; const nf = (s.rf ? 1 : 0) + (s.qf ? 1 : 0); V.fiC = nf ? 'dn' : ''; V.fiT = nf ? 'Filter ' + nf : 'Filter';
    if (V.goal) { const g = V.gl.go; V.gl.go = () => { if (!this.gx) g(); }; }
    if (V.pop) V.po.at = `left:12px;right:12px;bottom:${h + 74}px`; if (V.ask) V.askC = V.askC.replace(' hi', '');
    // what to pick next, with the same question as a tap on its spot
    if (V.ga) { const q = V.stops[0]; V.nx = !!q && !s.dd; if (q) { const [n, a] = q.n.split(' in '); V.nxS = q.st; V.nxN = n; V.nxA = a; V.nxK = V.stops.length > 1 ? `Next, ${V.stops.length - 1} more after it` : 'Next'; V.nxG = () => { const p = this.plan().route[0]; this.setState({ up: false }); this.focus(p[0], p[1]); this.slid = false; if (!V.pop) q.go(); }; } }
    if (V.menu) { const lean = x => ({ ...x, vs: x.perm ? x.v.replace(' (permanent)', '') : 'one fight', det: () => this.setState({ rd: x.id, pan: false }), ga: x.ga.map(y => ({ ...y, k: y.t.split(' ')[0] })), aimd: x.hasT && x.t.k !== '–' }); V.recs = V.recs.map(g => ({ ...g, d: g.d.map(lean) }));
      const x = s.rd == null ? null : V.recs.flatMap(g => g.d).find(q => q.id === s.rd); V.det = !!x; V.veil = s.pan || !!x; V.dd1 = !x ? [] : [{ ...x, rcc: 'mlr' + (/ on/.test(x.rc) ? ' on' : ''), sells: x.sell.map((y, i) => ({ ...y, w: y.w || (/^The recipe/.test(y.tip) ? 'The recipe' : 'The dish') })), canS: !x.noS, hasG: x.ga.length > 0, ga: x.ga.map(y => ({ ...y, src: y.w.filter(z => z.has).map(z => ({ ...z, map: /yig/.test(z.c), b: /yig/.test(z.c) ? '' : z.b, mc: 'mmp' + (/ on/.test(z.c) ? ' on' : ''), mt: / on/.test(z.c) ? 'On the map' : 'Show on map' })) })) }]; }
    return V;
  }
}
