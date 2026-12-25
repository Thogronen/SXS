// SXS fast build simulation, RULE-DRIVEN variant (spike). Copy of sim_port/js/engine.mjs with every skill / charm special case
// (ids 10001, 10006, 10030, 10041, 10502, 10512, 10569, 10576, 10578, 10602 ...) replaced by a small interpreter over the rows of
// rules.json (rules/extract_rules.py: generated from the game tables, `hand` fields marked). Grid, chooser, monsters, stats: unchanged.
// Vocabulary (see README): modes once|each|single|waves|self|summon; ops chain, pull, control, buff_next_cast, extra_hit, delay,
// knockback, burn, mult_per_status, per_distinct_element, pet assist.

const PAD = 24, GW = 69, GH = 69, GN = GW * GH;
const FACES = [[0, 1], [0, -1], [-1, 0], [1, 0]];
const EL = { Wind: 0, Water: 1, Fire: 2, Light: 3, Dark: 4, None: 5 };
const ELN = ["Wind", "Water", "Fire", "Light", "Dark"];
// priority rules
const R_MORE_HIT = 1, R_SAFER = 2, R_MOVE = 3, R_TDIST = 4, R_LOWHP = 5, R_ENEMYPOS = 6, R_PRIOR_TARGET = 7, R_MORE_HIT_STATUS = 8, R_STAY_AWAY = 9;
const RULE = { MoreHitCount: R_MORE_HIT, SaferPos: R_SAFER, StayAwayFromEnemies: R_STAY_AWAY, MoreHitStatusCount: R_MORE_HIT_STATUS, ShorterMoveDist: R_MOVE, LeastMoveNearTarget: R_MOVE,
  ShorterTargetDist: R_TDIST, LowerTargetHp: R_LOWHP, ShorterEnemyTargetPosDistAndSameDir: R_ENEMYPOS, PriorTargetEntityPos: R_PRIOR_TARGET };

export class Rng {                 // mulberry32 (fast, 32 bit state); fights are compared as distributions, not bit for bit
  constructor(seed) { this.s = (seed * 2654435761 + 1013904223) >>> 0; this.next(); this.next(); }
  random() { let t = (this.s += 0x6D2B79F5) >>> 0; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }
  next() { return this.random(); }
  int(n) { return Math.floor(this.random() * n); }
}

function roundHalfEven(x) {        // Python round() on floats
  const f = Math.floor(x), d = x - f;
  if (d < 0.5) return f;
  if (d > 0.5) return f + 1;
  return (f % 2 === 0) ? f : f + 1;
}
let RX = 0, RY = 0;
function rotate(x, y, d, cx, cy) {   // rotate a cell written for "facing up" to facing d about (cx,cy); result in RX, RY
  x -= cx; y -= cy;
  let a, b;
  switch (d) { case 0: a = x; b = y; break; case 1: a = -x; b = -y; break; case 3: a = y; b = -x; break; default: a = -y; b = x; }
  RX = roundHalfEven(a + cx); RY = roundHalfEven(b + cy);
}
function facingIdx(vx, vy, def) {
  if (Math.abs(vx) < .1 && Math.abs(vy) < .1) return def;
  if (Math.abs(vx) > Math.abs(vy)) return vx > 0 ? 3 : 2;
  return vy > 0 ? 0 : 1;
}
const faceOf = (fx, fy) => FACES.findIndex(f => f[0] === fx && f[1] === fy);

// ------------------------------------------------------------------ ranks as an input
// Request fields (all optional): rank (every skill), ranks {name|id: rank}, charm_rank (every charm), charm_ranks {name|id: rank}. Rank = TbSkillRankInfo.Rank (curve index).
// A row carries at_rank[n] = overlay of the keys that differ when the row is extracted at rank n (rank_tabs.py); a rank without a tab (and not the row's own rank) is refused.
// Returns the same rules object when the request asks for nothing; else a shallow copy with the overlaid rows (rules_engine.rs Model::build_ranked does the same).
export function rankSpec(req) { return (req && (req.rank != null || req.ranks || req.charm_rank != null || req.charm_ranks)) ? { rank: req.rank ?? null, ranks: req.ranks || {}, charm_rank: req.charm_rank ?? null, charm_ranks: req.charm_ranks || {} } : null; }
export function rankedRules(rules, ids, req) {
  const sp = rankSpec(req); if (!sp) return rules;
  const idOf = k => String(typeof k === "number" || /^\d+$/.test(k) ? k : ids[k]);
  const per = o => Object.fromEntries(Object.entries(o).map(([k, v]) => [idOf(k), v]));
  const sec = (rows, all, one, kind) => {
    const want = per(one), out = {};
    for (const k of Object.keys(want)) if (!rows[k]) throw new Error(`rank for unknown ${kind} ${k}`);
    for (const [id, row] of Object.entries(rows)) {
      const n = want[id] ?? all; if (n == null || n === row.rank.v) { out[id] = row; continue; }
      const patch = row.at_rank && row.at_rank[String(n)];
      if (!patch) throw new Error(`${kind} ${row.name || id}: no rank table for rank ${n} (run rank_tabs.py)`);
      const o = { ...row }; for (const [k, v] of Object.entries(patch)) { if (v === null) delete o[k]; else o[k] = v; } out[id] = o;
    }
    return out;
  };
  return { ...rules, skills: sec(rules.skills, sp.rank, sp.ranks, "skill"), charms: sec(rules.charms, sp.charm_rank, sp.charm_ranks, "charm") };
}

// ------------------------------------------------------------------ kit: conditional mechanics of Charms and Techniques (rules/kit.py writes the rows; rules_engine.rs mirrors every op)
// counter, counter_boost, reflect, sigil, hurt_buff, shield_buff, shield_break, low_hp_shield, start_shield, start_hp_cost, heal_shield, vs_debuff, vs_taunt, vs_cold, hp_lost_buff, turn_buff, idle_buff,
// kill_buff, hit_buff, foe_turn_end, lifesteal, charge, stat, charge_el, own_turn_end, own_turn_start; of single Techniques: dmg_shield, ramp, def_diff, spend_shield, charge_boost, charge_recast, second_hit, shield_react, charge_all, charge_hit, cold_hit_buff, execute.
// Decoded from the game tables and item texts, NOT checked against a real fight. Everything that needs the player to be hit only fires in the survival variant.
const COLD = 24266;
const mkBuff = b => ({ dispel: !!b.dispel, leech: pv(b.leech), chance: b.chance.v, er: !!b.effect_rate, id: b.id, self: b.target === "self", rounds: b.rounds.v, max: b.max_stacks.v, add: b.add.v, mods: b.mods.map(m => ({ prop: m.prop, v: m.val.v })), debuff: !!b.debuff, taunt: !!b.taunt, next: !!b.next_cast, start: !!b.until_start, pos: !!b.pos, ail: !!b.ail, boost: pv(b.red_boost), root: !!b.root, wet: !!b.wet, blind: pv(b.blind), dodge: pv(b.dodge) });
const lacB = (b, src, mkHit) => { if (src.lac) b.lac = mkHit(src.lac); return b; };
const mkShield = s => ({ id: s.id, rounds: s.rounds.v, byDef: s.by_def.v, fixed: s.fixed.v, byHp: pv(s.by_hp) });
const emptyKit = () => ({ pushImmune: 0, anchor: null, counters: [], boostAdd: 0, boostFlat: 0, reflect: [], sigil: [], hurt: [], shieldBuffs: [], shieldBreak: [], burnMore: 0, lacAdd: 0, lacFlat: 0, lacCast: [], pyre: null, store: null, precharge: 0, frost: null, surge: null, rhythm: null, phoenix: null, lowHp: [], startShield: [], hpCost: 0, healShield: null, debuffAdd: 0, debuffFlat: 0,
  tauntRed: 0, tauntFlat: 0, cold: [], hpLost: [], turn: [], idle: [], kill: [], hitBuffs: [], aura: [], suck: 0, suckFlat: 0, suckCap: 0, chargeStart: 0, chargeGain: 0, chargeCap: 0, chargeBuffs: [], stats: [], chargeEl: [], ownEnd: [], ownStart: [], on: [], mods: [], reds: [], ign: null, orbAdd: 0, orbFlat: 0, orbMore: null, orbEcho: 0, crown: null, lethal: [], dotAdd: 0, dotFlat: 0, sum: [], perHeal: [], potBuff: null, guard: null, withUnit: [] });
// events, conditions, actions (kit_lines.py): "on" = something happens -> actions, "mod" = more Technique damage while a condition holds, "red" = less damage taken while a condition holds
const mkHitAt = (M, rank) => h => { const f = h.factor.v; return { fr: f * M.rc(h.rank_curve, rank, "SkillAttack1"), fx: M.fixedBase * M.rc(h.rank_curve, rank, "SkillFixedAttack1") * h.fixed.v, el: EL[h.el.v] ?? EL.None, byDef: !!h.by_def.v }; };
const pv = x => x === undefined || x === null ? 0 : typeof x === "object" ? x.v : x;
function mkAct(M, a, rank) {
  const mkHit = mkHitAt(M, rank), o = { ids: a.ids || null, k: a.k, w: a.k === "hit" || a.k === "over" || a.k === "heal" || a.k === "adv", who: a.who || "", at: a.at === "me" ? 1 : 0, r: a.r || 0, sq: !!a.sq, pick: a.pick || 0, n: a.n || 1, id: a.id || 0, frac: pv(a.frac), add: pv(a.add), flat: pv(a.flat), p: pv(a.p), need: a.k === "stack" ? a.at : 0, mul: !!a.mul, late: pv(a.late), ev: a.ev || "", stacks: !!a.stacks, quiet: !!a.quiet, unit: a.unit || 0, byHp: pv(a.by_hp), fixed: pv(a.fixed), red: pv(a.red), do: (a.do || []).map(x => mkAct(M, x, rank)) };
  o.b = a.buff ? lacB(mkBuff(a.buff), a.buff, mkHit) : null; o.h = a.hit ? mkHit(a.hit) : null;
  o.heal = a.heal ? { byHp: a.heal.by_hp.v * M.rc(a.heal.rank_curve, rank, "SkillCureByHp"), fixed: a.heal.fixed.v * M.rc(a.heal.rank_curve, rank, "SkillFixedCure") * M.cureBase } : null;
  return o;
}
const mkOn = (M, o, rank) => { const acts = o.do.map(a => mkAct(M, a, rank)); return { ev: o.ev, el: o.el ? EL[o.el] : -1, single: !!o.single, crit: !!o.crit, need: o.need || 0, no: o.no || 0, p: pv(o.p), er: !!o.er, every: o.every || 0, lim: o.lim || 0, unit: pv(o.unit), reset: !!o.reset, r: o.r || 0, sure: o.sure || 0, sure2: o.sure2 || 0, moving: !!o.moving, acts, w: !o.lim && acts.every(a => a.w) }; };
const mkMod = o => ({ single: !!o.single, el: o.el ? EL[o.el] : -1, above: pv(o.above), nearR: o.near ? o.near.r : 0, nearMax: o.near ? o.near.max : 0, orbs: o.orbs || 0, need: o.need || 0, ownTurn: !!o.ownTurn, ownMax: o.own_types || 0, typePer: o.types ? o.types.per.v : 0, typeMax: o.types ? o.types.max : 0, foeDeb: !!o.foe_debuffed, overR: o.over ? o.over.r : 0, overN: o.over ? o.over.n : 0, lostU: o.lost ? o.lost.unit.v : 0, lostMax: o.lost ? o.lost.max : 0, add: pv(o.add), flat: pv(o.flat) });
function addKit(M, K, ops, rank) {
  const mkHit = mkHitAt(M, rank);
  for (const o of ops) switch (o.op) {
    case "counter": K.counters.push({ block: o.when === "block", chance: o.chance.v, near: o.near.v, every: o.every, aroundMe: o.area === "me", r: o.r, h: mkHit(o.hit), buffs: (o.buffs || []).map(mkBuff) }); break;
    case "counter_boost": K.boostAdd += o.add.v; K.boostFlat += o.flat.v; break;
    case "reflect": K.reflect.push({ el: EL[o.el], frac: o.frac.v, fixed: o.fixed.v }); break;
    case "sigil": K.sigil.push({ chance: o.chance.v, add: o.add.v, flat: o.flat.v }); break;
    case "hurt_buff": K.hurt.push({ block: o.when === "block", b: mkBuff(o.buff) }); break;
    case "shield_buff": K.shieldBuffs.push(mkBuff(o.buff)); break;
    case "shield_break": K.shieldBreak.push({ sq: !!o.sq, knock: o.knock || 0, r: o.r.v, h: mkHit(o.hit), buffs: o.buffs.map(mkBuff) }); break;
    case "low_hp_shield": K.lowHp.push({ buffs: (o.buffs || []).map(mkBuff), below: o.below.v, shields: o.shields.map(mkShield), once: !!o.once, burst: o.burst ? { id: o.burst.id, r: o.burst.r.v, h: mkHit(o.burst.hit), stun: o.burst.stun.v } : null }); break;
    case "burn_more": K.burnMore += o.n.v; break;
    case "lac_boost": K.lacAdd += o.add.v; K.lacFlat += o.flat.v; K.lacCast.push(...o.cast); break;
    case "pyre": K.pyre = { every: o.every.v, add: o.add.v, flat: o.flat.v, max: o.max.v, r: o.r.v }; break;
    case "store": K.store = { pct: o.pct.v, per: o.per.v, n: o.n.v }; break;
    case "precharge": K.precharge += o.n.v; break;
    case "frost": K.frost = { b: mkBuff(o.buff), heal: mkAct(M, { k: "heal", heal: o.heal }, rank).heal }; break;
    case "surge": K.surge = { per: o.per.v, frac: o.frac.v, lim: o.lim.v }; break;
    case "rhythm": K.rhythm = { above: o.above.v, b: mkBuff(o.buff), heal: mkAct(M, { k: "heal", heal: o.heal }, rank).heal }; break;
    case "phoenix": K.phoenix = { id: o.id, byHp: o.by_hp.v, fixed: o.fixed.v, r: o.r.v, turns: o.turns.v, heal: o.heal.v }; break;
    case "push_immune": K.pushImmune = o.p.v; break;
    case "anchor": K.anchor = { n: o.n.v, per: o.per.v }; break;
    case "start_shield": K.startShield.push({ back: !!o.back, id: o.id, fixed: pv(o.fixed), hp: o.hp ? o.hp.v : 0, sh: o.shield ? mkShield(o.shield) : null }); break;
    case "start_hp_cost": K.hpCost = o.frac.v; break;
    case "heal_shield": K.healShield = { id: o.id, rounds: o.rounds.v }; break;
    case "vs_debuff": K.debuffAdd += o.add.v; K.debuffFlat += o.flat.v; break;
    case "ally_vigil": K.vigil = o.share.v; break;
    case "ally_aegis": K.aegis = { below: o.below.v, red: o.red.v }; break;
    case "ally_revive": K.revive = { heal: o.heal.v, cut: o.cut.v, turns: o.turns.v }; break;
    case "vs_taunt": K.tauntRed += o.reduce.v; K.tauntFlat += o.flat.v; break;
    case "vs_cold": K.cold.push({ red: o.reduce.v, flat: o.flat.v, per: o.per.v }); break;
    case "hp_lost_buff": K.hpLost.push({ unit: o.unit.v, b: mkBuff(o.buff) }); break;
    case "turn_buff": K.turn.push({ first: o.first, count: o.count, perEl: o.per_el ? EL[o.per_el] : -1, b: mkBuff(o.buff) }); break;
    case "idle_buff": K.idle.push(mkBuff(o.buff)); break;
    case "kill_buff": K.kill.push(mkBuff(o.buff)); break;
    case "hit_buff": K.hitBuffs.push({ el: o.el ? EL[o.el] : -1, b: mkBuff(o.buff) }); break;
    case "foe_turn_end": K.aura.push({ r: o.r.v, h: o.hit ? mkHit(o.hit) : null, buffs: o.buffs.map(mkBuff), lo: o.times[0], hi: o.times[1] }); break;
    case "lifesteal": K.suck += o.by_dmg.v; K.suckFlat += o.fixed.v; K.suckCap = o.cap.v; break;
    case "charge": K.chargeStart += o.start; K.chargeGain += o.gain; K.chargeCap = Math.max(K.chargeCap, o.cap); if (o.buff) K.chargeBuffs.push({ every: o.every, b: mkBuff(o.buff) }); break;
    case "charge_el": K.chargeEl.push({ el: EL[o.el], n: o.n, gain: o.gain }); K.chargeCap = Math.max(K.chargeCap, o.cap); break;
    case "own_turn_end": K.ownEnd.push({ r: o.r.v, h: mkHit(o.hit), need: o.need, b: mkBuff(o.buff) }); break;
    case "own_turn_start": K.ownStart.push({ r: o.r.v, buffs: o.buffs.map(mkBuff) }); break;
    case "stat": K.stats.push({ prop: o.prop, v: o.v.v }); break;
    case "on": K.on.push(mkOn(M, o, rank)); break;
    case "mod": K.mods.push(mkMod(o)); break;
    case "red": K.reds.push(mkMod(o)); break;
    case "shadow": K.shadow = { b: mkBuff(o.buff), cd: o.cd }; break;
    case "fiend": K.fiend = { n: o.n, unit: o.unit, rank }; break;
    case "ignore_def": K.ign = { frac: o.frac.v, fixed: o.fixed.v, per: o.per.v, max: o.max.v }; break;
    case "orb_boost": K.orbAdd += o.add.v; K.orbFlat += o.flat.v; K.orbMore = { p: o.p.v, lim: o.lim }; break;
    case "orb_echo": K.orbEcho = o.r; break;
    case "crown": K.crown = { every: o.every.v, b: mkBuff(o.buff) }; break;
    case "dot_boost": K.dotAdd += o.add.v; K.dotFlat += o.flat.v; break;
    case "sum": K.sum.push({ mods: o.mods.map(m => ({ prop: m.prop, v: m.val.v })), first: (o.first || []).map(m => ({ prop: m.prop, v: m.val.v })), life: o.life || 0, cost: pv(o.cost) }); break;
    case "per_heal": K.perHeal.push({ max: o.max, b: mkBuff(o.buff) }); break;
    case "potion_buff": K.potBuff = mkBuff(o.buff); break;
    case "guard": K.guard = { turn: o.turn, frac: o.frac.v, unit: o.unit, rank }; break;
    case "with_unit": K.withUnit.push(mkBuff(o.buff)); break;
    case "lethal_buff": K.lethal.push(mkBuff(o.buff)); break;
    default: throw new Error("unknown kit op " + o.op);
  }
}
function skillKit(M, ops, rank) {
  const mkHit = mkHitAt(M, rank);
  const k = { on: [], mods: [], reds: [], burn: null, mines: null, selfAdv: null, fireAbsorb: null, fireBonus: null, fireExtra: null, again: null, eroTick: 0, eroBurst: false, nextVul: 0, aura: null, suck: 0, suckNeed: 0, recastP: 0, recastN: 0, also: [], hop: 0, hex: null, orbs: 0, orbH: null, stateNeed: 0, stateAdd: 0, lowHeal: null, ward: null, healBelow: 0, healAdd: 0, perDebuff: null, leave: [], etch: null, clone: null, dmgShield: null, ramp: null, defDiff: null, spendShield: false, chargeNeed: 0, chargeAdd: 0, recastNeed: 0, second: 0, react: null, chargeAll: 0, chargeHit: 0, coldBuff: null, execute: null, counterTech: false, gather: null, jump: null, nextCast: null };
  for (const o of ops || []) switch (o.op) {
    case "dmg_shield": k.dmgShield = { id: o.id, frac: o.frac.v, cap: o.cap.v, rounds: o.rounds.v }; break;
    case "ramp": k.ramp = { per: o.per.v, max: o.max.v }; break;
    case "def_diff": k.defDiff = { unit: o.unit.v, per: o.per.v, max: o.max.v, spd: o.prop === "Speed" }; break;
    case "spend_shield": k.spendShield = true; break;
    case "charge_boost": k.chargeNeed = o.need.v; k.chargeAdd = o.add.v; break;
    case "charge_recast": k.recastNeed = o.need.v; break;
    case "second_hit": k.second = o.factor.v; break;
    case "shield_react": k.react = { id: o.id, b: mkBuff(o.buff) }; break;
    case "charge_all": k.chargeAll = o.per.v; break;
    case "charge_hit": k.chargeHit = o.gain; break;
    case "cold_hit_buff": k.coldBuff = { need: o.need, b: mkBuff(o.buff) }; break;
    case "execute": k.execute = { below: o.below.v, add: o.add.v }; break;
    case "on": k.on.push(mkOn(M, o, rank)); break;
    case "mod": k.mods.push(mkMod(o)); break;
    case "red": k.reds.push(mkMod(o)); break;
    case "next_vul": k.nextVul = o.add.v; break;
    case "aura": k.aura = { h: mkHit(o.hit), b: mkBuff(o.buff) }; break;
    case "suck": k.suck = o.frac.v; k.suckNeed = o.need || 0; break;
    case "recast": k.recastP = o.p.v; k.recastN = o.n; break;
    case "again": k.again = { kill: o.when === "kill", p: o.p.v, n: o.n.v }; break;
    case "ero_tick": k.eroTick = o.n.v; break;
    case "ero_burst": k.eroBurst = true; break;
    case "self_adv": k.selfAdv = { p: o.p.v, frac: o.frac.v }; break;
    case "mines": k.mines = { n: o.n.v, turns: o.turns.v, h: mkHit(o.hit) }; break;
    case "burn_ground": k.burn = { p: o.p.v, turns: o.turns.v, h: mkHit(o.hit) }; break;
    case "fire_absorb": k.fireAbsorb = { r: o.r.v, add: o.add.v, max: o.max.v }; break;
    case "fire_bonus": k.fireBonus = { r: o.r.v, add: o.add.v }; break;
    case "fire_extra": k.fireExtra = { r: o.r.v, h: mkHit(o.hit) }; break;
    case "also": k.also.push({ h: mkHit(o.hit), atMe: o.at === "me", r: o.r, sq: !!o.sq }); break;
    case "hop": k.hop = o.r; break;
    case "hex": k.hex = { add: o.add.v, flat: o.flat.v, frac: o.frac.v, rounds: o.rounds }; break;
    case "orbs": k.orbs = o.n; k.orbH = mkHit(o.hit); break;
    case "state_add": k.stateNeed = o.need; k.stateAdd = o.add.v; break;
    case "low_heal": k.lowHeal = { below: o.below.v, h: mkAct(M, { k: "heal", heal: o.heal }, rank).heal }; break;
    case "counter_tech": k.counterTech = true; break;
    case "gather": k.gather = o.cells; break;
    case "jump": k.jump = { need: o.need, r: o.r }; break;
    case "next_cast": k.nextCast = { add: o.add.v, flat: o.flat.v, el: EL[o.el] }; break;
    case "ward": k.ward = { above: o.above.v, add: o.add.v, flat: o.flat.v }; break;
    case "heal_boost": k.healBelow = o.below.v; k.healAdd = o.add.v; break;
    case "per_debuff": k.perDebuff = { h: mkHit(o.hit), max: o.max }; break;
    case "leave": k.leave.push({ p: o.p.v, a: o.do.map(a => mkAct(M, a, rank)) }); break;
    case "etch": k.etch = { per: o.per.v, max: o.max.v }; break;
    case "clone": { const g = o.grp[String(rank)] ?? o.grp[String(Math.max(...Object.keys(o.grp).map(Number)))]; k.clone = { rounds: o.rounds.v, dfn: o.dfn.v, hp: o.share.v * g, fix: o.fix.v * M.rc("3030", rank, "MaxHp") }; break; }
    default: throw new Error("unknown skill kit op " + o.op);
  }
  return k;
}

// ------------------------------------------------------------------ model
// a summoned unit at a skill rank (rows: summons.py)
function unitDef(M, id, rank) {
  const key = id + ":" + rank; if (M.unitDefs[key]) return M.unitDefs[key];
  const back = [M.fixedBase, M.cureBase]; M.use(M.rules.units[String(id)]);
  const d = unitDef0(M, id, rank); [M.fixedBase, M.cureBase] = back; return d;
}
function unitDef0(M, id, rank) {
  const key = id + ":" + rank;
  const u = M.rules.units[String(id)], top = Math.max(...Object.keys(u.rank_share.v).map(Number)), gr = u.rank_share.v[String(rank)] || u.rank_share.v[String(top)], mkHit = mkHitAt(M, rank), mul = {}, add = {};
  for (const p of MAIN4) { mul[p] = u.share.v[p] * (gr[p] ?? 1); add[p] = (u.fix.v[p] || 0) * M.rc("3030", rank, p); }
  const b = u.body, d = { id, key, name: u.name, far: u.far, move: u.move.v, body: b, centre: [b.reduce((a, c) => a + c[0], 0) / b.length, b.reduce((a, c) => a + c[1], 0) / b.length], mul, add,
    stats: Object.entries(u.stats || {}).map(([p, v]) => ({ prop: p, v: v.v })),
    enter: u.enter ? { h: mkHit(u.enter.hit), r: u.enter.r, taunt: u.enter.taunt.v, pull: u.enter.pull } : null, shell: u.shell ? { turns: u.shell.turns, red: u.shell.red.v } : null, crit: u.crit ? { h: mkHit(u.crit.hit), r: u.crit.r } : null,
    follow: u.follow ? { h: mkHit(u.follow.hit), r: u.follow.r, max: u.follow.max, turns: u.follow.turns } : null, again: u.again ? { id: u.again.skill, p: u.again.p.v } : null, sure: u.sure ? { id: u.sure.skill, crit: u.sure.crit.v, acc: u.sure.acc.v } : null, vigil: u.vigil ? u.vigil.v : 0,
    advance: u.advance ? { frac: u.advance.frac.v, r: u.advance.r } : null, aura: u.aura ? { b: { chance: 1, er: false, id: u.aura.id, self: true, rounds: 1, max: 1, add: 1, mods: [{ prop: "AttackScale", v: u.aura.attack.v }], debuff: false, taunt: false, next: false, start: false, pos: true, ail: false }, r: u.aura.r } : null };
  d.skills = u.skills.map(r => { const cv = r.rank_curve.v, f = r.factor.v, ctl = r.on_strike.find(o => o.op === "control"), sh = r.shape.v;
    const q = { id: r.id, el: EL[r.el.v] ?? EL.None, cd: r.cd.v, mode: r.mode.v, hitsN: r.hits_db.v, falloff: r.falloff.v, slices: r.slices ? r.slices.v : null, fr: f * M.rc(cv, rank, "SkillAttack1"), fx: M.fixedBase * M.rc(cv, rank, "SkillFixedAttack1") * f, control: ctl ? ctl.base.v : 0, buffs: r.buffs.map(mkBuff), zero: !!r.zero_cd, geo: new Map(),
      shape: sh ? { range: sh.range, near: sh.near, anchor: sh.anchor, waves: sh.waves || 0, pick: sh.pick || null, areas: sh.areas, leap: !!r.leap } : null,
      heal: r.heal ? { byHp: r.heal.by_hp.v * M.rc(cv, rank, "SkillCureByHp"), fixed: r.heal.fixed.v * M.rc(cv, rank, "SkillFixedCure") * M.cureBase } : null, healAll: !!r.heal_all, healR: r.heal_r || 0 };
    if (q.shape && q.shape.leap) q.shape.anchor = 0; return q; });
  return M.unitDefs[key] = d;
}
const MAIN4 = ["MaxHp", "Attack", "Defence", "Speed"];
export function buildModel(data, rules, opts = {}) {
  const M = { data, rules, arena: !!opts.arena, ally: !!opts.ally, ground: new Uint8Array(GN), prio: {}, shapes: {}, skills: {}, stages: {}, unitDefs: {}, ctxCache: new Map() };
  for (const [x, y] of data.ground) M.ground[(x + PAD) * GH + y + PAD] = 1;
  for (const [id, rules] of Object.entries(data.prio)) M.prio[id] = rules.map(r => RULE[r] || 0).filter(r => r);
  const mkShape = s => ({ range: s.range, near: s.near, anchor: s.anchor, waves: s.waves || 0, pick: s.pick || null, areas: s.areas });
  for (const [id, s] of Object.entries(data.shapes)) M.shapes[id] = mkShape(s);
  const CV = rules.curves;
  M.slot = String(rules.slot_level ?? 38);          // level of the player's skill slots: the flat part of every player skill (extract_rules.py SLOT, facts SL001)
  if (!CV["1801"][M.slot]) throw new Error("no skill level " + M.slot + " in the rules");
  const rc = (cid, rank, prop, def = 10000) => { const c = CV[cid] && CV[cid][rank]; return (c && c[prop] !== undefined ? c[prop] : def) / 10000; };
  M.rc = rc;
  // flat part of damage and heals: the curve of the row's group at the character's sub rank (rules.group_curve), at the skill slot level (facts SL003).
  // A curve without the prop gives 0; rows with no group (baseline rules) read curve 1801.
  M.use = row => {
    const cid = (rules.group_curve && row && rules.group_curve[row.level_group]) || 1801;
    const at = (CV[cid] && CV[cid][M.slot]) || {};
    M.fixedBase = at.SkillFixedAttack1 || 0; M.cureBase = at.SkillFixedCure || 0;
  };
  M.use(null);
  for (const [id, r] of Object.entries(rules.skills)) {
    M.use(r);
    const rank = r.rank.v, cv = r.rank_curve.v, f = r.factor.v;
    const fr = f * rc(cv, rank, "SkillAttack1"), fx = M.fixedBase * rc(cv, rank, "SkillFixedAttack1") * f;
    const ctl = r.on_strike.find(o => o.op === "control");
    M.skills[id] = { id: +id, name: r.name, el: EL[r.el.v], cd: r.cd.v, mode: r.mode.v, hitsN: r.hits_db.v, falloff: r.falloff.v,
      control: ctl ? ctl.base.v : 0, controlEach: !!ctl && !ctl.first_only, slices: r.slices ? r.slices.v : null, zeroCd: !!r.zero_cd, precast: !!r.precast, post: r.post, fr, fx, shape: r.shape.v ? mkShape(r.shape.v) : null, geo: new Map() };
    M.skills[id].single = !!r.single; M.skills[id].ballR = r.ball_r ? r.ball_r.v : 0; if (r.leap && M.skills[id].shape) { M.skills[id].shape.leap = true; M.skills[id].shape.anchor = 0; } M.skills[id].kit = skillKit(M, r.kit, rank); M.skills[id].fr2 = M.skills[id].kit.second * rc(cv, rank, "SkillAttack1"); M.skills[id].fx2 = M.fixedBase * rc(cv, rank, "SkillFixedAttack1") * M.skills[id].kit.second;
    M.skills[id].breakV = r.break ? r.break.v : 0;
    M.skills[id].hpBonus = r.hp_bonus ? r.hp_bonus.v : null; M.skills[id].hitF = r.hit_factors ? r.hit_factors.v : null;
    M.skills[id].unitRank = rank; M.skills[id].units = r.units && rules.units ? { ...r.units.v, def: unitDef(M, r.units.v.unit, rank) } : null;
    M.skills[id].summon = r.summon && r.summon.v ? r.summon.v : null;
    M.skills[id].counter = r.counter && r.counter.v ? {
      h: { fr: r.counter.v.factor * rc(r.counter.v.rank_curve, rank, "SkillAttack1"), fx: M.fixedBase * rc(r.counter.v.rank_curve, rank, "SkillFixedAttack1") * r.counter.v.factor, el: EL[r.el.v] ?? EL.None, byDef: !!r.counter.v.by_def },
      r: r.counter.v.area_r || 0, stun: r.counter.v.stun || 0, live: 1,
      chance: r.counter.v.chance ?? 1,
      charges: r.counter.v.charges ?? 99,
      turns: r.counter.v.turns ?? 99,
    } : null;
    if (r.post.some(o => o.op === "buff_next_cast")) M.skills[id].burstMult = r.post.find(o => o.op === "buff_next_cast").mult;
    // new ops: timed stat buff / debuff (status with FightStatusProp) and damage tick (round-start or on-action status)
    M.skills[id].hitsRand = r.hits_rand ? r.hits_rand.v : 0;
    M.skills[id].fallSkip = r.fall_skip ? r.fall_skip.v : 0;
    M.skills[id].buffs = (r.buffs || []).map(b => lacB(mkBuff(b), b, mkHitAt(M, rank)));
    M.skills[id].heal = r.heal ? { byHp: r.heal.by_hp.v * rc(cv, rank, "SkillCureByHp"), fixed: r.heal.fixed.v * rc(cv, rank, "SkillFixedCure") * M.cureBase } : null;     // direct heal (survival variant only)
    M.skills[id].shields = (r.shields || []).map(mkShield);      // shield statuses (survival variant only matters)
    M.skills[id].dots = (r.dots || []).map(d => {
      const f = d.factor.v, cv = d.rank_curve;
      return { id: d.id, turns: Math.min(d.rounds.v < 0 ? 99 : d.rounds.v, d.ticks.v < 0 ? 99 : d.ticks.v), chance: d.chance.v, er: !!d.effect_rate, el: EL[d.el.v], fr: f * rc(cv, rank, "SkillAttack1"), fx: M.fixedBase * rc(cv, rank, "SkillFixedAttack1") * f };
    });
  }
  // charms: stat rows, hit triggers (sorted by order), cast-end triggers, hit modifiers, stat modifiers
  M.charms = {};
  for (const [id, c] of Object.entries(rules.charms)) {
    M.use(c);
    const rank = c.rank.v, row = { id: +id, order: c.order.v, stat: c.stat ? c.stat.v[rank] : null, statMods: c.stat_mods, hitTrig: [], castTrig: [], hitMods: [], kit: c.kit || [], rank, level_group: c.level_group };
    c.triggers.forEach((t, ti) => {
      const T = { key: id + ":" + ti, order: c.order.v, chance: t.chance.v, filterEl: t.filter_el ? EL[t.filter_el.v] : undefined, counter: t.counter ? t.counter.v : 0, crit: !!t.crit, ops: [] };
      for (const o of t.do) {
        if (o.op === "extra_hit" || o.op === "burn") {
          const f = o.factor.v, scaled = o.scaled !== false, cv = o.rank_curve;
          T.ops.push({ op: o.op, phase: o.phase, el: EL[o.el.v], turns: o.turns ? o.turns.v : 0, hp: o.hp_bonus ? o.hp_bonus.v : null,
            fr: scaled ? f * rc(cv, rank, "SkillAttack1") : f, fx: scaled ? M.fixedBase * rc(cv, rank, "SkillFixedAttack1") * f : 0 });
        } else if (o.op === "delay") T.ops.push({ op: "delay", phase: o.phase, frac: o.frac.v, base: o.base.v, skipResil: o.skip_resilient });
        else if (o.op === "knockback") T.ops.push({ op: "knockback", phase: o.phase, chanceFactor: o.chance_factor.v, skipResil: o.skip_resilient });
        else throw new Error("unknown trigger op " + o.op);
      }
      (t.on === "tech_hit" ? row.hitTrig : row.castTrig).push(T);
    });
    for (const m of c.modifiers) {
      if (m.op !== "mult_per_status") throw new Error("unknown modifier " + m.op);
      row.hitMods.push({ per: m.per.v * rc(m.rank_curve, rank, "StatusDmgAddPer"), max: m.max.v, statuses: m.statuses });
    }
    M.charms[id] = row;
  }
  M.healPass = {};       // heal passives (survival variant): when = item text, how much = the heal entity's factors
  if (rules.monster_skills) for (const [id, c] of Object.entries(rules.charms)) {
    if (!c.heals) continue;
    M.use(c);
    M.healPass[id] = c.heals.map(hl => ({ purge: !!hl.purge, on: hl.on.v, n: hl.n ? hl.n.v : 0, every: hl.every ? hl.every.v : 0, cap: hl.cap ? hl.cap.v : 0, start: hl.start ? hl.start.v : 0, lock: hl.lock ? hl.lock.v : 0, below: hl.below ? hl.below.v : 0, mult: hl.mult ? hl.mult.v : 1,
      h: hl.heal ? { byHp: hl.heal.by_hp.v * rc(hl.heal.rank_curve.v, c.rank.v, "SkillCureByHp"), fixed: hl.heal.fixed.v * rc(hl.heal.rank_curve.v, c.rank.v, "SkillFixedCure") * M.cureBase } : null }));
  }
  M.pet = rules.pet; M.use(rules.pet); M.petBase = M.fixedBase; M.use(null);
  // survival (variant rules_surv.json): monster skills hit the player. Absent in every other variant: monsters then only move.
  M.surv = !!rules.monster_skills; M.mskills = {};
  if (M.surv) {
    M.cureCap = { t: rules.cure_softcap.threshold.v, o: rules.cure_softcap.overflow.v };
    M.atkDown = { id: 24278, rounds: 1, max: 1, add: 1, mods: [{ prop: "AttackScale", v: rules.monster_atk_down.v }] };
    for (const [id, r] of Object.entries(rules.monster_skills)) {
      if (r.error) continue;
      const rank = r.rank.v, cv = r.rank_curve.v, f = r.factor.v;
      M.mskills[id] = { id: +id, el: EL[r.el.v] ?? EL.None, mode: r.mode.v, hitsN: r.hits_db.v, falloff: r.falloff.v, slices: r.slices ? r.slices.v : null, fr: f * rc(cv, rank, "SkillAttack1"), fxk: rc(cv, rank, "SkillFixedAttack1") * f,
        shape: r.shape.v ? mkShape(r.shape.v) : null, geo: new Map(),
        buffs: (r.buffs || []).map(mkBuff), knock: r.knock ? r.knock.v : 0, knockP: r.knock ? r.knock_p.v : 0, stance: null };
      const st = r.stance;
      if (st) M.mskills[id].stance = { id: +id, el: EL[st.el.v] ?? EL.None, fr: st.factor.v * rc(st.rank_curve.v, rank, "SkillAttack1"), fxk: rc(st.rank_curve.v, rank, "SkillFixedAttack1") * st.factor.v };
    }
  }
  M.monsterResil = rules.monster_resil || {};      // monster name -> {reset_round, hp_pct, atk_pct}: what the resilience bar does when it breaks (absent in the baseline: the bar never drains)
  M.monsterElem = rules.monster_elem || {};       // monster name -> {element: {v: damage taken multiplier}} from monster passives (absent in the baseline variant)
  for (const [name, st] of Object.entries(data.stages)) {
    const kinds = st.kinds.map(k => {
      const o = { name: k.name, stats: k.stats, move: k.move, body: k.body, prio: k.prio, interval: 100000 / Math.sqrt(Math.max(1, k.stats.Speed)),
        centre: [k.body.reduce((a, c) => a + c[0], 0) / k.body.length, k.body.reduce((a, c) => a + c[1], 0) / k.body.length],
        resil: !!k.stats.Resilience, bar0: k.stats.Resilience || 0,
        rinfo: M.monsterResil[k.name] ? { reset: M.monsterResil[k.name].reset_round.v, hpPct: M.monsterResil[k.name].hp_pct.v, atkPct: M.monsterResil[k.name].atk_pct.v, selfSkill: M.monsterResil[k.name].self_skill || 0 } : null,
        elm: ELN.concat(["None"]).map(n => (M.monsterElem[k.name] && M.monsterElem[k.name][n]) ? M.monsterElem[k.name][n].v : 1),
        skills: k.skills.map(s => ({ id: s.id, cd: s.cd, last0: s.last, near: s.near, shape: M.shapes[s.id], geo: new Map() })) };
      return o;
    });
    M.stages[name] = { name, kinds, units: st.units, level: st.level, fixedMon: M.surv ? (rules.curves["1801"] && rules.curves["1801"][String(st.level)] ? rules.curves["1801"][String(st.level)].SkillFixedAttack1 : 0) : 0 };
  }
  M.playerBody = data.player.body;
  M.playerCentre = [data.player.body.reduce((a, c) => a + c[0], 0) / data.player.body.length, data.player.body.reduce((a, c) => a + c[1], 0) / data.player.body.length];
  M.wave = data.wind_wave;
  return M;
}

// ------------------------------------------------------------------ player context: stats of a charm set, damage tables
function playerStats(M, charms, order) {
  const P = M.data.player, A = Object.assign({}, P.stats);
  for (const c of charms) {
    const row = M.charms[c]; if (!row) continue;
    if (row.stat) for (const [k, v] of Object.entries(row.stat)) A[k] = (A[k] || 0) + v;
    for (const sm of row.statMods) {                     // per_distinct_element
      const rank = M.rules.charms[c].rank.v;
      const per = sm.per.v * M.rc(sm.rank_curve, rank, sm.prop) * ((M.rules.curves["1801"][M.slot][sm.prop] !== undefined) ? M.rules.curves["1801"][M.slot][sm.prop] : 225);
      const els = new Set(order.map(o => M.skills[o].el).filter(e => e !== EL.None));
      A[sm.prop] = (A[sm.prop] || 0) + per * Math.min(sm.max.v, els.size);
    }
  }
  return A;
}

function kindTables(M, A, kind, st) {      // hit_damage for player (attacker) vs this monster kind, split into factors
  const F = M.data.formula, D = kind.stats, g = (o, k) => (o[k] || 0);
  const crit_p = Math.min(1, Math.max(0, .05 + g(A, "CritRatePercent") + g(A, "CritRatePercentValue") / A.BaseCritRatePercentValue - g(D, "CritAvoidPercent") - g(D, "CritAvoidPercentValue") / D.BaseCritAvoidPercentValue));
  const block_p = Math.min(1, Math.max(0, g(D, "BlockPercent") + g(D, "BlockPercentValue") / D.BaseBlockPercentValue - g(A, "BlockAvoidPercent") - g(A, "BlockAvoidPercentValue") / A.BaseBlockAvoidPercentValue));
  const flat = g(A, "DmgAdd") - g(D, "DmgReduce");
  const mel = new Float64Array(6);
  const diff = M.data.player.level - st.level, LO = F.LEVEL_OFFSET, maxLO = Math.max(...Object.values(LO));
  const lk = 1 + (LO[Math.abs(diff)] !== undefined ? LO[Math.abs(diff)] : maxLO);
  const gap = M.data.player.rank_scale - (D.RankScale !== undefined ? D.RankScale : M.data.player.rank_scale);
  const cm = Math.max(F.MIN_CRIT, 1 + g(A, "CritPowerPercent") - g(D, "CritAvoidPercent"));
  const bm = Math.max(F.MIN_BLOCK, 1 + g(D, "BlockValuePercent") - g(A, "BlockAvoidPercent"));
  for (let e = 0; e < 6; e++) {
    let add_, red, ma, mr;
    if (e === 5) {
      add_ = ELN.reduce((s, n) => s + g(A, n + "DamageAdd"), 0) / 5 / D.BaseElementReduce;
      red = ELN.reduce((s, n) => s + g(D, n + "DamageReduce"), 0) / 5 / A.BaseElementAdd;
      ma = Math.max(0, g(A, "KongFuMaster") / D.BaseKongFuResistance); mr = Math.max(0, g(D, "KongFuResistance") / A.BaseKongFuMaster);
    } else {
      const n = ELN[e];
      add_ = g(A, n + "DamageAdd") / D.BaseElementReduce; red = g(D, n + "DamageReduce") / A.BaseElementAdd;
      ma = Math.max(0, g(A, "ElementMaster") / D.BaseElementResistance); mr = Math.max(0, g(D, "ElementResistance") / A.BaseElementMaster);
    }
    let n = (1 + add_ + ma) / (1 + red + mr) / Math.max(1, 1 + g(D, "ProSkillDmgReduceScale")) / Math.max(1, 1 + g(D, "PlayerSkillDmgReduceScale"));   // the second is on monsters only (player attackers)
    n *= (1 + g(A, "DmgAddPercent") + g(A, "MonsterDmgAddScale")) / Math.max(.1, 1 + g(D, "DmgReducePercent") + g(D, "PlayerDmgReduceScale"));
    n = diff > 0 ? n * lk : n / lk;
    n = gap > 0 ? n * (1 + gap) : n / (1 - gap);
    mel[e] = n * (block_p / bm + (1 - block_p) * (1 + crit_p * (cm - 1))) * (kind.elm ? kind.elm[e] : 1);
  }
  const ec = base => Math.min(1, base * (1 + g(A, "EffectRate") / A.BaseEffectRate) / Math.max(.1, 1 + g(D, "EffectDodge") / D.BaseEffectDodge));
  if (D.CookFinalWaterDmgReducePercent) mel[EL.Water] /= Math.max(.1, 1 + D.CookFinalWaterDmgReducePercent);      // Cold
  const cp = g(A, "CritPower"), pc = (1 - block_p) * crit_p;          // flat crit points, as their expected value (mel holds the average of block, crit and plain hits)
  return { den: A.Attack / (A.Attack + D.Defence), mel, flat: cp ? flat + pc * cm * cp / (block_p / bm + (1 - block_p) * (1 + crit_p * (cm - 1))) : flat, atk: A.Attack, def: A.Defence, foeDef: D.Defence, spd: A.Speed, foeSpd: D.Speed, pc, ec };
}

// damage tables of a MONSTER attacker (stats A) against the player (stats D = player stats with charms / buffs): the same formula as kindTables with the roles swapped.
// NOT verified against the game (the forward direction was checked against 2 in-game hits).
function inTables(M, A, D, st) {
  const F = M.data.formula, P = M.data.player, g = (o, k) => (o[k] || 0);
  const crit_p = Math.min(1, Math.max(0, .05 + g(A, "CritRatePercent") + g(A, "CritRatePercentValue") / A.BaseCritRatePercentValue - g(D, "CritAvoidPercent") - g(D, "CritAvoidPercentValue") / D.BaseCritAvoidPercentValue));
  const block_p = Math.min(1, Math.max(0, g(D, "BlockPercent") + g(D, "BlockPercentValue") / D.BaseBlockPercentValue - g(A, "BlockAvoidPercent") - g(A, "BlockAvoidPercentValue") / A.BaseBlockAvoidPercentValue));
  const flat = g(A, "DmgAdd") - g(D, "DmgReduce");
  const mel = new Float64Array(6);
  const diff = st.level - P.level, LO = F.LEVEL_OFFSET, maxLO = Math.max(...Object.values(LO));
  const lk = 1 + (LO[Math.abs(diff)] !== undefined ? LO[Math.abs(diff)] : maxLO);
  const gap = (A.RankScale !== undefined ? A.RankScale : P.rank_scale) - P.rank_scale;
  const cm = Math.max(F.MIN_CRIT, 1 + g(A, "CritPowerPercent") - g(D, "CritAvoidPercent"));
  const bm = Math.max(F.MIN_BLOCK, 1 + g(D, "BlockValuePercent") - g(A, "BlockAvoidPercent"));
  for (let e = 0; e < 6; e++) {
    let add_, red, ma, mr;
    if (e === 5) {
      add_ = ELN.reduce((s, n) => s + g(A, n + "DamageAdd"), 0) / 5 / D.BaseElementReduce;
      red = ELN.reduce((s, n) => s + g(D, n + "DamageReduce"), 0) / 5 / A.BaseElementAdd;
      ma = Math.max(0, g(A, "KongFuMaster") / D.BaseKongFuResistance); mr = Math.max(0, g(D, "KongFuResistance") / A.BaseKongFuMaster);
    } else {
      const n = ELN[e];
      add_ = g(A, n + "DamageAdd") / D.BaseElementReduce; red = g(D, n + "DamageReduce") / A.BaseElementAdd;
      ma = Math.max(0, g(A, "ElementMaster") / D.BaseElementResistance); mr = Math.max(0, g(D, "ElementResistance") / A.BaseElementMaster);
    }
    let n = (1 + add_ + ma) / (1 + red + mr);
    n *= (1 + g(A, "DmgAddPercent") + g(A, "PlayerDmgAddScale")) / Math.max(.1, 1 + g(D, "DmgReducePercent") + g(D, "MonsterDmgReduceScale"));
    n = diff > 0 ? n * lk : n / lk;
    n = gap > 0 ? n * (1 + gap) : n / (1 - gap);
    mel[e] = n * (block_p / bm + (1 - block_p) * (1 + crit_p * (cm - 1)));
  }
  const bv = g(D, "BlockFlat") + g(D, "BlockValue");
  return { den: A.Attack / (A.Attack + D.Defence), mel, flat: bv ? flat - block_p * bv : flat, atk: A.Attack, block: block_p };      // BlockFlat: fixed block points of a status or Charm, as their expected value
}
function inTabOf(F, g) {          // tables of monster g (with its statuses) against the player (with its statuses); cached
  const me = F.me, key = "in|" + me.bsig + "|" + g.bsig + "|" + F.st.name + "|" + g.uk;
  let t = F.ctx.btabs.get(key);
  if (!t) {
    const D = me.bsig ? applyStats(F.ctx.A, foldMods(me.buffs)) : F.ctx.A;
    const A = g.bsig ? applyStats(g.kind.stats, foldMods(g.buffs)) : g.kind.stats;
    t = inTables(F.M, A, D, F.st); F.ctx.btabs.set(key, t);
  }
  return t;
}

function makeCtx(M, charms, order) {
  const P = M.data.player;
  const A = playerStats(M, charms, order);
  const rows = charms.map(c => M.charms[c]).filter(Boolean);
  const hitTrig = [].concat(...rows.map(r => r.hitTrig)).sort((a, b) => a.order - b.order);
  const castTrig = [].concat(...rows.map(r => r.castTrig)).sort((a, b) => a.order - b.order);
  const hitMods = [].concat(...rows.map(r => r.hitMods));
  const K = emptyKit(); for (const r of rows) { M.use(r); addKit(M, K, r.kit, r.rank); } M.use(null);      // charm kits are built here, each on its own curve
  for (const s of K.stats) A[s.prop] = (A[s.prop] || 0) + s.v;
  const knock = hitTrig.filter(t => t.ops.some(o => o.op === "knockback"));
  return { A, interval: 100000 / Math.sqrt(Math.max(1, A.Speed)), hitTrig, castTrig, hitMods, K, knock, stage: new Map(), btabs: new Map(), FL: M.data.formula.FIXED_LIMIT, P };
}
function getCtx(M, charms, order) {
  const P = M.data.player;
  const harmony = charms.some(c => M.charms[c] && M.charms[c].statMods.length);
  const key = charms.slice().sort().join(",") + (harmony ? "|" + new Set(order.map(o => M.skills[o].el).filter(e => e !== EL.None)).size : "");
  let c = M.ctxCache.get(key);
  if (!c) { c = makeCtx(M, charms, order); M.ctxCache.set(key, c); }
  return c;
}

// ------------------------------------------------------------------ geometry (per skill shape, unit body centre, facing)
function geometry(unit, s) {
  const key = unit.face;                       // geo cache lives on the (kind, skill) pair; centre is fixed per kind
  let g = s.geo.get(key);
  if (g) return g;
  const sh = s.shape, cx0 = unit.centre[0], cy0 = unit.centre[1];
  const C = sh.range.length, cells = new Int32Array(C * 2), same = new Uint8Array(C);
  let K, NP = 0, OFF, PICK = null;
  if (sh.waves) { NP = sh.pick.length; K = sh.areas[0].length; OFF = new Int32Array(C * NP * K * 2); PICK = new Int32Array(C * NP * 2); }
  else { K = sh.areas.reduce((a, b) => a + b.length, 0); OFF = new Int32Array(C * K * 2); }
  let R = 0;
  for (let c = 0; c < C; c++) {
    const [x, y] = sh.range[c]; cells[2 * c] = x; cells[2 * c + 1] = y;
    const d = facingIdx(x - cx0, y - cy0, unit.face);
    same[c] = d !== unit.face ? 1 : 0;
    if (sh.waves) {
      for (let j = 0; j < NP; j++) {
        rotate(sh.pick[j][0], sh.pick[j][1], d, 0, 0);
        const px = x + RX, py = y + RY;
        PICK[(c * NP + j) * 2] = px; PICK[(c * NP + j) * 2 + 1] = py;
        for (let k = 0; k < K; k++) {
          const ox = px + sh.areas[0][k][0], oy = py + sh.areas[0][k][1], o = ((c * NP + j) * K + k) * 2;
          OFF[o] = ox; OFF[o + 1] = oy; R = Math.max(R, Math.abs(ox) + Math.abs(oy));
        }
      }
    } else {
      let k = 0;
      for (const area of sh.areas) for (const cell of area) {
        if (sh.anchor === 0 && s.id !== 14074) { rotate(cell[0], cell[1], d, 0, 0); RX += x; RY += y; }
        else rotate(cell[0], cell[1], d, cx0, cy0);
        const o = (c * K + k) * 2; OFF[o] = RX; OFF[o + 1] = RY; R = Math.max(R, Math.abs(RX) + Math.abs(RY)); k++;
      }
    }
  }
  g = { C, cells, same, OFF, K, NP, PICK, R };
  s.geo.set(key, g);
  return g;
}

// ------------------------------------------------------------------ grid helpers
let GEN = 0;
const takenG = new Int32Array(GN), enemyG = new Int32Array(GN), seenG = new Int32Array(GN);
const Mval = new Uint32Array(GN);
const idx = (x, y) => (x + PAD) * GH + y + PAD;
const DX = [0, 0, -1, 1], DY = [1, -1, 0, 0];

// reach buffers
let RPX = new Int32Array(512), RPY = new Int32Array(512), RST = new Int32Array(512), RN = 0;
let BX = new Int32Array(512), BY = new Int32Array(512), BS = new Int32Array(512), BN = 0;

// a monster that has died: not a target, and its squares are free
const corpse = (M, u) => M.surv && u.side !== 0 && u.hp <= 0;
const cleared = F => !F.units.some(u => u.side !== 0 && !u.gone && u.hp > 0);

function reachable(M, g, units, budget) {
  const gen = ++GEN, gr = M.ground, body = g.kind.body, nb = body.length;
  for (const o of units) if (o !== g && !corpse(M, o)) {
    const b = o.kind.body;
    for (let i = 0; i < b.length; i++) { const k = idx(o.x + b[i][0], o.y + b[i][1]); takenG[k] = gen; if (o.side !== g.side) enemyG[k] = gen; }
  }
  BN = 0;
  BX[0] = g.x; BY[0] = g.y; BS[0] = 0; BN = 1; seenG[idx(g.x, g.y)] = gen;
  let fs = 0, fe = 1;
  for (let n = 1; n <= budget; n++) {
    const ne = BN;
    for (let f = fs; f < fe; f++) {
      const px = BX[f], py = BY[f];
      for (let d = 0; d < 4; d++) {
        const qx = px + DX[d], qy = py + DY[d], qi = idx(qx, qy);
        if (seenG[qi] === gen) continue;
        let ok = true;
        for (let i = 0; i < nb; i++) { const ci = idx(qx + body[i][0], qy + body[i][1]); if (!gr[ci] || enemyG[ci] === gen) { ok = false; break; } }
        if (!ok) continue;
        seenG[qi] = gen;
        if (BN >= BX.length) { const nx = new Int32Array(BN * 2); nx.set(BX); BX = nx; const ny = new Int32Array(BN * 2); ny.set(BY); BY = ny; const ns = new Int32Array(BN * 2); ns.set(BS); BS = ns; }
        BX[BN] = qx; BY[BN] = qy; BS[BN] = n; BN++;
      }
    }
    fs = fe; fe = BN;
    if (ne === BN) break;
  }
  if (RPX.length < BN) { RPX = new Int32Array(BN * 2); RPY = new Int32Array(BN * 2); RST = new Int32Array(BN * 2); }
  RN = 0;
  for (let i = 0; i < BN; i++) {
    let free = true;
    for (let j = 0; j < nb; j++) if (takenG[idx(BX[i] + body[j][0], BY[i] + body[j][1])] === gen) { free = false; break; }
    if (free) { RPX[RN] = BX[i]; RPY[RN] = BY[i]; RST[RN] = BS[i]; RN++; }
  }
}

function approach(M, g, units, budget) {
  reachable(M, g, units, budget);
  let bd = 1e9, bn = 0, bx = g.x, by = g.y, found = false;
  const body = g.kind.body;
  for (let i = 0; i < RN; i++) {
    let d = 1e9;
    for (const o of units) if (o.side !== g.side && !o.hid && !corpse(M, o)) {
      const ob = o.kind.body;
      for (let a = 0; a < body.length; a++) { const x = RPX[i] + body[a][0], y = RPY[i] + body[a][1];
        for (let b = 0; b < ob.length; b++) { const v = Math.abs(x - o.x - ob[b][0]) + Math.abs(y - o.y - ob[b][1]); if (v < d) d = v; } }
    }
    const n = RST[i], px = RPX[i], py = RPY[i];
    if (!found || d < bd || (d === bd && (n < bn || (n === bn && (px < bx || (px === bx && py < by)))))) { found = true; bd = d; bn = n; bx = px; by = py; }
  }
  return found ? [bx, by] : null;
}

// ------------------------------------------------------------------ the chooser (fastchoose.choose_fast)
let CP = new Int32Array(1 << 14), CC = new Int32Array(1 << 14), CH = new Uint32Array(1 << 14), CV = new Float64Array(1 << 14);
const popcount = v => { v = v - ((v >>> 1) & 0x55555555); v = (v & 0x33333333) + ((v >>> 2) & 0x33333333); return (((v + (v >>> 4)) & 0x0F0F0F0F) * 0x01010101) >>> 24; };
const touched = [];
// result: sets CHOSEN = {pos index, cell index, n ties}; tieOut (optional array) receives all ties as [px,py,cx,cy]
export function choose(M, g, s, units, budget, prioId, rng, tieOut) {
  const geo = geometry(g, s), gx = g.x, gy = g.y, lim = budget + geo.R;
  let near = false;
  const foes = [];
  for (const o of units) if (o.side !== g.side && !o.hid && !corpse(M, o)) foes.push(o);
  for (const o of foes) { for (const c of o.kind.body) if (Math.abs(o.x + c[0] - gx) + Math.abs(o.y + c[1] - gy) <= lim) { near = true; break; } if (near) break; }
  if (!near) return null;
  reachable(M, g, units, budget);
  const PN = RN, leap = s.shape.leap; if (!PN) return null;
  const C = geo.C, OFF = geo.OFF, cells = geo.cells, K = geo.K, NP = geo.NP, PICK = geo.PICK, gr = M.ground;
  // foe occupancy bitmask grid
  for (let i = 0; i < foes.length; i++) { const o = foes[i], b = o.kind.body, bit = (1 << i) >>> 0;
    for (let j = 0; j < b.length; j++) { const k = idx(o.x + b[j][0], o.y + b[j][1]); Mval[k] |= bit; touched.push(k); } }
  if (CP.length < PN * C) { const n = Math.max(PN * C, CP.length * 2); CP = new Int32Array(n); CC = new Int32Array(n); CH = new Uint32Array(n); CV = new Float64Array(n); }
  let nc = 0;
  for (let pi = 0; pi < PN; pi++) {
    const px = RPX[pi] + PAD, py = RPY[pi] + PAD;
    for (let c = 0; c < C; c++) {
      const ci = idx(RPX[pi] + cells[2 * c], RPY[pi] + cells[2 * c + 1]); if (!gr[ci] || (leap && takenG[ci] === GEN)) continue;
      let hit = 0;
      if (NP) {
        for (let j = 0; j < NP; j++) {
          const q = (c * NP + j) * 2;
          if (!Mval[(px + PICK[q]) * GH + py + PICK[q + 1]]) continue;
          for (let k = 0; k < K; k++) { const o = (q * K / 2 + k) * 2; hit |= Mval[(px + OFF[o]) * GH + py + OFF[o + 1]]; }
        }
      } else {
        for (let k = 0; k < K; k++) { const o = (c * K + k) * 2; hit |= Mval[(px + OFF[o]) * GH + py + OFF[o + 1]]; }
      }
      if (hit) { CP[nc] = pi; CC[nc] = c; CH[nc] = hit; nc++; }
    }
  }
  let result = null;
  if (nc) {
    const rules = M.prio[prioId] || [];
    let mark = 0; if (g.side === 0) for (let i = 0; i < foes.length; i++) if (foes[i].hex || foes[i].link) mark |= 1 << i;          // Sinseal: the marked enemy is attacked first; so is a Decoy Clone
    if (mark) { let w = 0; for (let i = 0; i < nc; i++) if (CH[i] & mark) { CP[w] = CP[i]; CC[w] = CC[i]; CH[w] = CH[i]; w++; } if (w) nc = w; }
    let cand = nc;                                           // candidates are CP/CC/CH[0..cand) (compacted in place)
    const narrow = (valFn) => {
      let mn = Infinity;
      for (let i = 0; i < cand; i++) { const v = (CV[i] = valFn(i)); if (v < mn) mn = v; }
      let w = 0;
      for (let i = 0; i < cand; i++) if (CV[i] === mn) { CP[w] = CP[i]; CC[w] = CC[i]; CH[w] = CH[i]; w++; }
      cand = w;
    };
    const saferMin = new Map(), saferSum = new Map();
    const safer = pi => {
      if (saferMin.has(pi)) return;
      let mn = 1e9, sum = 0;
      for (const o of foes) {
        let gp = 1e9;
        for (const m of g.kind.body) { const x = RPX[pi] + m[0], y = RPY[pi] + m[1];
          for (const fc of o.kind.body) { const d = Math.abs(x - o.x - fc[0]) + Math.abs(y - o.y - fc[1]); if (d < gp) gp = d; } }
        if (gp < mn) mn = gp; sum += gp;
      }
      saferMin.set(pi, -mn); saferSum.set(pi, -sum);
    };
    for (const rule of rules) {
      if (cand === 1) break;
      switch (rule) {
        case R_MORE_HIT: narrow(i => -popcount(CH[i])); break;
        case R_MORE_HIT_STATUS: break;      // MoreHitStatusCount: the client only holds the name (which statuses count is not in it), so the rule decides nothing here. Same in rules_engine.rs.
        case R_SAFER: case R_STAY_AWAY: narrow(i => { safer(CP[i]); return saferMin.get(CP[i]); }); narrow(i => saferSum.get(CP[i])); break;
        case R_MOVE: narrow(i => RST[CP[i]]); break;
        case R_TDIST: narrow(i => { const tx = RPX[CP[i]] + cells[2 * CC[i]], ty = RPY[CP[i]] + cells[2 * CC[i] + 1]; let d = 1e9;
          for (const b of g.kind.body) { const v = Math.abs(tx - g.x - b[0]) + Math.abs(ty - g.y - b[1]); if (v < d) d = v; } return d; }); break;
        case R_LOWHP: narrow(i => { let h = Infinity; const m = CH[i]; for (let b = 0; b < foes.length; b++) if ((m >>> b) & 1) if (foes[b].hp < h) h = foes[b].hp; return h; }); break;
        case R_ENEMYPOS:
          narrow(i => { const tx = RPX[CP[i]] + cells[2 * CC[i]], ty = RPY[CP[i]] + cells[2 * CC[i] + 1]; let d = 1e9;
            for (const b of g.kind.body) { const v = Math.abs(tx - RPX[CP[i]] - b[0]) + Math.abs(ty - RPY[CP[i]] - b[1]); if (v < d) d = v; } return d; });
          narrow(i => geo.same[CC[i]]); break;
        case R_PRIOR_TARGET: narrow(i => Mval[idx(RPX[CP[i]] + cells[2 * CC[i]], RPY[CP[i]] + cells[2 * CC[i] + 1])] === 0 ? 1 : 0); break;
      }
    }
    if (cand > 1) narrow(i => RST[CP[i]]);
    else if (cand === 1) { /* done */ }
    if (tieOut) for (let i = 0; i < cand; i++) tieOut.push([RPX[CP[i]], RPY[CP[i]], cells[2 * CC[i]], cells[2 * CC[i] + 1]]);
    const pick = cand > 1 ? Math.floor(rng.random() * cand) : 0;
    result = { x: RPX[CP[pick]], y: RPY[CP[pick]], steps: RST[CP[pick]], cx: cells[2 * CC[pick]], cy: cells[2 * CC[pick] + 1], nties: cand };
  }
  for (const k of touched) Mval[k] = 0; touched.length = 0;
  return result;
}

// ------------------------------------------------------------------ fight
function makeUnit(kind, side, x, y, face, interval) {
  return { kind, side, x, y, face, t: interval, interval, round: 0, hp: kind.stats ? kind.stats.MaxHp : 1e9, ctrl_p: 0, ctrl_acc: 0, burn: null, skills: null,
    dots: [], buffs: [], shields: [], sigil: 0, bsig: "", vuln: 1, dmgMult: 1, resil: !!kind.resil, bar: kind.bar0 || 0, rLeft: 0, mvAdd: 0, mvPct: 0, fin: 0, nextVul: 0, hex: null, zeal: null, hurtMe: 0, own: null, hid: false, gone: false, tauntBy: null, etch: 0, link: null, mx: 0 };
}

const MON_ID_NEAR = "MonsterNearAiPriorityId";

export function newFight(M, order, charms, stageName) {
  const D = M.data, st = M.stages[stageName], ctx = getCtx(M, charms, order);
  const meKind = { body: M.playerBody, centre: M.playerCentre, move: D.player.move, stats: null };
  const me = makeUnit(meKind, 0, D.player.pos[0], D.player.pos[1], faceOf(D.player.face[0], D.player.face[1]), ctx.interval);
  me.skills = order.map(id => { const sk = M.skills[id]; return { id, sk, cd: sk.cd, last: sk.zeroCd ? -sk.cd : 0, casts: 0, shape: sk.shape, geo: sk.geo, near: false, el: sk.el }; });
  me.centre = M.playerCentre; me.burst = 0; me.counters = {}; me.petUses = {}; me.unsupported = 0; me.dealt = 0; me.summons = []; me.counterState = null; me.kcnt = ctx.K.counters.map(() => 0); me.burstOn = ctx.K.lowHp.map(() => false); me.cel = ctx.K.chargeEl.map(() => 0); me.low = ctx.K.lowHp.map(() => false); me.hadShield = false; me.charge = Math.min(ctx.K.chargeCap, ctx.K.chargeStart); me.spent = 0; me.prio = [D.ai.PlayerAiPriorityId, D.ai.PlayerLastAiPriorityId];
  let tabs = ctx.stage.get(stageName);
  if (!tabs) { tabs = st.kinds.map(k => kindTables(M, ctx.A, k, st)); ctx.stage.set(stageName, tabs); }
  const units = [me];
  for (const u of st.units) {
    const kind = st.kinds[u.kind];
    const m = makeUnit(kind, 1, u.pos[0], u.pos[1], faceOf(u.face[0], u.face[1]), kind.interval);
    m.skills = kind.skills.map(s => ({ id: s.id, cd: s.cd, last: s.last0, shape: s.shape, geo: s.geo, near: s.near }));
    m.centre = kind.centre; m.tab = tabs[u.kind]; m.prio = kind.prio; m.move = kind.move; m.uk = u.kind;
    units.push(m);
  }
  me.move = D.player.move; me.orbs = []; me.orbMore = 0; me.crown = 1; me.mx = ctx.A.MaxHp; me.ward = null; me.guard = 0; me.firstUnit = false;
  const ons = [...ctx.K.on], mods = [...ctx.K.mods], reds = [...ctx.K.reds];
  for (const s of me.skills) { ons.push(...s.sk.kit.on); mods.push(...s.sk.kit.mods); reds.push(...s.sk.kit.reds); }
  me.onSt = ons.map(() => ({ cnt: 0, used: 0, acc: 0 })); me.fire = new Map(); me.mines = []; me.marks = []; me.stored = 0; me.fcnt = 0; me.energy = 0; me.fnext = 0; me.shadow = false; me.shadowDone = false; me.deaths = 0; me.fiendDone = false; me.nextCast = null; me.totem = null; me.anchor = ctx.K.anchor ? ctx.K.anchor.n : 0; me.frosted = false; me.surged = 0; me.immo = 0; me.phoenix = false;
  let hl = null;
  if (M.surv) {
    me.hp = ctx.A.MaxHp;
    hl = { charge: [], start: [], idle: [], lock: [], light: [], lethal: [], potion: null };
    let mod = null;
    for (const c of charms) for (const e of M.healPass[c] || []) {
      if (e.on === "turn_start") hl.start.push(e); else if (e.on === "turn_end_idle") hl.idle.push(e);
      else if (e.on === "turn_end_lock") hl.lock.push({ e, until: 0 }); else if (e.on === "light_casts") hl.light.push({ e, cnt: 0 });
      else if (e.on === "lethal") hl.lethal.push({ e, used: false }); else if (e.on === "charge_spent") hl.charge.push(e);
      else if (e.on === "potion") hl.potion = { h: e.h, count: e.start, every: e.every, cap: e.cap, below: e.below, mult: 1, t: 0 };
      else if (e.on === "potion_mod") mod = e;
    }
    if (hl.potion && mod) { hl.potion.every = mod.every; hl.potion.mult = mod.mult; }
  }
  return { M, ctx, me, units, st, taken: 0, dead: false, hl, ons, mods, reds, by: null, nUnits: 0, strikeVul: 0, castFlat: 0, myTurn: false, inStance: false, now: 0 };
}

function baseDmg(ctx, tab, fr, fx, el, xf = 0, basis = tab.atk, den = tab.den) {      // xf: extra flat points of a conditional effect; basis: what the factor multiplies (ATK unless the skill says DEF / shield strength)
  const n0 = (basis * fr + fx) * den;
  return (n0 + Math.max(-ctx.FL * n0, (tab.flat + xf) * fr)) * tab.mel[el];
}

// ---- timed stat buffs / debuffs (new ops). A status = {b (row), left, stacks}. Self statuses change the player's stats, enemy statuses the monster's.
const SCALE = { AttackScale: "Attack", SpeedScale: "Speed", DefenceScale: "Defence", MaxHpScale: "MaxHp" };
function foldMods(list) {         // -> { add: {prop: sum}, sig }
  const add = {};
  for (const st of list) for (const m of st.b.mods) add[m.prop] = (add[m.prop] || 0) + m.v * st.stacks;
  return add;
}
function applyStats(stats, add, skipDmg) {   // copy of stats with scale props multiplied and additive props summed
  const o = Object.assign({}, stats);
  for (const [p, v] of Object.entries(add)) if (SCALE[p]) o[SCALE[p]] = o[SCALE[p]] * (1 + v);      // scales first: fixed points are added to the scaled stat (BattleFormulaHandler.HandleFixedProps)
  for (const [p, v] of Object.entries(add)) {
    if (SCALE[p] || p === "StatusDmgAddPer" || p === "StatusDmgVulnerablePer" || p === "StatusDmgReducePer" || p === "SuckHpByDamage") continue;
    o[p] = (o[p] || 0) + v;
  }
  return o;
}
function refreshSide(F, u) {      // recompute signature, damage multiplier and turn interval of a unit after its statuses changed
  const add = foldMods(u.buffs), keys = Object.keys(add).sort();
  u.bsig = keys.map(k => k + "=" + add[k]).join(",");
  u.dmgMult = 1 + (add.StatusDmgAddPer || 0); if (u === F.me && F.suppression) u.dmgMult *= F.suppression; u.vuln = 1 + (add.StatusDmgVulnerablePer || 0);
  u.pvul = add.StatusDmgVulnerablePerPhysical || 0;          // Vulnerability to Physical damage only
  u.red = add.StatusDmgReducePer || 0; u.lifesteal = Math.max(0, add.SuckHpByDamage || 0);
  u.mvAdd = add.MoveDist || 0; u.mvPct = add.MoveDistPercent || 0; u.fin = add.FinalDamageReducePercent || 0;
  if (u === F.me) { const mx = u.bsig ? applyStats(F.ctx.A, add).MaxHp : F.ctx.A.MaxHp; if (mx !== u.mx) { if (F.M.surv && u.hp > 0) u.hp = Math.min(mx, u.hp + Math.max(0, mx - u.mx)); u.mx = mx; } }          // more max HP also fills HP by as much (assumed)
  if (u === F.me) u.interval = u.bsig ? 100000 / Math.sqrt(Math.max(1, applyStats(F.ctx.A, add).Speed)) : F.ctx.interval;
  else u.interval = u.bsig ? 100000 / Math.sqrt(Math.max(1, applyStats(u.kind.stats, add).Speed)) : u.kind.interval;
}
function tabOf(F, d) {            // damage tables of player (with its buffs) against unit d (with its debuffs)
  const me = F.me;
  if (!me.bsig && !d.bsig) return d.tab;
  const key = me.bsig + "|" + d.bsig + "|" + F.st.name + "|" + d.uk;
  let t = F.ctx.btabs.get(key);
  if (!t) {
    const A2 = me.bsig ? applyStats(F.ctx.A, foldMods(me.buffs)) : F.ctx.A;
    const k2 = d.bsig ? { stats: applyStats(d.kind.stats, foldMods(d.buffs)), elm: d.kind.elm } : d.kind;
    t = kindTables(F.M, A2, k2, F.st); F.ctx.btabs.set(key, t);
  }
  return t;
}
function addStatus(F, u, b) {     // apply one buff row to unit u (refresh duration, add stacks up to the cap)
  const cur = u.buffs.find(s => s.b.id === b.id);
  if (cur) { cur.left = b.rounds; cur.stacks = Math.min(b.max, cur.stacks + b.add); }
  else u.buffs.push({ b, left: b.rounds, stacks: Math.min(b.max, b.add) });
  refreshSide(F, u);
}
const moveOf = u => u.buffs.some(s => s.b.root) ? 0 : Math.max(0, Math.trunc((u.move + u.mvAdd) * (1 + u.mvPct)));
function endTurn(F, u) {          // statuses count down at the end of the holder's turn (RoundUpdateTiming End); -1 = until the fight ends
  if (u.hex && --u.hex.left <= 0) { const h = u.hex; u.hex = null; if (h.acc > 0) dealt(F, u, h.acc * h.def.frac, true); }          // Hex Mark ends: a share of the damage it saw, as True damage
  if (u.shields.length) {
    for (const s of u.shields) if (s.left > 0) { s.left--; if (s.left === 0 && s.back && u.hp > 0) u.hp = Math.min(u.mx, u.hp + s.amount); }
    u.shields = u.shields.filter(s => s.left !== 0); if (u === F.me) shieldSync(F);
  }
  if (!u.buffs.length) return;
  let ch = false;
  for (const s of u.buffs) if (s.left > 0) { s.left--; }
  const n = u.buffs.length; u.buffs = u.buffs.filter(s => s.left !== 0); ch = u.buffs.length !== n;
  if (ch) refreshSide(F, u);
}

// ---- kit helpers
function dealt(F, d, dmg, tru = false) {       // damage to an enemy; the blow that brings it to 0 counts as a kill
  if (d.link) {          // Clone: what it loses, the enemy it is tied to loses too, as True damage
    const lost = Math.min(dmg, Math.max(0, d.hp)); d.hp -= dmg; if (d.hp <= 0) park(d);
    if (lost > 0 && d.link.hp > 0) dealt(F, d.link, lost, true); return;
  }
  const was = d.hp; d.hp -= dmg;
  F.me.dealt += F.M.surv && d.side !== 0 ? Math.min(dmg, Math.max(0, was)) : dmg;          // overkill is not counted (facts B024)
  if (d.hex && !tru) d.hex.acc += Math.min(dmg, Math.max(0, was));
  if (was > 0 && d.hp <= 0 && F.by) { emit(F, "unit_kill", d, -1, false, 0); return; }
  if (was > 0 && d.hp <= 0) {
    for (const b of F.ctx.K.kill) addStatus(F, F.me, b);
    if (F.ctx.K.crown && !hasSt(F.me, F.ctx.K.crown.b.id)) F.me.crown--;
    emit(F, "kill", d, -1, false, -d.hp);
  }
}
const hasSt = (u, id) => u.buffs.some(s => s.b.id === id);
// more damage for every share of max HP the target has lost (TbEntityProp SkillTargetReduceHpPer / SkillDmgUnitAddPer / SkillDmgMaxAddPer)
const hpBonus = (d, h) => Math.min(h.max, Math.max(0, Math.floor((1 - d.hp / d.kind.stats.MaxHp) / h.unit + 1e-9)) * h.per);
function debuffN(d) {             // expected number of different debuffs and ailments on enemy d
  const ids = new Set(); for (const s of d.buffs) if (s.b.debuff) ids.add(s.b.id);
  let n = ids.size + d.ctrl_p + (d.burn && d.burn.turns > 0 ? d.burn.pr : 0) + (d.nextVul > 0 ? 1 : 0) + (d.hex ? 1 : 0) + (d.zeal ? 1 : 0);
  for (const t of d.dots) if (t.turns > 0) n += t.pr;
  return n;
}
function condK(F, m, d, el) {     // how much of a conditional bonus counts now (0 = condition not met)
  const me = F.me;
  if (m.single && !F.single) return 0;
  if (m.el >= 0 && m.el !== el) return 0;
  if (m.need && !hasSt(me, m.need)) return 0;
  if (m.ownTurn && !F.myTurn) return 0;          // Spirit in Fire: only during the caster's own turn
  if (m.foeDeb && !(debuffN(d) > 0)) return 0;          // Aberrancy: the attacker carries an ailment or debuff
  if (m.above > 0 && !(d.hp > m.above * d.kind.stats.MaxHp)) return 0;
  if (m.nearR > 0 && foesNear(F, me, m.nearR).length > m.nearMax) return 0;
  if (m.overR > 0 && !(foesNear(F, me, m.overR).length > m.overN)) return 0;
  let k = 1;
  if (m.ownMax > 0) k *= Math.min(m.ownMax, new Set(me.buffs.filter(s => s.b.debuff).map(s => s.b.id)).size);          // Blight Armor: per kind of debuff on the caster
  if (m.lostU > 0) k *= Math.min(m.lostMax, Math.floor((1 - d.hp / d.kind.stats.MaxHp) / m.lostU + 1e-9));
  if (m.orbs > 0) k *= Math.min(m.orbs, me.orbs.length);
  if (m.typeMax > 0) k *= 1 + m.typePer * Math.min(m.typeMax, debuffN(d));
  return k;
}
// ---- events: every "on" row that listens for ev runs its actions. d = the enemy concerned (or null), dmg = the damage (kill: the overkill)
// Rows whose actions are only hits, heals or time shifts are weighted with their chance; everything else draws.
function emit(F, ev, d, el, single, dmg, pc = 1, w0 = 1) {
  const me = F.me;
  for (let i = 0; i < F.ons.length; i++) {
    const E = F.ons[i], st = me.onSt[i]; if (E.ev !== ev) continue;
    if (E.el >= 0 && E.el !== el) continue;
    if (E.single && !single) continue;
    if (E.need && !hasSt(me, E.need)) continue;
    if (E.no && hasSt(me, E.no)) continue;
    if (E.r > 0 && d && gap(me, d) > E.r) continue;
    if (ev === "enter" && !E.moving && F.wasGap <= E.r) continue;
    if (E.every > 0) { if (++st.cnt < E.every) continue; st.cnt = 0; }
    if (E.lim > 0 && st.used >= E.lim) continue;
    let p = E.er && d ? tabOf(F, d).ec(E.p) : E.p; if (E.sure && d && (hasSt(d, E.sure) || (E.sure2 && hasSt(d, E.sure2)))) p = 1; if (E.crit) p *= pc; p *= w0;
    if (!E.w) { if (p < 1 && F.rng.random() >= p) continue; p = 1; }
    if (p <= 0) continue;
    st.used++;
    for (const a of E.acts) act(F, a, d, p, dmg, 1);
  }
}
function gapSq(a, b) { let d = 1e9; for (const c of a.kind.body) for (const e of b.kind.body) { const v = Math.max(Math.abs(a.x + c[0] - b.x - e[0]), Math.abs(a.y + c[1] - b.y - e[1])); if (v < d) d = v; } return d; }
const foesSq = (F, c, r) => F.units.filter(o => o.side !== F.me.side && o.hp > 0 && (o === c || gapSq(o, c) <= r));
function act(F, a, d, w, dmg, stacks) {
  const me = F.me;
  switch (a.k) {
    case "buff":
      if (a.who === "near") { for (const o of foesNear(F, me, a.r)) for (let i = 0; i < a.n; i++) applyBuffRow(F, o, a.b, F.rng); }
      else { const u = a.who === "self" ? me : d; if (u) for (let i = 0; i < a.n; i++) applyBuffRow(F, u, a.b, F.rng); }
      break;
    case "hit": {
      let c = a.at ? me : d; if (!c) break;
      if (a.pick > 0) { const l = foesNear(F, c, a.pick).filter(o => o !== c); if (!l.length) break; c = l[F.rng.int(l.length)]; }
      const tg = a.r > 0 ? (a.sq ? foesSq(F, c, a.r) : foesNear(F, c, a.r)) : [c];
      for (const o of tg) kitHit(F, o, a.h, w * (a.mul ? stacks : 1));
      break;
    }
    case "over": if (d && dmg > 0) for (const o of foesNear(F, d, a.r)) dealt(F, o, dmg * a.frac * w, true); break;
    case "orb": for (let i = 0; i < a.n; i++) addOrb(F, a.h); break;
    case "heal": if (F.M.surv && me.hp > 0) healMe(F, a.heal, w); break;
    case "cd": { const l = me.skills.filter(s => me.round - s.last <= s.cd); if (l.length) l[F.rng.int(l.length)].last -= a.n; break; }      // one random Technique on cooldown
    case "unstack": { const s = me.buffs.find(s => s.b.id === a.id); if (s) setStacks(F, s.b, s.stacks - a.n); break; }
    case "dispel": for (let i = 0; i < a.n; i++) { const l = me.buffs.filter(s => s.b.debuff); if (!l.length) break; const x = l[F.rng.int(l.length)]; me.buffs = me.buffs.filter(s => s !== x); refreshSide(F, me); } break;
    case "stack": {
      const u = a.who === "self" ? me : d; if (!u) break;
      addStatus(F, u, a.b); const n = u.buffs.find(s => s.b.id === a.b.id).stacks;
      if (n >= a.need || (a.p > 0 && F.rng.random() < a.p)) { u.buffs = u.buffs.filter(s => s.b.id !== a.b.id); refreshSide(F, u); for (const x of a.do) act(F, x, d, w, dmg, n); }
      break;
    }
    case "zeal": { let t = null; for (const o of F.units) if (o.side !== me.side && o.hp > 0 && o.hurtMe > 0 && (!t || o.hurtMe > t.hurtMe)) t = o; if (t) t.zeal = { n: a.n, add: a.add, flat: a.flat }; break; }
    case "dot": if (d) addDot(F, d, a); break;
    case "tick": for (const o of a.r > 0 ? foesNear(F, me, a.r) : d ? [d] : []) for (const dt of [...o.dots]) if (dt.ero && dt.turns > 0 && o.hp > 0) tickDot(F, o, dt); break;          // Erosion goes off once more, its turns stay
    case "over_shield": if (F.M.surv && dmg > 0) { const old = me.shields.find(s => s.id === a.id); pushShield(F, a.id, dmg + (old ? old.amount : 0), a.n); } break;
    case "spawn": if (d && F.units.filter(u => u.own && !u.gone && u.own.def.id === a.unit).length < a.n) spawnUnit(F, unitDef(F.M, a.unit, F.unitRank || 1), -1, d.x, d.y, false, false); break;
    case "adv_unit": { const l = F.units.filter(u => u.own && !u.gone && gap(u, me) <= a.r); if (l.length) { const u = l[F.rng.int(l.length)]; u.t = Math.max(F.now, u.t - a.frac * u.interval); } break; }
    case "unit_shield": { const l = F.units.filter(u => u.own && !u.gone && u.own.life < 0); if (l.length) { const u = l[F.rng.int(l.length)]; u.own.sh = { amount: a.byHp * me.mx + a.fixed, left: a.n, red: a.red }; } break; }
    case "myshield": if (F.M.surv && me.hp > 0) pushShield(F, a.id, Math.trunc(a.byHp * me.mx + a.fixed), a.n); break;
    case "knock": for (const o of a.r > 0 ? foesNear(F, me, a.r) : d ? [d] : []) if (F.rng.random() < a.p * w) shove(F, o, a.n); break;
    case "consume": if (d && hasSt(d, a.id)) { d.buffs = d.buffs.filter(s => s.b.id !== a.id); refreshSide(F, d); for (const x of a.do) act(F, x, d, w, dmg, stacks); } break;
    case "warp": {          // to any empty grid within r
      const l = []; for (let x = -a.r; x <= a.r; x++) for (let y = -a.r; y <= a.r; y++) if (Math.abs(x) + Math.abs(y) <= a.r && (x || y) && freeAt(F.M, me, me.x + x, me.y + y, F.units)) l.push([me.x + x, me.y + y]);
      if (l.length) { const p = l[F.rng.int(l.length)]; me.x = p[0]; me.y = p[1]; meMoved(F); } break; }
    case "ground": {          // burning ground on every grid within r of the player
      const cells = []; for (let x = -a.r; x <= a.r; x++) for (let y = -a.r; y <= a.r; y++) if (Math.abs(x) + Math.abs(y) <= a.r) cells.push([me.x + x, me.y + y]);
      burnGround(F, cells, foesNear(F, me, a.r), a.h, a.n, w); break; }
    case "fire_heal": { const n = countFire(F, me.x, me.y, a.r); if (n > 0 && F.M.surv && me.hp > 0) healMe(F, a.heal, w * Math.min(1, n) * (1 + a.add * Math.min(a.unit, Math.max(0, n - 1)))); break; }
    case "mine": if (d && (a.p >= 1 || F.rng.random() < a.p * w)) { F.me.mines.push({ x: d.x, y: d.y, turns: a.n, h: a.h }); mineCheck(F); } break;
    case "recast": F.again = true; break;
    case "capbuff": { let n = 0; for (const s of me.buffs) if (a.ids.includes(s.b.id)) n += s.stacks; if (n < a.n) applyBuffRow(F, me, a.b, F.rng); break; }
    case "fusion":          // every 4th Light Technique spends the Energy stacks, the others gain 1 to 3
      if (++me.fcnt % a.n === 0) { me.fnext = a.add * me.energy; me.energy = 0; } else me.energy = Math.min(a.r, me.energy + 1 + F.rng.int(3));
      break;
    case "rime": if (d && d.hp > 0) { d.rime = (d.rime || 0) + w; if (d.rime >= a.n) { d.rime = 0; applyBuffRow(F, d, a.b, F.rng); } } break;
    case "fire_stacks": setStacks(F, a.b, Math.round(countFire(F, me.x, me.y, a.r))); break;
    default: throw new Error("unknown action " + a.k);
  }
}
// damage over time: Erosion (each tick at the start of the enemy's turn; a second one of the same kind adds its turns) and Evernight (stacks; twice the damage in its last turns)
function addDot(F, d, a, tech = false) {
  if (F.M.arena && F.rng.random() >= .3334) return;
  const old = a.stacks ? null : d.dots.find(x => x.id === a.id && x.turns > 0);
  if (old) old.turns += a.n;
  else { d.dots = d.dots.filter(x => x.turns > 0); d.dots.push({ id: a.id, turns: a.n, fr: a.h.fr, fx: a.h.fx, el: a.h.el, pr: 1, ero: !a.ev, late: a.late, ev: a.ev }); }
  if (tech) emit(F, "debuffed", d, a.h.el, false, 0);
  if (!a.ev && !a.quiet) emit(F, "eroded", d, a.h.el, false, 0);
}
function tickDot(F, g, dt) {
  F.dotTick = !!dt.ero; hit(F, g, dt.fr, dt.fx, dt.el, false, dt.late > 0 && dt.turns <= dt.late ? 2 * dt.pr : dt.pr); F.dotTick = false;
  if (dt.ev) emit(F, dt.ev, g, dt.el, false, 0);
}
// ---- summoned units (summons.py): own turns on the grid beside the player
const park = u => { u.gone = true; u.hid = true; u.x = 40; u.y = 40; u.hp = 0; u.t = 1e18; };          // off the board
function unitStats(F, def, first) {
  const key = def.key + (first ? "f" : ""), c = F.ctx.ustats || (F.ctx.ustats = new Map()); let r = c.get(key); if (r) return r;
  const A = F.ctx.A, S0 = Object.assign({}, A), add = {};
  for (const p of MAIN4) S0[p] = A[p] * def.mul[p] + def.add[p];
  for (const m of def.stats) add[m.prop] = (add[m.prop] || 0) + m.v;
  for (const q of F.ctx.K.sum) for (const m of first ? [...q.mods, ...q.first] : q.mods) add[m.prop] = (add[m.prop] || 0) + m.v;
  r = { key, S: applyStats(S0, add), dmg: add.StatusDmgAddPer || 0, red: add.StatusDmgReducePer || 0 }; c.set(key, r); return r;
}
function unitTab(F, g, o, sure) {
  const c = F.ctx.utabs || (F.ctx.utabs = new Map()), key = g.own.st.key + (sure ? "s" : "") + "|" + o.bsig + "|" + F.st.name + "|" + o.uk; let t = c.get(key); if (t) return t;
  const S = sure ? applyStats(g.own.st.S, { CritRatePercent: sure.crit, BlockAvoidPercent: sure.acc }) : g.own.st.S;
  t = kindTables(F.M, S, o.bsig ? { stats: applyStats(o.kind.stats, foldMods(o.buffs)), elm: o.kind.elm } : o.kind, F.st); c.set(key, t); return t;
}
function freeSpot(F, o, x, y) {   // free cell closest to (x, y)
  for (let r = 0; r <= 8; r++) for (let dx = -r; dx <= r; dx++) for (const dy of r - Math.abs(dx) ? [Math.abs(dx) - r, r - Math.abs(dx)] : [0]) if (freeAt(F.M, o, x + dx, y + dy, F.units)) return [x + dx, y + dy];
  return null;
}
function spawnUnit(F, def, life, x, y, stealth, wait) {
  const me = F.me, first = life < 0 && !me.firstUnit, st = unitStats(F, def, first), kind = { name: def.name, stats: st.S, move: def.move, body: def.body, centre: def.centre, elm: null }, iv = 100000 / Math.sqrt(Math.max(1, st.S.Speed));
  const u = makeUnit(kind, 0, x, y, me.face, iv), p = freeSpot(F, u, x, y); if (!p) return;
  if (first) me.firstUnit = true;
  u.x = p[0]; u.y = p[1]; u.move = def.move; u.centre = def.centre; u.mx = st.S.MaxHp; u.t = F.now + (wait ? iv : 0); u.uk = "u";
  u.own = { def, st, life: life > 0 ? Math.max(1, life + F.ctx.K.sum.reduce((a, q) => a + q.life, 0)) : -1, stealth, sh: null, vig: false, fol: def.follow ? def.follow.max : 0 };
  u.skills = def.skills.map(q => ({ id: q.id, q, cd: q.cd, last: q.zero ? -q.cd : 0, shape: q.shape, geo: q.geo }));
  F.units.push(u); F.nUnits++; syncUnits(F);
  if (def.enter) {
    const l = foesNear(F, u, def.enter.r); for (const o of l) { unitHit(F, u, o, def.enter.h, 1, null, false); if (def.enter.taunt > 0) tauntFoe(F, u, o, def.enter.taunt); }
    if (def.enter.pull) for (const o of l) if (o.hp > 0 && !o.resil && !o.link) { const q = pullSpot(F, o, u.x, u.y); if (q) { o.x = q[0]; o.y = q[1]; } }
  }
}
function castUnits(F, s, w) {
  const me = F.me, f = FACES[me.face]; let x = me.x + f[0], y = me.y + f[1]; if (w.at === "back") { x = me.x - f[0]; y = me.y - f[1]; }
  if (w.at === "foe") { let b = 1e9; for (const o of foesNear(F, me, 4)) { const v = gap(o, me); if (v < b) { b = v; x = o.x; y = o.y; } } }
  for (const q of F.ctx.K.sum) if (q.cost > 0 && F.M.surv) me.hp = Math.max(1, me.hp - Math.trunc(me.mx * q.cost));
  F.unitRank = s.sk.unitRank; for (let i = 0; i < w.n; i++) spawnUnit(F, w.def, w.life, x, y, w.stealth, !!w.wait);
}
function pullSpot(F, o, x, y) { const d0 = Math.abs(o.x - x) + Math.abs(o.y - y); for (let r = 1; r < d0; r++) for (let dx = -r; dx <= r; dx++) for (const dy of r - Math.abs(dx) ? [Math.abs(dx) - r, r - Math.abs(dx)] : [0]) if (freeAt(F.M, o, x + dx, y + dy, F.units)) return [x + dx, y + dy]; return null; }
function tauntFoe(F, u, o, p) { if (F.rng.random() < p * (F.M.arena ? .3334 : 1)) { addStatus(F, o, TAUNTED); o.tauntBy = u; } }
const TAUNTED = { chance: 1, er: false, id: 24216, self: false, rounds: 1, max: 1, add: 1, mods: [], debuff: true, taunt: true, next: false, start: false, pos: false, ail: false };
function syncUnits(F) { if (F.ctx.K.withUnit.length) { const n = F.units.some(u => u.own && !u.gone) ? 1 : 0; for (const b of F.ctx.K.withUnit) setStacks(F, b, n); } }
function unitGone(F, u) {         // dies or expires
  const limited = u.own.life >= 0; emit(F, "unit_end", u, -1, false, 0); if (limited) emit(F, "unit_gone", u, -1, false, 0); park(u); F.nUnits--; syncUnits(F);
  const fi = F.ctx.K.fiend, me = F.me;
  if (fi && !me.fiendDone && ++me.deaths >= fi.n && me.hp > 0) { me.fiendDone = true; const f = FACES[me.face]; spawnUnit(F, unitDef(F.M, fi.unit, fi.rank), -1, me.x + f[0], me.y + f[1], false, false); }          // Soulweave
}
function unitHit(F, g, o, h, w, sure, tech) {
  const t = unitTab(F, g, o, sure), am = F.M.arena ? 0.6 * (F.turn >= 12 ? 1 + 0.1 * (F.turn - 11) : 1) : 1;
  F.by = g; dealt(F, o, baseDmg(F.ctx, t, h.fr, h.fx, h.el) * (w * (1 + g.own.st.dmg) * (o.vuln + (h.el === EL.None ? o.pvul || 0 : 0)) * am)); F.by = null;
  const c = g.own.def.crit; if (tech && c && h.el === EL.Dark) for (const x of foesNear(F, o, c.r)) unitHit(F, g, x, c.h, w * t.pc, null, false);
}
function followUp(F, by, struck) {          // Flora: joins every damaging Technique of its owner and of the other units
  if (!F.nUnits || !struck.length) return;
  for (const u of [...F.units]) if (u.own && !u.gone && u !== by && u.own.def.follow && u.own.fol > 0) { u.own.fol--; const f = u.own.def.follow, o = struck[F.rng.int(struck.length)]; for (const x of o.hp > 0 ? foesNear(F, o, f.r) : [o]) unitHit(F, u, x, f.h, 1, null, false); }
}
function unitCast(F, g, s, px, py, cx, cy) {
  const q = s.q, sh = q.shape, rng = F.rng, d = facingIdx(cx - g.centre[0], cy - g.centre[1], g.face); g.face = d;
  const { picks, areas } = monAreas(g, sh, s.id, px, py, px + cx, py + cy, d), foes = F.units.filter(o => o.side !== 0 && !o.gone && !corpse(F.M, o)), sure = g.own.def.sure && g.own.def.sure.id === s.id ? g.own.def.sure : null;
  if (sh.leap) { g.x = px + cx; g.y = py + cy; }
  const seen = new Map(), struck = [];
  const inA = (o, area) => { const k = ++AGEN; for (const c of area) areaMark[idx(c[0], c[1])] = k; return cellIn(o, areaMark, k); };
  const strike = o => { const w = seen.has(o) ? seen.get(o) * (1 - q.falloff) : 1; seen.set(o, w); unitHit(F, g, o, q, w, sure, true); if (q.control && w === 1) control(F, o, q.control); if (!struck.includes(o)) struck.push(o); };
  if (q.mode === "waves") {
    for (let i = 0; i < sh.waves; i++) { let live = areas.filter((a, j) => foes.some(o => !o.gone && o.kind.body.some(c => o.x + c[0] === picks[j][0] && o.y + c[1] === picks[j][1]))); if (!live.length) live = areas;
      const area = live[rng.int(live.length)]; for (const o of foes) if (!o.gone && inA(o, area)) strike(o); }
  } else if (q.mode === "single") { const h = foes.find(o => inA(o, areas[0])); if (h) for (let i = 0; i < q.hitsN && !h.gone; i++) strike(h); }
  else { const n = q.slices ? q.slices.length : q.mode === "each" ? q.hitsN : 1; for (let i = 0; i < n; i++) { const area = areas[q.slices ? q.slices[i] : Math.min(i, areas.length - 1)]; for (const o of foes) if (!o.gone && inA(o, area)) strike(o); } }
  for (const b of q.buffs) for (const o of struck) if (!o.gone) { if (b.taunt) tauntFoe(F, g, o, b.chance); else applyBuffRow(F, o, b, rng); }
  followUp(F, g, struck);
}
function hpOf(F, u) { return u.hp / u.mx; }
function healUnit(F, g, q, o) {
  const v = healAmount(F.M, g.kind.stats, q.heal); o.hp = Math.min(o.mx, o.hp + v);
  if (o === F.me) { hpSync(F); const l = o.buffs.filter(b => b.b.debuff); if (l.length) { const x = l[F.rng.int(l.length)]; o.buffs = o.buffs.filter(b => b !== x); refreshSide(F, o); } }
}
function unitTurn(F, g) {
  const O = g.own, D = O.def, me = F.me, ai = F.M.data.ai; O.vig = false; if (D.follow && (g.round - 1) % D.follow.turns === 0) O.fol = D.follow.max;
  const ready = g.skills.filter(s => g.round - s.last > s.cd); let budget = g.move, cast = false;
  for (const s of ready) {
    const q = s.q;
    if (q.heal) { if (!F.M.surv) continue; const l = F.units.filter(u => u.side === 0 && !u.gone && u.hp > 0 && u.hp < u.mx && gap(u, g) <= q.healR); if (!l.length) continue;
      if (q.healAll) for (const u of l) healUnit(F, g, q, u); else { let b = l[0]; for (const u of l) if (hpOf(F, u) < hpOf(F, b)) b = u; healUnit(F, g, q, b); } s.last = g.round; cast = true; continue; }
    if (D.advance && q.mode === "self") { if (gap(me, g) <= D.advance.r) { me.t = Math.max(F.now, me.t - D.advance.frac * me.interval); s.last = g.round; cast = true; } continue; }
    const best = choose(F.M, g, s, F.units, budget, D.far ? ai.PlayerLastAiPriorityId : ai.PlayerAiPriorityId, F.rng); if (!best) continue;
    g.x = best.x; g.y = best.y; budget -= best.steps; s.last = g.round; cast = true; unitCast(F, g, s, best.x, best.y, best.cx, best.cy);
    if (D.again && D.again.id === s.id && F.rng.random() < D.again.p) unitCast(F, g, s, g.x, g.y, best.cx, best.cy);
  }
  if (!cast && ready.length && budget > 0) { const p = approach(F.M, g, F.units, budget); if (p) { g.x = p[0]; g.y = p[1]; } }
  emit(F, "unit_turn", g, -1, false, 0);
  if (D.vigil > 0 && g.round % 2 === 1) O.vig = true;
  if (O.sh && --O.sh.left <= 0) O.sh = null;
  if (O.life > 0 && --O.life === 0) unitGone(F, g);
}
function unitHurt(F, g, sk, u, mult) {      // a monster's Technique hits a summoned unit
  if (u.own.immune) return;
  const O = u.own, c = F.ctx.uin || (F.ctx.uin = new Map()), key = O.st.key + "|" + g.bsig + "|" + F.st.name + "|" + g.uk; let t = c.get(key);
  if (!t) { t = inTables(F.M, g.bsig ? applyStats(g.kind.stats, foldMods(g.buffs)) : g.kind.stats, O.st.S, F.st); c.set(key, t); }
  const n0 = (t.atk * sk.fr + F.st.fixedMon * sk.fxk) * t.den, red = O.st.red + (O.def.shell && u.round <= O.def.shell.turns ? O.def.shell.red : 0) + (O.vig ? O.def.vigil : 0) + (O.sh ? O.sh.red : 0);
  let x = (n0 + Math.max(-F.ctx.FL * n0, t.flat * sk.fr)) * t.mel[sk.el] * mult * arenaK(F) / Math.max(.1, 1 + red);
  if (O.sh) { const a = Math.min(O.sh.amount, x); O.sh.amount -= a; x -= a; }
  u.hp -= x; if (u.hp <= 0) unitGone(F, u);
}
function hideFor(F, g) {          // whom monster g may pick as target: a unit in Stealth is not picked; Taunt leaves only the taunter
  let t = g.tauntBy; if (t && (t.gone || !g.buffs.some(s => s.b.taunt))) t = g.tauntBy = null;
  for (const u of F.units) if (u.side === 0) u.hid = u.gone || (t ? u !== t : !!(u.own && u.own.stealth));
}
function makeClone(F, c) {        // Decoy Clone: a target in front of the player, tied to the closest enemy
  const me = F.me; let l = null, b = 1e9; for (const o of F.units) if (o.side !== 0 && o.hp > 0 && !o.link) { const v = gap(o, me); if (v < b) { b = v; l = o; } } if (!l) return;
  for (const o of F.units) if (o.link && !o.gone) park(o);
  const kind = Object.assign({}, l.kind, { body: [[0, 0]], centre: [0, 0], stats: Object.assign({}, l.kind.stats, { Defence: l.kind.stats.Defence * c.dfn, MaxHp: me.mx * c.hp + c.fix }), rinfo: null }), u = makeUnit(kind, 1, me.x, me.y, 0, 1), p = freeSpot(F, u, me.x + FACES[me.face][0], me.y + FACES[me.face][1]); if (!p) return;
  u.x = p[0]; u.y = p[1]; u.t = 1e18; u.uk = "c" + l.uk; u.centre = [0, 0]; u.skills = []; u.move = 0; u.link = l; u.resil = false; u.clone = c.rounds; u.tab = kindTables(F.M, F.ctx.A, kind, F.st); F.units.push(u);
}
// Wind Orbs: at most 10; before the player's turn ends one enemy within 4 grids is picked and every orb hits it once (orbs left when it dies stay: assumed)
function addOrb(F, h) {
  const me = F.me, K = F.ctx.K; if (me.orbs.length < 10) me.orbs.push(h);
  if (K.orbMore && me.orbMore < K.orbMore.lim && F.rng.random() < K.orbMore.p) { me.orbMore++; if (me.orbs.length < 10) me.orbs.push(h); }
}
function fireOrbs(F) {
  const me = F.me, K = F.ctx.K; if (!me.orbs.length) return;
  const l = foesNear(F, me, 4); if (!l.length) return; const t = l[F.rng.int(l.length)];
  while (me.orbs.length && t.hp > 0) {
    const h = me.orbs.shift(); kitHit(F, t, h, 1, K.orbAdd, K.orbFlat);
    if (K.orbEcho > 0) { const e = foesNear(F, t, K.orbEcho).filter(o => o !== t); if (e.length) kitHit(F, e[F.rng.int(e.length)], h, 1, K.orbAdd, K.orbFlat); }
  }
}
function flame(F, only) {         // Flame Aura: a hit on every enemy next to the player (square), or on the one that just came in
  for (const s of F.me.skills) { const a = s.sk.kit.aura; if (!a || !hasSt(F.me, a.b.id)) continue;
    if (only) { kitHit(F, only, a.h, 1); continue; }
    for (const o of foesSq(F, F.me, 1)) kitHit(F, o, a.h, 1); }
}
function foeMoved(F, g, x, y) {   // an enemy walks to (x, y)
  if (g.x === x && g.y === y) return;
  const was = gapSq(g, F.me) <= 1; F.wasGap = gap(g, F.me); g.x = x; g.y = y;
  if (!was && gapSq(g, F.me) <= 1) flame(F, g);
  if (g.hp > 0 && g.side !== F.me.side) emit(F, "enter", g, -1, false, 0); if (g.side !== F.me.side) { lacerate(F, g); mineCheck(F); }
}
// burning ground (grid -> turns left and chance it is burning); counts run over the diamond in a fixed order
const fireKey = (x, y) => (x + 64) * 256 + y + 64;
function fireAt(F, x, y) { const c = F.me.fire.get(fireKey(x, y)); return c ? c.p : 0; }
function countFire(F, x, y, r) { let n = 0; for (let dx = -r; dx <= r; dx++) for (let dy = -r; dy <= r; dy++) if (Math.abs(dx) + Math.abs(dy) <= r) n += fireAt(F, x + dx, y + dy); return n; }
function ignite(F, cells, turns, p) {
  const seen = new Set();
  for (const c of cells) { const k = fireKey(c[0], c[1]); if (seen.has(k)) continue; seen.add(k); const old = F.me.fire.get(k); F.me.fire.set(k, { t: turns, p: 1 - (1 - (old ? old.p : 0)) * (1 - p) }); }
}
function burnGround(F, cells, struck, h, turns, p) {          // the grids catch fire; enemies standing there burn
  const n = turns + F.ctx.K.burnMore; ignite(F, cells, n, p);
  for (const o of struck) {
    hit(F, o, h.fr, h.fx, h.el, false, p);
    const old = o.burn;
    o.burn = { turns: n, fr: h.fr, fx: h.fx, pr: 1 - (1 - (old && old.turns > 0 ? old.pr : 0)) * (1 - p) };
  }
}
function cheatDeath(F) {          // effects that keep the player at 1 HP
  const me = F.me, K = F.ctx.K;
  const R = K.rhythm, s = R && me.buffs.find(x => x.b.id === R.b.id);
  if (s) { me.hp = 1; setStacks(F, R.b, s.stacks - 1); healMe(F, R.heal); return; }
  if (K.shadow && !me.shadowDone) {          // Shadow Vengeance: Shadow Form until the end of the caster's next turn
    me.shadowDone = true; me.shadow = true; me.hp = 1; addStatus(F, me, K.shadow.b); for (const s of me.skills) s.last -= K.shadow.cd; return;
  }
  const P = K.phoenix;
  if (P && !me.phoenix) {          // Phoenix Rise: a shield for every burning grid taken in, then Immolation
    me.phoenix = true; me.hp = 1; me.immo = P.turns;
    const n = countFire(F, me.x, me.y, P.r); for (let dx = -P.r; dx <= P.r; dx++) for (let dy = -P.r; dy <= P.r; dy++) if (Math.abs(dx) + Math.abs(dy) <= P.r) me.fire.delete(fireKey(me.x + dx, me.y + dy));
    if (n > 0) pushShield(F, P.id, Math.trunc((P.byHp * me.mx + P.fixed) * n), P.turns);
  }
}
// Laceration: Wind damage each time the bearer moves (walking, knockback, pull)
function lacerate(F, o) {
  const K = F.ctx.K;
  for (const s of o.buffs.filter(x => x.b.lac)) kitHit(F, o, s.b.lac, s.stacks, K.lacAdd, K.lacFlat);
}
// Blast Spirit: a mine that goes off when an enemy is within its trigger range; the blast covers 2 grids around it
function mineCheck(F) {
  const K = F.ctx.K, me = F.me, P = K.pyre, r = P ? P.r : 2;
  for (let i = 0; i < me.mines.length; i++) {
    const m = me.mines[i], at = { x: m.x, y: m.y, kind: MINE_KIND };
    if (!foesNear(F, at, r).length) continue;
    me.mines.splice(i, 1); i = -1;
    const n = P ? Math.min(P.max, Math.floor(F.me.round / P.every)) : 0;
    for (const o of foesNear(F, at, 2)) kitHit(F, o, m.h, 1, n ? P.add * n : 0, n ? P.flat * n : 0);
  }
}
const MINE_KIND = { body: [[0, 0]] };
function placeMines(F, k) {          // two grids ahead of the player, one to each side
  const me = F.me, foes = F.units.filter(o => o.side !== me.side && o.hp > 0);
  if (!foes.length) return;
  let t = foes[0]; for (const o of foes) if (gap(me, o) < gap(me, t)) t = o;
  const f = FACES[facingIdx(t.x - me.x, t.y - me.y, me.face)];
  for (let i = 0; i < k.n; i++) { const side = i % 2 ? 1 : -1; me.mines.push({ x: me.x + 2 * f[0] + side * f[1], y: me.y + 2 * f[1] + side * f[0], turns: k.turns, h: k.h }); }
  mineCheck(F);
}
function shove(F, o, n) {          // knocked back, straight away from the player
  if (o.resil || o.hp <= 0) return;
  const me = F.me, x0 = o.x, y0 = o.y;
  for (let i = 0; i < n; i++) { const sd = facingIdx(o.x - me.x, o.y - me.y, me.face), x = o.x + FACES[sd][0], y = o.y + FACES[sd][1]; if (!freeAt(F.M, o, x, y, F.units)) break; o.x = x; o.y = y; }
  if (o.x !== x0 || o.y !== y0) { lacerate(F, o); mineCheck(F); }
}
function pushUnit(F, g, o, n, p) {          // a monster's knockback: n grids straight away from it, stopped by the first grid that is not free
  if (o.hp <= 0 || (o.own && o.own.immune)) return;
  if (p < 1 && F.rng.random() >= p) return;
  if (o === F.me) {
    const K = F.ctx.K;
    if (o.shadow) return;
    if (K.pushImmune > 0 && F.rng.random() < K.pushImmune) return;          // Divine Bulwark
    if (o.anchor > 0 && F.rng.random() < K.anchor.per * o.anchor) { o.anchor--; return; }          // Anchor (Stoneward Prayer): a stack is used when it holds
  }
  const x0 = o.x, y0 = o.y;
  for (let i = 0; i < n; i++) { const sd = facingIdx(o.x - g.x, o.y - g.y, g.face), x = o.x + FACES[sd][0], y = o.y + FACES[sd][1]; if (!freeAt(F.M, o, x, y, F.units)) break; o.x = x; o.y = y; }
  if (o === F.me && (o.x !== x0 || o.y !== y0)) mineCheck(F);
}
function meMoved(F) { emit(F, "moved", null, -1, false, 0); flame(F, null); }          // the player walked
function debuffP(d) {             // probability that enemy d carries a debuff or an ailment
  if (d.buffs.some(s => s.b.debuff)) return 1;
  let q = 1 - d.ctrl_p; if (d.burn && d.burn.turns > 0) q *= 1 - d.burn.pr;
  for (const t of d.dots) if (t.turns > 0) q *= 1 - t.pr;
  return 1 - q;
}
const arenaK = F => F.M.arena ? 0.2 * (F.turn >= 12 ? 1 + 0.1 * (F.turn - 11) : 1) : 1;
function kitHit(F, d, h, w, add = 0, xf = 0, basis = -1) {      // a triggered hit (counterattack, aura, shield break, reflected damage), weight w = its probability. Not a Technique hit: it sets off nothing else.
  if (d.hp <= 0) return;
  const t = tabOf(F, d);
  if (d.hex) { add += d.hex.def.add; xf += d.hex.def.flat; }
  dealt(F, d, baseDmg(F.ctx, t, h.fr, h.fx, h.el, xf, basis >= 0 ? basis : h.byDef ? t.def : t.atk) * (w * (F.me.dmgMult + add) * (d.vuln + (h.el === EL.None ? d.pvul || 0 : 0)) * arenaK(F)));
}
const foesNear = (F, c, r) => F.units.filter(o => o.side !== F.me.side && o.hp > 0 && (o === c || gap(o, c) <= r));
function techHit(F, o, h, w) {          // a triggered hit that counts as the caster's Technique (Light Sword Array): on-hit effects apply
  if (o.hp <= 0) return;
  const c = F.castAdd, hb = F.hpBonus, su = F.suck, dd = F.defDiff, ba = F.basis, si = F.single, cd = F.castDmg, cf = F.castFlat;
  F.castAdd = 0; F.hpBonus = null; F.suck = 0; F.defDiff = null; F.basis = -1; F.single = false; F.castFlat = 0;
  hit(F, o, h.fr, h.fx, h.el, true, w);
  F.castAdd = c; F.hpBonus = hb; F.suck = su; F.defDiff = dd; F.basis = ba; F.single = si; F.castDmg = cd; F.castFlat = cf;
}
function counterHit(F, g, h, w, r, aroundMe, stun, tech) {
  const K = F.ctx.K;
  for (const o of (r > 0 ? foesNear(F, aroundMe ? F.me : g, r) : [g])) { if (tech) techHit(F, o, h, w); else kitHit(F, o, h, w, K.boostAdd, K.boostFlat); if (stun > 0) control(F, o, stun, w); }
}
function setStacks(F, b, n) {     // status whose stack count follows a value (HP lost)
  const me = F.me, i = me.buffs.findIndex(s => s.b.id === b.id), k = Math.min(b.max, n), old = i < 0 ? 0 : me.buffs[i].stacks;
  if (k === old) return;
  if (k <= 0) me.buffs.splice(i, 1); else if (i < 0) me.buffs.push({ b, left: b.rounds, stacks: k }); else me.buffs[i].stacks = k;
  refreshSide(F, me);
}
function hpSync(F) {              // effects that watch the player's HP
  const me = F.me, K = F.ctx.K, mx = me.mx; if (me.hp <= 0) return;
  for (const h of K.hpLost) setStacks(F, h.b, Math.max(0, Math.floor((1 - me.hp / mx) / h.unit + 1e-9)));
  for (let i = 0; i < K.lowHp.length; i++) { const lo = me.hp < K.lowHp[i].below * mx; if (lo && !me.low[i]) { for (const s of K.lowHp[i].shields) addShield(F, s); for (const b of K.lowHp[i].buffs) addStatus(F, me, b); } me.low[i] = lo || (K.lowHp[i].once && me.low[i]); }
}
function shieldSync(F) {          // effects that watch whether the player is shielded; the last shield going away sets off shield_break
  const me = F.me, K = F.ctx.K, has = me.shields.length > 0;
  for (let i = 0; i < K.lowHp.length; i++) { const b = K.lowHp[i].burst; if (!b) continue;          // one named shield going away
    const on = me.shields.some(s => s.id === b.id), was = me.burstOn[i]; me.burstOn[i] = on;
    if (was && !on) for (const o of foesNear(F, me, b.r)) { kitHit(F, o, b.h, 1); control(F, o, b.stun); } }
  if (has === me.hadShield) return;
  me.hadShield = has;
  for (const b of K.shieldBuffs) setStacks(F, b, has ? 1 : 0);
  if (!has) for (const s of K.shieldBreak) for (const o of s.sq ? foesSq(F, me, s.r) : foesNear(F, me, s.r)) { kitHit(F, o, s.h, 1); for (const b of s.buffs) applyBuffRow(F, o, b, F.rng); if (s.knock) shove(F, o, s.knock); }
}
function pushShield(F, id, amount, rounds, back = false) {
  const me = F.me; me.shields = me.shields.filter(s => s.id !== id);
  if (amount > 0) me.shields.push({ id, amount, left: rounds, back });
  shieldSync(F);
}
function spendCharge(F, n) {
  const me = F.me; me.charge -= n; me.spent += n;
  if (F.M.surv) for (const e of F.hl.charge) if (n >= e.n) healMe(F, e.h);
  for (const c of F.ctx.K.chargeBuffs) for (let i = Math.floor((me.spent - n) / c.every); i < Math.floor(me.spent / c.every); i++) addStatus(F, me, c.b);
}
const gainCharge = (F, n) => { F.me.charge = Math.min(F.ctx.K.chargeCap || 20, F.me.charge + n); };      // Charge: at most 20 stacks (status 24031)
function kitStart(F) {            // before the battle: HP paid or turned into a shield, shields, Techniques that cast themselves
  const me = F.me, K = F.ctx.K;
  if (F.M.surv) {
    if (K.hpCost > 0) me.hp -= Math.trunc(me.hp * K.hpCost);
    for (const s of K.startShield) { if (s.sh) addShield(F, s.sh); else if (s.fixed) pushShield(F, s.id, Math.trunc(s.hp * me.mx + s.fixed), -1); else { const a = Math.trunc(me.hp * s.hp); me.hp -= a; pushShield(F, s.id, a, -1); if (s.back) me.conv = s.id; } }
    hpSync(F);
  }
  for (const p of K.perHeal) { const n = Math.min(p.max, me.skills.filter(s => s.sk.heal).length); for (let i = 0; i < n; i++) addStatus(F, me, p.b); }
  potSync(F);
  if (K.precharge) for (const s of me.skills) if (!s.sk.zeroCd) s.last -= K.precharge;          // Rapid Cast: initial cooldowns shortened
  for (const s of me.skills) if (s.sk.precast) selfCast(F, s);
}
function potSync(F) { const b = F.ctx.K.potBuff; if (b && F.hl && F.hl.potion) setStacks(F, b, F.hl.potion.count); }
function castHeal(F, s) {         // a healing Technique; what is over full HP goes to the "tech_heal" rows
  const me = F.me, k = s.sk.kit, was = me.hp, v = healMe(F, s.sk.heal, k.healBelow > 0 && me.hp < k.healBelow * me.mx ? 1 + k.healAdd : 1);
  emit(F, "tech_heal", null, s.sk.el, s.sk.single, F.ctx.K.healShield ? 0 : Math.max(0, v - (me.mx - was)));
}
function selfCast(F, s) {         // Technique without a target: own statuses, shields, counterattack stance
  const me = F.me; me.burst = s.sk.burstMult || 0;
  for (const b of s.sk.buffs) if (b.self) applyBuffRow(F, me, b, F.rng);
  if (F.M.surv) for (const sh of s.sk.shields) addShield(F, sh);
  if (s.sk.counter) me.counterState = { ...s.sk.counter, tech: s.sk.kit.counterTech };
  const k = s.sk.kit; if (k.nextCast) me.nextCast = k.nextCast;
   for (let i = 0; i < k.orbs; i++) addOrb(F, k.orbH);
  if (k.mines) placeMines(F, k.mines);
  if (k.selfAdv && F.rng.random() < k.selfAdv.p) me.t = Math.max(F.now, me.t - k.selfAdv.frac * me.interval);
  if (k.ward) me.ward = k.ward;
  if (k.lowHeal && F.M.surv && me.hp > 0 && me.hp < k.lowHeal.below * me.mx) healMe(F, k.lowHeal.h);
  if (k.clone) makeClone(F, k.clone);
  if (k.aura) { addStatus(F, me, k.aura.b); for (const o of foesSq(F, me, 1)) kitHit(F, o, k.aura.h, 1); }
}
function kitTurnStart(F, round) {
  if (F.M.ally) allyTurn(F);
  const cr = F.ctx.K.crown; F.me.orbMore = 0; F.me.onSt.forEach((s, i) => { s.used = 0; if (F.ons[i].reset) s.acc = 0; });
  if (cr && --F.me.crown <= 0) { addStatus(F, F.me, cr.b); F.me.crown = cr.every; }
  const gd = F.ctx.K.guard; if (gd && round === gd.turn && F.M.surv) {          // Guardian Totem: stands in front of the caster, takes a share of the damage until its HP is gone; enemies cannot damage it
    const def = unitDef(F.M, gd.unit, gd.rank), me = F.me, f = FACES[me.face], at = F.units.length;
    me.guard = unitStats(F, def, false).S.MaxHp; spawnUnit(F, def, -1, me.x + f[0], me.y + f[1], true, true);
    if (F.units.length > at) { me.totem = F.units[at]; me.totem.own.immune = true; }
  }
  for (const u of F.units) if (u.own && !u.gone && u.own.def.aura && gap(u, F.me) <= u.own.def.aura.r) addStatus(F, F.me, u.own.def.aura.b);
  F.me.surged = 0;
  if (F.me.frosted) { F.me.frosted = false; const fb = F.ctx.K.frost; if (F.M.surv && F.me.hp > 0) healMe(F, fb.heal); F.me.buffs = F.me.buffs.filter(s => s.b.id !== fb.b.id); refreshSide(F, F.me); }
  for (const m of F.me.marks) {          // Fluidshift: the stored damage comes back on the nearest enemy, a third each turn
    const l = F.units.filter(o => o.side !== F.me.side && o.hp > 0); if (!l.length) break;
    let t = l[0]; for (const o of l) if (gap(F.me, o) < gap(F.me, t)) t = o;
    dealt(F, t, m.amt); m.left--;
  }
  F.me.marks = F.me.marks.filter(m => m.left > 0);
  if (F.ctx.K.store && F.me.stored > 0) { F.me.marks.push({ amt: Math.trunc(F.me.stored / F.ctx.K.store.n), left: F.ctx.K.store.n }); F.me.stored = 0; }
  const rh = F.ctx.K.rhythm; if (rh && F.me.hp > rh.above * F.me.mx) addStatus(F, F.me, rh.b);
  emit(F, "tstart", null, -1, false, 0); flame(F, null);
  if (F.me.buffs.some(s => s.b.start)) { F.me.buffs = F.me.buffs.filter(s => !s.b.start); refreshSide(F, F.me); }
  for (const a of F.ctx.K.ownStart) for (const o of foesNear(F, F.me, a.r)) for (const b of a.buffs) applyBuffRow(F, o, b, F.rng);
  for (const t of F.ctx.K.turn) {
    if (round < t.first || (t.count >= 0 && round >= t.first + t.count)) continue;
    const n = t.perEl >= 0 ? F.me.skills.filter(s => s.sk.el === t.perEl && s.sk.fr > 0).length : 1;
    for (let i = 0; i < n; i++) addStatus(F, F.me, t.b);
  }
}
function kitTurnEnd(F) {           // the player's turn ends: hits around it
  fireOrbs(F); emit(F, "tend", null, -1, false, 0);
  for (const [key, c] of F.me.fire) if (--c.t <= 0) F.me.fire.delete(key);
  F.me.mines = F.me.mines.filter(m => --m.turns > 0);
  for (const o of F.units) if (o.link && !o.gone && --o.clone <= 0) park(o);
  for (const o of F.units) if (o !== F.me) { o.zeal = null; o.hurtMe = 0; }
  for (const a of F.ctx.K.ownEnd) for (const o of foesNear(F, F.me, a.r)) { kitHit(F, o, a.h, 1); if (o.hp > 0 && o.buffs.some(s => s.b.id === a.need)) applyBuffRow(F, o, a.b, F.rng); }
}
function endFoe(F, g) {           // end of an enemy's turn, then auras that wait for it (order assumed)
  endTurn(F, g); if (g.blindHit) { g.blindHit = false; g.buffs = g.buffs.filter(s => !s.b.blind); refreshSide(F, g); } if (g.hp <= 0 || (F.M.surv && F.me.hp <= 0)) return;
  for (const a of F.ctx.K.aura) if (gap(g, F.me) <= a.r) {
    if (a.h) kitHit(F, g, a.h, 1);
    const n = a.hi > a.lo ? a.lo + F.rng.int(a.hi - a.lo + 1) : a.lo;
    for (let i = 0; i < n; i++) for (const b of a.buffs) applyBuffRow(F, g, b, F.rng);
  }
}

// Fight.hit: expected values (rng is None in the reference). Modifiers and procs are rows of the charms in the set.
function hit(F, d, fr, fx, el, tech, mult) {
  const ctx = F.ctx, me = F.me;
  if (tech) for (const m of ctx.hitMods) {
    let n = 0;
    for (const st of m.statuses) n += st === "any" ? debuffN(d) : st === "burn" ? ((d.burn && d.burn.turns > 0) ? 1 : 0) : st === "control" ? (d.ctrl_p > 0 ? 1 : 0) : 0;
    mult *= 1 + m.per * Math.min(m.max, n);
  }
  const arenaMult = F.M.arena ? 0.2 * (F.turn >= 12 ? 1 + 0.1 * (F.turn - 11) : 1) : 1;
  let add = 0, xf = 0, vul = (el === EL.None ? d.pvul || 0 : 0) + F.strikeVul; if (F.dotTick) { add += ctx.K.dotAdd; xf += ctx.K.dotFlat; }                   // conditional bonuses join the additive StatusDmgAddPer / StatusDmgVulnerablePer sums
  if (tech) {
    const K = ctx.K; add += F.castAdd; xf += F.castFlat;
    if (F.hpBonus) add += hpBonus(d, F.hpBonus);
    if (K.debuffAdd) { const p = debuffP(d); add += K.debuffAdd * p; xf += K.debuffFlat * p; }
    if (d.sigil > 0) { for (const s of K.sigil) { vul += s.add * d.sigil; xf += s.flat * d.sigil; } d.sigil = 0; }
    if (F.defDiff) { const t = tabOf(F, d); add += Math.min(F.defDiff.max, Math.max(0, Math.floor(((F.defDiff.spd ? t.spd / Math.max(1, t.foeSpd) : t.def / Math.max(1, t.foeDef)) - 1) / F.defDiff.unit + 1e-9)) * F.defDiff.per); }
  }
  if (tech) {
    for (const m of F.mods) { const c = condK(F, m, d, el); if (c > 0) { add += m.add * c; xf += m.flat * c; } }
    if (d.nextVul > 0) { vul += d.nextVul; d.nextVul = 0; }
    if (d.zeal) { vul += d.zeal.add; xf += d.zeal.flat; if (--d.zeal.n <= 0) d.zeal = null; }
  }
  if (d.hex) { add += d.hex.def.add; xf += d.hex.def.flat; }
  const tb = tabOf(F, d); let den = tb.den;
  if (tech && ctx.K.ign) { const g = ctx.K.ign, x = 1 + g.per * Math.min(g.max, me.buffs.filter(s => s.b.pos).length); den = tb.atk / (tb.atk + Math.max(0, tb.foeDef - tb.foeDef * g.frac * x - g.fixed * x)); }
  const dmg = baseDmg(ctx, tb, fr, fx, el, xf, tech && F.basis >= 0 ? F.basis : tb.atk, den) * (mult * (me.dmgMult + add) * (d.vuln + vul) * arenaMult);
  dealt(F, d, dmg); if (tech) F.castDmg += dmg;
  if (tech && ctx.K.suck > 0 && F.M.surv && me.hp > 0) me.hp = Math.min(me.mx, me.hp + Math.trunc(Math.min(ctx.K.suckCap * me.mx, dmg * ctx.K.suck + ctx.K.suckFlat * fr)));
  if (tech && F.M.surv && me.hp > 0) for (const s of d.buffs) if (s.b.leech) me.hp = Math.min(me.mx, me.hp + Math.trunc(Math.min(.5 * me.mx, dmg * s.b.leech)));          // Blood Source
  if (me.lifesteal > 0 && F.M.surv && me.hp > 0) me.hp = Math.min(me.mx, me.hp + Math.trunc(dmg * me.lifesteal));
  if (!tech) return;
  if (F.suck > 0 && F.M.surv && me.hp > 0) me.hp = Math.min(me.mx, me.hp + Math.trunc(Math.min(.5 * me.mx, dmg * F.suck)));
  for (const h of ctx.K.hitBuffs) if (h.el < 0 || h.el === el) applyBuffRow(F, d, h.b, F.rng);
  for (const t of ctx.hitTrig) {
    if (t.filterEl !== undefined && el !== t.filterEl) continue;
    if (t.counter) { me.counters[t.key] = (me.counters[t.key] || 0) + 1; if (me.counters[t.key] < t.counter) continue; me.counters[t.key] -= t.counter; }
    for (const o of t.ops) {
      if (o.phase !== "hit") continue;
      if (o.op === "extra_hit") hit(F, d, o.fr, o.fx, o.el, false, t.chance * (t.crit ? tb.pc : 1) * (o.hp ? 1 + hpBonus(d, o.hp) : 1));
      else if (o.op === "delay" && !(o.skipResil && d.resil)) d.t += o.frac * d.interval * tabOf(F, d).ec(o.base) * t.chance;
    }
  }
  if (F.ons.length) emit(F, "hit", d, el, F.single, dmg, tb.pc);
  if (d.stance && F.M.surv && !F.inStance && d.hp > 0 && me.hp > 0) { F.inStance = true; monHit(F, d, d.stance, 1); F.inStance = false; }          // counterattack stance; its own hit is not answered again
}

function breakHit(F, d, v) {       // resilience bar: each strike of a break skill removes max(1, v); at 0 the monster takes min(hpPct x MaxHp, atkPct x player ATK) and the bar refills after `reset` own turns
  const ri = d.kind.rinfo; if (!ri || !d.resil) return;
  d.bar -= Math.trunc(Math.max(1, v * (1 + (F.ctx.A.BreakResiliencePercent || 0))));      // game: -(int)max(1, rate x BreakResilience x (1 + BreakResiliencePercent) x skillFactor)
  if (d.bar <= 0) {
    d.bar = 0; d.resil = false; d.rLeft = ri.reset;
    const dmg = Math.max(0, Math.min(ri.hpPct * d.kind.stats.MaxHp, ri.atkPct * F.ctx.A.Attack));
    dealt(F, d, dmg);
    if (F.M.surv) {                        // ATK -10% for 1 of its turns (status 24278), and it casts its own skill on the player (timing: assumed immediate)
      addStatus(F, d, F.M.atkDown);
      const sk = F.M.mskills[ri.selfSkill];
      if (sk && d.hp > 0) monsterSelfCast(F, d, sk);
    }
  }
}
function control(F, d, base, w = 1) {
  if (d.resil) return;
  const p = tabOf(F, d).ec(base) * (F.M.arena ? 0.3334 : 1) * w;
  d.ctrl_p = 1 - (1 - d.ctrl_p) * (1 - p);
}

function freeAt(M, o, x, y, units) {
  const b = o.kind.body;
  for (const c of b) if (!M.ground[idx(x + c[0], y + c[1])]) return false;
  for (const u of units) if (u !== o && !corpse(M, u)) for (const c of u.kind.body) for (const d of b)
    if (u.x + c[0] === x + d[0] && u.y + c[1] === y + d[1]) return false;
  return true;
}
const cellIn = (o, mark, gen) => { for (const c of o.kind.body) if (mark[idx(o.x + c[0], o.y + c[1])] === gen) return true; return false; };
const areaMark = new Int32Array(GN); let AGEN = 0;

function gap(a, b) {
  let d = 1e9;
  for (const c of a.kind.body) for (const e of b.kind.body) { const v = Math.abs(a.x + c[0] - b.x - e[0]) + Math.abs(a.y + c[1] - b.y - e[1]); if (v < d) d = v; }
  return d;
}

function cast(F, s, px, py, cx, cy, rng) {
  const { M, me, units, ctx } = F, sk = s.sk, sh = s.shape;
  const tx = px + cx, ty = py + cy;
  const rx = cx - me.centre[0], ry = cy - me.centre[1];
  const d = facingIdx(rx, ry, me.face);
  me.face = d;
  const foes = units.filter(o => o.side !== me.side && !o.gone && !corpse(F.M, o));
  let areas, picks = null;
  if (sh.waves) {
    picks = sh.pick.map(c => { rotate(c[0], c[1], d, 0, 0); return [tx + RX, ty + RY]; });
    areas = picks.map(p => sh.areas[0].map(c => [p[0] + c[0], p[1] + c[1]]));
  } else {
    areas = sh.areas.map(a => a.map(c => {
      if (sh.anchor === 0 && s.id !== 14074) { rotate(c[0], c[1], d, 0, 0); return [tx + RX, ty + RY]; }
      rotate(c[0], c[1], d, me.centre[0], me.centre[1]); return [px + RX, py + RY];
    }));
  }
  const boost = 1 + me.burst; me.burst = 0;
  let el = sk.el; F.castFlat = 0; let nextAdd = 0;
  if (me.nextCast && sk.fr > 0) { nextAdd = me.nextCast.add; F.castFlat = me.nextCast.flat; el = me.nextCast.el; me.nextCast = null; }          // Frostcast
  const fall = sh.waves ? sk.falloff : sk.falloff;
  const seen = new Map(); const struck = [], k = sk.kit;
  F.castAdd = F.me.fnext + nextAdd; F.me.fnext = 0; F.hpBonus = sk.hpBonus; let part = 1; F.basis = -1; F.defDiff = k.defDiff; F.castDmg = 0; F.single = sk.single; F.suck = k.suck > 0 && (!k.suckNeed || hasSt(me, k.suckNeed)) ? k.suck : 0;
  if (sh.leap) { me.x = tx; me.y = ty; }          // lands first, then strikes
  if (k.stateNeed && hasSt(me, k.stateNeed)) F.castAdd += k.stateAdd;
  if (k.ramp) { F.castAdd += k.ramp.per * Math.min(k.ramp.max, s.casts); s.casts++; }
  if (k.chargeNeed > 0 && me.charge >= k.chargeNeed) { spendCharge(F, k.chargeNeed); F.castAdd += k.chargeAdd; }
  const used = k.chargeAll > 0 ? me.charge : 0, cm = 1 + k.chargeAll * used;          // all Charge: raises the hit, used up after it
  if (k.spendShield) { F.basis = 0; for (const x of me.shields) F.basis += x.amount; me.shields = []; }
  if (k.fireAbsorb) {          // Flare Eruption: takes in the burning grids around the target first
    const r = k.fireAbsorb.r; F.castAdd += k.fireAbsorb.add * Math.min(k.fireAbsorb.max, countFire(F, tx, ty, r));
    for (let dx = -r; dx <= r; dx++) for (let dy = -r; dy <= r; dy++) if (Math.abs(dx) + Math.abs(dy) <= r) me.fire.delete(fireKey(tx + dx, ty + dy));
    for (const o of foes) if (o.kind.body.some(b => Math.abs(o.x + b[0] - tx) + Math.abs(o.y + b[1] - ty) <= r)) o.burn = null;
  }
  const strike = o => {
    const n = seen.get(o) || 0; seen.set(o, n + 1);
    if (k.hex) { o.hex = { def: k.hex, left: k.hex.rounds, acc: 0 }; struck.push(o); return; }          // only marks the target
    const ex = k.execute && o.hp < k.execute.below * o.kind.stats.MaxHp ? 1 + k.execute.add : 1;
    if (k.etch) F.strikeVul = k.etch.per * o.etch;
    const add0 = F.castAdd; if (k.fireBonus) F.castAdd += k.fireBonus.add * countFire(F, o.x, o.y, k.fireBonus.r);
    hit(F, o, sk.fr, sk.fx, el, true, boost * Math.pow(1 - fall, Math.max(0, n - sk.fallSkip)) * cm * ex * part);
    F.castAdd = add0;
    if (k.etch) { F.strikeVul = 0; o.etch = Math.min(k.etch.max, o.etch + 1); }
    if (k.chargeHit > 0) gainCharge(F, k.chargeHit);
    if (k.coldBuff && o.buffs.some(s => s.b.id === k.coldBuff.need)) addStatus(F, me, k.coldBuff.b);
    if (sk.breakV) breakHit(F, o, sk.breakV);        // the bar drains before this strike's control roll (order assumed)
    if (sk.control && (n === 0 || sk.controlEach)) { control(F, o, sk.control + (sk.el === EL.Water && o.buffs.some(s => s.b.wet) ? 0.3 : 0)); if (F.ons.length) emit(F, "ailed", o, sk.el, false, 0, 1, tabOf(F, o).ec(sk.control)); }
    struck.push(o);
    for (const t of ctx.knock) for (const op of t.ops) if (op.op === "knockback" && !(op.skipResil && o.resil) && rng.random() < t.chance * op.chanceFactor) {
      const v = [o.x - me.x, o.y - me.y];
      const sd = facingIdx(v[0], v[1], me.face), nx = o.x + FACES[sd][0], ny = o.y + FACES[sd][1];
      if (freeAt(M, o, nx, ny, units)) { o.x = nx; o.y = ny; lacerate(F, o); mineCheck(F); }
    }
  };
  const inArea = (o, area) => { const g = ++AGEN; for (const c of area) areaMark[idx(c[0], c[1])] = g; return cellIn(o, areaMark, g); };
  const occupied = p => foes.some(o => o.kind.body.some(c => o.x + c[0] === p[0] && o.y + c[1] === p[1]));
  if (k.gather) {          // Hunter's Judgment: the chosen square is pulled in front of the caster, then every part strikes there
    const front = k.gather.map(c => { rotate(c[0], c[1], d, me.centre[0], me.centre[1]); return [me.x + RX, me.y + RY]; });
    const gd = o => Math.abs(o.x - me.x) + Math.abs(o.y - me.y);
    for (const o of foes.filter(o => o.hp > 0 && inArea(o, areas[0])).sort((a, b) => gd(a) - gd(b))) {
      if (o.resil || inArea(o, front)) continue;
      for (const p of [...front].sort((a, b) => Math.abs(a[0] - me.x) + Math.abs(a[1] - me.y) - Math.abs(b[0] - me.x) - Math.abs(b[1] - me.y))) if (freeAt(M, o, p[0], p[1], units)) { o.x = p[0]; o.y = p[1]; lacerate(F, o); mineCheck(F); break; }
    }
    areas = areas.map(() => front);
  }
  if (sk.mode === "waves") {
    for (let i = 0; i < sh.waves; i++) {
      let live = areas.filter((a, j) => occupied(picks[j]));
      if (!live.length) live = areas;
      const area = live[rng.int(live.length)];
      for (const o of foes) if (inArea(o, area)) strike(o);
    }
  } else if (sk.mode === "balls") {          // Lightning Grid: each ball lands on a different grid of the area and hits one random enemy within its reach
    const pool = areas[0].slice();
    for (let i = 0; i < sk.hitsN && pool.length; i++) {
      const c = pool.splice(rng.int(pool.length), 1)[0];
      const l = foes.filter(o => o.hp > 0 && o.kind.body.some(b => Math.abs(o.x + b[0] - c[0]) + Math.abs(o.y + b[1] - c[1]) <= sk.ballR));
      if (l.length) strike(l[rng.int(l.length)]);
    }
  } else if (sk.mode === "hop") {          // teleports next to a random enemy before each strike
    for (let i = 0; i < sk.hitsN; i++) {
      const l = foesNear(F, me, k.hop); if (!l.length) break;
      const o = l[rng.int(l.length)], spots = [];
      for (const b of o.kind.body) for (const f of FACES) { const x = o.x + b[0] + f[0], y = o.y + b[1] + f[1]; if (freeAt(M, me, x, y, units) && !spots.some(p => p[0] === x && p[1] === y)) spots.push([x, y]); }
      if (!spots.length) { if (gap(me, o) > 1) continue; } else { const p = spots[rng.int(spots.length)]; me.x = p[0]; me.y = p[1]; }
      strike(o);
    }
  } else if (sk.mode === "single") {
    const h = foes.filter(o => inArea(o, areas[0]));
    const times = sk.hitsRand ? 1 + F.rng.int(sk.hitsRand) : sk.hitsN;          // "hits 1 to 3 times at random"
    for (let i = 0; i < times; i++) if (h.length) { part = sk.hitF ? sk.hitF[i] : 1; strike(h[0]); }
  } else {
    const n = sk.slices ? sk.slices.length : sk.mode === "each" ? sk.hitsN : 1;      // slices: different parts of one attack, every part strikes
    for (let i = 0; i < n; i++) {
      const area = areas[sk.slices ? sk.slices[i] : Math.min(i, areas.length - 1)];
      part = sk.hitF ? sk.hitF[i] : 1;
      for (const o of foes.filter(o => inArea(o, area))) strike(o);
    }
    for (const op of sk.post) {
      if (op.op === "chain" && struck.length) {
        let last = struck[0]; const used = new Set([last]);
        for (let j = 0; j < op.jumps; j++) {
          const nearL = foes.filter(o => (op.revisit ? o !== last : !used.has(o)) && gap(o, last) <= op.range);      // revisit: linked hits with Repeat, any enemy but the one just hit
          if (!nearL.length) break;
          last = nearL[rng.int(nearL.length)]; used.add(last); strike(last);
        }
      } else if (op.op === "pull") {
        const dd = (p, q) => Math.abs(p[0] - q[0]) + Math.abs(p[1] - q[1]);
        const tgt = [tx, ty], r = op.radius;
        for (const o of [...new Set(struck)].sort((a, b) => dd([a.x, a.y], tgt) - dd([b.x, b.y], tgt))) {
          if (op.skip_resilient && o.resil) continue;
          const spots = [];
          for (let x = -r; x <= r; x++) for (let y = -r; y <= r; y++) if (Math.abs(x) + Math.abs(y) <= r) spots.push([tx + x, ty + y]);   // diamond 1/3/5/3/1 for r=2
          spots.sort((a, b) => dd(a, tgt) - dd(b, tgt));
          for (const p of spots) {
            if (dd(p, tgt) >= dd([o.x, o.y], tgt)) break;
            if (freeAt(M, o, p[0], p[1], units)) { o.x = p[0]; o.y = p[1]; lacerate(F, o); mineCheck(F); break; }
          }
        }
      }
    }
  }
  for (const t of ctx.castTrig) {
    if (t.filterEl !== undefined && sk.el !== t.filterEl) continue;
    if (!struck.length) continue;
    for (const op of t.ops) if (op.op === "burn") burnGround(F, areas.flat(), new Set(struck), op, op.turns, t.chance);
  }
  if (k.burn) burnGround(F, areas.flat(), new Set(struck), k.burn.h, k.burn.turns, k.burn.p);          // the Technique leaves burning ground under what it struck
  if (k.fireExtra) for (const o of foes) if (o.hp > 0) {          // Emberfall Inferno: one extra hit for each burning grid of its area next to the enemy
    let w = 0; const seen = new Set();
    for (const c of areas.flat()) { const key = fireKey(c[0], c[1]); if (seen.has(key)) continue; seen.add(key); if (o.kind.body.some(b => Math.abs(o.x + b[0] - c[0]) + Math.abs(o.y + b[1] - c[1]) <= k.fireExtra.r)) w += fireAt(F, c[0], c[1]); }
    if (w > 0) kitHit(F, o, k.fireExtra.h, w);
  }
  for (const a of k.also) for (const o of foes.filter(o => { if (a.atMe) return (a.sq ? gapSq(o, me) : gap(o, me)) <= a.r; for (const b of o.kind.body) { const x = Math.abs(o.x + b[0] - tx), y = Math.abs(o.y + b[1] - ty); if ((a.sq ? Math.max(x, y) : x + y) <= a.r) return true; } return false; })) { hit(F, o, a.h.fr, a.h.fx, a.h.el, true, boost); struck.push(o); }
  if (k.perDebuff) for (const o of new Set(struck)) { const n = debuffN(o); for (let i = 0; i < k.perDebuff.max; i++) { const w = Math.min(1, n - i); if (w > 0) hit(F, o, k.perDebuff.h.fr, k.perDebuff.h.fx, k.perDebuff.h.el, true, boost * w); } }
  if (k.eroTick) for (const o of new Set(struck)) for (let i = 0; i < k.eroTick; i++) for (const dt of [...o.dots]) if (dt.ero && dt.turns > 0 && o.hp > 0) tickDot(F, o, dt);      // Erosion already on the target goes off again
  if (k.eroBurst) for (const o of new Set(struck)) for (const dt of [...o.dots]) if (dt.ero) while (dt.turns > 0 && o.hp > 0) { tickDot(F, o, dt); dt.turns--; }
  if (used > 0) spendCharge(F, used);
  if (sk.fr2 > 0) for (const o of new Set(struck)) hit(F, o, sk.fr2, sk.fx2, sk.el, true, boost);
  if (F.ctx.K.lacCast.includes(s.id)) for (const o of new Set(struck)) lacerate(F, o);          // Rupture Storm: a launch sets Laceration off once
  if (me.buffs.some(x => x.b.next)) { me.buffs = me.buffs.filter(x => !x.b.next); refreshSide(F, me); }      // used up by this Technique
  F.castAdd = 0; F.hpBonus = null; F.basis = -1; F.defDiff = null; F.suck = 0;
  if (k.nextVul > 0) for (const o of new Set(struck)) o.nextVul = k.nextVul;
  if (k.spendShield) shieldSync(F);
  if (k.dmgShield && F.M.surv) pushShield(F, k.dmgShield.id, Math.trunc(Math.min(k.dmgShield.cap * me.mx, F.castDmg * k.dmgShield.frac)), k.dmgShield.rounds);
  if (sk.buffs.length || sk.dots.length) {         // statuses a damaging skill leaves on the enemies it struck
    const uniq = [...new Set(struck)];
    for (const b of sk.buffs) for (const o of (b.self ? [me] : uniq)) if (applyBuffRow(F, o, b, rng) && !b.self) { if (b.taunt && F.nUnits) o.tauntBy = me; if (b.debuff) emit(F, b.ail ? "ailed" : "debuffed", o, sk.el, false, 0); }
    for (const dt of sk.dots) for (const o of uniq) {
      const pr = (dt.er ? tabOf(F, o).ec(dt.chance) : dt.chance) * (F.M.arena ? 0.3334 : 1);
      const old = o.dots.find(x => x.id === dt.id);
      if (old) {          // Erosion (Dark): inflicted again with the same skill, the durations add up (entry 24037); the expected number of ticks is kept
        const p0 = old.turns > 0 ? old.pr : 0, p1 = 1 - (1 - p0) * (1 - pr);
        const turns = dt.el === EL.Dark && p1 > 0 ? Math.min(100, Math.round((p0 * Math.max(0, old.turns) + pr * dt.turns) / p1)) : dt.turns;
        old.pr = p1; old.turns = turns; old.fr = dt.fr; old.fx = dt.fx; old.el = dt.el; }
      else o.dots.push({ id: dt.id, turns: dt.turns, fr: dt.fr, fx: dt.fx, el: dt.el, pr, ero: dt.el === EL.Dark, late: 0, ev: "" });
      if (F.ons.length) { emit(F, "debuffed", o, dt.el, false, 0, 1, pr); if (dt.el === EL.Dark) emit(F, "eroded", o, dt.el, false, 0, 1, pr); }
    }
  }
  for (const l of k.leave) for (const o of new Set(struck)) if (rng.random() < tabOf(F, o).ec(l.p)) for (const a of l.a) addDot(F, o, a, true);
  if (M.surv) hpSync(F);
  return struck;
}
function applyBuffRow(F, u, b, rng) {        // chance (x effect rate on enemies); certain statuses use no random draw
  const c = b.chance + (b.root && u.buffs.some(s => s.b.wet) ? 0.3 : 0);          // Wet: more likely to be Frozen or Rimebound
  const p = (b.self ? c : (b.er ? tabOf(F, u).ec(c) : c)) * (F.M.arena && u !== F.me ? 0.3334 : 1);
  if (p >= 1 || rng.random() < p) { addStatus(F, u, b); return true; } return false;
}

// ---- survival: a monster skill hits the player (expected values, like the player's own hits). Targets only the player; skills with no damage factor only apply their self statuses.
// Pretend teammate (M.ally, off by default; a fight really has one character): a copy of the caster's HP that takes every monster Technique the caster takes.
// Returns what the caster takes over for them (Oath of Vigil, Covenant Aegis). Assumed throughout: see notes/facts.md SW026.
function allyOf(F) { return F.me.ally || (F.me.ally = { mx: F.me.mx, hp: F.me.mx, vigil: false, aegis: 0, shared: false, revived: false, calm: 0 }); }
function allyTurn(F) {          // the caster's turn starts
  const a = allyOf(F), K = F.ctx.K; a.vigil = K.vigil > 0 && a.hp > 0; if (a.aegis > 0) a.aegis--; if (a.calm > 0) a.calm--;
}
function allyHit(F, dmg) {
  const a = allyOf(F), K = F.ctx.K; if (a.hp <= 0) return 0;
  if (a.aegis > 0) return dmg / (1 + K.aegis.red);
  let d = a.calm > 0 ? dmg * (1 - K.revive.cut) : dmg, extra = 0;
  if (a.vigil) { extra = d * K.vigil; d -= extra; }
  a.hp -= d;
  if (K.aegis && !a.shared && a.hp > 0 && a.hp < K.aegis.below * a.mx) { a.shared = true; a.aegis = 1; }
  if (a.hp <= 0 && K.revive && !a.revived) { a.revived = true; a.hp = K.revive.heal * a.mx; a.calm = K.revive.turns; }
  return extra;
}
function monHit(F, g, sk, mult) {
  const me = F.me, K = F.ctx.K, tab = inTabOf(F, g), fx = F.st.fixedMon * sk.fxk;
  if (me.shadow) return;          // Shadow Form: immune
  const n0 = (tab.atk * sk.fr + fx) * tab.den;
  let red = me.red || 0, flat = tab.flat;
  if (K.tauntRed > 0 && g.buffs.some(s => s.b.taunt)) { red += K.tauntRed; flat -= K.tauntFlat; }
  if (K.cold.length) { const c = g.buffs.find(s => s.b.id === COLD); if (c) for (const o of K.cold) { red += o.red * (1 + o.per * Math.min(10, c.stacks)); flat -= o.flat; } }
  for (const m of F.reds) { const c = condK(F, m, g, sk.el); if (c > 0) { red += m.add * c; flat -= m.flat * c; } }
  for (const s of me.buffs) if (s.b.boost) { let own = 0; for (const m of s.b.mods) if (m.prop === "StatusDmgReducePer") own += m.v; red += Math.max(0, red - own) * s.b.boost; }      // Protective Rune: other reductions count for more
  let dg = 1; for (const s of me.buffs) if (s.b.dodge) dg *= 1 - s.b.dodge;
  for (const s of g.buffs) if (s.b.blind) { dg *= 1 - s.b.blind; g.blindHit = true; }          // Blind: the next damaging Technique may miss
  const calc = () => (n0 + Math.max(-F.ctx.FL * n0, flat * sk.fr)) * tab.mel[sk.el] * mult * arenaK(F) / Math.max(0.1, 1 + red) * (1 - me.fin) * dg;
  let dmg = calc();
  if (me.ward && dmg > me.ward.above * me.mx) { red += me.ward.add; flat -= me.ward.flat; me.ward = null; dmg = calc(); }          // Spirit Mark: used up by the first big hit
  if (me.guard > 0) { const a = Math.min(me.guard, dmg * K.guard.frac); me.guard -= a; dmg -= a; if (me.guard <= 0 && me.totem && !me.totem.gone) unitGone(F, me.totem); }
  if (F.M.ally) dmg += allyHit(F, dmg);
  let rest = dmg; const shielded = me.shields.length > 0;                                          // shields absorb first (oldest first), the rest hurts
  const react = shielded ? me.skills.filter(s => s.sk.kit.react && me.shields.some(x => x.id === s.sk.kit.react.id)) : [];
  for (const s of me.shields) { const a = Math.min(s.amount, rest); s.amount -= a; rest -= a; }
  if (me.shields.length) { me.shields = me.shields.filter(s => s.amount > 0); shieldSync(F); }
  me.hp -= rest; F.taken += rest; g.hurtMe += rest;
  if (K.store) me.stored += Math.trunc(dmg * (K.store.pct + K.store.per * me.skills.filter(s => s.el === EL.Water && s.sk.fr > 0).length));
  if (K.surge && me.surged < K.surge.lim && F.rng.random() < K.surge.per * me.skills.filter(s => s.el === EL.Water && s.sk.fr > 0).length) { me.surged++; me.t = Math.max(F.now, me.t - K.surge.frac * me.interval); }          // Surging Tide
  if (me.hp <= 0) cheatDeath(F); afterHit(F); hpSync(F);
  if (me.hp <= 0) return;
  if (rest > 0) lostHp(F, g, rest);
  // reactions to a Technique hit (order assumed): own statuses, reflected damage, counterattacks
  for (const h of K.hurt) { const w = h.block ? tab.block : 1; if (w > 0 && (w >= 1 || F.rng.random() < w)) applyBuffRow(F, h.b.self ? me : g, h.b, F.rng); }
  for (const s of react) applyBuffRow(F, g, s.sk.kit.react.b, F.rng);
  for (const s of K.sigil) g.sigil = 1 - (1 - g.sigil) * (1 - tab.block * tabOf(F, g).ec(s.chance));
  if (shielded) for (const r of K.reflect) kitHit(F, g, { fr: r.frac, fx: r.fixed, el: r.el, byDef: false }, 1, 0, 0, dmg);
  if (F.ons.length && rest > 0) emit(F, "hurt", g, -1, false, rest);
  for (let i = 0; i < K.counters.length; i++) {
    const c = K.counters[i];
    if (c.near > 0 && gap(me, g) > c.near) continue;
    if (c.every > 0) { if (++me.kcnt[i] < c.every) continue; me.kcnt[i] = 0; }
    const w = c.chance * (c.block ? tab.block : 1); if (w > 0) { counterHit(F, g, c.h, w, c.r, c.aroundMe, 0); if (g.hp > 0) for (const b of c.buffs) applyBuffRow(F, g, b, F.rng); }
  }
  const cs = me.counterState;
  if (cs && cs.charges > 0 && cs.turns > 0) {
    if (cs.charges < 99 && cs.chance < 1) { counterHit(F, g, cs.h, cs.chance * cs.live, cs.r, false, cs.stun, cs.tech); cs.live *= 1 - cs.chance; }      // a stance that ends when it fires: weighted with the chance that it is still up
    else { counterHit(F, g, cs.h, cs.chance, cs.r, false, cs.stun, cs.tech); cs.charges--; }
  }
}
// a shield status: BattleFormulaHandler.HandleAndAdditionStatusProps = (long)(Defence x ShieldByDefence) + (long)SkillFixedShield, x (1 + StatusShieldAddPercent) + StatusFixedShieldAdd, x (1 + FinalShieldScale). Re-cast of the same status replaces it.
function healAmount(M, A, h) {        // BattleFormulaHandler.Cure: (MaxHp x SkillCureByHp + SkillFixedCure) x (1 + CureAdd), CureAdd soft-capped, then + FinalCureScale x that
  let x = (A.CureAddPercent || 0) + (A.BeCureAddPercent || 0) + (A.BaseCureAdd ? (A.CureAdd || 0) / A.BaseCureAdd : 0) + (A.BaseBeCureAdd ? (A.BeCureAdd || 0) / A.BaseBeCureAdd : 0);
  if (x > M.cureCap.t) x = M.cureCap.t + (x - M.cureCap.t) * M.cureCap.o / x;
  let num = A.MaxHp * h.byHp + h.fixed;
  num *= 1 + x;
  num += (A.FinalCureScale || 0) * num;
  return Math.trunc(Math.max(0, num));
}
function healMe(F, h, mult = 1) {
  if (F.me.shadow) return 0;
  const me = F.me, A = me.bsig ? applyStats(F.ctx.A, foldMods(me.buffs)) : F.ctx.A;
  const swiftHeal = F.M.arena && F.turn >= 12 ? Math.max(0, 1 - 0.2 * (F.turn - 11)) : 1;
  const v = Math.trunc(healAmount(F.M, A, h) * mult * swiftHeal), hs = F.ctx.K.healShield;
  if (hs && me.hp > 0) { const old = me.shields.find(s => s.id === hs.id); pushShield(F, hs.id, v + (old ? old.amount : 0), hs.rounds, true); return v; }
  me.hp = Math.min(A.MaxHp, me.hp + v); hpSync(F); return v;
}
function lostHp(F, g, x) {        // every "lost" row: one step per share of max HP lost
  for (let i = 0; i < F.ons.length; i++) { const E = F.ons[i], st = F.me.onSt[i]; if (E.ev !== "lost") continue;
    st.acc += x / F.me.mx; while (st.acc >= E.unit - 1e-9) { st.acc -= E.unit; for (const a of E.acts) act(F, a, g, 1, 0, 1); } }
}
function afterHit(F) {        // heal passives that react to HP: first lethal hit leaves 1 HP and heals once; a potion below the HP threshold
  const me = F.me, hl = F.hl;
  if (me.hp <= 0) for (const l of hl.lethal) if (!l.used) { l.used = true; me.hp = 1; for (const b of F.ctx.K.lethal) addStatus(F, me, b); healMe(F, l.e.h); if (l.e.purge) { me.buffs = me.buffs.filter(s => !s.b.dispel); refreshSide(F, me); } break; }
  const p = hl.potion;
  if (p && me.hp > 0 && p.count > 0 && me.hp < p.below * me.mx) { p.count--; healMe(F, p.h, p.mult); potSync(F); }
}
function addShield(F, sh) {
  const me = F.me, A = me.bsig ? applyStats(F.ctx.A, foldMods(me.buffs)) : F.ctx.A;
  let num = Math.trunc(A.Defence * sh.byDef) + Math.trunc(sh.fixed) + Math.trunc((sh.byHp || 0) * A.MaxHp);
  num = Math.max(0, num * (1 + (A.StatusShieldAddPercent || 0)) + (A.StatusFixedShieldAdd || 0));
  if (num > 0) num = Math.trunc(num);
  const fin = A.FinalShieldScale || 0; if (fin !== 0 && num !== 0) num = Math.max(0, Math.trunc(num * (1 + fin)));
  if (F.M.arena && F.turn >= 12 && num > 0) num = Math.trunc(num * Math.max(0, 1 - 0.2 * (F.turn - 11)));
  pushShield(F, sh.id, num, sh.rounds);
}
function monAreas(g, sh, sid, px, py, tx, ty, d) {
  if (sh.waves) {
    const picks = sh.pick.map(c => { rotate(c[0], c[1], d, 0, 0); return [tx + RX, ty + RY]; });
    return { picks, areas: picks.map(p => sh.areas[0].map(c => [p[0] + c[0], p[1] + c[1]])) };
  }
  return { picks: null, areas: sh.areas.map(a => a.map(c => {
    if (sh.anchor === 0 && sid !== 14074) { rotate(c[0], c[1], d, 0, 0); return [tx + RX, ty + RY]; }
    rotate(c[0], c[1], d, g.centre[0], g.centre[1]); return [px + RX, py + RY];
  })) };
}
function monCast(F, g, sk, px, py, cx, cy, rng) {
  const me = F.me, sh = sk.shape; if (!sh) return;
  const d = facingIdx(cx - g.centre[0], cy - g.centre[1], g.face); g.face = d;
  if (sk.mode === "self") { if (sk.stance) g.stance = sk.stance; for (const b of sk.buffs) if (b.self) applyBuffRow(F, g, b, rng); return; }
  if (sk.fr === 0 && sk.fxk === 0) return;
  const { picks, areas } = monAreas(g, sh, sk.id, px, py, px + cx, py + cy, d);
  const mine = F.nUnits ? F.units.filter(u => u.own && !u.gone) : [];
  const inArea = area => { const q = ++AGEN; for (const c of area) areaMark[idx(c[0], c[1])] = q; const h = cellIn(me, areaMark, q); if (mine.length) tg = mine.filter(u => !u.gone && cellIn(u, areaMark, q)); return h || tg.length > 0 ? (onMe = h, true) : false; };
  let cnt = 0, tg = [], onMe = true;                        // strikes on the player so far (falloff exponent)
  const strike = () => { if (onMe) { monHit(F, g, sk, Math.pow(1 - sk.falloff, cnt)); cnt++; } for (const u of tg) if (!u.gone && g.hp > 0) { const w = u.fallW === undefined || u.fallG !== F.castNo ? 1 : u.fallW * (1 - sk.falloff); u.fallW = w; u.fallG = F.castNo; unitHurt(F, g, sk, u, w); } };
  F.castNo = (F.castNo || 0) + 1;
  if (sk.mode === "waves") {
    for (let i = 0; i < sh.waves; i++) {
      let live = areas.filter((a, j) => [me, ...mine].some(u => u.kind.body.some(c => u.x + c[0] === picks[j][0] && u.y + c[1] === picks[j][1])));
      if (!live.length) live = areas;
      const area = live[rng.int(live.length)];
      if (inArea(area)) strike();
    }
  } else if (sk.mode === "single") {
    if (inArea(areas[0])) for (let i = 0; i < sk.hitsN; i++) strike();
  } else {
    const n = sk.slices ? sk.slices.length : sk.mode === "each" ? sk.hitsN : 1;
    for (let i = 0; i < n; i++) if (inArea(areas[sk.slices ? sk.slices[i] : Math.min(i, areas.length - 1)])) strike();
  }
  if (cnt > 0) for (const b of sk.buffs) if (!b.self && (b.chance >= 1 || rng.random() < b.chance)) addStatus(F, me, b);     // statuses the skill puts on the player when it strikes (chance as in the table: the player's effect resistance is NOT modelled)
  if (sk.knock > 0) { if (cnt > 0) pushUnit(F, g, me, sk.knock, sk.knockP); for (const u of mine) if (!u.gone && u.fallG === F.castNo) pushUnit(F, g, u, sk.knock, sk.knockP); }
}
function monsterSelfCast(F, g, sk) {        // the skill a monster casts on itself when its bar breaks: the first of its cells whose area covers the player
  const sh = sk.shape; if (!sh || sk.mode === "self") return;
  for (const c of sh.range) {
    const d = facingIdx(c[0] - g.centre[0], c[1] - g.centre[1], g.face);
    const { areas } = monAreas(g, sh, sk.id, g.x, g.y, g.x + c[0], g.y + c[1], d);
    const q = ++AGEN; for (const cell of areas[0]) areaMark[idx(cell[0], cell[1])] = q;
    if (cellIn(F.me, areaMark, q)) { monCast(F, g, sk, g.x, g.y, c[0], c[1], F.rng); return; }
  }
}

// Pet assist (what-if extension, NOT in the baseline): after a damaging cast, once per window, one struck enemy takes the pet's hit.
function petAssist(F, struck, rng, round) {
  const M = F.M, pet = M.pet, me = F.me;
  if (!pet || !struck.length) return;
  const [times, window] = pet.limit.v, key = Math.floor((round - 1) / window);
  if ((me.petUses[key] || 0) >= times) return;
  me.petUses[key] = (me.petUses[key] || 0) + 1;
  const o = struck[rng.int(struck.length)];
  const rank = pet.rank.v, f = pet.factor.v, cv = pet.rank_curve;
  hit(F, o, f * M.rc(cv, rank, "SkillAttack1"), M.petBase * M.rc(cv, rank, "SkillFixedAttack1") * f, EL[pet.el.v], false, 1);
}

// Ranking (same in rust/src/rules_engine.rs): score first, then fewer turns to kill. Survival fights count damage only up to the kill, so every
// build that clears a stage ties on damage. runFight's result carries `kill`: the turns until the last enemy fell (0 = not cleared), counted as the
// stage counts its limit - your own turns, or the average turns of the units (dead ones keep counting, summons of yours and clones left out).
// rankScore adds at most TIE (relative) for a quick kill, far below any real difference in damage; beats() is the "is it better" test of the search.
export const TIE = 1e-6;
export const rankScore = (score, kill, turns) => (kill > 0 ? score * Math.max(1, turns > 0 ? turns / kill : 1) * (1 + TIE * (1 - Math.min(kill, 1000) / 1000)) : score);
export const beats = (a, b, margin) => a > b * (1 + margin) || (a > b && a <= b * (1 + 2 * TIE));
function killTurns(F, n, ownTurns) {
  if (ownTurns) return Math.max(n, 0.5);
  let sum = 0, live = 0;
  for (const u of F.units) if (!u.own && u.t < 1e17) { sum += u.round; live++; }
  return Math.max(sum / live, 0.5);
}

export function runFight(M, order, charms, stageName, seed, turns, opts = {}) {
  const F = newFight(M, order, charms, stageName), { me, units } = F, rng = new Rng(seed);
  if (opts.suppressionMult) { F.suppression = opts.suppressionMult; me.dmgMult *= opts.suppressionMult; }      // kept when statuses change (it was lost at the first status before)
  F.rng = rng; F.turn = 1; F.castAdd = 0; F.basis = -1; F.defDiff = null; F.castDmg = 0; F.suck = 0; F.single = false; F.dotTick = false; let deathTurn = 0;
  kitStart(F);
  if (!opts.pet) M.petOff = true;
  const ai = M.data.ai;
  let n = 0, early = 0, missed = 0;
  // The stage says how its limit counts (facts RT001, RT003-RT006, same as rules_engine.rs): a stage with a player-turn limit (own_turns)
  // counts your own turns; every other one counts a fight-wide round, the average turns of the units still alive (summons left out).
  // `turns` is the limit; opts.rounds, if given, replaces it.
  const limit = opts.rounds || turns, ownTurns = !!M.data.stages[stageName].own_turns;
  for (;;) {
    if (ownTurns && n >= limit) break;
    F.turn = n + 1;
    if (M.surv && cleared(F)) break;          // every enemy is down
    let g = units[0];
    for (let i = 1; i < units.length; i++) if (units[i].t < g.t) g = units[i];
    if (!ownTurns) {
      let sum = 1, live = 0;
      for (let i = 0; i < units.length; i++) { const u = units[i]; if (!u.own && (i === 0 || u.hp > 0)) { sum += u.round; live++; } }
      if (sum / live > limit) break;
    }
    F.now = g.t; g.t += g.interval; g.round++;
    F.myTurn = g === me; if (g !== me) g.stance = null;          // a counterattack stance ends when its caster's turn comes again
    if (g !== me && g.rLeft > 0 && --g.rLeft === 0) { g.resil = true; g.bar = g.kind.bar0; }      // the bar refills after `reset` of the monster's own turns
    if (g.own) { unitTurn(F, g); continue; }
    const ready = g.skills.filter(s => g.round - s.last > s.cd);
    let budget = moveOf(g);
    if (g !== me && F.nUnits + (g.tauntBy ? 1 : 0) > 0) hideFor(F, g); else if (g !== me) me.hid = false;
    if (g !== me && M.surv) {                     // survival: dead monsters do nothing; every ready skill is cast in slot order (recorded fights, facts AI001)
      if (g.hp <= 0) { endTurn(F, g); continue; }
      if (g.burn && g.burn.turns > 0) { hit(F, g, g.burn.fr, g.burn.fx, EL.Fire, false, g.burn.pr); if (--g.burn.turns === 0) emit(F, "burn_end", g, EL.Fire, false, 0, 1, g.burn.pr); }
      for (const dt of [...g.dots]) if (dt.turns > 0) { tickDot(F, g, dt); dt.turns--; }
      g.ctrl_acc += g.ctrl_p; g.ctrl_p = 0;
      if (g.ctrl_acc >= 1) { g.ctrl_acc -= 1; emit(F, "thaw", g, -1, false, 0); if (g.hp > 0) endFoe(F, g); continue; }
      let acted = false;
      for (let k = 0; k < ready.length; k++) {
        const s = ready[k];
        const own = M.mskills[s.id];
        if (own && own.stance) {          // a stance needs no target: cast whenever ready
          s.last = g.round; g.stance = own.stance; emit(F, "foe_cast", g, own.el, false, 0); continue;
        }
        const best = choose(M, g, s, units, budget, s.near ? ai[MON_ID_NEAR] : g.prio[k === ready.length - 1 ? 1 : 0], rng);
        if (!best) continue;
        s.last = g.round; acted = true; budget -= best.steps; foeMoved(F, g, best.x, best.y); if (g.hp <= 0) break;
        const sk = M.mskills[s.id]; if (sk) { monCast(F, g, sk, best.x, best.y, best.cx, best.cy, rng); if (me.hp > 0 && g.hp > 0) emit(F, "foe_cast", g, sk.el, false, 0); }
        if (me.hp <= 0 || g.hp <= 0) break;
      }
      if (!acted) { const p = approach(M, g, units, budget); if (p) foeMoved(F, g, p[0], p[1]); }
      endFoe(F, g);
      if (me.hp <= 0) { deathTurn = n; break; }
      continue;
    }
    if (g !== me) {
      if (g.burn && g.burn.turns > 0) { hit(F, g, g.burn.fr, g.burn.fx, EL.Fire, false, g.burn.pr); if (--g.burn.turns === 0) emit(F, "burn_end", g, EL.Fire, false, 0, 1, g.burn.pr); }
      for (const dt of [...g.dots]) if (dt.turns > 0) { tickDot(F, g, dt); dt.turns--; }
      g.ctrl_acc += g.ctrl_p; g.ctrl_p = 0;
      if (g.ctrl_acc >= 1) { g.ctrl_acc -= 1; emit(F, "thaw", g, -1, false, 0); if (g.hp > 0) endFoe(F, g); continue; }
      let acted = false;
      for (let k = 0; k < ready.length; k++) {
        const s = ready[k];
        const best = choose(M, g, s, units, budget, s.near ? ai[MON_ID_NEAR] : g.prio[k === ready.length - 1 ? 1 : 0], rng);
        if (!best) continue;
        s.last = g.round; acted = true; budget -= best.steps; foeMoved(F, g, best.x, best.y); if (g.hp <= 0) break;
        emit(F, "foe_cast", g, -1, false, 0);
      }
      if (!acted) { const p = approach(M, g, units, budget); if (p) foeMoved(F, g, p[0], p[1]); }
      endFoe(F, g);
      continue;
    }
    let castAny = false, usedAny = false;
    kitTurnStart(F, g.round);
    if (M.surv) for (const e of F.hl.start) healMe(F, e.h);
    if (me.immo > 0) { if (--me.immo === 0) me.hp = Math.min(me.mx, me.hp + Math.trunc(F.ctx.K.phoenix.heal * me.mx)); else ready.length = 0; hpSync(F); }          // Immolation: no move, no cast
    F.again = false;
    for (let k = 0; k < ready.length || (F.again && ready.length); k++) {
      if (F.again) { F.again = false; k--; }
      const s = ready[k];
      if (M.surv && s.sk.heal) { if (me.hp < me.mx) { emit(F, "cast_pre", null, s.sk.el, s.sk.single, 0); castHeal(F, s); s.last = g.round; usedAny = true; emit(F, "cast", null, s.sk.el, s.sk.single, 0); } continue; }      // heal skills only cast on a target below full HP (item text)
      if (s.sk.mode === "self") {
        emit(F, "cast_pre", null, s.sk.el, s.sk.single, 0); selfCast(F, s);
        s.last = g.round; usedAny = true; emit(F, "cast", null, s.sk.el, s.sk.single, 0); continue;
      }
      if (s.sk.mode === "summon") {
        emit(F, "cast_pre", null, s.sk.el, s.sk.single, 0);
        if (s.sk.units) { const w = s.sk.units; if (!w.once || !s.usedOnce) { s.usedOnce = true; castUnits(F, s, w); } }
        else if (s.sk.summon) {
          const sm = s.sk.summon;
          if (!sm.once || !s.usedOnce) {
            const cnt = sm.count || 1;
            for (let ci = 0; ci < cnt; ci++) {
              me.summons.push({ turns: sm.life || 5, factor: sm.hit_factor || 0.45, atkMult: (sm.mult && sm.mult.Attack) || 1.0, el: s.sk.el });
            }
            if (sm.once) s.usedOnce = true;
          }
        } else {
          me.unsupported++;
        }
        s.last = g.round; usedAny = true; emit(F, "cast", null, s.sk.el, s.sk.single, 0); continue;
      }
      const prio = g.prio[k === ready.length - 1 ? 1 : 0];
      let best = null; const jk = s.sk.kit.jump;
      if (jk && hasSt(me, jk.need)) {          // Cinder Rend in Stealth: beside the enemy with the lowest DEF
        let t = null; for (const o of foesNear(F, g, jk.r)) if (!t || o.kind.stats.Defence < t.kind.stats.Defence) t = o;
        if (t) { const spots = []; for (const b of t.kind.body) for (const f of FACES) { const x = t.x + b[0] + f[0], y = t.y + b[1] + f[1]; if (freeAt(M, me, x, y, units)) spots.push([x, y]); }
          if (spots.length) { const p = spots[rng.int(spots.length)]; best = { x: p[0], y: p[1], cx: t.x + t.kind.body[0][0] - p[0], cy: t.y + t.kind.body[0][1] - p[1], steps: 0 }; g.x = p[0]; g.y = p[1]; meMoved(F); } }
      }
      if (!best) best = choose(M, g, s, units, budget, prio, rng);
      if (!best) { missed++; continue; }
      g.x = best.x; g.y = best.y; budget -= best.steps; if (best.steps > 0) meMoved(F);
      emit(F, "cast_pre", null, s.sk.el, s.sk.single, 0);
      const struck = cast(F, s, best.x, best.y, best.cx, best.cy, rng); s.last = g.round; castAny = true; usedAny = true;
      if (M.surv && s.sk.el === EL.Light) for (const l of F.hl.light) if (++l.cnt >= l.e.n) { l.cnt = 0; healMe(F, l.e.h); }
      F.ctx.K.chargeEl.forEach((c, i) => { if (s.sk.el === c.el && ++me.cel[i] >= c.n) { me.cel[i] = 0; gainCharge(F, c.gain); } });
      if (opts.pet) petAssist(F, struck, rng, g.round);
      if (s.sk.kit.recastNeed > 0 && me.charge >= s.sk.kit.recastNeed) { spendCharge(F, s.sk.kit.recastNeed); cast(F, s, best.x, best.y, best.cx, best.cy, rng); }
      for (let i = 0; i < s.sk.kit.recastN && struck.length && struck[0].hp > 0 && rng.random() < s.sk.kit.recastP; i++) cast(F, s, best.x, best.y, best.cx, best.cy, rng);
      const ag = s.sk.kit.again;          // cast again with a new target: after a kill (Shadow End), or by chance while faster than a target hit (Phantom Blitz)
      if (ag) { let last = struck; for (let i = 0; i < ag.n && last.length && (ag.kill ? last[0].hp <= 0 : last.some(o => { const t = tabOf(F, o); return t.spd > t.foeSpd; })) && (ag.p >= 1 || rng.random() < ag.p); i++) {
        const at = choose(M, g, s, units, budget, prio, rng); if (!at) break;
        g.x = at.x; g.y = at.y; budget -= at.steps; if (at.steps > 0) meMoved(F); last = cast(F, s, at.x, at.y, at.cx, at.cy, rng); } }
      followUp(F, me, struck);
      if (struck.length) emit(F, "cast_hit", struck[0], s.sk.el, s.sk.single, 0);
      emit(F, "cast", null, s.sk.el, s.sk.single, 0);
    }
    if (ready.length && !castAny) { const p = approach(M, g, units, budget); if (p && (p[0] !== g.x || p[1] !== g.y)) { g.x = p[0]; g.y = p[1]; meMoved(F); } }
    if (M.surv) {
      if (!usedAny) for (const e of F.hl.idle) healMe(F, e.h);
      for (const l of F.hl.lock) if (n >= l.until) { healMe(F, l.e.h); l.until = n + l.e.lock; }
      const p = F.hl.potion; if (p && (++p.t % p.every === 0) && p.count < p.cap) { p.count++; potSync(F); }
    }
    if (me.summons.length) {
      const liveE = units.filter(u => u.side === 1 && u.hp > 0);
      if (liveE.length) {
        liveE.sort((a, b) => (Math.abs(a.x - me.x) + Math.abs(a.y - me.y)) - (Math.abs(b.x - me.x) + Math.abs(b.y - me.y)));
        const d = liveE[0], tab = tabOf(F, d);
        const arenaSum = F.M.arena ? 0.6 * (F.turn >= 12 ? 1 + 0.1 * (F.turn - 11) : 1) : 1;
        for (const sm of me.summons) {
          if (d.hp <= 0) break;
          const dmg = Math.trunc(tab.atk * sm.atkMult * sm.factor * tab.den * tab.mel[sm.el] * arenaSum);
          if (dmg > 0) dealt(F, d, dmg);
          sm.turns--;
        }
      } else {
        for (const sm of me.summons) sm.turns--;
      }
      me.summons = me.summons.filter(sm => sm.turns > 0);
    }
    if (me.counterState) { me.counterState.turns--; if (me.counterState.turns <= 0 || me.counterState.charges <= 0) me.counterState = null; }
    kitTurnEnd(F);
    endTurn(F, me);
    if (!usedAny) for (const b of F.ctx.K.idle) addStatus(F, me, b);
    if (!usedAny && F.ctx.K.frost) { addStatus(F, me, F.ctx.K.frost.b); me.frosted = true; }          // Frost Guard
    if (F.ctx.K.chargeGain > 0) me.charge = Math.min(F.ctx.K.chargeCap, me.charge + F.ctx.K.chargeGain);
    n++;
    if (n === 4) early = me.dealt;
    if (me.shadow) { if (units.some(o => o.side !== me.side && o.hp > 0)) { me.hp = 0; deathTurn = n; break; } me.shadow = false; }          // Shadow Form is over: the fight was not won, so the caster dies
    if (M.surv && me.hp <= 0) { deathTurn = n; break; }          // a counterattack stance can kill during your own turn
  }
  if (M.surv && n < 4 && cleared(F)) early = me.dealt;
  if (M.surv && me.conv && me.hp > 0 && !units.some(o => o.side !== me.side && o.hp > 0)) for (const s of me.shields) if (s.id === me.conv) me.hp = Math.min(me.mx, me.hp + Math.trunc(s.amount));          // Soul Protection: a won fight gives back what is left of the shield made from HP (CalcConvertShieldConvertToHp)
  const out = M.surv ? [me.dealt, early, missed, Math.max(0, me.hp), deathTurn, F.taken, ...(M.ally ? [Math.max(0, allyOf(F).hp)] : [])]       // + player HP left, turn of death (0 = alive), damage taken
    : [me.dealt, early, missed];
  out.kill = M.surv && cleared(F) ? killTurns(F, n, ownTurns) : 0;
  return out;
}

// state test hook: tie set of one chooser call from a recorded case
export function chooserCase(M, c) {
  const st = M.stages[c.stage];
  const D = M.data;
  const units = [];
  const meKind = { body: M.playerBody, centre: M.playerCentre, move: D.player.move };
  const me = makeUnit(meKind, 0, c.pos[0][0], c.pos[0][1], 0, 1); me.centre = M.playerCentre; me.hp = c.hp[0];
  me.skills = [];
  units.push(me);
  st.units.forEach((u, i) => { const kind = st.kinds[u.kind]; const m = makeUnit(kind, 1, c.pos[i + 1][0], c.pos[i + 1][1], faceOf(u.face[0], u.face[1]), kind.interval); m.centre = kind.centre; m.hp = c.hp[i + 1]; units.push(m); });
  const g = units[c.g]; g.face = faceOf(c.face[0], c.face[1]);
  let s;
  if (c.g === 0) { const sk = M.skills[c.skill]; s = { id: sk.id, shape: sk.shape, geo: new Map() }; }
  else { const ks = g.kind.skills.find(x => x.id === c.skill); s = { id: ks.id, shape: ks.shape, geo: new Map() }; }
  const ties = [];
  const r = choose(M, g, s, units, c.budget, c.prio, { random: () => .5 }, ties);
  return r ? ties : null;
}
