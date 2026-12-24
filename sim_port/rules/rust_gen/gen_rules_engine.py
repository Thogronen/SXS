r"""Generates sim_port\rust\src\rules_engine.rs from sim_port\rust\src\lib.rs (hand-written engine, untouched) by replacing the
skill / charm special cases with the rules interpreter (port of rules\engine_rules.mjs). Run once; the output is committed code."""
import re, sys, os
SRC = r"C:\Github\SXS\sim_port\rust\src\lib.rs"; DST = r"C:\Github\SXS\sim_port\rust\src\rules_engine.rs"
t = open(SRC, encoding="utf-8").read()
def rep(old, new, cnt=1):
    global t
    assert t.count(old) == cnt, (t.count(old), old[:80])
    t = t.replace(old, new)

# header
i = t.index("pub const PAD")
t = ("// Rule-driven fight engine in Rust: port of sim_port/rules/engine_rules.mjs (itself the hand-written engine with every skill / charm\n"
     "// special case replaced by an interpreter over rows of rules*.json). GENERATED from lib.rs by rules/rust_gen/gen_rules_engine.py, then kept as source.\n"
     "// The hand-written engine in lib.rs is untouched. Parity: rules/test_rust_parity.mjs (bit-identical to the JS rules engine).\n"
     "use crate::json::{self, Json};\nuse std::collections::HashMap;\nuse std::sync::Arc as Rc;\n\n") + t[i:]

# model structs
rep("pub struct SkillDef { pub id: i32, pub name: String, el: usize, cd: i32, nhits: i32, each: bool, freeze: f64, falloff: f64, burst: bool, fr: f64, fx: f64, shape: usize, geo: usize }",
"""#[derive(Clone, Copy, PartialEq)]
pub enum Mode { Once, Each, Single, Waves, SelfBuff, Summon }
#[derive(Clone)]
pub enum Post { Chain { jumps: i32, range: i32 }, Pull { radius: i32, skip_resil: bool }, Buff }
pub struct SkillDef { pub id: i32, pub name: String, el: usize, cd: i32, mode: Mode, hits_n: i32, control: f64, falloff: f64, burst_mult: f64, post: Vec<Post>, fr: f64, fx: f64, shape: usize, geo: usize }
#[derive(Clone)]
pub enum TOp { ExtraHit { fr: f64, fx: f64, el: usize }, Delay { frac: f64, base: f64, skip_resil: bool }, Knockback { chance_factor: f64, skip_resil: bool }, Burn { fr: f64, fx: f64, el: usize, turns: i32 } }
#[derive(Clone)]
pub struct Trig { uid: usize, order: i32, chance: f64, filter_el: Option<usize>, counter: i32, ops: Vec<(bool, TOp)> }   // (phase == hit, op)
#[derive(Clone)]
pub struct HitMod { per: f64, max: f64, burn: bool, control: bool }
pub struct StatMod { prop: String, per: f64, max: f64 }
pub struct CharmRow { stat: Option<HashMap<String, f64>>, stat_mods: Vec<StatMod>, hit_trig: Vec<Trig>, cast_trig: Vec<Trig>, hit_mods: Vec<HitMod> }""")
rep("pub skills: HashMap<i32, SkillDef>, pub stages: Vec<Stage>, pub stage_ix: HashMap<String, usize>, procs: HashMap<i32, (f64, f64)>,",
    "pub skills: HashMap<i32, SkillDef>, pub stages: Vec<Stage>, pub stage_ix: HashMap<String, usize>, charms: HashMap<i32, CharmRow>, n_trig: usize,")
rep("    status_per: f64, fixed_limit: f64,\n}", "    fixed_limit: f64,\n}")

# build: signature + skills + charms
rep("    pub fn build(text: &str) -> Model {\n        let data = json::parse(text);", "    pub fn build(text: &str, rules_text: &str) -> Model {\n        let data = json::parse(text); let rules = json::parse(rules_text);")
i = t.index("        let ranks = data.get(\"ranks\");"); j = t.index("        for (n, v) in data.get(\"search\").get(\"ids\").obj()")
new_skills = '''        let curves = rules.get("curves");
        let rc = |cid: &str, rank: i32, prop: &str| -> f64 { let c = curves.get(cid).get(&rank.to_string()); (if c.has(prop) { c.get(prop).f() } else { 10000.0 }) / 10000.0 };
        let fixed_base = curves.get("1801").get("38").get("SkillFixedAttack1").f();
        let mut skills = HashMap::new(); let mut ids = HashMap::new(); let mut names = HashMap::new();
        for (id, r) in rules.get("skills").obj() {
            let id: i32 = id.parse().unwrap();
            let rank = r.get("rank").get("v").i(); let cv = r.get("rank_curve").get("v").i().to_string(); let f = r.get("factor").get("v").f();
            let fr = f * rc(&cv, rank, "SkillAttack1"); let fx = fixed_base * rc(&cv, rank, "SkillFixedAttack1") * f;
            let control = r.get("on_strike").arr().iter().find(|o| o.get("op").s() == "control").map_or(0.0, |o| o.get("base").get("v").f());
            let mode = match r.get("mode").get("v").s() { "once" => Mode::Once, "each" => Mode::Each, "single" => Mode::Single, "waves" => Mode::Waves, "self" => Mode::SelfBuff, "summon" => Mode::Summon, x => panic!("unknown mode {}", x) };
            let mut post = vec![]; let mut burst_mult = 0.0;
            for o in r.get("post").arr() { match o.get("op").s() {
                "chain" => post.push(Post::Chain { jumps: o.get("jumps").i(), range: o.get("range").i() }),
                "pull" => post.push(Post::Pull { radius: o.get("radius").i(), skip_resil: o.get("skip_resilient").b() }),
                "buff_next_cast" => { burst_mult = o.get("mult").f(); post.push(Post::Buff) }
                x => panic!("unknown post op {}", x) } }
            let shv = r.get("shape").get("v");
            let (sh, geo) = if shv.is_null() { (0, 0) } else { let sh = shapes.len(); shapes.push(mk_shape(shv)); (sh, add_geo(&shapes, &mut geos, sh, id, player_centre)) };
            skills.insert(id, SkillDef { id, name: r.get("name").s().to_string(), el: el_index(r.get("el").get("v").s()), cd: r.get("cd").get("v").i(), mode, hits_n: r.get("hits_db").get("v").i(),
                control, falloff: r.get("falloff").get("v").f(), burst_mult, post, fr, fx, shape: sh, geo });
        }
'''
t = t[:i] + new_skills + t[j:]
i = t.index("        let mut procs = HashMap::new();"); j = t.index("        let mut stages = Vec::new();")
new_charms = '''        let mut charms: HashMap<i32, CharmRow> = HashMap::new(); let mut n_trig = 0usize;
        for (id, c) in rules.get("charms").obj() {
            let rank = c.get("rank").get("v").i(); let order = c.get("order").get("v").i();
            let stat = if c.has("stat") { let s = c.get("stat").get("v").get(&rank.to_string()); if s.is_null() { None } else { Some(s.fmap()) } } else { None };
            let mut stat_mods = vec![];
            for sm in c.get("stat_mods").arr() {
                let prop = sm.get("prop").s().to_string(); let lvl = curves.get("1801").get("38"); let lv = if lvl.has(&prop) { lvl.get(&prop).f() } else { 225.0 };
                stat_mods.push(StatMod { per: sm.get("per").get("v").f() * rc(&sm.get("rank_curve").i().to_string(), rank, &prop) * lv, max: sm.get("max").get("v").f(), prop });
            }
            let (mut hit_trig, mut cast_trig) = (vec![], vec![]);
            for t in c.get("triggers").arr() {
                let filter_el = if t.has("filter_el") { Some(el_index(t.get("filter_el").get("v").s())) } else { None };
                let counter = if t.has("counter") { t.get("counter").get("v").i() } else { 0 };
                let mut ops = vec![];
                for o in t.get("do").arr() {
                    let hitp = o.get("phase").s() == "hit";
                    match o.get("op").s() {
                        "extra_hit" | "burn" => {
                            let f = o.get("factor").get("v").f(); let scaled = !(o.has("scaled") && !o.get("scaled").b()); let cv = o.get("rank_curve").i().to_string();
                            let (fr, fx) = if scaled { (f * rc(&cv, rank, "SkillAttack1"), fixed_base * rc(&cv, rank, "SkillFixedAttack1") * f) } else { (f, 0.0) };
                            let el = el_index(o.get("el").get("v").s());
                            if o.get("op").s() == "burn" { ops.push((hitp, TOp::Burn { fr, fx, el, turns: if o.has("turns") { o.get("turns").get("v").i() } else { 0 } })); }
                            else { ops.push((hitp, TOp::ExtraHit { fr, fx, el })); }
                        }
                        "delay" => ops.push((hitp, TOp::Delay { frac: o.get("frac").get("v").f(), base: o.get("base").get("v").f(), skip_resil: o.get("skip_resilient").b() })),
                        "knockback" => ops.push((hitp, TOp::Knockback { chance_factor: o.get("chance_factor").get("v").f(), skip_resil: o.get("skip_resilient").b() })),
                        x => panic!("unknown trigger op {}", x),
                    }
                }
                let tr = Trig { uid: n_trig, order, chance: t.get("chance").get("v").f(), filter_el, counter, ops }; n_trig += 1;
                if t.get("on").s() == "tech_hit" { hit_trig.push(tr) } else { cast_trig.push(tr) }
            }
            let mut hit_mods = vec![];
            for m in c.get("modifiers").arr() {
                assert!(m.get("op").s() == "mult_per_status", "unknown modifier");
                let sts: Vec<&str> = m.get("statuses").arr().iter().map(|s| s.s()).collect();
                hit_mods.push(HitMod { per: m.get("per").get("v").f() * rc(&m.get("rank_curve").i().to_string(), rank, "StatusDmgAddPer"), max: m.get("max").get("v").f(), burn: sts.contains(&"burn"), control: sts.contains(&"control") });
            }
            charms.insert(id.parse().unwrap(), CharmRow { stat, stat_mods, hit_trig, cast_trig, hit_mods });
            let _ = order;
        }
'''
t = t[:i] + new_charms + t[j:]
rep("Model { ground, prio, shapes, geos, skills, stages, stage_ix, procs, player_body,", "Model { ground, prio, shapes, geos, skills, stages, stage_ix, charms, n_trig, player_body,")
rep("ids, names, status_per: data.get(\"formula\").get(\"status_per\").f(), fixed_limit:", "ids, names, fixed_limit:")

# ctx
rep("pub struct Ctx { interval: f64, has502: bool, has512: bool, has569: bool, has576: bool, has578: bool, tabs: Vec<Vec<KindTab>> }",
    "pub struct Ctx { interval: f64, hit_trig: Vec<Trig>, cast_trig: Vec<Trig>, hit_mods: Vec<HitMod>, knock: Vec<usize>, tabs: Vec<Vec<KindTab>> }")
i = t.index("    let hid = p.get(\"harmony_id\").i();\n    for &c in charms {"); j = t.index("    let f = m.data.get(\"formula\");")
t = t[:i] + '''    for &c in charms {
        let row = match m.charms.get(&c) { Some(r) => r, None => continue };
        if let Some(st) = &row.stat { for (k, v) in st { *a.entry(k.clone()).or_insert(0.0) += *v; } }
        for sm in &row.stat_mods {
            let mut els: Vec<usize> = order.iter().map(|o| m.skills[o].el).filter(|e| *e != EL_NONE).collect(); els.sort(); els.dedup();
            *a.entry(sm.prop.clone()).or_insert(0.0) += sm.per * (els.len() as f64).min(sm.max);
        }
    }
''' + t[j:]
i = t.index("    let has = |id: i32| charms.contains(&id);"); j = t.index("}\n\n// ---------------------------------------------------------------- scratch")
t = t[:i] + '''    let rows: Vec<&CharmRow> = charms.iter().filter_map(|c| m.charms.get(c)).collect();
    let mut hit_trig: Vec<Trig> = rows.iter().flat_map(|r| r.hit_trig.iter().cloned()).collect(); hit_trig.sort_by_key(|t| t.order);
    let mut cast_trig: Vec<Trig> = rows.iter().flat_map(|r| r.cast_trig.iter().cloned()).collect(); cast_trig.sort_by_key(|t| t.order);
    let hit_mods: Vec<HitMod> = rows.iter().flat_map(|r| r.hit_mods.iter().cloned()).collect();
    let knock: Vec<usize> = (0..hit_trig.len()).filter(|&i| hit_trig[i].ops.iter().any(|o| matches!(o.1, TOp::Knockback { .. }))).collect();
    Ctx { interval: 100000.0 / a["Speed"].max(1.0).sqrt(), hit_trig, cast_trig, hit_mods, knock, tabs }
''' + t[j:]
# get_ctx
rep('    let hid = m.data.get("player").get("harmony_id").i();\n', '    let harmony = charms.iter().any(|c| m.charms.get(c).map_or(false, |r| !r.stat_mods.is_empty()));\n')
rep("if charms.contains(&hid) { let mut els", "if harmony { let mut els")

# fight
rep("pub struct Fight<'a> { m: &'a Model, ctx: Rc<Ctx>, stage: usize, units: Vec<Unit>, burst: f64, windhits: i32, dealt: f64 }",
    "pub struct Fight<'a> { m: &'a Model, ctx: Rc<Ctx>, stage: usize, units: Vec<Unit>, burst: f64, counters: Vec<i32>, pub unsupported: i32, dealt: f64 }")
rep("Fight { m, ctx, stage, units, burst: 0.0, windhits: 0, dealt: 0.0 }", "Fight { m, ctx, stage, units, burst: 0.0, counters: vec![0; m.n_trig], unsupported: 0, dealt: 0.0 }")
i = t.index("    fn hit(&mut self"); j = t.index("    fn control(&mut self")
t = t[:i] + '''    fn hit(&mut self, di: usize, fr: f64, fx: f64, el: usize, tech: bool, mut mult: f64) {
        let ctx = self.ctx.clone();
        let d = &self.units[di];
        if tech { for hm in &ctx.hit_mods {
            let mut n = 0.0;
            if hm.burn && d.burn.as_ref().map_or(false, |b| b.turns > 0) { n += 1.0; }
            if hm.control && d.ctrl_p > 0.0 { n += 1.0; }
            mult *= 1.0 + hm.per * hm.max.min(n);
        } }
        let tab = &ctx.tabs[self.stage][d.kind];
        let n0 = (tab.atk * fr + fx) * tab.den;
        let dmg = (n0 + (-self.m.fixed_limit * n0).max(tab.flat * fr)) * tab.mel[el] * mult;
        self.units[di].hp -= dmg; self.dealt += dmg;
        if !tech { return; }
        for t in &ctx.hit_trig {
            if let Some(fe) = t.filter_el { if el != fe { continue; } }
            if t.counter > 0 { self.counters[t.uid] += 1; if self.counters[t.uid] < t.counter { continue; } self.counters[t.uid] -= t.counter; }
            for (hitp, op) in &t.ops {
                if !*hitp { continue; }
                match op {
                    TOp::ExtraHit { fr, fx, el } => self.hit(di, *fr, *fx, *el, false, t.chance),
                    TOp::Delay { frac, base, skip_resil } => if !(*skip_resil && self.units[di].resil) { let iv = self.units[di].interval; self.units[di].t += *frac * iv * tab.ec(*base) * t.chance; },
                    _ => {}
                }
            }
        }
    }

''' + t[j:]
# cast
rep("        let boost = 1.0 + self.burst; self.burst = 0.0;\n        let fall = if sh.waves > 0 { 0.35 } else { sd.falloff };", "        let boost = 1.0 + self.burst; self.burst = 0.0;\n        let fall = sd.falloff;")
rep("        let has512 = self.ctx.has512;\n", "        let ctx = self.ctx.clone();\n")
rep("            if sd.freeze > 0.0 && n == 0 { self.control(o, sd.freeze); }", "            if sd.control > 0.0 && n == 0 { self.control(o, sd.control); }")
i = t.index("            if has512 && !self.units[o].resil"); j = t.index("        }}; }\n        if sh.waves > 0 {")
t = t[:i] + '''            for &ti in &ctx.knock { let tr = &ctx.hit_trig[ti]; for (_, op) in &tr.ops { if let TOp::Knockback { chance_factor, skip_resil } = op {
                if !(*skip_resil && self.units[o].resil) && rng.random() < tr.chance * *chance_factor {
                    let v = (self.units[o].x - self.units[0].x, self.units[o].y - self.units[0].y);
                    let sdir = facing_idx(v.0 as f64, v.1 as f64, self.units[0].face);
                    let (nx, ny) = (self.units[o].x + FACES[sdir].0, self.units[o].y + FACES[sdir].1);
                    if self.free_at(m, o, nx, ny) { self.units[o].x = nx; self.units[o].y = ny; }
                }
            } } }
''' + t[j:]
rep("        if sh.waves > 0 {\n            for _ in 0..sh.waves {", "        if sd.mode == Mode::Waves {\n            for _ in 0..sh.waves {")
rep("        } else if s.id == 10001 {\n", "        } else if sd.mode == Mode::Single {\n")
rep("for _ in 0..sd.nhits { if !h.is_empty()", "for _ in 0..sd.hits_n { if !h.is_empty()")
rep("            let n = if sd.each { sd.nhits } else { 1 };", "            let n = if sd.mode == Mode::Each { sd.hits_n } else { 1 };")
i = t.index("            if s.id == 10030 && !struck.is_empty() {"); j = t.index("        if sd.el == EL_FIRE && self.ctx.has576")
t = t[:i] + '''            for op in &sd.post {
                match op {
                    Post::Chain { jumps, range } => if !struck.is_empty() {
                        let mut last = struck[0]; let mut used = vec![last];
                        for _ in 0..*jumps {
                            let nl: Vec<usize> = foes.iter().copied().filter(|&o| !used.contains(&o) && self.gap(o, last) <= *range).collect();
                            if nl.is_empty() { break; }
                            last = nl[rng.int(nl.len())]; used.push(last); strike!(last);
                        }
                    },
                    Post::Pull { radius, skip_resil } => {
                        let r = *radius;
                        let dd = |p: (i32, i32), q: (i32, i32)| (p.0 - q.0).abs() + (p.1 - q.1).abs();
                        let tgt = (tx, ty);
                        let mut uniq: Vec<usize> = vec![]; for &o in &struck { if !uniq.contains(&o) { uniq.push(o); } }
                        uniq.sort_by_key(|&o| dd((self.units[o].x, self.units[o].y), tgt));
                        for o in uniq {
                            if *skip_resil && self.units[o].resil { continue; }
                            let mut spots = vec![]; for x in -r..=r { for y in -r..=r { spots.push((tx + x, ty + y)); } }
                            spots.sort_by_key(|&p| dd(p, tgt));
                            for p in spots {
                                if dd(p, tgt) >= dd((self.units[o].x, self.units[o].y), tgt) { break; }
                                if self.free_at(m, o, p.0, p.1) { self.units[o].x = p.0; self.units[o].y = p.1; break; }
                            }
                        }
                    }
                    Post::Buff => {}
                }
            }
        }
''' + t[j:]
i = t.index("        if sd.el == EL_FIRE && self.ctx.has576"); j = t.index("    }\n}\n\n/// One fight")
t = t[:i] + '''        for tr in &ctx.cast_trig {
            if let Some(fe) = tr.filter_el { if sd.el != fe { continue; } }
            if struck.is_empty() { continue; }
            for (_, op) in &tr.ops { if let TOp::Burn { fr, fx, el, turns } = op {
                let pr = tr.chance;
                let mut uniq: Vec<usize> = vec![]; for &o in &struck { if !uniq.contains(&o) { uniq.push(o); } }
                for o in uniq {
                    self.hit(o, *fr, *fx, *el, false, pr);
                    let old = self.units[o].burn.as_ref().map_or(0.0, |b| if b.turns > 0 { b.pr } else { 0.0 });
                    self.units[o].burn = Some(Burn { turns: *turns, fr: *fr, fx: *fx, pr: 1.0 - (1.0 - old) * (1.0 - pr) });
                }
            } }
        }
''' + t[j:]
# run_fight
rep("            if m.skills[&s.def.unwrap()].burst { f.burst = 0.5; f.units[0].skills[k].last = round; continue; }",
    "            let sd0 = &m.skills[&s.def.unwrap()];\n            if sd0.mode == Mode::SelfBuff { f.burst = sd0.burst_mult; f.units[0].skills[k].last = round; continue; }\n            if sd0.mode == Mode::Summon { f.unsupported += 1; f.units[0].skills[k].last = round; continue; }")
open(DST, "w", encoding="utf-8").write(t)
print("written", DST, len(t.splitlines()), "lines")
