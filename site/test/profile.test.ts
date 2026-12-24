// Profile export and import round-trip, and bad input is refused. Run: npm test (Node 22.18+ runs TypeScript).
import assert from "node:assert/strict";
import { emptyProfile, formatProfile, parseProfile, type Profile } from "../src/profile/schema.ts";
import { ProfileStore } from "../src/profile/store.ts";

const full: Profile = {
  format: "sxs-profile", version: 1, name: "Test é",
  character: { level: 45, rank: "Bronze1", cls: "Fashi" },
  stats: { Attack: 6660, Defence: 4920, MaxHp: 32800, Speed: 3690, CritRatePercent: 0.0532 },
  relics: { "101": 0, "205": 6 },
  gear: [{ item: 30001, level: 12 }, { item: 30002 }],
  inventory: { "1": 500000, "57": 300 },
  skills: { "10036": { rank: 6, level: 38 } },
  charms: {},
  companions: { Killian: 20 },
  pets: { Falko: { level: 30 } },
  progress: { region: 2 },
  context: { island: 3, cls: "Sorcerer", mode: "Bosses", ownedOnly: true },
};

for (const p of [emptyProfile(), full]) {
  const out = formatProfile(p);
  assert.deepEqual(parseProfile(out), p);
  assert.equal(formatProfile(parseProfile(out)), out);
}

const bad = (change: object, why: RegExp) => assert.throws(() => parseProfile(JSON.stringify({ ...full, ...change })), why);
assert.throws(() => parseProfile("nonsense"), /not JSON/);
assert.throws(() => parseProfile('{"a":1}'), /exported SXS profile/);
bad({ version: 2 }, /version/);
bad({ relics: { "101": 7 } }, /relics 101/);
bad({ relics: { abc: 1 } }, /relics/);
bad({ stats: { Attack: "9" } }, /stats Attack/);
bad({ gear: {} }, /gear/);
bad({ gear: [{ level: 1 }] }, /gear 1/);
bad({ context: { island: 9 } }, /context island/);
bad({ context: { mode: "PvE" } }, /context mode/);
bad({ context: { ownedOnly: 1 } }, /context ownedOnly/);
// a profile saved before the shared setup existed still reads
{ const { context, ...old } = full; assert.deepEqual(parseProfile(JSON.stringify(old)).context, {}); }
assert.equal("extra" in parseProfile(JSON.stringify({ ...full, extra: 1 })), false);

// the store: saves, survives a reload, and keeps an unreadable profile aside
const data = new Map<string, string>();
const storage = { getItem: (k: string) => data.get(k) ?? null, setItem: (k: string, v: string) => { data.set(k, v); } };
new ProfileStore(storage).replace(full);
assert.deepEqual(new ProfileStore(storage).get(), full);
data.set("sxs-profile", "{broken");
const store = new ProfileStore(storage);
assert.deepEqual(store.get(), emptyProfile());
assert.equal(data.get("sxs-profile-unreadable"), "{broken");
assert.match(store.problem, /could not be read/);

// the shared setup: kept across a reload, partial changes merge, no save when nothing changes
{
  const kept = new Map<string, string>();
  let writes = 0;
  const st = { getItem: (k: string) => kept.get(k) ?? null, setItem: (k: string, v: string) => { writes++; kept.set(k, v); } };
  const a = new ProfileStore(st);
  let told = 0;
  a.subscribe(() => told++);
  a.setContext({ island: 4, mode: "PvP_Arena" });
  a.setContext({ cls: "Sage" });
  assert.deepEqual(new ProfileStore(st).context(), { island: 4, mode: "PvP_Arena", cls: "Sage" });
  const before = writes;
  a.setContext({ island: 4 });
  assert.equal(writes, before);
  assert.equal(told, 2);
  a.setContext({ cls: undefined });
  assert.deepEqual(new ProfileStore(st).context(), { island: 4, mode: "PvP_Arena" });
}

console.log("profile: all checks pass");
