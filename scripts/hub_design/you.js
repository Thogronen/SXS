// You: one character for every page. Your outfits are kept here, and every open page follows when one changes. On the site this is part of the profile.
// an outfit: g body (m or f), k the skins it is drawn from, w wings; m and f: the wardrobe's own list of what is worn, per body
const YOU = (() => { const KEY = 'sxs.you', fns = new Set(), v = { at: 0, list: YOUSTART }, name = x => typeof x === 'string' && /^[\w-]+$/.test(x);
  const take = s => { try { const o = JSON.parse(s), ok = Array.isArray(o.list) && o.list.length && o.list.every(x => (x.g === 'm' || x.g === 'f') && Array.isArray(x.k) && x.k.every(name) && (!x.w || name(x.w))); if (!ok) return false; v.list = o.list; v.at = Math.max(0, Math.min(o.list.length - 1, o.at | 0)); return true; } catch { return false; } }, tell = from => fns.forEach(f => f(v, from));
  try { take(localStorage.getItem(KEY)); } catch {}      // a page that may not keep anything still has its character
  window.addEventListener('storage', e => { if (e.key === KEY && e.newValue && take(e.newValue)) tell(); });
  return { v, now: () => v.list[v.at], on: f => { fns.add(f); return () => fns.delete(f); }, set: (o, from) => { Object.assign(v, o); try { localStorage.setItem(KEY, JSON.stringify(v)); } catch {} tell(from); }, next: () => YOU.set({ at: (v.at + 1) % v.list.length }) }; })();
window.__you = YOU;
