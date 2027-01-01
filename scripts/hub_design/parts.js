// Website only. A page holds no tables: it asks for the part it shows (one island, one class, one relic) and keeps it while it is open.
// PART(family, key) gives the part. While a page first draws it waits for it; after that the screen stays as it is until the part has come.
const PART = (() => {
  const V = 'BUILD', have = new Map(), need = new Set(), WAIT = { part: 1 }; let soft = false, busy = null, side = 0;
  const url = k => 'p/' + k.replace(/[^\w./,-]/g, encodeURIComponent) + '?v=' + V;
  const stuck = many => { if (document.getElementById('stuck')) return; const d = document.createElement('div'); d.id = 'stuck'; d.setAttribute('role', 'alert'); d.style.cssText = 'position:fixed;left:50%;bottom:84px;translate:-50% 0;z-index:9999;display:flex;align-items:center;gap:12px;padding:10px 10px 10px 18px;border-radius:14px;background:#2f2f31;color:#f3f3ea;font:600 15px/20px Asap Condensed,sans-serif;box-shadow:0 10px 30px rgba(10,12,20,.45)';
    d.textContent = many ? 'That was a lot at once. Wait a minute.' : 'No connection right now.'; const b = document.createElement('button'); b.textContent = 'Try again'; b.style.cssText = 'border:0;border-radius:9px;padding:8px 14px;background:#e4e793;color:#2a2a2a;font:inherit;cursor:pointer'; b.onclick = () => location.reload(); d.append(b); document.body ? document.body.append(d) : addEventListener('DOMContentLoaded', () => document.body.append(d)); };
  const ask = k => { const x = new XMLHttpRequest(); x.open('GET', url(k), false); try { x.send(); } catch { stuck(false); throw new Error('part ' + k); } if (x.status !== 200) { if (x.status === 404) { have.set(k, null); return null; } stuck(x.status === 429); throw new Error('part ' + k + ' ' + x.status); } const v = JSON.parse(x.responseText); have.set(k, v); return v; };
  // what this page asked for while it first drew, the last time with this island, class and fight: the first question brings all of it along. Without it every question waits for the one before
  const PG = (location.pathname.split('/').pop() || 'index.html').replace(/(-night)?(\.html)?$/, ''), WK = 'parts.warm', J = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } }, VW = J('sxs.view', {}), AT = [PG, VW.isl | 0, VW.cls | 0, VW.f | 0].join('|'), used = new Set();
  const HOME = ['home.pets/@', 'home.relics/@', 'home.skills/@', 'home.sets/@', 'home.boss/@', 'home.pets/1', 'home.relics/1', 'home.skills/1'], FIRST = { index: HOME, profile: HOME, map: ['map/@', 'map/1'], recipes: ['map/@'], pets: ['pets.tree/0', 'pets.tree/1', 'pets.tree/2', ...['Shushi', 'Xianzhe', 'Huwei', 'Doushi'].map(c => 'pets.fight/0.@.' + c)] };
  let warm = (w => w.v === V && w[AT] || (FIRST[PG] || []).map(k => k.replace('@', VW.isl | 0)))(J(WK, {}));
  addEventListener('load', () => setTimeout(() => { const o = J(WK, {}), n = o.v === V ? o : { v: V }; if (used.size && !n[AT]) { const k = Object.keys(n).filter(q => q !== 'v'); if (k.length > 40) k.slice(0, 20).forEach(q => delete n[q]); n[AT] = [...used].slice(0, 30); try { localStorage.setItem(WK, JSON.stringify(n)); } catch {} } }, 2500));
  const now = k => { used.add(k); const l = [...new Set([k, ...warm])].filter(q => !have.has(q)); warm = [];
    if (l.length > 1) { const x = new XMLHttpRequest(); x.open('GET', 'p/_/' + l.map(q => encodeURIComponent(q.replace('/', '~'))).join() + '?v=' + V, false); try { x.send(); const d = x.status === 200 ? JSON.parse(x.responseText) : {}; l.forEach(q => { const v = d[q.replace('/', '~')]; if (v != null) have.set(q, v); }); } catch {} if (have.has(k)) return have.get(k); }
    return ask(k); };
  const one = async (k, n = 0) => { try { const r = await fetch(url(k)); if (r.ok) return have.set(k, await r.json()); if (r.status === 404) return have.set(k, null); if (r.status === 429) { stuck(true); throw 0; } } catch (e) { if (e === 0 || n > 2) { if (e !== 0) stuck(false); throw new Error('part ' + k); } } await new Promise(r => setTimeout(r, 400 * (n + 1))); return one(k, n + 1); };
  const load = () => busy ||= Promise.all([...need].map(k => one(k))).finally(() => { need.clear(); busy = null; });
  const P = (f, key) => { const k = f + '/' + key; if (have.has(k)) { if (!soft) used.add(k); return have.get(k); } if (!soft) return now(k); need.add(k); throw WAIT; };
  P.has = (f, key) => have.has(f + '/' + key);
  // ask for several at once, so that one screen never waits twice
  P.all = (f, keys) => { const miss = keys.filter(k => !have.has(f + '/' + k)); if (miss.length && soft) { miss.forEach(k => need.add(f + '/' + k)); throw WAIT; } return keys.map(k => P(f, k)); };
  // many small ones in few questions, out of sight: null when they are all here already
  P.some = (f, keys) => { const miss = keys.filter(k => !have.has(f + '/' + k)); if (!miss.length) return null; const packs = []; for (let i = 0; i < miss.length; i += 40) packs.push(miss.slice(i, i + 40)); side++;
    return Promise.all(packs.map(async l => { const r = await fetch(url(f + '/' + l.join())); if (!r.ok) throw new Error('parts ' + r.status); const d = await r.json(); l.forEach(k => have.set(f + '/' + k, (l.length > 1 ? d[k] : d) ?? null)); })).finally(() => side--); };
  P.busy = () => !!busy || side > 0;
  P.wrap = C => class extends C { renderVals() { if (!this.pv_) return this.pv_ = super.renderVals(); const was = soft; soft = true;
    try { return this.pv_ = super.renderVals(); } catch (e) { if (e !== WAIT) throw e; load().then(() => this.forceUpdate(), () => 0); return this.pv_; } finally { soft = was; } } };
  // a place that is fetched when it is looked at; what a page writes there itself stays
  const lazy = (o, k, get) => Object.defineProperty(o, k, { enumerable: true, configurable: true, get, set: v => Object.defineProperty(o, k, { enumerable: true, configurable: true, writable: true, value: v }) });
  // a nested table of which only the keys are here (parts.py tree): 1 = a part, {'=': x} = x itself
  P.tree = (f, sh, pre = '') => { const o = Array.isArray(sh) ? [] : {}; for (const k of Object.keys(sh)) { const v = sh[k], at = pre + k; if (v === 1) lazy(o, k, () => P(f, at)); else if ('=' in v) o[k] = v['=']; else o[k] = P.tree(f, v, at + '.'); } return o; };
  // some fields of one thing: its name and picture are here, the rest comes when it is opened
  P.fields = (o, l, part) => { for (const k of l) lazy(o, k, () => part()[k]); };
  P.mend = (d, f) => (f(d), d);
  // an array whose places are fetched when they are looked at
  P.list = (n, get) => { const a = []; for (let i = 0; i < n; i++) Object.defineProperty(a, i, { enumerable: true, get: () => get(i) }); return a; };
  return P;
})();
