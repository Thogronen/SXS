
// the phone: the ring on top, one thing under it (what to do, bag, sets, stats), a piece in detail from the bottom. Same gear, goals and prices as the desktop forge
class Component extends Forge {
  pg = 0;
  build() { const P = this.el.parentNode;
    P.addEventListener('click', v => { const d = v.target.closest('[data-pp],[data-pk],[data-vx]')?.dataset; if (!d) return; v.stopPropagation(); if (d.pp) this.page(+d.pp); else if (d.pk) P.classList.toggle('pko'); else { P.classList.remove('pko'); this.shut(); } }, true);
    P.addEventListener('keydown', v => { if (v.key === 'Escape') { P.classList.remove('pko'); this.shut(); } });
    super.build(); const e = this.el, w = document.createElement('div'); w.className = 'pgw'; e.insertAdjacentHTML('beforeend', '<div class="tbs">' + ['Upgrade', 'Bag', 'Sets', 'Stats'].map((n, i) => `<button data-pp="${i}">${n}</button>`).join('') + '</div><button class="vlp" data-vx="1" aria-label="Close" tabindex="-1"></button>');
    for (const c of ['.st0', '.lp', '.stp0', '.mid']) w.append(e.querySelector(c)); e.append(w); this.q = c => e.querySelector(c); this.draw(); }
  page(n) { const s = this.s; this.pg = n; Object.assign(s, { tab: n === 2 ? 1 : 0, pick: null, edit: null, gv: false, fromg: false, del: null, row: null, look: null }); if (n === 2) s.slot = this.fr; this.calc(); this.q('.pgw').scrollTop = 0; }
  shut() { const s = this.s; if (this.odd) this.odd = false; else if (s.del) s.look = null; else Object.assign(s, { pick: null, edit: null, gv: false, fromg: false }); this.draw(); }
  // in Sets a tap on a piece of the ring opens where it comes from
  open(r) { super.open(r); if (this.s.tab) this.odd = true; }
  click(v) { const b = v.target.closest('button'), d = b && b.dataset; if (d && (d.isl || d.c || d.f)) this.keep = this.pg; if (d && (d.ai || d.tab)) this.odd = false; if (d && (d.w || d.all)) this.odd = false;
    super.click(v); if (d && d.add) this.pg = 1; if (d && (d.del || d.pr)) this.pg = 1; if (this.keep != null) { const k = this.keep; this.keep = null; if (k === 2 && !this.s.tab) { this.pg = 2; this.s.tab = 1; this.calc(); } } this.mark(); }
  draw() { super.draw(); this.mark(); }
  mark() { const s = this.s, e = this.el, P = e.parentNode; if (!e.querySelector('.pgw')) return; if (s.tab && this.pg !== 2) this.pg = 2; if (!s.tab && this.pg === 2) this.pg = 1;
    const up = s.del ? s.look != null && !IT[s.look].gone : s.tab ? !!this.odd : s.pick !== null; for (let i = 0; i < 4; i++) e.classList.toggle('g' + i, this.pg === i); e.classList.toggle('up', up); e.classList.toggle('bng', !!s.del);
    e.querySelectorAll('.tbs button').forEach((b, i) => { b.classList.toggle('on', i === this.pg); b.setAttribute('aria-pressed', i === this.pg); });
    const m = this.q('.mid'); if (up && !m.querySelector('.x')) m.insertAdjacentHTML('afterbegin', '<button class="x" data-vx="1" aria-label="Close">×</button>'); m.inert = !up && this.pg > 0; this.q('.rgw').inert = up;
    const t = P.querySelector('.wh'), il = P.querySelector('.il.on i'), cl = P.querySelector('.cl.on i'); if (t && il && cl) t.innerHTML = `<i class="${il.className}"></i><i class="${cl.className}"></i><span>${EV.find(x => x[0] === s.fight)?.[1] || FN.find(x => x[0] === s.fight)[1]}</span>`; }
  // the ring, smaller and higher
  tile(i) { return super.tile(i); }
}
