// The site shell: loads the data and the profile, and shows the page the address names.
// Addresses are #/page or #/page/sub-view. The shared Island / Class / Mode setup lives in the profile
// (ProfileStore.context), so every page reads the same choice and switching tabs never resets it.
import "./kit/tokens.css";
import "../../web/style.css";
import "./kit/components.css";
import "./shell.css";
import "./kit/artboard.css";
import "./kit/home.css";
import { loadPetsData, loadProfileData, loadRelicData } from "./data.ts";
import { subViewTabs } from "./kit/index.ts";
import { accountPage } from "./pages/account.ts";
import { buildPage } from "./pages/build.ts";
import { homePage } from "./pages/home.ts";
import { inventoryPage } from "./pages/inventory.ts";
import { petsPage } from "./pages/pets.ts";
import { plannerPage } from "./pages/planner.ts";
import { calendarView, guildView, packsView, strategyView } from "./pages/hubViews.ts";
import { relicPage } from "./pages/relics.ts";
import { skillsPage } from "./pages/skills.ts";
import { ProfileStore } from "./profile/store.ts";

const PAGES = ["home", "relics", "pets", "skills", "planner", "account"] as const;
type Page = (typeof PAGES)[number];

/** Pages made of sub-views: the first one is shown when the address names none. */
const SUBVIEWS: Partial<Record<Page, readonly { value: string; label: string }[]>> = {
  skills: [{ value: "owned", label: "My skills" }, { value: "techniques", label: "Technique sets" }],
  planner: [
    { value: "overview", label: "Overview" },
    { value: "strategy", label: "Strategy & Graph" },
    { value: "packs", label: "Paid Packs" },
    { value: "calendar", label: "Calendar & Map Drops" },
    { value: "guild", label: "Guild & Spend Order" },
  ],
  account: [{ value: "profile", label: "Profile" }, { value: "inventory", label: "Inventory" }],
};

/** Old addresses, still followed: they now open a sub-view of a merged page. */
const MOVED: Record<string, string> = { build: "skills/techniques", inventory: "account/inventory" };

const byId = (id: string) => document.getElementById(id)!;

let storage: Storage | null = null;
try { storage = localStorage; } catch { /* blocked: the store says so */ }
const profile = new ProfileStore(storage);

/** Reads the address: the page, its sub-view (checked), and whether it was an old address to rewrite. */
function route(): { page: Page; sub: string | null; moved: string | null } {
  let path = location.hash.replace(/^#\/?/, "");
  const [head] = path.split("/");
  const moved = MOVED[head] ? MOVED[head] + path.slice(head.length) : null;
  if (moved) path = moved;
  const [name, sub] = path.split("/");
  const page = PAGES.find(p => p === name) ?? "home";
  const subs = SUBVIEWS[page];
  return { page, sub: subs ? (subs.find(s => s.value === sub) ?? subs[0]).value : null, moved };
}

/** The sub-view tab bar and one holder per sub-view, inside a page's <main>. */
function subHosts(page: Page): Record<string, HTMLElement> {
  const main = byId("page-" + page), hosts: Record<string, HTMLElement> = {};
  const bar = document.createElement("div");
  bar.className = "subview-bar";
  main.replaceChildren(bar);
  for (const s of SUBVIEWS[page]!) {
    hosts[s.value] = document.createElement("div");
    hosts[s.value].dataset.subview = s.value;
    main.append(hosts[s.value]);
  }
  return hosts;
}

async function start() {
  const [data, profileData, petsData] = await Promise.all([
    loadRelicData(),
    loadProfileData(),
    loadPetsData().catch(() => null),
  ]);
  const hosts = { skills: subHosts("skills"), planner: subHosts("planner"), account: subHosts("account") };
  accountPage(hosts.account.profile, data, profileData, profile);
  // each page is made once, the first time it is shown; it redraws itself when the profile changes
  const made = new Set<string>();
  const makeOnce = (key: string, make: () => void) => { if (!made.has(key)) { made.add(key); make(); } };
  let build: { show(): void } | null = null;
  let home: { show(): void } | null = null;
  let pets: { show(): void } | null = null;
  let planner: { show(): void } | null = null;
  let stratV: { show(): void } | null = null;
  let packsV: { show(): void } | null = null;
  let calV: { show(): void } | null = null;
  let guildV: { show(): void } | null = null;
  /** The sub-view last shown on each page, so a bare #/skills returns to it. */
  const lastSub: Record<string, string> = {};

  // The relic page is made the first time it is shown, and re-reads the profile when shown after a change.
  let relics: ReturnType<typeof relicPage> | null = null, stale = false, current: Page = "relics";
  const read = () => JSON.stringify([profile.get().relics, profile.get().stats, profile.context().island]);
  let seen = read();
  profile.subscribe(() => {
    const now = read();
    if (now !== seen && current !== "relics") stale = true;
    seen = now;
  });
  addEventListener("storage", e => {
    if (e.key !== ProfileStore.key) return;
    profile.reread();
    stale = true;
    if (current === "relics" || current === "pets") show();
  });

  function show() {
    const r = route();
    const bare = !location.hash.replace(/^#\/?/, "").includes("/");
    let sub = r.sub;
    if (sub && bare && !r.moved && lastSub[r.page]) sub = lastSub[r.page];
    if (r.moved) history.replaceState(null, "", "#/" + r.moved);
    current = r.page;
    for (const p of PAGES) byId("page-" + p).hidden = p !== current;
    for (const a of document.querySelectorAll<HTMLAnchorElement>("nav a"))
      a.hash.replace(/^#\//, "").split("/")[0] === current ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current");
    relics?.hide();

    if (sub) {
      lastSub[current] = sub;
      const page = current as keyof typeof hosts;
      byId("page-" + page).querySelector(".subview-bar")!.replaceChildren(
        subViewTabs(SUBVIEWS[page]!, sub, v => { location.hash = `#/${page}/${v}`; }));
      for (const [k, h] of Object.entries(hosts[page])) h.hidden = k !== sub;
    }

    if (current === "home") {
      home ??= homePage(byId("page-home"), profile);
      home.show();
      return;
    }
    if (current === "pets") {
      if (petsData) { pets ??= petsPage(byId("page-pets"), petsData, profile); pets.show(); }
      else byId("page-pets").textContent = "Pet data bundle missing (run scripts/site_pet_data.py).";
      return;
    }
    if (current === "planner") {
      if (sub === "strategy") { stratV ??= strategyView(hosts.planner.strategy); stratV.show(); return; }
      if (sub === "packs") { packsV ??= packsView(hosts.planner.packs); packsV.show(); return; }
      if (sub === "calendar") { calV ??= calendarView(hosts.planner.calendar); calV.show(); return; }
      if (sub === "guild") { guildV ??= guildView(hosts.planner.guild); guildV.show(); return; }
      planner ??= plannerPage(hosts.planner.overview, profile);
      planner.show();
      return;
    }
    if (current === "skills" && sub === "techniques") { build ??= buildPage(hosts.skills.techniques, data, profile); build.show(); }
    if (current === "skills" && sub === "owned") makeOnce("skills", () => skillsPage(hosts.skills.owned, data, profileData, profile));
    if (current === "account" && sub === "inventory") makeOnce("inventory", () => inventoryPage(hosts.account.inventory, data, profileData, profile));
    if (current !== "relics") return;
    if (!relics) relics = relicPage(data, profile);
    else if (stale) relics.reload();
    stale = false;
  }
  addEventListener("hashchange", () => { show(); scrollTo(0, 0); });
  byId("loading").remove();
  show();
}

start().catch(e => { byId("loading").textContent = `The site could not load its data: ${(e as Error).message}`; });
