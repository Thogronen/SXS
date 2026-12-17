// Checks engine/build.js (unit building and scoring) against the Python outputs in builds.json.
//   node engine/test/compare_build.mjs
// Numbers must be identical, except score(), which uses log() and may differ in the last bit or so.
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";
import { Game } from "../build.js";

const here = dirname(fileURLToPath(import.meta.url));
const read = (f) => JSON.parse(readFileSync(join(here, f), "utf8"));
const data = read("../data/game.json"), rules = read("../data/rules.json"), want = read("builds.json");
const G = new Game(data, rules);

/** First difference between got and exp as a string, or null. */
function diff(got, exp, path = "", tol = 0) {
  if (typeof exp === "number" && typeof got === "number")
    return got === exp || Math.abs(got - exp) <= tol * Math.abs(exp) ? null : `${path}: js ${got} py ${exp}`;
  if (got === null || exp === null || typeof got !== "object" || typeof exp !== "object")
    return got === exp ? null : `${path}: js ${JSON.stringify(got)} py ${JSON.stringify(exp)}`;
  const keys = new Set([...Object.keys(got), ...Object.keys(exp)]);
  for (const k of keys) {
    if (!(k in got) || !(k in exp)) return `${path}.${k}: only in ${k in got ? "js" : "py"}`;
    const d = diff(got[k], exp[k], `${path}.${k}`, tol);
    if (d) return d;
  }
  return null;
}

let failed = 0;
function check(name, items, make, tol = 0) {
  let bad = 0;
  for (const [label, fn, exp] of items.map(make)) {
    let d;
    try { d = diff(JSON.parse(JSON.stringify(fn())), exp, label, tol); }
    catch (e) { d = `${label}: ${e.stack.split("\n").slice(0, 2).join(" ")}`; }
    if (d && bad++ < 3) console.log("  " + d);
  }
  failed += bad;
  console.log(`${name}: ${items.length - bad}/${items.length} identical`);
}

check("characters", Object.entries(want.characters), ([c, exp]) => [c, () => G.character(c), exp]);
check("loadouts", Object.entries(want.loadouts), ([c, exp]) => [c, () => G.loadouts[c], exp]);
check("monsters", want.monsters, ([m, gr, lv, exp]) => [`${m}_${gr}@${lv}`, () => G.monster(m, gr, lv), exp]);
check("relic sets", want.relics, ([level, star, tasks, exp]) =>
  [`L${level}*${star} tasks=${tasks}`, () => G.relics({ level, star, tasks }), exp]);

const pool = new Map(G.relics().map(r => [r.id, r]));
const worn = (cls, ids) => { const [s, eff] = G.character(cls); return G.withRelics(s, eff, ids.map(i => pool.get(i))); };
check("with relics", want.with_relics, ([c, ids, exp]) => [`${c} ${ids}`, () => worn(c, ids), exp]);

check("partners", want.partners, ([level, name, stats, d, skills]) => [`${name}@${level}`, () => {
  const game = new Game(data, rules, { ...data.player, companions: { ...data.player.companions, partner_level: level } });
  const [s, det] = game.partnerBase(name);
  return [s, det, game.partnerSkills(name, det)];
}, [stats, d, skills]]);

const petGame = (name) => new Game(data, rules,
  { ...data.player, companions: { ...data.player.companions, pet: { ...data.player.companions.pet, name } } });
check("pets", want.pets, ([name, pet, stats]) => [name, () => {
  const game = petGame(name);
  return [game.pet(), game.addToPlayer(game.character("Fashi")[0])];
}, [pet, stats]]);

const stages = G.pveStages();
const fight = (x) => {
  const stats = worn(x.cls, x.relics);
  if (x.pvp) return { spec: { cls: x.opp, stats: G.character(x.opp)[0] }, stats };
  return { spec: x.stage ? stages[x.stage] : G.stage(x.boss, { level: 44, team: false }), stats };
};
const fights = want.scores.filter(x => !("score" in x));
const t0 = performance.now();
check("time to kill / die and win rate", fights, (x) => [`${x.cls} ${x.stage ?? x.boss ?? "vs " + x.opp}`, () => {
  const { spec, stats } = fight(x);
  const n = x.stage ? 20 : 10;
  return [G.ttkTtd(x.cls, stats, spec, x.pvp), G.winrate(x.cls, stats, spec, x.pvp, n)];
}, [x.ttk_ttd, x.win]]);
const ms = performance.now() - t0;
check("score", want.scores.filter(x => "score" in x), (x) =>
  [x.cls, () => G.score(x.cls, G.character(x.cls)[0], Object.values(stages), false), x.score], 1e-12);

console.log(`scoring speed: ${(ms / fights.length).toFixed(1)} ms per ttk+ttd+winrate`);
process.exit(failed ? 1 : 0);
