// JSON-in / JSON-out front for the battle engine: one `handle(request) -> response` used by the WASM build (wasm_battle.rs)
// and by the native CLI (bin\battle_cli.rs). Same code, so the browser runs exactly what the parity checks ran.
// Ops: fight {cls, relics:[ids], stage|boss|opp, n} | tier {cls, pvp, pools, level} | relics {level, tasks} | player {player}
use crate::game::*;
use crate::json::{self, Json};
use crate::tier::*;
use crate::pets::*;

pub struct Api { data: Json, rules: Json, gm: Game }

fn num(x: f64) -> String { if x.is_finite() { format!("{:?}", x) } else { "null".into() } }
fn stats_json(s: &crate::battle::Stats) -> String { format!("{{{}}}", s.iter().map(|(k, v)| format!("{}:{}", esc(k), num(*v))).collect::<Vec<_>>().join(",")) }
fn esc(s: &str) -> String { format!("\"{}\"", s.replace('\\', "\\\\").replace('"', "\\\"").replace('\n', " ")) }

impl Api {
    /// pets_json: optional pets bundle (sim_port\data\pets.json) merged into the game data; party is emptied (the planner has no partners)
    pub fn new_with_pets(game_json: &str, rules_json: &str, pets_json: Option<&str>) -> Api {
        let mut data = json::parse(game_json);
        if let Some(p) = pets_json { crate::pets::merge_pets(&mut data, &json::parse(p)); }
        let mut player = data.get("player").clone();
        if let Json::Obj(v) = &mut player { for (k, x) in v.iter_mut() { if k == "companions" { if let Json::Obj(c) = x { for (k2, y) in c.iter_mut() { if k2 == "party" { *y = Json::Arr(vec![]); } } } } } }
        let rules = json::parse(rules_json);
        let gm = Game::new(data.clone(), &rules, Some(player));
        Api { data, rules, gm }
    }
    pub fn new(game_json: &str, rules_json: &str) -> Api {
        let data = json::parse(game_json); let rules = json::parse(rules_json);
        let gm = Game::new(data.clone(), &rules, None);
        Api { data, rules, gm }
    }
    pub fn handle(&mut self, req: &str) -> String {
        let r = json::parse(req);
        match r.get("op").s() {
            "player" => {      // another person's numbers (stat sheet, levels, companions): rebuilds the game
                self.gm = Game::new(self.data.clone(), &self.rules, Some(r.get("player").clone()));
                "{\"ok\":true}".into()
            }
            "relics" => {
                let rs = self.gm.relics(if r.get("level").is_null() { None } else { Some(r.get("level").i() as i64) }, None, r.get("tasks").b());
                let items: Vec<String> = rs.iter().map(|x| format!("{{\"id\":{},\"name\":{},\"q\":{},\"el\":{},\"pools\":{},\"stats\":{{{}}}}}", x.id, esc(&x.name), esc(&x.q), esc(&x.el), esc(&x.pools),
                    x.stats.iter().map(|(k, v)| format!("{}:{}", esc(k), num(*v))).collect::<Vec<_>>().join(","))).collect();
                format!("[{}]", items.join(","))
            }
            "character" => { let (s, e) = self.gm.character(r.get("cls").s()); format!("[{},{}]", stats_json(&s), stats_json(&e)) }
            "with_relics" => {
                let rel: Vec<Relic> = r.get("relics").arr().iter().map(|x| Relic { id: 0, name: String::new(), q: String::new(), el: String::new(), pools: String::new(),
                    stats: x.get("stats").obj().iter().map(|(k, v)| (k.clone(), v.f())).collect() }).collect();
                let refs: Vec<&Relic> = rel.iter().collect();
                stats_json(&self.gm.with_relics(&r.get("stats").fmap(), &r.get("eff").fmap(), &refs))
            }
            "ttkttd" => {      // {cls, stats, pvp, fight:{boss,level,team}|{opp:{cls,stats}}, skills:[ids]|null}
                let cls = r.get("cls").s(); let pvp = r.get("pvp").b(); let f = r.get("fight");
                let spec = if pvp { Spec::Pvp { cls: f.get("cls").s().to_string(), stats: f.get("stats").fmap(),
                    skills: if f.get("skills").is_null() { None } else { Some(self.gm.skills_by_ids(&f.get("skills").arr().iter().map(|x| x.f() as i64).collect::<Vec<_>>())) } } }
                    else { self.gm.stage(f.get("boss").f() as i64, if f.get("level").is_null() { None } else { Some(f.get("level").f()) }, f.get("team").b()) };
                let sk = if r.get("skills").is_null() { None } else { Some(self.gm.skills_by_ids(&r.get("skills").arr().iter().map(|x| x.f() as i64).collect::<Vec<_>>())) };
                let (k, d) = self.gm.ttk_ttd(cls, &r.get("stats").fmap(), &spec, pvp, sk.as_deref());
                format!("[{},{}]", num(k), num(d))
            }
            "petrun" => self.petrun(&r),
            "fight" => self.fight(&r),
            "tier" => self.tier(&r),
            "pets_tierlist" => self.pets_tierlist(&r),
            op => format!("{{\"error\":{}}}", esc(&format!("unknown op {}", op))),
        }
    }
    /// pet_model.run(): {cls, stats, fights:[{boss,level,team}|{stage:name}], pet:<PetCfg>|null | pets:[<PetCfg>|null,..]}
    /// -> [[ttk,ttd] per fight] for "pet", or a list of those for "pets". Planner patches are on during the call.
    fn petrun(&mut self, r: &Json) -> String {
        use crate::pets::PetCfg;
        let cls = r.get("cls").s().to_string(); let stats = r.get("stats").fmap();
        let stages = self.gm.pve_stages();
        let specs: Vec<Spec> = r.get("fights").arr().iter().map(|f| if f.has("stage") {
                let n = f.get("stage").s(); let i = stages.iter().position(|s| s.0 == n).unwrap_or_else(|| panic!("stage {}", n));
                self.gm.stage(self.gm.d.get("model").get("pve").get(n).arr()[0].f() as i64, None, true)
            } else { self.gm.stage(f.get("boss").f() as i64, if f.get("level").is_null() { None } else { Some(f.get("level").f()) }, f.get("team").b()) }).collect();
        let refs: Vec<&Spec> = specs.iter().collect();
        self.gm.planner_patches(true);
        let loadout: Option<Vec<i64>> = if r.has("loadout") && !r.get("loadout").is_null() { Some(r.get("loadout").arr().iter().map(|x| x.f() as i64).collect()) } else { None };
        let one = |gm: &Game, p: &Json| -> String {
            let cfg = if p.is_null() { None } else { Some(PetCfg::from_json(p)) };
            format!("[{}]", gm.pet_run_with(&cls, &stats, cfg.as_ref(), &refs, loadout.as_deref()).iter().map(|(k, d)| format!("[{},{}]", num(*k), num(*d))).collect::<Vec<_>>().join(","))
        };
        let out = if r.has("pets") { format!("[{}]", r.get("pets").arr().iter().map(|p| one(&self.gm, p)).collect::<Vec<_>>().join(",")) } else { one(&self.gm, r.get("pet")) };
        self.gm.planner_patches(false);
        out
    }
    fn pool(&self, r: &Json, level: Option<i64>) -> Vec<Relic> {
        let pools: Vec<String> = r.get("pools").arr().iter().map(|p| p.s().to_string()).collect();
        self.gm.relics(level, None, r.get("tasks").b()).into_iter()
            .filter(|x| pools.is_empty() || x.pools.replace(';', " ").replace(',', " ").split_whitespace().any(|t| pools.iter().any(|p| p == t))).collect()
    }
    fn worn(&self, cls: &str, ids: &[i64], all: &[Relic]) -> crate::battle::Stats {
        let (s, eff) = self.gm.character(cls);
        let rs: Vec<&Relic> = ids.iter().filter_map(|i| all.iter().find(|x| x.id == *i)).collect();
        self.gm.with_relics(&s, &eff, &rs)
    }
    fn fight(&self, r: &Json) -> String {
        let cls = r.get("cls").s();
        let ids: Vec<i64> = r.get("relics").arr().iter().map(|x| x.f() as i64).collect();
        let all = self.gm.relics(None, None, false);
        let stats = self.worn(cls, &ids, &all);
        let pvp = !r.get("opp").is_null();
        let stages = self.gm.pve_stages();
        let owned;
        let spec: &Spec = if pvp { owned = Spec::Pvp { cls: r.get("opp").s().to_string(), stats: self.gm.character(r.get("opp").s()).0, skills: None }; &owned }
            else if !r.get("stage").is_null() {
                match stages.iter().find(|s| s.0 == r.get("stage").s()) { Some(s) => &s.1, None => return format!("{{\"error\":{}}}", esc("unknown stage")) }
            } else { owned = self.gm.stage(r.get("boss").f() as i64, Some(if r.get("level").is_null() { 44.0 } else { r.get("level").f() }), false); &owned };
        let n = if r.get("n").is_null() { 200 } else { r.get("n").i() as usize };
        let (k, d) = self.gm.ttk_ttd(cls, &stats, spec, pvp, None);
        format!("{{\"ttk\":{},\"ttd\":{},\"win\":{}}}", num(k), num(d), num(self.gm.winrate(cls, &stats, spec, pvp, n, None)))
    }
    fn tier(&self, r: &Json) -> String {
        let cls = r.get("cls").s(); let pvp = r.get("pvp").b();
        let relics = self.pool(r, if r.get("level").is_null() { None } else { Some(r.get("level").i() as i64) });
        let stages = self.gm.pve_stages(); let pv = pvp_scenarios(&self.gm);
        let scen: Vec<&Spec> = if pvp { pv.iter().collect() } else { stages.iter().map(|s| &s.1).collect() };
        let b = best_loadouts(&self.gm, cls, &relics, &scen, pvp);
        let els: Vec<String> = ELEMENTS.iter().enumerate().map(|(ei, e)| format!("{}:{{\"pick4\":[{}],\"singles\":[{}]}}", esc(e),
            b.pick4[ei].iter().map(|&i| relics[i].id.to_string()).collect::<Vec<_>>().join(","),
            b.singles[ei].iter().map(|(g, i)| format!("[{},{}]", relics[*i].id, num(*g))).collect::<Vec<_>>().join(","))).collect();
        format!("{{{}}}", els.join(","))
    }
    fn pets_tierlist(&self, r: &Json) -> String {
        let pets = self.gm.pets();
        let mut tierlist = Vec::new();
        for pet in pets {
            let cfg = PetCfg::new(&pet.name);
            let stats = self.gm.plan_stats(&self.gm.character(r.get("cls").s()).0, &cfg);
            let ttk = self.gm.pet_run(&r.get("cls").s(), &stats, Some(&cfg), &vec![&self.gm.stage(r.get("boss").f() as i64, Some(r.get("level").f()), false)]).first().unwrap().0;
            tierlist.push((pet.name.clone(), ttk));
        }
        tierlist.sort_by(|a, b| a.1.partial_cmp(&b.1).unwrap());
        let result: Vec<String> = tierlist.iter().map(|(name, ttk)| format!("{{\"name\":{},\"ttk\":{}}}", esc(name), num(*ttk))).collect();
        format!("[{}]", result.join(","))
    }
}