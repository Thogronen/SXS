// The player profile: one set of a player's numbers, read by every page. No page code.
// Keys are game ids and engine stat keys, never display text.

export const FORMAT = "sxs-profile";
export const VERSION = 1;

/** The stat-screen numbers the engine reads today; any other engine stat key may be stored too. */
export const MAIN_STATS = [["Attack", "ATK"], ["Defence", "DEF"], ["MaxHp", "HP"], ["Speed", "SPD"]] as const;

/** Game modes the hub compares in (sim_port scenarios_config.json ids). */
export const MODES = ["Packs", "Bosses", "Events_DPS", "PvP_Arena"] as const;
export type Mode = (typeof MODES)[number];
export const ISLAND_COUNT = 8;

/** The setup every page shares, so switching tabs keeps it. All fields optional: a page fills in its own default. */
export interface Context {
  /** 1 to 8 (Verdantglade to Aeperis). */
  island?: number;
  /** Class line by its in-game name (e.g. "Sorcerer"); pages that do not know it show their own default. */
  cls?: string;
  mode?: Mode;
  /** Show only what the profile marks as owned. */
  ownedOnly?: boolean;
}

export interface Gear { item: number; level?: number }
export interface Skill { rank?: number; level?: number }

export interface Profile {
  format: typeof FORMAT;
  version: typeof VERSION;
  name?: string;
  /** cls: class line id as the engine names it (e.g. "Fashi"); rank: subrank name (e.g. "Bronze1"). */
  character: { level?: number; rank?: string; cls?: string };
  /** Stat screen, by engine stat key. A missing stat means "not entered". */
  stats: Record<string, number>;
  /** Owned relics: relic id -> stars (0 to 6). */
  relics: Record<string, number>;
  /** Worn gear. The slot model is not settled yet, so this is a plain list. */
  gear: Gear[];
  /** Item id -> count held. */
  inventory: Record<string, number>;
  /** Skill id -> owned skill (rank + level). */
  skills: Record<string, Skill>;
  /** Charm id -> owned charm (level). */
  charms: Record<string, { level?: number }>;
  /** Partner name (as in the engine's partner ids) -> affinity level. */
  companions: Record<string, number>;
  /** Pet name -> pet. */
  pets: Record<string, { level?: number }>;
  progress: { region?: number };
  /** Shared Island / Class / Mode choice (see Context). */
  context: Context;
}

export const emptyProfile = (): Profile => ({
  format: FORMAT, version: VERSION, character: {}, stats: {}, relics: {}, gear: [], inventory: {}, skills: {},
  charms: {}, companions: {}, pets: {}, progress: {}, context: {},
});

type Obj = Record<string, unknown>;

function fail(where: string, want: string): never {
  throw new Error(`Not a valid profile: ${where} should be ${want}.`);
}

function object(v: unknown, where: string): Obj {
  if (v === undefined) return {};
  if (typeof v !== "object" || v === null || Array.isArray(v)) fail(where, "a group of values");
  return v as Obj;
}

function num(v: unknown, where: string, min = -Infinity, max = Infinity, whole = false): number {
  if (typeof v !== "number" || !Number.isFinite(v) || v < min || v > max || (whole && !Number.isInteger(v)))
    fail(where, whole ? `a whole number from ${min} to ${max}` : "a number");
  return v;
}

const text = (v: unknown, where: string): string => typeof v === "string" ? v.slice(0, 80) : fail(where, "text");

function map<T>(v: unknown, where: string, read: (x: unknown, where: string) => T, key = /^(?!__proto__$).{1,40}$/): Record<string, T> {
  return Object.fromEntries(Object.entries(object(v, where)).map(([k, x]) => {
    if (!key.test(k)) fail(`${where} "${k}"`, "a known kind of id");
    return [k, read(x, `${where} ${k}`)];
  }));
}

/** Only the fields that are present, checked. */
function fields<T>(v: unknown, where: string, readers: { [K in keyof T]-?: (x: unknown, where: string) => T[K] }): T {
  const o = object(v, where), out: Obj = {};
  for (const [k, read] of Object.entries(readers) as [string, (x: unknown, w: string) => unknown][])
    if (o[k] !== undefined) out[k] = read(o[k], `${where} ${k}`);
  return out as T;
}

const whole = (min: number, max = 1e12) => (v: unknown, where: string) => num(v, where, min, max, true);
const ID = /^\d{1,12}$/;

/** Check a parsed profile and return a clean copy (unknown fields are dropped). Throws with a plain message. */
export function readProfile(data: unknown): Profile {
  const o = object(data, "the file");
  if (o.format !== FORMAT) fail("the file", "an exported SXS profile");
  if (typeof o.version !== "number" || o.version > VERSION) fail("version", `${VERSION} or older (reload the site, or update it)`);
  if (o.gear !== undefined && !Array.isArray(o.gear)) fail("gear", "a list");
  return {
    format: FORMAT,
    version: VERSION,
    ...fields<{ name?: string }>(o, "profile", { name: text }),
    character: fields<Profile["character"]>(o.character, "character", { level: whole(1, 999), rank: text, cls: text }),
    stats: map(o.stats, "stats", (v, w) => num(v, w), /^[A-Za-z]{1,40}$/),
    relics: map(o.relics, "relics", whole(0, 6), ID),
    gear: ((o.gear ?? []) as unknown[]).map((g, i) => {
      const piece = fields<Gear>(g, `gear ${i + 1}`, { item: whole(1), level: whole(0) });
      return piece.item === undefined ? fail(`gear ${i + 1}`, "an item") : piece;
    }),
    inventory: map(o.inventory, "inventory", whole(0), ID),
    skills: map(o.skills, "skills", (v, w) => fields<Skill>(v, w, { rank: whole(0), level: whole(0) }), ID),
    charms: map(o.charms, "charms", (v, w) => fields<{ level?: number }>(v, w, { level: whole(0) }), ID),
    companions: map(o.companions, "companions", whole(0)),
    pets: map(o.pets, "pets", (v, w) => fields<{ level?: number }>(v, w, { level: whole(0) })),
    progress: fields<Profile["progress"]>(o.progress, "progress", { region: whole(0, 99) }),
    context: fields<Context>(o.context, "context", {
      island: whole(1, ISLAND_COUNT), cls: text,
      mode: (v, w) => MODES.includes(v as Mode) ? v as Mode : fail(w, MODES.join(", ")),
      ownedOnly: (v, w) => typeof v === "boolean" ? v : fail(w, "true or false"),
    }),
  };
}

export function parseProfile(json: string): Profile {
  let data: unknown;
  try { data = JSON.parse(json); } catch { throw new Error("Not a valid profile: the file is not JSON."); }
  return readProfile(data);
}

export const formatProfile = (p: Profile): string => JSON.stringify(p, null, 2);
