// The versioned data bundle written by scripts/site_data.py.

export interface Bundle {
  page: {
    relics: Record<string, { n: string }>;
    classes: Record<string, { name: string }>[];
    islands: { name: string }[];
  };
  game: { subranks: string[]; player: { level: number; subrank: string; sheet: Record<string, number> } };
  rules: object;
  wasm?: string;     // absolute URL of the Rust fight engine; without it the workers use engine/build.js
  relic_values?: any;   // build-time relic values (scripts/relic_values.py); absent = the page calculates them (?model=old forces that)
}

async function get(path: string): Promise<any> {
  const res = await fetch(path, { cache: path.endsWith("manifest.json") ? "no-cache" : "default" });
  if (!res.ok) throw new Error(`${path}: ${res.status}`);
  return res.json();
}

export async function loadRelicData(): Promise<Bundle> {
  const manifest = await get("./data/manifest.json");
  const bundle = await get(`./data/${manifest.relics}`);
  if (manifest.wasm) bundle.wasm = new URL(`./data/${manifest.wasm}`, document.baseURI).href;
  if (manifest.relic_values && !/[?&]model=old\b/.test(location.search + location.hash)) bundle.relic_values = await get(`./data/${manifest.relic_values}`);
  return bundle;
}

export interface SearchBundle {
  pool: { id: number; name: string; owned?: boolean }[];
  charms: { id: number; name: string; modelled: boolean; kind: string; why: string | null }[];
  charms_now: number[];
  charm_min_gain: number;
  current: number[];
  rank_defaults: Record<string, number>;
  defaults: { level: number; tech_level: number; charm_level: number };
  regions: {
    region: number; name: string; level: number; subrank: string; rcmd: number; limit_level: number | null;
    encounters: { kind: string; stages: number[]; count: number; rounds: number; mons: number[]; label: string }[];
  }[];
}

/** The Technique-set search data (engine/data/search.json) and the rules the fight core needs. */
export async function loadSearchData(rules: object): Promise<{ bundle: SearchBundle; rules: object }> {
  const manifest = await get("./data/manifest.json");
  if (!manifest.search) throw new Error("this build has no search data (run scripts/search_export.py, then scripts/site_data.py)");
  return { bundle: await get(`./data/${manifest.search}`), rules };
}

/** Glyph templates and icon descriptors for the screenshot reader (engine/data/import.json). */
export async function loadImportData(): Promise<object> {
  const manifest = await get("./data/manifest.json");
  if (!manifest.import) throw new Error("this build has no importer data (run scripts/import_screens.py --export, then scripts/site_data.py)");
  return get(`./data/${manifest.import}`);
}

/** Item / skill / companion / pet lookups for the profile page. */
export async function loadProfileData(): Promise<object> {
  const manifest = await get("./data/manifest.json");
  if (!manifest.profile) throw new Error("this build has no profile data (run scripts/site_profile_data.py, then scripts/site_data.py)");
  return get(`./data/${manifest.profile}`);
}

export interface PetInfo {
  name: string;
  quality: string;
  role: string;
  atk50: number;
  hp50: number;
  skill: string;
  text: string;
  plot: string;
  shards: number;
  icon: string;
  gate: string;
  where: string;
  condition: string;
  when: string;
  week1: boolean;
}

export interface PetScenarioRow {
  cls: string;
  scen: string;
  rank: number;
  tier: string;
  pet: string;
  score: number;
  fast: number;
  long: number;
}

export interface PetsBundle {
  day1: string;
  regions: { name: string; ranks: string[]; caps: number[]; day: number; date: string }[];
  pets: PetInfo[];
  scenarios: PetScenarioRow[];
  fallback: { cls: string; pet: string; fast: number; long: number; score: number }[];
  econ: {
    chest: Record<string, string>;
    sources: [string, string, string][];
  };
}

/** Pet (Fantomon) tier list, 4-slot lineup, and unlock schedule bundle. */
export async function loadPetsData(): Promise<PetsBundle> {
  const manifest = await get("./data/manifest.json");
  if (!manifest.pets) throw new Error("this build has no pet data (run scripts/site_pet_data.py)");
  return get(`./data/${manifest.pets}`);
}
