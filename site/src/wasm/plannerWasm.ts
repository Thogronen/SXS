/** Thin browser wrapper for the zero-dependency Rust Beam Search exports in /wasm/sxs_sim.wasm. */

export interface PlanOptResult {
  day: number;
  level: number;
  cap: number;
  rank_idx: number;
  power: number;
  boss_gate?: number;
  gate_clear?: boolean;
  gear_up: number;
  slot_lv: number;
  stell_pulled: number;
  relics: number;
  pet_lv: number;
  comp_aff: number;
  goddess: number;
  monthly_pass?: boolean;
  actions: Record<string, number>;
}

export interface CartOptMove {
  day: number;
  cart: string;
  level: number;
}

export interface CartOptResult {
  start: number[];
  end: number[];
  wood_left: number;
  stone_left: number;
  rolla_left: number;
  moves: CartOptMove[];
}

interface SxsWasmExports {
  memory: WebAssembly.Memory;
  sxs_alloc(n: number): number;
  sxs_free(ptr: number, n: number): void;
  sxs_plan_opt(days: number, beamWidth: number): number;
  sxs_plan_opt_ex(days: number, beamWidth: number, monthlyPass: number): number;
  sxs_cart_opt(lvsPtr: number, wood: number, stone: number, rolla: number, days: number, beamWidth: number): number;
  sxs_guide(ptr: number, len: number): number;
  sxs_plan_result_ptr(): number;
}

let cachedExports: Promise<SxsWasmExports> | null = null;

async function getExports(): Promise<SxsWasmExports> {
  if (!cachedExports) {
    cachedExports = (async () => {
      const resp = await fetch("/wasm/sxs_sim.wasm");
      if (!resp.ok) throw new Error(`Failed to load /wasm/sxs_sim.wasm (${resp.status})`);
      const bytes = await resp.arrayBuffer();
      const { instance } = await WebAssembly.instantiate(bytes, {});
      return instance.exports as unknown as SxsWasmExports;
    })();
  }
  return cachedExports;
}

function readUtf8(exp: SxsWasmExports, len: number): string {
  const ptr = exp.sxs_plan_result_ptr();
  const slice = new Uint8Array(exp.memory.buffer, ptr, len);
  return new TextDecoder("utf-8").decode(slice);
}

/** Run rule-free Progression Beam Search directly in WASM (~25-90 ms). */
export async function runPlanOpt(days = 60, beamWidth = 64, monthlyPass = false): Promise<PlanOptResult> {
  const exp = await getExports();
  const len = exp.sxs_plan_opt_ex ? exp.sxs_plan_opt_ex(days, beamWidth, monthlyPass ? 1 : 0) : exp.sxs_plan_opt(days, beamWidth);
  return JSON.parse(readUtf8(exp, len)) as PlanOptResult;
}

/**
 * Run exact table-driven Home Cart Beam Search directly in WASM (~30 ms).
 * `lvs`: 7-element tuple [Wood, Stone, Rolla, Raw Ore, Chrono Sand, Enlightenment, Basic Treats].
 */
export async function runCartOpt(
  lvs: [number, number, number, number, number, number, number],
  wood: number,
  stone: number,
  rolla: number,
  days = 14,
  beamWidth = 64,
): Promise<CartOptResult> {
  const exp = await getExports();
  const ptr = exp.sxs_alloc(7 * 4);
  try {
    const view = new Int32Array(exp.memory.buffer, ptr, 7);
    for (let i = 0; i < 7; i++) view[i] = Math.max(1, Math.floor(lvs[i] ?? 1));
    const len = exp.sxs_cart_opt(ptr, wood, stone, rolla, days, beamWidth);
    return JSON.parse(readUtf8(exp, len)) as CartOptResult;
  } finally {
    exp.sxs_free(ptr, 7 * 4);
  }
}

export interface GuideInput {
  day: number;
  days: number;
  rank?: string;
  level?: number;
  gear?: number;
  slot?: number;
  carts?: number[];
  inventory: Record<string, number>;
}

export interface GuideState {
  day: number;
  rank: string;
  level: number;
  cap: number;
  gear: number;
  slot: number;
  carts: number[];
  power: number;
  cleared: number;
  next: { rank: string; level: number; first_day: number; items: { id: number; name: string; need: number; have: number }[] } | null;
}

export type GuideDay = GuideState & { events: string[]; buys: string[] };

/** Plan the coming days from the player's own account (Rust planner/guide.rs). */
export async function runGuide(input: GuideInput): Promise<{ model: GuideState; start: GuideState; days: GuideDay[] }> {
  const exp = await getExports();
  const bytes = new TextEncoder().encode(JSON.stringify(input));
  const ptr = exp.sxs_alloc(bytes.length);
  try {
    new Uint8Array(exp.memory.buffer, ptr, bytes.length).set(bytes);
    return JSON.parse(readUtf8(exp, exp.sxs_guide(ptr, bytes.length)));
  } finally {
    exp.sxs_free(ptr, bytes.length);
  }
}
