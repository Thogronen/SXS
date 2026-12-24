// Pets (Fantomon) page built entirely on the reusable site/src/kit/ templates.
// Two clean views: (1) Tier List & 4-Slot Lineup, (2) Unlocks & Investment.
// Owned pets sync directly with ProfileStore (profile.pets); Island / Class / Mode / Owned-only are the
// shared setup (profile.context), so they stay as set when the player switches tabs.
import type { PetInfo, PetsBundle } from "../data.ts";
import {
  chipRow,
  contextBar,
  dataTable,
  detailDrawer,
  el,
  infoPill,
  lineupGrid,
  mark,
  sectionCard,
  subViewTabs,
  tierBoard,
  type LineupSlot,
  type TierBoardEntry,
} from "../kit/index.ts";
import type { Mode } from "../profile/schema.ts";
import type { ProfileStore } from "../profile/store.ts";

type PetView = "tiers" | "invest";
type ModeKey = Mode;

const MODES: readonly { value: ModeKey; label: string }[] = [
  { value: "Packs", label: "Map Clear (Packs + Elites)" },
  { value: "Bosses", label: "Bosses (1v1)" },
  { value: "Events_DPS", label: "Events / Daily Bosses" },
  { value: "PvP_Arena", label: "PvP (Arena)" },
];

const CLASSES = ["Sorcerer", "Sage", "Duelist", "Knight", "Warrior", "Mage"] as const;
const Q_ORDER: Record<string, number> = { Mythic: 3, Legendary: 2, Epic: 1 };

export function petsPage(root: HTMLElement, bundle: PetsBundle, profile: ProfileStore): { show(): void } {
  let view: PetView = "tiers";
  // read from the shared setup at every draw; these are the page's defaults when nothing is set
  let regionIdx = 0, cls: string = CLASSES[0], mode: ModeKey = "Bosses", ownedOnly = false;
  function readContext() {
    const c = profile.context();
    regionIdx = Math.min(Math.max(0, (c.island ?? 2) - 1), Math.max(0, bundle.regions.length - 1));
    cls = c.cls && (CLASSES as readonly string[]).includes(c.cls) ? c.cls : CLASSES[0];
    mode = c.mode ?? "Bosses";
    ownedOnly = c.ownedOnly ?? false;
  }
  let trayOpen = false;
  let selectedPet: string | null = null;

  const ownedSet = () => new Set(Object.keys(profile.get().pets));

  function toggleOwned(name: string) {
    profile.update((p) => {
      if (p.pets[name]) delete p.pets[name];
      else p.pets[name] = {};
    });
    render();
  }

  function setOwnedPreset(names: string[]) {
    profile.update((p) => {
      p.pets = {};
      for (const n of names) p.pets[n] = {};
    });
    profile.setContext({ ownedOnly: true });
    render();
  }

  function scoreFor(pet: PetInfo): { score: number; fast: number; long: number; modeExact: boolean } {
    const exact = bundle.scenarios.find((s) => s.cls === cls && s.scen === mode && s.pet === pet.name);
    if (exact) return { score: exact.score, fast: exact.fast, long: exact.long, modeExact: true };
    const fb = bundle.fallback.find((f) => f.cls === cls && f.pet === pet.name);
    if (fb) return { score: fb.score, fast: fb.fast, long: fb.long, modeExact: false };
    return { score: 0, fast: 0, long: 0, modeExact: false };
  }

  function render() {
    readContext();
    const own = ownedSet();
    const region = bundle.regions[regionIdx];
    root.replaceChildren();

    root.append(
      el("h1", { textContent: "Pet (Fantomon) tiers" }),
      el(
        "p",
        {},
        "Compare main-slot assist skills and sub-slot stat curves. Click a card for details; right-click to toggle Owned. ",
        mark("T"), " game tables, ", mark("M"), " battle model, ", mark("A"), " assumed.",
      ),
    );

    // 2 clean sub-views
    root.append(
      subViewTabs<PetView>(
        [
          { value: "tiers", label: "Tier List & 4-Slot Lineup" },
          { value: "invest", label: "Unlocks & Investment" },
        ],
        view,
        (v) => { view = v; render(); },
      ),
    );

    // Shared context bar (Island / Class / Mode / Owned filter)
    const ownedControls = el("div", { className: "ds-chips" });
    const btnAll = el("button", { type: "button", className: "ds-chip", textContent: "All Pets", onclick: () => { profile.setContext({ ownedOnly: false }); render(); } });
    btnAll.setAttribute("aria-pressed", String(!ownedOnly));
    const btnMine = el("button", { type: "button", className: "ds-chip", textContent: `Only Owned (${own.size})`, onclick: () => { profile.setContext({ ownedOnly: true }); render(); } });
    btnMine.setAttribute("aria-pressed", String(ownedOnly));
    const btnTray = el("button", { type: "button", className: "ds-chip", textContent: trayOpen ? "Hide My Pets ▴" : "Select My Pets ▾", onclick: () => { trayOpen = !trayOpen; render(); } });
    btnTray.setAttribute("aria-pressed", String(trayOpen));
    ownedControls.append(btnAll, btnMine, btnTray);

    const ctx = contextBar([
      {
        label: "Island",
        options: bundle.regions.map((r, i) => ({ value: i, label: `${i + 1} · ${r.name}`, sub: `lv ${r.caps[r.caps.length - 1]}` })),
        active: regionIdx,
        onSelect: (i: number) => { profile.setContext({ island: i + 1 }); render(); },
      },
      {
        label: "Class",
        options: CLASSES.map((c) => ({ value: c, label: c })),
        active: cls,
        onSelect: (c: string) => { profile.setContext({ cls: c }); render(); },
      },
      {
        label: "Mode",
        options: MODES,
        active: mode,
        onSelect: (m: ModeKey) => { profile.setContext({ mode: m }); render(); },
      },
    ]);
    ctx.append(el("div", { className: "ds-context-row" }, el("span", { className: "ds-context-label", textContent: "Owned" }), ownedControls));

    if (trayOpen) {
      const trayHeader = el(
        "div",
        { className: "ds-context-row" },
        el("span", { className: "ds-section-sub", textContent: "Saved to your browser profile (shared across pages):" }),
        el("button", {
          type: "button",
          className: "ds-chip",
          textContent: "Preset: Week-1 Server",
          onclick: () => setOwnedPreset(bundle.pets.filter((p) => p.week1).map((p) => p.name)),
        }),
        el("button", {
          type: "button",
          className: "ds-chip",
          textContent: "Clear Owned",
          onclick: () => setOwnedPreset([]),
        }),
      );
      const chips = chipRow(
        bundle.pets.map((p) => ({ value: p.name, label: `${own.has(p.name) ? "✓ " : ""}${p.name}`, sub: p.gate.split(" ")[0] })),
        (name) => own.has(name),
        toggleOwned,
      );
      ctx.append(trayHeader, chips);
    }
    root.append(ctx);

    if (view === "invest") {
      renderInvest(root);
      return;
    }

    // Score & rank pets
    const scored = bundle.pets
      .filter((p) => !ownedOnly || own.has(p.name))
      .map((p) => ({ pet: p, ...scoreFor(p) }))
      .sort((a, b) => b.score - a.score);

    const bestScore = scored.find((x) => x.modeExact)?.score ?? (scored[0]?.score || 1);
    const entries: TierBoardEntry[] = scored.map((x) => {
      const tier = !x.score ? "?" : x.score >= 0.75 * bestScore ? "S" : x.score >= 0.5 * bestScore ? "A" : x.score >= 0.25 * bestScore ? "B" : "C";
      return {
        id: x.pet.name,
        name: x.pet.name,
        quality: x.pet.quality,
        icon: x.pet.icon || undefined,
        owned: own.has(x.pet.name),
        selected: selectedPet === x.pet.name,
        tier,
        metaLines: x.score
          ? [`${x.pet.quality} · ${x.score.toFixed(1)}`, `+${x.fast.toFixed(0)}% spd / +${x.long.toFixed(0)}% surv${x.modeExact ? "" : " (base)"}`]
          : [`${x.pet.quality} · ${x.pet.role}`, "stats only"],
        tag: x.pet.gate,
        title: `${x.pet.name} — ${x.pet.skill || x.pet.role}`,
      };
    });

    // 1. Recommended 4-Slot Lineup
    const main = scored[0];
    const subs = scored
      .filter((x) => !main || x.pet.name !== main.pet.name)
      .sort((a, b) => (Q_ORDER[b.pet.quality] ?? 0) - (Q_ORDER[a.pet.quality] ?? 0) || b.score - a.score)
      .slice(0, 3);

    const slots: LineupSlot[] = main
      ? [
          {
            label: "Slot 1 · Main (100% + Skill)",
            title: main.pet.name,
            note: `Score ${main.score.toFixed(1)} (+${main.fast.toFixed(0)}% spd / +${main.long.toFixed(0)}% surv)`,
            quality: main.pet.quality,
          },
          ...[0, 1, 2].map((i) => ({
            label: `Slot ${i + 2} · Sub (50% Stats, Lv ${[40, 70, 100][i]})`,
            title: subs[i] ? subs[i].pet.name : "—",
            note: subs[i] ? `${subs[i].pet.quality} stat curve (skill inactive)` : "Select more owned pets",
            quality: subs[i]?.pet.quality,
          })),
        ]
      : [{ label: "Slot 1 · Main", title: "None selected", note: "Toggle pets in Select My Pets above." }];

    root.append(
      sectionCard(
        {
          title: "Recommended 4-Slot Lineup",
          subtitle: ownedOnly ? "From your owned pets" : "Theoretical best (toggle Only Owned to filter out locked pets)",
          marks: ["T", "M"],
        },
        lineupGrid(slots),
      ),
    );

    // 2. Main-Slot Tier Board + Detail Drawer
    const modeLabel = MODES.find((m) => m.value === mode)?.label ?? mode;
    const boardChildren: Node[] = [
      tierBoard(
        entries,
        {
          onClick: (id) => { selectedPet = selectedPet === id ? null : id; render(); },
          onToggleOwned: toggleOwned,
        },
        ["S", "A", "B", "C", "?"],
        ownedOnly ? "No owned pets marked yet — click Select My Pets above or right-click any card." : "No pets match the current filters.",
      ),
    ];

    const sel = selectedPet ? bundle.pets.find((p) => p.name === selectedPet) : undefined;
    if (sel) {
      const sc = scoreFor(sel);
      boardChildren.push(
        detailDrawer(
          {
            title: `${sel.name} (${sel.quality} ${sel.role})`,
            right: infoPill(sel.gate, sel.week1 ? "ok" : "warn"),
          },
          el("p", {}, el("b", { textContent: `${sel.skill || "Assist skill"}: ` }), sel.text || "No description in tables."),
          el("p", {
            textContent: sc.score
              ? `${modeLabel} · ${cls}: Score ${sc.score.toFixed(1)} (+${sc.fast.toFixed(1)}% kill speed / +${sc.long.toFixed(1)}% survival)${sc.modeExact ? "" : " — Elite I baseline score (not yet re-run on this mode)"}.`
              : "Skill is not modelled beyond base stats.",
          }),
          el("p", {
            textContent: `Source: ${sel.where} · Gate: ${sel.condition} (${sel.when}) · Eats: ${sel.plot || sel.role} · Merge: ${sel.shards} shards.`,
          }),
        ),
      );
    }

    root.append(
      sectionCard(
        {
          title: "Main-Slot Tier List",
          subtitle: `${region ? `${region.name} (pet lv ${region.caps[region.caps.length - 1]}) · ` : ""}${cls} · ${modeLabel}`,
          marks: ["M"],
          right: infoPill("Right-click card = Owned"),
        },
        ...boardChildren,
      ),
    );

    // 3. Sub-Slots 2–4 Quality Reference
    const tiers = ["Mythic", "Legendary", "Epic"].map((q) => {
      const list = bundle.pets.filter((p) => p.quality === q && (!ownedOnly || own.has(p.name)));
      const sample = bundle.pets.find((p) => p.quality === q);
      return [
        el("b", { textContent: q }),
        sample ? `ATK ${sample.atk50} / HP ${sample.hp50}` : "—",
        list.length ? list.map((p) => p.name).join(", ") : "None owned",
      ] as const;
    });
    root.append(
      sectionCard(
        {
          title: "Sub-Slots 2–4 Reference (50% Stats, No Assist Skill)",
          subtitle: "Every pet of the same quality shares identical base stats",
          marks: ["T"],
        },
        dataTable(
          [{ label: "Quality" }, { label: "Lv 50 Stats" }, { label: "Pets" }],
          tiers,
        ),
      ),
    );
  }

  function renderInvest(container: HTMLElement) {
    // 1. Unlock & Rotation Schedule
    const scheduleRows = bundle.pets
      .filter((p) => p.quality === "Mythic" || p.name === "Kels" || !p.week1)
      .map((p) => [
        el("b", { textContent: p.name }),
        p.where,
        p.condition,
        p.when,
      ] as const);

    container.append(
      sectionCard(
        {
          title: "1. Pet Unlocks & Mythic Shop Rotation",
          subtitle: `Calendar dates assume Server Day 1 = ${bundle.day1} (from TbConditionInfo 523/531/532)`,
          marks: ["T", "A"],
        },
        dataTable(
          [{ label: "Pet" }, { label: "Source" }, { label: "Table Gate [T]" }, { label: "Estimated Timing [A]" }],
          scheduleRows,
        ),
      ),
    );

    // 2. Upgrade Priority
    container.append(
      sectionCard(
        {
          title: "2. Upgrade Priority & Feeding Order",
          subtitle: "Replaces the old Invest + Feeding plan tabs",
          marks: ["M", "T"],
        },
        el(
          "ol",
          { className: "ds-list" },
          el("li", {}, el("b", { textContent: "Fill Slot 1 (Main) first: " }), "Kels via Arena shards is the fastest F2P Legendary; Nyxarchon if spending Summon Crystals."),
          el("li", {}, el("b", { textContent: "Level active 4-slot lineup with Treats " }), "up to the island pet level cap (100% share on Slot 1, 50% on Slots 2–4)."),
          el("li", {}, el("b", { textContent: "Feed Aptitude Tree Pages 1–2 " }), "(Wool for Attackers, Eggs for Tanks, Essence for Assistance) — first 250 materials give the highest gain per Guild Token."),
          el("li", {}, el("b", { textContent: "Raise Assist Skill Colour only at colour steps " }), "(Epic → Legendary = 90 shards; stars inside one colour don't change the modelled skill value)."),
          el("li", {}, el("b", { textContent: "Potential Panel " }), "stays locked until Harpadia Region 76 (Lv 180), but shards spent on skill colours count retroactively."),
        ),
      ),
    );

    // 3. Chest & Shop Reference
    const chest = bundle.econ.chest;
    container.append(
      sectionCard(
        {
          title: "3. Chest Odds & Weekly Shop Sources",
          subtitle: "Replaces Keep up & retires the 20-field My plan spreadsheet",
          marks: ["T"],
        },
        el(
          "p",
          { className: "ds-note" },
          `Fantomon Chest (1 Bond Trinket/pull): Legendary whole ${chest.whole_legendary} · Legendary shards ${chest.shards_legendary} · Epic whole ${chest.whole_epic} · Epic shards ${chest.shards_epic} · Summon Crystal ${chest.crystal}.`,
        ),
        dataTable(
          [{ label: "Shop" }, { label: "Cost & Stock" }, { label: "Gate" }],
          bundle.econ.sources.map((r) => [el("b", { textContent: r[0] }), r[1], r[2]]),
        ),
      ),
    );
  }

  return {
    show() { render(); },
  };
}
