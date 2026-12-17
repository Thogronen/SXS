// Fight core, a line-by-line port of the combat part of scripts/battle_sim.py (Unit ... run).
// Pure: units and rules in, units out. No page code, no table access.
// rng = null runs the expected-value fight (what the scores use); a PyRandom runs one rolled fight.
// Field names follow the Python so recorded units load as they are. Keep it in step with battle_sim.py
// until the numbers are settled; engine/test/compare.mjs checks that it does.

/** @typedef {Record<string, number>} Stats */

export function makeRules(raw) {
  const levelOffset = new Map(raw.LEVEL_OFFSET.map(([k, v]) => [k, v]));
  return {
    ...raw,
    levelOffset,
    levelOffsetMax: Math.max(...levelOffset.values()),
    readyAtStart: new Set(raw.READY_AT_START),
  };
}

const g = (o, k) => o[k] ?? 0;

function addTo(a, b, k = 1.0) {
  for (const p in b) a[p] = g(a, p) + b[p] * k;
  return a;
}

/** Same as battle_sim.Unit(stats, skills, level, side, player, procs, heal_scale). */
export function makeUnit(R, stats, skills, level, side, player, procs = null, heal_scale = 1.0) {
  procs = procs || {};
  const cd = {};
  for (const s of skills) if (s.cd && !R.readyAtStart.has(s.id) && !s.ready) cd[s.id] = s.cd + 1;
  const interval = 100000 / Math.sqrt(Math.max(1.0, stats.Speed));
  const u = {
    s: stats, skills, level, side, player, procs, heal_scale,
    max: stats.MaxHp, hp: stats.MaxHp,
    rank_scale: stats.RankScale ?? R.PLAYER_RANK_SCALE,
    shield: stats.MaxHp * g(procs, "shield0"),
    cd, skip: false, ctrl_acc: 0.0, ctrl_p: 0.0, summons: [],
    cheat: procs.cheat_death ?? false,
    interval, t: interval, dealt: 0.0, taken: 0.0, pet: null,
    turns: 0, casts: 0, stacks: 0, pet_shields: 0, uses: {}, buffs: [], weak: 0.0, hp_lost: 0.0,
    amp: 1.0, bless: null,
  };
  for (const s of skills) {
    if ("bless" in s && player) {                 // Void Blessing: "casts once before battle starts"
      const [frac, flat, turns] = s.bless;
      const bonus = u.max * frac + flat;
      u.shield += bonus;
      u.bless = [turns, bonus];
    }
  }
  return u;
}

/** A unit from a recorded state (deep-copied, so one recording can be replayed many times). */
export function loadUnit(state) {
  return structuredClone(state);
}

/** One hit. R.gap = [your side, monsters] is region_sim.GAP (power-gap damage multiplier); R.trace counts hits for explain(). */
export function hitDamage(R, a, d, frac, fixed, el, pvp, rng, block_bonus = 0.0) {
  if (R.trace) R.trace.hit(a, rng);
  const out = hitDamage0(R, a, d, frac, fixed, el, pvp, rng, block_bonus);
  if (R.gap) out[0] *= R.gap[a.player ? 0 : 1];
  return out;
}

function hitDamage0(R, a, d, frac, fixed, el, pvp, rng, block_bonus) {
  const A = a.s, D = d.s;
  const atk = A.Attack, deff = D.Defence;
  let n = (atk * frac + fixed) * atk / (atk + deff);
  const crit_p = Math.min(1, Math.max(0, .05 + g(A, "CritRatePercent") + g(A, "CritRatePercentValue") / A.BaseCritRatePercentValue
    - g(D, "CritAvoidPercent") - g(D, "CritAvoidPercentValue") / D.BaseCritAvoidPercentValue));
  const block_p = Math.min(1, Math.max(0, g(D, "BlockPercent") + block_bonus + g(D, "BlockPercentValue") / D.BaseBlockPercentValue
    - g(A, "BlockAvoidPercent") - g(A, "BlockAvoidPercentValue") / A.BaseBlockAvoidPercentValue));
  const flat = g(A, "DmgAdd") - g(D, "DmgReduce");
  n += Math.max(-R.FIXED_LIMIT * n, flat * frac);
  let add_, red, ma, mr;
  if (el === "None") {
    let sa = 0, sr = 0;
    for (const e of R.ELEMENTS) sa += g(A, e + "DamageAdd");
    for (const e of R.ELEMENTS) sr += g(D, e + "DamageReduce");
    add_ = sa / 5 / D.BaseElementReduce;
    red = sr / 5 / A.BaseElementAdd;
    ma = Math.max(0, g(A, "KongFuMaster") / D.BaseKongFuResistance);
    mr = Math.max(0, g(D, "KongFuResistance") / A.BaseKongFuMaster);
  } else {
    add_ = g(A, el + "DamageAdd") / D.BaseElementReduce;
    red = g(D, el + "DamageReduce") / A.BaseElementAdd;
    ma = Math.max(0, g(A, "ElementMaster") / D.BaseElementResistance);
    mr = Math.max(0, g(D, "ElementResistance") / A.BaseElementMaster);
  }
  n *= (1 + add_ + ma) / (1 + red + mr);
  const scale_a = g(A, d.player ? "PlayerDmgAddScale" : "MonsterDmgAddScale");
  const scale_d = g(D, a.player ? "PlayerDmgReduceScale" : "MonsterDmgReduceScale");
  n *= (1 + g(A, "DmgAddPercent") + scale_a) / Math.max(.1, 1 + g(D, "DmgReducePercent") + scale_d);
  if (!pvp) {
    const diff = a.level - d.level;
    const k = 1 + (R.levelOffset.get(Math.abs(diff)) ?? R.levelOffsetMax);
    n = diff > 0 ? n * k : n / k;
    const gap = a.rank_scale - d.rank_scale;
    n = gap > 0 ? n * (1 + gap) : n / (1 - gap);
  } else {
    n *= 1 + R.PVP_GAP;
  }
  const cm = Math.max(R.MIN_CRIT, 1 + g(A, "CritPowerPercent") - g(D, "CritAvoidPercent"));
  const bm = Math.max(R.MIN_BLOCK, 1 + g(D, "BlockValuePercent") - g(A, "BlockAvoidPercent"));
  if (rng === null) return [n * (block_p / bm + (1 - block_p) * (1 + crit_p * (cm - 1))), block_p];
  if (rng.random() <= block_p) return [n / bm, 1.0];
  return [n * (rng.random() <= crit_p ? cm : 1), 0.0];
}

const chance = (rng, p) => rng === null ? p : (rng.random() < p ? 1.0 : 0.0);

function effectChance(a, d, base) {
  return Math.min(1, base * (1 + g(a.s, "EffectRate") / a.s.BaseEffectRate)
    / Math.max(.1, 1 + g(d.s, "EffectDodge") / d.s.BaseEffectDodge));
}

function hurt(u, dmg) {
  const soak = Math.min(u.shield, dmg);
  u.shield -= soak;
  u.hp -= dmg - soak;
  u.taken += dmg;
  if (u.pet && u.pet.on === "hurt") {
    u.hp_lost += dmg - soak;
    while (u.pet_shields < u.pet.max && u.hp_lost >= u.pet.step * u.max * (u.pet_shields + 1)) {
      const [frac, flat] = u.pet.amount[0];
      u.pet_shields += 1;
      u.shield += (u.s.Defence * frac + flat) * u.heal_scale;
    }
  }
  if (u.hp <= 0 && u.cheat) { u.cheat = false; u.hp = u.max * .25; }
}

function pick(u, enemies, allies) {
  const value = (s) => {
    if ("heal" in s) return u.hp < .65 * u.max ? 1e9 : -1;
    if ("ally_heal" in s) return [u, ...allies].some(a => a.hp > 0 && a.hp < .65 * a.max) ? 1e9 : -1;
    if ("prebuff" in s || "bless" in s) return -1;
    if ("amp" in s) return (u.amp ?? 1.0) === 1.0 ? 5.5e6 : -1;
    if ("selfbuff" in s) return 5e6;
    if ("shield" in s) return u.shield <= 0 ? 1e8 : -1;
    if ("summon" in s) return u.summons.length === 0 ? 1e7 : -1;
    const n = Math.min(s.area, enemies.length);
    let sum = 0;
    for (const [f] of s.hits) sum += f;
    return sum * (s.each || s.hits.length === 1 ? n : (1 + .5 * (n - 1)));
  };
  const ready = [];
  for (const s of u.skills) {
    if (g(u.cd, s.id) <= 0) {
      const v = value(s);
      if (v > 0) ready.push([v, s]);
    }
  }
  ready.sort((x, y) => y[0] - x[0]);          // stable, like Python's sorted(reverse=True)
  return ready.map(x => x[1]);
}

function addStats(u, stats, sign = 1) {
  u.s = { ...u.s };                            // stats objects are shared between fights
  addTo(u.s, stats, sign);
}

function petTrigger(R, u, hit, enemies, pvp, rng) {
  const pet = u.pet;
  if (pet === null || pet === undefined) return;
  if (hit === null) {
    if (pet.on === "ally")
      u.hp = Math.min(u.max, u.hp + (u.max * pet.heal[0] + pet.heal[1]) * (1 + g(u.s, "CureAddPercent")) * u.heal_scale);
    return;
  }
  if (pet.on !== "damage" || hit.length === 0) return;
  if ("limit" in pet) {
    const [times, window] = pet.limit;
    const key = Math.floor((u.turns - 1) / window);
    if (g(u.uses, key) >= times) return;
    u.uses[key] = g(u.uses, key) + 1;
  }
  const order = enemies.filter(t => hit.includes(t)).concat(enemies.filter(t => !hit.includes(t)));
  for (const t of order.slice(0, pet.area)) {
    let dmg = hitDamage(R, u, t, pet.hit[0], pet.hit[1], pet.el, pvp, rng)[0];
    if (pet.large && t.s.Resilience) dmg *= 1 + pet.large;
    hurt(t, dmg);
    u.dealt += dmg;
  }
  if ("weaken" in pet) {
    const [base, cut] = pet.weaken;
    const p = effectChance(u, order[0], base);
    if (rng === null) order[0].weak = Math.max(order[0].weak, p * cut);
    else if (rng.random() < p) order[0].weak = cut;
  }
}

function act(R, u, enemies, pvp, rng, allies) {
  for (const k in u.cd) u.cd[k] -= 1;
  for (const s of pick(u, enemies, allies)) {
    if (s.cd) u.cd[s.id] = s.cd + 1;
    if ("ally_heal" in s) {
      let t = null;
      for (const a of [u, ...allies]) if (a.hp > 0 && (t === null || a.hp / a.max < t.hp / t.max)) t = a;
      const [frac, flat] = s.ally_heal;
      t.hp = Math.min(t.max, t.hp + (u.max * frac + flat) * (1 + g(u.s, "CureAddPercent")) * u.heal_scale);
      continue;
    }
    if ("selfbuff" in s) {
      u.buffs.push([s.selfbuff.turns, s.selfbuff.stats]);
      addStats(u, s.selfbuff.stats);
      continue;
    }
    if ("amp" in s) { u.amp = s.amp; continue; }
    const hit = R.trace && u.player ? R.trace.cast(u, s, enemies, () => cast(R, u, s, enemies, pvp, rng))
      : cast(R, u, s, enemies, pvp, rng);
    if (!("summon" in s)) petTrigger(R, u, hit, enemies, pvp, rng);
  }
}

function cast(R, u, s, enemies, pvp, rng) {
  if ("heal" in s) {
    const [frac, fixed] = s._heal;               // worked out from the tables by the exporter
    u.hp = Math.min(u.max, u.hp + (u.max * frac + fixed) * (1 + g(u.s, "CureAddPercent")) * u.heal_scale);
    return null;
  }
  if ("shield" in s) {
    u.shield = Math.max(u.shield, u.s[s.shield[0]] * s.shield[1] * u.heal_scale);
    return null;
  }
  if ("summon" in s) {
    u.summons = new Array(s.summon[1]).fill(s.summon[0]);
    return null;
  }
  let order = enemies.slice();
  if (rng !== null) rng.shuffle(order);
  else if (!u.player && order.length > 1) {
    const k = u.casts % order.length;
    order = order.slice(k).concat(order.slice(0, k));
  }
  u.casts += 1;
  const amp = u.amp ?? 1.0;
  u.amp = 1.0;
  const targets = order.slice(0, Math.max(1, Math.min(s.area, order.length)));
  const seen = new Map();
  let plan = [];
  if (s.each) {
    for (const h of s.hits) for (const t of targets) plan.push([t, h]);
  } else if (s.hits.length > 1) {
    s.hits.forEach((h, i) => plan.push([targets[i % targets.length], h]));
  } else {
    plan = targets.map(t => [t, s.hits[0]]);
  }
  if (s.bounce) plan = plan.slice(0, targets.length);
  const controlled = new Set();
  for (const [t, [frac, fixed]] of plan) {
    const k = (1 - s.falloff) ** (seen.get(t) ?? 0);
    seen.set(t, (seen.get(t) ?? 0) + 1);
    let [dmg, blocked] = hitDamage(R, u, t, frac, fixed, s.el, pvp, rng, g(t.procs, "block"));
    dmg *= k;
    dmg *= amp;
    for (const [el, p, mult, only] of (u.procs.proc ?? [])) {
      if (only === null || only.includes(s.el)) {
        const pr = chance(rng, p);
        if (pr) dmg += pr * hitDamage(R, u, t, mult, 0, el, pvp, null)[0];
      }
    }
    hurt(t, dmg);
    u.dealt += dmg;
    if (u.procs.lifesteal) u.hp = Math.min(u.max, u.hp + dmg * u.procs.lifesteal);
    if ("counter" in t.procs && t.hp > 0) {
      const [p, mult] = t.procs.counter;
      const pr = chance(rng, p * (t.procs.block ? blocked : 1));
      if (pr) {
        const back = pr * hitDamage(R, t, u, mult, 0, "None", pvp, null)[0];
        hurt(u, back);
        t.dealt += back;
      }
    }
    if (s.ctrl && !controlled.has(t) && !t.s.Resilience) {
      controlled.add(t);
      const p = effectChance(u, t, s.ctrl);
      if (rng === null) t.ctrl_p = 1 - (1 - t.ctrl_p) * (1 - p);
      else if (rng.random() < p) t.skip = true;
    }
  }
  return targets;
}

function turnStart(u) {
  const pet = u.pet;
  if (pet && pet.on === "low_hp" && u.hp < pet.below * u.max)
    u.hp = Math.min(u.max, u.hp + (u.max * pet.heal[0] + pet.heal[1]) * (1 + g(u.s, "CureAddPercent")) * u.heal_scale);
}

function turnEnd(u) {
  for (const b of u.buffs) {
    b[0] -= 1;
    if (b[0] <= 0) addStats(u, b[1], -1);
  }
  u.buffs = u.buffs.filter(b => b[0] > 0);
  if (u.bless) {
    u.bless[0] -= 1;
    if (u.bless[0] <= 0) { u.shield = Math.max(0.0, u.shield - u.bless[1]); u.bless = null; }
  }
  const pet = u.pet;
  if (!pet || pet.on !== "turn_end") return;
  if (pet.skill === 16005 && !u.stacks) {
    u.stacks = 1;
    const add = {};
    for (const p in pet.buff) add[p] = u.s[p] * pet.buff[p][0] + pet.buff[p][1];
    addStats(u, add);
    u.interval = 100000 / Math.sqrt(u.s.Speed);
  } else if (pet.skill === 16007) {
    const [frac, flat] = pet.buff.Defence;
    if (u.pet_step === undefined) u.pet_step = u.s.Defence * frac + flat;
    const step = u.pet_step;
    u.stacks += 1;
    if (u.stacks < pet.stacks) addStats(u, { Defence: step });
    else {
      addStats(u, { Defence: step }, -(u.stacks - 1));
      u.stacks = 0;
      u.shield += (u.s.Defence * pet.shield_amount[0] + pet.shield_amount[1]) * u.heal_scale;
    }
  }
}

function turn(R, u, enemies, pvp, rng, allies) {
  u.turns += 1;
  u.ctrl_acc = u.ctrl_acc + u.ctrl_p;
  u.ctrl_p = 0.0;
  if (u.skip || u.ctrl_acc >= 1) {
    if (u.ctrl_acc >= 1) u.ctrl_acc -= 1;
    u.skip = false;
    u.weak = 0.0;
    return;
  }
  turnStart(u);
  const weak = u.weak;
  u.weak = 0.0;
  let cut = 0;
  if (weak) { cut = u.s.Attack * weak; addStats(u, { Attack: -cut }); }
  act(R, u, enemies, pvp, rng, allies);
  if (weak) addStats(u, { Attack: cut });
  turnEnd(u);
  if (enemies.length === 0) return;
  let extra = 0.0;
  if (u.summons.length) {
    const sm = u.summons.pop();
    if (Array.isArray(sm)) {                       // a summon with its own attacks (Stonechief)
      const [single, aoe, area, w, atkm] = sm;
      const a = { ...u, s: { ...u.s, Attack: u.s.Attack * atkm } };
      const n = Math.min(area, enemies.length);
      const d1 = hitDamage(R, a, enemies[0], single, 0, "None", pvp, null)[0] * (w * .5);
      hurt(enemies[0], d1);
      u.dealt += d1;
      for (const t of enemies.slice(0, n)) {
        const d2 = hitDamage(R, a, t, aoe, 0, "None", pvp, null)[0] * (w * .5);
        hurt(t, d2);
        u.dealt += d2;
      }
    } else extra += sm;
  }
  for (const key of ["burn", "dot"]) {
    if (key in u.procs) {
      const [p, mult] = u.procs[key];
      extra += p * mult * 2;
    }
  }
  if (extra) {
    const t = enemies[0];
    const dmg = hitDamage(R, u, t, extra, 0, "dot" in u.procs ? "Dark" : "Fire", pvp, null)[0];
    hurt(t, dmg);
    u.dealt += dmg;
  }
}

/** Fight until one side is dead or the first unit has had max_turns turns. Sides in `immortal` cannot die. */
export function run(R, units, pvp, rng = null, max_turns = 30, immortal = []) {
  let turns = 0;
  while (turns < max_turns) {
    const live = units.filter(u => u.hp > 0 || immortal.includes(u.side));
    const sides = new Set(live.map(u => u.side));
    if (sides.size < 2) break;
    let u = live[0];
    for (const x of live) if (x.t < u.t) u = x;
    if (!live.includes(units[0]) && u.t > max_turns * units[0].interval) break;
    u.t += u.interval;
    if (u === units[0]) turns += 1;
    const foes = live.filter(e => e.side !== u.side), mates = live.filter(a => a.side === u.side && a !== u);
    if (R.trace && R.trace.turn && u.player) R.trace.turn(u, foes, () => turn(R, u, foes, pvp, rng, mates));
    else turn(R, u, foes, pvp, rng, mates);
  }
  return units;
}
