// Techniques: pick a region and fight, run the set search in the browser, show ranked sets with swap counts,
// win chance for bunched and spread-out enemies, and the reasons. Port of scripts/build_search.py (engine/search.js).
import { loadImportData, loadSearchData, type Bundle, type SearchBundle } from "../data.ts";
import { el, mark } from "../kit/dom.ts";
import { MAIN_STATS } from "../profile/schema.ts";
import type { ProfileStore } from "../profile/store.ts";
import SearchWorker from "../search.worker.ts?worker";
import { JobPool, searchAll } from "../../../engine/searchpool.js";

interface Settings {
  region?: number; enc?: number; power?: number; testPower?: number; techLevel?: number; charmLevel?: number;
  harsh?: boolean; have?: number[]; ranks?: Record<string, number>; owned?: Record<string, boolean>;
  charmsHave?: number[]; charmsOwned?: Record<string, boolean>;
}
type CharmRow = [number, number, number[]];     // win rate, mean turns, Charm ids
interface CharmAdvice { base: CharmRow; pick: CharmRow | null; best: CharmRow; pickExplain?: { hpLeft: number } }
interface Pick { win: number; turns: number; ids: number[]; charm?: CharmAdvice; explain?: { rows: { id: number; casts: number; hits: number; procs: number; share: number }[]; hpLeft: number } }
interface Result { spread: boolean; tried: number; picks: Record<string, Pick> }

interface Slot { i: number; where: string; id: number; name: string; match: number; border: string; stars: number; rank: number | null; lv: number | null }
interface Reading { skills: Slot[]; level?: number; power?: number; stats: Record<string, number | undefined>; notes: string[] }

const KEY = "sxs-build-settings";
const SUPPORT: Record<number, string> = { 10060: "extra HP for the first 3 turns", 10041: "next attack deals 50% more" };
const KINDS: Record<string, string> = { camp: "Camp", minion: "Minions", "roaming minion": "Roaming minions", elite: "Elite", boss: "Boss" };

export function buildPage(root: HTMLElement, data: Bundle, profile: ProfileStore) {
  let S: Settings = {};
  try { S = JSON.parse(localStorage.getItem(KEY) ?? "{}"); } catch { /* blocked or damaged: start empty */ }
  const save = () => { try { localStorage.setItem(KEY, JSON.stringify(S)); } catch { /* blocked */ } };

  let sd: { bundle: SearchBundle; rules: object } | null = null;
  let loadError = "";
  let running: { pool: JobPool; progress: number } | null = null;
  let results: { for: string; list: Result[]; ms: number; harsh: boolean } | null = null;
  let error = "";
  const names = new Map<number, string>();
  let reading: Reading | null = null, readMsg = "", readBusy = false;
  let skillFiles: File[] = [], profileFile: File | null = null;

  const num = (v: unknown) => (typeof v === "number" && v > 0 ? v : undefined);
  const field = (label: string, control: HTMLElement) => el("label", { className: "field" }, el("span", {}, label), control);
  const pct = (w: number) => `${Math.round(100 * w)}%`;
  const nm = (id: number) => names.get(id) ?? String(id);

  function numberInput(value: number | undefined, placeholder: string, change: (v: number | undefined) => void) {
    const i = el("input", { type: "number", min: "1", value: value === undefined ? "" : String(value), placeholder, inputMode: "numeric" });
    i.addEventListener("change", () => { const v = Number(i.value); change(v > 0 ? v : undefined); });
    return i;
  }

  // ---- inputs that feed the search
  function config() {
    const p = profile.get(), b = sd!.bundle;
    const me: Record<string, number> = {};
    const missing: string[] = [];
    for (const [k, label] of MAIN_STATS) { const v = num(p.stats[k]); if (v) me[k] = v; else missing.push(label); }
    const myPower = num(p.stats.Power);
    if (!myPower) missing.push("Power");
    const level = num(p.character.level);
    if (!level) missing.push("level");
    const ranks: Record<string, number> = { ...b.rank_defaults };
    for (const [id, r] of Object.entries(S.ranks ?? {})) ranks[id] = r;
    for (const c of b.charms) ranks[c.id] ??= p.skills[String(c.id)]?.rank || 6;
    const anyCharm = b.charms.some(c => p.skills[String(c.id)]);          // a Skill page was read: its Charms are the ones you own
    const charmsHave = (S.charmsHave?.length === 4 ? S.charmsHave : []).filter(id => b.charms.some(c => c.id === id));
    const charmsOwned = b.charms.filter(c => S.charmsOwned?.[c.id] ?? (anyCharm ? !!p.skills[String(c.id)] : true)).map(c => c.id);
    while (charmsHave.length < 4) { const nx = charmsOwned.find(id => !charmsHave.includes(id)) ?? b.charms.map(c => c.id).find(id => !charmsHave.includes(id)); if (nx === undefined) break; charmsHave.push(nx); }
    for (const id of charmsHave) if (!charmsOwned.includes(id)) charmsOwned.push(id);
    const ownedIds = b.pool.filter(s => S.owned?.[s.id] ?? s.owned !== false).map(s => s.id);
    const have = (S.have?.length === 4 ? S.have : b.current).filter(id => b.pool.some(s => s.id === id));
    return { missing, ownedIds, have, charmsHave, charmsOwned, cfg: missing.length ? null : {
      me, myPower, level, techLevel: S.techLevel ?? b.defaults.tech_level, charmLevel: S.charmLevel ?? b.defaults.charm_level,
      ranks, charmsNow: charmsHave, power: S.testPower ?? myPower, harsh: !!S.harsh } };
  }

  async function run() {
    const b = sd!.bundle, c = config();
    const region = b.regions.find(r => r.region === S.region), encIx = S.enc ?? 0;
    if (!c.cfg || !region || running) return;
    error = ""; results = null;
    const size = Math.max(1, Math.min(6, (navigator.hardwareConcurrency || 4) - 1));
    const pool = new JobPool(() => new SearchWorker() as any, size, { bundle: b, rules: sd!.rules });
    running = { pool, progress: 0 };
    draw();
    const t0 = performance.now();
    try {
      const list = await searchAll(pool, {
        region: region.region, enc: encIx, cfg: c.cfg, have: c.have, poolIds: c.ownedIds,
        charms: { have: c.charmsHave, owned: c.charmsOwned, modelled: b.charms.filter(x => x.modelled).map(x => x.id) },
        onProgress: (f: number) => { if (running) { running.progress = f; const bar = root.querySelector("progress"); if (bar) bar.value = f; } },
      });
      results = { for: `${region.name} / ${region.encounters[encIx].label}`, list, ms: performance.now() - t0, harsh: c.cfg.harsh };
    } catch (e) { if (running) error = (e as Error).message; }
    finally { pool.stop(); running = null; draw(); }
  }

  function cancel() { running?.pool.stop(); running = null; error = "Stopped."; draw(); }

  // ---- screenshot reading (engine/importer.js, all on this device)
  async function decode(file: File) {
    const bmp = await createImageBitmap(file);
    const cv = document.createElement("canvas");
    cv.width = bmp.width; cv.height = bmp.height;
    const cx = cv.getContext("2d", { willReadFrequently: true })!;
    cx.drawImage(bmp, 0, 0);
    const d = cx.getImageData(0, 0, bmp.width, bmp.height);
    return { width: d.width, height: d.height, data: d.data };
  }

  async function readShots() {
    if (readBusy || (!skillFiles.length && !profileFile)) return;
    readBusy = true; readMsg = "Reading…"; draw();
    await new Promise(r => setTimeout(r, 30));
    try {
      const { ScreenReader } = await import("../../../engine/importer.js");
      const R = new (ScreenReader as any)(await loadImportData());
      const out: Reading = { skills: [], stats: {}, notes: [] };
      const byId = new Map<number, Slot>();
      for (const f of skillFiles) {
        const img = await decode(f);
        if (Math.abs(img.width / img.height - 0.45) > 0.03) out.notes.push(`${f.name}: not a 9:20 phone screenshot, so the positions may be off. Check every value.`);
        const r = R.readScreen(img, "skills");
        out.level ??= r.level ?? undefined; out.power ??= r.power ?? undefined;
        for (const s of r.slots as Slot[]) { const old = byId.get(s.id); if (!old || s.where.startsWith("equipped") || s.match > old.match) byId.set(s.id, s); }
        await new Promise(r2 => setTimeout(r2, 0));
      }
      if (profileFile) {
        const img = await decode(profileFile);
        if (Math.abs(img.width / img.height - 0.45) > 0.03) out.notes.push(`${profileFile.name}: not a 9:20 phone screenshot, so the positions may be off. Check every value.`);
        const r = R.readScreen(img, "profile");
        out.power = r.power ?? out.power; out.level = r.level ?? out.level;
        out.stats = r.stats;
      }
      out.skills = [...byId.values()];
      reading = out; readMsg = "";
    } catch (e) { readMsg = `Could not read the screenshots: ${(e as Error).message}`; reading = null; }
    readBusy = false; draw();
  }

  function applyReading(form: Record<string, number | undefined>, skills: Slot[]) {
    const b = sd!.bundle;
    profile.update(p => {
      for (const [k] of MAIN_STATS) { const v = form[k]; v ? p.stats[k] = v : delete p.stats[k]; }
      if (form.Power) p.stats.Power = form.Power;
      if (form.level) p.character.level = form.level;
      for (const s of skills) p.skills[String(s.id)] = { ...(s.rank ? { rank: s.rank } : {}), ...(s.lv ? { level: s.lv } : {}) };
    });
    const inPool = (id: number) => b.pool.some(x => x.id === id);
    S.ranks = { ...(S.ranks ?? {}) };
    for (const s of skills) if (s.rank) S.ranks[s.id] = s.rank;
    const eqT = skills.filter(s => s.where === "equipped Technique");
    if (eqT.length === 4 && eqT.every(s => inPool(s.id))) S.have = eqT.map(s => s.id);
    const lvT = eqT.map(s => s.lv).filter(Boolean) as number[], lvC = skills.filter(s => s.where === "equipped Charm").map(s => s.lv).filter(Boolean) as number[];
    const mode = (a: number[]) => [...new Set(a)].sort((x, y) => a.filter(v => v === y).length - a.filter(v => v === x).length)[0];
    if (lvT.length) S.techLevel = mode(lvT);
    if (lvC.length) S.charmLevel = mode(lvC);
    const inCharms = (id: number) => b.charms.some(x => x.id === id);
    const eqC = skills.filter(s => s.where === "equipped Charm" && inCharms(s.id));
    if (eqC.length === 4) S.charmsHave = eqC.map(s => s.id);
    if (skills.some(s => inCharms(s.id))) {                  // a Charm tab was read: what it shows is what you own
      const ownC = new Set(skills.filter(s => inCharms(s.id)).map(s => s.id));
      S.charmsOwned = Object.fromEntries(b.charms.map(x => [x.id, ownC.has(x.id)]));
    }
    const gridTech = skills.filter(s => s.where === "owned" && inPool(s.id));
    if (gridTech.length) {                                   // a Technique tab was read: what it shows is what you own
      const own = new Set(skills.filter(s => inPool(s.id)).map(s => s.id));
      S.owned = Object.fromEntries(b.pool.map(x => [x.id, own.has(x.id)]));
    }
    results = null; reading = null; readMsg = gridTech.length ? "Applied to your profile and the page settings." :
      "Applied. No Technique list was in the screenshots (the Charm tab was open?), so tick the Techniques you own by hand.";
    save(); draw();
  }

  function readingView() {
    const fileIn = (label: string, multiple: boolean, set: (f: File[]) => void) => {
      const i = el("input", { type: "file", accept: "image/*", multiple });
      i.addEventListener("change", () => set([...(i.files ?? [])]));
      return field(label, i);
    };
    const parts: (Node | string)[] = [
      el("h2", {}, "Read my screenshots ", mark("M")),
      el("p", { className: "dim" }, "Optional. Reads your numbers and Techniques from phone screenshots, on this device only: the pictures are never uploaded. " +
        "Works for 9:20 phone screens (like 1080 x 2400). Please check the values before applying."),
      el("div", { className: "fields" },
        fileIn("Skill page (Technique and Charm tabs, up to 3)", true, f => { skillFiles = f.slice(0, 3); }),
        fileIn("Profile card (Power, stats)", false, f => { profileFile = f[0] ?? null; })),
    ];
    const go = el("button", { className: "chip", type: "button", textContent: readBusy ? "Reading…" : "Read screenshots", disabled: readBusy });
    go.addEventListener("click", readShots);
    parts.push(el("div", { className: "bar" }, go));
    const picked = [...skillFiles.map(f => f.name), ...(profileFile ? [profileFile.name] : [])];
    if (picked.length) parts.push(el("p", { className: "dim" }, `Chosen: ${picked.join(", ")}`));
    if (readMsg) parts.push(el("p", { role: "status", className: readMsg.startsWith("Could") ? "problem" : "dim" }, readMsg));
    if (reading) {
      const r = reading, form: Record<string, number | undefined> = { level: r.level, Power: r.power, ...r.stats };
      const nin = (label: string, key: string) => field(label, numberInput(form[key], "not read", v => { form[key] = v; }));
      parts.push(el("div", { className: "confirm" },
        el("p", {}, "This is what was read. Fix anything wrong, then apply. (The game shows rounded numbers such as 9.28K; type exact values if you know them.)"),
        ...r.notes.map(n => el("p", { className: "problem" }, n)),
        el("div", { className: "fields" }, nin("Level", "level"), nin("Power", "Power"), ...MAIN_STATS.map(([k, l]) => nin(l, k))),
        el("table", {}, el("thead", {}, el("tr", {}, ...["Where", "Skill", "Rank (check)", "Lv", "Icon"].map(t => el("th", {}, t)))),
          el("tbody", {}, ...r.skills.map(s => el("tr", {}, el("td", {}, s.where), el("td", {}, s.name), el("td", {}, (() => {
              const sel = el("select", {}, el("option", { value: "" }, "?"), ...[1, 2, 3, 4, 5, 6, 7, 8, 9].map(n => el("option", { value: String(n), selected: n === s.rank }, String(n))));
              sel.addEventListener("change", () => { s.rank = sel.value ? Number(sel.value) : null; });
              return sel;
            })()),
            el("td", {}, s.lv ? String(s.lv) : "?"), el("td", {}, s.match >= .75 ? "icon ok" : "check icon"))))),
        el("p", { className: "dim" }, "Rank comes from the icon border colour and the star marks. Star counting is the least certain part (it can be one off): compare with the game and correct the Rank column before applying."),
        el("div", { className: "bar" },
          (() => { const b = el("button", { className: "chip", type: "button", textContent: "Apply to my profile" }); b.addEventListener("click", () => applyReading(form, r.skills)); return b; })(),
          (() => { const b = el("button", { className: "chip", type: "button", textContent: "Discard" }); b.addEventListener("click", () => { reading = null; draw(); }); return b; })())));
    }
    return el("section", {}, ...parts);
  }

  // ---- drawing
  function pickRow(label: string, pk: Pick | undefined, have: number[]) {
    if (!pk) return el("tr", {}, el("td", {}, label), el("td", { colSpan: 3, className: "dim" }, "not enough Techniques for this"));
    const names_ = pk.ids.map(id => el(have.includes(id) ? "span" : "b", {}, nm(id)));
    const cell = el("td", {});
    names_.forEach((n, i) => { if (i) cell.append(", "); cell.append(n); });
    return el("tr", {}, el("td", {}, label), el("td", {}, pct(pk.win)), el("td", {}, pk.turns.toFixed(1)), cell);
  }

  function explainTable(pk: Pick) {
    const ex = pk.explain!;
    const quiet = pk.ids.filter(id => !ex.rows.some(r => r.id === id));
    return el("table", {},
      el("thead", {}, el("tr", {}, ...["Technique", "Casts per fight", "Hits per cast", "Charm triggers per cast", "Share of damage"].map(t => el("th", {}, t)))),
      el("tbody", {}, ...ex.rows.map(r => el("tr", {}, el("td", {}, nm(r.id)), el("td", {}, r.casts.toFixed(1)), el("td", {}, r.hits.toFixed(1)),
        el("td", {}, r.procs.toFixed(1)), el("td", {}, `${Math.round(100 * r.share)}%`)))),
      el("caption", { className: "dim" }, `Your HP left at the end, median: ${Math.round(100 * ex.hpLeft)}%` +
        (quiet.length ? `. No damage share, but part of the set: ${quiet.map(id => `${nm(id)} (${SUPPORT[id] ?? "support"})`).join(", ")}` : "")));
  }

  function verdict(list: Result[], have: number[]) {
    // fewest swaps that wins at least 9 in 10 fights in both enemy groupings; else the best set
    for (const k of ["0", "1", "2"]) {
      const ok = list.every(r => r.picks[k] && r.picks[k].win >= .9);
      if (ok) {
        const sets = list.map(r => r.picks[k].ids);
        const same = sets[0].join() === sets[1].join();
        return el("p", { className: "confirm" }, k === "0"
          ? "Your equipped Techniques already win at least 9 in 10 fights in both cases. No swap needed."
          : `Fewest swaps that win at least 9 in 10 fights in both cases: ${k}. ` + (same ? `Take: ${sets[0].map(nm).join(", ")}.` : "The two cases prefer different sets, see below."));
      }
    }
    const best = list.map(r => r.picks.best);
    return el("p", { className: "confirm" }, `No set with up to 2 swaps wins 9 in 10 fights in both cases. Best of all: ${pct(best[0].win)} bunched, ${pct(best[1].win)} spread out. ` +
      "Charm swaps are listed under each table; more Power is the other lever.");
  }

  const KIND_NOTE: Record<string, string> = { stat: "adds stats", proc: "adds extra hits", shield: "adds a shield before the fight (its break damage is not simulated)",
    harmony: "adds Elemental Mastery for each element among your Techniques" };

  /** Charm suggestions under one table: one row per Technique set above. A swap is suggested only when it adds the threshold (5 points) or more. */
  function charmView(r: Result, charmsHave: number[]) {
    const b = sd!.bundle, gain = b.charm_min_gain;
    const kind = (id: number) => b.charms.find(c => c.id === id)?.kind ?? "none";
    const rows = [["0", "0 swaps"], ["1", "1 swap"], ["2", "2 swaps"], ["best", "Best of all"]].filter(([k]) => r.picks[k]?.charm);
    return el("table", {},
      el("thead", {}, el("tr", {}, ...["Technique set", "Win chance now", "Charm swap", "Win chance with it", "Why"].map(t => el("th", {}, t)))),
      el("tbody", {}, ...rows.map(([k, label]) => {
        const pk = r.picks[k], ch = pk.charm!, pick = ch.pick;
        if (!pick) return el("tr", {}, el("td", {}, label), el("td", {}, pct(ch.base[0])), el("td", { colSpan: 3, className: "dim" },
          `none: no Charm swap adds ${Math.round(100 * gain)} points or more (best ${ch.best[0] > ch.base[0] ? "+" : ""}${Math.round(100 * (ch.best[0] - ch.base[0]))})`));
        const out = charmsHave.filter(id => !pick[2].includes(id)), inn = pick[2].filter(id => !charmsHave.includes(id));
        const why = `${inn.map(id => `${nm(id)} ${KIND_NOTE[kind(id)] ?? "changes your stats"}`).join("; ")}` +
          (ch.pickExplain && pk.explain ? `. Your HP left at the end, median: ${Math.round(100 * pk.explain.hpLeft)}% to ${Math.round(100 * ch.pickExplain.hpLeft)}%` : "");
        return el("tr", {}, el("td", {}, label), el("td", {}, pct(ch.base[0])),
          el("td", {}, `${out.length} Charm swap${out.length > 1 ? "s" : ""}: `, el("b", {}, inn.map(nm).join(", ")), ` in for ${out.map(nm).join(", ")}`),
          el("td", {}, `${pct(pick[0])} (+${Math.round(100 * (pick[0] - ch.base[0]))} points)`), el("td", {}, why));
      })));
  }

  function resultsView(have: number[], charmsHave: number[]) {
    if (!results) return [];
    const L = results.list;
    return [
      el("h2", {}, "Result ", mark("A")),
      el("p", { className: "dim" }, `${results.for}. ${L[0].tried} sets tried, ${(results.ms / 1000).toFixed(1)} s on this device. Techniques in bold are swaps from what you have equipped.` +
        (results.harsh ? " Monsters hit harder under a Power gap (harsh)." : "")),
      verdict(L, have),
      ...L.flatMap(r => [
        el("h3", {}, r.spread ? "Enemies spread out (casts reach half as many)" : "Enemies bunched up (casts reach as many as they can)"),
        el("table", {}, el("thead", {}, el("tr", {}, ...["Swaps", "Win chance", "Turns", "Set"].map(t => el("th", {}, t)))),
          el("tbody", {}, pickRow("0 swaps", r.picks["0"], have), pickRow("1 swap", r.picks["1"], have), pickRow("2 swaps", r.picks["2"], have),
            pickRow("Best of all", r.picks.best, have))),
        el("details", {}, el("summary", {}, "Why the best set wins"), explainTable(r.picks.best)),
        ...(r.picks.best.charm ? [el("h4", {}, "Charms on top (Technique swaps come first)"), charmView(r, charmsHave)] : []),
      ]),
    ];
  }

  function draw() {
    if (!sd) { root.replaceChildren(el("h1", {}, "Technique sets"), el("p", { className: loadError ? "problem" : "dim" }, loadError || "Loading the fight data…")); return; }
    const b = sd.bundle, p = profile.get(), c = config();
    b.pool.forEach(s => names.set(s.id, s.name));
    b.charms.forEach(s => names.set(s.id, s.name));
    const region = b.regions.find(r => r.region === S.region) ?? b.regions[0];
    S.region = region.region;
    const encIx = Math.min(S.enc ?? 0, region.encounters.length - 1);
    S.enc = encIx;

    const regionSel = el("select", {}, ...b.regions.map(r => el("option", { value: String(r.region), selected: r.region === region.region },
      `${r.name} (level ${r.level}, Rcmd ${r.rcmd.toLocaleString("en")})`)));
    regionSel.addEventListener("change", () => { S.region = Number(regionSel.value); S.enc = 0; results = null; save(); draw(); });
    const encSel = el("select", {}, ...region.encounters.map((e, i) => el("option", { value: String(i), selected: i === encIx },
      `${KINDS[e.kind] ?? e.kind}: ${e.label}${e.count > 1 ? ` (${e.count} placed)` : ""}`)));
    encSel.addEventListener("change", () => { S.enc = Number(encSel.value); results = null; save(); draw(); });

    const statInputs = MAIN_STATS.map(([k, label]) => field(label, numberInput(p.stats[k], "from stat screen",
      v => profile.update(q => { v ? q.stats[k] = v : delete q.stats[k]; }))));
    const power = field("Power", numberInput(p.stats.Power, "from profile card", v => profile.update(q => { v ? q.stats.Power = v : delete q.stats.Power; })));
    const level = field("Level", numberInput(p.character.level, "player level", v => profile.update(q => { v ? q.character.level = v : delete q.character.level; })));
    const tech = field("Technique level", numberInput(S.techLevel, String(b.defaults.tech_level), v => { S.techLevel = v; save(); }));
    const charm = field("Charm level", numberInput(S.charmLevel, String(b.defaults.charm_level), v => { S.charmLevel = v; save(); }));
    const test = field("Test at Power (optional)", numberInput(S.testPower, "same as yours", v => { S.testPower = v; results = null; save(); draw(); }));

    const ratio = (S.testPower ?? p.stats.Power) ? Math.round(100 * (S.testPower ?? p.stats.Power) / region.rcmd) : null;

    const harsh = el("input", { type: "checkbox", checked: !!S.harsh });
    harsh.addEventListener("change", () => { S.harsh = harsh.checked; results = null; save(); draw(); });

    const haveSels = [0, 1, 2, 3].map(i => {
      const s = el("select", {}, ...b.pool.map(sk => el("option", { value: String(sk.id), selected: sk.id === c.have[i] }, sk.name)));
      s.addEventListener("change", () => { const h = c.have.slice(); h[i] = Number(s.value); S.have = h; results = null; save(); });
      return field(`Slot ${i + 1}`, s);
    });

    const owned = b.pool.map(sk => {
      const box = el("input", { type: "checkbox", checked: S.owned?.[sk.id] ?? sk.owned !== false });
      box.addEventListener("change", () => { (S.owned ??= {})[sk.id] = box.checked; results = null; save(); });
      const rank = el("select", {}, ...[1, 2, 3, 4, 5, 6, 7, 8].map(r => el("option", { value: String(r), selected: r === (c.cfg?.ranks[sk.id] ?? S.ranks?.[sk.id] ?? b.rank_defaults[sk.id] ?? 6) }, `rank ${r}`)));
      rank.addEventListener("change", () => { (S.ranks ??= {})[sk.id] = Number(rank.value); results = null; save(); });
      return el("label", { className: "own" }, box, " ", sk.name, " ", rank);
    });
    const charmHaveSels = [0, 1, 2, 3].map(i => {
      const sel = el("select", {}, ...b.charms.map(ch => el("option", { value: String(ch.id), selected: ch.id === c.charmsHave[i] }, ch.modelled ? ch.name : `${ch.name} (not modelled)`)));
      sel.addEventListener("change", () => { const h = c.charmsHave.slice(); h[i] = Number(sel.value); S.charmsHave = h; results = null; save(); });
      return field(`Charm slot ${i + 1}`, sel);
    });
    const charmOwned = b.charms.map(ch => {
      const box = el("input", { type: "checkbox", checked: c.charmsOwned.includes(ch.id) });
      box.addEventListener("change", () => { (S.charmsOwned ??= Object.fromEntries(b.charms.map(x => [x.id, c.charmsOwned.includes(x.id)])))[ch.id] = box.checked; results = null; save(); draw(); });
      const rank = el("select", {}, ...[1, 2, 3, 4, 5, 6, 7, 8].map(r => el("option", { value: String(r), selected: r === (c.cfg?.ranks[ch.id] ?? S.ranks?.[ch.id] ?? 6) }, `rank ${r}`)));
      rank.addEventListener("change", () => { (S.ranks ??= {})[ch.id] = Number(rank.value); results = null; save(); });
      return el("label", { className: "own", title: ch.why ?? "" }, box, " ", ch.modelled ? ch.name : `${ch.name} (not modelled)`, " ", rank);
    });

    const runBtn = el("button", { className: "chip", type: "button", textContent: running ? "Searching…" : "Find the best set", disabled: !c.cfg || !!running });
    runBtn.addEventListener("click", run);
    const stopBtn = el("button", { className: "chip", type: "button", textContent: "Stop" });
    stopBtn.addEventListener("click", cancel);

    root.replaceChildren(
      el("h1", {}, "Technique sets"),
      el("p", {}, "Pick a fight, and this tries every set of four Techniques you own (attacks, summon, heal, blessing) against it in simulated fights, in your browser. " +
        "Rule: change as few Techniques as possible; Charms only for a small extra push (a Charm swap is suggested only if it adds 5 win-chance points or more)."),
      el("p", { className: "dim" }, "Modelled for the Sorcerer line only. ", mark("A"), " Simulated, not measured: it matched two real fights (Passion Orchard, Sand Cluster) and a boss that needs more Power than the player had, not yet a wide range of fights."),
      readingView(),
      el("section", {}, el("h2", {}, "Fight"),
        el("div", { className: "fields wide" }, field("Region", regionSel), field("Fight", encSel)),
        el("p", { className: "dim" }, ratio !== null ? `Your Power is ${ratio}% of this region's recommended ${region.rcmd.toLocaleString("en")}.` : "Enter your Power to see how far you are from the recommended Power.")),
      el("section", {}, el("h2", {}, "You ", mark("M")),
        el("p", { className: "dim" }, "Saved in your profile, the same numbers as My account."),
        el("div", { className: "fields" }, level, power, ...statInputs, tech, charm, test),
        el("p", { className: "dim" }, "ATK, DEF, HP and SPD are read at the Power you enter. 'Test at Power' scales them to see what more Power would do.")),
      el("section", {}, el("h2", {}, "Techniques"),
        el("p", { className: "dim" }, "Equipped now (swaps are counted from these):"),
        el("div", { className: "fields" }, ...haveSels),
        el("p", { className: "dim" }, "Owned Techniques and their ranks: attacks, Stonechief Summon, Healing Touch, Void Blessing (untick what you do not have). " +
          "Fiery Star Trail, Light of Dawn and Energy Burst are Sorcerer Techniques you do not own yet: tick one to see whether it would be worth getting."),
        el("div", { className: "owned" }, ...owned),
        ),
      el("section", {}, el("h2", {}, "Charms"),
        el("p", { className: "dim" }, "Equipped now (Charm swaps are counted from these):"),
        el("div", { className: "fields" }, ...charmHaveSels),
        el("p", { className: "dim" }, "Charms you own and their ranks (untick what you do not have). Techniques are searched first; a Charm swap is only suggested when it adds 5 win-chance points or more:"),
        el("div", { className: "owned" }, ...charmOwned)),
      el("section", {}, el("label", {}, harsh, " Monsters hit harder when you are under-powered (harsh; unverified)"),
        el("p", { className: "dim" }, "Off by default: one real first-try win at a Power gap fits 'not boosted' better. Turn it on to see if a result flips.")),
      ...(c.missing.length ? [el("p", { className: "problem" }, `Enter ${c.missing.join(", ")} above to run the search.`)] : []),
      el("div", { className: "bar" }, runBtn, ...(running ? [stopBtn, el("progress", { max: 1, value: running.progress })] : [])),
      ...(error ? [el("p", { className: "problem", role: "status" }, error)] : []),
      ...resultsView(c.have, c.charmsHave),
      el("details", {}, el("summary", {}, "What this does not know"),
        el("ul", {},
          el("li", {}, "Whether monsters hit harder when you are under-powered: the game code allows it, the size is server-side. Default is not boosted."),
          el("li", {}, "Where enemies stand: only two cases, all enemies a cast can reach (bunched) or half as many (spread out). No movement or range."),
          el("li", {}, "Charms: stat Charms, Lightning Mystery, Unstable Aura (its knock-back is ignored), Wind's Shadow (averaged to 10% per Wind hit, its delay ignored), Gale Shield (shield only, not its break damage) and Elemental Harmony are modelled. " +
            "Flaming Path (needs grid positions) and Curse Resonance (enemy debuffs are not tracked) are not, so they are never suggested. Charm values come from the tables, but which curve row some of them use is assumed. Charms are tried only after Techniques, up to 2 swaps, on the best Technique sets."),
          el("li", {}, "Stonechief Summon: its two attacks and what it inherits are from the tables, but it is not placed on the map: it never takes hits for you and always reaches its targets. Healing Touch: the dispel is not modelled. Void Blessing: modelled as extra absorbable HP for 3 turns. Energy Burst (not owned): the Accuracy part is ignored. Fiery Star Trail and Light of Dawn (not owned): area sizes are guesses."),
          el("li", {}, "Control (a stun chance on some Techniques) is modelled as a lost turn; knockback and pull need positions, so they are not simulated. Every Technique you own is searched."),
          el("li", {}, "Skill ranks come from the icon borders and stars (rule inferred); Wind's Delight damage is a guess."),
          el("li", {}, "The power-gap bonus uses band edges that are assumed. Fights have no pets or companions."))));
  }

  profile.subscribe(() => { if (!running) draw(); });
  draw();
  loadSearchData((data as any).rules).then(d => { sd = d; draw(); }, e => { loadError = `The search data could not load: ${(e as Error).message}`; draw(); });

  return { show() { if (sd && !running) draw(); } };
}
