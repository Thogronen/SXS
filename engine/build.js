// Builds players, relics, monsters, companions and teams from data/game.json, and scores fights.
// Port of the non-combat part of scripts/battle_sim.py and scripts/companions.py (core.js has the combat).
// Pure: no page code, no file access. engine/test/compare_build.mjs checks every function against Python.
// Where Python reads module globals (relic level and star), they are options here.
import { makeRules, makeUnit, run } from "./core.js";
import { PyRandom } from "./pyrandom.js";

const g = (o, k) => o[k] ?? 0;

function add(a, b, k = 1.0) {
  for (const p in b) a[p] = g(a, p) + b[p] * k;
  return a;
}

// Python 3.12+ sum() of floats (Neumaier), so totals match to the last bit
function pySum(xs) {
  let s = 0, c = 0;
  for (const x of xs) {
    const t = s + x;
    c += Math.abs(s) >= Math.abs(x) ? (s - t) + x : (x - t) + s;
    s = t;
  }
  return c && Number.isFinite(c) ? s + c : s;
}

export class Game {
  /** data = game.json, rules = rules.json; player overrides data.player (another person's numbers). */
  constructor(data, rules, player = data.player) {
    this.d = data;
    this.p = player;
    this.m = data.model;
    this.R = makeRules(rules);
    this.float = new Set(data.float);
    this.cache = new Map();
    this.roleProp = new Map(data.role_prop_group.map(([i, sr, lp]) => [i + "|" + sr, lp]));
    this.entityProp = new Map(data.entity_prop_group.map(([i, sr, lp]) => [i + "|" + sr, lp]));
    this.cfg = player.companions;
    this.loadouts = {};
    for (const [cls, list] of Object.entries(this.m.loadout)) this.loadouts[cls] = list.map(s => this.skill(s));
  }

  // ---------------------------------------------------------------- curves
  /** Raw integer values of one curve at one level ({} if absent). */
  curveRaw(cid, lv) {
    const key = cid + "|" + lv;
    let out = this.cache.get(key);
    if (!out) {
      out = {};
      const c = this.d.curves[cid], row = c?.levels[lv];
      if (row) c.props.forEach((p, i) => { if (row[i] !== null) out[p] = row[i]; });
      this.cache.set(key, out);
    }
    return out;
  }

  scaled(prop, raw) { return this.float.has(prop) ? raw / 10000 : raw; }

  curve(cid, lv) {
    const out = {}, raw = this.curveRaw(cid, lv);
    for (const p in raw) out[p] = this.scaled(p, raw[p]);
    return out;
  }

  rankScale(subrank) {
    if (typeof subrank === "number") subrank = this.d.subranks[subrank];
    let rank = subrank.includes("_") ? subrank.replace(/_\d+$/, "") : subrank.replace(/\d+$/, "");
    if (rank === "Godtouched" || rank === "Demigod") rank = subrank.split("_")[0];
    return this.d.rank_scale[rank] ?? 0.0;
  }

  // ---------------------------------------------------------------- characters
  classPart(cls) {
    const { feature, level_prop, pre } = this.d.prof[cls], p = this.p;
    const base = this.curve(1, p.level);
    add(base, this.curve(50, p.subrank_idx));
    const part = {}, pct = {};
    for (const [k, v] of Object.entries(feature)) {
      if (k.endsWith("Rate") && k.startsWith("Base")) pct[k.slice(0, -4)] = v / 10000;
      else add(part, { [k]: this.scaled(k, v) });
    }
    const eff = {};
    for (const [k, v] of Object.entries(base)) if (k.startsWith("Base")) eff[k] = v * (1 + g(pct, k));
    for (const k of ["MaxHp", "Attack", "Defence", "Speed"]) part[k] = eff["Base" + k];
    const rest = (curve) => Object.fromEntries(Object.entries(curve).filter(([k]) => !k.startsWith("Base")));
    add(part, rest(this.curve(level_prop, pre !== "None" ? p.class2_level : p.class1_level)));
    if (pre !== "None") add(part, rest(this.curve(this.d.prof[pre].level_prop, p.class1_level)));
    return [part, eff];
  }

  /** [stats, eff] like battle_sim.character: the stat screen moved from Mage to this class. */
  character(cls) {
    const p = this.p;
    const [mage] = this.classPart("Fashi");
    const [fresh, eff] = this.classPart(cls);
    const s = this.curve(this.roleProp.get("1|" + p.subrank) ?? 3, p.level);      // the player's level constants depend on the sub-rank (3 = Bronze)
    add(s, p.sheet);
    add(s, p.assumed);
    add(s, mage, -1);
    add(s, fresh);
    if (cls === "Fashi") add(s, p.mage_charms);
    return [s, eff];
  }

  // ---------------------------------------------------------------- relics
  relics({ level = this.p.relic_level, star = this.p.relic_star, tasks = false, pools = null, owned = null } = {}) {
    const out = [];
    for (const r of this.d.relics) {
      if ((r.task !== "0") !== tasks) continue;
      if (pools && !r.pools.replaceAll(";", " ").replaceAll(",", " ").split(/\s+/).some(x => pools.has(x))) continue;
      if (owned && !owned.has(String(r.id)) && !owned.has(r.name.toLowerCase())) continue;
      const cur = this.curveRaw(r.level_prop["0"] ?? 0, level);
      const scale = this.curveRaw(r.star_scale, star);
      const stats = {};
      for (const p of r.props)
        if (p in cur) add(stats, { [p]: this.scaled(p, cur[p]) * ((scale[p] ?? 10000) / 10000) });
      if (Object.keys(stats).length)
        out.push({ id: r.id, name: r.name, q: r.q, el: r.el, stats, pools: r.pools });
    }
    return out;
  }

  withRelics(stats, eff, relics) {
    const s = { ...stats };
    for (const r of relics) {
      for (const [p, raw] of Object.entries(r.stats)) {
        const v = raw * this.m.slot_bonus;
        if (p.startsWith("Base") && p.endsWith("Percent")) {
          const stat = p.slice(4, -7);
          add(s, { [stat]: g(eff, "Base" + stat) * v });
        } else if (p.startsWith("HangUp") || p.startsWith("MonsterSpecial")) continue;
        else add(s, { [p]: v });
      }
    }
    return s;
  }

  // ---------------------------------------------------------------- skills
  /** [[[attack fraction, fixed damage] per SkillAttackN], cooldown in turns] from the tables. */
  coef(sid) {
    const ent = this.d.entities[this.d.skills[sid].ec];
    if (!ent) return [[], 0];
    const [rp, fac] = ent, player = rp === 2010;
    const raw = this.curveRaw(rp, player ? this.p.skill_rank : 1);
    const rank = (k) => k in raw ? raw[k] / 10000 : 1.0;
    const lv = this.curveRaw(1801, this.p.skill_level);
    const out = [];
    for (const i of [1, 2]) {
      const a = "SkillAttack" + i;
      if (!(a in fac)) continue;
      const frac = fac[a] / 10000 * rank(a);
      const f = "SkillFixedAttack" + i;
      const fixed = player ? g(lv, f) * rank(f) * g(fac, f) / 10000 : 0;
      out.push([frac, fixed]);
    }
    return [out, Math.floor(g(fac, "CD") / 10000)];
  }

  /** One LOADOUT entry (spec from model.loadout) as a fight skill. */
  skill(spec) {
    let [c, cd] = this.coef(spec.id);
    if (!c.length) c = [[0, 0]];
    let hits = [];
    for (let i = 0; i < spec.n_hits; i++)
      hits.push(c[Math.min(c.length - 1, c.length > 1 && i === spec.n_hits - 1 ? 1 : 0)]);
    if (spec.id === 10036) hits = this.windHits(this.p.skill_rank, this.p.skill_level, 7);
    const s = { id: spec.id, el: spec.el, hits, area: spec.area, falloff: spec.falloff, cd, ctrl: spec.ctrl, ...spec.extra };
    if ("heal" in s) s._heal = this.healCoef(s.heal[1]);
    return s;
  }

  windHits(rank, level, waves) {
    const r = this.curveRaw(2010, rank), w = this.m.wind_wave;
    const fixed = this.curveRaw(1801, level).SkillFixedAttack1 * (r.SkillFixedAttack1 / 10000) * w;
    return Array(waves).fill([w * (r.SkillAttack1 / 10000), fixed]);
  }

  healCoef(sid) {
    const fac = this.d.entities[this.d.skills[sid].ec][1];
    const rk = this.curveRaw(2010, this.p.skill_rank);
    return [fac.SkillCureByHp / 10000 * rk.SkillCureByHp / 10000,
      this.curveRaw(1801, this.p.skill_level).SkillFixedCure * rk.SkillFixedCure / 10000 * fac.SkillFixedCure / 10000];
  }

  // ---------------------------------------------------------------- monsters and stages
  monster(mid, group, level) {
    const key = `m${mid}_${group}_${level}`;
    let out = this.cache.get(key);
    if (out) return out;
    const grp = this.d.monster_groups[mid + "_" + group];
    const lp = this.roleProp.get(grp.prop_group + "|" + this.p.subrank);
    const curve = this.curve(lp, level), stats = {};
    for (const [p, v] of Object.entries(curve)) stats[p] = v * g(grp.factors, p) / 10000;
    stats.RankScale = this.rankScale(this.p.subrank);
    const skills = [];
    for (const sid of grp.skills) {
      const [c, cd] = this.coef(sid);
      const el = this.d.skill_element[sid] ?? "", known = c.length > 0 && c[0][0] > 0;
      if (known || el)
        skills.push({ id: sid, el: el || "None", hits: known ? c.slice(0, 1) : [[.5, 0]], area: 1, falloff: 0, cd, ctrl: 0 });
    }
    if (!skills.length) skills.push({ ...this.m.fallback, hits: [[.5, 0]] });
    out = { name: this.d.monster_names[mid], stats, skills };
    this.cache.set(key, out);
    return out;
  }

  /**
   * A fight's opposing side: {units: [[monster, level]], slots: partners that may join you}.
   * `level` overrides the stage level (the relic page fights bosses at 44). `team` = false for region bosses.
   */
  stage(sid, { level = null, team = true } = {}) {
    const s = this.d.stages[sid];
    const lv = level ?? s.level;
    const slots = team && s.support_team ? (this.d.team_size[s.type] ?? 1) - 1 : 0;
    return { units: s.waves[0].map(m => [this.monster(m, s.group, lv), Math.trunc(lv)]), slots };
  }

  // ---------------------------------------------------------------- companions
  entity(eid) { return this.d.entities[eid]; }

  skillRank(sid, override = null) {
    return override || this.d.min_rank_by_quality[this.d.item_quality[sid]];
  }

  part(eid, rank, level, ratio, fixed) {
    const [rp, fac] = this.entity(eid);
    const r = this.curveRaw(rp, rank);
    const frac = g(fac, ratio) / 10000 * (r[ratio] ?? 10000) / 10000;
    const flat = g(this.curveRaw(1801, level), fixed) * (r[fixed] ?? 10000) / 10000 * g(fac, fixed) / 10000;
    return [frac, flat];
  }

  petStats(name, level) {
    return this.curve(this.d.pet_level_prop[this.m.pets[name].id]["1"], level);
  }

  /** Only a what-if pet adds stats: partner affinity stats are already in the panel numbers. */
  addToPlayer(stats) {
    const s = { ...stats }, pet = this.cfg.pet;
    if (pet.name && !pet.in_panel) add(s, this.petStats(pet.name, pet.level ?? 30));
    return s;
  }

  pet() {
    const cfg = this.cfg.pet;
    if (!cfg.name) return null;
    const p = { ...this.m.pets[cfg.name], name: cfg.name };
    const rank = this.skillRank(p.skill, cfg.skill_rank);
    const level = cfg.skill_level ?? 38;
    p.rank = rank;
    if (p.on === "damage") {
      p.hit = this.part(this.d.skills[p.skill].ec, rank, level, "SkillAttack1", "SkillFixedAttack1");
      if ("weaken" in p) {
        const [chance, eid] = p.weaken;
        const [rp, fac] = this.entity(eid);
        p.weaken = [chance, -fac.AttackScale / 10000 * (this.curveRaw(rp, rank).AttackScale ?? 10000) / 10000];
      }
    } else if (p.on === "hurt") {
      p.amount = [this.part(p.entity, rank, level, "ShieldByDefence", "SkillFixedShield")];
    } else if (p.on === "ally" || p.on === "low_hp") {
      p.heal = this.part(p.entity, rank, level, "SkillCureByHp", "SkillFixedCure");
    } else if (p.skill === 16005) {
      p.buff = { Attack: this.part(p.entity, rank, level, "AttackScale", "FixedAttack"),
        Speed: this.part(p.entity, rank, level, "SpeedScale", "FixedSpeed") };
    } else if (p.skill === 16007) {
      p.buff = { Defence: this.part(p.entity, rank, level, "DefenceScale", "FixedDefence") };
      p.shield_amount = this.part(p.shield, rank, level, "ShieldByDefence", "SkillFixedShield");
    }
    return p;
  }

  passiveStats(sid, rank, level) {
    const [rankProp, group, rankFactor, fac] = this.d.skills[sid].passive;
    const out = {};
    if (!Object.keys(fac).length) return out;
    const lp = this.entityProp.get(group + "|" + this.p.subrank);
    for (const [p, f] of Object.entries(fac)) {
      let v = g(this.curveRaw(lp, level), p) * (this.curveRaw(rankProp, rank)[p] ?? 10000) / 10000 * f / 10000;
      v *= (this.curveRaw(rankFactor, rank)[p] ?? 10000) / 10000;
      out[p] = this.scaled(p, v);
    }
    return out;
  }

  partnerDetail(name, level = this.cfg.partner_level) {
    const rank = this.p.subrank.replace(/\d+$/, "");
    const id = this.m.partner_ids[name];
    const row = this.d.npc_level.find(r => r.cls === id && r.rank === rank && r.min <= level && r.max >= level);
    if (!row) throw new Error(`no partner data for ${name} at level ${level}`);
    const c = this.d.npc_prof[row.detail];
    return { group: row.prop_group, active: c.active.map((s, i) => [s, c.active_ranks[i]]),
      passive: c.passive.map((s, i) => [s, c.passive_ranks[i]]), level,
      skill_level: level + c.skill_level_offset, factors: c.factors, profession: c.profession };
  }

  /** [stats, detail]: role curve x factors, plus stat passives. */
  partnerBase(name, level) {
    const d = this.partnerDetail(name, level);
    const lp = this.roleProp.get(d.group + "|" + this.p.subrank);
    const curve = this.curve(lp, d.level), stats = {};
    for (const [p, v] of Object.entries(curve)) stats[p] = v * g(d.factors, p) / 10000;
    for (const [sid, rank] of d.passive) add(stats, this.passiveStats(sid, rank, d.skill_level));
    return [stats, d];
  }

  activeHits(sid, rank, level) {
    const [rp, fac] = this.entity(this.d.skills[sid].ec);
    const r = this.curveRaw(rp, rank), lv = this.curveRaw(1801, level);
    const at = (k) => k in r ? r[k] / 10000 : 1.0;
    const out = [];
    for (const i of [1, 2]) {
      const a = "SkillAttack" + i, f = "SkillFixedAttack" + i;
      if (a in fac) out.push([fac[a] / 10000 * at(a), g(lv, f) * at(f) * g(fac, f) / 10000]);
    }
    return [out, Math.floor(g(fac, "CD") / 10000)];
  }

  partnerSkills(name, d) {
    const EL = { 10035: "Water", 10003: "Water", 10028: "Fire", 10006: "Wind", 10005: "Wind", 10001: "Wind",
      10043: "Wind", 10036: "Wind" };
    return d.active.map(([sid, rank]) => {
      const level = d.skill_level;
      const [hits, cd] = this.activeHits(sid, rank, level);
      const s = { id: sid, el: EL[sid] ?? "None", hits: hits.slice(0, 1), area: this.m.partner_area[sid] ?? 1,
        falloff: this.m.partner_falloff[sid] ?? 0, cd, ctrl: 0 };
      if (sid === 10001) s.hits = Array(5).fill(hits[0]);
      else if (sid === 10036) { s.hits = this.windHits(rank, level, 7); s.area = 3; }
      else if (sid === 10020) s.ally_heal = this.part(this.d.skills[sid].ec, rank, level, "SkillCureByHp", "SkillFixedCure");
      else if (sid === 10060) s.prebuff = this.part(24190, rank, level, "StatusAdd1", "StatusFixedAdd2");
      else if (sid === 10051) {
        const rate = this.part(24214, rank, level, "CritRatePercent", "FixedCritPower");
        s.selfbuff = { turns: 4, stats: { CritRatePercent: rate[0], CritPowerPercent: rate[1] / 10000 } };
      } else if (sid === 10019) s.summon = [.45, 5];
      if (!(s.hits.length || ["ally_heal", "prebuff", "selfbuff", "summon"].some(k => k in s)))
        throw new Error(`partner skill ${sid} is not modelled`);
      if (!s.hits.length) s.hits = [[0, 0]];
      return s;
    });
  }

  // ---------------------------------------------------------------- units and teams
  /** You as a fighter. `skills` swaps in another set (the class's loadout by default). */
  make(cls, stats, side, pvp, skills = this.loadouts[cls]) {
    return makeUnit(this.R, stats, skills, this.p.level, side, true, this.m.procs[cls], pvp ? .5 : 1.0);
  }

  foes(spec, side = 1) {
    return spec.units.map(([m, lv]) => makeUnit(this.R, m.stats, m.skills, lv, side, false));
  }

  ally(name, pvp = false) {
    const [stats, d] = this.partnerBase(name);
    const u = makeUnit(this.R, stats, this.partnerSkills(name, d), d.level, 0, true, null, pvp ? .5 : 1.0);
    u.name = name;
    return u;
  }

  /** You (with your pet) plus the fielded partners, if this fight allows a team. Index 0 is you. */
  team(cls, stats, spec, pvp, skills) {
    const me = this.make(cls, stats, 0, pvp, skills);
    me.pet = this.pet();
    if (me.pet) {
      me.s = this.addToPlayer(me.s);
      me.max = me.hp = me.s.MaxHp;
      me.interval = me.t = 100000 / Math.sqrt(me.s.Speed);
    }
    const slots = pvp ? 0 : spec.slots ?? 0;
    const units = [me, ...this.cfg.party.slice(0, slots).map(n => this.ally(n, pvp))];
    for (const u of units.slice(1)) {
      for (const s of u.skills) {
        if ("prebuff" in s && !units.some(x => x.blessed)) {
          const bonus = u.max * s.prebuff[0] + s.prebuff[1];
          for (const x of units) { x.shield += bonus; x.blessed = true; }
        }
      }
    }
    return units;
  }

  // ---------------------------------------------------------------- scoring
  // pvp: spec = {cls, stats} of the opponent. skills: your set, if not the class loadout.
  opponents(spec, pvp) {
    return pvp ? [this.make(spec.cls, spec.stats, 1, pvp)] : this.foes(spec);
  }

  /** [time to kill, time to die] in game time units, expected values. */
  ttkTtd(cls, stats, spec, pvp, skills) {
    let us = this.team(cls, stats, spec, pvp, skills);
    let them = this.opponents(spec, pvp);
    const total = pySum(them.map(u => u.max + u.shield));
    run(this.R, [...us, ...them], pvp, null, 40, [0, 1]);
    const ttk = total / Math.max(1, pySum(us.map(u => u.dealt))) * (us[0].t - us[0].interval);
    us = this.team(cls, stats, spec, pvp, skills);
    const me = us[0];
    them = this.opponents(spec, pvp);
    const ehp = me.max + me.shield;
    run(this.R, [...us, ...them], pvp, null, 40, [0, 1]);
    return [ttk, ehp / Math.max(1, me.taken) * (me.t - me.interval)];
  }

  score(cls, stats, scen, pvp, skills) {
    let tot = 0;
    for (const spec of scen) {
      const [k, d] = this.ttkTtd(cls, stats, spec, pvp, skills);
      tot += -Math.log(k) + this.m.survive_w[cls] * Math.log(d);
    }
    return tot / scen.length;
  }

  winrate(cls, stats, spec, pvp, n = 200, skills) {
    let wins = 0;
    const rng = new PyRandom([...Array(624).fill(0), 624]);
    for (let i = 0; i < n; i++) {
      rng.seed32(1000 + i);
      const us = this.team(cls, stats, spec, pvp, skills);
      const me = us[0];
      const them = this.opponents(spec, pvp);
      if (pvp && rng.random() < .5) me.t += 1e-6;
      run(this.R, [...us, ...them], pvp, rng, 30);
      const alive = them.filter(u => u.hp > 0);
      if (us.some(u => u.hp > 0) && !alive.length) wins += 1;
      else if (me.hp > 0 && pvp)
        wins += me.hp / me.max > pySum(alive.map(u => u.hp)) / pySum(alive.map(u => u.max)) ? 1 : 0;
    }
    return wins / n;
  }

  /** The named fights battle_sim scores PvE with (model.pve), in the same order. */
  pveStages() {
    return Object.fromEntries(Object.entries(this.m.pve).map(([k, v]) => [k, this.stage(v[0])]));
  }
}
