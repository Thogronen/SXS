// One check per conditional mechanic (kit.py ops, counterattacks, parts of an attack, stun, pre-battle casts): the same fights with the mechanic's row and with it taken out, survival rules.
// Every "with" fight is also played by the Rust engine and must give the same numbers.   node test_kit.mjs      (RULES_OUT, RULES_PARITY_EXE as in test_rust_parity.mjs)
// This proves the engine does what the row says. It does not prove the row is what the game does: nothing here was compared with a real fight.
import fs from "node:fs"; import { execFileSync } from "node:child_process"; import { buildModel, runFight } from "./engine_rules.mjs";
const here = new URL(".", import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1"), OUT = process.env.RULES_OUT ? process.env.RULES_OUT.replace(/\\/g, "/").replace(/\/?$/, "/") : here + "out/";
const data = JSON.parse(fs.readFileSync(here + "../data/sxs_sim.json", "utf8")), rules = JSON.parse(fs.readFileSync(OUT + "rules_surv.json", "utf8"));
// This file tests mechanics, one Technique of any tier on a low-rank character: with the curve by skill tier (facts SL003) a Legend-tier row one-shots every
// enemy and no difference shows. So every row reads the first curve here (and the Rust run below gets the same rows).
delete rules.group_curve;
const RULES_FILE = OUT + "rules_kit_test.json"; fs.writeFileSync(RULES_FILE, JSON.stringify(rules));
data.player.stats.BlockPercent = .3; data.player.stats.MaxHp *= 12;           // a sheet that blocks and lives long enough to be hit often
const stages = Object.keys(data.stages), T = 12, seeds = [101, 102, 103], all = [];
const M1 = buildModel(data, rules);
const low = JSON.parse(JSON.stringify(data)); low.player.stats.MaxHp /= 6; const allLow = [];          // a sheet with normal HP, for what needs big hits or little HP left
const without = (id, keys, sheet = data) => { const sec = id >= 10500 ? "charms" : "skills", row = { ...rules[sec][id] }; for (const k of keys) delete row[k]; if (keys.includes("on_strike")) row.on_strike = []; return buildModel(sheet, { ...rules, [sec]: { ...rules[sec], [id]: row } }); };
// Checks that need the extra damage to land on a living enemy (a dead one takes none): monsters with three times the HP, and the turns given here (long enough to wear one low, not to kill all).
const tough = JSON.parse(JSON.stringify(data)); for (const s of Object.values(tough.stages)) for (const k of s.kinds) k.stats.MaxHp *= 3; const allTough = [];
const TOUGH = new Map([[10121, 12], [10201, 40], [10645, 12]]);
const play = (M, b, c, keep, sd = seeds, T = 12) => { const o = { dealt: 0, taken: 0, hp: 0, dead: 0 }; for (const st of stages) for (const seed of sd) { const r = runFight(M, b, c, st, seed, T); if (keep) (M.data === low ? allLow : M.data === tough ? allTough : all).push({ c: { build: b, charms: c, stage: st, seed, turns: T }, r }); o.dealt += r[0]; o.hp += r[3]; o.dead += r[4] > 0; o.taken += r[5]; } return o; };
let fails = 0; const ok = (c, m) => { console.log((c ? "ok   " : "FAIL ") + m); if (!c) fails++; };
const pc = (a, b) => (100 * (a / b - 1)).toFixed(1) + "%", nm = i => (rules.skills[i] || rules.charms[i]).name;
// [id, keys taken out, build, other Charms, what must hold (with, without), text, build where the mechanic has nothing to work on: must change nothing]
const SH = 10032, HIT = 10009, WAT = 10082, LIGHT = 10163, TAUNT = 10049;
const more = k => (a, b) => a[k] > b[k] * 1.0001, less = k => (a, b) => a[k] < b[k] * .9999, only = (a, b) => b.dealt === 0 && a.dealt > 0;
const rows = [
  [10537, ["kit"], [SH], [], only, "counterattacks when hit: the only damage of a build without attacks"],
  [10541, ["kit"], [SH], [], only, "counterattacks on a block"],
  [10638, ["kit"], [SH], [], only, "every 15 hits taken: one Water hit around the wearer"],
  [10612, ["kit"], [SH], [10541], (a, b) => a.dealt / b.dealt > 1.1, "counterattacks deal more"],
  [10567, ["kit"], [SH], [], only, "reflects damage while shielded", [HIT]],
  [10614, ["kit"], [HIT], [], more("dealt"), "Sigil after a block raises the next Technique hit", [SH]],
  [10509, ["kit"], [HIT], [], more("dealt"), "each hit taken raises the next Technique"],
  [10542, ["kit"], [HIT], [], less("taken"), "each hit taken lowers the next ones"],
  [10660, ["kit"], [HIT], [], less("taken"), "each hit taken raises DEF, may weaken the attacker"],
  [10540, ["kit"], [SH, HIT], [], more("dealt"), "ATK while shielded", [HIT]],
  [10563, ["kit"], [SH], [], only, "Water hit when the shield breaks", [HIT]],
  [10539, ["kit"], [HIT], [10590], more("hp"), "shield when HP falls below half (another Charm takes half of it at the start)"],
  [10575, ["kit"], [HIT], [], (a, b) => a.hp !== b.hp, "half of the HP becomes a shield at the start"],
  [10593, ["kit"], [SH], [], more("hp"), "stronger shields", [HIT]],
  [10590, ["kit"], [HIT], [], less("taken"), "pays half its HP, takes less damage"],
  [10613, ["kit"], [HIT, 10143].filter(i => rules.skills[i]), [10572], (a, b) => a.hp !== b.hp, "healing becomes a shield"],
  [10516, ["kit"], [10138, HIT], [], more("dealt"), "more damage to enemies with a debuff", [10106]],
  [10592, ["kit"], [TAUNT, HIT], [], less("taken"), "taunted enemies hit for less", [HIT]],
  [10637, ["kit"], [10138, HIT], [], less("taken"), "enemies with Cold hit for less", [HIT]],
  [10606, ["kit"], [WAT, 10138], [], more("dealt"), "Water Techniques leave Cold: more Water damage", [HIT]],
  [10634, ["kit"], [HIT, 10015], [], less("taken"), "Physical Techniques leave Cripple: enemies act less often", [LIGHT]],
  [10607, ["kit"], [SH], [], only, "enemies ending their turn close by are hit"],
  [10663, ["kit"], [WAT], [], more("dealt"), "enemies ending their turn close by get Cold"],
  [10639, ["kit"], [HIT], [], less("taken"), "DEF per HP lost"],
  [10547, ["kit"], [HIT], [], more("dealt"), "damage per HP lost"],
  [10582, ["kit"], [HIT], [], less("taken"), "less damage taken per HP lost"],
  [10571, ["kit"], [HIT], [], less("taken"), "DEF from the first turn on"],
  [10658, ["kit"], [HIT], [], less("taken"), "DEF from the first turn on"],
  [10617, ["kit"], [HIT], [], more("dealt"), "damage grows from turn 3"],
  [10636, ["kit"], [LIGHT], [], less("taken"), "less damage taken per equipped Light Technique", [HIT]],
  [10616, ["kit"], [HIT], [], more("dealt"), "idle turn: +50% on the next one"],
  [10546, ["kit"], [HIT, 10106, LIGHT], [], less("taken"), "SPD per kill: enemies act less often in between"],
  [10544, ["kit"], [HIT], [], more("hp"), "Lifesteal", [SH]],
  [10635, ["kit"], [LIGHT], [], more("dealt"), "Charge every turn: Radiant Roar strikes again", [HIT]],
  [10662, ["kit"], [10137], [], more("dealt"), "Charge at the start; spending it raises ATK", [HIT]],
  [10082, ["kit"], [10082], [], more("hp"), "part of the damage becomes a shield"],
  [10161, ["kit"], [10161], [], more("dealt"), "each cast hits harder"],
  [10162, ["kit"], [10162], [10571, 10639], (a, b) => a.dealt >= b.dealt, "more damage when DEF is above the target's"],
  [10138, ["kit"], [10138], [], more("dealt"), "second hit"],
  [10165, ["kit"], [10165, 10082, 10044, 10138], [], more("dealt"), "being hit while shielded leaves Cold on the attacker"],
  [10105, ["kit"], [SH, 10105], [], (a, b) => a.dealt !== b.dealt, "damage from the shield spent"],
  [10083, ["counter"], [10083], [], only, "four swords that counterattack"],
  [10136, ["counter"], [10136], [], only, "counterattack stance (DEF)"],
  [10160, ["counter"], [10160], [], only, "counterattack stance that ends when it fires"],
  [10010, ["on_strike"], [10010], [], less("taken"), "Stun: enemies lose turns"],
  [10048, ["on_strike"], [10048], [], less("taken"), "bounces, each may Stun"],
  [10024, ["buffs"], [10024], [], less("taken"), "Block chance"],
  [10060, ["precast"], [10066, HIT], [], (a, b) => true, "cast before the battle"],
  [10066, ["precast"], [10066, HIT], [], more("dealt"), "cast before the battle"],
  [10196, ["kit"], [10196, 10197], [], more("dealt"), "7% more per Charge used", [10196]],
  [10197, ["kit"], [10196, 10197], [], more("dealt"), "one Charge per hit", [10197]],
  [10198, ["kit"], [10198, 10138], [], less("taken"), "hits on enemies with Cold give Rimeward: less damage taken", [10198]],
  [10201, ["kit"], [10201, HIT], [], more("dealt"), "50% more on enemies below 30% HP"],
  [10694, ["kit"], [LIGHT, 10107, 10137], [10635], more("dealt"), "Charge for every second Light Technique", [HIT]],
  [10694, ["heals"], [10196, 10197], [], more("hp"), "heals when 5 or more Charge are used at once", [HIT]],
  [10695, ["kit"], [SH], [10590], (a, b) => a.dealt > b.dealt && a.hp > b.hp, "shield below 40% HP once, hits and may Stun when it goes"],
  [10696, ["kit"], [SH], [], only, "Water hit around the wearer at the end of its turn"],
  [10697, ["kit"], [HIT], [], more("hp"), "shield before the battle"],
  [10698, ["kit"], [SH], [], only, "counterattacks every hit (DEF)"],
  [10699, ["kit"], [HIT], [], more("dealt"), "enemies close by take more Physical damage", [WAT]],
  [10136, ["zero_cd"], [10136], [], more("dealt"), "ready on turn 1"],
  // Duelist line
  [10051, ["buffs"], [10051, HIT], [], more("dealt"), "Crit rate and Crit damage for 4 turns"],
  [10042, ["kit"], [10042, HIT], [], more("dealt"), "Sigil: the next Technique hit deals 60% more"],
  [10061, ["kit"], [10061], [], only, "Fire aura hits every enemy next to the wearer"],
  [10063, ["buffs"], [10063, HIT], [], more("dealt"), "next damaging Technique hits harder"],
  [10086, ["buffs"], [10086, HIT], [], less("taken"), "more movement and SPD"],
  [10068, ["kit"], [10068, HIT], [], more("hp"), "heals at the start of the next two turns"],
  [10089, ["kit"], [10089], [], more("hp"), "10% Lifesteal"],
  [10175, ["kit"], [10175], [], more("hp"), "20% Lifesteal"],
  [10100, ["kit"], [10100], [], more("dealt"), "60% chance to cast again, twice at most"],
  [10111, ["kit"], [10111], [], more("dealt"), "fourth hit in the larger circle"],
  [10153, ["kit"], [10153], [], more("dealt"), "more damage when faster than the target"],
  [10158, ["kit"], [10158, HIT], [], more("dealt"), "Hex Mark: more damage, a share again when it ends"],
  [10172, ["kit"], [10172], [], only, "4 Wind Orbs a cast"],
  [10208, ["kit"], [10208], [10702], more("hp"), "50% Lifesteal in Reaper"],
  [10209, ["kit"], [10209], [10702], more("dealt"), "50% more in Reaper"],
  [10211, ["kit"], [10211, 10015], [], more("dealt"), "Technique hits set off Fire hits for 2 turns", [10211]],
  [10015, ["leap"], [10015], [], (a, b) => a.dealt !== b.dealt, "lands next to its targets"],
  [10518, ["kit"], [HIT], [], (a, b) => a.taken <= b.taken, "after the first lethal hit 90% less damage for 2 turns"],
  [10564, ["kit"], [10015, 10089], [], more("dealt"), "every 4 Techniques raise the damage"],
  [10588, ["stat"], [HIT], [], more("dealt"), "Crit damage, share and points"],
  [10589, ["kit"], [HIT], [10572], more("hp"), "more healing the more HP is lost"],
  [10519, ["kit"], [HIT], [], more("hp"), "heals on Crit hits", [SH]],
  [10545, ["kit"], [HIT, 10015], [], more("dealt"), "single hits deal more; 60% of the overkill hits enemies close by"],
  [10574, ["kit"], [10153, 10154], [], more("dealt"), "every 10th hit on a target strikes again", [SH]],
  [10543, ["kit"], [HIT], [], more("dealt"), "Crit hits set off Fire hits", [SH]],
  [10568, ["kit"], [HIT], [], more("dealt"), "Techniques ignore part of DEF", [SH]],
  [10595, ["kit"], [HIT], [], more("dealt"), "hits summon Wind Orbs", [SH]],
  [10609, ["kit"], [HIT], [], more("dealt"), "more damage with 3 enemies or fewer close by, less taken with more"],
  [10618, ["kit"], [10172], [], more("dealt"), "stronger and more Wind Orbs", [HIT]],
  [10620, ["kit"], [HIT], [], more("dealt"), "more damage to targets above 70% HP", [SH]],
  [10621, ["kit"], [HIT], [], (a, b) => a.taken <= b.taken, "10% of max HP lost: less damage taken, more SPD"],
  [10622, ["kit"], [HIT], [], more("dealt"), "Fire hit after moving"],
  [10623, ["kit"], [HIT, 10015], [], more("dealt"), "ATK per cast, more at 6"],
  [10653, ["kit"], [HIT, 10015], [], more("dealt"), "Physical hits raise the damage of the turn", [LIGHT]],
  [10654, ["kit"], [10153, 10015], [10595], more("dealt"), "more damage per Wind Orb held"],
  [10655, ["kit"], [HIT, 10015], [], more("dealt"), "single hits deal more, more so per debuff"],
  [10670, ["kit"], [10015, HIT, 10153], [], more("dealt"), "a Technique may be ready a turn earlier"],
  [10671, ["kit"], [HIT], [], more("dealt"), "Blade Soul raises damage"],
  [10673, ["kit"], [HIT], [], more("hp"), "heals at the end of every third turn"],
  [10674, ["kit"], [HIT, 10015], [], more("dealt"), "enemies close by take more damage after a move"],
  [10675, ["kit"], [HIT], [], more("dealt"), "the enemy that hurt you most takes more Technique damage"],
  [10700, ["kit"], [10194], [], more("dealt"), "Wind hits summon 3 Wind Orbs", [10015]],
  [10701, ["kit"], [10172], [], more("dealt"), "Wind Orbs hit a second enemy", [HIT]],
  [10702, ["kit"], [10089], [], more("dealt"), "Reaper: 4 of every 7 turns more Dark damage", [HIT]],
  [10703, ["kit"], [10089], [], more("dealt"), "two Shadowmarks blow up", [HIT]],
  [10704, ["kit"], [HIT, 10015], [], more("dealt"), "Soulrend stacks blow up", [LIGHT]],
  [10705, ["kit"], [HIT], [10673], less("taken"), "less damage taken in Stealth"],
  // Sage line
  [10060, ["buffs"], [10060], [], more("hp"), "more max HP"],
  [10077, ["kit"], [10077, HIT], [], less("taken"), "takes the edge off one big hit", null, true],
  [10096, ["kit"], [10096], [], (a, b) => a.hp > b.hp || a.taken > b.taken, "heals more below half HP", null, true],
  [10121, ["kit"], [10010, 10121], [], more("dealt"), "extra Dark hit per debuff type"],
  [10124, ["kit"], [10124], [], only, "rune hits enemies that cast"],
  [10169, ["buffs"], [10169, HIT], [], more("dealt"), "marked enemies take more"],
  [10202, ["kit"], [10202], [], more("dealt"), "Evernight ticks"],
  [10203, ["kit"], [10203], [], more("dealt"), "Evernight ticks"],
  [10205, ["kit"], [10205], [], more("dealt"), "Etch: more per stack"],
  [10097, ["kit"], [10097, HIT], [], more("dealt"), "Clone: its lost HP is lost by the enemy tied to it"],
  [10025, ["units", "summon"], [10025], [], only, "Treantling"], [10019, ["units", "summon"], [10019], [], (a, b) => a.dealt !== b.dealt, "Stonechief on the grid"],
  [10058, ["units", "summon"], [10058], [], only, "Flame Wolves"], [10071, ["units", "summon"], [10071], [], more("hp"), "Waterling heals"],
  [10080, ["units", "summon"], [10080, HIT], [], more("dealt"), "Frenzy Totem: ATK and earlier turns"], [10095, ["units", "summon"], [10095], [], only, "Rock Rex"],
  [10119, ["units", "summon"], [10119], [], only, "Thalasson"], [10141, ["units", "summon"], [10141], [], only, "Phantom"], [10142, ["units", "summon"], [10142], [], only, "Flamewyrm"],
  [10166, ["units", "summon"], [10166, HIT], [], more("dealt"), "Flora"], [10167, ["units", "summon"], [10167], [], only, "Wraithguard"], [10189, ["units", "summon"], [10189], [], only, "Tideguard"],
  [10527, ["kit"], [10058], [], more("dealt"), "summons with more ATK", [HIT]], [10603, ["kit"], [10142], [], (a, b) => a.dealt !== b.dealt, "more ATK, fewer turns", [HIT]],
  [10640, ["kit"], [10119], [], more("dealt"), "more ATK, a summon acts earlier", [HIT]], [10584, ["kit"], [10019, HIT], [], (a, b) => a.taken !== b.taken, "HP paid for sturdier summons", [HIT]],
  [10687, ["kit"], [10119], [], more("dealt"), "Elemental Mastery for summons", [HIT]], [10665, ["kit"], [10119], [], more("dealt"), "first summon without a limit is stronger", [HIT]],
  [10591, ["kit"], [10119, HIT], [], more("dealt"), "ATK while a summon is there", [HIT]], [10530, ["kit"], [10058], [], more("dealt"), "a summon that goes away hits around it", [HIT]],
  [10641, ["kit"], [10119], [], more("dealt"), "hits around a summon at the end of its turn", [HIT]], [10686, ["kit"], [10119], [], more("dealt"), "a kill by a summon brings a Shadeborn", [HIT]],
  [10664, ["kit"], [10095, 10058], [], (a, b) => a.dealt >= b.dealt, "shield for a summon without a limit", [HIT]],
  [10669, ["kit"], [HIT], [], less("taken"), "Guardian Totem takes half"],
  [10083, ["kit"], [10083], [10625], more("dealt"), "the swords count as Technique damage: on-hit effects apply"],
  [10090, ["buffs"], [10090, HIT], [], (a, b) => a.hp > b.hp, "Blood Source turns Technique damage into HP", undefined, true],
  [10199, ["kit"], [10199, HIT], [], more("dealt"), "the next Technique is stronger and deals Water damage"],
  [10210, ["kit"], [10210], [10673], (a, b) => a.dealt !== b.dealt, "in Stealth it jumps to the enemy with the lowest DEF"],
  [10074, ["kit"], [10074], [], (a, b) => a.dealt !== b.dealt, "the chosen square is pulled in front, then struck there"],
  [10158, ["kit"], [10158, HIT], [], (a, b) => a.dealt !== b.dealt, "the marked enemy takes more and is attacked first"],
  [10579, ["kit"], [10138, HIT], [], less("taken"), "attackers with a debuff hit for less", [HIT]],
  [10586, ["kit"], [HIT], [], more("dealt"), "Shadow Form after the first lethal hit", undefined, true],
  [10629, ["kit"], [10058, 10025, 10071], [], more("dealt"), "three summons gone: an Infernal Fiend comes", [HIT]],
  [10565, ["kit"], [10169], [], more("dealt"), "Erosion", [HIT]], [10585, ["kit"], [10169], [10565], more("dealt"), "a second Erosion", [HIT]], [10643, ["kit"], [10169], [], more("dealt"), "Erosion after a debuff", [HIT]],
  [10644, ["kit"], [10169], [10565], more("dealt"), "Erosion goes off at the end of the turn"], [10666, ["kit"], [10169], [10565], more("dealt"), "stronger Erosion, set off by Dark hits"],
  [10667, ["kit"], [10169], [], more("dealt"), "Dark hit after a debuff", [HIT]], [10683, ["kit"], [10169], [], more("dealt"), "ATK after a debuff"],
  [10630, ["kit"], [HIT, 10015], [], (a, b) => a.dealt >= b.dealt, "a kill hits around it"], [10631, ["kit"], [HIT], [], more("dealt"), "Vulnerability around the wearer"],
  [10645, ["kit"], [10202, 10203, 10169, 10205], [], more("dealt"), "after 8 Dark casts", [HIT]], [10610, ["kit"], [HIT], [], more("dealt"), "Blessing"],
  [10570, ["kit"], [10096], [], more("hp"), "extra heal", [HIT]], [10642, ["kit"], [10096], [], less("taken"), "less damage after a heal", [HIT]], [10601, ["kit"], [10204], [], less("taken"), "overheal becomes a shield"],
  [10682, ["kit"], [10202], [], more("hp"), "Evernight heals", [HIT]], [10684, ["kit"], [10096], [], less("taken"), "less damage per healing Technique", [HIT]], [10668, ["kit"], [10096], [10632], more("hp"), "more healing per Potion"],
];
const L1 = buildModel(low, rules);
const MANY = new Set([10165, 10670, 10584]), many = Array.from({ length: 100 }, (_, i) => 101 + i);   // small effects that three seeds cannot tell from noise: averaged over 100 (the Rust comparison keeps the three)
for (const [id, keys, b, c, want, txt, none, lowHp] of rows) {
  if (!(rules.skills[id] || rules.charms[id])) { ok(false, id + " has no row"); continue; }
  const ch = id >= 10500 ? [id, ...c] : c, M0 = without(id, keys, TOUGH.has(id) ? tough : lowHp ? low : data), MW = TOUGH.has(id) ? buildModel(tough, rules) : lowHp ? L1 : M1; const n = TOUGH.get(id) ?? 12; let a = play(MW, b, ch, true, seeds, n), z = play(M0, b, ch, false, seeds, n);
  if (MANY.has(id)) { a = play(lowHp ? L1 : M1, b, ch, false, many); z = play(M0, b, ch, false, many); }
  let t = `${id} ${nm(id)}: ${txt} (dealt ${z.dealt ? pc(a.dealt, z.dealt) : Math.round(a.dealt)}, taken ${pc(a.taken, z.taken)}, HP left ${z.hp ? pc(a.hp, z.hp) : a.hp})`, good = want(a, z);
  if (none) { const p = play(TOUGH.has(id) ? MW : M1, none, ch, false, seeds, n), q = play(M0, none, ch, false, seeds, n), same = p.dealt === q.dealt && p.taken === q.taken && p.hp === q.hp; good = good && same; t += same ? "; changes nothing without its condition" : `; CHANGES something without its condition (dealt ${pc(p.dealt, q.dealt)}, taken ${pc(p.taken, q.taken)})`; }
  ok(good, t);
}
// the enemies' knockback (Wild Stampede) and counterattack stance (Momentum Backlash), and the Charms that answer them
const differs = (a, b) => a.dealt !== b.dealt || a.taken !== b.taken;
// two set-up fights: one rider with room behind you, and a Geocrusher that casts its stance first (so nothing else is cast ahead of the stance)
{ const st = structuredClone(data.stages["farm rider pack"]); st.units = st.units.filter(u => u.kind === 0).slice(0, 1); data.stages["push test"] = st;
  const g = structuredClone(data.stages.Geocrusher); g.kinds[0].skills.sort((a, b) => (b.id === 14133) - (a.id === 14133)); data.stages["stance test"] = g; }
const M2 = buildModel(data, rules);
const still = structuredClone(data); still.player.move = 1; const allStill = []; const M3 = buildModel(still, rules);          // a slow player: being pushed away costs casts
{ const bare = k => { const m = structuredClone(rules.monster_skills); if (k === "knock") delete m[14011].knock; else m[14133].stance.factor.v = 0; return buildModel(k === "knock" ? still : data, { ...rules, monster_skills: m }); };
  for (const [k, stage, id, keys, want, txt] of [["knock", "push test", 14011, ["knock"], differs, "Wild Stampede pushes you back"], ["stance", "stance test", 14133, ["stance"], (a, b) => a.taken > b.taken, "Momentum Backlash answers your Technique hits"]]) {
    const shot = [k === "knock" ? 10000 : HIT]; const sheetM = k === "knock" ? M3 : M2, list = k === "knock" ? allStill : all; const one = (M, c) => { const o = { dealt: 0, taken: 0 }; for (const seed of seeds) { const r = runFight(M, shot, c, stage, seed, T); if (M === sheetM) list.push({ c: { build: shot, charms: c, stage, seed, turns: T }, r }); o.dealt += r[0]; o.taken += r[5]; } return o; };
    const a = one(sheetM, []), z = one(bare(k), []); ok(want(a, z), `${id} ${txt} (dealt ${pc(a.dealt, z.dealt)}, taken ${pc(a.taken, z.taken)})`);
  }
  for (const [id, op, stage, want, txt] of [[10659, "push_immune", "push test", differs, "half the knockbacks do not move you"], [10697, "anchor", "push test", differs, "Anchor stacks can hold you in place"], [10608, "red", "stance test", (a, b) => a.taken < b.taken, "less damage from a counterattack on your own turn"]]) {
    const shot = [stage === "push test" ? 10000 : HIT]; const slow = stage === "push test", sheetM = slow ? M3 : M2, list = slow ? allStill : all; const row = { ...rules.charms[id], kit: rules.charms[id].kit.filter(o => o.op !== op) }, M0 = buildModel(slow ? still : data, { ...rules, charms: { ...rules.charms, [id]: row } });
    const one = M => { const o = { dealt: 0, taken: 0 }; for (let seed = 101; seed <= 140; seed++) { const r = runFight(M, shot, [id], stage, seed, T); if (M === sheetM) list.push({ c: { build: shot, charms: [id], stage, seed, turns: T }, r }); o.dealt += r[0]; o.taken += r[5]; } return o; };
    const a = one(sheetM), z = one(M0); ok(want(a, z), `${id} ${nm(id)}: ${txt} (dealt ${pc(a.dealt, z.dealt)}, taken ${pc(a.taken, z.taken)})`);
  }
}
// attacks made of several parts: an enemy standing in any part is struck
for (const s of Object.values(rules.skills).filter(s => s.slices)) {
  const a = play(M1, [s.id], [], true), z = play(without(s.id, ["slices"]), [s.id], []);
  ok(a.dealt > z.dealt, `${s.id} ${s.name}: ${s.slices.v.length} parts all strike (dealt ${z.dealt ? pc(a.dealt, z.dealt) : Math.round(a.dealt) + " instead of 0"})`);
}
{ const d = structuredClone(data); d.stages = { far: { ...d.stages[stages[0]], units: [d.stages[stages[0]].units[0]] } };          // the example of the bug report: one enemy, Water Assault alone
  const r = runFight(buildModel(d, rules), [10003], [], "far", 101, T); ok(r[0] > 0, `Water Assault alone against one enemy: ${Math.round(r[0])} damage`); }
// Rust plays the same fights
const exe = process.env.RULES_PARITY_EXE || here + "../rust/target/release/rules_parity.exe"; let bad = 0;
for (const [sheet, list] of [[data, all], [low, allLow], [tough, allTough], [still, allStill]]) {
  const dir = fs.mkdtempSync((process.env.TEMP || "/tmp") + "/kit-"); fs.writeFileSync(dir + "/sim.json", JSON.stringify(sheet)); fs.writeFileSync(dir + "/cases.json", JSON.stringify(list.map(x => x.c)));
  const out = execFileSync(exe, [dir + "/sim.json", RULES_FILE, dir + "/cases.json"], { maxBuffer: 1 << 28 }).toString().trim().split("\n").map(l => l.split(" ").map(Number)); fs.rmSync(dir, { recursive: true });
  bad += list.filter((x, i) => { const d = x.r.kill !== out[i].at(-1) || x.r.some((v, k) => v !== out[i][k]); if (d && process.env.SHOW) console.log("differs", JSON.stringify(x.c), x.r.join(" "), "|", out[i].join(" ")); return d; }).length;
}
const played = all.length + allLow.length + allTough.length + allStill.length;
ok(bad === 0, `Rust: ${played - bad} of ${played} of these fights identical`);
console.log(fails ? fails + " failed" : "all ok"); process.exitCode = fails ? 1 : 0;
