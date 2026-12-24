// Technique-set search on the battle model (relic page "Techniques" tab, region checks): port of engine\search.js,
// itself a port of scripts\build_search.py (setup, score, explain, rank_sets, Charm stage). Not the grid search in search.rs.
// Parity: src\bin\search_parity.rs replays engine\test\search_cases.json (Python recordings).
use crate::battle::*;
use crate::json::Json;
use std::cell::RefCell;
use std::collections::HashMap;
use std::rc::Rc;

pub const PROBE: usize = 10;
pub const CHARM_MIN_GAIN: f64 = 0.05;

/// The player's numbers for one search (JS `cfg`).
#[derive(Clone)]
pub struct Cfg {
    pub me: Stats, pub my_power: f64, pub level: i64, pub tech_level: i64, pub charm_level: i64,
    pub ranks: HashMap<i64, i64>, pub power: Option<f64>, pub harsh: bool, pub charms_now: Option<Vec<i64>>,
}
impl Cfg {
    pub fn from_json(c: &Json) -> Cfg {
        Cfg { me: c.get("me").fmap(), my_power: c.get("myPower").f(), level: c.get("level").f() as i64, tech_level: c.get("techLevel").f() as i64,
            charm_level: c.get("charmLevel").f() as i64,
            ranks: c.get("ranks").obj().iter().map(|(k, v)| (k.parse().unwrap(), v.f() as i64)).collect(),
            power: if c.get("power").is_null() { None } else { Some(c.get("power").f()) }, harsh: c.get("harsh").b(),
            charms_now: if c.get("charmsNow").is_null() { None } else { Some(c.get("charmsNow").arr().iter().map(|x| x.f() as i64).collect()) } }
    }
    fn rank(&self, id: i64) -> i64 { self.ranks.get(&id).copied().unwrap_or(6) }
}

struct PoolItem { id: i64, el: String, hits: usize, area: f64, ctrl: f64, each: bool, kind: String, fac: HashMap<String, f64>, falloff: f64, j: Json }
struct CharmModel { kind: String, el: String, chance: f64, only: Option<Vec<String>>, coef: f64, fac: f64 }
struct Passive { lp: i64, rp: i64, rf: i64, fac: Vec<(String, f64)> }
pub struct MonDef { pub stats: Stats, pub skills: Vec<Skill> }
pub struct Enc { pub kind: String, pub rounds: f64, pub mons: Vec<usize>, pub label: String }
pub struct Region { pub region: i64, pub name: String, pub level: f64, pub rcmd: f64, pub bands: Vec<(f64, f64, f64)>, pub encounters: Vec<Enc> }

pub struct Ctx<'a> {
    pub r: Rules, pub region: &'a Region, pub enc: &'a Enc, pub stats: Stats, pub charms: Vec<i64>, pub spread: bool, pub cfg: Cfg, pub rounds: f64,
    skill_cache: RefCell<HashMap<i64, Skill>>, effects: RefCell<HashMap<String, Rc<(Stats, Procs)>>>,
}

pub struct SearchModel {
    b: Json, pub r: Rules, float: std::collections::HashSet<String>,
    pool: HashMap<i64, PoolItem>, pub pool_ids: Vec<i64>, pub owned: Vec<i64>,
    charm_model: HashMap<i64, CharmModel>, passives: HashMap<i64, Passive>,
    pub monsters: Vec<MonDef>, pub regions: Vec<Region>, pub modelled_charms: Vec<i64>,
    curve_rows: HashMap<(i64, i64), Stats>, base_sheet: Stats,
    seeds: RefCell<HashMap<usize, PyRandom>>,
}

fn g(m: &Stats, k: &str) -> f64 { *m.get(k).unwrap_or(&0.0) }
fn gd(m: &Stats, k: &str, d: f64) -> f64 { *m.get(k).unwrap_or(&d) }

impl SearchModel {
    /// bundle = search.json, rules = rules.json
    pub fn new(bundle: Json, rules: &Json) -> SearchModel {
        let mut pool = HashMap::new(); let mut pool_ids = vec![]; let mut owned = vec![];
        for p in bundle.get("pool").arr() {
            let id = p.get("id").f() as i64; pool_ids.push(id);
            if !p.has("owned") || p.get("owned").b() { owned.push(id); }
            pool.insert(id, PoolItem { id, el: p.get("el").s().into(), hits: p.get("hits").f() as usize, area: p.get("area").f(), ctrl: p.get("extra").get("ctrl").f(),
                each: p.get("extra").get("each").b(), kind: p.get("extra").get("kind").s().into(), fac: p.get("fac").fmap(), falloff: p.get("falloff").f(), j: p.clone() });
        }
        let mut charm_model = HashMap::new();
        for (k, m) in bundle.get("charm_model").obj() {
            charm_model.insert(k.parse().unwrap(), CharmModel { kind: m.get("kind").s().into(), el: m.get("el").s().into(), chance: m.get("chance").f(),
                only: if m.get("only").is_null() { None } else { Some(m.get("only").arr().iter().map(|x| x.s().to_string()).collect()) }, coef: m.get("coef").f(), fac: m.get("fac").f() });
        }
        let mut passives = HashMap::new();
        for (k, p) in bundle.get("passives").obj() {
            passives.insert(k.parse().unwrap(), Passive { lp: p.get("lp").f() as i64, rp: p.get("rp").f() as i64, rf: p.get("rf").f() as i64,
                fac: p.get("fac").obj().iter().map(|(a, b)| (a.clone(), b.f())).collect() });
        }
        let monsters = bundle.get("monsters").arr().iter().map(|m| MonDef { stats: m.get("stats").fmap(), skills: m.get("skills").arr().iter().map(Skill::from_json).collect() }).collect();
        let regions = bundle.get("regions").arr().iter().map(|r| Region { region: r.get("region").f() as i64, name: r.get("name").s().into(), level: r.get("level").f(), rcmd: r.get("rcmd").f(),
            bands: r.get("bands").arr().iter().map(|b| (b.arr()[0].f(), b.arr()[1].f(), b.arr()[2].f())).collect(),
            encounters: r.get("encounters").arr().iter().map(|e| Enc { kind: e.get("kind").s().into(), rounds: e.get("rounds").f(), label: e.get("label").s().into(),
                mons: e.get("mons").arr().iter().map(|x| x.f() as usize).collect() }).collect() }).collect();
        let modelled_charms = bundle.get("charms").arr().iter().filter(|c| c.get("modelled").b()).map(|c| c.get("id").f() as i64).collect();
        let mut curve_rows = HashMap::new();
        for (cid, lvls) in bundle.get("curves").obj() { for (lv, row) in lvls.obj() { curve_rows.insert((cid.parse().unwrap(), lv.parse().unwrap()), row.fmap()); } }
        SearchModel { r: Rules::from_json(rules), float: bundle.get("float_props").arr().iter().map(|x| x.s().to_string()).collect(), pool, pool_ids, owned,
            charm_model, passives, monsters, regions, modelled_charms, curve_rows, base_sheet: bundle.get("base_sheet").fmap(), seeds: RefCell::new(HashMap::new()), b: bundle }
    }
    fn scaled(&self, prop: &str, raw: f64) -> f64 { if self.float.contains(prop) { raw / 10000.0 } else { raw } }
    fn row(&self, cid: i64, level: i64) -> Stats { self.curve_rows.get(&(cid, level)).cloned().unwrap_or_default() }
    fn rng_for(&self, i: usize) -> PyRandom {
        self.seeds.borrow_mut().entry(i).or_insert_with(|| PyRandom::seeded(1000 + i as u32)).clone()
    }
    pub fn pool_el(&self, id: i64) -> &str { &self.pool[&id].el }

    /// battle_sim.coef for a player skill
    fn coef(&self, p: &PoolItem, rank: i64, level: i64) -> (Vec<(f64, f64)>, f64) {
        let rk: Stats = self.row(2010, rank).into_iter().map(|(k, v)| (k, v / 10000.0)).collect();
        let lv = self.row(1801, level);
        let mut out = vec![];
        for i in [1, 2] {
            let a = format!("SkillAttack{}", i);
            if let Some(fa) = p.fac.get(&a) {
                let frac = fa / 10000.0 * gd(&rk, &a, 1.0);
                let f = format!("SkillFixedAttack{}", i);
                out.push((frac, g(&lv, &f) * gd(&rk, &f, 1.0) * g(&p.fac, &f) / 10000.0));
            }
        }
        (out, (g(&p.fac, "CD") / 10000.0).floor())
    }
    fn skill(&self, sid: i64, spread: bool, cfg: &Cfg) -> Skill {
        let p = &self.pool[&sid];
        let rank = cfg.rank(sid);
        let mut area = p.area;
        if !p.kind.is_empty() { return self.support_skill(p, rank, spread, cfg); }
        if spread && sid != 10030 { area = (area / 2.0).floor().max(1.0); }
        let (mut c, cd) = self.coef(p, rank, cfg.tech_level);
        if c.is_empty() { c = vec![(0.0, 0.0)]; }
        let mut frac = vec![];
        for i in 0..p.hits { frac.push(c[(c.len() - 1).min(if c.len() > 1 && i == p.hits - 1 { 1 } else { 0 })]); }
        let mut s = Skill { id: sid, el: p.el.clone(), hits: frac, area, falloff: 0.0, cd, ctrl: p.ctrl, each: p.each, ..Default::default() };
        if sid == 10036 {
            let r: Stats = self.row(2010, rank).into_iter().map(|(k, v)| (k, v / 10000.0)).collect();
            let w = self.b.get("wind_wave").f();
            let fixed = g(&self.row(1801, cfg.tech_level), "SkillFixedAttack1") * g(&r, "SkillFixedAttack1") * w;
            s.hits = vec![(w * g(&r, "SkillAttack1"), fixed); 7];
        }
        s.falloff = p.falloff;
        s
    }
    fn support_skill(&self, p: &PoolItem, rank: i64, spread: bool, cfg: &Cfg) -> Skill {
        let mut area = p.area;
        if spread { area = (area / 2.0).floor().max(1.0); }
        let mut s = Skill { id: p.id, el: "None".into(), hits: vec![(0.0, 0.0)], area: 1.0, falloff: 0.0, cd: (g(&p.fac, "CD") / 10000.0).floor(), ctrl: 0.0, ..Default::default() };
        let rk = self.row(2010, rank); let lv = self.row(1801, cfg.tech_level);
        match p.kind.as_str() {
            "heal" => {
                let c = &p.fac;
                s.heal = Some((g(c, "SkillCureByHp") / 10000.0 * g(&rk, "SkillCureByHp") / 10000.0,
                               g(&lv, "SkillFixedCure") * g(&rk, "SkillFixedCure") / 10000.0 * g(c, "SkillFixedCure") / 10000.0));
            }
            "bless" => {
                let c = p.j.get("bless").fmap(); let r3 = self.row(3000, rank);
                s.bless = Some((g(&c, "StatusAdd1") / 10000.0 * g(&r3, "StatusAdd1") / 10000.0,
                                g(&lv, "StatusFixedAdd2") * g(&r3, "StatusFixedAdd2") / 10000.0 * g(&c, "StatusFixedAdd2") / 10000.0, self.b.get("bless_turns").f()));
            }
            "summon" => {
                let m = p.j.get("summon"); let rf = m.get("rf").get(&rank.to_string()); let rf = rf.arr();
                s.summon = Some((Summon::Own([m.get("rock").f(), m.get("quake").f(), area,
                    (m.get("spd").f() / 10000.0 * rf[1].f() / 10000.0).sqrt(), m.get("atk").f() / 10000.0 * rf[0].f() / 10000.0]), 5.0));
                s.ready = true;
            }
            "amp" => { s.amp = Some(self.b.get("amp").f()); }
            _ => {}
        }
        s
    }
    fn passive(&self, sid: i64, cfg: &Cfg) -> Vec<(String, f64)> {
        let pa = &self.passives[&sid];
        let rank = cfg.rank(sid);
        let lp = self.row(pa.lp, cfg.charm_level); let rp = self.row(pa.rp, rank); let rf = self.row(pa.rf, rank);
        pa.fac.iter().map(|(p, fp)| {
            let v = g(&lp, p) * gd(&rp, p, 10000.0) / 1e4 * fp / 1e4;
            (p.clone(), self.scaled(p, v * gd(&rf, p, 10000.0) / 1e4))
        }).collect()
    }
    fn suppression(&self, region: &Region, x: f64) -> f64 {
        let (mut a, mut b) = (region.bands[0].1, region.bands[0].2);
        for &(lim, pa, pb) in &region.bands { if x >= lim { a = pa; b = pb; } }
        (a * x + b).min(self.b.get("upper").f())
    }

    pub fn setup<'a>(&self, region: &'a Region, enc: &'a Enc, cfg: &Cfg, spread: bool) -> Ctx<'a> {
        let mut stats = self.base_sheet.clone();
        for (p, v) in self.row(3, cfg.level) { stats.insert(p.clone(), self.scaled(&p, v)); }
        let k = (0.05f64).max(1.0 + (cfg.my_power / cfg.my_power - 1.0) / 1.0);
        for p in ["Attack", "Defence", "MaxHp", "Speed"] { if let Some(v) = stats.get_mut(p) { *v *= k; } }
        for (p, v) in &cfg.me { stats.insert(p.clone(), *v); }
        let power = cfg.power.unwrap_or(cfg.my_power);
        for p in cfg.me.keys() { if let Some(v) = stats.get_mut(p) { *v *= power / cfg.my_power; } }
        let mut charms: Vec<i64> = cfg.charms_now.clone().unwrap_or_else(|| self.b.get("charms_now").arr().iter().map(|x| x.f() as i64).collect());
        charms.sort();
        let s = self.suppression(region, (power - region.rcmd) / region.rcmd);
        let you = if s > 0.0 { 1.0 + s } else { 1.0 / (1.0 - s) };
        let mut r = self.r.clone();
        r.gap = Some([you, if s < 0.0 && cfg.harsh { 1.0 / you } else { 1.0 }]);
        Ctx { r, region, enc, stats, charms, spread, cfg: cfg.clone(), rounds: enc.rounds, skill_cache: RefCell::new(HashMap::new()), effects: RefCell::new(HashMap::new()) }
    }
    fn skill_for(&self, ctx: &Ctx, sid: i64) -> Skill {
        if let Some(s) = ctx.skill_cache.borrow().get(&sid) { return s.clone(); }
        let s = self.skill(sid, ctx.spread, &ctx.cfg);
        ctx.skill_cache.borrow_mut().insert(sid, s.clone());
        s
    }
    /// build_search.charm_effect: [stats with these Charms added, procs]; cached
    fn effect(&self, ctx: &Ctx, charms: &[i64], techs: &[i64]) -> Rc<(Stats, Procs)> {
        let mut charms = charms.to_vec(); charms.sort();
        let els = if charms.iter().any(|c| self.charm_model.get(c).map_or(false, |m| m.kind == "harmony")) {
            let mut set: Vec<&str> = techs.iter().map(|t| self.pool[t].el.as_str()).collect(); set.sort(); set.dedup(); set.len()
        } else { 0 };
        let key = format!("{}|{}", charms.iter().map(|c| c.to_string()).collect::<Vec<_>>().join(","), els);
        if let Some(h) = ctx.effects.borrow().get(&key) { return h.clone(); }
        let cfg = &ctx.cfg;
        let mut stats = ctx.stats.clone(); let mut procs: Vec<(String, f64, f64, Option<Vec<String>>)> = vec![];
        let mut shield: Option<(i64, i64)> = None;
        for &sid in &charms {
            let m = match self.charm_model.get(&sid) { Some(m) => m, None => continue };
            let rank = cfg.rank(sid);
            match m.kind.as_str() {
                "stat" => { for (p, v) in self.passive(sid, cfg) { *stats.entry(p).or_insert(0.0) += v; } }
                "proc" => {
                    let rk = self.row(2010, rank);
                    let fixed = g(&self.row(1801, cfg.charm_level), "SkillFixedAttack1") * g(&rk, "SkillFixedAttack1") / 1e4;
                    procs.push((m.el.clone(), m.chance, m.coef * (g(&rk, "SkillAttack1") / 1e4 + fixed / g(&cfg.me, "Attack")), m.only.clone()));
                }
                "harmony" => {
                    let per = g(&self.row(1901, cfg.charm_level), "ElementMaster") * g(&self.row(3021, rank), "ElementMaster") / 1e4 * m.fac / 1e4;
                    *stats.entry("ElementMaster".into()).or_insert(0.0) += (4.0f64).min(els as f64) * per;
                }
                "shield" => { shield = Some((sid, rank)); }
                _ => {}
            }
        }
        let mut out = Procs { proc: procs, ..Default::default() };
        if let Some((sid, rank)) = shield {
            let c3 = self.row(3000, rank); let f = self.charm_model[&sid].fac / 1e4;
            out.shield0 = g(&c3, "ShieldByTargetHp") / 1e4 * f + g(&self.row(1801, cfg.charm_level), "SkillFixedShield") * g(&c3, "SkillFixedShield") / 1e4 * f / g(&stats, "MaxHp");
        }
        let h = Rc::new((stats, out));
        ctx.effects.borrow_mut().insert(key, h.clone());
        h
    }
    fn fight(&self, ctx: &Ctx, skills: &[Skill], i: usize, eff: &(Stats, Procs)) -> Vec<Unit> {
        let mut all = vec![Unit::new(&ctx.r, eff.0.clone(), skills.to_vec(), ctx.cfg.level as f64, 0, true, eff.1.clone(), 1.0)];
        for &m in &ctx.enc.mons { let md = &self.monsters[m]; all.push(Unit::new(&ctx.r, md.stats.clone(), md.skills.clone(), ctx.region.level, 1, false, Procs::default(), 1.0)); }
        let mut rng = self.rng_for(i);
        run(&ctx.r, &mut all, false, Some(&mut rng), ctx.rounds, &[]);
        all
    }
    /// build_search.score: (win rate, mean turns of the won fights)
    pub fn score(&self, ctx: &Ctx, ids: &[i64], n: usize, probe: usize, charms: Option<&[i64]>) -> (f64, f64) {
        let skills: Vec<Skill> = ids.iter().map(|&i| self.skill_for(ctx, i)).collect();
        let eff = self.effect(ctx, charms.unwrap_or(&ctx.charms), ids);
        let (mut wins, mut tsum, mut n) = (0usize, 0.0f64, n);
        let mut i = 0;
        while i < n {
            if probe != 0 && i == probe && wins == 0 { n = probe; break; }
            let all = self.fight(ctx, &skills, i, &eff);
            if all[0].hp > 0.0 && all[1..].iter().all(|u| u.hp <= 0.0) { wins += 1; tsum += all[0].turns as f64; }
            i += 1;
        }
        (wins as f64 / n as f64, if wins > 0 { tsum / wins as f64 } else { 99.0 })
    }
    pub fn rank_sets(&self, ctx: &Ctx, sets: &[Vec<i64>], screen: usize, have: &[i64], top: usize, finals: usize) -> Vec<(f64, f64, Vec<i64>)> {
        let mut first: Vec<(f64, f64, Vec<i64>)> = sets.iter().map(|s| { let r = self.score(ctx, s, screen, PROBE, None); (r.0, r.1, s.clone()) }).collect();
        first.sort_by(cmp);
        self.finish(&first, have, top, |s| { let r = self.score(ctx, s, finals, 0, None); (r.0, r.1, s.to_vec()) })
    }
    pub fn finish(&self, first: &[(f64, f64, Vec<i64>)], have: &[i64], top: usize, rescore: impl Fn(&[i64]) -> (f64, f64, Vec<i64>)) -> Vec<(f64, f64, Vec<i64>)> {
        let swaps = |ids: &[i64]| ids.iter().filter(|i| !have.contains(i)).count();
        let mut keep: Vec<Vec<i64>> = vec![];
        for k in 0..5 { keep.extend(first.iter().filter(|x| swaps(&x.2) == k).take(top).map(|x| x.2.clone())); }
        let mut out: Vec<_> = keep.iter().map(|s| rescore(s)).collect();
        out.sort_by(cmp);
        out
    }
    /// build_search.score_charms: (win rate, mean turns, sorted charm ids)
    pub fn score_charms(&self, ctx: &Ctx, ids: &[i64], n: usize, charms: &[i64]) -> (f64, f64, Vec<i64>) {
        let (w, t) = self.score(ctx, ids, n, 0, Some(charms));
        let mut c = charms.to_vec(); c.sort();
        (w, t, c)
    }
    /// build_search.explain: (rows (id, casts, hits, procs, share), median HP left)
    pub fn explain(&self, ctx: &mut Ctx, ids: &[i64], n: usize, charms: Option<&[i64]>) -> (Vec<(i64, f64, f64, f64, f64)>, f64) {
        let skills: Vec<Skill> = ids.iter().map(|&i| self.skill_for(ctx, i)).collect();
        let eff = self.effect(ctx, charms.unwrap_or(&ctx.charms), ids);
        let tr = Rc::new(RefCell::new(Trace::default()));
        ctx.r.trace = Some(tr.clone());
        let mut hp_left = vec![];
        for i in 0..n { let all = self.fight(ctx, &skills, i, &eff); hp_left.push(all[0].hp.max(0.0) / all[0].max); }
        ctx.r.trace = None;
        let t = tr.borrow();
        let mut total = 0.0; for r in &t.rows { total += r.1.removed; }
        let mut rows: Vec<&(i64, TraceRow)> = t.rows.iter().collect();
        rows.sort_by(|a, b| (b.1.removed - a.1.removed).partial_cmp(&0.0).unwrap());
        let rows = rows.into_iter().map(|(id, v)| (*id, v.casts / n as f64, v.hits / v.casts, v.procs / v.casts, v.removed / total)).collect();
        hp_left.sort_by(|a, b| a.partial_cmp(b).unwrap());
        let m = hp_left.len() >> 1;
        (rows, if hp_left.len() % 2 == 1 { hp_left[m] } else { (hp_left[m - 1] + hp_left[m]) / 2.0 })
    }

    // ---- Charm stage (build_search.charm_sets, charm_pairs, rank_charms, charm_advice)
    pub fn charm_sets(have: &[i64], owned: &[i64], modelled: &[i64]) -> Vec<Vec<i64>> {
        let ins: Vec<i64> = owned.iter().copied().filter(|c| modelled.contains(c) && !have.contains(c)).collect();
        let mut out = vec![];
        for &o in have { for &i in &ins { let mut s: Vec<i64> = have.iter().copied().filter(|&c| c != o).collect(); s.push(i); s.sort(); out.push(s); } }
        out
    }
    pub fn charm_pairs(have: &[i64], screened: &[(f64, f64, Vec<i64>)], top: usize) -> Vec<Vec<i64>> {
        let mut ins: Vec<i64> = vec![];
        for (_, _, c) in screened { let i = c.iter().copied().find(|x| !have.contains(x)).unwrap(); if !ins.contains(&i) { ins.push(i); } }
        ins.truncate(top);
        let mut out = vec![];
        for p in combinations(&ins, 2) { for o in combinations(have, 2) {
            let mut s: Vec<i64> = have.iter().copied().filter(|x| !o.contains(x)).collect(); s.extend(p.iter().copied()); s.sort(); out.push(s);
        } }
        out
    }
    /// build_search.rank_charms: for each Technique set the Charm rows (win, turns, charms), best first, baseline included.
    pub fn rank_charms(&self, ctx: &Ctx, techs: &[Vec<i64>], have_in: &[i64], owned: &[i64], modelled: &[i64], screen: usize, finals: usize, top: usize) -> Vec<(Vec<i64>, Vec<(f64, f64, Vec<i64>)>)> {
        let mut have = have_in.to_vec(); have.sort();
        let singles = Self::charm_sets(&have, owned, modelled);
        let run = |t: &[i64], n: usize, sets: &[Vec<i64>]| -> Vec<(f64, f64, Vec<i64>)> { sets.iter().map(|c| self.score_charms(ctx, t, n, c)).collect() };
        let mut first = vec![];
        for t in techs { let mut r = run(t, screen, &singles); r.sort_by(cmp); first.push(r); }
        let mut second = vec![];
        for k in 0..techs.len() {
            let pairs = Self::charm_pairs(&have, &first[k], 6);
            let mut r = run(&techs[k], screen, &pairs); r.sort_by(cmp); second.push(r);
        }
        let mut out = vec![];
        for k in 0..techs.len() {
            let mut keep: Vec<Vec<i64>> = vec![have.clone()];
            keep.extend(first[k].iter().take(top).map(|x| x.2.clone()));
            keep.extend(second[k].iter().take(top).map(|x| x.2.clone()));
            let mut r = run(&techs[k], finals, &keep); r.sort_by(cmp);
            out.push((techs[k].clone(), r));
        }
        out
    }
}

/// Python's sorted(key=(-win, turns)): stable
pub fn cmp(x: &(f64, f64, Vec<i64>), y: &(f64, f64, Vec<i64>)) -> std::cmp::Ordering {
    let a = -x.0 - -y.0;
    if a != 0.0 { return a.partial_cmp(&0.0).unwrap(); }
    (x.1 - y.1).partial_cmp(&0.0).unwrap()
}
pub fn combinations(items: &[i64], k: usize) -> Vec<Vec<i64>> {
    let mut out = vec![]; let mut pick = vec![];
    fn rec(items: &[i64], k: usize, start: usize, pick: &mut Vec<i64>, out: &mut Vec<Vec<i64>>) {
        if pick.len() == k { out.push(pick.clone()); return; }
        for i in start..items.len() { pick.push(items[i]); rec(items, k, i + 1, pick, out); pick.pop(); }
    }
    rec(items, k, 0, &mut pick, &mut out);
    out
}
