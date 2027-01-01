// Website only. 1: scale the desktop page to the window. 2: go from page to page without a blank moment.
// The first page you open stays; every next one loads in a frame on top, unseen, and fades in once its pictures are there. Pages you left stay ready (asleep),
// so going back is instant and exactly as you left it. Every page keeps its own address, and the browser's back button works.
(() => {
  const me = document.currentScript, W = +me.dataset.w, H = +me.dataset.h, NIGHT = me.dataset.side === 'night';
  const up = (() => { try { return parent !== window && parent.SITE ? parent.SITE : null; } catch { return null; } })();
  const SITE = window.SITE = {}, wait = ms => new Promise(r => setTimeout(r, ms));

  // ---- size
  // The page is always the whole window: one scale for every page, and what is left over goes to the page itself (site_frame.css), never to an empty strip.
  const PAGE = me.dataset.page; document.documentElement.classList.add('p-' + (/^(index|profile)$/.test(PAGE) ? 'home' : PAGE));
  // painted rooms: where the picture goes so that a statue, bowl or desk stays on its spot. [picture width, height at this scale, left, top]
  const ROOM = {
    // the altar is at 1195, 597 in a picture of 1440 x 900; you stand it in the middle of the space right of the book
    shrine: (W, H, mx, right) => { let s = Math.max(W / 1440, H / 900), x = Math.min(W - mx - right / 2, 1195 * s); if (W - 1440 * s > x - 1195 * s) x = W - 1440 * s + 1195 * s; const y = Math.max(597 * s - (900 * s - H), Math.min(597 * s, 592 + (H - 900) * .6)); return { aw: 1440 * s, ax: x - 1195 * s, ay: y - 597 * s, sx: x, sy: y, bw: 2 * x - W - 24 }; }
  };
  const HOME = (W, H) => { const s = Math.max(1, W / 1440); return { hs: s, hy: H - 900 - 410 * (s - 1), pw: 500 + Math.min(80, (W - 1440) / 5), py: Math.max(0, (H - 900) / 2) }; };
  const LAY = {
    index: HOME, profile: HOME,
    skills: (W, H, mx) => { const v = ROOM.shrine(W, H, mx, 366); return { ...v, bw: Math.min(v.bw, W - 2 * mx - 390) }; },
    'tier-list': (W, H, mx) => ({ ...ROOM.shrine(W, H, mx, 420), bw: W - 2 * mx - 500 }),
    storage: (W, H, mx) => { const cx = W - mx - 240, s = Math.max(1, cx / 1226, (W - cx) / 516, H / 1200), y = Math.min(864 * s, Math.max(H - 336 * s, 566 + (H - 900) * .5)); return { rw: 1742 * s, rh: 1200 * s, rx: cx - 1226 * s, ry: y - 864 * s, sx: cx, sy: y }; },
    ledger: (W, H) => { const s = Math.max(1, W / 1960, H / 900); return { rw: 1960 * s, rh: 1220 * s, ry: -320 * s }; },
    gear: (W, H) => ({ gx: (W - 1440) / 2, gy: (H - 900) * .4, gb: H - 900 }),
    wardrobe: (W, H, mx) => ({ ww: Math.min(W * .44, H - 122) - mx }),
    event: (W, H, mx) => ({ ew: Math.min(W - 2 * mx - 416, 1160) })
  };
  const fit = () => {
    if (!innerWidth || !document.body) return;
    // one page for every screen: on a small or upright one the phone arrangement sizes itself (phonefit)
    if (me.hasAttribute('data-resp') && matchMedia('(max-width:1023px), (orientation:portrait)').matches) { document.body.style.zoom = ''; return; }
    const k = Math.max(.6, Math.min(innerWidth / W, innerHeight / H)), w = innerWidth / k, h = Math.max(H, innerHeight / k), mx = Math.max(40, (w - 1760) / 2);
    const v = { W: w, H: h, mx, by: 22, cy: 166, cb: 24, side: 480, nar: 366 + Math.min(94, (w - 1440) / 4), ...(LAY[PAGE] ? LAY[PAGE](w, h, mx) : {}) };
    document.body.style.zoom = String(k); for (const q in v) document.body.style.setProperty('--' + q, q === 'hs' ? v[q] : Math.round(v[q] * 100) / 100 + 'px');
    SITE.size = v; dispatchEvent(new CustomEvent('sitesize', { detail: v }));
  };
  document.addEventListener('DOMContentLoaded', fit);
  addEventListener('resize', fit);

  // ---- light or dark: one choice for every page (sxs.night). The home turns where it stands, any other page has a twin
  const dark = () => { const v = localStorage.getItem('sxs.night'); return v === null ? null : v === '1'; }, HOMEP = /^(index|profile)$/.test(PAGE);
  const sync = () => { const nt = document.getElementById('nt'), d = dark(); if (nt && d !== null) nt.checked = NIGHT !== d; };
  // the address of the twin you want; the home and the profile keep their own
  const sided = href => { const u = new URL(href, location.href), d = dark(); if (d !== null && /\.html$/.test(u.pathname) && !/\/(index|profile)(-night)?\.html$/.test(u.pathname)) u.pathname = u.pathname.replace(/(-night)?\.html$/, d ? '-night.html' : '.html'); return u.href; };
  if (!HOMEP && sided(location.href) !== location.href) location.replace(sided(location.href));
  const turn_ = () => { const nt = document.getElementById('nt'), now = HOMEP && nt ? NIGHT !== nt.checked : NIGHT; localStorage.setItem('sxs.night', now ? '0' : '1'); if (HOMEP) sync(); else SITE.swap(sided(location.href)); };
  addEventListener('change', e => { if (e.target.id === 'nt') localStorage.setItem('sxs.night', NIGHT !== e.target.checked ? '1' : '0'); });
  addEventListener('storage', e => { if (e.key === 'sxs.night' && HOMEP) sync(); });

  // ---- a page that is covered draws nothing
  const raf = window.requestAnimationFrame.bind(window), caf = window.cancelAnimationFrame.bind(window), held = new Map();
  let asleep = false, n = 1e9;
  window.requestAnimationFrame = f => { if (!asleep) return raf(f); held.set(++n, f); return n; };
  window.cancelAnimationFrame = i => { if (!held.delete(i)) caf(i); };
  const sleep = on => { asleep = on; if (!on) { const l = [...held.values()]; held.clear(); l.forEach(f => raf(f)); } };

  // ---- ready: drawn, and the pictures you can see are loaded
  const ready = (async () => {
    let root;
    while (!((root = document.getElementById('dc-root')) && root.querySelector('.R, .sh, .clp, canvas, header'))) await wait(20);
    sync(); fit(); await wait(30);
    const seen = new Set();
    for (const e of root.querySelectorAll('*')) {
      const r = e.getBoundingClientRect(); if (!r.width || r.top > innerHeight || r.bottom < 0) continue;
      if (e.tagName === 'IMG') { if (e.src) seen.add(e.src); continue; }
      for (const m of getComputedStyle(e).backgroundImage.matchAll(/url\("([^"]+)"\)/g)) seen.add(m[1]);
    }
    const load = u => { const i = new Image(); i.src = u; return i.decode().catch(() => {}); };
    await Promise.race([Promise.all([document.fonts.ready, ...[...seen].filter(u => !u.startsWith('data:')).map(load)]), wait(2500)]);
  })();

  Object.assign(SITE, { ready, sleep, onpanel: null });
  if (up) { SITE.go = u => up.go(u); SITE.swap = u => up.swap(u); SITE.warm = u => up.warm(u); SITE.panel = on => up.panel(on); SITE.back = () => up.back(NIGHT); }
  else {
    // ---- the first page carries the others
    const KEEP = 5, path = u => { const x = new URL(u, location.href); return x.pathname.replace(/\/$/, '/index.html') + x.hash; };
    const views = new Map(), base = { win: window, el: null, at: 0 };
    let cur = base, turn = 0, top = 1, tick = 0, bar;
    views.set(path(location.href), base);
    if (!history.state) history.replaceState({ n: 0 }, '');
    const still = matchMedia('(prefers-reduced-motion:reduce)');

    const open = href => {
      const k = path(href); let v = views.get(k);
      if (v) return v;
      const el = document.createElement('iframe'); el.className = 'sv'; el.src = href; el.title = 'Page';
      v = { el, at: ++tick, win: null };
      v.up = (async () => {
        await new Promise(r => el.addEventListener('load', r, { once: true }));
        v.win = el.contentWindow;
        if (v.win.SITE) await Promise.race([v.win.SITE.ready, wait(8000)]);
        if (cur !== v) v.win.SITE && v.win.SITE.sleep(true);
      })();
      views.set(k, v); document.documentElement.appendChild(el);
      return v;
    };
    const tidy = () => { const l = [...views].filter(([, v]) => v.el && v !== cur).sort((a, b) => a[1].at - b[1].at); while (l.length > KEEP) { const [k, v] = l.shift(); v.el.remove(); views.delete(k); } };
    const fade = (el, from, to) => el.animate([{ opacity: from }, { opacity: to }], { duration: still.matches ? 0 : 240, easing: 'ease-out', fill: 'forwards' }).finished.catch(() => {});

    SITE.swap = u => { history.replaceState(history.state, '', u); show(u); };
    const show = async href => {
      if (sided(href) !== new URL(href, location.href).href) { href = sided(href); history.replaceState(history.state, '', href); }
      const t = ++turn, v = open(href);
      if (v !== cur) {
        const slow = setTimeout(() => { if (!bar) { bar = document.createElement('div'); bar.id = 'sbar'; document.documentElement.appendChild(bar); } bar.classList.add('on'); }, 160);
        if (v.up) await v.up;
        clearTimeout(slow); if (t === turn && bar) bar.classList.remove('on');
        if (t !== turn) return;                       // you already went somewhere else
      }
      const on = !!(history.state && history.state.p); if (v.win.SITE && v.win.SITE.onpanel) v.win.SITE.onpanel(on);
      document.title = v === base ? base.title : v.win.document.title;
      if (v === cur) return;
      const old = cur; cur = v; v.at = ++tick; v.win.SITE && v.win.SITE.sleep(false);
      if (v.el) { v.el.style.zIndex = ++top; v.el.style.visibility = 'visible'; await fade(v.el, 0, 1); }
      else { document.documentElement.classList.remove('cov'); document.body.style.visibility = ''; await fade(old.el, 1, 0); }
      if (cur !== old) {
        if (old.el) old.el.style.visibility = 'hidden'; else { document.body.style.visibility = 'hidden'; document.documentElement.classList.add('cov'); }
        old.win.SITE && old.win.SITE.sleep(true);
      }
      if (cur === v) v.win.focus();
      tidy();
    };
    base.title = document.title; document.addEventListener('DOMContentLoaded', () => base.title = document.title);

    const push = (s, u) => history.pushState({ n: ((history.state && history.state.n) || 0) + 1, ...s }, '', u);
    SITE.go = u => { if (path(u) === path(location.href)) { if (history.state && history.state.p) history.back(); return; } push({}, u); show(u); };
    SITE.warm = u => { u = sided(u); if (path(u) !== path(location.href)) open(u); };
    SITE.back = night => { if (history.state && history.state.n > 0) history.back(); else SITE.go(new URL(night ? 'index-night.html' : 'index.html', location.href).href); };
    SITE.panel = on => { const p = !!(history.state && history.state.p); if (on && !p) push({ p: 1 }, location.href); if (!on && p) { history.back(); return true; } return false; };
    addEventListener('popstate', () => show(location.href));
    const back = SITE.back; SITE.back = night => back(night === undefined ? NIGHT : night);
  }

  // ---- links
  // the sun and moon on the home turn the whole page: a link then leads to the page of the same time of day
  const flip = href => { if (dark() !== null) return sided(href); const u = new URL(href), nt = document.getElementById('nt'); if (nt && nt.checked) u.pathname = /-night\.html$/.test(u.pathname) ? u.pathname.replace('-night.html', '.html') : u.pathname.replace('.html', '-night.html'); return u.href; };
  const link = e => { const a = e.target.closest && e.target.closest('a[href]'); return a && a.origin === location.origin && !a.target ? a : null; }, page = a => /\.html$/.test(a.pathname) && a.getAttribute('href')[0] !== '#';
  addEventListener('click', e => {
    if (e.button || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
    const a = link(e); if (!a) return;
    const done = e.defaultPrevented; e.preventDefault(); if (done) return;
    if (a.dataset.mode) return turn_();
    if (a.dataset.back) SITE.back(); else if (page(a)) SITE.go(flip(a.href));
  });
  addEventListener('pointerdown', e => { const a = !e.button && link(e); if (a && page(a) && !a.dataset.back && !a.dataset.mode) SITE.warm(flip(a.href)); }, { passive: true });
  const seen = new Set();
  addEventListener('pointerover', e => {
    const a = link(e); if (!a || !page(a)) return;
    const u = flip(a.href).split('#')[0]; if (seen.has(u)) return;
    seen.add(u);
    const l = document.createElement('link'); l.rel = 'prefetch'; l.href = u; document.head.appendChild(l);
  }, { passive: true });
})();

// ---- home only: save your progress to a file, and load it back. Everything you set lives in this browser under sxs.*
(() => {
  if (document.currentScript.dataset.page !== 'index') return;
  const MINE = /^sxs[._][\w.]*$/, keys = () => Object.keys(localStorage).filter(k => MINE.test(k));
  const el = (tag, props, ...kids) => { const e = document.createElement(tag); Object.assign(e, props); e.append(...kids); return e; };
  addEventListener('DOMContentLoaded', () => {
    const say = el('p', {}), row = el('div', { className: 'svrow' });
    const file = el('input', { type: 'file', accept: '.json,application/json', hidden: true });
    const card = el('div', { id: 'svcard', hidden: true }, el('h2', { textContent: 'Your progress' }), say, row, file);
    const btn = (text, go, cls) => el('button', { type: 'button', textContent: text, onclick: go, className: cls || '' });
    const home = note => { say.textContent = note || 'It is kept in this browser. Save a copy to keep it safe or move it.'; row.replaceChildren(btn('Save to a file', save, 'go'), btn('Load a file', () => file.click())); };
    const save = () => {
      const data = Object.fromEntries(keys().map(k => [k, localStorage.getItem(k)]));
      const url = URL.createObjectURL(new Blob([JSON.stringify({ app: 'sxs-progress', v: 1, saved: new Date().toISOString(), data })], { type: 'application/json' }));
      const d = new Date(), two = n => String(n).padStart(2, '0');
      el('a', { href: url, download: `sword-x-staff-progress-${d.getFullYear()}-${two(d.getMonth() + 1)}-${two(d.getDate())}.json` }).click();
      setTimeout(() => URL.revokeObjectURL(url), 10000);
      home('Saved. Look in your downloads.');
    };
    const put = data => { const old = keys().map(k => [k, localStorage.getItem(k)]); const set = l => { keys().forEach(k => localStorage.removeItem(k)); l.forEach(([k, v]) => localStorage.setItem(k, v)); };
      try { set(Object.entries(data)); } catch { set(old); return home('This browser would not store it. Nothing changed.'); }
      (window.top || window).location.reload(); };
    file.onchange = async () => {
      const f = file.files[0]; file.value = ''; if (!f) return;
      let o; try { o = f.size < 4e6 ? JSON.parse(await f.text()) : null; } catch { o = null; }
      const data = o && o.app === 'sxs-progress' && o.v === 1 && o.data, list = data && typeof data === 'object' ? Object.entries(data) : [];
      if (!list.length || !list.every(([k, v]) => MINE.test(k) && typeof v === 'string')) return home('That is not a progress file. Nothing changed.');
      const when = new Date(o.saved);
      say.textContent = `Replace what is here with the copy${isNaN(when) ? '' : ' from ' + when.toLocaleDateString(undefined, { day: 'numeric', month: 'long', year: 'numeric' })}?`;
      row.replaceChildren(btn('Replace', () => put(data), 'go'), btn('Cancel', () => home()));
    };
    const open = el('button', { id: 'svbtn', type: 'button', title: 'Save or load your progress', onclick: () => { card.hidden = !card.hidden; if (!card.hidden) home(); } });
    open.setAttribute('aria-label', 'Save or load your progress');
    open.innerHTML = '<i></i>';      // the game's own account icon (Setting_Atlas/ImgIcon_Account), tinted by the stylesheet
    open.firstChild.style.webkitMaskImage = open.firstChild.style.maskImage = 'url(data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAADwAAAA6CAYAAADspTpvAAAE2klEQVR4nN2bW4hVVRjHf+t0MJGpRMbu9dI8JCSNZkTmk13wwaBCKMQehDMURL74YGGPRRpBkD0YGhUVRORLFNGVoDKKoHlIksauKJWaVMY4RZ0vPlk79qyz1tp7n9m38QeLOXvtfb69/mfdvvWtNUZE8DAObABuB64AzqZh0uU0xvwN/Ai8DbwE7M9rx3gE7wF6tIxAxah4/fMicA8wA/SLCP7C1i7zTLByAlgB/AH8FrLTmQ9ic7IE+AFYHHuok2rG81lsmpeBc2JNegyYKmDQ37bg/7bVAtYDb4Rq+AHOPB6N1fBh4JIzrIaVywDVNotuROwksNl+ftbp4zsLvPgv+56TwMXAdTZVzWrgFTdTCxJisxWdfNZRXLkS+HqIaUNZAJwLHKOeGo5OSzES4fjEzie6kXs7ROR+/WCM2ZXKf903Ajo1OeuWc53Hi/vHek3qQHwP/GyvdY4dBa4CRjJsLPQWRkJtsTleBT4G3rViE/HpSlKxa4A7gU0BOw8BjwzkSnvYJyLX6+9fMI2KyOMee9t9z7dF8MYhhLppmYjsT9nc5HuuDU1ap49PSrKl/fu1lN0BmhbsdQ5SJAPUmO23fwLH7axx3F6XNkpXzQ0RsWvs+vYm4EJPAOAUcAB4Bthd6K3SDDtFZFGgL+4SkWPuF/r9vjeJyLcisjZvX6cBsYcChVkiIh+GvhQRnPBwHsFd6sfnhy8C3gFWzsHu9tT8G8ToT0N9fGMHIJf3gLWxL+b01ZUbgfdDdjrUi3pQLndniS3IvtjNbuTeBPCl49bhuQ7ZTP4+BtxsP6u7eBoRMR4/PUjEV3dRf3sL8KT3bmQU9Xb6fr9vAglfst9LmGVHRNaJyIyUz1So/J3Ar3Q55fOLJ++2inyBMbtuHyD0srusF3PA9WaMMUULeEdEsHpRZ1ENGqM+6GbGCl/H7sNpL6oilrVhlPb5yrXSjdzzTnzJ6Jp3FE3N88vTzxhjxMa2zqMCRGTaV6a6a/ga5zq2UpoTxhiNljQueFXBOX1YdDvVKzhrxP3dM0prjImAP3x+hr11wNOOS6l5ZXPCzjCDBCbuoza+tFREOk5aGEgLbNqWNtR3EJELHGdgYClYArsLOR4i8gLwKfCr5/ZMICU8ARwlzL2e3b5S0aBekdXSKRHR5nDtkD7tLcBbGc+4Rspcse216wD/iz2CEyYDi4dYf78I2DhEoXp2j3quTFoPi2EESxnzcIQVzhbOXEVnim3S09rriM1simWIbUrwRECY1vB9Q9ocz31sQ8L0fSlHMC3GeGC62CPl0WtL1LLniVJq+qyCdz3YtOBeICx7pMJ3bm1C8LRtrr5fu0qxQdFGc6mOg4GFeJ2H4FanN+uqFnwpcMTJK8vJKIKpY1raEji8UrdY5amqa1hd0uWe/DcrWg7mYalusVZVwzsCzVu3QRs9nddJ7waUxJQ9tO3b7Mo6eVMlGzRoqIKfr2F3cMQG3ZtkRLtTckD8q1CkviDf2ai/eyp9PHWSr0meS/rwrSUZ/ChwyLTJvptmfSL4kLu8KnpsyBIK7VxNOxjteNaU7jq1COrR/JsjPNsYHec6ET1hjDlsjCl6LOgDe2K2tZgMv2OV3eHT/13CRjEXR85IqsPhowl30kWD8z9lCS4TdzcyFNAvC1fYNPD5f+eF6cCOoRv8AAAAAElFTkSuQmCC)';
    addEventListener('keydown', e => { if (e.key === 'Escape') card.hidden = true; });
    addEventListener('pointerdown', e => { if (!card.hidden && !card.contains(e.target) && !open.contains(e.target)) card.hidden = true; }, true);
    document.body.append(open, card);
  });
})();
