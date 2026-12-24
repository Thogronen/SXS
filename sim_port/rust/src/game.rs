// Builds players, relics, monsters, companions and teams from engine\data\game.json and scores fights.
// Port of engine\build.js (itself a port of the non-combat part of scripts\battle_sim.py and companions.py).
// Checked by src\bin\game_parity.rs against engine\test\builds.json (ttk/ttd, win rates, characters).
use crate::battle::*;
use crate::{set_hp, set_sh};
use crate::json::Json;
use std::cell::RefCell;
use std::collections::HashMap;
use std::rc::Rc;

fn g(m: &Stats, k: &str) -> f64 { *m.get(k).unwrap_or(&0.0) }
fn add(a: &mut Stats, b: &Stats, k: f64) { for (p, v) in b { let e = a.entry(p.clone()).or_insert(0.0); *e = *e + v * k; } }
fn add1(a: &mut Stats, p: &str, v: f64) { let e = a.entry(p.to_string()).or_insert(0.0); *e = *e + v; }

/// Python 3.12 sum() of floats (Neumaier), so totals match to the last bit
pub fn py_sum(xs: &[f64]) -> f64 {
    let (mut s, mut c) = (0.0f64, 0.0f64);
    for &x in xs {
        let t = s + x;
        c += if s.abs() >= x.abs() { (s - t) + x } else { (x - t) + s };
        s = t;
    }
    if c != 0.0 && c.is_finite() { s + c } else { s }
}

struct Idx(HashMap<String, usize>);
impl Idx {
    fn of(j: &Json) -> Idx { Idx(j.obj().iter().enumerate().map(|(i, (k, _))| (k.clone(), i)).collect()) }
    fn get<'a>(&self, parent: &'a Json, k: &str) -> &'a Json { match self.0.get(k) { Some(&i) => &parent.obj()[i].1, None => &Json::Null } }
}

pub struct Monster { pub name: String, pub stats: Stats, pub skills: Vec<Skill>, pub elm: [f64; 6] }
pub enum Spec {
    Pve { units: Vec<(Rc<Monster>, f64)>, slots: usize },
    /// a player as the opponent; `skills` replaces that class's loadout (the relic page's class lines)
    Pvp { cls: String, stats: Stats, skills: Option<Vec<Skill>> },
}
#[derive(Clone, Debug)]
pub struct Relic { pub id: i64, pub name: String, pub q: String, pub el: String, pub stats: Vec<(String, f64)>, pub pools: String }
pub struct PartnerDetail { pub group: i64, pub active: Vec<(i64, i64)>, pub passive: Vec<(i64, i64)>, pub level: i64, pub skill_level: i64, pub factors: Stats }

fn load_all_groups() -> HashMap<String, (i64, Json, Vec<i64>)> {
    let mut map = HashMap::new();
    for p in ["sim_port/data/all_monster_groups.json", "../data/all_monster_groups.json", "data/all_monster_groups.json"] {
        if let Ok(txt) = std::fs::read_to_string(p) {
            if let Json::Obj(entries) = crate::json::parse(&txt) {
                for (k, v) in entries {
                    let pc = crate::json::parse(v.get("PropCfg").s());
                    let pg = pc.get("PropGroupId").f() as i64;
                    let fac = pc.get("PropFactors").clone();
                    let sks = crate::json::parse(v.get("ActiveSkills").s()).arr().iter().map(|x| x.f() as i64).collect();
                    map.insert(k, (pg, fac, sks));
                }
            }
            break;
        }
    }
    map
}

pub struct Game {
    pub d: Json, pub p: Json, pub r: Rules,
    float: std::collections::HashSet<String>,
    curves: Idx, entities: Idx, skills: Idx, groups: Idx, stages: Idx,
    all_groups: HashMap<String, (i64, Json, Vec<i64>)>,
    role_prop: HashMap<String, i64>, entity_prop: HashMap<String, i64>,
    raw_cache: RefCell<HashMap<(i64, i64), Rc<Stats>>>,
    mon_cache: RefCell<HashMap<(i64, i64, i64), Rc<Monster>>>,
    pub loadouts: HashMap<String, Vec<Skill>>,
    pet_cache: RefCell<Option<Option<Pet>>>,
    /// pet planner what-if (scripts\pet_model.py globals): when set, replaces the configured pet
    pub plan: RefCell<Option<crate::pets::PetCfg>>,
    /// pet planner patch: HP and shield gained in the fight count as effective HP in time to die
    pub count_healing: std::cell::Cell<bool>,
}

impl Game {
    /// data = game.json, rules = rules.json; `player` overrides data.player (another person's numbers)
    pub fn new(data: Json, rules: &Json, player: Option<Json>) -> Game {
        let p = player.unwrap_or_else(|| data.get("player").clone());
        let key = |a: &Json| format!("{}|{}", a.arr()[0].f() as i64, a.arr()[1].s());
        let mut g = Game {
            float: data.get("float").arr().iter().map(|x| x.s().to_string()).collect(),
            curves: Idx::of(data.get("curves")), entities: Idx::of(data.get("entities")), skills: Idx::of(data.get("skills")),
            groups: Idx::of(data.get("monster_groups")), stages: Idx::of(data.get("stages")),
            all_groups: load_all_groups(),
            role_prop: data.get("role_prop_group").arr().iter().map(|a| (key(a), a.arr()[2].f() as i64)).collect(),
            entity_prop: data.get("entity_prop_group").arr().iter().map(|a| (key(a), a.arr()[2].f() as i64)).collect(),
            r: Rules::from_json(rules), raw_cache: RefCell::new(HashMap::new()), mon_cache: RefCell::new(HashMap::new()),
            loadouts: HashMap::new(), pet_cache: RefCell::new(None), plan: RefCell::new(None), count_healing: std::cell::Cell::new(false), d: data, p,
        };
        let mut lo = HashMap::new();
        for (cls, list) in g.d.get("model").get("loadout").obj() {
            lo.insert(cls.clone(), list.arr().iter().map(|s| g.skill(s)).collect::<Vec<_>>());
        }
        g.loadouts = lo;
        g
    }
    pub(crate) fn m(&self) -> &Json { self.d.get("model") }
    pub(crate) fn cfg(&self) -> &Json { self.p.get("companions") }
    fn level(&self) -> f64 { self.p.get("level").f() }

    // ---------------------------------------------------------------- curves
    pub fn curve_raw(&self, cid: i64, lv: i64) -> Rc<Stats> {
        if let Some(x) = self.raw_cache.borrow().get(&(cid, lv)) { return x.clone(); }
        let mut out = Stats::new();
        let c = self.curves.get(self.d.get("curves"), &cid.to_string());
        let ls = lv.to_string();
        let row = match c.get("levels") { Json::Obj(v) => v.iter().find(|(k, _)| *k == ls).map(|x| &x.1), Json::Arr(v) => v.get(lv as usize), _ => None };
        if let Some(row) = row {
            for (i, p) in c.get("props").arr().iter().enumerate() {
                let v = &row.arr()[i];
                if !v.is_null() { out.insert(p.s().to_string(), v.f()); }
            }
        }
        let rc = Rc::new(out);
        self.raw_cache.borrow_mut().insert((cid, lv), rc.clone());
        rc
    }
    pub(crate) fn scaled(&self, prop: &str, raw: f64) -> f64 { if self.float.contains(prop) { raw / 10000.0 } else { raw } }
    pub fn curve(&self, cid: i64, lv: i64) -> Stats {
        self.curve_raw(cid, lv).iter().map(|(p, v)| (p.clone(), self.scaled(p, *v))).collect()
    }
    fn rank_scale(&self, subrank: &str) -> f64 {
        let strip = |s: &str| s.trim_end_matches(|c: char| c.is_ascii_digit()).to_string();
        let mut rank = if subrank.contains('_') {
            let i = subrank.rfind('_').unwrap();
            if subrank[i + 1..].chars().all(|c| c.is_ascii_digit()) { subrank[..i].to_string() } else { subrank.to_string() }
        } else { strip(subrank) };
        if rank == "Godtouched" || rank == "Demigod" { rank = subrank.split('_').next().unwrap().to_string(); }
        self.d.get("rank_scale").get(&rank).f()
    }

    // ---------------------------------------------------------------- characters
    fn class_part(&self, cls: &str) -> (Stats, Stats) {
        let prof = self.d.get("prof").get(cls);
        let p = &self.p;
        let mut base = self.curve(1, p.get("level").f() as i64);
        add(&mut base, &self.curve(50, p.get("subrank_idx").f() as i64), 1.0);
        let mut part = Stats::new(); let mut pct: HashMap<String, f64> = HashMap::new();
        for (k, v) in prof.get("feature").obj() {
            if k.ends_with("Rate") && k.starts_with("Base") { pct.insert(k[..k.len() - 4].to_string(), v.f() / 10000.0); }
            else { let s = self.scaled(k, v.f()); add1(&mut part, k, s); }
        }
        let mut eff = Stats::new();
        for (k, v) in &base { if k.starts_with("Base") { eff.insert(k.clone(), v * (1.0 + pct.get(k).copied().unwrap_or(0.0))); } }
        for k in ["MaxHp", "Attack", "Defence", "Speed"] { part.insert(k.to_string(), g(&eff, &format!("Base{}", k))); }
        let rest = |c: Stats| -> Stats { c.into_iter().filter(|(k, _)| !k.starts_with("Base")).collect() };
        let pre = prof.get("pre").s();
        let lvl = if pre != "None" { p.get("class2_level").f() } else { p.get("class1_level").f() } as i64;
        add(&mut part, &rest(self.curve(prof.get("level_prop").f() as i64, lvl)), 1.0);
        if pre != "None" {
            let pp = self.d.get("prof").get(pre).get("level_prop").f() as i64;
            add(&mut part, &rest(self.curve(pp, p.get("class1_level").f() as i64)), 1.0);
        }
        (part, eff)
    }
    /// (stats, eff): the stat screen moved from Mage to this class
    pub fn character(&self, cls: &str) -> (Stats, Stats) {
        let p = &self.p;
        let (mage, _) = self.class_part("Fashi");
        let (fresh, eff) = self.class_part(cls);
        let pid = self.role_prop.get(&format!("1|{}", p.get("subrank").s())).copied().unwrap_or(3);    // the rank's level constants (3 = Bronze)
        let mut s = self.curve(pid, p.get("level").f() as i64);
        add(&mut s, &p.get("sheet").fmap(), 1.0);
        add(&mut s, &p.get("assumed").fmap(), 1.0);
        add(&mut s, &mage, -1.0);
        add(&mut s, &fresh, 1.0);
        if cls == "Fashi" { add(&mut s, &p.get("mage_charms").fmap(), 1.0); }
        (s, eff)
    }

    // ---------------------------------------------------------------- relics
    pub fn relics(&self, level: Option<i64>, star: Option<i64>, tasks: bool) -> Vec<Relic> {
        let level = level.unwrap_or(self.p.get("relic_level").f() as i64);
        let star = star.unwrap_or(self.p.get("relic_star").f() as i64);
        let mut out = vec![];
        for r in self.d.get("relics").arr() {
            if (r.get("task").s() != "0") != tasks { continue; }
            let cur = self.curve_raw(r.get("level_prop").get("0").f() as i64, level);
            let scale = self.curve_raw(r.get("star_scale").f() as i64, star);
            let mut stats: Vec<(String, f64)> = vec![];
            for p in r.get("props").arr() {
                let p = p.s();
                if let Some(c) = cur.get(p) {
                    let v = self.scaled(p, *c) * (scale.get(p).copied().unwrap_or(10000.0) / 10000.0);
                    match stats.iter_mut().find(|x| x.0 == p) { Some(x) => x.1 = x.1 + v, None => stats.push((p.to_string(), v)) }
                }
            }
            if !stats.is_empty() {
                out.push(Relic { id: r.get("id").f() as i64, name: r.get("name").s().to_string(), q: r.get("q").s().to_string(), el: r.get("el").s().to_string(),
                    stats, pools: r.get("pools").s().to_string() });
            }
        }
        out
    }
    pub fn with_relics(&self, stats: &Stats, eff: &Stats, relics: &[&Relic]) -> Stats {
        let mut s = stats.clone();
        let slot = self.m().get("slot_bonus").f();
        for r in relics {
            // insertion order kept (JS/Python dict order): float sums into one stat must add in the same order
            for (p, raw) in &r.stats {
                let v = raw * slot;
                if p.starts_with("Base") && p.ends_with("Percent") {
                    let stat = &p[4..p.len() - 7];
                    add1(&mut s, stat, g(eff, &format!("Base{}", stat)) * v);
                } else if p.starts_with("HangUp") { continue; }
                else { add1(&mut s, p, v); }
            }
        }
        s
    }

    // ---------------------------------------------------------------- skills
    pub(crate) fn entity(&self, eid: i64) -> Option<&Json> { let j = self.entities.get(self.d.get("entities"), &eid.to_string()); if j.is_null() { None } else { Some(j) } }
    pub(crate) fn skill_ec(&self, sid: i64) -> i64 { self.skills.get(self.d.get("skills"), &sid.to_string()).get("ec").f() as i64 }
    /// ([(attack fraction, fixed damage)] per SkillAttackN, cooldown in turns)
    pub fn coef(&self, sid: i64) -> (Vec<(f64, f64)>, f64) {
        let ent = match self.entity(self.skill_ec(sid)) { Some(e) => e, None => return (vec![], 0.0) };
        let rp = ent.arr()[0].f() as i64; let fac = &ent.arr()[1];
        let player = rp == 2010;
        let raw = self.curve_raw(rp, if player { self.p.get("skill_rank").f() as i64 } else { 1 });
        let rank = |k: &str| raw.get(k).map(|v| v / 10000.0).unwrap_or(1.0);
        let lv = self.curve_raw(1801, self.p.get("skill_level").f() as i64);
        let mut out = vec![];
        for i in [1, 2] {
            let a = format!("SkillAttack{}", i);
            if !fac.has(&a) { continue; }
            let frac = fac.get(&a).f() / 10000.0 * rank(&a);
            let f = format!("SkillFixedAttack{}", i);
            let fixed = if player { g(&lv, &f) * rank(&f) * fac.get(&f).f() / 10000.0 } else { 0.0 };
            out.push((frac, fixed));
        }
        (out, (fac.get("CD").f() / 10000.0).floor())
    }
    /// One model.loadout entry as a fight skill
    pub fn skill(&self, spec: &Json) -> Skill {
        let id = spec.get("id").f() as i64;
        let (mut c, cd) = self.coef(id);
        if c.is_empty() { c = vec![(0.0, 0.0)]; }
        let n = spec.get("n_hits").f() as usize;
        let mut hits = vec![];
        for i in 0..n { hits.push(c[(c.len() - 1).min(if c.len() > 1 && i == n - 1 { 1 } else { 0 })]); }
        if id == 10036 { hits = self.wind_hits(self.p.get("skill_rank").f() as i64, self.p.get("skill_level").f() as i64, 7); }
        let mut s = Skill { id, el: spec.get("el").s().to_string(), hits, area: spec.get("area").f(), falloff: spec.get("falloff").f(), cd, ctrl: spec.get("ctrl").f(), ..Default::default() };
        let ex = spec.get("extra");
        s.each = ex.get("each").b(); s.bounce = ex.get("bounce").b(); s.ready = ex.get("ready").b();
        if ex.has("summon") { let a = ex.get("summon").arr(); s.summon = Some((Summon::Plain(a[0].f()), a[1].f())); }
        if ex.has("heal") { s.heal = Some(self.heal_coef(ex.get("heal").arr()[1].f() as i64)); }
        if ex.has("shield") { let a = ex.get("shield").arr(); s.shield = Some((a[0].s().to_string(), a[1].f())); }
        if ex.has("selfbuff") { let b = ex.get("selfbuff"); s.selfbuff = Some((b.get("turns").f(), b.get("stats").obj().iter().map(|(k, v)| (k.clone(), v.f())).collect())); }
        if ex.has("amp") { s.amp = Some(ex.get("amp").f()); }
        if ex.has("bless") { let a = ex.get("bless").arr(); s.bless = Some((a[0].f(), a[1].f(), a[2].f())); }
        s
    }
    fn wind_hits(&self, rank: i64, level: i64, waves: usize) -> Vec<(f64, f64)> {
        let r = self.curve_raw(2010, rank); let w = self.m().get("wind_wave").f();
        let fixed = g(&self.curve_raw(1801, level), "SkillFixedAttack1") * (g(&r, "SkillFixedAttack1") / 10000.0) * w;
        vec![(w * (g(&r, "SkillAttack1") / 10000.0), fixed); waves]
    }
    fn heal_coef(&self, sid: i64) -> (f64, f64) {
        let fac = &self.entity(self.skill_ec(sid)).unwrap().arr()[1];
        let rk = self.curve_raw(2010, self.p.get("skill_rank").f() as i64);
        (fac.get("SkillCureByHp").f() / 10000.0 * g(&rk, "SkillCureByHp") / 10000.0,
         g(&self.curve_raw(1801, self.p.get("skill_level").f() as i64), "SkillFixedCure") * g(&rk, "SkillFixedCure") / 10000.0 * fac.get("SkillFixedCure").f() / 10000.0)
    }

    // ---------------------------------------------------------------- monsters and stages
    pub fn monster(&self, mid: i64, group: i64, level: f64) -> Rc<Monster> {
        let key = (mid, group, level as i64);   // levels are whole numbers in every stage
        if let Some(m) = self.mon_cache.borrow().get(&key) { return m.clone(); }
        let grp = self.groups.get(self.d.get("monster_groups"), &format!("{}_{}", mid, group));
        let sub = self.p.get("subrank").s();
        let (pg_id, factors_owned, skills_owned);
        let (factors, skills_list): (&Json, Vec<i64>) = if !grp.is_null() {
            pg_id = grp.get("prop_group").f() as i64;
            (grp.get("factors"), grp.get("skills").arr().iter().map(|x| x.f() as i64).collect())
        } else if let Some((pg, fac, sks)) = self.all_groups.get(&format!("{}/{}", mid, group)) {
            pg_id = *pg;
            factors_owned = fac.clone();
            skills_owned = sks.clone();
            (&factors_owned, skills_owned)
        } else {
            panic!("unknown monster group {}/{}", mid, group);
        };
        let lp = self.role_prop[&format!("{}|{}", pg_id, sub)];
        let curve = self.curve(lp, level as i64);
        let mut stats = Stats::new();
        for (p, v) in &curve { stats.insert(p.clone(), v * factors.get(p).f() / 10000.0); }
        if let Some(p) = crate::planner::model::model().monster_special.get(&mid) { stats.insert(format!("Weak:{p}"), 1.0); }
        stats.insert("RankScale".into(), self.rank_scale(sub));
        let mut skills = vec![];
        for sid in skills_list {
            let (c, cd) = self.coef(sid);
            let el = self.d.get("skill_element").get(&sid.to_string()).s().to_string();
            let known = !c.is_empty() && c[0].0 > 0.0;
            if known || !el.is_empty() {
                skills.push(Skill { id: sid, el: if el.is_empty() { "None".into() } else { el }, hits: if known { vec![c[0]] } else { vec![(0.5, 0.0)] }, area: 1.0, falloff: 0.0, cd, ctrl: 0.0, ..Default::default() });
            }
        }
        if skills.is_empty() { let mut s = Skill::from_json(self.m().get("fallback")); s.hits = vec![(0.5, 0.0)]; skills.push(s); }
        let mname = self.d.get("monster_names").get(&mid.to_string()).s().to_string();
        let mut elm = [1.0f64; 6];
        let me_tbl = self.d.get("monster_elem");
        if me_tbl.has(&mname) {
            let row = me_tbl.get(&mname);
            for (ei, en) in ["Wind", "Water", "Fire", "Light", "Dark", "None"].iter().enumerate() {
                if row.has(en) {
                    let v = row.get(en);
                    elm[ei] = if v.has("v") { v.get("v").f() } else { v.f() };
                }
            }
        }
        let m = Rc::new(Monster { name: mname, stats, skills, elm });
        self.mon_cache.borrow_mut().insert(key, m.clone());
        m
    }
    /// A fight's opposing side. `level` overrides the stage level; `team` = false for region bosses.
    pub fn stage(&self, sid: i64, level: Option<f64>, team: bool) -> Spec {
        let s = self.stages.get(self.d.get("stages"), &sid.to_string());
        self.stage_from_json(s, level, team)
    }
    pub fn stage_from_json(&self, s: &Json, level: Option<f64>, team: bool) -> Spec {
        let lv = level.unwrap_or(s.get("level").f());
        let slots = if team && s.get("support_team").b() {
            let n = self.d.get("team_size").get(s.get("type").s());
            (if n.is_null() { 1.0 } else { n.f() } - 1.0) as usize
        } else { 0 };
        let grp = if s.has("group") { s.get("group").f() as i64 } else { 0 };
        Spec::Pve { units: s.get("waves").arr()[0].arr().iter().map(|m| (self.monster(m.f() as i64, grp, lv), lv.trunc())).collect(), slots }
    }

    // ---------------------------------------------------------------- companions
    pub(crate) fn part(&self, eid: i64, rank: i64, level: i64, ratio: &str, fixed: &str) -> (f64, f64) {
        let e = self.entity(eid).unwrap();
        let rp = e.arr()[0].f() as i64; let fac = &e.arr()[1];
        let r = self.curve_raw(rp, rank);
        let frac = fac.get(ratio).f() / 10000.0 * r.get(ratio).copied().unwrap_or(10000.0) / 10000.0;
        let fc = self.plan.borrow().as_ref().map(|c| c.flat).filter(|&x| x > 0).unwrap_or(1801);
        let flat = g(&self.curve_raw(fc, level), fixed) * r.get(fixed).copied().unwrap_or(10000.0) / 10000.0 * fac.get(fixed).f() / 10000.0;
        // PT047b: the flat part is the skill-level curve value as is, no region scale (pet_model.py)
        (frac, flat)
    }
    pub(crate) fn pet_stats(&self, name: &str, level: i64) -> Stats {
        let id = self.m().get("pets").get(name).get("id").f() as i64;
        self.curve(self.d.get("pet_level_prop").get(&id.to_string()).get("1").f() as i64, level)
    }
    /// Apply 2pc/4pc equipment suit stat bonuses from equip_suits.json (`suits`: slice of `(suit_id, pieces)`).
    pub fn apply_equip_suits(stats: &mut Stats, suits: &[(i64, i64)]) {
        if suits.is_empty() { return; }
        let table = crate::json::parse(include_str!("../../data/equip_suits.json"));
        for &(sid, pieces) in suits {
            if pieces < 2 { continue; }
            for row in table.arr() {
                if row.get("suit_id").f() as i64 != sid { continue; }
                Self::apply_suit_block(stats, row.get("stats2"));
                if pieces >= 4 {
                    Self::apply_suit_block(stats, row.get("stats4"));
                    Self::apply_suit4_prebattle(stats, sid);
                }
                break;
            }
        }
    }
    /// Exact table-verified pre-battle and triggered 4pc set bonuses (no assumptions).
    pub(crate) fn apply_suit4_prebattle(stats: &mut Stats, suit_id: i64) {
        match suit_id {
            2  => { *stats.entry("_suit_shield0".to_string()).or_insert(0.0) += 0.095; }
            3  => { *stats.entry("_suit_repression".to_string()).or_insert(0.0) += 0.22; }
            12 => {
                *stats.entry("_suit_cheat".to_string()).or_insert(0.0) = 1.0;
                *stats.entry("_suit_cheat_heal".to_string()).or_insert(0.0) = 0.02;
            }
            16 => { *stats.entry("_suit_masterful".to_string()).or_insert(0.0) += 0.23; }
            19 => { *stats.entry("_suit_cd_red".to_string()).or_insert(0.0) += 1.0; }
            26 => { *stats.entry("MoveDist".to_string()).or_insert(0.0) += 2.0; }
            41 => {
                *stats.entry("DmgAddPercent".to_string()).or_insert(0.0) += 0.15;
                *stats.entry("DmgReducePercent".to_string()).or_insert(0.0) += 0.15;
            }
            45 => { *stats.entry("_suit_resonance".to_string()).or_insert(0.0) += 0.20; }
            51 => { *stats.entry("_suit_cheat".to_string()).or_insert(0.0) = 1.0; }
            66 => { *stats.entry("_suit_spoils".to_string()).or_insert(0.0) += 0.04; }
            69 => {
                *stats.entry("BeCureAddPercent".to_string()).or_insert(0.0) += 0.10;
                *stats.entry("BeCureAdd".to_string()).or_insert(0.0) += 1469.0;
            }
            70 => { *stats.entry("DmgReducePercent".to_string()).or_insert(0.0) += 0.04; }
            74 => { *stats.entry("_suit_keen_edge".to_string()).or_insert(0.0) += 0.20; }
            76 => { *stats.entry("_suit_mania".to_string()).or_insert(0.0) += 0.02; }
            78 => { *stats.entry("DmgReducePercent".to_string()).or_insert(0.0) += 0.10; }
            _ => {}
        }
    }
    fn apply_suit_block(stats: &mut Stats, block: &Json) {
        for (k, val) in block.obj() {
            let v = val.f();
            match k.as_str() {
                "BaseAttackPercent" => if let Some(x) = stats.get_mut("Attack") { *x *= 1.0 + v; },
                "BaseDefencePercent" => if let Some(x) = stats.get_mut("Defence") { *x *= 1.0 + v; },
                "BaseMaxHpPercent" => if let Some(x) = stats.get_mut("MaxHp") { *x *= 1.0 + v; },
                "BaseSpeedPercent" => if let Some(x) = stats.get_mut("Speed") { *x *= 1.0 + v; },
                _ => { *stats.entry(k.clone()).or_insert(0.0) += v; }
            }
        }
    }
    /// Apply `[main, sub1, sub2, sub3]` formation (1.0, 0.5, 0.5, 0.5) and optional idle pets (0.2) from pet_stats.json.
    pub fn apply_pet_formation(&self, stats: &mut Stats, formation: &[&str], idle: &[&str], level: i64) {
        let table = crate::json::parse(include_str!("../../data/pet_stats.json"));
        let lv_key = match level { 1..=25 => "1", 26..=75 => "50", 76..=125 => "100", _ => "150" };
        let apply_one = |st: &mut Stats, name: &str, factor: f64| {
            // Prefer exact pet_level_prop curve if present in m(), else fall back to pet_stats.json reference levels
            let pets_m = self.m().get("pets");
            if !pets_m.get(name).is_null() {
                add(st, &self.pet_stats(name, level), factor);
                return;
            }
            for row in table.arr() {
                if row.get("name").s().eq_ignore_ascii_case(name) {
                    let hp = row.get(&format!("hp_lv{}", lv_key)).f();
                    let atk = row.get(&format!("atk_lv{}", lv_key)).f();
                    let def = row.get(&format!("def_lv{}", lv_key)).f();
                    let spd = row.get(&format!("spd_lv{}", lv_key)).f();
                    *st.entry("MaxHp".to_string()).or_insert(0.0) += hp * factor;
                    *st.entry("Attack".to_string()).or_insert(0.0) += atk * factor;
                    *st.entry("Defence".to_string()).or_insert(0.0) += def * factor;
                    *st.entry("Speed".to_string()).or_insert(0.0) += spd * factor;
                    break;
                }
            }
        };
        let factors = [1.0, 0.5, 0.5, 0.5];
        for (i, &nm) in formation.iter().take(4).enumerate() {
            if !nm.is_empty() { apply_one(stats, nm, factors[i]); }
        }
        for &nm in idle {
            if !nm.is_empty() { apply_one(stats, nm, 0.2); }
        }
    }
    /// Only a what-if pet adds stats: partner affinity stats are already in the panel numbers
    pub fn add_to_player(&self, stats: &Stats) -> Stats {
        if let Some(plan) = &*self.plan.borrow() { return self.plan_stats(stats, plan); }
        let mut s = stats.clone();
        let pet = self.cfg().get("pet");
        if !pet.get("name").is_null() && !pet.get("name").s().is_empty() && !pet.get("in_panel").b() {
            let lv = if pet.get("level").is_null() { 30.0 } else { pet.get("level").f() };
            add(&mut s, &self.pet_stats(pet.get("name").s(), lv as i64), 1.0);
        }
        let suits_cfg = self.cfg().get("equip_suits");
        if !suits_cfg.is_null() {
            let suits: Vec<(i64, i64)> = suits_cfg.arr().iter().filter_map(|e| {
                if !e.arr().is_empty() { Some((e.arr()[0].f() as i64, e.arr().get(1).map(|x| x.f() as i64).unwrap_or(2))) }
                else if !e.get("suit_id").is_null() { Some((e.get("suit_id").f() as i64, e.get("pieces").f() as i64)) }
                else { None }
            }).collect();
            Self::apply_equip_suits(&mut s, &suits);
        }
        let form_cfg = self.cfg().get("pet_formation");
        if !form_cfg.is_null() && !form_cfg.arr().is_empty() {
            let lv = if pet.get("level").is_null() { 50 } else { pet.get("level").f() as i64 };
            let form: Vec<&str> = form_cfg.arr().iter().map(|x| x.s()).collect();
            let idle: Vec<&str> = self.cfg().get("pet_idle").arr().iter().map(|x| x.s()).collect();
            self.apply_pet_formation(&mut s, &form, &idle, lv);
        }
        s
    }
    pub(crate) fn skill_rank(&self, sid: i64, over: &Json) -> i64 {
        if !over.is_null() && over.f() != 0.0 { return over.f() as i64; }
        let q = self.d.get("item_quality").get(&sid.to_string()).s();
        self.d.get("min_rank_by_quality").get(q).f() as i64
    }
    pub fn pet(&self) -> Option<Pet> {
        if let Some(plan) = &*self.plan.borrow() {
            return if plan.name.is_empty() { None } else { Some(self.pet_build(&plan.name, plan.rank, plan.skill_level, plan.on_override.as_deref())) };
        }
        if let Some(c) = &*self.pet_cache.borrow() { return c.clone(); }
        let cfg = self.cfg().get("pet");
        let r = if cfg.get("name").is_null() || cfg.get("name").s().is_empty() { None } else {
            let rank = if cfg.get("skill_rank").is_null() || cfg.get("skill_rank").f() == 0.0 { None } else { Some(cfg.get("skill_rank").f() as i64) };
            let level = if cfg.get("skill_level").is_null() { 38 } else { cfg.get("skill_level").f() as i64 };
            Some(self.pet_build(cfg.get("name").s(), rank, level, None))
        };
        *self.pet_cache.borrow_mut() = Some(r.clone());
        r
    }
    /// companions.Companions.pet(): the pet's assist skill at a rank and skill level. `on_override` = the planner's stats-only trick.
    pub fn pet_build(&self, name: &str, rank_over: Option<i64>, level: i64, on_override: Option<&str>) -> Pet {
        let b = self.m().get("pets").get(name);
        let skill = b.get("skill").f() as i64;
        let rank = match rank_over { Some(r) => r, None => self.skill_rank(skill, &Json::Null) };
        let on = on_override.unwrap_or(b.get("on").s()).to_string();
        let mut p = Pet { skill, on: on.clone(), el: b.get("el").s().to_string(), area: b.get("area").f(), large: b.get("large").f(), below: b.get("below").f(),
            step: b.get("step").f(), max: b.get("max").f(), stacks: b.get("stacks").f(), ..Default::default() };
        if b.has("limit") { let a = b.get("limit").arr(); p.limit = Some((a[0].f(), a[1].f())); }
        let ent = b.get("entity").f() as i64;
        if on == "damage" {
            p.hit = self.part(self.skill_ec(skill), rank, level, "SkillAttack1", "SkillFixedAttack1");
            if b.has("weaken") {
                let a = b.get("weaken").arr();
                let e = self.entity(a[1].f() as i64).unwrap(); let rp = e.arr()[0].f() as i64; let fac = &e.arr()[1];
                p.weaken = Some((a[0].f(), -fac.get("AttackScale").f() / 10000.0 * self.curve_raw(rp, rank).get("AttackScale").copied().unwrap_or(10000.0) / 10000.0));
            }
        } else if on == "hurt" {
            p.amount = vec![self.part(ent, rank, level, "ShieldByDefence", "SkillFixedShield")];
        } else if on == "ally" || on == "low_hp" {
            p.heal = self.part(ent, rank, level, "SkillCureByHp", "SkillFixedCure");
        } else if skill == 16005 {
            p.buff = vec![("Attack".into(), self.part(ent, rank, level, "AttackScale", "FixedAttack")),
                          ("Speed".into(), self.part(ent, rank, level, "SpeedScale", "FixedSpeed"))];
        } else if skill == 16007 {
            p.buff = vec![("Defence".into(), self.part(ent, rank, level, "DefenceScale", "FixedDefence"))];
            p.shield_amount = self.part(b.get("shield").f() as i64, rank, level, "ShieldByDefence", "SkillFixedShield");
        }
        if on == "damage" && self.count_healing.get() && b.has("xfx") {      // planner-only extra effects (PT049, pet_model._pet)
            let gs = self.plan.borrow().as_ref().map(|c| c.gs).unwrap_or(1.0);
            let x = b.get("xfx"); let mut xf = crate::battle::Xfx::default();
            if x.has("defdown") { let a = x.get("defdown").arr(); xf.defdown = Some((a[0].f(), a[1].f(), a[2].f() as usize, a[3].f())); }
            if x.has("quack") {
                let q = self.ent_stats(x.get("quack").f() as i64, rank, level, gs);
                let f = |k: &str| q.iter().find(|e| e.0 == k).map(|e| e.1).unwrap_or(0.0);
                xf.quack = Some((-f("AttackScale"), -f("DefenceScale"), 1.0));
            }
            if x.has("grow") { let a = x.get("grow").arr(); xf.grow = Some((a[0].f(), a[1].f() as i64)); }
            if x.has("boost") { let a = x.get("boost").arr(); xf.boost = Some((self.ent_stats(a[0].f() as i64, rank, level, gs), a[1].f() as i64)); }
            if x.has("heal") { xf.heal = Some(self.part(x.get("heal").f() as i64, rank, level, "SkillCureByHp", "SkillFixedCure")); }
            p.fx = Some(crate::battle::Fx { xfx: Some(xf), ..Default::default() });
        }
        if on == "buff" && self.count_healing.get() {      // planner-only effects (PT047, pet_model._pet)
            let gs = self.plan.borrow().as_ref().map(|c| c.gs).unwrap_or(1.0);
            let st = |e: &Json| self.ent_stats(e.f() as i64, rank, level, gs);
            let mut fx = crate::battle::Fx::default();
            if b.has("cd_cut") { fx.cd_cut = b.get("cd_cut").f(); }
            if b.has("guardian") {
                let a = b.get("guardian").arr();
                let pu = if b.get("entity").is_null() { vec![] } else { self.ent_stats(b.get("entity").f() as i64, rank, level, gs) };   // Power Unsealed arrives when Guardian Angel ends
                fx.guardian = Some((a[0].f() as i64, a[1].f(), pu));
            }
            if b.has("timed") { let a = b.get("timed").arr(); fx.timed = Some((st(&a[0]), a[1].f())); }
            if b.has("sleep") { let a = b.get("sleep").arr(); fx.sleep = Some((st(&a[0]), st(&a[1]), a[2].f() as i64)); }
            if b.has("gleam") { let a = b.get("gleam").arr(); fx.gleam = Some((st(&a[0]), a[1].f() as i64)); }
            p.fx = Some(fx);
        }
        p
    }
    fn passive_stats(&self, sid: i64, rank: i64, level: i64) -> Stats {
        let pa = self.skills.get(self.d.get("skills"), &sid.to_string()).get("passive");
        let a = pa.arr();
        let (rank_prop, group, rank_factor, fac) = (a[0].f() as i64, a[1].f() as i64, a[2].f() as i64, &a[3]);
        let mut out = Stats::new();
        if fac.obj().is_empty() { return out; }
        let lp = self.entity_prop[&format!("{}|{}", group, self.p.get("subrank").s())];
        for (p, f) in fac.obj() {
            let mut v = g(&self.curve_raw(lp, level), p) * self.curve_raw(rank_prop, rank).get(p.as_str()).copied().unwrap_or(10000.0) / 10000.0 * f.f() / 10000.0;
            v *= self.curve_raw(rank_factor, rank).get(p.as_str()).copied().unwrap_or(10000.0) / 10000.0;
            out.insert(p.clone(), self.scaled(p, v));
        }
        out
    }
    pub fn partner_detail(&self, name: &str, level: i64) -> PartnerDetail {
        let sub = self.p.get("subrank").s();
        let rank = sub.trim_end_matches(|c: char| c.is_ascii_digit());
        let id = self.m().get("partner_ids").get(name).f();
        let row = self.d.get("npc_level").arr().iter().find(|r| r.get("cls").f() == id && r.get("rank").s() == rank && r.get("min").f() <= level as f64 && r.get("max").f() >= level as f64)
            .unwrap_or_else(|| panic!("no partner data for {} at level {}", name, level));
        let c = self.d.get("npc_prof").get(&(row.get("detail").f() as i64).to_string());
        let ranks = |a: &str, b: &str| -> Vec<(i64, i64)> { c.get(a).arr().iter().zip(c.get(b).arr()).map(|(s, r)| (s.f() as i64, r.f() as i64)).collect() };
        PartnerDetail { group: row.get("prop_group").f() as i64, active: ranks("active", "active_ranks"), passive: ranks("passive", "passive_ranks"), level,
            skill_level: level + c.get("skill_level_offset").f() as i64, factors: c.get("factors").fmap() }
    }
    pub fn partner_base(&self, name: &str, level: Option<i64>) -> (Stats, PartnerDetail) {
        let d = self.partner_detail(name, level.unwrap_or(self.cfg().get("partner_level").f() as i64));
        let lp = self.role_prop[&format!("{}|{}", d.group, self.p.get("subrank").s())];
        let mut stats = Stats::new();
        for (p, v) in self.curve(lp, d.level) { stats.insert(p.clone(), v * g(&d.factors, &p) / 10000.0); }
        for &(sid, rank) in &d.passive { add(&mut stats, &self.passive_stats(sid, rank, d.skill_level), 1.0); }
        (stats, d)
    }
    fn active_hits(&self, sid: i64, rank: i64, level: i64) -> (Vec<(f64, f64)>, f64) {
        let e = self.entity(self.skill_ec(sid)).unwrap(); let rp = e.arr()[0].f() as i64; let fac = &e.arr()[1];
        let r = self.curve_raw(rp, rank); let lv = self.curve_raw(1801, level);
        let at = |k: &str| r.get(k).map(|v| v / 10000.0).unwrap_or(1.0);
        let mut out = vec![];
        for i in [1, 2] {
            let (a, f) = (format!("SkillAttack{}", i), format!("SkillFixedAttack{}", i));
            if fac.has(&a) { out.push((fac.get(&a).f() / 10000.0 * at(&a), g(&lv, &f) * at(&f) * fac.get(&f).f() / 10000.0)); }
        }
        (out, (fac.get("CD").f() / 10000.0).floor())
    }
    pub fn partner_skills(&self, d: &PartnerDetail) -> Vec<Skill> {
        let el = |sid: i64| match sid { 10035 | 10003 => "Water", 10028 => "Fire", 10006 | 10005 | 10001 | 10043 | 10036 => "Wind", _ => "None" };
        let m = self.m();
        d.active.iter().map(|&(sid, rank)| {
            let level = d.skill_level;
            let (hits, cd) = self.active_hits(sid, rank, level);
            let sk = sid.to_string();
            let pa = m.get("partner_area").get(&sk); let pf = m.get("partner_falloff").get(&sk);
            let mut s = Skill { id: sid, el: el(sid).into(), hits: hits.iter().take(1).copied().collect(), area: if pa.is_null() { 1.0 } else { pa.f() },
                falloff: pf.f(), cd, ctrl: 0.0, ..Default::default() };
            if sid == 10001 { s.hits = vec![hits[0]; 5]; }
            else if sid == 10036 { s.hits = self.wind_hits(rank, level, 7); s.area = 3.0; }
            else if sid == 10020 { s.ally_heal = Some(self.part(self.skill_ec(sid), rank, level, "SkillCureByHp", "SkillFixedCure")); }
            else if sid == 10060 { s.prebuff_amount = Some(self.part(24190, rank, level, "StatusAdd1", "StatusFixedAdd2")); s.prebuff = true; }
            else if sid == 10051 {
                let rate = self.part(24214, rank, level, "CritRatePercent", "FixedCritPower");
                s.selfbuff = Some((4.0, vec![("CritRatePercent".into(), rate.0), ("CritPowerPercent".into(), rate.1 / 10000.0)]));
            } else if sid == 10019 { s.summon = Some((Summon::Plain(0.45), 5.0)); }
            if s.hits.is_empty() && s.ally_heal.is_none() && !s.prebuff && s.selfbuff.is_none() && s.summon.is_none() { panic!("partner skill {} is not modelled", sid); }
            if s.hits.is_empty() { s.hits = vec![(0.0, 0.0)]; }
            s
        }).collect()
    }

    // ---------------------------------------------------------------- units and teams
    /// tier_page.py class lines: a class fights with its own line's Techniques only (notes\facts.md B040). Same table as scripts\tier_page.py.
    pub fn line_loadout(&self, cls: &str) -> Option<Vec<Skill>> {
        let ids: &[i64] = match cls {
            "Shushi" => &[10072, 10036, 10075, 10034], "Xianzhe" => &[10031, 10072, 10036, 10081],
            "Huwei" => &[10009, 10011, 10010, 10044], "Doushi" => &[10009, 10011, 10055, 10016], _ => return None };
        let all: Vec<&Skill> = self.loadouts.values().flat_map(|l| l.iter()).collect();
        Some(ids.iter().map(|id| all.iter().find(|s| s.id == *id).map(|s| (*s).clone()).expect("class line skill")).collect())
    }
    /// Fight skills by id, from every class's loadout (the relic page's class lines)
    pub fn skills_by_ids(&self, ids: &[i64]) -> Vec<Skill> {
        let all: Vec<&Skill> = self.loadouts.values().flat_map(|l| l.iter()).collect();
        ids.iter().map(|id| all.iter().find(|s| s.id == *id).map(|s| (*s).clone()).unwrap_or_else(|| panic!("skill {}", id))).collect()
    }
    /// battle_sim.LOADOUT[cls] and PROCS[cls] as the importers see them (no class-line swap)
    pub fn base_loadout(&self, cls: &str) -> (Vec<Skill>, Procs) { (self.loadouts[cls].clone(), Procs::from_json(self.m().get("procs").get(cls))) }
    pub fn make(&self, cls: &str, stats: &Stats, side: i64, pvp: bool, skills: Option<&[Skill]>) -> Unit {
        let sk = skills.map(|s| s.to_vec()).unwrap_or_else(|| self.loadouts[cls].clone());
        Unit::new(&self.r, stats.clone(), sk, self.level(), side, true, Procs::from_json(self.m().get("procs").get(cls)), if pvp { 0.5 } else { 1.0 })
    }
    pub fn foes(&self, spec: &Spec, side: i64) -> Vec<Unit> {
        match spec { Spec::Pve { units, .. } => units.iter().map(|(m, lv)| { let mut u = Unit::new(&self.r, m.stats.clone(), m.skills.clone(), *lv, side, false, Procs::default(), 1.0); u.elm = m.elm; u }).collect(), _ => vec![] }
    }
    pub fn ally(&self, name: &str, pvp: bool) -> Unit {
        let (stats, d) = self.partner_base(name, None);
        let mut u = Unit::new(&self.r, stats, self.partner_skills(&d), d.level as f64, 0, true, Procs::default(), if pvp { 0.5 } else { 1.0 });
        u.name = name.to_string();
        u
    }
    /// You (with your pet) plus the fielded partners, if this fight allows a team. Index 0 is you.
    pub fn team(&self, cls: &str, stats: &Stats, spec: &Spec, pvp: bool, skills: Option<&[Skill]>) -> Vec<Unit> {
        let mut me = self.make(cls, stats, 0, pvp, skills);
        me.pet = self.pet();
        if me.pet.is_some() {
            me.s = self.add_to_player(&me.s);
            me.max = g(&me.s, "MaxHp"); { let nv = me.max; set_hp!(me, nv); }
            me.interval = 100000.0 / g(&me.s, "Speed").sqrt(); me.t = me.interval;
        }
        let slots = if pvp { 0 } else if let Spec::Pve { slots, .. } = spec { *slots } else { 0 };
        let mut units = vec![me];
        for n in self.cfg().get("party").arr().iter().take(slots) { units.push(self.ally(n.s(), pvp)); }
        for i in 1..units.len() {
            let sk = units[i].skills.clone();
            for s in &sk {
                if s.prebuff && !units.iter().any(|x| x.blessed) {
                    let amt = s.prebuff_amount.unwrap();
                    let bonus = units[i].max * amt.0 + amt.1;
                    for x in units.iter_mut() { let nv = x.shield + bonus; set_sh!(x, nv); x.blessed = true; }
                }
            }
        }
        units
    }

    // ---------------------------------------------------------------- scoring
    fn opponents(&self, spec: &Spec, pvp: bool) -> Vec<Unit> {
        match spec { Spec::Pvp { cls, stats, skills } if pvp => vec![self.make(cls, stats, 1, pvp, skills.as_deref())], _ => self.foes(spec, 1) }
    }
    /// (time to kill, time to die) in game time units, expected values
    pub fn ttk_ttd(&self, cls: &str, stats: &Stats, spec: &Spec, pvp: bool, skills: Option<&[Skill]>) -> (f64, f64) {
        let us = self.team(cls, stats, spec, pvp, skills);
        let them = self.opponents(spec, pvp);
        let total = py_sum(&them.iter().map(|u| u.max + u.shield).collect::<Vec<_>>());
        let nus = us.len();
        let mut all: Vec<Unit> = us.into_iter().chain(them).collect();
        run(&self.r, &mut all, pvp, None, 40.0, &[0, 1]);
        let dealt = py_sum(&all[..nus].iter().map(|u| u.dealt).collect::<Vec<_>>());
        let ttk = total / dealt.max(1.0) * (all[0].t - all[0].interval);
        let mut all: Vec<Unit> = self.team(cls, stats, spec, pvp, skills).into_iter().chain(self.opponents(spec, pvp)).collect();
        let ehp = all[0].max + all[0].shield;
        run(&self.r, &mut all, pvp, None, 40.0, &[0, 1]);
        let ehp = if self.count_healing.get() { ehp + all[0].healed.min(all[0].taken) } else { ehp };
        (ttk, ehp / all[0].taken.max(1.0) * (all[0].t - all[0].interval))
    }
    pub fn score(&self, cls: &str, stats: &Stats, scen: &[&Spec], pvp: bool, skills: Option<&[Skill]>) -> f64 {
        let w = self.m().get("survive_w").get(cls).f();
        let mut tot = 0.0;
        for spec in scen { let (k, d) = self.ttk_ttd(cls, stats, spec, pvp, skills); tot += -k.ln() + w * d.ln(); }
        tot / scen.len() as f64
    }
    pub fn winrate(&self, cls: &str, stats: &Stats, spec: &Spec, pvp: bool, n: usize, skills: Option<&[Skill]>) -> f64 {
        let mut wins = 0.0;
        for i in 0..n {
            let mut rng = PyRandom::seeded(1000 + i as u32);
            let us = self.team(cls, stats, spec, pvp, skills);
            let nus = us.len();
            let mut all: Vec<Unit> = us.into_iter().chain(self.opponents(spec, pvp)).collect();
            if pvp && rng.random() < 0.5 { all[0].t += 1e-6; }
            run(&self.r, &mut all, pvp, Some(&mut rng), 30.0, &[]);
            let alive: Vec<&Unit> = all[nus..].iter().filter(|u| u.hp > 0.0).collect();
            if all[..nus].iter().any(|u| u.hp > 0.0) && alive.is_empty() { wins += 1.0; }
            else if all[0].hp > 0.0 && pvp {
                let a = py_sum(&alive.iter().map(|u| u.hp).collect::<Vec<_>>()); let b = py_sum(&alive.iter().map(|u| u.max).collect::<Vec<_>>());
                if all[0].hp / all[0].max > a / b { wins += 1.0; }
            }
        }
        wins / n as f64
    }
    /// The named fights battle_sim scores PvE with (model.pve), in order
    pub fn pve_stages(&self) -> Vec<(String, Spec)> {
        self.m().get("pve").obj().iter().map(|(k, v)| (k.clone(), self.stage(v.arr()[0].f() as i64, None, true))).collect()
    }
}

#[cfg(test)]
mod equip_suit_tests {
    use super::*;
    #[test]
    fn applies_2pc_suit_bonuses() {
        let mut s: Stats = [("Attack".to_string(), 1000.0), ("Defence".to_string(), 500.0)].into_iter().collect();
        Game::apply_equip_suits(&mut s, &[(1, 2), (3, 2)]);
        assert!((s["Attack"] - 1440.0).abs() < 1e-6);
        assert!((s["Defence"] - 600.0).abs() < 1e-6);
        assert!((s["DmgAddPercent"] - 0.04).abs() < 1e-9);
    }
    #[test]
    fn applies_4pc_prebattle_suit_bonuses() {
        let mut s: Stats = [("Attack".to_string(), 1000.0), ("Speed".to_string(), 1000.0), ("MoveDist".to_string(), 4.0)].into_iter().collect();
        Game::apply_equip_suits(&mut s, &[(41, 4), (26, 2)]);
        assert!((s["Attack"] - 1250.0).abs() < 1e-6);
        assert!((s["Speed"] - 1562.5).abs() < 1e-6);
        assert!((s["DmgAddPercent"] - 0.15).abs() < 1e-9);
        assert!((s["DmgReducePercent"] - 0.15).abs() < 1e-9);
        assert!((s["MoveDist"] - 4.0).abs() < 1e-9);
        Game::apply_equip_suits(&mut s, &[(26, 4)]);
        assert!((s["MoveDist"] - 6.0).abs() < 1e-9);
    }
    #[test]
    fn pet_stats_table_has_all_21_pets_and_factors() {
        let table = crate::json::parse(include_str!("../../data/pet_stats.json"));
        assert_eq!(table.arr().len(), 21);
        let nyx = table.arr().iter().find(|r| r.get("name").s() == "Nyxarchon").unwrap();
        assert_eq!(nyx.get("atk_lv50").f(), 466.0);
        assert_eq!(nyx.get("main_slot_factor").f(), 1.0);
        assert_eq!(nyx.get("sub_slot_factor").f(), 0.5);
        assert_eq!(nyx.get("idle_factor").f(), 0.2);
    }
}
