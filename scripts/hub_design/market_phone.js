
// the phone: rows instead of tiles, and the page of the ledger slides up over them
const MINUS = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3.6" stroke-linecap="round"><path d="M5 12h14"/></svg>', PLUS = MINUS.replace('M5 12h14', 'M5 12h14M12 5v14'), SHUT = '<button class="xx" data-x="1" aria-label="Close"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round"><path d="M5 5l14 14M19 5L5 19"/></svg></button>';
class Component extends Ledger {
  build() { const e = this.el, P = e.closest('.cst'); this.had = {}; this.amt = {}; this.paid = {}; this.has = { ...D.have };
    e.addEventListener('click', v => { const b = v.target.closest('[data-x],[data-up],[data-dn],[data-buy],[data-one]'), d = b?.dataset; if (!d) { if (v.target.closest('[data-i]')) this.up = true; return; } v.stopPropagation();
      if (d.x) return this.shut(); const i = +(d.up ?? d.dn ?? d.buy ?? d.one), n = this.num(i); if (d.up != null) this.amt[i] = n + 1; else if (d.dn != null) this.amt[i] = Math.max(0, n - 1); else if (d.buy != null) this.buy(i, n); else this.set(i, this.had[i] ? 0 : 1); this.redo(); }, true);
    e.addEventListener('keydown', v => { if (v.key === 'Escape') this.shut(); if (v.key === 'Enter' && v.target.matches('.lst2 input')) v.target.blur(); });
    e.addEventListener('focusin', v => v.target.matches('.lst2 input') && v.target.select());
    // a field counts when you leave it: "Bought" says what you had already and keeps your coins, unless you paid for it here
    e.addEventListener('change', v => { const q = v.target, d = q.dataset, x = +q.value.replace(/\D/g, '') || 0; if (d.have) this.has[d.have] = Math.min(9999999, x); else if (d.had) this.set(+d.had, x); else if (d.amt) this.amt[d.amt] = x; else return; this.redo(); });
    super.build(); e.querySelector('.dsk').remove(); e.querySelector('.pag').insertAdjacentHTML('beforebegin', '<button class="vl" data-x="1" aria-label="Close" tabindex="-1"></button>');
    P.querySelector('.fnd').addEventListener('focus', () => this.shut()); this.show(); }
  shut() { this.up = false; this.show(); }
  // how many are left, how many you are about to buy, what they cost together. The price can go up with every one
  seq(i) { return T[i].seq; }
  left(i) { return this.seq(i).length - (this.had[i] || 0); }
  cost(i, n) { const a = this.had[i] || 0; return this.seq(i).slice(a, a + n).reduce((x, y) => x + y, 0); }
  num(i) { const l = this.left(i); return this.amt[i] != null ? Math.min(l, this.amt[i]) : l && this.seq(i).length === 1 ? 1 : this.plan()[i] ?? 0; }
  // from top to bottom, as far as your coins go
  plan() { const o = {}; let m = this.has[this.L.s[0].c]; for (const i of this.L.s[0].g.flatMap(g => g.i)) { if (!T[i].seq) continue; const l = this.left(i); let n = 0; while (n < l && this.cost(i, n + 1) <= m) n++; o[i] = n; if (n < l) break; m -= this.cost(i, n); } return o; }
  // the bottom bar of the phone is called bar too
  band(t, i) { return super.band(t, i).replace('class="bar"', 'class="pbr"'); }
  buy(i, n) { const c = this.cost(i, n), t = T[i]; if (!n || c > this.has[t.cu]) return; this.has[t.cu] -= c; (this.paid[i] ??= []).push(...this.seq(i).slice(this.had[i] || 0, (this.had[i] || 0) + n)); this.had[i] = (this.had[i] || 0) + n; delete this.amt[i]; }
  set(i, n) { n = Math.max(0, Math.min(this.seq(i).length, n)); const a = this.had[i] || 0, p = this.paid[i] || []; for (let k = a; k > n && p.length; k--) this.has[T[i].cu] += p.pop(); this.had[i] = n; delete this.amt[i]; }
  redo() { const l = this.el.querySelector('.lst2'), y = l.scrollTop; this.draw(); l.scrollTop = y; }
  tile(i) { const t = T[i], shop = this.s.t === 1, done = shop && t.seq && !this.left(i), pack = t.usd != null;
    const sub = pack ? `<span class="pcs">${t.has.slice(0, 6).map(x => im(x[0])).join('')}</span>` : t.pin != null ? `<small class="pn"><i class="im ki${t.pin}"></i>${t.till[1]}</small>` : `<small>${shop ? (t.till && !done ? t.till[1] : t.why[0][1] == null ? t.why[0][0] : '') : this.L.all ? t.v[0] + (t.lot > 1 ? `, per ${t.lot}` : '') : t.lot > 1 ? `Per ${t.lot}` : t.till ? t.till[1] : ''}</small>`;
    const n = shop && t.seq && !done ? this.num(i) : 0, c = n ? this.cost(i, n) : 0, short = n ? c - this.has[t.cu] : 0, first = shop && t.seq && !done ? this.cost(i, 1) : 0;
    const price = pack ? `<b>${t.usd ? usd(t.usd) : 'Free'}</b>${t.usd ? `<small>${t.x}× the value</small>` : ''}` : shop && t.seq && !done ? `<b>${first || c ? cu(n ? c : first, t.cu) : 'Free'}</b>${short > 0 ? `<small>${th(short)} short</small>` : n > 1 ? `<small>for ${n}</small>` : ''}` : !t.p || done ? '' : t.p[2] ? `<b>${cu(t.p[2], t.p[1])}</b>${t.p[0] ? `<small>${t.p[0]}</small>` : ''}` : '<b>Free</b>';
    const row = `<button class="rwb" data-i="${i}">${im(t.a)}<span class="tx"><em>${t.t}${t.n > 1 ? ` × ${t.n}` : ''}</em>${sub}</span><span class="pr${short > 0 ? ' ov' : ''}">${price}</span></button>`;
    if (!shop || !t.seq) return `<div class="rwx ${t.v[1]}">${row}</div>`;
    const m = t.seq.length, one = m === 1, box = one ? `<button class="bgt${done ? ' on' : ''}" data-one="${i}" aria-pressed="${done}"><i class="bx"></i>Bought</button>` : `<label class="had">Bought<input inputmode="numeric" data-had="${i}" value="${this.had[i] || 0}" aria-label="Already bought: ${t.t}"><small>of ${m}${this.L.cy ? ' ' + this.L.cy : ''}</small></label>`;
    const step = one || done ? '' : `<span class="spr"><button data-dn="${i}"${n < 1 ? ' class="no"' : ''} aria-label="One less ${t.t}">${MINUS}</button><input inputmode="numeric" data-amt="${i}" value="${n}" aria-label="Buy now: ${t.t}"><button data-up="${i}"${n >= this.left(i) ? ' class="no"' : ''} aria-label="One more ${t.t}">${PLUS}</button></span>`;
    return `<div class="rwx bu ${t.v[1]}${done ? ' dn' : ''}">${row}<div class="row2">${box}${step}${done ? '' : `<button class="byb${short > 0 ? ' ov' : n ? '' : ' no'}" data-buy="${i}"${!n || short > 0 ? ' disabled' : ''} aria-label="Buy ${t.t}">Buy</button>`}</div></div>`; }
  draw(first) { if (first) this.up = false; super.draw(first); const s = this.s, h = this.el.querySelector('.hd'), c = this.L.s[s.c].c;
    if (s.t === 1 && !s.f) { const w = this.L.s[0].g.find(g => g.h.startsWith('Always')), all = this.L.s[0].g.filter(g => g.h.startsWith('Always')).flatMap(g => g.i).reduce((a, i) => a + this.cost(i, this.left(i)), 0); h.innerHTML = `<label class="mny">${im(D.cu[c])}<input inputmode="numeric" data-have="${c}" value="${th(this.has[c])}" aria-label="Your ${D.cn[c]} now"><small>Your ${D.cn[c]}</small></label>${w ? `<div class="mny r"><b class="${all > this.has[c] ? 'ov' : ''}">${all ? cu(all, c) : 'All bought'}</b><small>${all ? 'All under Always' : 'Under Always'}</small></div>` : ''}`; }
    h.hidden = !h.innerHTML.trim() || !s.f && s.t !== 1 && this.L.s.length < 2 && !this.L.all;
    this.el.classList.toggle('two', s.t === 0); this.el.classList.toggle('noh', h.hidden); this.el.closest('.cst').querySelector('.lsts .on')?.scrollIntoView({ block: 'nearest', inline: 'center' }); }
  show() { super.show.call(new Proxy(this, { get: (o, k) => k === 'el' ? { querySelector: q => q === '.dsk' ? {} : o.el.querySelector(q) } : Reflect.get(o, k) })); const g = this.el.querySelector('.pag'), o = !!this.up, i = this.s.i; g.querySelector('header').insertAdjacentHTML('afterbegin', im(T[i].a)); g.querySelector('header').insertAdjacentHTML('beforeend', SHUT); g.scrollTop = 0; this.el.classList.toggle('op', o); g.inert = !o; }
}
