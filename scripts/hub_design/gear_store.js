// Your gear, kept in one place: the Gear page writes it, every page that shows gear follows. On the site this is part of the profile.
// v = null until something is changed; then { items, worn, plus, gems, weeks, mine }: worn = place in items per slot, mine = you entered something yourself
const GEAR = (() => { const KEY = 'sxs.gear', fns = new Set(), num = x => typeof x === 'number' && isFinite(x), pair = x => Array.isArray(x) && /^\w+$/.test(x[0]) && num(x[1]); let v = null;
  const take = s => { try { const o = JSON.parse(s), ok = Array.isArray(o.items) && o.items.length < 400 && o.items.every(t => num(t.id) && num(t.s) && num(t.lv) && num(t.mu) && num(t.mu2) && typeof t.n === 'string' && !/[<>&"]/.test(t.n) && pair(t.m) && pair(t.c) && Array.isArray(t.l) && t.l.every(pair)) && o.worn.length === 5 && o.worn.every((i, s) => o.items[i] && o.items[i].s === s) && o.plus.length === 5 && o.plus.every(num) && o.gems.length === 5; if (!ok) return false; v = o; return true; } catch { return false; } };
  const tell = from => fns.forEach(f => f(v, from)); try { take(localStorage.getItem(KEY)); } catch { }
  window.addEventListener('storage', e => { if (e.key === KEY && e.newValue && take(e.newValue)) tell(); });
  return { get v() { return v; }, on: f => { fns.add(f); return () => fns.delete(f); }, set: (o, from) => { v = o; try { localStorage.setItem(KEY, JSON.stringify(v)); } catch { } tell(from); } }; })();
window.__gear = GEAR;
