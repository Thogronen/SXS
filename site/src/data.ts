// The versioned data bundle written by scripts/site_data.py.

export interface Bundle {
  page: {
    relics: Record<string, { n: string }>;
    classes: Record<string, { name: string }>[];
    islands: { name: string }[];
  };
  game: { subranks: string[]; player: { level: number; subrank: string; sheet: Record<string, number> } };
  rules: object;
}

async function get(path: string): Promise<any> {
  const res = await fetch(path, { cache: path.endsWith("manifest.json") ? "no-cache" : "default" });
  if (!res.ok) throw new Error(`${path}: ${res.status}`);
  return res.json();
}

export async function loadRelicData(): Promise<Bundle> {
  const manifest = await get("./data/manifest.json");
  return get(`./data/${manifest.relics}`);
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
