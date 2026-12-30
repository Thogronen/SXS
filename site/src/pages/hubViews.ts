/** Interactive Strategy & Power Chart, Paid Packs & Budget, and Calendar/Checklist/Map Relic Drops views.
 * 100% client-side, static JSON backed, zero CLI or backend required.
 */
import { dataTable, infoPill, sectionCard } from "../kit/index.ts";

interface CurvePoint { day: number; rank: string; level: number; cp: number; }
interface CurveSeries { id: string; name: string; color: string; points: CurvePoint[]; }
interface CurvesData { source: string; series: CurveSeries[]; }

interface PriceRow {
  item: string; id: number; shop_buy: number; max_walk_away: number;
  sell_above_10pct: number; sell_above_20pct: number; tag: string;
}
interface ToggleDef { id: string; label: string; default: boolean; }
interface PresetDef { id: string; name: string; description: string; toggles: Record<string, boolean>; }
interface StrategyGuideData {
  benchmark: { start_day: number; end_day: number; final_cp: number; rank: string; level: number };
  tax_brackets: { up_to: number | null; normal_rate: number; membership_rate: number }[];
  prices: PriceRow[];
  toggles: ToggleDef[];
  presets: PresetDef[];
}

interface PackItem { id: number; name: string; count: number; dawn_each: number; }
interface PackRow {
  id: string; category: string; cadence?: string; monthly_usd?: number; name: string; usd: number; days: number;
  buy_limit: number; note: string; items: PackItem[]; dawn_equiv: number; dawn_per_usd: number;
}
interface PaidPacksData { count: number; valuation_note: string; packs: PackRow[]; }

interface CalendarEvent {
  type: string; id: number; name: string; start_day: number; end_day: number;
  duration_days: number; schedule: string;
}
interface CalendarUnlock { day: number; kind: string; name: string; }
interface CalendarData {
  region: string; default_server_start: string;
  settings: { assist_daily: number; friend_weekly: number; plot_boost_daily: number; boss_daily: number };
  events: CalendarEvent[]; unlocks: CalendarUnlock[];
  hunts: { index: number; start_day: number; end_day: number; free_per_week: number; tier5_total_needed: number }[];
  region_date_note: string;
}

interface RelicDrop { map_entity_group: number; random_reward_id: number; quality: string; default_gacha_ids: number[]; chance_per_throw: number; }
interface MapRelicData {
  total_seal_chance_per_throw: number;
  base_weight_total: number;
  maps: Record<string, { map_id: number; total_relic_chance_per_throw: number; drops: RelicDrop[] }>;
}

const fmt = (n: number) => Math.round(n).toLocaleString("en-US");
const fmtD = (n: number) => n.toFixed(2);
const fmtM = (n: number) => n >= 1e6 ? `${(n / 1e6).toFixed(2)}M` : n >= 1e3 ? `${(n / 1e3).toFixed(0)}K` : String(Math.round(n));

const cache = new Map<string, Promise<unknown>>();
function fetchJson<T>(url: string): Promise<T> {
  if (!cache.has(url)) {
    cache.set(url, fetch(url).then(r => { if (!r.ok) throw new Error(`${url} (${r.status})`); return r.json(); }));
  }
  return cache.get(url) as Promise<T>;
}

function readLs<T>(key: string, fallback: T): T {
  try { const raw = localStorage.getItem(key); return raw ? JSON.parse(raw) as T : fallback; } catch { return fallback; }
}
function writeLs(key: string, value: unknown): void {
  try { localStorage.setItem(key, JSON.stringify(value)); } catch { /* ignore */ }
}

const TOGGLE_KEY = "sxs_strategy_toggles_v1";
const PACKS_KEY = "sxs_selected_packs_v1";
const CHECK_KEY = "sxs_daily_checks_v1";
const CAL_CFG_KEY = "sxs_calendar_cfg_v1";

/** Inline SVG Power progression chart comparing strategy curves across Days 1-618. */
function renderPowerChart(series: CurveSeries[], logScale: boolean): HTMLElement {
  const wrap = document.createElement("div");
  wrap.style.cssText = "width:100%;overflow-x:auto;";
  const W = 760, H = 290, padL = 64, padR = 20, padT = 18, padB = 34;
  const maxDay = Math.max(100, ...series.flatMap(s => s.points.map(p => p.day)));
  const vals = series.flatMap(s => s.points.map(p => Math.max(1, p.cp)));
  const minV = logScale ? Math.log10(Math.max(1, Math.min(...vals))) : 0;
  const maxV = logScale ? Math.log10(Math.max(10, ...vals)) : Math.max(10, ...vals) * 1.05;
  const x = (d: number) => padL + (d / maxDay) * (W - padL - padR);
  const y = (cp: number) => {
    const v = logScale ? Math.log10(Math.max(1, cp)) : cp;
    return H - padB - ((v - minV) / Math.max(1e-9, maxV - minV)) * (H - padT - padB);
  };

  const gridLines: string[] = [];
  for (let i = 0; i <= 4; i++) {
    const frac = i / 4;
    const rawV = logScale ? Math.pow(10, minV + frac * (maxV - minV)) : minV + frac * (maxV - minV);
    const yy = H - padB - frac * (H - padT - padB);
    gridLines.push(`<line x1="${padL}" y1="${yy}" x2="${W - padR}" y2="${yy}" stroke="currentColor" stroke-opacity="0.12" />`);
    gridLines.push(`<text x="${padL - 8}" y="${yy + 4}" text-anchor="end" font-size="11" fill="currentColor" fill-opacity="0.7">${fmtM(rawV)}</text>`);
  }
  for (const d of [1, 100, 200, 300, 400, 500, 618].filter(dd => dd <= maxDay)) {
    const xx = x(d);
    gridLines.push(`<line x1="${xx}" y1="${padT}" x2="${xx}" y2="${H - padB}" stroke="currentColor" stroke-opacity="0.08" />`);
    gridLines.push(`<text x="${xx}" y="${H - 12}" text-anchor="middle" font-size="11" fill="currentColor" fill-opacity="0.7">D${d}</text>`);
  }
  const paths = series.map(s => {
    const d = s.points.map((p, idx) => `${idx === 0 ? "M" : "L"}${x(p.day).toFixed(1)},${y(p.cp).toFixed(1)}`).join(" ");
    const dots = s.points.map(p =>
      `<circle cx="${x(p.day).toFixed(1)}" cy="${y(p.cp).toFixed(1)}" r="3" fill="${s.color}"><title>${s.name} — Day ${p.day} (${p.rank}, Lv ${p.level}): ${fmt(p.cp)} CP</title></circle>`
    ).join("");
    return `<path d="${d}" fill="none" stroke="${s.color}" stroke-width="2.5" stroke-linejoin="round" />${dots}`;
  }).join("");

  wrap.innerHTML = `<svg viewBox="0 0 ${W} ${H}" style="width:100%;max-width:${W}px;height:auto;display:block;">${gridLines.join("")}${paths}</svg>`;
  const legend = document.createElement("div");
  legend.style.cssText = "display:flex;flex-wrap:wrap;gap:12px;margin-top:8px;font-size:13px;";
  for (const s of series) {
    const last = s.points[s.points.length - 1];
    const item = document.createElement("span");
    item.innerHTML = `<span style="display:inline-block;width:12px;height:3px;background:${s.color};vertical-align:middle;margin-right:6px;"></span><strong>${s.name}</strong>${last ? ` — ${fmtM(last.cp)} CP (D${last.day})` : ""}`;
    legend.append(item);
  }
  wrap.append(legend);
  return wrap;
}

/** #/planner/strategy: Power Comparison Graph + Strategy Toggles + Tax-Adjusted Price Guide. */
export function strategyView(host: HTMLElement): { show(): void } {
  let loaded = false;
  let logScale = false;
  let guide: StrategyGuideData | null = null;
  let curves: CurvesData | null = null;
  let toggles: Record<string, boolean> = readLs(TOGGLE_KEY, {});

  function render() {
    if (!guide || !curves) return;
    for (const t of guide.toggles) if (toggles[t.id] === undefined) toggles[t.id] = t.default;
    const priv = !!toggles.membership_badge;
    const mp = !!toggles.monthly_pass;

    // Every curve is a real universal Day-1 -> Day-618 engine run from strategy_curves.json
    const chartSeries = curves.series.slice();

    const scaleBtn = document.createElement("button");
    scaleBtn.type = "button";
    scaleBtn.className = "kit-btn";
    scaleBtn.textContent = logScale ? "Switch to Linear Scale" : "Switch to Log Scale";
    scaleBtn.onclick = () => { logScale = !logScale; render(); };

    const chartBody = document.createElement("div");
    chartBody.append(scaleBtn, renderPowerChart(chartSeries, logScale));

    // Presets & Toggles
    const presetRow = document.createElement("div");
    presetRow.style.cssText = "display:flex;flex-wrap:wrap;gap:8px;margin-bottom:12px;";
    for (const p of guide.presets) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "kit-btn";
      btn.textContent = p.name;
      btn.title = p.description;
      btn.onclick = () => {
        toggles = { ...toggles, ...p.toggles };
        writeLs(TOGGLE_KEY, toggles);
        render();
      };
      presetRow.append(btn);
    }
    const toggleGrid = document.createElement("div");
    toggleGrid.style.cssText = "display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:8px;";
    for (const t of guide.toggles) {
      const lbl = document.createElement("label");
      lbl.style.cssText = "display:flex;align-items:center;gap:8px;cursor:pointer;font-size:13px;";
      const cb = document.createElement("input");
      cb.type = "checkbox";
      cb.checked = !!toggles[t.id];
      cb.onchange = () => { toggles[t.id] = cb.checked; writeLs(TOGGLE_KEY, toggles); render(); };
      lbl.append(cb, document.createTextNode(t.label));
      toggleGrid.append(lbl);
    }
    const stratBody = document.createElement("div");
    stratBody.append(presetRow, toggleGrid);

    // Price Guide Table
    const rate1 = priv ? 0.05 : 0.10;
    const rate2 = priv ? 0.10 : 0.20;
    const sellGross = (v: number, r: number) => v > 0 ? fmtD(v / (1 - r)) : "0.00";
    const rows = guide.prices.map(p => ({
      item: p.item,
      shop: `${fmtD(p.shop_buy)}${p.shop_buy > p.max_walk_away ? " (skip)" : ""}`,
      walk: fmtD(p.max_walk_away),
      s1: sellGross(p.max_walk_away, rate1),
      s2: sellGross(p.max_walk_away, rate2),
      active: toggles[
        p.tag === "relic" ? "allow_relics"
          : p.tag === "prayer" ? "allow_prayers"
          : p.tag === "fruit" ? "allow_destiny_fruit"
          : p.tag === "pet" ? "allow_bond_trinkets"
          : "allow_relics"
      ] ? "ON" : "OFF",
    }));
    const priceTbl = dataTable(
      [
        { label: "Item" },
        { label: "Toggle" },
        { label: "Shop Buy (D/u)", numeric: true },
        { label: "Max Walk-Away (D/u)", numeric: true },
        { label: `Sell-Above (${Math.round(rate1 * 100)}% tax)`, numeric: true },
        { label: `Next Bracket (${Math.round(rate2 * 100)}% tax)`, numeric: true },
      ],
      rows.map(r => [r.item, r.active, r.shop, r.walk, r.s1, r.s2]),
    );

    const summary = document.createElement("div");
    summary.style.cssText = "display:flex;flex-wrap:wrap;gap:8px;margin-bottom:12px;";
    summary.append(
      infoPill(`Benchmark: ${fmtM(guide.benchmark.final_cp)} CP (${guide.benchmark.rank} Lv ${guide.benchmark.level})`, "ok"),
      infoPill(priv ? "Tax: Membership Badge (5/10/15%)" : "Tax: Normal (10/20/30%)", priv ? "tier" : "default"),
      infoPill("Client-side only · 0% server load", "ok"),
    );

    const ledger = document.createElement("section");
    ledger.className = "art-ledger";
    ledger.innerHTML = `<div class="art-ledger-head"><h2>Buy / Max Walk-Away / Sell-Above Price Ledger</h2><span>Net of progressive monthly trade tax</span></div>`;
    const ledgerBody = document.createElement("div");
    ledgerBody.className = "art-ledger-body";
    ledgerBody.append(priceTbl);
    ledger.append(ledgerBody);

    host.replaceChildren(
      summary,
      sectionCard({ title: "Power Progression Comparison (Days 1–618)", subtitle: "Hover points for exact CP" }, chartBody),
      sectionCard({ title: "Strategy Presets & Toggles", subtitle: "Saved locally in browser" }, stratBody),
      ledger,
    );
  }

  return {
    show() {
      if (loaded) { render(); return; }
      host.textContent = "Loading strategy & curve data...";
      Promise.all([
        fetchJson<StrategyGuideData>("/data/strategy_guide.json"),
        fetchJson<CurvesData>("/data/strategy_curves.json"),
      ]).then(([g, c]) => {
        guide = g; curves = c; loaded = true; render();
      }).catch(e => { host.textContent = `Could not load strategy data: ${(e as Error).message}`; });
    },
  };
}

/** #/planner/packs: Paid Packs Value Calculator & Monthly Budget Optimizer. */
export function packsView(host: HTMLElement): { show(): void } {
  let loaded = false;
  let data: PaidPacksData | null = null;
  let cat = "all";
  let cadence = "all";
  let budget = 15;
  let search = "";
  let selected = new Set<string>(readLs<string[]>(PACKS_KEY, []));

  function render() {
    if (!data) return;
    const filtered = data.packs.filter(p =>
      (cat === "all" || p.category === cat) &&
      (cadence === "all" ||
        (cadence === "recurring" ? ["daily", "weekly", "biweekly", "monthly"].includes(p.cadence ?? "") : (p.cadence ?? "") === cadence)) &&
      (!search || p.name.toLowerCase().includes(search.toLowerCase()) || (p.note ?? "").toLowerCase().includes(search.toLowerCase()))
    );

    let selUsd = 0, selDawn = 0;
    for (const p of data.packs) if (selected.has(p.id)) { selUsd += p.usd; selDawn += p.dawn_equiv; }

    const controls = document.createElement("div");
    controls.style.cssText = "display:flex;flex-wrap:wrap;align-items:center;gap:10px;margin-bottom:12px;";
    const budLabel = document.createElement("label");
    budLabel.style.cssText = "display:flex;align-items:center;gap:8px;font-size:13px;";
    budLabel.textContent = `Monthly Budget: $${budget}`;
    const slider = document.createElement("input");
    slider.type = "range"; slider.min = "0"; slider.max = "200"; slider.step = "5"; slider.value = String(budget);
    slider.oninput = () => { budget = Number(slider.value); budLabel.firstChild!.textContent = `Monthly Budget: $${budget}`; };
    budLabel.append(slider);

    const autoBtn = document.createElement("button");
    autoBtn.type = "button"; autoBtn.className = "kit-btn";
    autoBtn.textContent = "Auto-Pick Best D/$ for Budget";
    autoBtn.onclick = () => {
      selected.clear();
      let left = budget;
      for (const p of data!.packs) {
        if (p.category === "milestone") continue;
        if (p.usd <= left + 1e-6) { selected.add(p.id); left -= p.usd; }
      }
      writeLs(PACKS_KEY, [...selected]);
      render();
    };
    const clearBtn = document.createElement("button");
    clearBtn.type = "button"; clearBtn.className = "kit-btn";
    clearBtn.textContent = "Clear";
    clearBtn.onclick = () => { selected.clear(); writeLs(PACKS_KEY, []); render(); };

    const catSel = document.createElement("select");
    for (const [v, l] of [
      ["all", "All Categories"],
      ["fund", "Growth Funds"],
      ["card", "Cards (Monthly/Weekly)"],
      ["first_pay", "First Top-Up"],
      ["prepay", "Witching Pact"],
      ["timer", "Timer Packs"],
      ["event", "Event Packs"],
      ["daily", "Daily Packs"],
      ["topup", "Direct Top-Ups"],
      ["milestone", "Cumulative Milestones"],
    ]) {
      const o = document.createElement("option"); o.value = v; o.textContent = l; o.selected = cat === v; catSel.append(o);
    }
    catSel.onchange = () => { cat = catSel.value; render(); };

    const cadSel = document.createElement("select");
    for (const [v, l] of [
      ["all", "Any Cadence"],
      ["once", "One-Time"],
      ["recurring", "Recurring"],
      ["event", "Event"],
      ["milestone", "Milestone"],
    ]) {
      const o = document.createElement("option"); o.value = v; o.textContent = l; o.selected = cadence === v; cadSel.append(o);
    }
    cadSel.onchange = () => { cadence = cadSel.value; render(); };

    const q = document.createElement("input");
    q.type = "search"; q.placeholder = "Search packs or Vitality Elixir..."; q.value = search;
    q.onchange = () => { search = q.value; render(); };

    controls.append(budLabel, autoBtn, clearBtn, catSel, cadSel, q);

    const summary = document.createElement("div");
    summary.style.cssText = "display:flex;flex-wrap:wrap;gap:8px;margin-bottom:12px;";
    summary.append(
      infoPill(`Selected: $${selUsd.toFixed(2)} (${selected.size} pack${selected.size === 1 ? "" : "s"})`, selected.size > 0 ? "tier" : "default"),
      infoPill(`Value: ${fmt(selDawn)} D · ${selUsd > 0 ? (selDawn / selUsd).toFixed(1) : "0"} D/$`, "ok"),
      infoPill(`Showing ${Math.min(filtered.length, 100)} of ${filtered.length} (${data.count} total)`, "default"),
    );

    const list = document.createElement("div");
    list.style.cssText = "overflow-x:auto;";
    const tbl = document.createElement("table");
    tbl.className = "kit-table";
    tbl.innerHTML = `<thead><tr><th>Pick</th><th>Category</th><th>Cadence</th><th>Pack</th><th style="text-align:right">USD</th><th style="text-align:right">Dawnium Eq.</th><th style="text-align:right">D / $</th><th>Contents</th></tr></thead>`;
    const tb = document.createElement("tbody");
    for (const p of filtered.slice(0, 100)) {
      const tr = document.createElement("tr");
      const tdCb = document.createElement("td");
      const cb = document.createElement("input");
      cb.type = "checkbox"; cb.checked = selected.has(p.id);
      cb.onchange = () => { cb.checked ? selected.add(p.id) : selected.delete(p.id); writeLs(PACKS_KEY, [...selected]); render(); };
      tdCb.append(cb);
      tr.append(tdCb);
      const contents = p.items.map(i => `${fmt(i.count)}× ${i.name}`).join(", ");
      const usdTxt = p.usd >= 1000 ? `$${p.usd.toLocaleString("en-US", { maximumFractionDigits: 0 })}` : `$${p.usd.toFixed(2)}`;
      tr.insertAdjacentHTML("beforeend", `<td>${p.category}</td><td>${p.cadence ?? "—"}</td><td><strong>${p.name}</strong>${p.note ? `<div style="font-size:11px;opacity:.7">${p.note}</div>` : ""}</td><td style="text-align:right">${usdTxt}</td><td style="text-align:right">${fmt(p.dawn_equiv)}</td><td style="text-align:right"><strong>${p.dawn_per_usd.toFixed(1)}</strong></td><td style="font-size:12px;opacity:.85">${contents}</td>`);
      tb.append(tr);
    }
    tbl.append(tb);
    list.append(tbl);

    const body = document.createElement("div");
    body.append(controls, list);
    const ledger = document.createElement("section");
    ledger.className = "art-ledger";
    ledger.innerHTML = `<div class="art-ledger-head"><h2>Vendor Booth: Paid Pack Ledger</h2><span>Exact USD prices · LP Dawnium-equiv / $</span></div>`;
    const ledgerBody = document.createElement("div");
    ledgerBody.className = "art-ledger-body";
    ledgerBody.append(body);
    ledger.append(ledgerBody);
    host.replaceChildren(summary, ledger);
  }

  return {
    show() {
      if (loaded) { render(); return; }
      host.textContent = "Loading paid packs...";
      fetchJson<PaidPacksData>("/data/paid_packs.json")
        .then(d => { data = d; loaded = true; render(); })
        .catch(e => { host.textContent = `Could not load paid packs: ${(e as Error).message}`; });
    },
  };
}

/** #/planner/calendar: Event Calendar, Daily Checklist (localStorage) & Map Relic Drops. */
export function calendarView(host: HTMLElement): { show(): void } {
  let loaded = false;
  let cal: CalendarData | null = null;
  let relicMaps: MapRelicData | null = null;
  const cfg = readLs<{ day: number; level: number }>(CAL_CFG_KEY, { day: 15, level: 75 });
  const checks = readLs<Record<string, boolean>>(CHECK_KEY, {});

  function render() {
    if (!cal || !relicMaps) return;
    const { day, level } = cfg;

    const topCtrl = document.createElement("div");
    topCtrl.style.cssText = "display:flex;flex-wrap:wrap;gap:12px;align-items:center;margin-bottom:12px;";
    const makeNum = (label: string, val: number, onChange: (n: number) => void) => {
      const l = document.createElement("label");
      l.style.cssText = "display:flex;align-items:center;gap:6px;font-size:13px;";
      l.textContent = label;
      const inp = document.createElement("input");
      inp.type = "number"; inp.min = "1"; inp.value = String(val); inp.style.width = "72px";
      inp.onchange = () => { onChange(Math.max(1, Number(inp.value) || 1)); writeLs(CAL_CFG_KEY, cfg); render(); };
      l.append(inp);
      return l;
    };
    topCtrl.append(
      makeNum("Server Day:", day, n => { cfg.day = n; }),
      makeNum("Level:", level, n => { cfg.level = n; }),
      infoPill(`Region: ${cal.region} · Saved locally`, "ok"),
    );

    const active = cal.events.filter(e => e.start_day <= day && day <= e.end_day);
    const upcoming = cal.events.filter(e => day < e.start_day && e.start_day <= day + 14);
    const unlocks = cal.unlocks.filter(u => day <= u.day && u.day <= day + 14);

    // Daily Checklist
    const dailyTasks: { id: string; text: string }[] = [
      { id: "stamina", text: "Spend Stamina (regen cap 300; hold cap 1,200)" },
      { id: "bed", text: "Claim Bed XP + free 2h speed-up (36h cap)" },
      ...(level >= 10 ? [{ id: "daily_tasks", text: "Complete daily tasks & home animals/leaves" }, { id: "commissions", text: "Finish 4 Companion commissions" }] : []),
      ...(level >= 15 ? [{ id: "guild_work", text: "Guild work & free donation" }, { id: "guild_boss", text: `Guild Boss (${cal.settings.boss_daily}x/day)` }, { id: "plot_boost", text: `Guild Plot boost (${cal.settings.plot_boost_daily}x/day)` }] : []),
      ...(level >= 18 ? [{ id: "vault_stam", text: "Claim free 30 Stamina in Vault" }] : []),
      ...(level >= 31 ? [{ id: "fruit", text: "Collect Arborisfatum Destiny Fruit (6/day, 40h cap)" }] : []),
      ...(level >= 40 ? [{ id: "vista", text: "Run Companion Vista Dispatch trips" }] : []),
      { id: "dungeons", text: "Run free Daily Dungeons" },
      { id: "assist", text: `Daily player assists (${cal.settings.assist_daily}/day, ${cal.settings.friend_weekly}/wk cap)` },
    ];
    const checkBoxList = document.createElement("div");
    checkBoxList.style.cssText = "display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:6px;";
    for (const t of dailyTasks) {
      const k = `d${day}_${t.id}`;
      const lbl = document.createElement("label");
      lbl.style.cssText = "display:flex;align-items:center;gap:8px;cursor:pointer;font-size:13px;";
      const cb = document.createElement("input");
      cb.type = "checkbox"; cb.checked = !!checks[k];
      cb.onchange = () => { checks[k] = cb.checked; writeLs(CHECK_KEY, checks); };
      lbl.append(cb, document.createTextNode(t.text));
      checkBoxList.append(lbl);
    }

    const evTbl = dataTable(
      [
        { label: "Active Event" },
        { label: "Source" },
        { label: "Days" },
        { label: "Left", numeric: true },
      ],
      active.map(e => [e.name, e.schedule, `${e.start_day}–${e.end_day}`, `${e.end_day - day + 1}d`]),
    );

    const upTbl = dataTable(
      [{ label: "Day" }, { label: "Type" }, { label: "Event / Unlock" }],
      [
        ...unlocks.map(u => [`D${u.day}`, "Unlock", u.name]),
        ...upcoming.slice(0, 20).map(e => [`D${e.start_day}`, "Event", `${e.name} (${e.duration_days || 1}d)`]),
      ],
    );

    const mapRows = Object.values(relicMaps.maps).map(m => {
      const byQ: Record<string, number> = {};
      for (const d of m.drops) byQ[d.quality] = (byQ[d.quality] ?? 0) + d.chance_per_throw;
      return [
        `Map ${m.map_id}`,
        `${((byQ.Blue ?? 0) * 100).toFixed(2)}%`,
        `${((byQ.Purple ?? 0) * 100).toFixed(2)}%`,
        `${((byQ.Orange ?? 0) * 100).toFixed(2)}%`,
        `${(m.total_relic_chance_per_throw * 100).toFixed(2)}%`,
      ];
    });
    const mapTbl = dataTable(
      [
        { label: "Island Map" },
        { label: "Blue Seal", numeric: true },
        { label: "Purple Seal", numeric: true },
        { label: "Orange Seal", numeric: true },
        { label: "Total / Fruit", numeric: true },
      ],
      mapRows,
    );

    host.replaceChildren(
      topCtrl,
      sectionCard({ title: `Daily Checklist (Day ${day})`, subtitle: "Progress persisted in your browser" }, checkBoxList),
      sectionCard({ title: `Active Events (${active.length})`, subtitle: cal.region_date_note }, evTbl),
      sectionCard({ title: "Upcoming Events & Unlocks (Next 14 Days)" }, upTbl),
      sectionCard({ title: `Map Destiny Fruit Relic-Seal Drops (${(relicMaps.total_seal_chance_per_throw * 100).toFixed(2)}% / throw base)` }, mapTbl),
    );
  }

  return {
    show() {
      if (loaded) { render(); return; }
      host.textContent = "Loading calendar & map relic drops...";
      Promise.all([
        fetchJson<CalendarData>("/data/event_calendar_data.json"),
        fetchJson<MapRelicData>("/data/map_relic_drops.json"),
      ]).then(([c, r]) => {
        cal = c; relicMaps = r; loaded = true; render();
      }).catch(e => { host.textContent = `Could not load calendar data: ${(e as Error).message}`; });
    },
  };
}

/** #/planner/guild: Guild Building Upgrade Priorities & Currency Spend Order (table-verified). */
export function guildView(host: HTMLElement): { show(): void } {
  let built = false;
  function build() {
    built = true;
    const bldTbl = dataTable(
      [
        { label: "Priority" },
        { label: "Building" },
        { label: "Verified Lv 9 Unlock (TbLegionMapBuildingLevelInfo)" },
        { label: "Why" },
      ],
      [
        ["1", "Hall", "MemberMaxCount = 53", "Gates every other building's level cap & guild roster"],
        ["2", "EnergyStation & MineStation", "780/hr Kanstein Cell (401) & Mana Cluster (402)", "Feeds Library & upgrades (260 base + 20×26)"],
        ["3", "SteelStation", "780/hr Steel (400)", "Funds all guild building upgrades"],
        ["4", "Storage", "5.86M cap · 140 boost recovery", "Prevents capping pooled guild resources"],
        ["5", "Library", "3 concurrent research slots", "Permanent guild stat buffs (rate 78)"],
        ["6", "Shop", "Higher weekly Guild Shop caps", "More discounted progression items"],
        ["7", "Sheep / Plant / Chicken Farms", "105 cooking slots each", "Cooking ingredient output"],
      ],
    );

    const spendTbl = dataTable(
      [
        { label: "Currency" },
        { label: "Best Uses (Table-Driven LP Order)" },
        { label: "Skip / Trap" },
      ],
      [
        ["Dawnium", "1) Molly Auroral Badges (5–37× bargains) · 2) Stellatie / Covenite (≤100 D) · 3) Discounted Badges · 4) Molly Destiny Fruit (≤12 D)", "680 D/d Material Realms, Paid Guild Donations (20–200 D), 30 D Destiny Fruit, 80 D Bond Trinket"],
        ["Auroradrasil Energy", "Save odd weeks → buy Pages 1–5 (3,240 E) on even weeks for Mythic/Primal jackpots", "Spending half-pages on odd weeks"],
        ["Guild Tokens", "Weekly priority caps (Stellatie, Badges, progression mats)", "Over-donating Dawnium for tokens alone"],
        ["Arena Tokens", "Weekly 3× Stellatie + high-value badge caps", "Surplus ore / low-value consumables"],
        ["Fatum Sigils", "100:1 Stellatie (TbShopGoodsInfo 7013)", "Letting them sit idle"],
      ],
    );

    const pills = document.createElement("div");
    pills.style.cssText = "display:flex;flex-wrap:wrap;gap:8px;margin-bottom:12px;";
    pills.append(
      infoPill("53-member guild = 26,500/day free 401/402", "ok"),
      infoPill("Lv 9 Stations = +18,720/day each", "tier"),
      infoPill("Paid donations = <2% of pool (skip)", "warn"),
    );

    host.replaceChildren(
      pills,
      sectionCard({ title: "Guild Building Upgrade Priorities", subtitle: "Exact Lv 9 props from TbLegionMapBuildingLevelInfo" }, bldTbl),
      sectionCard({ title: "Currency Spend Order", subtitle: "Verified against Day-1 → 618 LP shadow prices" }, spendTbl),
    );
  }
  return { show() { if (!built) build(); } };
}
