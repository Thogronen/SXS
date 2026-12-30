// Your gear, kept in one place: the profile and the Gear page both write it, and every page that shows gear follows.
// One bag per class (sxs.gear.0 to .3); the Archmage on Aqualis has its own (sxs.gear). GEAR.use(bag) says which one v and set() are about.
// v = null until something is changed; then { items, worn, plus, gems, weeks, mine }: worn = place in items per slot, mine = you entered something yourself
const GEAR = (() => { const K0 = 'sxs.gear', fns = new Set(), num = x => typeof x === 'number' && isFinite(x), pair = x => Array.isArray(x) && /^\w+$/.test(x[0]) && num(x[1]), all = {}; let at = K0;
  const read = s => { try { const o = JSON.parse(s), ok = Array.isArray(o.items) && o.items.length < 400 && o.items.every(t => num(t.id) && num(t.s) && num(t.lv) && num(t.mu) && num(t.mu2) && typeof t.n === 'string' && !/[<>&"]/.test(t.n) && pair(t.m) && pair(t.c) && Array.isArray(t.l) && t.l.every(pair)) && o.worn.length === 5 && o.worn.every((i, s) => o.items[i] && o.items[i].s === s) && o.plus.length === 5 && o.plus.every(num) && o.gems.length === 5; return ok ? o : null; } catch { return null; } };
  const get = k => { if (!(k in all)) { all[k] = null; try { all[k] = read(localStorage.getItem(k)); } catch { } } return all[k]; }, tell = (from, k) => fns.forEach(f => f(all[k], from, k));
  window.addEventListener('storage', e => { if (e.key && (e.key === K0 || /^sxs\.gear\.[0-3]$/.test(e.key))) { const v = e.newValue ? read(e.newValue) : null; if (v || !e.newValue) { all[e.key] = v; tell(null, e.key); } } });
  // which bag: for the Archmage on Aqualis its own, otherwise the one of your class; a Mage or Warrior on Verdantglade already carries the later one's
  const bag = (isl, cls) => isl === 2 && !cls ? K0 : K0 + '.' + (isl ? cls : cls < 2 ? 0 : 2);
  const put = (k, o, from) => { all[k] = o; try { localStorage.setItem(k, JSON.stringify(o)); } catch { } tell(from, k); };
  return { get v() { return get(at); }, get at() { return at; }, use: k => { at = k; }, bag, get, put, on: f => { fns.add(f); return () => fns.delete(f); }, set: (o, from) => put(at, o, from) }; })();
window.__gear = GEAR;
