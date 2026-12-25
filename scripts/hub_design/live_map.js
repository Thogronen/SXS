// The user's own live watcher on the map (serve.py /live.json). Only in the pages on this computer: p_map.py leaves this file out of the canvas boards.
const NODE = [[8034, 8044, 8054, 8064, 8074, 8082, 8087, 8092], [8036, 8046, 8056, 8066, 8076, 8084, 8089, 8094], [8037, 8047, 8057, 8067, 8077, 8085, 8090, 8095], []];
const LV = { d: null, seen: {}, fresh: {}, key: '',
  // areas the user asked to have filled in from the game (my_areas.json): once, that island only, after that it is theirs to change
  async fill(c) { try { const f = await fetch('/my_areas.json', { cache: 'no-store' }); if (!f.ok) return; const a = await f.json(), i = D.isl.findIndex(x => x.id === a.map); if (i < 0 || localStorage.getItem('sxs.filled') === a.id) return; const o = {}; a.open.forEach(r => { if (D.isl[i].areas[r]) o[r] = 1; }); // done only when it is really in the saved map: a page that is still loading can drop it
    for (let n = 0; n < 15; n++) { (window.__m || c).setState(s => ({ open: s.open.map((x, k) => k === i ? { ...x, ...o } : x), puff: [] })); await new Promise(r => setTimeout(r, 400)); const m = JSON.parse(localStorage.getItem('sxs.map') || '{}'), h = m.open && m.open[i]; if (h && Object.keys(o).every(r => h[r])) { localStorage.setItem('sxs.filled', a.id); return; } } } catch (e) {} },
  start(c) { if (!MINE) return; this.fill(c); const go = async () => { let d; try { d = await (await fetch('/live.json', { cache: 'no-store', signal: AbortSignal.timeout(6000) })).json(); } catch (e) { d = { on: false }; } this.miss = d.on ? 0 : (this.miss || 0) + 1; if (d.on || !this.d || !this.d.on || this.miss > 3) this.take(d, c); clearTimeout(this.t); this.t = setTimeout(go, 3000); }; go();
    const me = async () => { let m; try { m = await (await fetch('/me.json', { cache: 'no-store', signal: AbortSignal.timeout(4000) })).json(); } catch (e) { m = { on: false }; } this.took(m, c); clearTimeout(this.t2); this.t2 = setTimeout(me, 800); }; me(); },
  // the user's own character, in step with the game: m.at where it stands or is walking to
  m: null,
  took(m, c) { const i = m.on ? D.isl.findIndex(x => x.id === m.map) : -1, k = i < 0 ? '' : i + ':' + m.seq, O = i < 0 ? 0 : ORE.isl[i].at, sq = p => [Math.floor(p[0] + O[0]), Math.floor(O[1] - p[1])]; this.picked(m, i, c); if (k === this.mk) return; this.mk = k;
    if (i < 0) this.m = null; else { this.m = { i, at: sq([m.x, m.y]) }; if (m.go) this.m.go = { t: performance.now() - m.go.ago * 1000, step: m.go.step, P: m.go.path.map(sq) }; }
    this.walk(c); c.setState({ me: k }); },
  // picked up in the game while this page is open: counts it, and puts it in the bag, unless you just ticked it yourself
  picked(m, i, c) { const L = m.took || []; if (this.t0 == null) { this.t0 = m.now || 0; return; } L.filter(q => q[0] > this.t0).forEach(([t, cls]) => { this.t0 = Math.max(this.t0, t); const s = c.state, k = cls === 8024 ? 3 : i < 0 ? -1 : NODE.findIndex(r => r[i] === cls || r[i] === cls + 1); if (k < 0) return; if (this.hand && this.hand.k === k && i === s.isl && Date.now() - this.hand.t < 20000) { this.hand = null; return; }
      // the amount tells the two ingredients of a spot apart: 4 or 2, 2 or 1
      const g = (m.got || []).find(q => Math.abs(q[0] - t) < 1.5 && q[1] >= 8100 && q[1] < 8300), n = k < 3 && g ? D.kind[i][k].find(x => D.ing[x].node[3] === g[2]) : null; c.setState(z => ({ used: { ...z.used, [i]: (z.used[i] || [0, 0, 0, 0]).map((q, x) => Math.min(CAP[x], q + (x === k))) }, ...(n ? { bag: { ...z.bag, [n]: (z.bag[n] || 0) + g[2] } } : {}) })); }); },
  at(i) { return this.m && this.m.i === i ? this.m.at : null; },
  // put the figure on its real square, or let it walk the rest of its real path at the game's speed
  walk(c) { const m = this.m, w = c.wk; if (!m || !w || m.i !== c.state.isl) return; const g = m.go, done = g ? (performance.now() - g.t) / 1000 / g.step : 0; w.isl = m.i; c.at[m.i] = m.at;
    if (!g || w.still || done >= g.P.length - 1) { w.halt(); c.place(m.at); return; }
    const k = Math.max(0, Math.floor(done)), a = g.P[k], b = g.P[k + 1], u = Math.max(0, done - k); w.go([[a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, 0], ...g.P.slice(k + 1).map(p => [p[0], p[1], 0])], 1, () => c.place(m.at)); w.go_.v = 1 / g.step; w.go_.legs = 1.3; },
  isl(d) { return D.isl.findIndex(x => x.id === d.map); },
  // which of the four kinds a node is: by name, else by the node numbers of the kinds that have no name yet
  kind(i, w) { const t = D.kind[i].findIndex(k => k.includes(w)), m = /^node (\d+)$/.exec(w); return t >= 0 || !m ? t : NODE.findIndex(r => r[i] === +m[1]); },
  take(d, c) { const i = d.nodes ? this.isl(d) : -1, first = !this.d || !this.d.nodes || this.d.map !== d.map || this.d.whole !== d.whole, now = {}; d.i = i; d.all = [];
    if (i >= 0) { const I = D.isl[i], O = ORE.isl[i].at; d.nodes.forEach(n => { const t = this.kind(i, n.what); if (t < 0) return; const x = n.x + O[0], y = O[1] - n.y, w = nearW(I, x, y), a = I.G[w[1] * I.w + w[0]]; if (!(a >= 0)) return; const o = [x, y, t, a, n.since || '']; d.all.push(o); if (t === 3) now[nid(o)] = 1; }); }
    if (!first) Object.keys(now).forEach(k => { if (!this.seen[k]) this.fresh[k] = Date.now(); }); else this.fresh = {}; this.seen = now; this.d = d;
    const [h, m] = (d.checked || '0:0').split(':').map(Number), t = new Date(), old = ((t.getHours() * 60 + t.getMinutes() - h * 60 - m) % 1440 + 1440) % 1440; d.old = !!d.checked && old > 3;
    const key = JSON.stringify([d.on, i, d.map, d.whole, d.old, d.old && d.checked, d.all, Object.keys(this.fresh).filter(k => this.isNew(k))]); if (key !== this.key) { this.key = key; c.setState({ lv: key }); } },
  isNew(k) { return Date.now() - (this.fresh[k] || 0) < 90000; },
  // everything only while the reader is connected and up to date; a half list adds just the ore to the usual spots
  nodes(i) { const d = this.d; return !d || !d.on || d.old || d.i !== i ? null : d.whole ? d.all : D.isl[i].nodes.concat(d.all.filter(n => n[2] === 3)); } };
