// Runs wiki.js over the full data once, at update time, and writes what each question will answer:
// per view only the fields that view reads, per thing its card and finished scaling tables.
import fs from 'node:fs';
const [dataFile, scripts, outFile] = process.argv.slice(2);
const D = JSON.parse(fs.readFileSync(dataFile, 'utf8'));
const full = D.T;
let seen = null;   // thing -> Set of fields read, or "thing:group" for a link group whose members were read
const note = k => seen && seen.add(k);
const spy = (t, i) => {
  const links = t[7].map((g, j) => new Proxy(g, { get(o, p) { if (p === '1') note(`${i}|7.${j}`); return o[p]; } }));
  return new Proxy(t, { get(o, p) { if (/^\d$/.test(p)) note(`${i}|${p}`); return p === '7' ? links : o[p]; } });
};
D.T = full.map(spy);
const src = fs.readFileSync(scripts + '/wiki.js', 'utf8');
const strips = fs.readFileSync(scripts + '/strips_js.tmp', 'utf8');
const W = new Function('D', 'START', 'DCLogic', strips + '\n' + src + '\nreturn { Component, TOPICS, scaling, place, relics, ITEMS };')(D, {}, class {});
const c = new W.Component(); c.ph = false; c.all = {};

const stub = i => ({ 0: full[i][0], 1: full[i][1], 2: full[i][2], 3: full[i][3], 4: full[i][4] });
const entries = keys => {
  const T = {};
  for (const k of keys) {
    const [i, f] = k.split('|'), [n, j] = f.split('.'), e = T[i] || (T[i] = stub(+i));
    if (n === '7') { e[7] || (e[7] = full[i][7].map(g => [g[0], []])); if (j != null) e[7][+j] = full[i][7][+j]; }
    else e[n] = full[i][n];
  }
  return T;
};
const glossary = o => Object.fromEntries([...JSON.stringify(o).matchAll(/\ue001(\d+)\ue002/g)].map(m => [m[1], D.gl[m[1]]]));

const views = {};
for (const [v] of W.TOPICS) {
  const isls = ['isles', 'monsters', 'relics', 'gear'].includes(v) ? [0, 1, 2, 3, 4, 5, 6, 7, ...(v === 'relics' || v === 'gear' ? [8] : [])] : v === 'dishes' ? [-1, 0, 1, 2, 3, 4, 5, 6, 7] : [0];
  const subs = v === 'skills' ? [0, 1, 2] : v === 'dishes' ? [0, 1] : v === 'items' ? W.ITEMS.map((_, i) => i) : [0];
  for (const isl of isls) for (const sub of subs) {
    Object.assign(c.s, { v, isl, sub, q: -1, f: -1, el: -1, cl: '', c: null });
    seen = new Set(); const first = c.first(); seen = new Set();   // choosing the first card reads every link: keep that here
    c[v]();
    if (v === 'items' && sub === 1) for (let f = 0; f < D.boxes.length; f++) { c.s.f = f; c[v](); }
    const out = { first, T: entries(seen), D: {} };
    seen = null;
    if (v === 'isles') out.D = { isl: D.isl[isl], shop: D.shops[isl], coin: D.coin[isl] };
    if (v === 'gems') out.D = { gems: D.gems, merge: D.merge };
    if (v === 'news') out.D = { news: D.news };
    out.gl = glossary(out);
    views[`${v}.${isl}.${sub}`] = out;
  }
}

const things = full.map((t, i) => {
  seen = null;
  const T = { [i]: { ...stub(i), 5: t[5], 6: t[6], 7: t[7], 8: t[8] } };
  for (const [, l] of t[7]) for (const r of l) { const k = Array.isArray(r) ? r[0] : r; if (k !== i) T[k] = { ...stub(k), 8: full[k][8] }; }
  const sks = Object.fromEntries((t[8].sk || []).map(k => [k, D.sks[k]]));
  const sc = D.sc.by[i] ? W.scaling(i) : '';      // the card's own numbers; its sliders work on them
  const out = { T, sks, sc };
  out.gl = glossary(out);
  return out;
});

const pics = l => l.filter(i => full[i][3] != null).map(i => full[i][3]);
const face = Object.fromEntries(W.TOPICS.filter(t => t[0] !== 'isles').map(([k, , l]) => [k, k === 'gems' ? D.gems.map(g => full[g.i][3]) : pics(l)]));
const sample = (l, n) => Array.from({ length: n }, (_, j) => l[Math.floor(j * l.length / n)]);
// what the page itself may hold: names of islands, sheets, filter words. No table.
const ids = Object.fromEntries(['mons', 'gear', 'gsets', 'gshard', 'tech', 'charm', 'fx', 'pets', 'dishes', 'ing', 'mats', 'cur', 'tools', 'box'].map(k => [k, D[k]]));   // numbers only, no contents
const pub = { ...ids, relics: W.relics, api: 1, T: [], day: D.day, K: D.K, ci: D.ci, ei: D.ei, rar: D.rar, sh: D.sh, slots: D.slots, boxes: D.boxes, ...(D.news ? { news: 1 } : {}),
  isl: D.isl.map(x => ({ n: x.n, cls: x.cls })),
  face: Object.fromEntries(Object.entries(face).map(([k, l]) => [k, { 1: sample(l, 1), 3: sample(l, 3) }])) };
fs.writeFileSync(outFile, JSON.stringify({ pub, views, things }));
console.log(`${Object.keys(views).length} views, ${things.length} things`);
