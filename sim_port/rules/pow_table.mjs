// Adds `pow_table` to the rules files: {skillId: [Math.pow(1 - falloff, n) for n = 0..63]}, computed by this JS runtime.
// Why: the fall-off factor (1 - falloff)^n is Math.pow in the JS engines; Rust's powi differs from V8's Math.pow in the last bit (50 of 120 test values on WASM),
// so Rust reads the JS values from this table and all engines (JS, native Rust, WASM) stay bit-identical.   node rules\pow_table.mjs [out dir]
import fs from "node:fs";
const dir = process.argv[2] || new URL("out/", import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1");
for (const f of ["rules_baseline.json", "rules_db.json", "rules_all.json", "rules_break.json", "rules_surv.json"]) {
  const p = dir + (dir.endsWith("/") || dir.endsWith("\\") ? "" : "/") + f; if (!fs.existsSync(p)) continue;
  const R = JSON.parse(fs.readFileSync(p, "utf8")), T = {};
  for (const [id, s] of Object.entries(R.skills)) { const fo = s.falloff.v; T[id] = Array.from({ length: 64 }, (_, n) => Math.pow(1 - fo, n)); }
  if (R.monster_skills) { const TM = {}; for (const [id, s] of Object.entries(R.monster_skills)) if (s.falloff) TM[id] = Array.from({ length: 64 }, (_, n) => Math.pow(1 - s.falloff.v, n)); R.pow_table_m = TM; }
  R.pow_table = T; fs.writeFileSync(p, JSON.stringify(R)); console.log("pow_table ->", f, Object.keys(T).length, "skills");
}
