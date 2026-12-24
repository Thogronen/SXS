// The relic page's `Game` (engine/build.js API) backed by the Rust engine in WASM (sim_port/rust, src/api.rs).
// Same numbers as build.js bit for bit (checked by engine/test/compare_rust_game.mjs); the fights run in Rust.
// Only the methods web/compute.js uses are provided: relics, character, stage, ttkTtd, withRelics, loadouts, m.
//   const G = await RustGame.load(wasmBytesOrUrl, gameJson, rulesJson, player);   // then use like new Game(...)
export class RustGame {
  static async load(wasm, game, rules, player = game.player) {
    let bytes = wasm;
    if (typeof wasm === "string" || wasm instanceof URL) bytes = await (await fetch(wasm)).arrayBuffer();
    const { instance } = await WebAssembly.instantiate(bytes, {});
    const g = new RustGame(instance.exports, game, rules);
    if (player !== game.player) g.call({ op: "player", player });
    return g;
  }

  constructor(x, game, rules) {
    this.x = x; this.enc = new TextEncoder(); this.dec = new TextDecoder();
    this.d = game; this.m = game.model;
    const [gp, gl] = this.put(JSON.stringify(game)), [rp, rl] = this.put(JSON.stringify(rules));
    x.sxsb_init(gp, gl, rp, rl);
    x.sxs_free(gp, gl); x.sxs_free(rp, rl);
    // class loadouts as build.js: objects with ids; the page may replace them with its class lines
    this.loadouts = Object.fromEntries(Object.entries(this.m.loadout).map(([c, l]) => [c, l.map(s => ({ id: s.id }))]));
  }

  put(s) {
    const b = this.enc.encode(s), p = this.x.sxs_alloc(b.length);
    new Uint8Array(this.x.memory.buffer, p, b.length).set(b);
    return [p, b.length];
  }

  call(req) {
    const [p, n] = this.put(JSON.stringify(req));
    const len = this.x.sxsb_call(p, n);
    const out = JSON.parse(this.dec.decode(new Uint8Array(this.x.memory.buffer, this.x.sxsb_result_ptr(), len)));
    this.x.sxs_free(p, n);
    if (out && out.error) throw new Error(out.error);
    return out;
  }

  relics({ level, tasks = false } = {}) { return this.call({ op: "relics", level, tasks }); }
  character(cls) { return this.call({ op: "character", cls }); }
  stage(sid, { level = null, team = true } = {}) { return { boss: +sid, level, team }; }
  withRelics(stats, eff, relics) { return this.call({ op: "with_relics", stats, eff, relics: relics.map(r => ({ stats: r.stats })) }); }
  ttkTtd(cls, stats, spec, pvp, skills) {
    const ids = (skills ?? this.loadouts[cls]).map(s => s.id);
    return this.call({ op: "ttkttd", cls, stats, pvp: !!pvp, skills: ids, fight: pvp ? { cls: spec.cls, stats: spec.stats, skills: this.loadouts[spec.cls].map(s => s.id) } : spec });
  }
}
