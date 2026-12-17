// Replays the Python recordings of scripts/search_export.py (engine/test/search_cases.json) in the JS search.
//   node engine/test/compare_search.mjs          (from C:\Github\SXS)   add --quick to skip the full 715-set searches
// Pass = every score, explain row and full ranking identical (win rates and turns exact, shares within 1e-12).
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";
import { SearchModel, combinations, rankCharms } from "../search.js";

const here = dirname(fileURLToPath(import.meta.url));
const read = (p) => JSON.parse(readFileSync(join(here, p), "utf8"));
const bundle = read("../data/search.json"), rules = read("../data/rules.json"), cases = read("search_cases.json");
const quick = process.argv.includes("--quick");
const M = new SearchModel(bundle, rules);
const close = (a, b) => a === b || Math.abs(a - b) <= 1e-12 * Math.max(1, Math.abs(a));
let bad = 0, checked = 0;
const fail = (msg) => { if (bad++ < 12) console.log("MISMATCH", msg); };

for (const c of cases) {
  const region = bundle.regions.find(r => r.region === c.region), enc = region.encounters[c.enc];
  for (const run of c.runs) {
    const ctx = M.setup(region, enc, c.cfg, run.spread);
    const tag = `${region.name}/${enc.kind}/${run.spread ? "spread" : "bunched"}`;
    for (const s of run.scores) {
      const [w, t] = M.score(ctx, s.ids, s.n);
      checked++;
      if (!(w === s.res[0] && t === s.res[1])) fail(`${tag} score ${s.ids} n=${s.n}: js ${w} ${t} py ${s.res}`);
    }
    const ex = M.explain(ctx, run.explain.ids, run.explain.n);
    checked++;
    if (ex.rows.length !== run.explain.rows.length || !close(ex.hpLeft, run.explain.median)) fail(`${tag} explain shape/median`);
    else run.explain.rows.forEach(([id, casts, hits, procs, share], i) => {
      const r = ex.rows[i];
      if (r.id !== id || !close(r.casts, casts) || !close(r.hits, hits) || !close(r.procs, procs) || !close(r.share, share)) fail(`${tag} explain row ${id}`);
    });
    for (const s of run.cscores ?? []) {                            // Charm sets on Technique sets
      const [w, t] = M.score(ctx, s.ids, s.n, 0, s.charms);
      checked++;
      if (!(w === s.res[0] && t === s.res[1])) fail(`${tag} charm score ${s.ids} ${s.charms}: js ${w} ${t} py ${s.res}`);
    }
    if (run.cexplain) {
      const ce = run.cexplain, ex2 = M.explain(ctx, ce.ids, ce.n, ce.charms);
      checked++;
      if (ex2.rows.length !== ce.rows.length || !close(ex2.hpLeft, ce.median)) fail(`${tag} charm explain shape/median`);
      else ce.rows.forEach(([id, casts, hits, procs, share], i) => {
        const r = ex2.rows[i];
        if (r.id !== id || !close(r.casts, casts) || !close(r.hits, hits) || !close(r.procs, procs) || !close(r.share, share)) fail(`${tag} charm explain row ${id}`);
      });
    }
    if (run.charm_rank && !quick) {
      const cr = run.charm_rank, t0 = performance.now();
      const ranked = await rankCharms(async (jobs) => jobs.map(([t, n, c]) => M.scoreCharms(ctx, t, n, c)), cr.techs.map(x => x[0]), cr.have, cr.owned, bundle.charms.filter(c => c.modelled).map(c => c.id));
      const ms = performance.now() - t0;
      checked++;
      const ok = ranked.length === cr.techs.length && ranked.every(([t, rows], k) => t.join() === cr.techs[k][0].join() && rows.length === cr.techs[k][1].length &&
        rows.every((x, i) => x[0] === cr.techs[k][1][i][0] && x[1] === cr.techs[k][1][i][1] && x[2].join() === cr.techs[k][1][i][2].join()));
      console.log(`${tag}: Charm stage ${ok ? "identical" : "DIFFERENT"} (${ranked.length} Technique sets), ${(ms / 1000).toFixed(1)} s single-threaded`);
      if (!ok) fail(`${tag} charm ranking`);
    }
    if (run.final && !quick) {
      const t0 = performance.now();
      const sets = combinations(c.pool ?? bundle.pool.filter(p => p.owned !== false).map(p => p.id), 4);
      const final = M.rankSets(ctx, sets, 40, c.have);
      const ms = performance.now() - t0;
      checked++;
      const ok = final.length === run.final.length && final.every((x, i) => x[0] === run.final[i][0] && x[1] === run.final[i][1] && x[2].join() === run.final[i][2].join());
      console.log(`${tag}: full search ${ok ? "identical" : "DIFFERENT"} (${final.length} sets rescored), ${(ms / 1000).toFixed(1)} s single-threaded`);
      if (!ok) fail(`${tag} full ranking`);
    }
  }
}
console.log(`${checked - bad}/${checked} checks identical`);
process.exit(bad ? 1 : 0);
