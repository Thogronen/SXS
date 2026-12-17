// The site shell: loads the data and the profile, and shows the page the address names.
import "../../web/style.css";
import "./shell.css";
import { loadRelicData } from "./data.ts";
import { accountPage } from "./pages/account.ts";
import { buildPage } from "./pages/build.ts";
import { relicPage } from "./pages/relics.ts";
import { ProfileStore } from "./profile/store.ts";

const PAGES = ["relics", "build", "account"] as const;
type Page = (typeof PAGES)[number];

const byId = (id: string) => document.getElementById(id)!;

let storage: Storage | null = null;
try { storage = localStorage; } catch { /* blocked: the store says so */ }
const profile = new ProfileStore(storage);

async function start() {
  const data = await loadRelicData();
  accountPage(byId("page-account"), data, profile);
  let build: { show(): void } | null = null;

  // The relic page is made the first time it is shown, and re-reads the profile when shown after a change.
  let relics: ReturnType<typeof relicPage> | null = null, stale = false, current: Page = "relics";
  const read = () => JSON.stringify([profile.get().relics, profile.get().stats]);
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
    if (current === "relics") show();
  });

  function show() {
    const name = location.hash.replace(/^#\//, "");
    current = PAGES.find(p => p === name) ?? "relics";
    for (const p of PAGES) byId("page-" + p).hidden = p !== current;
    for (const a of document.querySelectorAll<HTMLAnchorElement>("nav a"))
      a.hash === "#/" + current ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current");
    relics?.hide();
    if (current === "build") { build ??= buildPage(byId("page-build"), data, profile); build.show(); }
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
