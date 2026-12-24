// Skills page: skill + charm sets per encounter situation.
import type { Bundle } from "../data.ts";
import { el, mark, SURE } from "../kit/dom.ts";
import type { ProfileStore } from "../profile/store.ts";

type SkilledItem = { name: string; tags: string[] };
type NamedItem = { name: string; icon?: string };

const GROUPS: { key: string; label: string }[] = [
  { key: "default", label: "Default — mobs & bigger mobs" },
  { key: "boss", label: "Boss fights — single target" },
  { key: "endurance", label: "Endurance — healing & survival" },
  { key: "coop", label: "Co-op — team buffs & support" },
];

const TAG_SCORE: Record<string, Record<string, number>> = {
  "Attack": { default: 3, boss: 4 },
  "SingleHit": { default: 3, boss: 4 },
  "Debuff": { default: 2, boss: 2 },
  "AbnormalDebuff": { default: 2 },
  "Repel": { default: 2 },
  "Buff": { default: 1, endurance: 2, coop: 3 },
  "Cure": { endurance: 4 },
  "Shield": { endurance: 4 },
  "Friend": { endurance: 2, coop: 4 },
  "Summon": { default: 2, endurance: 3 },
  "Counterstrike": { boss: 4, default: 2 },
  "Prop": { coop: 2 },
  "DisperseStatus": { default: 1 },
  "Auxiliary": { default: 1 },
};

const SETS: Record<string, { name: string; desc: string; skillTags: string[] }> = {
  default: { name: "Default", desc: "Mobs and bigger mobs", skillTags: ["Attack", "SingleHit", "Summon"] },
  boss: { name: "Boss fights", desc: "Single target, sustained DPS", skillTags: ["Attack", "SingleHit", "Counterstrike"] },
  endurance: { name: "Endurance", desc: "Healing & survival", skillTags: ["Cure", "Shield", "Buff", "Friend"] },
  coop: { name: "Co-op", desc: "Team buffs & support", skillTags: ["Buff", "Friend", "Prop"] },
};

export function skillsPage(root: HTMLElement, data: Bundle, profileData: any, store: ProfileStore) {
  const skills = (profileData.skills ?? {}) as Record<string, SkilledItem>;
  const charms = (profileData.charms ?? {}) as Record<string, NamedItem>;
  const p = store.get();

  let group = "default";
  let searchTerm = "";

  const search = el("input", {
    type: "text", placeholder: "Search skills/charms (name or id)…", spellcheck: false,
    value: "",
  });
  search.style.width = "min(100%, 340px)";

  function groupScore(id: string, it: SkilledItem): number {
    const tagScores = it.tags.flatMap(t => TAG_SCORE[t]?.[group] ?? 0);
    return tagScores.reduce((a, b) => a + b, 0);
  }

  function owned(id: string): boolean {
    return String(id) in p.skills || String(id) in p.charms;
  }

  function markSkill(id: string, v: number | null) {
    store.update(s => {
      if (v === null) { delete s.skills[id]; }
      else { s.skills[id] = { ...(s.skills[id] ?? {}), rank: v }; }
    });
  }
  function markCharm(id: string, v: number | null) {
    store.update(s => {
      if (v === null) { delete s.charms[id]; }
      else { s.charms[id] = { ...(s.charms[id] ?? {}), level: v }; }
    });
  }

  function adj(id: string, kind: "skill" | "charm", delta: number) {
    store.update(s => {
      if (kind === "skill") {
        const cur = (s.skills[id] ?? {}).rank ?? 0;
        const next = Math.max(0, cur + delta);
        if (next <= 0) { delete s.skills[id]; }
        else { s.skills[id] = { ...(s.skills[id] as any), rank: next }; }
      } else {
        const cur = (s.charms[id] ?? {}).level ?? 0;
        const next = Math.max(0, cur + delta);
        if (next <= 0) { delete s.charms[id]; }
        else { s.charms[id] = { ...(s.charms[id] as any), level: next }; }
      }
    });
  }

  function skillCard(id: string, it: SkilledItem): HTMLElement {
    const rank = p.skills[id]?.rank ?? 0;
    const card = el("div", { className: "card" });
    card.style.borderColor = groupScore(id, it) > 0 ? "#9b59d0" : "#7d7d7d";
    const badge = el("span", { className: "chip", textContent: rank ? String(rank) : "—", title: "rank" });
    const plus = el("button", { className: "chip", textContent: "+", type: "button" });
    const minus = el("button", { className: "chip", textContent: "−", type: "button" });
    plus.onclick = e => { e.stopPropagation(); adj(id, "skill", +1); };
    minus.onclick = e => { e.stopPropagation(); adj(id, "skill", -1); };
    card.append(
      el("div", { className: "card-body" },
        el("div", { className: "card-name" }, it.name),
        el("div", { className: "card-sub" }, id + "  ·  " + it.tags.join(", ")),
        el("div", { className: "card-controls" },
          el("span", {}, "R"), badge, plus, minus)));
    card.onclick = () => { markSkill(id, rank === 0 ? null : rank); };
    return card;
  }

  function charmCard(id: string, it: NamedItem): HTMLElement {
    const level = p.charms[id]?.level ?? 0;
    const card = el("div", { className: "card" });
    card.style.borderColor = "#9b59d0";
    const badge = el("span", { className: "chip", textContent: level ? String(level) : "—", title: "level" });
    const plus = el("button", { className: "chip", textContent: "+", type: "button" });
    const minus = el("button", { className: "chip", textContent: "−", type: "button" });
    plus.onclick = e => { e.stopPropagation(); adj(id, "charm", +1); };
    minus.onclick = e => { e.stopPropagation(); adj(id, "charm", -1); };
    card.append(
      el("div", { className: "card-body" },
        el("div", { className: "card-name" }, it.name),
        el("div", { className: "card-sub" }, id),
        el("div", { className: "card-controls" },
          el("span", {}, "L"), badge, plus, minus)));
    card.onclick = () => { markCharm(id, level === 0 ? null : level); };
    return card;
  }

  function draw() {
    const setDef = SETS[group];
    const allSkills = (Object.entries(skills) as [string, SkilledItem][])
      .sort((a, b) => groupScore(b[0], b[1]) - groupScore(a[0], a[1]) || a[1].name.localeCompare(b[1].name));
    const filteredSkills = searchTerm
      ? allSkills.filter(([id, it]) => it.name.toLowerCase().includes(searchTerm) || id.includes(searchTerm))
      : allSkills;

    const allCharms = (Object.entries(charms) as [string, NamedItem][])
      .sort((a, b) => a[1].name.localeCompare(b[1].name));
    const filteredCharms = searchTerm
      ? allCharms.filter(([id, it]) => it.name.toLowerCase().includes(searchTerm) || id.includes(searchTerm))
      : allCharms;

    const recSkills = filteredSkills.filter(([, it]) => setDef.skillTags.some(t => it.tags.includes(t)));
    const recCharms = filteredCharms;

    const skillGrid = el("div", { className: "card-grid" });
    for (const [id, it] of recSkills) {
      skillGrid.append(skillCard(id, it));
    }

    const charmGrid = el("div", { className: "card-grid" });
    for (const [id, it] of recCharms) {
      charmGrid.append(charmCard(id, it));
    }

    const ownedSkillCount = recSkills.filter(([id]) => String(id) in p.skills).length;
    const ownedCharmCount = recCharms.filter(([id]) => String(id) in p.charms).length;

    root.replaceChildren(
      el("div", { className: "fields" },
        ...GROUPS.map(g => {
          const b = el("button", {
            className: "chip" + (group === g.key ? " on" : ""), textContent: g.label, type: "button",
          });
          b.onclick = () => { group = g.key; draw(); };
          return b;
        }), el("span", { className: "dim" }, "  |  "), search),
      el("p", { className: "dim" }, setDef.desc + ". Rank your skills, level your charms — tap a card to toggle ownership. Saved in this browser."),
      el("div", { className: "panel" },
        el("div", { className: "panel-head" },
          el("h3", {}, "Recommended skills"),
          el("span", { className: "count" }, ownedSkillCount + " / " + recSkills.length + " owned")),
        recSkills.length ? skillGrid : el("p", { className: "dim" }, "No skills match this group.")),
      el("div", { className: "panel" },
        el("div", { className: "panel-head" },
          el("h3", {}, "Recommended charms"),
          el("span", { className: "count" }, ownedCharmCount + " / " + recCharms.length + " owned")),
        recCharms.length ? charmGrid : el("p", { className: "dim" }, "No charms match this group.")),
      el("p", { className: "dim" },
        ...(Object.keys(SURE) as (keyof typeof SURE)[]).flatMap(k => [mark(k), ` ${SURE[k]}. `])),
    );
  }

  search.addEventListener("input", () => { searchTerm = search.value.toLowerCase(); draw(); });
  store.subscribe(draw);
  draw();
}
