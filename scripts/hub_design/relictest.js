// Clicks through every island, class, fight, element, star view; reports cut-off text, text under 10px, overlaps and missing pictures
window.relicTest = async (phone) => {
  const D = document, all = (s, r = D) => [...r.querySelectorAll(s)], tick = () => new Promise(r => setTimeout(r, 25)), bad = {}, add = (k, m) => { (bad[k] = bad[k] || new Set()).add(m); }; let n = 0;
  const tx = e => e.textContent.trim(), by = (sel, t) => all(sel).find(b => tx(b).startsWith(t));
  const check = (tag, root) => { n++; const vis = e => { const r = e.getBoundingClientRect(); return r.width && r.height; };
    const leaf = all('*', root).filter(e => e.childElementCount === 0 && tx(e) && vis(e) && !['STYLE', 'SCRIPT', 'TITLE'].includes(e.tagName));
    for (const e of leaf) { const t = tx(e); if (/undefined|NaN|\{\{|null/.test(t)) add('badtext', tag + ': ' + t); if (parseFloat(getComputedStyle(e).fontSize) < 10) add('small', t);
      let p = e; for (let i = 0; i < 3 && p; i++, p = p.parentElement) if (p.scrollWidth > p.clientWidth + 1 && getComputedStyle(p).display !== 'inline' && !/scr3|sc /.test(p.className)) { add('cut', (p.className || p.tagName) + ': ' + t); break; } }
    const L = leaf.map(e => [e, e.getBoundingClientRect()]); for (let i = 0; i < L.length; i++) for (let j = i + 1; j < Math.min(L.length, i + 14); j++) { const a = L[i][1], b = L[j][1]; if (Math.min(a.right, b.right) - Math.max(a.left, b.left) > 1 && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 3) L[i][0].closest('p') !== L[j][0].closest('p') || !L[i][0].closest('p') ? add('overlap', tx(L[i][0]) + ' / ' + tx(L[j][0])) : 0; }
    for (const e of all('.im', root)) if (vis(e) && !/ mt|cv| no\b/.test(e.className) && getComputedStyle(e).backgroundImage === 'none') add('nopic', e.className); };
  const pn = D.querySelector(phone ? '.pan' : '.pn'), pick = async f => { if (phone) { D.querySelector('.chp').click(); await tick(); } f(); await tick(); if (phone) { D.querySelector('.shd').click(); await tick(); } };
  const isl = phone ? '.gi4:nth-of-type(1) button' : null, sec = phone ? () => all('.sht')[0] : () => D.querySelector('.flt');
  const btn = t => all('button', sec()).find(b => tx(b).startsWith(t));
  const I = ['Verdantglade', 'Cinder Ridge', 'Aqualis', 'Loong Haven', 'Aethyris', 'Harpadia', 'Ignis', 'Aeperis'], E = ['Wind', 'Water', 'Fire', 'Light', 'Dark'];
  const classes = async () => { if (phone) { D.querySelector('.chp').click(); await tick(); } const g = phone ? all('.gi4')[1] : null; const names = (phone ? all('button', g) : all('.ti.c button')).map(tx); if (phone) { check('sheet', D.querySelector('.sht')); D.querySelector('.shd').click(); await tick(); } return names; };
  for (const i of I) { await pick(() => btn(i).click()); for (const c of await classes()) { await pick(() => btn(c).click()); for (const f of ['Monsters', 'Arena']) { await pick(() => btn(f).click()); for (const v of ['No stars', 'As I have them', 'All stars']) { await pick(() => btn(v).click());
    for (const [ei, e] of E.entries()) { (phone ? all('.dkx button') : all('.ebt2 button'))[ei].click(); await tick(); check([i, c, f, v, e].join(), D.querySelector('.rl3')); if (!all('.rwb,.bd2').length) add('empty', [i, c, f, v, e].join());
      if (v === 'As I have them') { const r = all('.rel').filter(x => x.querySelector('.rs')); const q = r[phone ? n % r.length : (ei * 4 + n % 4) % r.length]; if (q) { q.click(); await tick(); check('detail ' + [i, c, f, q.title].join(), D.querySelector(phone ? '.fpg' : '.rl3')); const st = all(phone ? '.st7 button' : '.pc .bst2'); if (st.length) { st[st.length - 1].click(); await tick(); check('detail 6', D.querySelector(phone ? '.fpg' : '.rl3')); } (phone ? D.querySelector('.fhd button') : all('.pg .lnk')[0]).click(); await tick(); } } } }
    all('.tb3 button').find(b => tx(b) === 'Sets').click(); await tick(); check('sets ' + [i, c, f].join(), D.querySelector('.rl3')); all('.tb3 button').find(b => tx(b) === 'Relics').click(); await tick(); } } }
  return JSON.stringify({ n, bad: Object.fromEntries(Object.entries(bad).map(([k, s]) => [k, [s.size, [...s].slice(0, 12)]])) });
};
