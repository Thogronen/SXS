// Clicks through the cabinet and reports cut text, small text, missing pictures and things that move. await cabTest(tabFrom, tabTo)
window.cabTest = async (a, b) => {
  const $ = (q, r = document) => [...r.querySelectorAll(q)], nap = ms => new Promise(r => setTimeout(r, ms)), bad = {}, add = (k, v) => { (bad[k] ??= new Map()).set(v, (bad[k].get(v) || 0) + 1); }; let n = 0, pos = {};
  const where = () => [isl, cls, f, v, t].join('/'); let isl, cls, f, v, t;
  const fixed = { bar: '.cbar', edit: '.cbt', det: '.det', btn: '.dbt', stars: '.pk7', bosses: '.fbt', c1: '.clz', r2: '.r2 .eb:last-of-type' };
  const look = () => { n++;
    $('.cab *').forEach(e => { if (!e.childNodes.length || ![...e.childNodes].some(c => c.nodeType === 3 && c.textContent.trim())) return; const r = e.getBoundingClientRect(); if (!r.width) return; const fs = parseFloat(getComputedStyle(e).fontSize); if (fs < 12) add('small', e.textContent.slice(0, 20)); if (e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).display !== 'inline') add('cut', e.textContent.slice(0, 40)); if (/NaN|undefined|null|Infinity/.test(e.textContent)) add('broken', e.textContent.slice(0, 40)); });
    const D = $('.det')[0]; if (D.scrollWidth > D.clientWidth + 1) add('panel too wide', where()); $('.sh9').forEach(e => { if (e.scrollWidth > e.clientWidth + 1) add('shelf too wide', where()); });
    $('.det b,.det i,.det span').forEach(e => { const r = e.getBoundingClientRect(), d = D.getBoundingClientRect(); if (r.width && r.right > d.right + 1) add('outside panel', e.textContent.slice(0, 30) || e.className); });
    $('.nm4>div').forEach(e => { if (e.scrollWidth > e.clientWidth + 1) add('number too wide', e.textContent); });
    $('.im,.chi,.ban,.rsx').forEach(e => { if (e.offsetWidth && getComputedStyle(e).backgroundImage === 'none' && !/\bmt\b/.test(e.className)) add('no picture', e.className); });
    D.scrollTop = 0; for (const [k, q] of Object.entries(fixed)) { const e = $(q)[0]; if (!e || !e.offsetWidth) continue; const r = e.getBoundingClientRect(), p = [r.x, r.y].map(Math.round).join(); if (pos[k] && pos[k] !== p) add('moved', k + ' ' + pos[k] + ' > ' + p); pos[k] ??= p; } };
  for (t = a; t < b; t++) { $('.r2 .eb')[t].click(); await nap(20);
    for (isl = 0; isl < 8; isl++) { $('.isz .cp')[isl].click(); await nap(0);
      for (cls = 0; cls < 4; cls++) { const C = $('.clz .cp')[cls]; if (C.classList.contains('gone')) continue; C.click(); await nap(0);
        for (f = 0; f < 8; f++) { const F = $('.fbt'); if (f === 7) { if (!isl) continue; F[3].click(); } else if (f < 2) F[f].click(); else { if (!$('.evd').length) F[2].click(); await nap(0); if (!$('.evd').length) { F[2].click(); await nap(0); } $('.evd button')[f - 2].click(); } await nap(0);
          for (v = 0; v < 3; v++) { $('.fbt')[4 + v].click(); await nap(0); if (n % 5 === 4 && $('.bk9').length) { $('.bk9')[0].click(); await nap(0); look(); }
            const L = $('.rcl'); if (L.length) { L[(n * 7) % L.length].click(); await nap(0); if (n % 3 === 0) { $('.pk7 button')[n % 7].click(); await nap(0); } } look(); } } } } }
  return JSON.stringify({ n, bad: Object.fromEntries(Object.entries(bad).map(([k, m]) => [k, [...m].slice(0, 12)])) });
};
