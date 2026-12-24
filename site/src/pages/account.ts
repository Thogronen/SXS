// My account: the profile overview, and saving it to or loading it from a file.
// Sprite-backed cards for gear, inventory, skills, companions, pets; links to every list.
import type { Bundle } from "../data.ts";
import { el, mark, SURE } from "../kit/dom.ts";
import { emptyProfile, formatProfile, MAIN_STATS, parseProfile, type Profile } from "../profile/schema.ts";
import type { ProfileStore } from "../profile/store.ts";

const CURRENCY = { "1": "Rolla", "2": "Dawnium", "57": "Stamina", "52": "Contribution Point",
  "107": "Bond Trinket", "110": "Stellatie", "120": "Temporal Crystal" };

export function accountPage(root: HTMLElement, data: Bundle, profileData: any, store: ProfileStore) {
  let message = "", pending: { profile: Profile; summary: string } | null = null, confirmClear = false;

  const classNames = new Map(data.page.classes.flatMap(c => Object.entries(c).map(([k, v]) => [k, v.name] as const)));
  const summary = (p: Profile) => `${p.name || "no name"}, ${Object.keys(p.relics).length} relics, ${Object.keys(p.stats).length} stats`;

  function iconUrl(path: string): string { return "/data/icons/" + path; }

  function img(path: string, size = 48): HTMLImageElement {
    const i = document.createElement("img");
    i.width = size; i.height = size; i.alt = "";
    i.onerror = function () { (this as HTMLImageElement).style.display = "none"; };
    i.src = iconUrl(path);
    return i;
  }

  const field = (label: string, control: HTMLElement) => el("label", { className: "field" }, el("span", {}, label), control);

  function number(value: number | undefined, placeholder: string, change: (v: number | undefined) => void, whole = false) {
    const input = el("input", { type: "number", min: "1", value: value === undefined ? "" : String(value), placeholder, inputMode: "numeric" });
    input.addEventListener("change", () => {
      const v = Number(input.value);
      change(v > 0 ? (whole ? Math.min(999, Math.max(1, Math.round(v))) : v) : undefined);
    });
    return input;
  }

  function select(value: string | undefined, options: [string, string][], change: (v: string | undefined) => void) {
    const s = el("select", {}, el("option", { value: "" }, "not set"), ...options.map(([v, t]) => el("option", { value: v }, t)));
    if (value && !options.some(o => o[0] === value)) s.append(el("option", { value }, value));
    s.value = value ?? "";
    s.addEventListener("change", () => change(s.value || undefined));
    return s;
  }

  function set<T extends object, K extends keyof T>(o: T, k: K, v: T[K] | undefined) { v === undefined ? delete o[k] : o[k] = v; }

  function button(text: string, action: () => void) {
    const b = el("button", { className: "chip", textContent: text, type: "button" });
    b.addEventListener("click", action);
    return b;
  }

  function download() {
    const p = store.get();
    const url = URL.createObjectURL(new Blob([formatProfile(p)], { type: "application/json" }));
    el("a", { href: url, download: `sxs-profile${p.name ? "-" + p.name.replace(/[^\w-]+/g, "_") : ""}.json` }).click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  function offer(json: string) {
    pending = null;
    try {
      const profile = parseProfile(json);
      pending = { profile, summary: summary(profile) };
      message = "";
    } catch (e) { message = (e as Error).message; }
    draw();
  }

  function statChip(label: string, key: string, p: Profile): HTMLElement {
    const v = p.stats[key];
    return el("div", { className: "stat" },
      el("div", { className: "stat-label" }, label),
      el("div", { className: "stat-value" }, v === undefined ? "–" : String(v)));
  }

  function statInput(label: string, key: string, p: Profile): HTMLElement {
    const v = p.stats[key];
    const input = number(v, "", nv => store.update(q => set(q.stats, key, nv)));
    input.style.width = "110px";
    return el("div", { className: "stat" },
      el("div", { className: "stat-label" }, label),
      input);
  }

  function panelHead(title: string, link: string): HTMLElement {
    return el("div", { className: "panel-head" },
      el("h3", {}, title),
      el("span", { className: "count" }, ""),
      el("a", { href: link }, "view all →"));
  }

  function card(name: string, sub: string, iconPath: string): HTMLElement {
    return el("div", { className: "card" },
      img(iconPath),
      el("div", { className: "card-body" },
        el("div", { className: "card-name" }, name),
        el("div", { className: "card-sub" }, sub)));
  }

  function gearPanel(p: Profile): HTMLElement {
    return el("section", { className: "panel" },
      panelHead("Gear", "#/gear"),
      el("div", { className: "card-grid" }, ...p.gear.map((g, i) =>
        card("item " + g.item, g.level !== undefined ? "Lv " + g.level : "", "equipment/" + g.item + ".png"))));
  }

  function inventoryPanel(p: Profile, items: any): HTMLElement {
    const entries = Object.entries(p.inventory).map(([id, n]) => [id, n] as [string, number])
      .sort((a, b) => (items.items?.[b[0]]?.name || "").localeCompare(items.items?.[a[0]]?.name || ""))
      .slice(0, 12);
    return el("section", { className: "panel" },
      panelHead("Inventory", "#/account/inventory"),
      el("div", { className: "card-grid" }, ...entries.map(([id, n]) => {
        const it = items.items?.[id];
        return card(it ? it.name : "item " + id, "x" + n, it?.icon || "items/0.png");
      })));
  }

  function skillsPanel(p: Profile, items: any): HTMLElement {
    const entries = Object.entries(p.skills);
    return el("section", { className: "panel" },
      panelHead("Skills", "#/skills"),
      el("div", { className: "card-grid" }, ...entries.map(([id, sk]) => {
        const it = items.items?.[id];
        return card(it ? it.name : "skill " + id,
          (sk.rank !== undefined ? "R" + sk.rank : "") + (sk.level !== undefined ? " · Lv " + sk.level : ""),
          it?.icon || "items/0.png");
      })));
  }

  function companionsPanel(p: Profile, items: any): HTMLElement {
    const entries = Object.entries(p.companions);
    return el("section", { className: "panel" },
      panelHead("Companions", "#/companions"),
      el("div", { className: "card-grid" }, ...entries.map(([cid, aff]) => {
        const it = items.companions?.[cid];
        return card(it ? it.name : "partner " + cid, "Affinity " + aff, "companions/partners/" + cid + ".png");
      })));
  }

  function petsPanel(p: Profile, items: any): HTMLElement {
    const entries = Object.entries(p.pets);
    return el("section", { className: "panel" },
      panelHead("Pets", "#/pets"),
      el("div", { className: "card-grid" }, ...entries.map(([cid, pet]) => {
        const it = items.pets?.[cid];
        return card(it ? it.name : "pet " + cid, pet.level !== undefined ? "Lv " + pet.level : "",
          it?.icon || "companions/pet_heads/0.png");
      })));
  }

  function relicsPanel(p: Profile): HTMLElement {
    const stars = Object.values(p.relics);
    return el("section", { className: "panel" },
      panelHead("Relics", "#/relics"),
      el("div", { className: "card-grid" },
        card(stars.length + " marked", stars.reduce((a, b) => a + b, 0) + " stars in total", "relics/61001.png")));
  }

  function draw() {
    const p = store.get();
    const name = el("input", { type: "text", value: p.name ?? "", maxLength: 80 });
    name.addEventListener("change", () => store.update(q => set(q, "name", name.value.trim() || undefined)));

    const relicStars = Object.values(p.relics);
    const file = el("input", { type: "file", accept: ".json,application/json" });
    file.addEventListener("change", () => { file.files?.[0]?.text().then(offer); });
    const paste = el("textarea", { rows: 3, placeholder: "…or paste an exported profile here" });

    const kids: any[] = [
      el("h1", {}, "My profile"),
      el("p", { className: "dim" }, "Your numbers, used by every page. Saved in this browser only; nothing is sent anywhere."),
    ];
    if (store.problem) kids.push(el("p", { className: "problem" }, store.problem));

    kids.push(
      el("section", { className: "topbar" },
        // Class picker
        el("div", { className: "field" },
          el("label", {}, "Class"),
          select(p.character.cls, [...classNames], v => store.update(q => set(q.character, "cls", v)))),
        // Character preview: class sprite + clothing icon
        el("div", { className: "character-preview" },
          el("div", { className: "char-sprite" },
            img("classes/" + (p.character.cls || "Fashi") + ".png", 96)),
          el("div", { className: "char-clothing" },
            el("div", { className: "outfit-badge" }, "👕"),
            el("div", { className: "clothing-label" }, "Outfit"))),
        // Editable stats
        el("div", { className: "who" },
          el("div", { className: "who-name" }, name),
          el("div", { className: "who-rank" },
            el("span", {}, "Lv "),
            number(p.character.level, "–", v => store.update(q => set(q.character, "level", v)), true),
            el("span", { className: "divider" }, "·"),
            el("span", {}, p.character.rank || "–"))),
        el("div", { className: "stats" },
          ...MAIN_STATS.map(([key, label]) => statInput(label, key, p)))),

      el("nav", { className: "section-nav" },
        el("a", { href: "#", onclick: () => { draw(); } }, "Overview"),
        el("a", { href: "#/gear" }, "Gear"),
        el("a", { href: "#/account/inventory" }, "Inventory"),
        el("a", { href: "#/skills" }, "Skills"),
        el("a", { href: "#/companions" }, "Companions"),
        el("a", { href: "#/pets" }, "Pets"),
        el("a", { href: "#/relics" }, "Relics")),

      el("section", { className: "panels" },
        gearPanel(p),
        inventoryPanel(p, profileData),
        skillsPanel(p, profileData),
        companionsPanel(p, profileData),
        petsPanel(p, profileData),
        relicsPanel(p)),

      el("section", {}, el("h2", {}, "Export and import"),
        el("div", { className: "bar" }, button("Export to a file", download),
          button("Copy as text", () => {
            navigator.clipboard.writeText(formatProfile(store.get()))
              .then(() => { message = "Copied."; draw(); }, () => { message = "Could not copy. Export to a file instead."; draw(); });
          })),
        field("Import a file", file), paste,
        el("div", { className: "bar" }, button("Import pasted text", () => offer(paste.value))),
        ...(message ? [el("p", { role: "status" }, message)] : []),
        ...(pending ? [el("div", { className: "confirm" },
          el("p", {}, `Replace your profile (${summary(p)}) with the imported one (${pending.summary})?`),
          el("div", { className: "bar" },
            button("Replace", () => { const next = pending!.profile; pending = null; message = "Imported."; store.replace(next); }),
            button("Keep mine", () => { pending = null; draw(); })))] : []),
        el("div", { className: "bar" }, ...(confirmClear
          ? [button("Yes, erase my profile", () => { confirmClear = false; message = "Erased."; store.replace(emptyProfile()); }),
            button("Cancel", () => { confirmClear = false; draw(); })]
          : [button("Erase profile…", () => { confirmClear = true; draw(); })])))
    );

    kids.push(
      el("p", { className: "dim" }, "How sure a figure is: ",
        ...(Object.keys(SURE) as (keyof typeof SURE)[]).flatMap(k => [mark(k), "` ${SURE[k]}. "])));
    root.replaceChildren(...kids);
  }

  store.subscribe(draw);
  draw();
}
