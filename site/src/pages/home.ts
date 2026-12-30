/** #/home: Responsive Home Landing Artboard ported from scripts/hub_design/p_home.py.
 *  Uses real game home-appearance WebP scenes, live ProfileStore status, and Day/Night sky toggle.
 *  Zero fixed 1440x900 canvas coordinates, zero capture/private code. */
import type { ProfileStore } from "../profile/store.ts";

const THEME_KEY = "sxs_home_sky_theme";

interface StationCard {
  href: string;
  page: string;
  cap: string;
  img: string;
  line: string;
  featured?: boolean;
}

const STATIONS: StationCard[] = [
  { href: "#/skills/techniques", page: "Classes", cap: "Castle", img: "/art/home/castle.webp", line: "Technique sets & class synergy" },
  { href: "#/planner/strategy", page: "Gear & Strategy", cap: "Workbench", img: "/art/home/workbench.webp", line: "Day-1 → 618 curve & price ledger", featured: true },
  { href: "#/skills/owned", page: "Skills", cap: "Study desk", img: "/art/home/desk.webp", line: "Owned skills, ranks & prayers" },
  { href: "#/relics", page: "Relics", cap: "Telephone desk", img: "/art/home/telephone.webp", line: "Relic tier board & sets" },
  { href: "#/pets", page: "Pets", cap: "Arborisfatum", img: "/art/home/tree.webp", line: "Fantomon lineup & scaling" },
  { href: "#/planner/calendar", page: "Map & Calendar", cap: "Alchemy Pot", img: "/art/home/alchemy.webp", line: "Events, checklist & relic drops" },
  { href: "#/planner/packs", page: "Wishes & Packs", cap: "Telescope", img: "/art/home/telescope.webp", line: "Paid pack values & top-up tiers" },
  { href: "#/account/profile", page: "Profile", cap: "Bed", img: "/art/home/bed.webp", line: "Your setup, inventory & export" },
];

const QUICK_LINKS = [
  { href: "#/planner/strategy", title: "Strategy & Graph", sub: "Curves, toggles & trade-tax prices" },
  { href: "#/planner/packs", title: "Paid Packs Ledger", sub: "USD value/D ranked · once vs recurring" },
  { href: "#/planner/calendar", title: "Event Calendar & Drops", sub: "396 events · 9-island fruit drops" },
  { href: "#/planner/guild", title: "Guild & Spend Order", sub: "Building priority & currency order" },
];

function readSky(): "day" | "night" {
  try {
    return localStorage.getItem(THEME_KEY) === "day" ? "day" : "night";
  } catch {
    return "night";
  }
}

export function homePage(host: HTMLElement, profile: ProfileStore): { show(): void } {
  let sky: "day" | "night" = readSky();

  function render() {
    const p = profile.get();
    const ctx = profile.context();
    const ISLANDS = ["Verdantglade", "Cinder Ridge", "Aqualis", "Loong Haven", "Sunken Lands", "Emberveil", "Verdure", "Aeperis"];
    const island = ctx.island ? (ISLANDS[ctx.island - 1] ?? `Island ${ctx.island}`) : "Verdantglade";
    const cls = ctx.cls ?? p.character?.cls ?? "Sorcerer";
    const lv = p.character?.level ?? 1;
    const relicCount = Object.keys(p.relics ?? {}).length;
    const skillCount = Object.keys(p.skills ?? {}).length;
    const petCount = Object.keys(p.pets ?? {}).length;

    const wrap = document.createElement("div");
    wrap.className = `hm-wrap ${sky === "day" ? "hm-day" : "hm-night"}`;

    // Sky backdrop (real sun/moon + mountain horizon)
    const skyEl = document.createElement("div");
    skyEl.className = "hm-sky";
    skyEl.setAttribute("aria-hidden", "true");
    const orbHtml = sky === "day"
      ? `<img class="glow" src="/art/home/sun_glow.webp" alt=""><img class="core" src="/art/home/sun.webp" alt="">`
      : `<img class="glow" src="/art/home/moon_glow.webp" alt=""><img class="core" src="/art/home/moon.webp" alt="">`;
    skyEl.innerHTML = `<div class="grad"></div><img class="mtn" src="/art/home/mtn.webp" alt=""><div class="orb">${orbHtml}</div>`;

    const main = document.createElement("div");
    main.className = "hm-main";

    // Top bar with Day/Night switcher
    const top = document.createElement("div");
    top.className = "hm-topbar";
    const h1 = document.createElement("h1");
    h1.className = "hm-title";
    h1.textContent = "Sword × Staff — Home Hub";
    const tbtn = document.createElement("button");
    tbtn.type = "button";
    tbtn.className = "hm-theme-btn";
    tbtn.textContent = sky === "day" ? "Night sky" : "Day sky";
    tbtn.onclick = () => {
      sky = sky === "day" ? "night" : "day";
      try { localStorage.setItem(THEME_KEY, sky); } catch { /* ignore */ }
      render();
    };
    top.append(h1, tbtn);

    // Hero row: painted house scene + Today at home panel
    const hero = document.createElement("div");
    hero.className = "hm-hero";

    const house = document.createElement("div");
    house.className = "hm-house";
    house.innerHTML = `
      <img src="/art/home/house.webp" alt="Your home">
      <div class="hm-tag">
        <span class="hm-badge" aria-hidden="true">${cls.slice(0, 1).toUpperCase()}</span>
        <span>
          <small>Your home · ${island}</small>
          ${cls} · Level ${lv}
        </span>
      </div>`;

    const today = document.createElement("div");
    today.className = "hm-today";
    const thead = document.createElement("div");
    thead.className = "hm-today-head";
    thead.innerHTML = `<h2>Today at home</h2><span>from your browser profile</span>`;
    today.append(thead);

    const todos = [
      {
        href: "#/planner/strategy",
        dot: "CP",
        title: "Check optimal spend & price ledger",
        sub: "Workbench · Day-1 → 618 curve & trade-tax thresholds",
        go: "Strategy",
      },
      {
        href: "#/relics",
        dot: "R",
        title: relicCount > 0 ? `${relicCount} relics saved in profile` : "Set up your relic inventory",
        sub: "Telephone desk · simulate your own island tier board",
        go: "Relics",
      },
      {
        href: "#/skills/owned",
        dot: "S",
        title: skillCount > 0 ? `${skillCount} skills tracked` : "Track owned skills & prayers",
        sub: "Study desk · compare technique sets in browser",
        go: "Skills",
      },
      {
        href: "#/pets",
        dot: "P",
        title: petCount > 0 ? `${petCount} Fantomons configured` : "Pick your Fantomon lineup",
        sub: "Arborisfatum · stats & pool-cap math",
        go: "Pets",
      },
    ];

    for (const item of todos) {
      const a = document.createElement("a");
      a.className = "hm-td";
      a.href = item.href;
      a.innerHTML = `
        <span class="hm-td-dot" aria-hidden="true">${item.dot}</span>
        <span class="hm-td-tx"><b>${item.title}</b><small>${item.sub}</small></span>
        <span class="hm-td-go">${item.go} →</span>`;
      today.append(a);
    }

    hero.append(house, today);

    // 8 Home Station cards
    const grid = document.createElement("div");
    grid.className = "hm-st-grid";
    for (const s of STATIONS) {
      const a = document.createElement("a");
      a.className = `hm-st${s.featured ? " on" : ""}`;
      a.href = s.href;
      a.innerHTML = `
        <div class="pic"><img src="${s.img}" alt="${s.cap}" loading="lazy"><span class="cap">${s.cap}</span></div>
        <div class="lbl"><div><b>${s.page}</b><span>${s.line}</span></div><span class="go" aria-hidden="true">→</span></div>`;
      grid.append(a);
    }

    // Bottom quick strip for planner sub-views
    const strip = document.createElement("div");
    strip.className = "hm-quick-strip";
    for (const q of QUICK_LINKS) {
      const a = document.createElement("a");
      a.className = "hm-q";
      a.href = q.href;
      a.innerHTML = `<b>${q.title}</b><small>${q.sub}</small>`;
      strip.append(a);
    }

    main.append(top, hero, grid, strip);
    wrap.append(skyEl, main);
    host.replaceChildren(wrap);
  }

  profile.subscribe(() => {
    if (!host.hidden) render();
  });

  return {
    show() { render(); },
  };
}
