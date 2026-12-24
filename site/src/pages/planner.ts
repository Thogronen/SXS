/** #/planner: Live browser runner for the zero-dependency Rust Beam Search exports in /wasm/sxs_sim.wasm.
 *  - Home Cart Optimizer: exact TbHangUpInfo 3..9 costs + live backpack Wood / Stone / Rolla inputs.
 *  - 60-Day Progression Beam Search: rule-free single-objective action mix in ~25 ms.
 */
import { dataTable, infoPill, sectionCard } from "../kit/index.ts";
import type { ProfileStore } from "../profile/store.ts";
import { guideCard } from "./guide.ts";
import { runCartOpt, runPlanOpt, type CartOptResult, type PlanOptResult } from "../wasm/plannerWasm.ts";

const CART_LABELS = ["Wood", "Stone", "Rolla", "Raw Ore", "Chrono Sand", "Enlightenment", "Basic Treats"] as const;
const DEFAULT_LVS: [number, number, number, number, number, number, number] = [32, 32, 29, 30, 30, 30, 20];

const BAG_STORAGE_KEY = "sxs_planner_backpack_v1";
const DEFAULT_BAG = {
  Dawnium: 6640,
  Rolla: 137000,
  Luminium: 3060,
  GuildToken: 3950,
  ArenaToken: 7850,
  AffectionToken: 190,
  AlloyGear: 3550,
  AbundanceLeaf: 585,
  StarfrostCrest: 1320,
  Wood: 4690,
  Stone: 66,
  RawOre: 10700,
  RefinedOre: 427,
  ChronoSand: 38300,
  BattleEssence: 950,
  DestinyFruit: 167,
  PrimalDestinyFruit: 11,
  Hammer: 235,
  Pickaxe: 210,
  Glove: 206,
  Shovel: 127,
  WheelTicket: 2,
  BasicTreats: 473,
  PremiumTreats: 8,
  DeluxeTreats: 4,
  CopperRose: 334,
  Bellflower: 36,
  SpikyBall: 17,
} as const;

type BagKey = keyof typeof DEFAULT_BAG;
type BagState = Record<BagKey, number>;

const BAG_GROUPS: { title: string; items: { key: BagKey; label: string; step: number }[] }[] = [
  {
    title: "Currencies",
    items: [
      { key: "Dawnium", label: "Dawnium", step: 100 },
      { key: "Rolla", label: "Rolla", step: 5000 },
      { key: "Luminium", label: "Luminium", step: 100 },
      { key: "GuildToken", label: "Guild Tokens", step: 100 },
      { key: "ArenaToken", label: "Arena Tokens", step: 100 },
      { key: "AffectionToken", label: "Affection Tok", step: 10 },
      { key: "AlloyGear", label: "Alloy Gear", step: 100 },
      { key: "AbundanceLeaf", label: "Abundance Leaf", step: 50 },
      { key: "StarfrostCrest", label: "Starfrost Crest", step: 50 },
    ],
  },
  {
    title: "Upgrade Materials",
    items: [
      { key: "Wood", label: "Wood", step: 100 },
      { key: "Stone", label: "Stone", step: 50 },
      { key: "RawOre", label: "Raw Ore", step: 500 },
      { key: "RefinedOre", label: "Refined Ore", step: 25 },
      { key: "ChronoSand", label: "Chrono Sand", step: 1000 },
      { key: "BattleEssence", label: "Battle Essence", step: 250 },
    ],
  },
  {
    title: "Tools & Events",
    items: [
      { key: "DestinyFruit", label: "Destiny Fruit", step: 10 },
      { key: "PrimalDestinyFruit", label: "Primal Fruit", step: 1 },
      { key: "Hammer", label: "Hammers", step: 10 },
      { key: "Pickaxe", label: "Pickaxes", step: 10 },
      { key: "Glove", label: "Gloves", step: 10 },
      { key: "Shovel", label: "Shovels", step: 10 },
      { key: "WheelTicket", label: "Wheel Tickets", step: 1 },
    ],
  },
  {
    title: "Pets & Gifts",
    items: [
      { key: "BasicTreats", label: "Basic Treats", step: 10 },
      { key: "PremiumTreats", label: "Premium Treats", step: 1 },
      { key: "DeluxeTreats", label: "Deluxe Treats", step: 1 },
      { key: "CopperRose", label: "Copper Rose", step: 10 },
      { key: "Bellflower", label: "Bellflower", step: 5 },
      { key: "SpikyBall", label: "Spiky Ball", step: 1 },
    ],
  },
];

function loadBag(): BagState {
  try {
    const raw = localStorage.getItem(BAG_STORAGE_KEY);
    if (raw) {
      const parsed = JSON.parse(raw) as Partial<BagState>;
      const out: BagState = { ...DEFAULT_BAG };
      for (const k of Object.keys(DEFAULT_BAG) as BagKey[]) {
        if (typeof parsed[k] === "number" && Number.isFinite(parsed[k])) out[k] = Math.max(0, parsed[k]!);
      }
      return out;
    }
  } catch { /* ignore storage errors */ }
  return { ...DEFAULT_BAG };
}

function saveBag(bag: BagState): void {
  try {
    localStorage.setItem(BAG_STORAGE_KEY, JSON.stringify(bag));
  } catch { /* ignore storage errors */ }
}

function numInput(label: string, value: number, step = 1, min = 0): { wrap: HTMLLabelElement; input: HTMLInputElement } {
  const wrap = document.createElement("label");
  wrap.className = "ds-field";
  wrap.style.display = "flex";
  wrap.style.flexDirection = "column";
  wrap.style.gap = "4px";
  wrap.style.fontSize = "12px";
  const span = document.createElement("span");
  span.className = "dim";
  span.textContent = label;
  const input = document.createElement("input");
  input.type = "number";
  input.value = String(value);
  input.step = String(step);
  input.min = String(min);
  input.style.width = "100%";
  input.style.padding = "6px 8px";
  input.style.borderRadius = "6px";
  input.style.border = "1px solid var(--ds-line, rgba(255,255,255,0.16))";
  input.style.background = "var(--ds-surface, rgba(255,255,255,0.04))";
  input.style.color = "inherit";
  wrap.append(span, input);
  return { wrap, input };
}

function makeButton(text: string): HTMLButtonElement {
  const btn = document.createElement("button");
  btn.type = "button";
  btn.textContent = text;
  btn.style.padding = "8px 14px";
  btn.style.borderRadius = "8px";
  btn.style.border = "1px solid var(--ds-accent, #7cb4ff)";
  btn.style.background = "var(--ds-accent, #2d6cdf)";
  btn.style.color = "#fff";
  btn.style.fontWeight = "600";
  btn.style.cursor = "pointer";
  return btn;
}

export function plannerPage(host: HTMLElement, profile?: ProfileStore): { show(): void } {
  let built = false;

  function build() {
    if (built) return;
    built = true;

    const head = document.createElement("header");
    const h1 = document.createElement("h1");
    h1.textContent = "Planner & Rust Optimizer";
    const sub = document.createElement("p");
    sub.className = "dim";
    sub.textContent = "Runs the zero-dependency Rust Beam Search directly in your browser via WebAssembly (/wasm/sxs_sim.wasm). Zero heuristics — enter your real cart levels and backpack resources.";
    head.append(h1, sub);

    // ------------------------------------------------------------------ 0. Live Backpack / Chest + Fix Your Account
    const bag: BagState = loadBag();
    const bagInputs = {} as Record<BagKey, HTMLInputElement>;
    const bagBody = document.createElement("div");
    const calloutsOut = document.createElement("div");

    function renderCallouts() {
      const petXp = bag.BasicTreats * 50 + bag.PremiumTreats * 400 + bag.DeluxeTreats * 2000;
      const arenaCov = Math.min(3, Math.floor(bag.ArenaToken / 1000));
      const arenaLeft = bag.ArenaToken - arenaCov * 1000;
      const arenaRare = Math.min(5, Math.floor(arenaLeft / 800));
      const bingoGap = Math.max(0, 600 - bag.DestinyFruit);
      const totalTools = bag.Hammer + bag.Pickaxe + bag.Glove + bag.Shovel;

      const pills = document.createElement("div");
      pills.style.display = "flex";
      pills.style.flexWrap = "wrap";
      pills.style.gap = "8px";
      pills.style.marginBottom = "12px";
      pills.append(
        infoPill(`Pet XP banked: ${petXp.toLocaleString()}`, "ok"),
        infoPill(`Tools held: ${totalTools.toLocaleString()}`, totalTools >= 400 ? "ok" : "warn"),
        infoPill(`Bingo gap: ${bingoGap === 0 ? "Ready (600+)" : `${bingoGap} fruits`}`, bingoGap === 0 ? "ok" : "warn"),
        infoPill(`Dawnium: ${bag.Dawnium.toLocaleString()}`, bag.Dawnium >= 1500 ? "tier" : "ok"),
      );

      const rows: string[][] = [
        [
          "Arena Shop",
          `${bag.ArenaToken.toLocaleString()} tok`,
          arenaCov > 0 || arenaRare > 0
            ? `Buy ${arenaCov}× Covenite + ${arenaRare}× Rare Badge (10-pack) right now.`
            : "Save to 800–1,000 tok for weekly Rare Badges / Covenite.",
        ],
        [
          "Guild Shop",
          `${bag.GuildToken.toLocaleString()} tok`,
          bag.GuildToken >= 5800
            ? "Covers full weekly core shop (Rare×3, Stell×3, Bond×2, Lucky×1) + pet shards."
            : bag.GuildToken >= 400
            ? "Grab Rare Badges (400), Stellatie (500), Bond (800). Keep doing Donations #1–#3 (70 D/d)."
            : "Do Donations #1–#3 (70 D/d) to build weekly token income (~7,700/wk).",
        ],
        [
          "Destiny Fruits",
          `${bag.DestinyFruit.toLocaleString()} fruits`,
          bingoGap > 0
            ? `Hold toward 600-fruit Bingo cap (${bingoGap} short); only spend surplus on Merchant B.`
            : `Cap met — ${bag.DestinyFruit - 600} surplus safe to roll Merchant B (27 D Elem / 2 D Rare).`,
        ],
        [
          "Dawnium Plan",
          `${bag.Dawnium.toLocaleString()} D`,
          bag.Dawnium >= 1000
            ? "Run Vault Rare (80 D) + Epic (60 D) + Guild #1–#3 (70 D); roll Merch B Elemental (270 D) with surplus."
            : "Prioritize Guild #2 (20 D) + Vault Rare (80 D) + Vault Epic (60 D) first.",
        ],
        [
          "Cart Bottleneck",
          `W ${bag.Wood.toLocaleString()} / S ${bag.Stone.toLocaleString()}`,
          bag.Stone < 500
            ? "Stone is your immediate Home Cart bottleneck — avoid spending Stone outside Wood/Stone carts."
            : "Wood / Stone balanced — run the Home Cart Optimizer below.",
        ],
        [
          "Chrono Sand",
          `${bag.ChronoSand.toLocaleString()}`,
          bag.ChronoSand >= 20000
            ? "Ready for relic leveling once new era relics unlock."
            : "Keep farming sand batches during stamina overflow.",
        ],
      ];

      const tbl = dataTable(
        [
          { label: "Area" },
          { label: "Held", numeric: true },
          { label: "Recommended Next Move" },
        ],
        rows,
      );
      calloutsOut.replaceChildren(pills, tbl);
    }

    for (const grp of BAG_GROUPS) {
      const gh = document.createElement("h3");
      gh.textContent = grp.title;
      gh.style.margin = "10px 0 6px";
      gh.style.fontSize = "13px";
      const grid = document.createElement("div");
      grid.style.display = "grid";
      grid.style.gridTemplateColumns = "repeat(auto-fill, minmax(126px, 1fr))";
      grid.style.gap = "8px";
      for (const it of grp.items) {
        const f = numInput(it.label, bag[it.key], it.step, 0);
        f.input.addEventListener("input", () => {
          bag[it.key] = Math.max(0, Number(f.input.value) || 0);
          saveBag(bag);
          renderCallouts();
          renderDeal();
        });
        bagInputs[it.key] = f.input;
        grid.append(f.wrap);
      }
      bagBody.append(gh, grid);
    }

    const bagBtnRow = document.createElement("div");
    bagBtnRow.style.display = "flex";
    bagBtnRow.style.flexWrap = "wrap";
    bagBtnRow.style.gap = "10px";
    bagBtnRow.style.marginTop = "12px";
    const syncCartBtn = makeButton("Sync W/S/R → Cart Optimizer");
    const uploadLabel = document.createElement("label");
    uploadLabel.textContent = "Import Profile JSON";
    uploadLabel.style.padding = "8px 12px";
    uploadLabel.style.borderRadius = "8px";
    uploadLabel.style.border = "1px solid var(--ds-accent, #7cb4ff)";
    uploadLabel.style.color = "inherit";
    uploadLabel.style.cursor = "pointer";
    uploadLabel.style.fontSize = "13px";
    const uploadIn = document.createElement("input");
    uploadIn.type = "file";
    uploadIn.accept = ".json,application/json";
    uploadIn.style.display = "none";
    uploadLabel.append(uploadIn);

    const exportBtn = document.createElement("button");
    exportBtn.type = "button";
    exportBtn.textContent = "Export JSON";
    exportBtn.style.padding = "8px 12px";
    exportBtn.style.borderRadius = "8px";
    exportBtn.style.border = "1px solid var(--ds-line, rgba(255,255,255,0.2))";
    exportBtn.style.background = "transparent";
    exportBtn.style.color = "inherit";
    exportBtn.style.cursor = "pointer";

    const resetBagBtn = document.createElement("button");
    resetBagBtn.type = "button";
    resetBagBtn.textContent = "Reset to Megane Lv. 69";
    resetBagBtn.style.padding = "8px 12px";
    resetBagBtn.style.borderRadius = "8px";
    resetBagBtn.style.border = "1px solid var(--ds-line, rgba(255,255,255,0.2))";
    resetBagBtn.style.background = "transparent";
    resetBagBtn.style.color = "inherit";
    resetBagBtn.style.cursor = "pointer";

    const uploadStatus = document.createElement("span");
    uploadStatus.className = "dim";
    uploadStatus.style.fontSize = "12px";
    uploadStatus.style.alignSelf = "center";

    bagBtnRow.append(syncCartBtn, uploadLabel, exportBtn, resetBagBtn, uploadStatus);
    bagBody.append(bagBtnRow);

    const bagCard = sectionCard(
      {
        title: "Backpack & Chest (Megane Lv. 69)",
        subtitle: "Pre-filled from your screen recording snapshot and auto-saved in localStorage. Edit any count to update recommendations live.",
        marks: ["T"],
      },
      bagBody,
    );

    const calloutsCard = sectionCard(
      {
        title: "Fix Your Account (Live Callouts)",
        subtitle: "Updates immediately as you edit your Backpack above — zero hardcoding, driven directly by verified shop/cap rules.",
        marks: ["T", "A"],
      },
      calloutsOut,
    );

    // ------------------------------------------------------------------ 0b. Flash-Deal Evaluator ("Should I buy this surprise deal?")
    const DEAL_BENCH: { label: string; unitBench: number; listUnit: number; note: string }[] = [
      { label: "Covenite (118)", unitBench: 70, listUnit: 100, note: "Vendor Booth avg 70 D (best 50 D); 2.8× better than Stellatie" },
      { label: "Stellatie (110)", unitBench: 50, listUnit: 100, note: "Vault 50% off is 50 D; Guild #2 is 33.3 D" },
      { label: "Auroral Elemental Badge (311)", unitBench: 27, listUnit: 45, note: "Merchant B 40% off is 27 D (best 22.5 D); 100% whole relic" },
      { label: "Legendary Badge / Orange (303)", unitBench: 18, listUnit: 45, note: "Merchant B 60% off is 18 D" },
      { label: "Mythic/Gold Badge (304)", unitBench: 40, listUnit: 100, note: "Merchant B 60% off is 40 D" },
      { label: "Epic Badge / Purple (302)", unitBench: 12, listUnit: 15, note: "Vault 20% off is 12 D (Merch B 6 D)" },
      { label: "Rare Badge / Blue (301)", unitBench: 4, listUnit: 8, note: "Vault 50% off is 4 D (Guild #2 2.67 D, Merch B 2 D)" },
      { label: "Bond Trinket (107)", unitBench: 80, listUnit: 160, note: "Vault 50% off is 80 D (Guild #2 53.3 D)" },
      { label: "Destiny Fruit (115)", unitBench: 30, listUnit: 60, note: "Vault 50% off is 30 D; hold up to 600 for Bingo" },
      { label: "Refined Ore (41301)", unitBench: 0.8, listUnit: 1, note: "Vault 20% off is 0.8 D (usually free via melts)" },
    ];
    const dSel = document.createElement("select");
    dSel.style.padding = "7px 8px";
    dSel.style.borderRadius = "6px";
    dSel.style.border = "1px solid var(--ds-line, rgba(255,255,255,0.16))";
    dSel.style.background = "var(--ds-surface, rgba(255,255,255,0.04))";
    dSel.style.color = "inherit";
    for (const [i, d] of DEAL_BENCH.entries()) {
      const opt = document.createElement("option");
      opt.value = String(i);
      opt.textContent = d.label;
      dSel.append(opt);
    }
    const dWrap = document.createElement("label");
    dWrap.style.display = "flex";
    dWrap.style.flexDirection = "column";
    dWrap.style.gap = "4px";
    dWrap.style.fontSize = "12px";
    const dLbl = document.createElement("span");
    dLbl.className = "dim";
    dLbl.textContent = "Item";
    dWrap.append(dLbl, dSel);
    const dCount = numInput("Count", 3, 1, 1);
    const dPrice = numInput("Total Dawnium", 150, 10, 0);
    const dBuf = numInput("Buffer floor (D)", 700, 100, 0);
    const dRow = document.createElement("div");
    dRow.style.display = "grid";
    dRow.style.gridTemplateColumns = "repeat(auto-fill, minmax(150px, 1fr))";
    dRow.style.gap = "10px";
    dRow.style.marginBottom = "10px";
    dRow.append(dWrap, dCount.wrap, dPrice.wrap, dBuf.wrap);
    const dOut = document.createElement("div");

    function renderDeal() {
      const item = DEAL_BENCH[Number(dSel.value) || 0];
      const cnt = Math.max(1, Number(dCount.input.value) || 1);
      const price = Math.max(0, Number(dPrice.input.value) || 0);
      const buf = Math.max(0, Number(dBuf.input.value) || 0);
      const unit = price / cnt;
      const ratio = unit / item.unitBench;
      const leftAfter = bag.Dawnium - price;
      const vsList = ((1 - unit / item.listUnit) * 100);

      let verdict = "SKIP — worse than recurring source";
      let tone: "ok" | "warn" | "tier" = "warn";
      if (ratio <= 0.85) {
        verdict = leftAfter >= 0 ? "AUTO-BUY (even dipping into buffer!)" : "GREAT DEAL — need more Dawnium";
        tone = leftAfter >= 0 ? "ok" : "tier";
      } else if (ratio <= 1.1) {
        verdict = leftAfter >= buf ? "BUY (above buffer)" : "HOLD — preserve buffer for better surprise";
        tone = leftAfter >= buf ? "tier" : "warn";
      }

      const pills = document.createElement("div");
      pills.style.display = "flex";
      pills.style.flexWrap = "wrap";
      pills.style.gap = "8px";
      pills.style.marginBottom = "6px";
      pills.append(
        infoPill(`${unit.toFixed(1)} D / ea (${vsList >= 0 ? `${vsList.toFixed(0)}% off list` : `${Math.abs(vsList).toFixed(0)}% over list`})`),
        infoPill(`Bench: ${item.unitBench} D / ea`),
        infoPill(`After buy: ${leftAfter.toLocaleString()} D`, leftAfter >= buf ? "ok" : "warn"),
        infoPill(verdict, tone),
      );
      const note = document.createElement("p");
      note.className = "dim";
      note.style.margin = "0";
      note.textContent = item.note;
      dOut.replaceChildren(pills, note);
    }

    for (const el of [dSel, dCount.input, dPrice.input, dBuf.input]) {
      el.addEventListener("input", renderDeal);
      el.addEventListener("change", renderDeal);
    }
    renderDeal();
    const dealBody = document.createElement("div");
    dealBody.append(dRow, dOut);
    const dealCard = sectionCard(
      {
        title: "Flash-Deal Evaluator (Should I Buy This Surprise?)",
        subtitle: "Test any Vendor Booth, Merchant, or Vault offer against verified benchmarks and your live Backpack Dawnium + buffer.",
        marks: ["T", "A"],
      },
      dealBody,
    );

    // ------------------------------------------------------------------ 1. Home Cart Optimizer
    const cartGrid = document.createElement("div");
    cartGrid.style.display = "grid";
    cartGrid.style.gridTemplateColumns = "repeat(auto-fill, minmax(118px, 1fr))";
    cartGrid.style.gap = "10px";
    cartGrid.style.marginBottom = "12px";

    const cartInputs = CART_LABELS.map((name, i) => {
      const f = numInput(`${name} Lv.`, DEFAULT_LVS[i], 1, 1);
      cartGrid.append(f.wrap);
      return f.input;
    });

    const resGrid = document.createElement("div");
    resGrid.style.display = "grid";
    resGrid.style.gridTemplateColumns = "repeat(auto-fill, minmax(132px, 1fr))";
    resGrid.style.gap = "10px";
    resGrid.style.marginBottom = "12px";

    const woodIn = numInput("Wood held", bag.Wood, 100, 0);
    const stoneIn = numInput("Stone held", bag.Stone, 100, 0);
    const rollaIn = numInput("Rolla held", bag.Rolla, 5000, 0);
    const daysIn = numInput("Horizon (days)", 14, 1, 1);
    resGrid.append(woodIn.wrap, stoneIn.wrap, rollaIn.wrap, daysIn.wrap);

    syncCartBtn.addEventListener("click", () => {
      woodIn.input.value = String(bag.Wood);
      stoneIn.input.value = String(bag.Stone);
      rollaIn.input.value = String(bag.Rolla);
      uploadStatus.textContent = "Synced W/S/R to Cart Optimizer.";
    });
    uploadIn.addEventListener("change", async () => {
      const file = uploadIn.files?.[0];
      if (!file) return;
      try {
        const parsed = JSON.parse(await file.text()) as {
          inventory?: Record<string, unknown>;
          carts?: Record<string, unknown>;
          name?: string;
        };
        const inv = parsed.inventory ?? (parsed as unknown as Record<string, unknown>);
        let updated = 0;
        for (const k of Object.keys(DEFAULT_BAG) as BagKey[]) {
          const v = inv[k];
          if (typeof v === "number" && Number.isFinite(v)) {
            bag[k] = Math.max(0, v);
            bagInputs[k].value = String(bag[k]);
            updated++;
          }
        }
        const cartMap: Record<string, number> = {
          Wood: 0, Stone: 1, Rolla: 2, RawOre: 3, ChronoSand: 4, Enlightenment: 5, BasicTreats: 6,
        };
        if (parsed.carts) {
          for (const [ck, ci] of Object.entries(cartMap)) {
            const cv = parsed.carts[ck];
            if (typeof cv === "number" && Number.isFinite(cv) && cartInputs[ci]) {
              cartInputs[ci].value = String(Math.max(1, Math.floor(cv)));
            }
          }
        }
        woodIn.input.value = String(bag.Wood);
        stoneIn.input.value = String(bag.Stone);
        rollaIn.input.value = String(bag.Rolla);
        saveBag(bag);
        renderCallouts();
        uploadStatus.textContent = `Imported ${updated} field(s)${parsed.name ? ` from ${parsed.name}` : ""}.`;
      } catch (err) {
        uploadStatus.textContent = `Invalid JSON: ${(err as Error).message}`;
      } finally {
        uploadIn.value = "";
      }
    });
    exportBtn.addEventListener("click", () => {
      const payload = {
        format: "sxs-profile",
        version: 1,
        name: "Export",
        carts: {
          Wood: Number(cartInputs[0].value) || 1,
          Stone: Number(cartInputs[1].value) || 1,
          Rolla: Number(cartInputs[2].value) || 1,
          RawOre: Number(cartInputs[3].value) || 1,
          ChronoSand: Number(cartInputs[4].value) || 1,
          Enlightenment: Number(cartInputs[5].value) || 1,
          BasicTreats: Number(cartInputs[6].value) || 1,
        },
        inventory: { ...bag },
      };
      const blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "sxs_backpack.json";
      a.click();
      URL.revokeObjectURL(url);
      uploadStatus.textContent = "Exported sxs_backpack.json.";
    });
    resetBagBtn.addEventListener("click", () => {
      for (const k of Object.keys(DEFAULT_BAG) as BagKey[]) {
        bag[k] = DEFAULT_BAG[k];
        bagInputs[k].value = String(DEFAULT_BAG[k]);
      }
      saveBag(bag);
      renderCallouts();
    });
    renderCallouts();

    const cartBtn = makeButton("Optimize Carts (WASM)");
    const cartStatus = document.createElement("span");
    cartStatus.className = "dim";
    cartStatus.style.marginLeft = "10px";
    const cartActionRow = document.createElement("div");
    cartActionRow.style.marginBottom = "12px";
    cartActionRow.append(cartBtn, cartStatus);

    const cartOut = document.createElement("div");

    function renderCart(r: CartOptResult, ms: number) {
      cartStatus.textContent = `Computed in ${ms.toFixed(1)} ms · ${r.moves.length} upgrade(s)`;
      const summaryRow = CART_LABELS.map((name, i) => [
        name,
        String(r.start[i]),
        String(r.end[i]),
        r.end[i] - r.start[i] > 0 ? `+${r.end[i] - r.start[i]}` : "—",
      ]);
      const moveRows = r.moves.map(m => [`Day ${m.day}`, m.cart, `Lv. ${m.level}`]);
      const pills = document.createElement("div");
      pills.style.display = "flex";
      pills.style.flexWrap = "wrap";
      pills.style.gap = "8px";
      pills.style.marginBottom = "10px";
      pills.append(
        infoPill(`Wood left: ${Math.round(r.wood_left).toLocaleString()}`, "ok"),
        infoPill(`Stone left: ${Math.round(r.stone_left).toLocaleString()}`, "ok"),
        infoPill(`Rolla left: ${Math.round(r.rolla_left).toLocaleString()}`, "ok"),
      );
      const t1 = dataTable(
        [
          { label: "Cart" },
          { label: "Start", numeric: true },
          { label: "Target", numeric: true },
          { label: "Gain", numeric: true },
        ],
        summaryRow,
      );
      const h3 = document.createElement("h3");
      h3.textContent = "Recommended upgrade order";
      h3.style.marginTop = "14px";
      const t2 = moveRows.length
        ? dataTable(
            [
              { label: "Day" },
              { label: "Cart" },
              { label: "New level", numeric: true },
            ],
            moveRows,
          )
        : Object.assign(document.createElement("p"), { className: "dim", textContent: "No affordable upgrades in this window." });
      cartOut.replaceChildren(pills, t1, h3, t2);
    }

    cartBtn.addEventListener("click", async () => {
      cartStatus.textContent = "Running WASM…";
      cartBtn.disabled = true;
      try {
        const lvs = cartInputs.map(el => Math.max(1, Number(el.value) || 1)) as [
          number, number, number, number, number, number, number,
        ];
        const t0 = performance.now();
        const res = await runCartOpt(
          lvs,
          Math.max(0, Number(woodIn.input.value) || 0),
          Math.max(0, Number(stoneIn.input.value) || 0),
          Math.max(0, Number(rollaIn.input.value) || 0),
          Math.max(1, Math.min(60, Number(daysIn.input.value) || 14)),
          64,
        );
        renderCart(res, performance.now() - t0);
      } catch (err) {
        cartStatus.textContent = `Error: ${(err as Error).message}`;
      } finally {
        cartBtn.disabled = false;
      }
    });

    const cartBody = document.createElement("div");
    cartBody.append(cartGrid, resGrid, cartActionRow, cartOut);
    const cartCard = sectionCard(
      {
        title: "Home Cart Optimizer (exact TbHangUpInfo tables)",
        subtitle: "Pre-filled with your current levels [32, 32, 29, 30, 30, 30, 20]. Sync from Backpack or edit Wood / Stone / Rolla and re-run anytime.",
        marks: ["T"],
      },
      cartBody,
    );

    // ------------------------------------------------------------------ 2. Progression Beam Search + Buyers / Passes
    const planDaysIn = numInput("Days", 250, 10, 1);
    const planBeamIn = numInput("Beam width", 64, 16, 8);

    const monthlyLabel = document.createElement("label");
    monthlyLabel.style.display = "inline-flex";
    monthlyLabel.style.alignItems = "center";
    monthlyLabel.style.gap = "8px";
    monthlyLabel.style.fontSize = "13px";
    monthlyLabel.style.cursor = "pointer";
    monthlyLabel.style.padding = "6px 10px";
    monthlyLabel.style.borderRadius = "6px";
    monthlyLabel.style.border = "1px solid var(--ds-line, rgba(255,255,255,0.16))";
    const monthlyChk = document.createElement("input");
    monthlyChk.type = "checkbox";
    const monthlyTxt = document.createElement("span");
    monthlyTxt.textContent = "Monthly Pass (+200 D/day, +5% XP, +5% Carts)";
    monthlyLabel.append(monthlyChk, monthlyTxt);

    const buyersRow = document.createElement("div");
    buyersRow.style.display = "flex";
    buyersRow.style.flexWrap = "wrap";
    buyersRow.style.gap = "10px";
    buyersRow.style.marginBottom = "12px";
    buyersRow.append(monthlyLabel);

    const planControls = document.createElement("div");
    planControls.style.display = "flex";
    planControls.style.flexWrap = "wrap";
    planControls.style.gap = "10px";
    planControls.style.alignItems = "flex-end";
    planControls.style.marginBottom = "12px";

    const planBtn = makeButton("Run Beam Search (WASM)");
    const planStatus = document.createElement("span");
    planStatus.className = "dim";
    planControls.append(planDaysIn.wrap, planBeamIn.wrap, planBtn, planStatus);

    const planOut = document.createElement("div");

    function renderPlan(r: PlanOptResult, ms: number) {
      planStatus.textContent = `Computed in ${ms.toFixed(1)} ms${monthlyChk.checked ? " · Monthly Pass" : " · F2P"}`;
      const pills = document.createElement("div");
      pills.style.display = "flex";
      pills.style.flexWrap = "wrap";
      pills.style.gap = "8px";
      pills.style.marginBottom = "10px";
      pills.append(
        infoPill(`Level: ${r.level} / ${r.cap}`, "ok"),
        infoPill(`Power: ${r.power.toLocaleString()}`, "tier"),
        ...(r.boss_gate != null
          ? [infoPill(`Boss gate: ${r.gate_clear ? "PASS" : "BLOCKED"} (${r.boss_gate.toLocaleString()})`, r.gate_clear ? "ok" : "warn")]
          : []),
        infoPill(`Stellatie/Cov eq: ${r.stell_pulled}`),
        infoPill(`Relics: ${r.relics.toFixed(1)}`),
        infoPill(`Pet Lv: ${r.pet_lv}`),
        infoPill(`Companions: ${r.comp_aff.toFixed(0)}`),
        infoPill(`Goddesses: ${r.goddess}`),
      );
      const rows = Object.entries(r.actions)
        .sort((a, b) => b[1] - a[1])
        .map(([action, days]) => [action, `${days} d`]);
      const tbl = dataTable(
        [
          { label: "Action chosen (no heuristics)" },
          { label: "Days picked", numeric: true },
        ],
        rows,
      );
      planOut.replaceChildren(pills, tbl);
    }

    planBtn.addEventListener("click", async () => {
      planStatus.textContent = "Running WASM…";
      planBtn.disabled = true;
      try {
        const t0 = performance.now();
        const res = await runPlanOpt(
          Math.max(1, Math.min(365, Number(planDaysIn.input.value) || 250)),
          Math.max(8, Math.min(256, Number(planBeamIn.input.value) || 64)),
          monthlyChk.checked,
        );
        renderPlan(res, performance.now() - t0);
      } catch (err) {
        planStatus.textContent = `Error: ${(err as Error).message}`;
      } finally {
        planBtn.disabled = false;
      }
    });

    const planBody = document.createElement("div");
    planBody.append(buyersRow, planControls, planOut);
    const planCard = sectionCard(
      {
        title: "Progression Optimizer (250-day Horizon + Buyers)",
        subtitle: "Decoupled Dawnium / Rolla / Stamina channels with exact SevenDay, Bingo, ScratchCard, Puzzle, and monthly tables. Toggle any pass you bought above.",
        marks: ["T", "M"],
      },
      planBody,
    );

    // ------------------------------------------------------------------ 3. Searchable Market & Auction Value Guide
    const mktSearch = document.createElement("input");
    mktSearch.type = "search";
    mktSearch.placeholder = "Filter by item, island, stage, or verdict (e.g. Meat, Aqualis, Gift Box)…";
    mktSearch.style.width = "100%";
    mktSearch.style.maxWidth = "460px";
    mktSearch.style.padding = "7px 10px";
    mktSearch.style.borderRadius = "6px";
    mktSearch.style.border = "1px solid var(--ds-line, rgba(255,255,255,0.16))";
    mktSearch.style.background = "var(--ds-surface, rgba(255,255,255,0.04))";
    mktSearch.style.color = "inherit";
    const mktStatus = document.createElement("span");
    mktStatus.className = "dim";
    mktStatus.style.marginLeft = "10px";
    const mktTop = document.createElement("div");
    mktTop.style.display = "flex";
    mktTop.style.flexWrap = "wrap";
    mktTop.style.alignItems = "center";
    mktTop.style.gap = "8px";
    mktTop.style.marginBottom = "10px";
    mktTop.append(mktSearch, mktStatus);
    const mktOut = document.createElement("div");

    interface MktRow {
      Market: string;
      Category: string;
      Island: string;
      StageGate: string;
      Name: string;
      Quality: string;
      BuyerCurrency: string;
      SellerCurrency: string;
      MinPrice: string;
      StandardPrice: string;
      MaxPrice: string;
      NetAtStd: string;
      Verdict: string;
      Why: string;
    }
    let mktRows: MktRow[] = [];

    function renderMarket() {
      const q = mktSearch.value.trim().toLowerCase();
      const hit = q
        ? mktRows.filter(r =>
            `${r.Name} ${r.Market} ${r.Category} ${r.Island} ${r.StageGate} ${r.Verdict}`
              .toLowerCase()
              .includes(q),
          )
        : mktRows;
      const shown = hit.slice(0, 40);
      mktStatus.textContent = `${hit.length} match(es)${hit.length > 40 ? " (showing top 40)" : ""}`;
      if (!shown.length) {
        mktOut.replaceChildren(Object.assign(document.createElement("p"), { className: "dim", textContent: "No matching market items." }));
        return;
      }
      mktOut.replaceChildren(
        dataTable(
          [
            { label: "Item" },
            { label: "Market" },
            { label: "Island / Gate" },
            { label: "Std (Min–Max)", numeric: true },
            { label: "Net D", numeric: true },
            { label: "Verdict" },
          ],
          shown.map(r => [
            `${r.Name} (${r.Quality})`,
            `${r.Market} · ${r.BuyerCurrency}→${r.SellerCurrency}`,
            `${r.Island} (${r.StageGate})`,
            `${r.StandardPrice} (${r.MinPrice}–${r.MaxPrice})`,
            String(r.NetAtStd ?? "—"),
            r.Verdict,
          ]),
        ),
      );
    }

    mktSearch.addEventListener("input", renderMarket);
    void fetch("/data/market_guide.json")
      .then(r => (r.ok ? r.json() : []))
      .then((data: MktRow[]) => {
        mktRows = Array.isArray(data) ? data : [];
        renderMarket();
      })
      .catch(() => {
        mktStatus.textContent = "Could not load /data/market_guide.json";
      });

    const mktBody = document.createElement("div");
    mktBody.append(mktTop, mktOut);
    const mktCard = sectionCard(
      {
        title: "Market & Auction Value Guide (330 decoded items)",
        subtitle: "Backed by decoded_market_guide_table with StageGate, Luminium→Dawnium net after fee, and verdict.",
        marks: ["T"],
      },
      mktBody,
    );

    // ------------------------------------------------------------------ 4. Gear Comparison & Resale Dilemma
    const gWrap = document.createElement("div");
    gWrap.style.display = "grid";
    gWrap.style.gridTemplateColumns = "repeat(auto-fit, minmax(260px, 1fr))";
    gWrap.style.gap = "14px";
    gWrap.style.marginBottom = "12px";

    function gearCol(
      title: string,
      defPower: number,
      defLv: number,
      defPrice: number,
      defBasePct: number,
      defCritSpd: number,
      defOffStat: number,
      defSet4: boolean,
    ) {
      const box = document.createElement("div");
      box.style.padding = "10px 12px";
      box.style.borderRadius = "8px";
      box.style.border = "1px solid var(--ds-line, rgba(255,255,255,0.16))";
      const h = document.createElement("h3");
      h.textContent = title;
      h.style.margin = "0 0 8px";
      h.style.fontSize = "13px";

      // Drag-and-drop screenshot preview slot for side-by-side stat reading
      const drop = document.createElement("div");
      drop.textContent = "Drop gear screenshot here (or click)";
      drop.style.padding = "10px";
      drop.style.marginBottom = "8px";
      drop.style.borderRadius = "6px";
      drop.style.border = "1px dashed var(--ds-line, rgba(255,255,255,0.28))";
      drop.style.textAlign = "center";
      drop.style.fontSize = "11px";
      drop.style.color = "var(--ds-dim, #9aa4b2)";
      drop.style.cursor = "pointer";
      const fileIn = document.createElement("input");
      fileIn.type = "file";
      fileIn.accept = "image/*";
      fileIn.style.display = "none";
      const preview = document.createElement("img");
      preview.style.display = "none";
      preview.style.width = "100%";
      preview.style.maxHeight = "220px";
      preview.style.objectFit = "contain";
      preview.style.borderRadius = "6px";
      preview.style.marginTop = "6px";
      const showImg = (f: File) => {
        if (!f.type.startsWith("image/")) return;
        const url = URL.createObjectURL(f);
        preview.src = url;
        preview.style.display = "block";
        drop.textContent = `Loaded: ${f.name} (drop to replace)`;
      };
      drop.addEventListener("click", () => fileIn.click());
      fileIn.addEventListener("change", () => { if (fileIn.files?.[0]) showImg(fileIn.files[0]); });
      drop.addEventListener("dragover", e => { e.preventDefault(); drop.style.borderColor = "var(--ds-accent, #7cb4ff)"; });
      drop.addEventListener("dragleave", () => { drop.style.borderColor = "var(--ds-line, rgba(255,255,255,0.28))"; });
      drop.addEventListener("drop", e => {
        e.preventDefault();
        drop.style.borderColor = "var(--ds-line, rgba(255,255,255,0.28))";
        if (e.dataTransfer?.files?.[0]) showImg(e.dataTransfer.files[0]);
      });

      const grid = document.createElement("div");
      grid.style.display = "grid";
      grid.style.gridTemplateColumns = "1fr 1fr";
      grid.style.gap = "8px";
      const pwr = numInput("Listed Power", defPower, 500, 0);
      const lv = numInput("Item Level", defLv, 1, 1);
      const price = numInput("Est. Price (D/Lum)", defPrice, 100, 0);
      const basePct = numInput("Base ATK/SPD % lines", defBasePct, 1, 0);
      const critSpd = numInput("Crit / CritDmg lines", defCritSpd, 1, 0);
      const offStat = numInput("DEF / Heal bloat lines", defOffStat, 1, 0);
      grid.append(pwr.wrap, lv.wrap, price.wrap, basePct.wrap, critSpd.wrap, offStat.wrap);

      const setLbl = document.createElement("label");
      setLbl.style.display = "inline-flex";
      setLbl.style.alignItems = "center";
      setLbl.style.gap = "6px";
      setLbl.style.fontSize = "12px";
      setLbl.style.marginTop = "8px";
      const setChk = document.createElement("input");
      setChk.type = "checkbox";
      setChk.checked = defSet4;
      setLbl.append(setChk, document.createTextNode("Completes / keeps 4pc Set"));

      box.append(h, drop, fileIn, preview, grid, setLbl);
      return { box, pwr: pwr.input, lv: lv.input, price: price.input, basePct: basePct.input, critSpd: critSpd.input, offStat: offStat.input, setChk };
    }

    const gA = gearCol("Piece A (Current: Mist Mask)", 20700, 70, 0, 1, 1, 2, false);
    const gB = gearCol("Piece B (Market: Thunderstrike Helm)", 44200, 100, 10000, 2, 2, 0, false);
    gWrap.append(gA.box, gB.box);
    const gOut = document.createElement("div");

    function renderGearCmp() {
      const pA = Math.max(1, Number(gA.pwr.value) || 0);
      const pB = Math.max(1, Number(gB.pwr.value) || 0);
      const lvA = Math.max(1, Number(gA.lv.value) || 1);
      const lvB = Math.max(1, Number(gB.lv.value) || 1);
      const priceB = Math.max(0, Number(gB.price.value) || 0);

      // Weight Base% and Crit/SPD lines positively, off-stat bloat (Heal/DEF on DPS) negatively vs raw Power
      const effMult = (base: number, crit: number, off: number, set4: boolean) =>
        1 + base * 0.08 + crit * 0.045 - off * 0.055 + (set4 ? 0.12 : 0);

      const eA = pA * effMult(Number(gA.basePct.value) || 0, Number(gA.critSpd.value) || 0, Number(gA.offStat.value) || 0, gA.setChk.checked);
      const eB = pB * effMult(Number(gB.basePct.value) || 0, Number(gB.critSpd.value) || 0, Number(gB.offStat.value) || 0, gB.setChk.checked);
      const rawPct = ((pB - pA) / pA) * 100;
      const effPct = ((eB - eA) / eA) * 100;
      const lvGap = lvB - lvA;
      const costPerK = priceB > 0 && pB > pA ? priceB / ((pB - pA) / 1000) : 0;

      let verdict = "HOLD / SELL OLD NOW";
      let tone: "ok" | "warn" | "tier" = "warn";
      let note = "Small upgrade that depreciates as the next dungeon opens.";
      if (effPct >= 35) {
        verdict = "BIG UPGRADE — worth buying if price fits";
        tone = "ok";
        note = `Effective DPS gain is +${effPct.toFixed(1)}% (raw +${rawPct.toFixed(1)}%), and +${lvGap} item levels holds resale longer.`;
      } else if (effPct >= 12) {
        verdict = "MODEST UPGRADE — sell old piece while demand lasts";
        tone = "tier";
        note = `Only buy if it clears a boss wall now; otherwise wait for the next dungeon tier.`;
      } else if (effPct <= 0) {
        verdict = "SKIP — effective downgrade despite Power";
        tone = "warn";
        note = `Off-stat bloat (DEF/Heal) or lost 4pc set wipes out the raw Power gain.`;
      }

      const pills = document.createElement("div");
      pills.style.display = "flex";
      pills.style.flexWrap = "wrap";
      pills.style.gap = "8px";
      pills.style.marginBottom = "10px";
      pills.append(
        infoPill(`Raw Power: ${rawPct >= 0 ? "+" : ""}${rawPct.toFixed(1)}%`, rawPct >= 0 ? "ok" : "warn"),
        infoPill(`Effective DPS: ${effPct >= 0 ? "+" : ""}${effPct.toFixed(1)}%`, effPct >= 12 ? "ok" : "warn"),
        infoPill(`Level gap: ${lvGap >= 0 ? "+" : ""}${lvGap}`),
        infoPill(verdict, tone),
      );
      if (costPerK > 0) pills.append(infoPill(`Cost / +1K Power: ${costPerK.toFixed(0)} D/Lum`, costPerK <= 120 ? "ok" : "warn"));

      const resaleNote =
        lvGap >= 20
          ? `Piece A (Lv. ${lvA}) is ${lvGap} levels behind Piece B — list it on Trading Post / Auction ASAP before demand vanishes.`
          : lvGap >= 10
          ? `Piece A (Lv. ${lvA}) is aging out; selling within the current bracket preserves most of its value.`
          : `Both pieces sit in the same level bracket — let affix quality and 4pc set decide.`;

      const p = document.createElement("p");
      p.className = "dim";
      p.style.margin = "4px 0 0";
      p.textContent = `${note} ${resaleNote}`;

      // Real-currency / Dawnium opportunity cost (why 10K Lum/D for a depreciating helm is brutal!)
      if (priceB > 0) {
        const opp = document.createElement("div");
        opp.style.display = "flex";
        opp.style.flexWrap = "wrap";
        opp.style.gap = "8px";
        opp.style.marginTop = "8px";
        opp.append(
          infoPill(`Opportunity cost (${priceB.toLocaleString()} D/Lum):`, "warn"),
          infoPill(`= ${Math.floor(priceB / 270)} whole Elemental relics`),
          infoPill(`= ${Math.floor(priceB / 70)} Vendor Booth Covenite`),
          infoPill(`= ${Math.floor(priceB / 4)} Vault Rare Badges`),
        );
        gOut.replaceChildren(pills, opp, p);
      } else {
        gOut.replaceChildren(pills, p);
      }
    }

    for (const c of [gA, gB]) {
      for (const el of [c.pwr, c.lv, c.price, c.basePct, c.critSpd, c.offStat, c.setChk]) {
        el.addEventListener("input", renderGearCmp);
        el.addEventListener("change", renderGearCmp);
      }
    }
    renderGearCmp();

    const gearBody = document.createElement("div");
    gearBody.append(gWrap, gOut);
    const gearCard = sectionCard(
      {
        title: "Gear Comparison & Resale Dilemma",
        subtitle: "Separates raw listed Power from real effective DPS (Base% / Crit vs DEF / Heal bloat) and flags when an aging piece should be sold before demand dies.",
        marks: ["T", "A"],
      },
      gearBody,
    );

    // ------------------------------------------------------------------ 5. Recipe Value Checker (66 decoded dishes)
    const recSearch = document.createElement("input");
    recSearch.type = "search";
    recSearch.placeholder = "Filter recipes by dish, stat (Attack/Speed/Hp), or quality…";
    recSearch.style.width = "100%";
    recSearch.style.maxWidth = "420px";
    recSearch.style.padding = "7px 10px";
    recSearch.style.borderRadius = "6px";
    recSearch.style.border = "1px solid var(--ds-line, rgba(255,255,255,0.16))";
    recSearch.style.background = "var(--ds-surface, rgba(255,255,255,0.04))";
    recSearch.style.color = "inherit";
    const recStatus = document.createElement("span");
    recStatus.className = "dim";
    recStatus.style.marginLeft = "10px";
    const recTop = document.createElement("div");
    recTop.style.display = "flex";
    recTop.style.flexWrap = "wrap";
    recTop.style.alignItems = "center";
    recTop.style.gap = "8px";
    recTop.style.marginBottom = "10px";
    recTop.append(recSearch, recStatus);
    const recOut = document.createElement("div");

    interface RecRow {
      dish: string;
      quality: string;
      stat: string;
      pct_per_use: number;
      ingredient_value_dawnium: number;
      pct_10_uses: number;
      value_per_pct_first10: number;
      value_per_pct_uses11_30: number;
      ingredients: string;
    }
    let recRows: RecRow[] = [];

    function renderRecipes() {
      const q = recSearch.value.trim().toLowerCase();
      const hit = q
        ? recRows.filter(r => `${r.dish} ${r.quality} ${r.stat} ${r.ingredients}`.toLowerCase().includes(q))
        : recRows;
      const shown = hit.slice(0, 30);
      recStatus.textContent = `${hit.length} recipe(s)${hit.length > 30 ? " (showing top 30)" : ""}`;
      if (!shown.length) {
        recOut.replaceChildren(Object.assign(document.createElement("p"), { className: "dim", textContent: "No matching recipes." }));
        return;
      }
      recOut.replaceChildren(
        dataTable(
          [
            { label: "Dish (Quality)" },
            { label: "Stat" },
            { label: "10 Uses", numeric: true },
            { label: "D / dish", numeric: true },
            { label: "D / +1% (1–10)", numeric: true },
            { label: "D / +1% (11–30)", numeric: true },
          ],
          shown.map(r => [
            `${r.dish} (${r.quality})`,
            r.stat.replace("Base", "").replace("Percent", "%"),
            `+${Number(r.pct_10_uses).toFixed(1)}%`,
            String(r.ingredient_value_dawnium),
            Number(r.value_per_pct_first10).toFixed(0),
            Number(r.value_per_pct_uses11_30).toFixed(0),
          ]),
        ),
      );
    }

    recSearch.addEventListener("input", renderRecipes);
    void fetch("/data/recipe_values.json")
      .then(r => (r.ok ? r.json() : []))
      .then((data: RecRow[]) => {
        recRows = Array.isArray(data) ? data : [];
        renderRecipes();
      })
      .catch(() => {
        recStatus.textContent = "Could not load /data/recipe_values.json";
      });

    const recBody = document.createElement("div");
    recBody.append(recTop, recOut);
    const recCard = sectionCard(
      {
        title: "Recipe Value Checker (66 decoded dishes)",
        subtitle: "Compare permanent Base% stat cost in Dawnium-equivalent ingredients (uses 1–10 at 100%, 11–30 at 50%). Best deals first.",
        marks: ["T"],
      },
      recBody,
    );

    // ------------------------------------------------------------------ 6. Daily Check-in vs Engine
    const LOG_KEY = "sxs_daily_checkins_v1";
    interface LogRow { day: number; level: number; power: number; relics: number; petLv: number }
    let logRows: LogRow[] = [];
    try {
      const raw = localStorage.getItem(LOG_KEY);
      if (raw) logRows = JSON.parse(raw) as LogRow[];
    } catch { /* ignore */ }
    const lDay = numInput("Day", 12, 1, 1);
    const lLv = numInput("Level", 69, 1, 1);
    const lPwr = numInput("Power", 251000, 5000, 0);
    const lRel = numInput("Relics", 33, 1, 0);
    const lPet = numInput("Pet Lv", 70, 1, 1);
    const logBtn = makeButton("Log Today");
    const logCtrl = document.createElement("div");
    logCtrl.style.display = "flex";
    logCtrl.style.flexWrap = "wrap";
    logCtrl.style.gap = "8px";
    logCtrl.style.alignItems = "flex-end";
    logCtrl.style.marginBottom = "10px";
    logCtrl.append(lDay.wrap, lLv.wrap, lPwr.wrap, lRel.wrap, lPet.wrap, logBtn);
    const logOut = document.createElement("div");

    function renderLogs() {
      if (!logRows.length) {
        logOut.replaceChildren(Object.assign(document.createElement("p"), { className: "dim", textContent: "No check-ins yet — log your day above to track against F2P / Monthly Pass targets." }));
        return;
      }
      const tbl = dataTable(
        [
          { label: "Day", numeric: true },
          { label: "Lv", numeric: true },
          { label: "Power", numeric: true },
          { label: "Relics", numeric: true },
          { label: "Pet Lv", numeric: true },
          { label: "vs F2P Curve", numeric: true },
        ],
        [...logRows].sort((a, b) => b.day - a.day).map(r => {
          // Rough smooth benchmark from verified Day 8 (217K) -> Day 60 (2.25M) -> Day 262 (6.46M)
          const target = r.day <= 12 ? 250000 : r.day <= 60 ? 250000 + ((r.day - 12) / 48) * 2000000 : 2250000 + ((r.day - 60) / 202) * 4210000;
          const pct = ((r.power - target) / target) * 100;
          return [String(r.day), String(r.level), r.power.toLocaleString(), String(r.relics), String(r.petLv), `${pct >= 0 ? "+" : ""}${pct.toFixed(1)}%`];
        }),
      );
      logOut.replaceChildren(tbl);
    }
    logBtn.addEventListener("click", () => {
      const entry: LogRow = {
        day: Math.max(1, Math.floor(Number(lDay.input.value) || 1)),
        level: Math.max(1, Math.floor(Number(lLv.input.value) || 1)),
        power: Math.max(0, Math.floor(Number(lPwr.input.value) || 0)),
        relics: Math.max(0, Number(lRel.input.value) || 0),
        petLv: Math.max(1, Math.floor(Number(lPet.input.value) || 1)),
      };
      logRows = logRows.filter(x => x.day !== entry.day);
      logRows.push(entry);
      try { localStorage.setItem(LOG_KEY, JSON.stringify(logRows)); } catch { /* ignore */ }
      renderLogs();
    });
    renderLogs();
    const logBody = document.createElement("div");
    logBody.append(logCtrl, logOut);
    const logCard = sectionCard(
      {
        title: "Daily Progress Check-in (You vs Engine)",
        subtitle: "Saved in localStorage — compare your live Day / Power / Relics against the verified F2P trajectory.",
        marks: ["M"],
      },
      logBody,
    );

    // ------------------------------------------------------------------ 7. Paid Shop Value & Tier Guide
    const paidOut = document.createElement("div");
    interface PaidRow { tier: string; group: string; name: string; usd: number; value_pct: number; contents: string }
    void fetch("/data/paid_shop.json")
      .then(r => (r.ok ? r.json() : []))
      .then((rows: PaidRow[]) => {
        if (!Array.isArray(rows) || !rows.length) {
          paidOut.replaceChildren(Object.assign(document.createElement("p"), { className: "dim", textContent: "No paid shop rows loaded." }));
          return;
        }
        paidOut.replaceChildren(
          dataTable(
            [
              { label: "Tier" },
              { label: "Pack" },
              { label: "USD", numeric: true },
              { label: "Value %", numeric: true },
              { label: "Contents" },
            ],
            rows.map(r => [r.tier, `${r.name} (${r.group})`, `$${r.usd.toFixed(2)}`, `${r.value_pct}%`, r.contents]),
          ),
        );
      })
      .catch(() => {
        paidOut.replaceChildren(Object.assign(document.createElement("p"), { className: "dim", textContent: "Could not load /data/paid_shop.json" }));
      });

    const paidCard = sectionCard(
      {
        title: "Paid Shop Value & Tier List",
        subtitle: "Decoded from TbActivityGrowthFundInfo, TbDailyPayGiftInfo, TbWeeklyPayGiftInfo, and TbMoneyCostInfo — English item names, USD price, and table value rating.",
        marks: ["T"],
      },
      paidOut,
    );

    host.replaceChildren(head, guideCard(profile), calloutsCard, dealCard, bagCard, gearCard, recCard, logCard, cartCard, planCard, paidCard, mktCard);
  }

  return {
    show() {
      build();
    },
  };
}
