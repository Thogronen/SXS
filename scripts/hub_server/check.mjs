// The thin page fed by the answers must draw exactly what the full page draws: every view, filter and card.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const here = path.dirname(fileURLToPath(import.meta.url)), root = path.join(here, '..', '..'), hub = path.join(root, 'scripts', 'hub_design');
const read = f => fs.readFileSync(f, 'utf8');
const pageData = f => { const s = read(f), a = s.indexOf('const D = ') + 10, b = s.indexOf(', START = ', a); return [JSON.parse(s.slice(a, b)), s.slice(b, s.indexOf('</script>', b))]; };
const [fullD, code] = pageData(path.join(hub, 'out_site', 'wiki.html'));
const [thinD, thinCode] = pageData(path.join(root, 'work', 'server_bundle', 'pages', 'wiki.html'));
const B = JSON.parse(read(path.join(root, 'work', 'server_bundle', 'wiki.json')));
const src = thinCode.slice(thinCode.indexOf('\n') + 1);
const boot = D => new Function('PART', 'RSP', 'D', 'START', 'DCLogic', 'document', 'getComputedStyle', src + '\nreturn { Component, take, full, sct, D };')({ wrap: C => C }, { matches: false }, D, {}, class {}, {}, () => ({ fontSize: '20px' }));
const F = boot(structuredClone(fullD)), bad = [];
const cardOf = (W, s) => {
  const e = { dataset: {}, style: { setProperty() {} }, classList: { toggle() {} }, querySelector: q => q === '.cdb' ? { querySelector: () => null, querySelectorAll: () => [], children: [] } : null, set innerHTML(v) { this.h = v; }, get innerHTML() { return this.h; } };
  const c = new W.Component(); Object.assign(c.s, s); c.all = {}; c.ph = false; c.group = () => {}; c.fit = () => {};
  c.el = { querySelector: () => e, querySelectorAll: () => [] }; c.card(); return e.h;
};
let n = 0;
for (const [key, view] of Object.entries(B.views)) {
  const [v, isl, sub] = key.split('.'), T = boot(structuredClone(thinD)); T.take(structuredClone(view));
  const d = view.D; if (d.isl) { Object.assign(T.D.isl[isl], d.isl); T.D.shops[isl] = d.shop; T.D.coin[isl] = d.coin; } if (d.gems) { T.D.gems = d.gems; T.D.merge = d.merge; } if (d.news) T.D.news = d.news;
  const base = { v, isl: +isl, sub: +sub, q: -1, f: -1, el: -1, cl: '', c: null, lv: 2 };
  const states = [base, ...[0, 1, 2, 3, 4, 5, 6].map(q => ({ ...base, q })), ...[0, 1, 2, 3, 4, 5].map(f => ({ ...base, f })), { ...base, el: 0 }];
  for (const s of states) {
    const draw = (W, pre) => { const c = new W.Component(); Object.assign(c.s, s); c.ph = false; c.pre = pre; try { return c[v](); } catch (e) { return 'ERR ' + e.message; } };
    const a = draw(F), b = draw(T, view); n++;
    if (a !== b) { bad.push(`view ${key} q=${s.q} f=${s.f} el=${s.el}`); break; }
  }
  const c = new F.Component(); Object.assign(c.s, base); c.ph = false;
  if (c.first() !== view.first) bad.push(`first card ${key}`);
}
let cards = 0;
for (let i = 0; i < B.things.length; i++) {
  const T = boot(structuredClone(thinD)), r = structuredClone(B.things[i]);
  T.take(r); Object.assign(T.D.T[i], r.T[i]); T.full.add(i); T.sct[i] = r.sc;
  for (const lv of [2, 5]) {
    const s = { v: 'relics', isl: 1, c: i, lv };
    let a, b; try { a = cardOf(F, s); b = cardOf(T, s); } catch (e) { bad.push(`card ${i}: ${e.message}`); break; }
    cards++; if (!a || a.length < 100) { bad.push(`empty card ${i}`); break; }
    if (a !== b) { bad.push(`card ${i} lv ${lv}`); break; }
  }
}
// the page itself holds no table
for (const k of ['sc', 'sks', 'gl', 'shops', 'merge', 'gems', 'coin']) if (thinD[k]) bad.push(`page holds ${k}`);
if (thinD.T.length) bad.push('page holds things');
console.log(`${n} views and ${cards} cards compared, ${bad.length} differences`);
for (const b of bad.slice(0, 15)) console.log('  ' + b);
process.exit(bad.length ? 1 : 0);
