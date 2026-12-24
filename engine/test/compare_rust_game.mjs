// RustGame (Rust WASM) vs the JavaScript Game: relic lists, characters, with-relics stats, class-line fights. Everything identical.
//   node engine/test/compare_rust_game.mjs   (from C:\Github\SXS; build the wasm first, see sim_port\README.md)
import { readFileSync } from "node:fs";
import { Game } from "../build.js";
import { RustGame } from "../rust_game.js";
const read = (p) => JSON.parse(readFileSync(p, "utf8"));
const game = read("engine/data/game.json"), rules = read("engine/data/rules.json");
const wasm = readFileSync("sim_port/rust/target/wasm32-unknown-unknown/release/sxs_sim.wasm");
const player = { ...game.player, companions: { pet: { name: null }, party: [], partners: {}, partner_level: 44 } };
const J = new Game(game, rules, player), R = await RustGame.load(wasm, game, rules, player);
const lines = { Fashi: [10031, 10072, 10028, 10036], Shushi: [10072, 10036, 10075, 10034], Xianzhe: [10031, 10072, 10036, 10081], Zhanshi: [10052, 10014, 10009, 10011], Huwei: [10009, 10011, 10010, 10044], Doushi: [10009, 10011, 10055, 10016] };
const all = Object.values(J.loadouts).flat();
for (const [c, ids] of Object.entries(lines)) { J.loadouts[c] = ids.map(i => all.find(s => s.id === i)); R.loadouts[c] = ids.map(id => ({ id })); }
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
let ok = 0, n = 0;
const check = (name, a, b) => { n++; if (same(a, b)) ok++; else console.log("DIFFERENT", name); };
for (const lv of [1, 5, 10]) { const a = J.relics({ level: lv }), b = R.relics({ level: lv }); check("relics " + lv, a.map(r => [r.id, r.stats]), b.map(r => [r.id, r.stats])); }
const rel = J.relics({ level: 5 });
const bosses = [1070, 1092, 64044, 30105];
for (const cls of Object.keys(lines)) {
  const [s, eff] = J.character(cls), [s2, eff2] = R.character(cls);
  check("character " + cls, Object.entries(s).sort(), Object.entries(s2).sort());
  const worn = [rel[3], rel[9], rel[20], rel[30]];
  const w1 = J.withRelics(s, eff, worn), w2 = R.withRelics(s2, eff2, worn);
  check("with relics " + cls, Object.entries(w1).sort(), Object.entries(w2).sort());
  for (const b of bosses) check(`ttkTtd ${cls} ${b}`, J.ttkTtd(cls, w1, J.stage(b, { level: 44, team: false }), false), R.ttkTtd(cls, w2, R.stage(b, { level: 44, team: false }), false));
  for (const opp of ["Fashi", "Huwei"]) check(`pvp ${cls} vs ${opp}`, J.ttkTtd(cls, w1, { cls: opp, stats: J.character(opp)[0] }, true), R.ttkTtd(cls, w2, { cls: opp, stats: R.character(opp)[0] }, true));
}
console.log(`RustGame vs Game: ${ok}/${n} identical`);
process.exit(ok === n ? 0 : 1);
