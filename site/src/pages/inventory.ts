// Inventory page: item tabs — items (consumables), gear/gems (only imported), dish (ingredients & dishes), random rewards (what each chest can drop).
import type { Bundle } from "../data.ts";
import { el, mark, SURE } from "../kit/dom.ts";
import type { ProfileStore } from "../profile/store.ts";

type Item = { name: string; quality: string; type: string; icon: string };
type ItemLookup = Record<string, Item>;
type RandomReward = {
  idList: number[]; weights: number[]; itemTypes: string[]; itemFilters: string[]; elementTypes: string[];
  rank: number; quality: string; minCount: number; maxCount: number;
};
type RandomRewardLookup = Record<string, RandomReward>;

const GEAR_TYPES = new Set([
  "Sword", "Wand", "Helmet", "Clothes", "Boot", "Shield", "Glove", "Book", "Ball",
  "SecondWeaponAppearance", "MainWeaponAppearance", "ClothesAppearance",
  "HeadAppearance", "HairAppearance", "BackAppearance", "FaceAppearance",
  "FacePaintAppearance", "CommonEquipPiece",
]);
const GEM_TYPE = "Gem";
const DISH_TYPES = new Set(["Cooking", "CookingMaterial", "CookingFormula"]);
const SKILL_TYPES = new Set([
  "ActiveSkill", "PassiveSkill", "ActiveSkillPiece", "PassiveSkillPiece",
  "MonsterActiveSkill", "MonsterPassiveSkill", "EntitySkill", "PropActiveSkill", "PropPassiveSkill"
]);
const CHARM_TYPES = new Set(["HonorTitle", "Badge", "SeasonBadge", "NpcGift"]);
const RELIC_TYPES = new Set(["Treasure", "TreasurePiece", "TreasureSuit", "TreasureChest", "RandomTreasureChest", "RandomTreasurePiece"]);

const TABS: { key: string; label: string }[] = [
  { key: "items", label: "Items" },
  { key: "gear", label: "Gear" },
  { key: "gems", label: "Gems" },
  { key: "dish", label: "Dish" },
  { key: "random", label: "Random" },
];

export function inventoryPage(root: HTMLElement, data: Bundle, profileData: any, store: ProfileStore) {
  const items = (profileData.items ?? {}) as ItemLookup;
  const randomRewards = (profileData.random_rewards ?? {}) as RandomRewardLookup;
  const p = store.get();

  let tab = "items";
  let searchTerm = "";
  let pendingFocus: string | null = null;

  function qualityColor(q: string): string {
    switch (q) {
      case "White": return "#7d7d7d";
      case "Blue": return "#5b8df0";
      case "Purple": return "#a36bf0";
      case "Orange": return "#f0a33b";
      case "Gold": return "#f0d03b";
      case "Red": return "#f05b5b";
      case "Rainbow": return "#c06bf0";
      default: return "#999";
    }
  }

  function owned(id: string): number {
    return p.inventory[id] ?? 0;
  }

  function expandRandomPool(rr: RandomReward): string[] {
    if (rr.idList.length > 0) {
      return rr.idList.map(id => {
        const it = items[String(id)];
        return it ? it.name : ("item " + id);
      });
    }
    // Filter-based pool: match items by type/filter/element
    const all = Object.entries(items) as [string, Item][];
    return all.filter(([, it]) => {
      if (rr.itemTypes.length && !rr.itemTypes.includes(it.type)) return false;
      if (rr.itemFilters.length) return false; // ItemFilters not yet resolved client-side
      if (rr.elementTypes.length) return false; // ElementTypes not yet resolved client-side
      return true;
    }).map(([, it]) => it.name);
  }

  function categoryRows(): [string, Item][] {
    const all = (Object.entries(items) as [string, Item][])
      .sort((a, b) => a[1].name.localeCompare(b[1].name));
    if (tab === "gear") return all.filter(([, it]) => GEAR_TYPES.has(it.type));
    if (tab === "gems") return all.filter(([, it]) => it.type === GEM_TYPE);
    if (tab === "dish") return all.filter(([, it]) => DISH_TYPES.has(it.type));
    return all.filter(([, it]) => !SKILL_TYPES.has(it.type) && !CHARM_TYPES.has(it.type) && !RELIC_TYPES.has(it.type));
  }

  function entryCard(id: string, it: Item): HTMLElement {
    const n = owned(id);
    const card = el("div", { className: "card" });
    card.style.borderColor = qualityColor(it.quality);
    const qty = el("input", { type: "number", min: "0", value: String(n), title: "quantity you hold" });
    qty.dataset.id = id;
    qty.className = "qty";
    qty.style.width = "5ch";
    qty.disabled = (tab === "gear" || tab === "gems") && n === 0;
    qty.onchange = () => {
      pendingFocus = id;
      const v = Math.max(0, Number(qty.value || 0));
      store.update(s => {
        const inv = { ...s.inventory };
        if (v <= 0) { delete inv[id]; } else { inv[id] = v; }
        s.inventory = inv;
      });
    };
    card.append(
      el("img", { src: "/data/icons/" + it.icon, width: 40, height: 40, alt: "", loading: "lazy" }),
      el("div", { className: "card-body" },
        el("div", { className: "card-name" }, it.name),
        el("div", { className: "card-sub" }, id + "  ·  " + it.type + "  ·  " + it.quality)),
      qty);
    return card;
  }

  function randomCard(id: string, rr: RandomReward): HTMLElement {
    const it = items[id];
    const n = owned(id);
    const card = el("div", { className: "card" });
    card.style.borderColor = qualityColor(it ? it.quality : rr.quality);
    const pool = expandRandomPool(rr);
    const poolNames = pool.slice(0, 6).join(", ") + (pool.length > 6 ? " …" : "");
    const cardName = el("div", { className: "card-name" }, it ? it.name : ("item " + id));
    const cardSub = el("div", { className: "card-sub" }, id + "  ·  " + rr.quality + "  ·  " + pool.length + " possible");
    const details = el("div", { className: "card-sub" }, poolNames);
    details.style.fontSize = "10px";
    details.style.color = "var(--dim)";
    const qty = el("input", { type: "number", min: "0", value: String(n), title: "quantity you hold" });
    qty.dataset.id = id;
    qty.className = "qty";
    qty.style.width = "5ch";
    qty.onchange = () => {
      pendingFocus = id;
      const v = Math.max(0, Number(qty.value || 0));
      store.update(s => {
        const inv = { ...s.inventory };
        if (v <= 0) { delete inv[id]; } else { inv[id] = v; }
        s.inventory = inv;
      });
    };
    card.append(
      el("img", { src: "/data/icons/" + (it?.icon || "items/0.png"), width: 40, height: 40, alt: "", loading: "lazy" }),
      el("div", { className: "card-body" }, cardName, cardSub, details),
      qty);
    return card;
  }

  function tabBtn(key: string): HTMLElement {
    const b = el("button", {
      className: "chip" + (tab === key ? " on" : ""), textContent: key.charAt(0).toUpperCase() + key.slice(1),
      type: "button",
    });
    b.onclick = () => { tab = key; draw(); };
    return b;
  }

  const search = el("input", {
    type: "text", placeholder: "Search items (name or id)…", spellcheck: false,
    value: "",
  });
  search.style.width = "min(100%, 340px)";

  function draw() {
    const rows = categoryRows();
    const filtered = searchTerm
      ? rows.filter(([id, it]) => it.name.toLowerCase().includes(searchTerm) || id.includes(searchTerm))
      : rows;

    const grid = el("div", { className: "card-grid" });
    for (const [id, it] of filtered) {
      grid.append(entryCard(id, it));
    }

    const ownedCount = filtered.filter(([id]) => owned(id) > 0).length;
    const gearHint = (tab === "gear" || tab === "gems")
      ? el("p", { className: "dim" }, "Showing only imported gear/gems (" + ownedCount + " of " + filtered.length + "). Use the Items tab to add more.")
      : null;

    const kids: (Node | string)[] = [
      el("div", { className: "fields" },
        ...TABS.map(t => tabBtn(t.key)), el("span", { className: "dim" }, "  |  "), search),
      el("p", { className: "dim" }, "Type the quantity you hold (0 or empty = none). Changed on blur."),
    ];
    if (gearHint) kids.push(gearHint);

    if (tab === "random") {
      const all = (Object.entries(randomRewards) as [string, RandomReward][])
        .sort((a, b) => {
          const ia = items[a[0]]?.name || ""; const ib = items[b[0]]?.name || "";
          return ia.localeCompare(ib);
        });
      const rfiltered = searchTerm
        ? all.filter(([id, rr]) => {
            const it = items[id];
            return (it?.name.toLowerCase() || "").includes(searchTerm) || id.includes(searchTerm);
          })
        : all;
      const rgrid = el("div", { className: "card-grid" });
      for (const [id, rr] of rfiltered) {
        rgrid.append(randomCard(id, rr));
      }
      kids.push(
        el("div", { className: "panel" },
          el("div", { className: "panel-head" },
            el("h3", {}, "Random Rewards"),
            el("span", { className: "count" }, rfiltered.length + " chests / boxes")),
          rgrid),
      );
    } else {
      kids.push(
        el("div", { className: "panel" },
          el("div", { className: "panel-head" },
            el("h3", {}, tab.charAt(0).toUpperCase() + tab.slice(1)),
            el("span", { className: "count" }, filtered.length + " item types")),
          grid),
      );
    }

    kids.push(
      el("p", { className: "dim" },
        ...(Object.keys(SURE) as (keyof typeof SURE)[]).flatMap(k => [mark(k), ` ${SURE[k]}. `])),
    );

    root.replaceChildren(...kids);

    if (pendingFocus) {
      const inp = root.querySelector(`input.qty[data-id="${pendingFocus}"]`) as HTMLInputElement | null;
      pendingFocus = null;
      if (inp) inp.focus();
    }
  }

  search.addEventListener("input", () => { searchTerm = search.value.toLowerCase(); draw(); });
  store.subscribe(draw);
  draw();
}
