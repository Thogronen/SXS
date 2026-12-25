// "Plan from my account": the server's start date and the player's numbers go to the Rust planner, which plays the
// coming days from there. A blank box keeps the planner's standard account for that server day.
import { dataTable, sectionCard } from "../kit/index.ts";
import type { ProfileStore } from "../profile/store.ts";
import { runGuide, type GuideDay, type GuideInput, type GuideState } from "../wasm/plannerWasm.ts";

const KEY = "sxs_guide_v1";
const CARTS = ["Wood", "Stone", "Rolla", "Raw Ore", "Chrono Sand", "Battle Essence", "Treats"];
/** item id and in-game name */
const BAG: [number, string][] = [[1, "Rolla"], [2, "Dawnium"], [41300, "Raw Ore"], [41301, "Refined Ore"], [41400, "Chrono Sand"],
  [42200, "Battle Essence"], [42001, "Wood"], [42000, "Stone"]];
/** engine sub-rank and in-game name */
const RANKS: [string, string][] = ["Blackiron:Apprentice", "Bronze:Elite", "Silver:Expert", "Gold:Champion", "Saint:Master", "Legend:Paragon"]
  .flatMap(pair => { const [sub, name] = pair.split(":"); return ["I", "II", "III"].map((n, i): [string, string] => [sub + (i + 1), `${name} ${n}`]); });
export const BUYS: Record<string, string> = {
  vault_stell: "Vault: Stellatie", extra_dungeon: "An extra Daily Dungeon reward", vault_rare_badges: "Vault: Rare Auroral Badges",
  vault_epic_badges: "Vault: Epic Auroral Badges", vault_bond_trinket: "Vault: Bond Trinket", vault_comp_gifts: "Vault: partner gifts",
  merch_orange_badges: "Travelling merchant: Legendary Auroral Badges", merch_gold_badges: "Travelling merchant: Mythic badges",
  guild_donate_2: "Guild donation 2", guild_donate_3: "Guild donation 3", vendor_booth_covenite: "Vendor booth: Covenite",
  guild_tool_lv2: "Guild tools", vault_refined_ore: "Vault: Refined Ore", quickbuy_stellatie: "Quick buy: Stellatie",
  merch_elem_badges: "Travelling merchant: Auroral Elemental Badges", cook_eat_dish: "Cook and eat a dish", quickbuy_rare_badges: "Quick buy: Rare Auroral Badges",
};

type Saved = Record<string, string>;

const load = (): Saved => { try { return JSON.parse(localStorage.getItem(KEY) ?? "{}") as Saved; } catch { return {}; } };

/** Server day today: the start date is day 1. */
function serverDay(start: string, now = new Date()): number {
  const [y, m, d] = start.split("-").map(Number);
  return Math.round((Date.UTC(now.getFullYear(), now.getMonth(), now.getDate()) - Date.UTC(y, m - 1, d)) / 86_400_000) + 1;
}

const num = (n: number) => Math.round(n).toLocaleString("en-US");

function todo(start: GuideState, today: GuideDay): string[] {
  const out: string[] = [];
  for (const e of today.events) out.push(e[0].toUpperCase() + e.slice(1));
  if (today.level > start.level) out.push(`Level ${start.level} → ${today.level} (cap ${today.cap})`);
  if (today.gear > start.gear) out.push(`Gear enhancement +${start.gear} → +${today.gear}`);
  if (today.slot > start.slot) out.push(`Relic slot level ${start.slot} → ${today.slot}`);
  const carts = today.carts.flatMap((lv, i) => lv > start.carts[i] ? [`${CARTS[i]} ${start.carts[i]} → ${lv}`] : []);
  if (carts.length) out.push(`Carts: ${carts.join(", ")}`);
  const buys = [...new Set(today.buys)].map(b => BUYS[b] ?? b);
  if (buys.length) out.push(`Buy: ${buys.join("; ")}`);
  return out;
}

export function guideCard(profile?: ProfileStore): HTMLElement {
  const saved = load();
  const p = profile?.get();
  const grid = document.createElement("div");
  grid.style.cssText = "display:grid;grid-template-columns:repeat(auto-fill,minmax(130px,1fr));gap:8px;margin-bottom:12px";
  const inputs: Record<string, HTMLInputElement | HTMLSelectElement> = {};

  function field(key: string, label: string, input: HTMLInputElement | HTMLSelectElement, fallback = "") {
    const wrap = document.createElement("label");
    wrap.style.cssText = "display:flex;flex-direction:column;gap:4px;font-size:12px";
    const span = document.createElement("span");
    span.className = "dim";
    span.textContent = label;
    input.value = saved[key] ?? fallback;
    input.style.cssText = "width:100%;box-sizing:border-box;padding:6px 8px;border-radius:6px;border:1px solid var(--line);background:var(--background);color:inherit";
    input.addEventListener("change", () => {
      try { localStorage.setItem(KEY, JSON.stringify(Object.fromEntries(Object.entries(inputs).map(([k, i]) => [k, i.value])))); } catch { /* storage blocked */ }
    });
    inputs[key] = input;
    wrap.append(span, input);
    grid.append(wrap);
  }
  const box = (type: string, placeholder = "") => Object.assign(document.createElement("input"), { type, placeholder, min: type === "number" ? "0" : "" });
  const whole = () => box("number", "standard");

  field("start", "Server start date", box("date"));
  const rank = document.createElement("select");
  rank.append(new Option("standard", ""), ...RANKS.map(([sub, name]) => new Option(name, sub)));
  field("rank", "Rank", rank, p?.character.rank && RANKS.some(r => r[0] === p.character.rank) ? p.character.rank : "");
  field("level", "Level", whole(), p?.character.level?.toString() ?? "");
  field("gear", "Gear enhancement +", whole());
  field("slot", "Relic slot level", whole());
  CARTS.forEach((name, i) => field(`cart${i}`, `${name} Cart level`, whole()));
  for (const [id, name] of BAG) field(`item${id}`, `${name} held`, whole(), p?.inventory[id]?.toString() ?? "");

  const button = Object.assign(document.createElement("button"), { type: "button", textContent: "Plan from today" });
  button.style.cssText = "padding:8px 14px;border-radius:8px;border:1px solid var(--line);font-weight:600;cursor:pointer";
  const status = Object.assign(document.createElement("span"), { className: "dim" });
  status.style.marginLeft = "10px";
  const out = document.createElement("div");

  const value = (key: string): number | undefined => {
    const t = inputs[key].value.trim();
    return t === "" || !Number.isFinite(Number(t)) ? undefined : Math.max(0, Math.floor(Number(t)));
  };

  async function run() {
    out.replaceChildren();
    const start = inputs.start.value;
    const day = start ? serverDay(start) : NaN;
    if (!(day >= 1 && day <= 400)) {
      status.textContent = start ? "The start date must be today or in the last 400 days." : "Enter the server's start date first.";
      return;
    }
    const input: GuideInput = { day, days: 7, inventory: {} };
    if (inputs.rank.value) input.rank = inputs.rank.value;
    for (const key of ["level", "gear", "slot"] as const) if (value(key) !== undefined) input[key] = value(key);
    input.carts = CARTS.map((_, i) => value(`cart${i}`) ?? 0);
    for (const [id] of BAG) if (value(`item${id}`) !== undefined) input.inventory[id] = value(`item${id}`)!;

    status.textContent = `Server day ${day}. Working it out…`;
    button.disabled = true;
    try {
      await new Promise(r => setTimeout(r, 20)); // let the text show before the work starts
      const r = await runGuide(input);
      status.textContent = `Server day ${day}.`;
      const list = document.createElement("ul");
      for (const line of todo(r.start, r.days[0])) list.append(Object.assign(document.createElement("li"), { textContent: line }));
      const head = (text: string) => Object.assign(document.createElement("h3"), { textContent: text });
      const next = r.days[0].next;
      out.append(head("Today"), list);
      if (next) out.append(head(`For ${next.rank} (level ${next.level}${next.first_day > day ? `, from day ${next.first_day}` : ""})`), dataTable(
        [{ label: "Item" }, { label: "Needed", numeric: true }, { label: "Held tonight", numeric: true }],
        next.items.map(i => [i.name, num(i.need), num(i.have)])));
      out.append(head("The week ahead (end of each day)"), dataTable(
        [{ label: "Day", numeric: true }, { label: "Rank" }, { label: "Level", numeric: true }, { label: "Gear +", numeric: true },
          { label: "Slot", numeric: true }, { label: "Power (estimate)", numeric: true }],
        r.days.map(d => [String(d.day), d.rank, String(d.level), String(d.gear), String(d.slot), num(d.power)])));
    } catch (e) {
      status.textContent = `Could not work it out: ${(e as Error).message}`;
    } finally {
      button.disabled = false;
    }
  }
  button.addEventListener("click", () => void run());

  return sectionCard(
    {
      title: "Plan from my account",
      subtitle: "Starts at your server's day today. Blank boxes use the planner's standard account for that day. Map progress, relics, pets, partners and class levels cannot be entered yet, so those are always the standard account's.",
      marks: ["M"],
    },
    grid, button, status, out,
  );
}
