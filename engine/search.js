// Technique-set search: a line-by-line port of scripts/build_search.py (setup, score, explain, rank_sets).
// Pure: the bundle (engine/data/search.json, written by scripts/search_export.py) and the player's numbers in, results out.
// Rule: change build_search.py first, re-run search_export.py, then make this match; engine/test/compare_search.mjs checks it.
import { makeRules, makeUnit, run } from "./core.js";
import { PyRandom } from "./pyrandom.js";

const g = (o, k, d = 0) => o[k] ?? d;
/** build_search.PROBE: screening stops on a set with no win in its first PROBE fights. */
export const PROBE = 10;

/** MT19937 states for the fight seeds 1000+i, built once: seeding costs more than a short fight. */
const seedCache = new Map();
function rngFor(i) {
  let st = seedCache.get(i);
  if (!st) {
    const r = new PyRandom();
    r.seed32(1000 + i);
    st = { mt: r.mt.slice(), index: r.index };
    seedCache.set(i, st);
  }
  const r = new PyRandom();
  r.mt.set(st.mt);
  r.index = st.index;
  return r;
}

export class SearchModel {
  /** bundle = search.json, rules = rules.json (both as parsed). */
  constructor(bundle, rules) {
    this.B = bundle;
    this.R = makeRules(rules);
    this.float = new Set(bundle.float_props);
    this.pool = new Map(bundle.pool.map(p => [p.id, p]));
    this.poolIds = bundle.pool.map(p => p.id);
  }

  scaled(prop, raw) { return this.float.has(prop) ? raw / 10000 : raw; }

  row(curveId, level) { return this.B.curves[String(curveId)]?.[String(level)] ?? {}; }

  /** battle_sim.coef for a player skill: [[attack fraction, fixed]], cooldown. */
  coef(p, rank, level) {
    const rk = {};
    for (const [k, v] of Object.entries(this.row(2010, rank))) rk[k] = v / 10000;
    const lv = this.row(1801, level);
    const out = [];
    for (const i of [1, 2]) {
      const a = "SkillAttack" + i;
      if (a in p.fac) {
        const frac = p.fac[a] / 10000 * (rk[a] ?? 1.0);
        const f = "SkillFixedAttack" + i;
        const fixed = (lv[f] ?? 0) * (rk[f] ?? 1.0) * (p.fac[f] ?? 0) / 10000;
        out.push([frac, fixed]);
      }
    }
    return [out, Math.floor((p.fac.CD ?? 0) / 10000)];
  }

  /** build_search.skill(sid, spread) at the player's levels and ranks. */
  skill(sid, spread, cfg) {
    const p = this.pool.get(sid);
    const rank = cfg.ranks[sid] ?? 6;
    let area = p.area;
    if (p.extra.kind) return this.supportSkill(p, rank, spread, cfg);
    if (spread && sid !== 10030) area = Math.max(1, Math.floor(area / 2));
    let [c, cd] = this.coef(p, rank, cfg.techLevel);
    if (!c.length) c = [[0, 0]];
    const frac = [];
    for (let i = 0; i < p.hits; i++) frac.push(c[Math.min(c.length - 1, c.length > 1 && i === p.hits - 1 ? 1 : 0)]);
    const s = { id: sid, el: p.el, hits: frac, area, falloff: 0.0, cd, ctrl: p.extra.ctrl ?? 0.0 };
    if (p.extra.each) s.each = true;
    if (sid === 10036) {                                   // Wind's Delight: bs._guess_wind
      const r = {};
      for (const [k, v] of Object.entries(this.row(2010, rank))) r[k] = v / 10000;
      const W = this.B.wind_wave;
      const fixed = this.row(1801, cfg.techLevel).SkillFixedAttack1 * r.SkillFixedAttack1 * W;
      s.hits = Array.from({ length: 7 }, () => [W * r.SkillAttack1, fixed]);
    }
    s.falloff = p.falloff;
    return s;
  }

  /** build_search.skill() for the non-attack kinds: heal, bless (Void Blessing), summon (Stonechief), amp (Energy Burst). */
  supportSkill(p, rank, spread, cfg) {
    let area = p.area;
    if (spread) area = Math.max(1, Math.floor(area / 2));
    const s = { id: p.id, el: "None", hits: [[0, 0]], area: 1, falloff: 0, cd: Math.floor((p.fac.CD ?? 0) / 10000), ctrl: 0 };
    const rk = this.row(2010, rank), lv = this.row(1801, cfg.techLevel);
    const kind = p.extra.kind;
    if (kind === "heal") {
      const c = p.fac;
      s.heal = ["MaxHp", p.id];
      s._heal = [c.SkillCureByHp / 10000 * rk.SkillCureByHp / 10000,
                 lv.SkillFixedCure * rk.SkillFixedCure / 10000 * c.SkillFixedCure / 10000];
    } else if (kind === "bless") {
      const c = p.bless, r3 = this.row(3000, rank);
      s.bless = [c.StatusAdd1 / 10000 * r3.StatusAdd1 / 10000,
                 lv.StatusFixedAdd2 * r3.StatusFixedAdd2 / 10000 * c.StatusFixedAdd2 / 10000, this.B.bless_turns];
    } else if (kind === "summon") {
      const m = p.summon, rf = m.rf[String(rank)];
      s.summon = [[m.rock, m.quake, area, Math.sqrt(m.spd / 10000 * rf[1] / 10000), m.atk / 10000 * rf[0] / 10000], 5];
      s.ready = true;
    } else if (kind === "amp") {
      s.amp = this.B.amp;
    }
    return s;
  }

  /** build_search.passive(sid): the stats a Charm adds. */
  passive(sid, cfg) {
    const pa = this.B.passives[String(sid)];
    const rank = cfg.ranks[sid] ?? 6;
    const lp = this.row(pa.lp, cfg.charmLevel), rp = this.row(pa.rp, rank), rf = this.row(pa.rf, rank);
    const out = {};
    for (const [p, facP] of Object.entries(pa.fac)) {
      const v = (lp[p] ?? 0) * (rp[p] ?? 10000) / 1e4 * facP / 1e4;
      out[p] = this.scaled(p, v * (rf[p] ?? 10000) / 1e4);
    }
    return out;
  }

  /** region_sim.suppression(x, level) with the bands exported for the region. */
  suppression(region, x) {
    const rows = region.bands;                              // sorted by range limit
    let [, a, b] = rows[0];
    for (const [lim, pa, pb] of rows) if (x >= lim) { a = pa; b = pb; }
    return Math.min(a * x + b, this.B.upper);
  }

  /**
   * build_search.setup_with. enc = {region, encounter}; cfg = { me:{Attack,Defence,MaxHp,Speed}, myPower, level, techLevel,
   * charmLevel, ranks:{id:rank}, power (the Power to test at), harsh }. Returns the context score() and explain() use.
   */
  setup(region, enc, cfg, spread) {
    const B = this.B;
    const stats = { ...B.base_sheet };
    const lvl = this.row(3, cfg.level);
    for (const p in lvl) stats[p] = this.scaled(p, lvl[p]);          // r.player_stats: level base constants
    const k = Math.max(.05, 1 + (cfg.myPower / cfg.myPower - 1) / 1.0);
    for (const p of ["Attack", "Defence", "MaxHp", "Speed"]) stats[p] *= k;
    Object.assign(stats, cfg.me);
    const power = cfg.power ?? cfg.myPower;
    for (const p in cfg.me) stats[p] *= power / cfg.myPower;
    const charms = (cfg.charmsNow ?? B.charms_now).slice().sort((a, b) => a - b);
    const s = this.suppression(region, (power - region.rcmd) / region.rcmd);
    const you = s > 0 ? 1 + s : 1 / (1 - s);
    const mons = enc.mons.map(i => this.B.monsters[i]);
    const R = { ...this.R, gap: [you, (s < 0 && cfg.harsh) ? 1 / you : 1.0] };
    return { R, region, enc, mons, stats, charms, spread, cfg, rounds: enc.rounds,
             skillCache: new Map(), effects: new Map() };
  }

  skillFor(ctx, sid) {
    let s = ctx.skillCache.get(sid);
    if (!s) ctx.skillCache.set(sid, s = this.skill(sid, ctx.spread, ctx.cfg));
    return s;
  }

  /**
   * build_search.charm_effect: [stats with these Charms added, procs] for a Charm set used with a Technique set. Cached.
   * Only Elemental Harmony looks at the Techniques (distinct damaging elements).
   */
  effect(ctx, charms, techs) {
    charms = charms.slice().sort((a, b) => a - b);
    const C = this.B.charm_model;
    const els = charms.some(c => C[c]?.kind === "harmony") ? new Set(techs.map(t => this.pool.get(t).el)).size : 0;
    const key = charms.join() + "|" + els;
    let hit = ctx.effects.get(key);
    if (hit) return hit;
    const cfg = ctx.cfg, stats = { ...ctx.stats }, procs = [];
    let shield = null;
    for (const sid of charms) {
      const m = C[sid];
      if (!m) continue;                                              // equipped but not modelled: no effect
      const rank = cfg.ranks[sid] ?? 6;
      if (m.kind === "stat") {
        for (const [p, v] of Object.entries(this.passive(sid, cfg))) stats[p] = (stats[p] ?? 0) + v;
      } else if (m.kind === "proc") {
        const rk = this.row(2010, rank);
        const fixed = this.row(1801, cfg.charmLevel).SkillFixedAttack1 * rk.SkillFixedAttack1 / 1e4;
        procs.push([m.el, m.chance, m.coef * (rk.SkillAttack1 / 1e4 + fixed / cfg.me.Attack), m.only]);
      } else if (m.kind === "harmony") {
        const per = this.row(1901, cfg.charmLevel).ElementMaster * this.row(3021, rank).ElementMaster / 1e4 * m.fac / 1e4;
        stats.ElementMaster = (stats.ElementMaster ?? 0) + Math.min(4, els) * per;
      } else if (m.kind === "shield") shield = [sid, rank];
    }
    const out = { proc: procs };
    if (shield) {
      const c3 = this.row(3000, shield[1]), f = C[shield[0]].fac / 1e4;
      out.shield0 = c3.ShieldByTargetHp / 1e4 * f + this.row(1801, cfg.charmLevel).SkillFixedShield * c3.SkillFixedShield / 1e4 * f / stats.MaxHp;
    }
    ctx.effects.set(key, hit = [stats, out]);
    return hit;
  }

  /** One fight; returns the units. eff = effect(...) of the Charms and Techniques in use. */
  fight(ctx, skills, i, eff) {
    const me = makeUnit(ctx.R, eff[0], skills, ctx.cfg.level, 0, true, eff[1]);
    const them = ctx.mons.map(m => makeUnit(ctx.R, m.stats, m.skills, ctx.region.level, 1, false));
    run(ctx.R, [me, ...them], false, rngFor(i), ctx.rounds);
    return [me, them];
  }

  /** build_search.score: [win rate, mean turns of the won fights, ids]. */
  score(ctx, ids, n, probe = 0, charms = null) {
    const skills = ids.map(i => this.skillFor(ctx, i));
    const eff = this.effect(ctx, charms ?? ctx.charms, ids);
    let wins = 0, tsum = 0;
    for (let i = 0; i < n; i++) {
      if (probe && i === probe && wins === 0) { n = probe; break; }
      const [me, them] = this.fight(ctx, skills, i, eff);
      if (me.hp > 0 && them.every(u => u.hp <= 0)) { wins++; tsum += me.turns; }
    }
    return [wins / n, wins ? tsum / wins : 99.0, ids];
  }

  /** build_search.score_charms: [win rate, mean turns, sorted charm ids]. */
  scoreCharms(ctx, ids, n, charms) {
    const [w, t] = this.score(ctx, ids, n, 0, charms);
    return [w, t, charms.slice().sort((a, b) => a - b)];
  }

  /** build_search.rank_sets, single-threaded: same screening and replay. `map(items)` may be asynchronous elsewhere. */
  rankSets(ctx, sets, screen, have, top = 12, finals = 400) {
    const first = sets.map(s => this.score(ctx, s, screen, PROBE)).sort(cmp);
    return this.finish(first, have, top, (s) => this.score(ctx, s, finals));
  }

  /** Second stage of rank_sets given the screened results. */
  finish(first, have, top, rescore) {
    const swaps = (ids) => ids.filter(i => !have.includes(i)).length;
    const keep = [];
    for (let k = 0; k < 5; k++) keep.push(first.filter(x => swaps(x[2]) === k).slice(0, top).map(x => x[2]));
    return keep.flat().map(rescore).sort(cmp);
  }

  /** build_search.explain: where the damage comes from over n fights. */
  explain(ctx, ids, n = 400, charms = null) {
    const skills = ids.map(i => this.skillFor(ctx, i));
    const eff = this.effect(ctx, charms ?? ctx.charms, ids);
    const tally = new Map(), now = [null];
    const row = (sid) => { let r = tally.get(sid); if (!r) tally.set(sid, r = { casts: 0, hits: 0, removed: 0.0, procs: 0 }); return r; };
    const hpSum = (es) => es.reduce((a, e) => a + Math.max(0, e.hp), 0);
    ctx.R.trace = {
      hit: (a, rng) => { if (a.player && now[0] !== null) row(now[0])[rng !== null ? "hits" : "procs"]++; },
      turn: (u, enemies, go) => {                   // damage outside any cast (a summon's attacks) goes to the summon Technique
        const before = hpSum(enemies);
        let mark = 0;
        for (const v of tally.values()) mark += v.removed;
        go();
        let now2 = 0;
        for (const v of tally.values()) now2 += v.removed;
        const rest = before - hpSum(enemies) - (now2 - mark);
        const sm = u.skills.find(x => "summon" in x);
        if (sm && rest > 0) row(sm.id).removed += rest;
      },
      cast: (u, s, enemies, go) => {
        now[0] = s.id;
        const before = hpSum(enemies);
        const out = go();
        const r = row(s.id);
        r.casts++;
        r.removed += before - hpSum(enemies);
        now[0] = null;
        return out;
      },
    };
    const hpLeft = [];
    try {
      for (let i = 0; i < n; i++) {
        const [me] = this.fight(ctx, skills, i, eff);
        hpLeft.push(Math.max(0, me.hp) / me.max);
      }
    } finally { ctx.R.trace = null; }
    let total = 0;
    for (const v of tally.values()) total += v.removed;
    const rows = [...tally.entries()].sort((a, b) => b[1].removed - a[1].removed).map(([sid, v]) => ({
      id: sid, casts: v.casts / n, hits: v.hits / v.casts, procs: v.procs / v.casts, share: v.removed / total }));
    hpLeft.sort((a, b) => a - b);
    const m = hpLeft.length >> 1;
    const median = hpLeft.length % 2 ? hpLeft[m] : (hpLeft[m - 1] + hpLeft[m]) / 2;
    return { rows, hpLeft: median };
  }
}

/** Python's sorted(key=(-win, turns)) is stable: so is Array.sort. */
export function cmp(x, y) { return (-x[0] - -y[0]) || (x[1] - y[1]); }

export function combinations(items, k) {
  const out = [], pick = [];
  (function rec(start) {
    if (pick.length === k) { out.push(pick.slice()); return; }
    for (let i = start; i < items.length; i++) { pick.push(items[i]); rec(i + 1); pick.pop(); }
  })(0);
  return out;
}

// ---- Charm stage (build_search.charm_sets, charm_pairs, rank_charms, charm_advice)
export const CHARM_MIN_GAIN = .05;
const sortNum = (a) => a.slice().sort((x, y) => x - y);
const minus = (a, b) => a.filter(x => !b.includes(x));

/** Charm sets one swap from `have` (sorted): each equipped Charm out, each owned modelled Charm that is not equipped in. */
export function charmSets(have, owned, modelled) {
  const ins = owned.filter(c => modelled.includes(c) && !have.includes(c));
  return have.flatMap(o => ins.map(i => sortNum([...have.filter(c => c !== o), i])));
}

/** Two-swap sets built from the `top` incoming Charms that did best as single swaps (screened: [[win, turns, charms]] best first). */
export function charmPairs(have, screened, top = 6) {
  let ins = [];
  for (const [, , c] of screened) { const i = minus(c, have)[0]; if (!ins.includes(i)) ins.push(i); }
  ins = ins.slice(0, top);
  const out = [];
  for (const p of combinations(ins, 2)) for (const o of combinations(have, 2)) out.push(sortNum([...minus(have, o), ...p]));
  return out;
}

/**
 * build_search.rank_charms. run(jobs) -> Promise of results, one per job; a job is [Technique ids, fights, charm ids].
 * Returns [[Technique ids, rows]] with rows = [[win, turns, charm ids]] best first, baseline included.
 */
export async function rankCharms(run, techs, haveIn, owned, modelled, screen = 40, finals = 400, top = 6) {
  const have = sortNum(haveIn);
  const singles = charmSets(have, owned, modelled);
  const first = [], second = [];
  for (const t of techs) first.push((await run(singles.map(c => [t, screen, c]))).sort(cmp));
  const pairs = first.map(f => charmPairs(have, f));
  for (let k = 0; k < techs.length; k++) second.push((await run(pairs[k].map(c => [techs[k], screen, c]))).sort(cmp));
  const out = [];
  for (let k = 0; k < techs.length; k++) {
    const keep = [have, ...first[k].slice(0, top).map(x => x[2]), ...second[k].slice(0, top).map(x => x[2])];
    out.push([techs[k], (await run(keep.map(c => [techs[k], finals, c]))).sort(cmp)]);
  }
  return out;
}

/** build_search.charm_advice: { base, pick, best } from one Technique set's replayed Charm rows. */
export function charmAdvice(rows, haveIn) {
  const have = sortNum(haveIn);
  const base = rows.find(x => x[2].join() === have.join());
  let pick = null;
  for (const k of [1, 2]) {
    pick = rows.find(x => minus(x[2], have).length === k && x[0] - base[0] >= CHARM_MIN_GAIN) ?? null;
    if (pick) break;
  }
  return { base, pick, best: rows[0] };
}
