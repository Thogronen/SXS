
// the phone: the case fills the screen, a relic opens from the bottom. Same rules, data and saved stars as the desktop page
class Component extends Page {
  constructor(p) { super(p); if (!/relic=\d/.test(location.hash)) this.state.rel = null; this.state.pan = false; }
  // editing: a tap adds it, then a star each time, and after the sixth it is gone again
  tap(q) { const o = this.state.own[q]; this.setOwn(q, o == null ? 0 : o === 6 ? null : o + 1); }
  renderVals() {
    const V = super.renderVals(), s = this.state;
    PHL(V, s, this, { isl: V.isl, cls: V.classes, fights: [...V.main, ...V.evs], views: V.views, open: s.rel != null, shut: { rel: null, pv: null } });
    V.wT = !V.p2; V.canOwn = V.wT && !s.edit; V.owC = s.mine ? 'own' : ''; V.owG = V.flipMine; V.owP = String(!!s.mine); V.canEd = V.wT; V.edC = s.edit ? 'dn' : ''; V.edT = s.edit ? 'Done' : 'Edit';
    V.hint = s.edit ? 'Tap to add one, tap again for each star.' : ''; V.hintX = null; V.root = s.edit ? 'edt' : ''; V.sum = V.p0 && !s.edit && V.t.has && V.closed; V.tkc = 'scp' + (V.p2 ? ' tk' : ''); V.wear = V.k.wc && V.k.wc !== 'nil';
    if (V.p2) V.tk = true; return V;
  }
}
