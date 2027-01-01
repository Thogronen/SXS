
// the phone: the statue with your eight on top, the book under it with one page at a time, details from the bottom. Same rules as the desktop book
class Component extends Book {
  constructor(p) { super(p); if (this.state.ed) this.state.v = 0; }      // sent here with a set to work on: that happens at the statue too
  // a setup of your own is always changed at the statue, never on a page of its own
  edit(m, k) { this.setState({ v: 0, ed: { k, n: m.n, s: [...m.s], ch: k < 0 && m.s.some(x => x) }, tb: 0, x: 0, ask: false, go: null, sw: false }); }
  slot(z, x, j) { const o = super.slot(z, x, j), go = o.go; o.lb = `${j % 4 + 1}`; if (!x) o.go = () => { if (o.c.includes('fit')) go(); else { this.turn(j > 3 ? 1 : 0); } }; return o; }
  turn(t) { const f = () => { this.setState({ v: t === 2 ? 1 : 0, tb: t === 2 ? 0 : t, x: 0, pk: 0 }); const e = document.querySelector('.phs .bkp'); if (e) e.scrollTop = 0; }; t === 2 ? this.leave(f) : f(); }
  renderVals() {
    const V = super.renderVals(), s = this.state, page = s.v ? 2 : s.tb, on = new Set(this.get('e').filter(Boolean).map(x => sk(x)[1])), mine = s.my.filter(m => m.l === s.l);
    V.pages = ['Techniques', 'Charms', 'Setups'].map((n, t) => ({ n, c: page === t ? 'on' : '', on: String(page === t), go: () => this.turn(t) }));
    V.lib = s.v ? [] : (s.tb ? V.C : V.T).map(g => ({ ...g, L: g.L.map(x => ({ ...x, c: x.c + (on.has(x.n) ? ' wo' : '') })) })); V.lst = !!s.v;
    const cur = r => ({ ...r, c: r.op ? 'op' : '', cur: r.v[s.f] || {} }); if (V.lst) { V.me = cur(V.me); V.rows = V.rows.map(cur); V.mine = V.mine.map(cur); }
    V.pick = !!s.pan; V.pkG = () => this.setState({ pan: !s.pan, x: 0, sw: false }); V.pkX = () => this.setState({ pan: false, sw: false, x: 0 }); V.veil = !!(s.pan || s.x || s.sw);
    const isl = V.isl.find(x => x.sel), cl = V.cls.find(x => x.sel) || V.cls[0]; V.wI = isl.im; V.wN = isl.n; V.wC = cl.st; V.wF = F[s.f]; V.tl = s.pk ? 'Choose a place' : '';
    V.pking = !!s.pk; V.pkN = s.pk ? sk(s.pk)[1] : ''; V.pkQ = () => this.setState({ pk: 0 });
    if (V.m) { const e = s.ed, saved = V.m.sav && e.k >= 0; Object.assign(V.m, { sav: V.m.sav && !s.ask, dl: saved && !s.ask, dG: () => this.setState({ ask: true }), ask: saved && s.ask, kp: () => this.setState({ ask: false }), rm: () => { this.save(s.my.filter((_, j) => j !== e.k), {}); this.setState({ ed: null, ask: false, x: 0 }); } }); }
    V.act = !!V.mk || V.pking; return V; }
}
