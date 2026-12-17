// The page's rules: what tier a relic gets, which cards to show, in what order. No page code, no fights.
// A "view" supplies the choices and the computed values:
//   view = { page, island, cls ("Any" or a line), mode, maxStars, marking, stars(id), gain(island, cls, id, stars) }
// gain() returns undefined while a value is still being worked out.

export const T = ["SSS", "SS", "S", "A", "B", "C", "D"];
export const S = 2, D_ = 6;
export const KINDS = ["Damage", "HP", "Defence and resistance", "Speed", "No combat stats"];
/** The island 2 classes each island 1 class splits into. */
export const PARENT = { Shushi: "Fashi", Xianzhe: "Fashi", Huwei: "Zhanshi", Doushi: "Zhanshi" };

export const linesAt = (view, island = view.island) => Object.keys(view.page.classes[island]);
export const chosen = (view) => view.cls === "Any" ? linesAt(view) : [view.cls];
export const pool = (view, element, island = view.island) =>
  Object.keys(view.page.relics).filter(i => view.page.relics[i].el === element && view.page.relics[i].island <= island);

const cutCache = new WeakMap();
/** The fourth best value of an element with no stars: the yardstick, so your stars move no one else. */
function cut(view, island, cls, element) {
  let cache = cutCache.get(view);
  if (!cache) cutCache.set(view, cache = new Map());
  const key = `${island}|${cls}|${element}`;
  if (!cache.has(key)) {
    const values = pool(view, element, island).map(i => view.gain(island, cls, i, 0) ?? 0).sort((a, b) => b - a);
    cache.set(key, values[Math.min(3, values.length - 1)]);
  }
  return cache.get(key);
}

/** Best four of its element is S, the rest by their share of the fourth pick's value. */
export function tier(view, cls, id, s = view.stars(id), island = view.island) {
  const c = cut(view, island, cls, view.page.relics[id].el);
  const v = view.gain(island, cls, id, s) ?? view.gain(island, cls, id, 0) ?? 0;
  if (v > 0 && v >= c) {
    const over = c > 0 ? v / c : 1;
    return over >= 2.5 ? 0 : over >= 1.5 ? 1 : S;
  }
  const share = c > 0 ? v / c : 0;
  return share >= .75 ? S + 1 : share >= .5 ? S + 2 : share >= .25 ? S + 3 : D_;
}

/** Best tier for the chosen class; with no class chosen, the best any class gets. */
export const bestTier = (view, id) => Math.min(...chosen(view).map(k => tier(view, k, id)));

/** The higher tiers, S or better, that more stars would reach: the fewest stars for each. */
export function upgrades(view, cls, id) {
  const out = [];
  let top = tier(view, cls, id);
  for (let s = view.stars(id) + 1; s <= 6; s++) {
    if (view.gain(view.island, cls, id, s) === undefined) continue;
    const t = tier(view, cls, id, s);
    if (t < top && t <= S) { out.push({ star: s, tier: t }); top = t; }
  }
  return out;
}

/** What changed when you reached this island: "new", the old tier, or null. */
export function since(view, id, lines = chosen(view)) {
  const r = view.page.relics[id], now = view.island;
  if (now === 0 || r.island === 99) return null;
  if (r.island === now) return "new";
  const top = Math.min(...lines.map(k => tier(view, k, id)));
  const was = Math.min(...lines.map(k => tier(view, now === 1 ? PARENT[k] : k, id, view.stars(id), now - 1)));
  return was === top ? null : was;
}

/** One card per relic in each tier it can sit in. need: stars -> the classes that get it there with that many. */
export function entries(view, id, lines) {
  const own = view.stars(id), found = new Map();
  for (const k of lines) {
    const list = [{ tier: tier(view, k, id), star: own },
      ...(view.marking ? [] : upgrades(view, k, id).filter(u => u.star <= view.maxStars))];
    for (const u of list) {
      if (!found.has(u.tier)) found.set(u.tier, { id, tier: u.tier, need: new Map(), now: false });
      const c = found.get(u.tier);
      if (!c.need.has(u.star)) c.need.set(u.star, []);
      c.need.get(u.star).push(k);
      if (u.star === own) c.now = true;          // you can have this today
    }
  }
  const all = [...found.values()], useful = all.filter(c => c.tier < D_);     // D only when nothing better exists
  return useful.length ? useful : all;
}

const worth = (view, cls, id, s = view.stars(id)) => view.gain(view.island, cls, id, s) ?? view.gain(view.island, cls, id, 0) ?? 0;

/** Cards for some relics, strongest first. */
export function cards(view, ids, lines) {
  const power = (id) => lines.reduce((sum, k) => sum + worth(view, k, id), 0);
  return [...ids].sort((a, b) => power(b) - power(a)).flatMap(id => entries(view, id, lines));
}

/** Elements in the order to fill them for the chosen class. */
export function fillOrder(view) {
  const elements = view.page.elements;
  if (view.cls === "Any") return elements;
  const score = (e) => pool(view, e).map(i => Math.max(0, worth(view, view.cls, i)))
    .sort((a, b) => b - a).slice(0, 4).reduce((x, y) => x + y, 0);
  return [...elements].sort((a, b) => score(b) - score(a));
}

/** The four to wear per element, from everything available (without stars) or only what you own. */
export function wearList(view, onlyOwned, owns) {
  const value = (i) => worth(view, view.cls, i, onlyOwned ? view.stars(i) : 0);
  return fillOrder(view).map(element => ({ element,
    ids: pool(view, element).filter(i => !onlyOwned || owns(i)).sort((a, b) => value(b) - value(a)).slice(0, 4) }));
}

/** One of your four strongest marked relics of its element (chosen class). */
export function isPick(view, id, owns) {
  if (view.cls === "Any" || view.marking || !owns(id)) return false;
  return pool(view, view.page.relics[id].el).filter(owns)
    .sort((a, b) => worth(view, view.cls, b) - worth(view, view.cls, a)).slice(0, 4).includes(String(id));
}

/** What a relic boosts, read off its first stat. */
export function kind(view, id) {
  const main = (view.page.relics[id].s[view.island] ?? "").split(/, /)[0];
  if (!main) return KINDS[4];
  if (/reduction|resist|Defence|block chance|block strength|Dodge|Effect RES/i.test(main)) return KINDS[2];
  return /\bHP\b/.test(main) ? KINDS[1] : /Speed/.test(main) ? KINDS[3] : KINDS[0];
}

/** A stat line with stars applied: element stats grow less than the rest. */
export function withStars(text, s) {
  if (!s) return text;
  const element = / (damage|resistance) /.test(text);
  const m = s === 6 ? (element ? 2 : 4) : 1 + s * (element ? .1 : .2);
  return text.replace(/\+([\d,.]+)(%?)/, (_, n, pct) => {
    const v = Number(n.replace(/,/g, "")) * m;
    return "+" + (pct ? v.toFixed(1) + "%" : Math.round(v).toLocaleString("en-US"));
  });
}
