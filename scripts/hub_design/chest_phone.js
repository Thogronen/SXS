
// the phone: the same storage, but what you tap slides up from the bottom
class Component extends Chest {
  build() { const e = this.el;
    e.addEventListener('click', v => { if (v.target.closest('[data-x]')) return this.shut(); if (v.target.closest('.til') && !v.target.closest('input')) this.up = true; if (v.target.closest('[data-z]')) this.up = false; }, true);
    // typing: Next goes to the next thing, so a whole shelf is filled in one go
    e.addEventListener('keydown', v => { const f = v.target; if (v.key === 'Escape') return this.shut(); if (v.key !== 'Enter' || !f.matches('.til input')) return; v.stopPropagation(); const l = [...e.querySelectorAll('.til input')], n = l[l.indexOf(f) + 1]; n ? n.focus() : f.blur(); }, true);
    super.build();
    e.querySelector('.bowl').insertAdjacentHTML('beforebegin', '<button class="vl" data-x="1" aria-label="Close" tabindex="-1"></button>'); const s = document.createElement('section'); s.className = 'sht';
    s.innerHTML = `<div class="stg"><div class="rm" style="background-image:url(${e.dataset.room})"></div></div><button class="xx" data-x="1" aria-label="Close"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round"><path d="M5 5l14 14M19 5L5 19"/></svg></button>`;
    s.firstChild.append(e.querySelector('.bowl')); s.append(e.querySelector('.crd')); e.append(s); this.show(); }
  // three tiles in a row leave no room outside the ring: the slice pictures sit on it
  marks(t) { if (!t.b) return ''; const l = this.slices(t); return l.map(x => { const a = l.length > 1 ? (x.from + x.to) * Math.PI : 2.2; return `<u class="mk${x.part < 1 ? ' lo' : ''}" style="left:${50 + Math.sin(a) * 52}px;top:${50 - Math.cos(a) * 52}px">${im(x.b[0])}</u>`; }).join(''); }
  shut() { this.up = false; if (this.s.sell) { this.s.sell = false; this.draw(); } else this.show(); this.el.querySelector('.til.on')?.focus({ preventScroll: true }); }
  tabs() { super.tabs(); const s = this.s; if (this.was !== s.g) { this.was = s.g; this.up = false; const l = this.el.querySelector('.shl'); if (l) l.scrollTop = 0; }
    this.gps.innerHTML = D.sh.map(([n, l], k) => `<button class="tb${k === s.g ? ' on' : ''}" data-g="${k}" aria-pressed="${k === s.g}" aria-label="${n}">${im(D.ic[k])}${l.some(i => this.over(T[i]) >= 2) ? '<i class="dot"></i>' : ''}</button>`).join('') + `<h2>${D.sh[s.g][0]}</h2>`; }
  tile(i) { return super.tile(i).replace('<input ', '<input enterkeyhint="next" '); }
  show() { super.show(); const o = !!(this.up || this.s.sell); this.el.classList.toggle('op', o); this.el.classList.toggle('sl', this.s.sell); const s = this.el.querySelector('.sht'); if (s) s.inert = !o; }
}
