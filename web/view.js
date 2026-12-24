// Draws the page and keeps the reader's choices. Rules come from rules.js, numbers from the workers (pool.js).
import * as R from "./rules.js";
import { VS, STAT } from "./icons.js";
import { Pool } from "./pool.js";

const Q = { Blue: "#4a90e2", Purple: "#9b59d0", Orange: "#e8862e", Gold: "#d9ac1f", Red: "#d64541" };
const STAT_INPUTS = [["Attack", "ATK"], ["Defence", "DEF"], ["MaxHp", "HP"], ["Speed", "SPD"]];
const SHORT = [[/^base /, ""], [/ %/, ""], [/resistance/i, "res"], [/Elemental/, "Elem"], [/Physical/, "Phys"], [/Defence/, "Def"],
  [/Attack/, "Atk"], [/Speed/, "Spd"], [/damage boost/, "dmg"], [/damage reduction/, "dmg cut"], [/crit damage/, "crit dmg"],
  [/Mastery/, "Mast"]];
const CHUNK = 40;                          // relics per worker task

const load = (key, fallback) => { try { return JSON.parse(localStorage.getItem(key)) ?? fallback; } catch (e) { return fallback; } };
const save = (key, value) => { try { localStorage.setItem(key, JSON.stringify(value)); } catch (e) {} };

/** Where the reader's relic marks and stats live. The site passes the shared profile instead. */
export class LocalStore {
  relics() {
    const saved = load("sxs-relics", {});
    return Array.isArray(saved) ? Object.fromEntries(saved.map(i => [i, 0])) : saved;
  }
  setRelics(value) { save("sxs-relics", value); }
  stats() { return load("sxs-stats", {}); }
  setStats(value) { save("sxs-stats", value); }
}

/** source: the worker library as text, or a function that makes a worker (see Pool). */
/** relic_values (optional): the build-time values file (scripts/relic_values.py). With it the relic gains are looked up, not calculated;
 *  without it (the single-file page, or ?model=old on the site) the workers calculate them as before. */
export function startPage({ page, game, rules, wasm, relic_values }, source, store = new LocalStore()) {
  const pre = relic_values || null;
  const { T, KINDS } = R;

  // ---------------------------------------------------------------- choices
  const owned = new Map(Object.entries(store.relics()));
  // store.island / store.setIsland (optional, the site's shared setup): island as 1-based number
  const startIsland = Math.min(Math.max(0, (store.island?.() ?? 2) - 1), page.islands.length - 1);
  const state = { island: startIsland, cls: "Any", mode: "PvE", view: "Relics", from: new Set([startIsland]), own: "all", elem: undefined,
    marking: false, maxStars: load("sxs-maxstars", 6), sheet: store.stats() };
  const owns = (id) => owned.has(String(id));
  const stars = (id) => Number(owned.get(String(id)) || 0);

  let pool, view;
  function makeView() {                    // a new object each draw: the rules cache their yardsticks on it
    const mode = state.mode;
    return { page, island: state.island, cls: state.cls, mode, maxStars: state.maxStars, marking: state.marking, stars,
      gain: pre ? (island, cls, id, s) => pre.values[island]?.[mode]?.[cls]?.[id]?.[s]
        : (island, cls, id, s) => pool.results[`${island}|${cls}|${mode}`]?.g[id]?.[s] };
  }
  function newPool() {
    pool?.stop();
    if (pre) { pool = { results: {}, want() {}, stop() {} }; return; }          // nothing to calculate: values and sets come from the file
    const { relics, special, ...slim } = page;               // workers need no icons or texts
    pool = new Pool(source, { game, rules, page: slim, sheet: state.sheet, wasm }, () => refresh(),
      (message) => status(`Calculation failed: ${message}`));
  }

  const classes = () => page.classes[state.island];
  const lineKeys = () => Object.keys(classes());

  // ---------------------------------------------------------------- what has to be calculated
  const chunks = (list) => Array.from({ length: Math.ceil(list.length / CHUNK) }, (_, i) => list.slice(i * CHUNK, (i + 1) * CHUNK));

  /** { first: needed before drawing, then: fills in the star upgrades } as worker tasks. */
  function needs() {
    return pre ? { first: [], then: [] } : needsAll();
  }
  function needsAll() {
    const first = [], then = [];
    const jobs = [[state.island, R.chosen(view)]];
    if (state.island > 0) {                // "was tier X" compares with the region before
      const prev = state.island - 1;
      jobs.push([prev, [...new Set(R.chosen(view).map(k => prev === 0 ? R.PARENT[k] : k))]]);
    }
    for (const [island, lines] of jobs) {
      const ids = Object.keys(page.relics).filter(i => page.relics[i].island <= island);
      for (const cls of lines) {
        const key = `${island}|${cls}|${state.mode}`;
        const gains = (items, tag) => ({ type: "gains", name: `${key}|${tag}`, key, island, cls, mode: state.mode, items });
        chunks(ids).forEach((c, n) => first.push(gains(c.map(i => [i, 0]), `0|${n}`)));
        chunks(ids.filter(i => stars(i))).forEach(c => first.push(gains(c.map(i => [i, stars(i)]),
          "own|" + c.map(i => i + ":" + stars(i)))));
        if (island !== state.island) continue;
        if (state.view === "Sets") first.push({ type: "sets", name: `${key}|sets`, key, island, cls, mode: state.mode });
        else if (!state.marking)
          for (let s = 1; s <= 6; s++) chunks(ids).forEach((c, n) => then.push(gains(c.map(i => [i, s]), `${s}|${n}`)));
      }
    }
    return { first, then };
  }
  const done = (t) => t.type === "sets" ? !!pool.results[t.key]?.sets
    : t.items.every(([id, s]) => pool.results[t.key]?.g[id]?.[s] !== undefined);

  // ---------------------------------------------------------------- small helpers
  const el = (tag, props = {}, ...kids) => { const n = Object.assign(document.createElement(tag), props); n.append(...kids); return n; };
  const tierColor = (t) => `var(--${T[t]})`;
  const emblem = (k) => {
    const s = el("i", { className: "emblem", title: classes()[k].name });
    s.style.background = classes()[k].color;
    s.append(el("img", { src: classes()[k].icon, alt: classes()[k].name }));
    return s;
  };
  const elIcon = (e, title) => el("img", { src: VS[e], alt: e, title: title || e, className: "eli" });
  const ord = (n) => n + (n % 100 > 10 && n % 100 < 14 ? "th" : ["th", "st", "nd", "rd"][n % 10] || "th");

  // ---------------------------------------------------------------- tooltip and marking
  const tip = document.getElementById("tip");
  let pinned = null;
  const hide = () => { tip.hidden = true; pinned = null; };

  function place(node, clickable) {
    tip.style.pointerEvents = clickable ? "auto" : "none";
    tip.hidden = false;
    const b = node.getBoundingClientRect(), w = tip.offsetWidth, h = tip.offsetHeight;
    tip.style.left = Math.max(6, Math.min(b.left, innerWidth - w - 6)) + "px";
    tip.style.top = (b.bottom + h + 8 < innerHeight ? b.bottom + 6 : Math.max(6, b.top - h - 6)) + "px";
  }

  function show(node, id, lines) {
    const r = page.relics[id], s = node.dataset.star ? Number(node.dataset.star) : stars(id);
    const jumps = state.cls !== "Any" && !r.other ? R.upgrades(view, state.cls, id) : [];
    tip.style.setProperty("--q", Q[r.q] || "#888");
    tip.replaceChildren(el("b", { textContent: r.n }),
      el("div", { className: "dim", textContent: `${r.q} ${r.el} relic` }),
      ...lines.map(([text, cls]) => el("div", { textContent: text, className: cls || "" })),
      ...(r.s.length ? [...r.s[state.island].split(/, (?=[A-Z])/).map(x => el("div", { className: "stat", textContent: R.withStars(x, s) })),
        el("div", { className: "dim", textContent: `stats at relic level ${page.islands[state.island].level}, ${s} stars` })] : []),
      ...(jumps.length ? [el("div", { textContent: jumps.map(v => `${T[v.tier]} at ${v.star}★`).join(", ") })] : []));
    place(node, false);
  }

  function setOwned(id, s) {
    s === null ? owned.delete(String(id)) : owned.set(String(id), s);
    store.setRelics(Object.fromEntries(owned));
    refresh(true);
  }

  // while marking, a tap asks how many stars the relic has
  function picker(node, id) {
    const button = (text, s) => {
      const b = el("button", { className: "chip", textContent: text,
        ariaPressed: String(s === null ? !owns(id) : owns(id) && stars(id) === s) });
      b.addEventListener("click", () => setOwned(id, s));
      return b;
    };
    tip.style.setProperty("--q", Q[page.relics[id].q] || "#888");
    tip.replaceChildren(el("b", { textContent: page.relics[id].n }),
      el("div", { className: "bar" }, button("Not mine", null), ...[0, 1, 2, 3, 4, 5, 6].map(s => button(s + "★", s))));
    place(node, true);
  }

  function hover(n, id, lines) {
    n.addEventListener("pointerenter", e => { if (e.pointerType === "mouse" && !pinned) show(n, id, lines); });
    n.addEventListener("pointerleave", e => { if (e.pointerType === "mouse" && !pinned) tip.hidden = true; });
    n.addEventListener("click", e => {             // a tap shows what it does, or, while marking, sets stars
      e.stopPropagation();
      if (pinned === n) return hide();
      pinned = n;
      state.marking ? picker(n, id) : show(n, id, lines);
    });
  }

  function markOwned(n, id) {
    if (!owns(id)) return;
    n.classList.add("have");
    n.dataset.stars = `${stars(id)}★`;
  }

  // ---------------------------------------------------------------- cards
  const statLines = (id, s = stars(id)) => (page.relics[id].s[state.island] || "").split(/, (?=[^\d])/).filter(Boolean)
    .map(t => R.withStars(t, s)).map(t => el("span", { textContent: SHORT.reduce((x, [a, b]) => x.replace(a, b), t) }));

  // what a region's bosses attack with, most common first
  const hitIcons = (s) => state.mode !== "PvE" ? []
    : [...s.hits.matchAll(/(\w+) (\d+)%/g)].map(m => elIcon(m[1], `${m[1]}: ${m[2]}% of boss attacks`));

  // resistance only matters against that kind of hit: tag it, and fade the tag if this region's bosses never use it
  function conditions(id) {
    const text = page.relics[id].s[state.island] || "", hits = page.islands[state.island].hits;
    const share = (name) => +((hits.match(new RegExp(name + " (\\d+)%")) || [0, 0])[1]);
    return [...text.matchAll(/(Wind|Water|Fire|Light|Dark|Physical|Elemental) resistance/gi)].map(m => {
      const e = m[1][0].toUpperCase() + m[1].slice(1).toLowerCase();
      const n = e === "Elemental" ? 100 - share("Physical") : share(e);
      return el("span", { className: "cond" + (state.mode === "PvE" && !n ? " idle" : "") },
        elIcon(e, "Resists " + e + (state.mode === "PvE" ? `: ${n}% of boss attacks here` : "")));
    });
  }

  const home = (id) => page.relics[id].island;
  const homeTag = (id) => home(id) === 99 ? [] : [el("span", { className: "home" + (home(id) > state.island ? " later" : ""),
    textContent: page.islands[home(id)].name + (page.relics[id].task ? " · task" : ""),
    title: page.relics[id].task ? "task relic, from this region's chests" : "from this region's chests" })];

  const face = (id) => [el("img", { src: page.relics[id].img, alt: "", loading: "lazy" }),
    el("span", { className: "nm", textContent: page.relics[id].n })];

  // not ranked: its own text only
  function plainCard(id) {
    const r = page.relics[id];
    const n = el("button", { className: "r", ariaLabel: r.n + ", not ranked" }, ...face(id));
    n.style.setProperty("--q", Q[r.q] || "#888");
    hover(n, id, [[r.other[state.island]], [r.why, "dim"]]);
    markOwned(n, id);
    return n;
  }

  // a relic from a region you have not reached: what it gives, no tier yet
  function laterCard(id) {
    const n = el("div", { className: "r" }, ...face(id), el("span", { className: "stats" }, ...statLines(id)), ...homeTag(id),
      el("span", { className: "conds" }, ...conditions(id)));
    n.style.setProperty("--q", Q[page.relics[id].q] || "#888");
    markOwned(n, id);
    return n;
  }

  /** A ranked card. who = classes it is for; star set = a card for a tier that needs more stars than you have. */
  function relicCard(id, top, who = null, star = null) {
    const r = page.relics[id];
    const label = `${r.n}, tier ${T[top]}` + (who ? " for " + who.map(k => classes()[k].name).join(", ") : "") +
      (star === null ? "" : ` at ${star} stars`);
    const n = el("button", { className: "r", ariaLabel: label }, ...face(id),
      ...(state.elem === "All" && state.view !== "Sets" ? [el("span", { className: "elem " + r.el }, elIcon(r.el), " " + r.el)] : []),
      el("span", { className: "stats" }, ...statLines(id, star ?? stars(id))), ...homeTag(id),
      el("span", { className: "conds" }, ...conditions(id)));
    if (R.isPick(view, id, owns)) n.classList.add("pick");
    const was = star === null ? R.since(view, id, who ?? R.chosen(view)) : null;     // changed when you reached this region
    if (was !== null) {
      const text = was === "new" ? "NEW" : (was > top ? "▲ was " : "▼ was ") + T[was];
      n.append(el("span", { className: "since " + (was === "new" ? "new" : was > top ? "up" : "down"), textContent: text }));
    }
    n.style.setProperty("--q", Q[r.q] || "#888");
    const badge = el("span", { className: "badge", textContent: T[top] });
    badge.style.background = tierColor(top);
    n.append(badge);
    n.dataset.id = id;
    n.dataset.key = id + (who ? "|" + who.join() : "") + (star === null ? "" : "*" + star);
    if (star !== null) n.dataset.star = star;
    const lines = r.task ? [[r.task[state.island]]] : [];
    hover(n, id, lines);
    n.addEventListener("focus", () => { if (!state.marking) show(n, id, lines); });
    markOwned(n, id);                     // every copy of a relic you own says so
    return n;
  }

  /** A card in the grid, from rules.entries(). */
  function card(c) {
    const counts = [...c.need.keys()].sort((a, b) => a - b);
    const who = counts.flatMap(s => c.need.get(s));
    const n = relicCard(c.id, c.tier, who, c.now ? null : counts[0]);
    if (state.cls !== "Any") {
      if (counts[0] !== stars(c.id)) n.append(el("span", { className: "need" }, el("b", { textContent: counts[0] + "★" })));
    } else n.append(el("span", { className: "strip" }, ...lineKeys().map(k => {
      const s = counts.find(x => c.need.get(x).includes(k));
      return el("span", { className: s === undefined ? "off" : "" }, emblem(k), el("b", { textContent: s === undefined ? "–" : s + "★" }));
    })));
    n.dataset.key = c.id + "/" + c.tier;
    return n;
  }

  // ---------------------------------------------------------------- sections
  // one list: tiers down the side, what the relic boosts across the top (stacked with labels on a narrow screen)
  function grid(items) {
    if (!items.length) return [];
    const kindOf = (c) => R.kind(view, c.id);
    const kinds = KINDS.filter((k, i) => i < 4 || items.some(c => kindOf(c) === k));   // same columns everywhere
    const rows = T.map((name, t) => ({ name, t, cells: kinds.map(k => items.filter(c => c.tier === t && kindOf(c) === k)) }))
      .filter(r => r.cells.some(l => l.length));
    const out = el("div", { className: "grid" },
      el("div", { className: "row head" }, el("div", { className: "tier" }),
        el("div", { className: "cells" }, ...kinds.map(k => el("div", { className: "cell", textContent: k })))),
      ...rows.map(r => {
        const label = el("div", { className: "tier", textContent: r.name });
        label.style.color = tierColor(r.t);
        return el("div", { className: "row" }, label, el("div", { className: "cells" }, ...r.cells.map((list, i) =>
          el("div", { className: "cell" + (list.length ? "" : " none") }, el("span", { className: "klabel", textContent: kinds[i] }),
            el("div", { className: "icons" }, ...list.map(card))))));
      }));
    out.dataset.need = kinds.length * 236 + 110;
    out.classList.toggle("stack", kinds.length > 4 || innerWidth < +out.dataset.need);
    out.style.setProperty("--cols", `repeat(${kinds.length}, 236px)`);
    return [out];
  }

  const mine = (id) => state.own === "all" || state.marking || owns(id);
  const picked = (order) => state.elem === "All" || order.includes(state.elem) ? state.elem : order[0];

  function relicSections() {
    const order = R.fillOrder(view), lines = R.chosen(view), any = state.cls === "Any";
    if (state.elem === "All") return [el("section", {}, el("h2", { textContent: "All elements" }),
      ...grid(R.cards(view, page.elements.flatMap(e => R.pool(view, e)).filter(mine), lines)))];
    const element = picked(order), n = order.indexOf(element);
    const head = any ? el("h2", { textContent: element })
      : el("h2", {}, element + " ", el("span", { textContent: n === 0 ? "fill this first" : `${ord(n + 1)} to fill` }));
    return [el("section", {}, head, ...grid(R.cards(view, R.pool(view, element).filter(mine), lines)))];
  }

  function setSections() {
    const have = (s) => s.pieces.filter(owns).length;
    const rank = (q) => ["Red", "Gold", "Orange", "Purple", "Blue"].indexOf(q);
    const shownEl = picked(page.elements);
    const from = [...state.from].sort((a, b) => a - b);    // never beyond the chosen region
    const list = page.sets.filter(s => from.includes(s.island))
      .filter(s => (shownEl === "All" || s.el === shownEl) && (state.own === "all" || state.marking || have(s)))
      .sort((a, b) => rank(a.q) - rank(b.q) || page.elements.indexOf(a.el) - page.elements.indexOf(b.el) || a.id - b.id);
    // what the bonus is worth once a step is met (it includes the steps before), at the chosen region
    const gains = (s, i) => {
      const lines = R.chosen(view);
      return [["kill", "faster kills"], ["live", "longer survival"]].map(([k, title], j) => {
        const v = (lines.reduce((x, c) => x + (pre ? pre.sets[state.island][state.mode][c] : pool.results[`${state.island}|${c}|${state.mode}`].sets)[s.id][0][i][j], 0) / lines.length)
          .toFixed(1).replace("-0.0", "0.0");
        return el("td", { className: "gain" + (+v ? "" : " zero") }, v + "%", el("img", { src: STAT[k], alt: title, title, className: "stat_i" }));
      });
    };
    // a piece from a later region than the one you are looking at has no tier there yet, so it is only named
    const piece = (id) => page.relics[id].other ? plainCard(id) : home(id) > state.island ? laterCard(id)
      : relicCard(id, R.bestTier(view, id));
    const setCard = (s) => el("div", { className: "set" },
      el("h3", {}, ...(page.elements.includes(s.el) ? [elIcon(s.el), " "] : []), s.name + (have(s) ? ` — ${have(s)}/4` : "")),
      el("div", { className: "icons" }, ...s.pieces.map(piece)),
      el("table", {}, ...["4 owned", "4 × 3★", "4 × 6★"].map((name, i) => {
        const on = have(s) === 4 && s.pieces.every(id => stars(id) >= [0, 3, 6][i]);
        return el("tr", { className: on ? "on" : "" }, el("td", { className: "step", textContent: (on ? "✓ " : "") + name }),
          el("td", { textContent: s.bonus[i].replace("base ", "").replace(" %", "") }), ...gains(s, i));
      })));
    const title = from.length > state.island && from.length > 1 ? "All sets"
      : `Sets from ${from.map(i => page.islands[i].name).join(", ")}`;
    return [el("section", {}, el("h2", { textContent: `${title} (${list.length})` }), ...list.map(setCard))];
  }

  // idle, loot and single-boss relics: shown with their own text, not ranked
  function specialSections() {
    const shownEl = picked(R.fillOrder(view));
    const list = page.special.filter(r => shownEl === "All" || r.el === shownEl);
    if (!list.length) return [];
    return [el("section", {}, el("h2", {}, "Idle, loot and single-boss relics"),
      el("div", { className: "special" }, ...list.map(r => el("div", {}, el("img", { src: r.img, alt: "", loading: "lazy" }),
        el("span", {}, el("b", { textContent: r.n }), el("br"), r.text[state.island], ` (${r.six} at 6★)`,
          el("br"), el("span", { className: "dim", textContent: "From: " + r.from }))))))];
  }

  // the four to wear per element: everything available by this region (compared without stars), or only your marks
  function wearSections() {
    if (state.marking) return [];
    const cls = state.cls, only = state.own === "owned";
    const basis = cls === "Any" ? "pick a class above" : `${classes()[cls].name} at ${page.islands[state.island].name} · ` +
      (only ? "from the relics you marked, at your stars" : "from everything available by now, without stars");
    const head = el("h2", {}, "What to wear ", el("span", { textContent: basis }));
    if (cls === "Any") return [el("section", {}, head)];
    const rows = R.wearList(view, only, owns).filter(r => r.ids.length).map(r => el("div", { className: "wear" }, elIcon(r.element),
      ...r.ids.map(i => el("span", {}, el("img", { src: page.relics[i].img, alt: "" }),
        page.relics[i].n + (only && stars(i) ? ` ${stars(i)}★` : "") + (page.relics[i].task ? " (task)" : "")))));
    if (!rows.length) rows.push(el("p", { className: "dim", textContent: "Use “Mark what I own” first." }));
    return [el("section", {}, head, ...rows)];
  }

  // ---------------------------------------------------------------- controls
  function goIsland(value) {                     // keep the set regions within reach, and show the new one
    const all = state.from.size === state.island + 1;
    state.from = new Set(page.islands.map((_, i) => i).filter(i => i <= value && (all || i === value || state.from.has(i))));
    state.island = value;
    if (state.cls !== "Any" && !classes()[state.cls]) state.cls = "Any";
  }

  function controls() {
    const bar = (key, options) => el("div", { className: "bar" }, ...options.map(([value, ...label]) => {
      const b = el("button", { className: "chip", ariaPressed: String(state[key] === value) }, ...label);
      b.addEventListener("click", () => {
        if (key === "island") { goIsland(value); store.setIsland?.(value + 1); }
        else state[key] = value;
        if (key === "maxStars") save("sxs-maxstars", value);
        refresh(true, key === "island");
      });
      return b;
    }));
    const row = (label, ...kids) => el("div", { className: "ctl" }, el("span", { textContent: label }), ...kids);
    const mark = el("button", { className: "chip mark", ariaPressed: String(state.marking),
      textContent: state.marking ? "Done marking" : "Mark what I own" });
    mark.addEventListener("click", () => { state.marking = !state.marking; refresh(true); });

    const inputs = el("div", { className: "stats-in" }, ...STAT_INPUTS.map(([key, label]) => {
      const input = el("input", { type: "number", min: 1, value: state.sheet[key] ?? game.player.sheet[key], inputMode: "numeric" });
      input.addEventListener("change", () => {
        const v = Number(input.value);
        if (v > 0 && v !== game.player.sheet[key]) state.sheet[key] = v; else delete state.sheet[key];
        store.setStats(state.sheet);
        newPool();
        refresh(true);
      });
      return el("label", {}, label, input);
    }));

    const box = document.getElementById("controls");
    box.replaceChildren(
      el("div", { className: "views" }, ...["Relics", "Sets"].map(v => {
        const b = el("button", { textContent: v, ariaPressed: String(state.view === v) });
        b.addEventListener("click", () => { state.view = v; refresh(true); });
        return b;
      })),
      row("Region", bar("island", page.islands.map((s, i) => [i, `${i + 1} · ${s.name} `, ...hitIcons(s),
        el("small", { textContent: ` Lv${s.level}`, title: "relic level compared" })]))),
      row("Class", bar("cls", [["Any", "Any class"], ...lineKeys().map(k => [k, emblem(k), " " + classes()[k].name])])),
      row("Fight", bar("mode", [["PvE", "PvE"], ["PvP", "PvP"]])),
      row("Stats", inputs),
      row("Show", bar("own", [["all", "Everything"], ["owned", `Only mine (${owned.size})`]]), mark));
    if (state.marking) {         // quick fill: far fewer taps than marking relics one by one
      const quick = (text, run) => {
        const b = el("button", { className: "chip", textContent: text });
        b.addEventListener("click", () => { run(); store.setRelics(Object.fromEntries(owned)); refresh(true); });
        return b;
      };
      const upTo = Object.keys(page.relics).filter(i => page.relics[i].island <= state.island && !page.relics[i].task);
      box.append(row("Quick fill",
        quick(`Own all up to here (${upTo.length}), keep stars`, () => upTo.forEach(i => { if (!owned.has(i)) owned.set(i, 0); })),
        quick("Clear all marks", () => owned.clear())));
    }
    // several regions at once, up to the chosen one; at least one stays on
    const fromBar = () => {
      const reached = page.islands.slice(0, state.island + 1).map((_, i) => i);
      const chip = (label, pressed, next) => {
        const b = el("button", { className: "chip", ariaPressed: String(pressed), textContent: label });
        b.addEventListener("click", () => { state.from = new Set(next); refresh(true); });
        return b;
      };
      return el("div", { className: "bar" }, chip("All", state.from.size === reached.length, reached),
        ...reached.map(i => {
          const rest = [...state.from].filter(x => x !== i);
          return chip(page.islands[i].name, state.from.has(i), !state.from.has(i) ? [...state.from, i] : rest.length ? rest : [i]);
        }));
    };
    if (pre) box.append(el("div", { className: "howto" }, el("b", { textContent: "Values from the build, simulated, not checked against the game." }),
      el("div", { textContent: (pre.character?.model || "") + ". Regions 4 to 8 are unchecked. Your stat inputs do not change these values (the stats of each region come from its recommended combat rating)." })));
    if (state.view === "Sets") box.append(row("Sets from", fromBar()));
    if (state.view === "Relics") box.append(row("Stars up to", bar("maxStars", [0, 1, 2, 3, 4, 5, 6].map(s => [s, s + "★"]))),
      el("div", { className: "howto" },
        el("b", { textContent: "There is never a single best four; it depends on the fight, so swap as needed." }),
        el("div", { textContent: "Without stars, better picks are a small gain (roughly 5 to 20% faster kills). Heavily starred relics matter much more." })));
    return box;
  }

  function elementTabs(order) {
    const shownEl = picked(order);
    return el("div", { className: "views elements" }, ...["All", ...order].map((name, i) => {
      const b = el("button", { textContent: state.view === "Sets" || state.cls === "Any" || !i ? name : `${i} ${name}`,
        ariaPressed: String(shownEl === name) });
      b.addEventListener("click", () => { state.elem = name; refresh(true); });
      return b;
    }));
  }

  function legend() {
    const key = (mark, text) => el("span", { className: "key" }, el("b", { textContent: mark }), " " + text);
    document.getElementById("legend").replaceChildren(...(
      state.marking ? [key("", "Tap a relic you own and pick its stars. Saved in this browser only.")] :
      state.view === "Sets" ? [] :
      [key("S", "worth a slot: as good as the fourth best of its element with no stars"), key("SS SSS", "1.5 or 2.5 times that"),
        key("A B C", "at least 75, 50 or 25 percent of it"), key("D", "less"), key("2★", "stars needed"), key("–", "never gets there")]));
  }

  // ---------------------------------------------------------------- drawing
  function status(text, fraction) {
    const box = document.getElementById("status");
    box.replaceChildren(...(fraction === undefined ? [] : [el("progress", { max: 1, value: fraction })]), text);
  }

  function draw(slide) {
    hide();
    const before = new Map();
    if (slide) document.querySelectorAll("#out .r").forEach(n => {
      before.set(n.dataset.key, n.getBoundingClientRect());
      if (!before.has(n.dataset.id)) before.set(n.dataset.id, before.get(n.dataset.key));
    });
    document.body.style.setProperty("--card", (state.cls === "Any" ? 197 : 195) + (state.elem === "All" && state.view !== "Sets" ? 14 : 0) + "px");
    const order = state.view === "Sets" ? page.elements : R.fillOrder(view);
    controls().append(elementTabs(order));
    legend();
    document.getElementById("out").replaceChildren(...(state.view === "Sets" ? setSections()
      : [...wearSections(), ...relicSections(), ...specialSections()]));
    if (before.size && !matchMedia("(prefers-reduced-motion: reduce)").matches)
      document.querySelectorAll("#out .r").forEach(n => {
        const a = before.get(n.dataset.key) || before.get(n.dataset.id), b = n.getBoundingClientRect();
        if (!a || b.top > innerHeight + 200 || b.bottom < -200) return;
        n.animate([{ transform: `translate(${a.left - b.left}px,${a.top - b.top}px)` }, { transform: "none" }],
          { duration: 450, easing: "ease-in-out" });
      });
  }

  let drawn = { ready: false, complete: false }, wanted = null;

  /** changed: the reader did something. Otherwise a batch of results came in. */
  function refresh(changed = false, slide = false) {
    if (changed) {
      view = makeView();
      wanted = needs();
      pool.want([...wanted.first, ...wanted.then]);
      drawn = { ready: false, complete: false, slide };
    }
    const all = [...wanted.first, ...wanted.then];
    const left = all.filter(t => !done(t)).length;
    if (!wanted.first.every(done)) {
      if (changed) { controls(); document.getElementById("out").classList.add("stale"); }
      status("Calculating…", 1 - left / all.length);
      return;
    }
    // draw when there is enough, and once more when the star upgrades are in (never under an open pop-up)
    if (!drawn.ready || (!left && !drawn.complete && !pinned)) {
      view = makeView();
      document.getElementById("out").classList.remove("stale");
      draw(drawn.slide);
      drawn = { ready: true, complete: !left };
    }
    status(left ? "Working out what more stars would do…" : "", left ? 1 - left / all.length : undefined);
  }

  tip.addEventListener("click", e => e.stopPropagation());
  addEventListener("click", hide);
  addEventListener("scroll", hide, { passive: true });
  addEventListener("keydown", e => { if (e.key === "Escape") hide(); });
  addEventListener("resize", () => document.querySelectorAll(".grid").forEach(g =>
    g.classList.toggle("stack", +g.dataset.need > 1100 || innerWidth < +g.dataset.need)));

  /** The store was changed elsewhere (profile edited or imported): read it again. */
  function reload() {
    owned.clear();
    for (const [id, s] of Object.entries(store.relics())) owned.set(id, s);
    const sheet = store.stats();
    if (JSON.stringify(sheet) !== JSON.stringify(state.sheet)) { state.sheet = sheet; newPool(); }
    const island = store.island?.();
    const moved = island !== undefined && island - 1 !== state.island && island - 1 < page.islands.length;
    if (moved) goIsland(island - 1);
    refresh(true, moved);
  }

  newPool();
  refresh(true);
  return { state, reload, hide };
}
