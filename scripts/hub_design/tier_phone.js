
// the phone: the desktop's class blocks, every rating in the row. Across islands: the same rows, one rating per island for the fight picked on top
class Component extends Tiers {
  renderVals() {
    const V = super.renderVals(), s = this.state, set = o => () => { this.setState(o); const e = document.querySelector('.tlp .lst'); if (e) e.scrollTop = 0; }, I = V.isl[s.i];
    V.pages = V.tabs.map((x, v) => ({ n: x.n, cls: v === s.v ? 'on' : '', go: set({ v, o: null, pan: false }) })); V.wI = I.im; V.wN = I.n; V.pick = !!s.pan; V.pkG = () => this.setState({ pan: !s.pan, o: null }); V.pkX = () => this.setState({ pan: false, o: null }); V.veil = !!(s.pan || s.o);
    V.oI = V.isl.map((x, i) => ({ n: x.n, im: x.im, c: x.sel ? 'on' : '', go: set({ i, o: null, pan: false }) }));
    V.fgs = F.map((n, f) => ({ n, c: s.a === f ? 'on' : '', on: String(s.a === f), go: set({ a: f, o: null }) }));
    V.i7 = ISL.slice(1).map((n, k) => ({ n, im: 'im ki' + (k + 1) })); V.f6 = F.map(n => ({ n })); V.gC = 'pan ' + (V.one ? 'g6' : 'g7');
    V.blocks.forEach(b => b.rows.forEach(r => r.v.forEach((c, k) => Object.assign(c, { k: 'lt' + (c.t === 'F' ? 'C' : c.t), no: !c.has, go: c.go || (() => {}), al: `${r.n}, ${V.one ? F[k] : ISL[k + 1]}: ${c.has ? c.t + ' ' + c.v : 'not yet'}` })))); return V;
  }
}
