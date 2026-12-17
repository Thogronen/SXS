// My account: the profile overview, and saving it to or loading it from a file.
import type { Bundle } from "../data.ts";
import { el, mark, SURE } from "../kit/dom.ts";
import { emptyProfile, formatProfile, MAIN_STATS, parseProfile, type Profile } from "../profile/schema.ts";
import type { ProfileStore } from "../profile/store.ts";

export function accountPage(root: HTMLElement, data: Bundle, store: ProfileStore) {
  let message = "", pending: { profile: Profile; summary: string } | null = null, confirmClear = false;

  const classNames = new Map(data.page.classes.flatMap(c => Object.entries(c).map(([k, v]) => [k, v.name] as const)));
  const summary = (p: Profile) => `${p.name || "no name"}, ${Object.keys(p.relics).length} relics, ${Object.keys(p.stats).length} stats`;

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

  function draw() {
    const p = store.get();
    const name = el("input", { type: "text", value: p.name ?? "", maxLength: 80 });
    name.addEventListener("change", () => store.update(q => set(q, "name", name.value.trim() || undefined)));

    const relicStars = Object.values(p.relics);
    const file = el("input", { type: "file", accept: ".json,application/json" });
    file.addEventListener("change", () => { file.files?.[0]?.text().then(offer); });
    const paste = el("textarea", { rows: 3, placeholder: "…or paste an exported profile here" });

    root.replaceChildren(
      el("h1", {}, "My account"),
      el("p", {}, "Your numbers, used by every page. They are saved in this browser only; nothing is sent anywhere."),
      ...(store.problem ? [el("p", { className: "problem" }, store.problem)] : []),
      el("section", {}, el("h2", {}, "Overview"),
        el("div", { className: "fields" },
          field("Name", name),
          field("Level", number(p.character.level, "not set", v => store.update(q => set(q.character, "level", v)), true)),
          field("Rank", select(p.character.rank, data.game.subranks.map(s => [s, s]), v => store.update(q => set(q.character, "rank", v)))),
          field("Class", select(p.character.cls, [...classNames], v => store.update(q => set(q.character, "cls", v))))),
        el("p", { className: "dim" }, "Level, rank and class are saved but no page uses them yet.")),
      el("section", {}, el("h2", {}, "Stat screen ", mark("M")),
        el("div", { className: "fields" }, ...MAIN_STATS.map(([key, label]) =>
          field(label, number(p.stats[key], String(data.game.player.sheet[key]), v => store.update(q => set(q.stats, key, v)))))),
        el("p", { className: "dim" }, `An empty box uses the grey example number, from a level ${data.game.player.level} Mage. ` +
          "The model reads these as a Mage's stat screen, so for other classes the results are rougher.")),
      el("section", {}, el("h2", {}, "Relics"),
        el("p", {}, `${relicStars.length} marked, ${relicStars.reduce((a, b) => a + b, 0)} stars in total. `,
          el("a", { href: "#/relics" }, "Mark them on the Relics page."))),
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
          : [button("Erase profile…", () => { confirmClear = true; draw(); })]))),
      el("p", { className: "dim" }, "How sure a figure is: ",
        ...(Object.keys(SURE) as (keyof typeof SURE)[]).flatMap(k => [mark(k), ` ${SURE[k]}. `])));
  }

  store.subscribe(draw);
  draw();
}
