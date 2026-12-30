
// the phone: your four stand under the tree, the reserve slides up over it, a pet opens from the bottom. Rules, data and saved pets are the desktop page's
class Component extends Page {
  constructor(p) { super(p); Object.assign(this.state, { pan: false, pet: null, slot: null, edit: false }); }
  roll = el => { this.sc = el; };
  // picking a spot under the tree brings the pets up, so you can choose straight away
  componentDidUpdate() { super.componentDidUpdate(); const s = this.state, k = s.slot + '/' + s.tab; if (k !== this.ks) { const was = this.ks; this.ks = k; if (this.sc && was) this.sc.scrollTo({ top: s.slot !== null ? 196 : 0, behavior: s.slot !== null ? 'smooth' : 'auto' }); } }
  renderVals() {
    const V = super.renderVals(), s = this.state, picking = s.slot !== null;
    PHL(V, s, this, { isl: V.isl, cls: V.bcls, fights: [...V.fts, ...V.evs], views: V.views, open: V.pcd || V.haul, shut: { pet: null, pv: null, haul: false } });
    V.wT = s.tab === 0; V.notS = s.tab !== 2; V.canOwn = V.notS && !s.edit && !picking; V.owC = s.mine ? 'own' : ''; V.owG = V.flipMine; V.owP = String(!!s.mine); V.canEd = V.wT && !picking; V.edC = s.edit ? 'dn' : ''; V.edT = s.edit ? 'Done' : 'Edit';
    V.root = (s.edit ? 'edt' : '') + (picking ? ' sltd' : ''); V.hint = V.wT && !V.pcd ? V.barHint : ''; V.hintX = picking ? V.goEd : null; V.best = V.notBest && !picking && !s.edit; V.roll = this.roll; V.grid = 'rsv' + (s.edit ? ' edt2' : '');
    V.team = V.team.map((x, k) => ({ ...x, lvT: x.im ? 'Level ' + x.lv : '' })); V.nic = (V.nic || []).filter(x => !x.cls.includes('pno')); // only pets you have can take the spot
    if (s.edit) V.nic = V.nic.map(x => { const i = x.steps.findIndex(q => / mi/.test(q.cls)), up = x.steps[i + 1]; return i < 0 ? x : { ...x, stp: true, rdn: i ? x.steps[i - 1].go : x.go, rup: up ? up.go : () => {}, rmx: up ? '' : 'off' }; }); if (s.edit) V.hint = V.hint && 'Tap a pet to add or remove it.'; V.noP = V.wT && !V.nic.length; if (V.pcd) { V.d.pcx = 'kpic c' + (s.own[s.pet] == null ? P[s.pet].c0 : s.own[s.pet]); V.d.isM = this.lineup()[0] === s.pet; V.d.cmp = V.d.mx.length > 0; }
    return V;
  }
}
