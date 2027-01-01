// Pet (Fantomon) planner on the Rust battle engine: scripts\pet_model.py `run()` with its module state (SHARE, SKL, GS, SUBS, APT,
// stats-only trick) as an explicit PetCfg, plus the planner's two patches (Sage ally heal, healing counted in time to die).
// Data: sim_port\data\pets.json (python sim_port\export_pets.py), merged into game.json by merge_pets().
// Parity: src\bin\pets_parity.rs vs Python recordings of pet_model.run.
use crate::battle::*;
use crate::game::*;
use crate::json::Json;

fn upsert(o: &mut Json, k: &str, v: Json) {
    if let Json::Obj(items) = o { if let Some(x) = items.iter_mut().find(|x| x.0 == k) { x.1 = v; } else { items.push((k.to_string(), v)); } }
}
/// Adds the pets bundle (pets, entities, skills, item_quality, pet_level_prop, curves) to the game data.
pub fn merge_pets(data: &mut Json, pets: &Json) {
    for key in ["entities", "skills", "item_quality", "pet_level_prop", "curves"] {
        let mut cur = data.get(key).clone();
        for (k, v) in pets.get(key).obj() { upsert(&mut cur, k, v.clone()); }
        upsert(data, key, cur);
    }
    let mut model = data.get("model").clone();
    upsert(&mut model, "pets", pets.get("pets").clone());
    upsert(&mut model, "buff_group_curve", pets.get("buff_group_curve").clone());
    upsert(data, "model", model);
}

/// One what-if of pet_model.run(): the pet, its level and rank, and the planner's globals at that moment.
pub struct PetName { pub name: String }
#[derive(Clone, Default)]
pub struct PetCfg {
    pub name: String,                 // "" = no pet (the baseline run)
    pub level: i64, pub rank: Option<i64>,
    pub skill_level: i64,             // SKL[0]: assist skill level
    pub on_override: Option<String>,  // run_sub / stats_only set the pet's `on` to "none"
    pub share: f64,                   // SHARE[0]
    pub gs: f64,                      // GS[0]: region stat scale
    pub flat: i64, pub buff: i64,     // region skill curves (comp.FLAT[0], pet_model.BUFF[0]); 0 = 1801 / the model's Elite I group 11 curve
    pub subs: Vec<(String, i64)>,     // SUBS: pets in sub slots (stats only, half share)
    pub apt: Option<(Vec<(String, f64)>, Vec<(String, f64)>)>,   // APT: (flat props, percent props) of the aptitude tree
}
impl PetCfg {
    pub fn new(name: &str) -> PetCfg { PetCfg { name: name.into(), level: 50, skill_level: 38, share: 1.0, gs: 1.0, ..Default::default() } }
    pub fn from_json(j: &Json) -> PetCfg {
        let kv = |x: &Json| -> Vec<(String, f64)> { x.obj().iter().map(|(k, v)| (k.clone(), v.f())).collect() };
        PetCfg { name: j.get("name").s().into(), level: j.get("level").f() as i64, rank: if j.get("rank").is_null() { None } else { Some(j.get("rank").f() as i64) },
            skill_level: j.get("skl").f() as i64, on_override: if j.get("mode").s() == "sub" || j.get("mode").s() == "stats" { Some("none".into()) } else { None },
            share: if j.get("mode").s() == "sub" { 0.5 } else { j.get("share").f() }, gs: j.get("gs").f(), flat: j.get("flat").f() as i64, buff: j.get("buff").f() as i64,
            subs: j.get("subs").arr().iter().map(|s| (s.arr()[0].s().to_string(), s.arr()[1].f() as i64)).collect(),
            apt: if j.get("apt").is_null() { None } else { Some((kv(&j.get("apt").arr()[0]), kv(&j.get("apt").arr()[1]))) } }
    }
}

impl Game {
    /// pet_model._stats: the pet's stats added to yours (share, region scale, aptitude tree, buff pets, sub slots)
    /// Pets in the model (names), for api.rs pets_tierlist.
    pub fn pets(&self) -> Vec<PetName> { self.m().get("pets").obj().iter().map(|(k, _)| PetName { name: k.clone() }).collect() }
    pub(crate) fn plan_stats(&self, stats: &Stats, c: &PetCfg) -> Stats {
        let mut s = stats.clone();
        if c.name.is_empty() { return s; }
        let g = |m: &Stats, k: &str| *m.get(k).unwrap_or(&0.0);
        let mut base = self.pet_stats(&c.name, c.level);
        if let Some((flat, pct)) = &c.apt {
            for (k, v) in flat { *base.entry(k.clone()).or_insert(0.0) += v; }
            let raw = base.clone();   // HN001: the percentage is on level stat + aptitude points
            for (k, v) in pct { let add = g(&raw, k) * v; *base.entry(k.clone()).or_insert(0.0) += add; }
        }
        let mut out: Stats = base.iter().map(|(k, v)| (k.clone(), v * c.share * c.gs)).collect();
        let on = c.on_override.clone().unwrap_or_else(|| self.m().get("pets").get(&c.name).get("on").s().to_string());
        if on == "buff" {
            let b = self.m().get("pets").get(&c.name);
            if !b.get("entity").is_null() && !b.has("guardian") {      // Aegiswing: Power Unsealed arrives when Guardian Angel ends (fx)
                let rank = c.rank.unwrap_or_else(|| self.skill_rank(b.get("skill").f() as i64, &Json::Null));
                for (k, v) in self.ent_stats(b.get("entity").f() as i64, rank, c.skill_level, c.gs) { *out.entry(k).or_insert(0.0) += v; }
            }
        }
        for (sn, sl) in &c.subs {
            for (k, v) in self.pet_stats(sn, *sl) { *out.entry(k).or_insert(0.0) += v * 0.5 * c.gs; }
        }
        for (k, v) in &out { *s.entry(k.clone()).or_insert(0.0) += v; }
        s
    }
    /// pet_model.ent_stats: one status entity at the pet's skill rank and level as battle stats. A key ending in Value or starting with Fixed = level curve
    /// (group 11) x rank curve x factor (Fixed* unscaled, PT047b); any other key = factor x rank curve.
    pub fn ent_stats(&self, eid: i64, rank: i64, level: i64, gs: f64) -> Vec<(String, f64)> {
        let e = self.entity(eid).unwrap_or_else(|| panic!("status entity {} missing from pets.json (run sim_port\\export_pets.py)", eid));
        let (rp, fac) = (e.arr()[0].f() as i64, &e.arr()[1]);
        let gl = self.plan.borrow().as_ref().map(|c| c.buff).filter(|&x| x > 0).unwrap_or(self.m().get("buff_group_curve").f() as i64);
        let r = self.curve_raw(rp, rank); let l = self.curve_raw(gl, level);
        let mut out = vec![];
        for (k, v) in fac.obj() {
            let rk = r.get(k.as_str()).copied().unwrap_or(10000.0);
            let val = if k.ends_with("Value") || k.starts_with("Fixed") {
                let x = l.get(k.as_str()).copied().unwrap_or(0.0) * rk / 10000.0 * v.f() / 10000.0;
                let _ = gs; x          // PT047b: Fixed* values unscaled
            } else { v.f() / 10000.0 * rk / 10000.0 };
            out.push((k.clone(), val));
        }
        out
    }
    /// pet_model.run(): time to kill / die against each spec, the pet in the main slot (None = baseline without a pet)
    pub fn pet_run(&self, cls: &str, stats: &Stats, cfg: Option<&PetCfg>, specs: &[&Spec]) -> Vec<(f64, f64)> { self.pet_run_with(cls, stats, cfg, specs, None) }
    /// `loadout` = skill ids replacing the class line for this run (PT049: Prismora / Mandragora support loadouts)
    pub fn pet_run_with(&self, cls: &str, stats: &Stats, cfg: Option<&PetCfg>, specs: &[&Spec], loadout: Option<&[i64]>) -> Vec<(f64, f64)> {
        *self.plan.borrow_mut() = Some(cfg.cloned().unwrap_or_default());
        let line = match loadout { Some(ids) => Some(self.skills_by_ids(ids)), None => self.line_loadout(cls) };
        let out = specs.iter().map(|sp| {
            let pvp = matches!(sp, Spec::Pvp { .. });
            self.ttk_ttd(cls, stats, sp, pvp, line.as_deref())
        }).collect();
        *self.plan.borrow_mut() = None;
        out
    }
    /// The planner's patches on (pet_model.py `_fix_sage_ally_heal`, `_count_healing`)
    pub fn planner_patches(&mut self, on: bool) { self.r.sage_pet_trigger = on; self.count_healing.set(on); }
}
