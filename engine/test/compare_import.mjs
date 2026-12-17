// Replays scripts/import_screens.py --record: reads the two test screenshots (decoded pixels in *.rgba) with the JS reader.
//   node engine/test/compare_import.mjs        (from C:\Github\SXS)
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";
import { ScreenReader } from "../importer.js";

const here = dirname(fileURLToPath(import.meta.url));
const data = JSON.parse(readFileSync(join(here, "../data/import.json"), "utf8"));
const cases = JSON.parse(readFileSync(join(here, "import_cases.json"), "utf8"));
const R = new ScreenReader(data);
let bad = 0, checked = 0;
const eq = (what, a, b) => { checked++; if (JSON.stringify(a) !== JSON.stringify(b)) { bad++; console.log("MISMATCH", what, "js", JSON.stringify(a), "py", JSON.stringify(b)); } };
for (const [kind, want] of Object.entries(cases)) {
  const raw = readFileSync(join(here, kind + ".rgba"));
  const img = { width: want.size[0], height: want.size[1], data: new Uint8ClampedArray(raw.buffer, raw.byteOffset, raw.length) };
  const t0 = performance.now();
  const got = R.readScreen(img, kind);
  const ms = performance.now() - t0;
  eq(kind + " level", got.level, want.level);
  eq(kind + " power", got.power, want.power);
  if (want.stats) eq(kind + " stats", got.stats, want.stats);
  eq(kind + " slot count", got.slots.length, want.slots.length);
  want.slots.forEach((w, j) => {
    const g = got.slots[j] ?? {};
    for (const f of ["i", "where", "id", "border", "stars", "rank", "lv"]) eq(`${kind} slot ${w.i} ${f}`, g[f], w[f]);
  });
  console.log(`${kind}: ${got.slots.length} icon slots, ${(ms / 1000).toFixed(1)} s`);
}
console.log(`${checked - bad}/${checked} checks identical`);
process.exit(bad ? 1 : 0);
