// What a relic or set is worth: fights with and without it, on the engine. No page code.
// Values are the gain in score (x10,000) over wearing nothing, as scripts/tier_page.py computed them.
import { Game } from "../engine/build.js";
import { RustGame } from "../engine/rust_game.js";

/** Stars 0-6: [multiplier for main stats, multiplier for element damage and resistance] (table curve 4005). */
export const STARS = [[1, 1], [1.2, 1.1], [1.4, 1.2], [1.6, 1.3], [1.8, 1.4], [2, 1.5], [4, 2]];
const isElement = (p) => p.endsWith("DamageAdd") || p.endsWith("DamageReduce");

export class Valuer {
  /** sheet: stat-screen numbers that replace the recorded ones (Attack, Defence, MaxHp, Speed). */
  constructor(game, rules, page, sheet = {}, G = null, opts = {}) {
    const player = Valuer.player(game, sheet, opts.player);
    this.effScale = opts.effScale ?? 1;           // >1: the base stats that "Base x %" relics multiply grow with the character (sensitivity)
    this.stageLevel = opts.stageLevel ?? 44;       // null = each stage's own level (monsters grow with the region)
    this.page = page;
    this.G = G || new Game(game, rules, player);
    const all = Object.values(this.G.loadouts).flat();
    this.G.loadouts = Object.fromEntries(Object.entries(page.lines).map(
      ([line, ids]) => [line, ids.map(id => all.find(s => s.id === id))]));
    this.float = new Set(page.float);
    this.relicsAt = new Map();
    this.contexts = new Map();
  }

  static player(game, sheet, extra = {}) {
    return { ...game.player, ...extra, sheet: { ...game.player.sheet, ...sheet },
      companions: { pet: { name: null }, party: [], partners: {}, partner_level: 44 } };
  }

  /** The workers' way in: with `init.wasm` (bytes or URL of sxs_sim.wasm) the fights run in the Rust engine, else in build.js. */
  static async create({ game, rules, page, sheet, wasm, opts = {} }) {
    const G = wasm ? await RustGame.load(wasm, game, rules, Valuer.player(game, sheet, opts.player)) : null;
    return new Valuer(game, rules, page, sheet, G, opts);
  }

  relic(island, id) {
    let map = this.relicsAt.get(island);
    if (!map) {
      const level = this.page.islands[island].level;
      map = new Map([...this.G.relics({ level }), ...this.G.relics({ level, tasks: true })].map(r => [r.id, r]));
      this.relicsAt.set(island, map);
    }
    return map.get(+id);
  }

  /** The fights of one region, class and mode, and the score with nothing extra worn. */
  context(island, cls, mode) {
    const key = `${island}|${cls}|${mode}`;
    let c = this.contexts.get(key);
    if (c) return c;
    const pvp = mode === "PvP";
    const fights = pvp
      ? Object.keys(this.page.classes[island]).map(o => ({ cls: o, stats: this.G.character(o)[0] }))
      : this.page.islands[island].bosses.map(sid => this.G.stage(sid, { level: this.stageLevel, team: false }));
    const [stats, eff0] = this.G.character(cls);
    const eff = this.effScale === 1 ? eff0 : Object.fromEntries(Object.entries(eff0).map(([k, v]) => [k, /^Base(Attack|Defence|MaxHp|Speed)$/.test(k) ? v * this.effScale : v]));
    const base = this.times(cls, stats, fights, pvp);
    c = { island, cls, pvp, fights, stats, eff, base, zero: this.blend(cls, base) };
    this.contexts.set(key, c);
    return c;
  }

  times(cls, stats, fights, pvp) { return fights.map(f => this.G.ttkTtd(cls, stats, f, pvp)); }

  blend(cls, times) {
    let tot = 0;
    for (const [k, d] of times) tot += -Math.log(k) + this.G.m.survive_w[cls] * Math.log(d);
    return tot / times.length;
  }

  wear(c, relics) { return this.times(c.cls, this.G.withRelics(c.stats, c.eff, relics), c.fights, c.pvp); }

  value(c, times) { return Math.round(1e4 * (this.blend(c.cls, times) - c.zero)); }

  /** Gain of one relic at the region's top relic level and `star` stars. */
  relicGain(c, id, star) {
    const r = this.relic(c.island, id);
    const [g, ge] = this.page.islands[c.island].scale;
    const [main, elem] = STARS[star];
    const stats = {};
    for (const [p, v] of Object.entries(r.stats)) {
      const scaled = this.float.has(p) ? v : v * (isElement(p) ? ge : g);
      stats[p] = scaled * (isElement(p) ? elem : main);
    }
    return this.value(c, this.wear(c, [{ ...r, stats }]));
  }

  /** A set: [[percent faster kills, percent longer survival] per step, value with all steps]. */
  setGain(c, set) {
    const acc = {}, steps = [];
    let value = 0;
    for (const step of set.steps) {
      for (const [p, v] of Object.entries(step)) acc[p] = (acc[p] ?? 0) + v;
      // withRelics applies the slot share, and a set bonus is not slotted: give it back first
      const fake = { stats: Object.fromEntries(Object.entries(acc).map(([p, v]) => [p, v / this.G.m.slot_bonus])) };
      const f = this.wear(c, [fake]), n = f.length;
      let faster = 0, longer = 0;
      for (let i = 0; i < n; i++) {
        faster += Math.log(c.base[i][0] / f[i][0]);
        longer += Math.log(f[i][1] / c.base[i][1]);
      }
      const pct = (x) => Math.round(1000 * (Math.exp(x / n) - 1)) / 10;
      steps.push([pct(faster), pct(longer)]);
      value = this.value(c, f);
    }
    return [steps, value];
  }
}
