// SXS fast build simulation in Rust: line-for-line port of sim_port/js/engine.mjs (itself a port of sim_fast).
// No external crates. Model data comes from sim_port/export_data.py (sxs_sim.json).
pub mod pool;
pub mod meter;
pub mod json;
pub mod battle;
pub mod game;
pub mod gear;
pub mod region;
pub mod pets;
pub mod tsearch;
pub mod api;
pub mod tier;
pub mod search;
pub mod rules_engine;
pub mod rules_search;
pub mod badges;
pub mod planner;
#[cfg(target_arch = "wasm32")]
pub mod wasm;
#[cfg(target_arch = "wasm32")]
pub mod wasm_battle;
pub mod royale;

use json::Json;
use std::collections::HashMap;
use std::sync::Arc as Rc;

#[cfg(not(target_arch = "wasm32"))]
pub fn now_ms() -> f64 { use std::sync::OnceLock; static T0: OnceLock<std::time::Instant> = OnceLock::new(); T0.get_or_init(std::time::Instant::now).elapsed().as_secs_f64() * 1000.0 }
#[cfg(target_arch = "wasm32")]
pub fn now_ms() -> f64 { 0.0 }   // no clock in plain wasm32: the host times calls

pub const PAD: i32 = 24;
const GH: usize = 112;          // maps reach square 58; plus the padding on both sides
const GN: usize = 112 * 112;
const FACES: [(i32, i32); 4] = [(0, 1), (0, -1), (-1, 0), (1, 0)];
pub const EL_FIRE: usize = 2; pub const EL_WIND: usize = 0; pub const EL_LIGHT: usize = 3; pub const EL_NONE: usize = 5;
const ELN: [&str; 5] = ["Wind", "Water", "Fire", "Light", "Dark"];
const R_MORE_HIT: u8 = 1; const R_SAFER: u8 = 2; const R_MOVE: u8 = 3; const R_TDIST: u8 = 4; const R_LOWHP: u8 = 5; const R_ENEMYPOS: u8 = 6; const R_PRIOR_TARGET: u8 = 7;

#[inline] fn idx(x: i32, y: i32) -> usize { ((x + PAD) as usize) * GH + (y + PAD) as usize }
fn el_index(s: &str) -> usize { match s { "Wind" => 0, "Water" => 1, "Fire" => 2, "Light" => 3, "Dark" => 4, _ => 5 } }

#[derive(Clone)]
pub struct Rng { s: u32 }
impl Rng {
    pub fn new(seed: u32) -> Rng { let mut r = Rng { s: (seed as u64).wrapping_mul(2654435761).wrapping_add(1013904223) as u32 }; r.random(); r.random(); r }
    pub fn random(&mut self) -> f64 {
        self.s = self.s.wrapping_add(0x6D2B79F5);
        let mut t = self.s;
        t = (t ^ (t >> 15)).wrapping_mul(t | 1);
        t ^= t.wrapping_add((t ^ (t >> 7)).wrapping_mul(t | 61));
        ((t ^ (t >> 14)) as f64) / 4294967296.0
    }
    pub fn int(&mut self, n: usize) -> usize { (self.random() * n as f64) as usize }
}

fn rotate(x: i32, y: i32, d: usize, cx: f64, cy: f64) -> (i32, i32) {
    let (x, y) = (x as f64 - cx, y as f64 - cy);
    let (a, b) = match d { 0 => (x, y), 1 => (-x, -y), 3 => (y, -x), _ => (-y, x) };
    ((a + cx).round_ties_even() as i32, (b + cy).round_ties_even() as i32)
}
fn facing_idx(vx: f64, vy: f64, def: usize) -> usize {
    if vx.abs() < 0.1 && vy.abs() < 0.1 { return def; }
    if vx.abs() > vy.abs() { return if vx > 0.0 { 3 } else { 2 }; }
    if vy > 0.0 { 0 } else { 1 }
}
fn face_of(p: (i32, i32)) -> usize { FACES.iter().position(|f| *f == p).unwrap() }

// ---------------------------------------------------------------- model
pub struct Shape { range: Vec<(i32, i32)>, near: bool, anchor: i32, waves: usize, pick: Vec<(i32, i32)>, areas: Vec<Vec<(i32, i32)>> }
pub struct Geo { c: usize, cells: Vec<i32>, same: Vec<u8>, off: Vec<i32>, k: usize, np: usize, pick: Vec<i32>, r: i32 }
pub struct SkillDef { pub id: i32, pub name: String, el: usize, cd: i32, nhits: i32, each: bool, freeze: f64, falloff: f64, burst: bool, fr: f64, fx: f64, shape: usize, geo: usize }
pub struct KindSkill { id: i32, cd: i32, last0: i32, near: bool, shape: usize, geo: usize }
pub struct Kind { stats: HashMap<String, f64>, body: Vec<(i32, i32)>, centre: (f64, f64), interval: f64, resil: bool, mv: i32, prio: (i32, i32), skills: Vec<KindSkill> }
pub struct Stage { pub name: String, kinds: Vec<Kind>, units: Vec<(usize, i32, i32, usize)>, level: f64 }
pub struct Model {
    id: u64,
    pub data: Json, ground: Vec<u8>, prio: HashMap<i32, Vec<u8>>, shapes: Vec<Shape>, geos: Vec<[Geo; 4]>,
    pub skills: HashMap<i32, SkillDef>, pub stages: Vec<Stage>, pub stage_ix: HashMap<String, usize>, procs: HashMap<i32, (f64, f64)>,
    player_body: Vec<(i32, i32)>, player_centre: (f64, f64), player_pos: (i32, i32), player_face: usize, player_move: i32,
    ai_player: (i32, i32), ai_near: i32, pub ids: HashMap<String, i32>, pub names: HashMap<i32, String>,
    status_per: f64, fixed_limit: f64,
}

fn centre_of(b: &[(i32, i32)]) -> (f64, f64) { (b.iter().map(|c| c.0 as f64).sum::<f64>() / b.len() as f64, b.iter().map(|c| c.1 as f64).sum::<f64>() / b.len() as f64) }

fn geometry(sh: &Shape, id: i32, centre: (f64, f64), face: usize) -> Geo {
    let c_n = sh.range.len();
    let mut cells = vec![0i32; c_n * 2]; let mut same = vec![0u8; c_n];
    let (k, np);
    let mut off; let mut pick = Vec::new();
    if sh.waves > 0 { np = sh.pick.len(); k = sh.areas[0].len(); off = vec![0i32; c_n * np * k * 2]; pick = vec![0i32; c_n * np * 2]; }
    else { np = 0; k = sh.areas.iter().map(|a| a.len()).sum(); off = vec![0i32; c_n * k * 2]; }
    let mut r = 0;
    for c in 0..c_n {
        let (x, y) = sh.range[c]; cells[2 * c] = x; cells[2 * c + 1] = y;
        let d = facing_idx(x as f64 - centre.0, y as f64 - centre.1, face);
        same[c] = (d != face) as u8;
        if sh.waves > 0 {
            for j in 0..np {
                let (rx, ry) = rotate(sh.pick[j].0, sh.pick[j].1, d, 0.0, 0.0);
                let (px, py) = (x + rx, y + ry);
                pick[(c * np + j) * 2] = px; pick[(c * np + j) * 2 + 1] = py;
                for kk in 0..k {
                    let (ox, oy) = (px + sh.areas[0][kk].0, py + sh.areas[0][kk].1); let o = ((c * np + j) * k + kk) * 2;
                    off[o] = ox; off[o + 1] = oy; r = r.max(ox.abs() + oy.abs());
                }
            }
        } else {
            let mut kk = 0;
            for area in &sh.areas { for cell in area {
                let (rx, ry) = if sh.anchor == 0 && id != 14074 { let (a, b) = rotate(cell.0, cell.1, d, 0.0, 0.0); (a + x, b + y) } else { rotate(cell.0, cell.1, d, centre.0, centre.1) };
                let o = (c * k + kk) * 2; off[o] = rx; off[o + 1] = ry; r = r.max(rx.abs() + ry.abs()); kk += 1;
            } }
        }
    }
    Geo { c: c_n, cells, same, off, k, np, pick, r }
}

impl Model {
    pub fn build(text: &str) -> Model {
        let data = json::parse(text);
        let mut ground = vec![0u8; GN];
        for g in data.get("ground").arr() { let (x, y) = g.pair(); ground[idx(x, y)] = 1; }
        let mut prio = HashMap::new();
        for (id, rules) in data.get("prio").obj() {
            let v: Vec<u8> = rules.arr().iter().filter_map(|r| match r.s() {
                "MoreHitCount" => Some(R_MORE_HIT), "SaferPos" => Some(R_SAFER), "ShorterMoveDist" | "LeastMoveNearTarget" => Some(R_MOVE),
                "ShorterTargetDist" => Some(R_TDIST), "LowerTargetHp" => Some(R_LOWHP), "ShorterEnemyTargetPosDistAndSameDir" => Some(R_ENEMYPOS),
                "PriorTargetEntityPos" => Some(R_PRIOR_TARGET), _ => None }).collect();
            prio.insert(id.parse::<i32>().unwrap(), v);
        }
        let mk_shape = |s: &Json| Shape { range: s.get("range").pairs(), near: s.get("near").b(), anchor: s.get("anchor").i(), waves: s.get("waves").i() as usize,
            pick: s.get("pick").pairs(), areas: s.get("areas").arr().iter().map(|a| a.pairs()).collect() };
        let mut shapes: Vec<Shape> = Vec::new(); let mut geos: Vec<[Geo; 4]> = Vec::new();
        let mut shape_of: HashMap<String, usize> = HashMap::new();
        for (id, s) in data.get("shapes").obj() { shape_of.insert(id.clone(), shapes.len()); shapes.push(mk_shape(s)); }
        let player = data.get("player");
        let player_body = player.get("body").pairs(); let player_centre = centre_of(&player_body);
        let mut add_geo = |shapes: &Vec<Shape>, geos: &mut Vec<[Geo; 4]>, sh: usize, id: i32, c: (f64, f64)| -> usize {
            geos.push([geometry(&shapes[sh], id, c, 0), geometry(&shapes[sh], id, c, 1), geometry(&shapes[sh], id, c, 2), geometry(&shapes[sh], id, c, 3)]); geos.len() - 1 };
        let ranks = data.get("ranks"); let fixed_base = data.get("fixed_base").f();
        let mut skills = HashMap::new(); let mut ids = HashMap::new(); let mut names = HashMap::new();
        for (id, s) in data.get("skills").obj() {
            let id: i32 = id.parse().unwrap();
            let rk = ranks.get(&s.get("rank").i().to_string());
            let factor = s.get("factor").f();
            let fr = factor * rk.get("SkillAttack1").f(); let fx = fixed_base * rk.get("SkillFixedAttack1").f() * factor;
            let sh = shapes.len(); shapes.push(mk_shape(s.get("shape")));
            let geo = add_geo(&shapes, &mut geos, sh, id, player_centre);
            let kw = s.get("kw");
            skills.insert(id, SkillDef { id, name: s.get("name").s().to_string(), el: el_index(s.get("el").s()), cd: s.get("cd").i(), nhits: s.get("nhits").i(), each: kw.get("each").b(),
                freeze: kw.get("freeze").f(), falloff: kw.get("falloff").f(), burst: kw.get("burst").b(), fr, fx, shape: sh, geo });
        }
        for (n, v) in data.get("search").get("ids").obj() { ids.insert(n.clone(), v.i()); names.insert(v.i(), n.clone()); }
        let mut procs = HashMap::new();
        for (id, p) in data.get("procs").obj() {
            let rk = ranks.get(&p.get("rank").i().to_string()); let f = p.get("factor").f();
            procs.insert(id.parse::<i32>().unwrap(), (f * rk.get("SkillAttack1").f(), fixed_base * rk.get("SkillFixedAttack1").f() * f));
        }
        let mut stages = Vec::new(); let mut stage_ix = HashMap::new();
        for (name, st) in data.get("stages").obj() {
            let mut kinds = Vec::new();
            for k in st.get("kinds").arr() {
                let stats = k.get("stats").fmap(); let body = k.get("body").pairs(); let centre = centre_of(&body);
                let mut ks = Vec::new();
                for s in k.get("skills").arr() {
                    let id = s.get("id").i(); let sh = shape_of[&id.to_string()];
                    let geo = add_geo(&shapes, &mut geos, sh, id, centre);
                    ks.push(KindSkill { id, cd: s.get("cd").i(), last0: s.get("last").i(), near: s.get("near").b(), shape: sh, geo });
                }
                let sp = *stats.get("Speed").unwrap_or(&0.0);
                let pr = k.get("prio").arr();
                kinds.push(Kind { resil: stats.get("Resilience").map_or(false, |v| *v != 0.0), mv: k.get("move").i(), prio: (pr[0].i(), pr[1].i()), interval: 100000.0 / sp.max(1.0).sqrt(), stats, body, centre, skills: ks });
            }
            let units = st.get("units").arr().iter().map(|u| { let p = u.get("pos").pair(); (u.get("kind").i() as usize, p.0, p.1, face_of(u.get("face").pair())) }).collect();
            stage_ix.insert(name.clone(), stages.len());
            stages.push(Stage { name: name.clone(), kinds, units, level: st.get("level").f() });
        }
        let ai = data.get("ai");
        static NEXT_MODEL_ID: std::sync::atomic::AtomicU64 = std::sync::atomic::AtomicU64::new(1);
        let id = NEXT_MODEL_ID.fetch_add(1, std::sync::atomic::Ordering::Relaxed);
        Model { id, ground, prio, shapes, geos, skills, stages, stage_ix, procs, player_body, player_centre, player_pos: player.get("pos").pair(),
            player_face: face_of(player.get("face").pair()), player_move: player.get("move").i(), ai_player: (ai.get("PlayerAiPriorityId").i(), ai.get("PlayerLastAiPriorityId").i()),
            ai_near: ai.get("MonsterNearAiPriorityId").i(), ids, names, status_per: data.get("formula").get("status_per").f(), fixed_limit: data.get("formula").get("FIXED_LIMIT").f(), data }
    }
}

// ---------------------------------------------------------------- player context
pub struct KindTab { den: f64, mel: [f64; 6], flat: f64, atk: f64, ec_a: f64, ec_d: f64 }
impl KindTab { fn ec(&self, base: f64) -> f64 { (base * (1.0 + self.ec_a) / (1.0 + self.ec_d).max(0.1)).min(1.0) } }
pub struct Ctx { interval: f64, has502: bool, has512: bool, has569: bool, has576: bool, has578: bool, tabs: Vec<Vec<KindTab>> }

fn g(m: &HashMap<String, f64>, k: &str) -> f64 { *m.get(k).unwrap_or(&0.0) }

fn make_ctx(m: &Model, charms: &[i32], order: &[i32]) -> Ctx {
    let p = m.data.get("player");
    let mut a = p.get("stats").fmap();
    let hid = p.get("harmony_id").i();
    for &c in charms {
        let cs = p.get("charm_stats").get(&c.to_string());
        let rank = p.get("charm_rank").get(&c.to_string()).i().to_string();
        if !cs.is_null() { for (k, v) in cs.get(&rank).obj() { *a.entry(k.clone()).or_insert(0.0) += v.f(); } }
        if c == hid {
            let mut els: Vec<usize> = order.iter().map(|o| m.skills[o].el).filter(|e| *e != EL_NONE).collect(); els.sort(); els.dedup();
            *a.entry("ElementMaster".into()).or_insert(0.0) += p.get("harmony").get(&rank).f() * (els.len().min(4) as f64);
        }
    }
    let f = m.data.get("formula");
    let lo = f.get("LEVEL_OFFSET"); let max_lo = lo.obj().iter().map(|(_, v)| v.f()).fold(0.0, f64::max);
    let (min_crit, min_block) = (f.get("MIN_CRIT").f(), f.get("MIN_BLOCK").f());
    let plevel = p.get("level").f(); let prank = p.get("rank_scale").f();
    let mut tabs = Vec::new();
    for st in &m.stages {
        let mut t = Vec::new();
        for k in &st.kinds {
            let d = &k.stats;
            let crit_p = (0.05 + g(&a, "CritRatePercent") + g(&a, "CritRatePercentValue") / a["BaseCritRatePercentValue"] - g(d, "CritAvoidPercent") - g(d, "CritAvoidPercentValue") / d["BaseCritAvoidPercentValue"]).max(0.0).min(1.0);
            let block_p = (g(d, "BlockPercent") + g(d, "BlockPercentValue") / d["BaseBlockPercentValue"] - g(&a, "BlockAvoidPercent") - g(&a, "BlockAvoidPercentValue") / a["BaseBlockAvoidPercentValue"]).max(0.0).min(1.0);
            let flat = g(&a, "DmgAdd") - g(d, "DmgReduce");
            let diff = plevel - st.level;
            let lk = 1.0 + lo.obj().iter().find(|(kk, _)| kk.parse::<f64>().unwrap() == diff.abs()).map_or(max_lo, |(_, v)| v.f());
            let gap = prank - d.get("RankScale").copied().unwrap_or(prank);
            let cm = min_crit.max(1.0 + g(&a, "CritPowerPercent") - g(d, "CritAvoidPercent"));
            let bm = min_block.max(1.0 + g(d, "BlockValuePercent") - g(&a, "BlockAvoidPercent"));
            let mut mel = [0.0; 6];
            for e in 0..6 {
                let (add_, red, ma, mr);
                if e == 5 {
                    add_ = ELN.iter().map(|n| g(&a, &format!("{}DamageAdd", n))).sum::<f64>() / 5.0 / d["BaseElementReduce"];
                    red = ELN.iter().map(|n| g(d, &format!("{}DamageReduce", n))).sum::<f64>() / 5.0 / a["BaseElementAdd"];
                    ma = (g(&a, "KongFuMaster") / d["BaseKongFuResistance"]).max(0.0); mr = (g(d, "KongFuResistance") / a["BaseKongFuMaster"]).max(0.0);
                } else {
                    let n = ELN[e];
                    add_ = g(&a, &format!("{}DamageAdd", n)) / d["BaseElementReduce"]; red = g(d, &format!("{}DamageReduce", n)) / a["BaseElementAdd"];
                    ma = (g(&a, "ElementMaster") / d["BaseElementResistance"]).max(0.0); mr = (g(d, "ElementResistance") / a["BaseElementMaster"]).max(0.0);
                }
                let mut n = (1.0 + add_ + ma) / (1.0 + red + mr);
                n *= (1.0 + g(&a, "DmgAddPercent") + g(&a, "MonsterDmgAddScale")) / (1.0 + g(d, "DmgReducePercent") + g(d, "PlayerDmgReduceScale")).max(0.1);
                n = if diff > 0.0 { n * lk } else { n / lk };
                n = if gap > 0.0 { n * (1.0 + gap) } else { n / (1.0 - gap) };
                mel[e] = n * (block_p / bm + (1.0 - block_p) * (1.0 + crit_p * (cm - 1.0)));
            }
            t.push(KindTab { den: a["Attack"] / (a["Attack"] + d["Defence"]), mel, flat, atk: a["Attack"],
                ec_a: g(&a, "EffectRate") / a["BaseEffectRate"], ec_d: g(d, "EffectDodge") / d["BaseEffectDodge"] });
        }
        tabs.push(t);
    }
    let has = |id: i32| charms.contains(&id);
    Ctx { interval: 100000.0 / a["Speed"].max(1.0).sqrt(), has502: has(10502), has512: has(10512), has569: has(10569), has576: has(10576), has578: has(10578), tabs }
}

// ---------------------------------------------------------------- scratch + units
pub struct Scratch {
    gen: i32, taken: Vec<i32>, enemy: Vec<i32>, seen: Vec<i32>, mval: Vec<u32>, area_mark: Vec<i32>, agen: i32, touched: Vec<usize>,
    rpx: Vec<i32>, rpy: Vec<i32>, rst: Vec<i32>, bx: Vec<i32>, by: Vec<i32>, bs: Vec<i32>,
    cp: Vec<i32>, cc: Vec<i32>, ch: Vec<u32>, cv: Vec<f64>, sm: Vec<f64>, ss: Vec<f64>,
    model_id: u64, ctx_cache: HashMap<String, Rc<Ctx>>, pub fights: u64,
}
impl Scratch {
    pub fn new() -> Scratch {
        Scratch { gen: 0, taken: vec![0; GN], enemy: vec![0; GN], seen: vec![0; GN], mval: vec![0; GN], area_mark: vec![0; GN], agen: 0, touched: Vec::new(),
            rpx: vec![], rpy: vec![], rst: vec![], bx: vec![], by: vec![], bs: vec![], cp: vec![], cc: vec![], ch: vec![], cv: vec![], sm: vec![], ss: vec![], model_id: 0, ctx_cache: HashMap::new(), fights: 0 }
    }
}

#[derive(Clone)]
pub struct USkill { id: i32, cd: i32, last: i32, near: bool, shape: usize, geo: usize, def: Option<i32> }
#[derive(Clone)]
pub struct Burn { turns: i32, fr: f64, fx: f64, pr: f64 }
#[derive(Clone)]
pub struct Unit {
    side: u8, x: i32, y: i32, face: usize, t: f64, interval: f64, round: i32, hp: f64, ctrl_p: f64, ctrl_acc: f64, burn: Option<Burn>,
    skills: Vec<USkill>, body: Vec<(i32, i32)>, centre: (f64, f64), resil: bool, mv: i32, prio: (i32, i32), kind: usize,
}

pub struct Chosen { x: i32, y: i32, steps: i32, cx: i32, cy: i32, pub nties: usize }

fn reachable(m: &Model, sc: &mut Scratch, gi: usize, units: &[Unit], budget: i32) -> usize {
    sc.gen += 1; let gen = sc.gen;
    let gu = &units[gi];
    for (oi, o) in units.iter().enumerate() { if oi != gi { for b in &o.body { let k = idx(o.x + b.0, o.y + b.1); sc.taken[k] = gen; if o.side != gu.side { sc.enemy[k] = gen; } } } }
    sc.bx.clear(); sc.by.clear(); sc.bs.clear();
    sc.bx.push(gu.x); sc.by.push(gu.y); sc.bs.push(0); sc.seen[idx(gu.x, gu.y)] = gen;
    let (mut fs, mut fe) = (0usize, 1usize);
    const DX: [i32; 4] = [0, 0, -1, 1]; const DY: [i32; 4] = [1, -1, 0, 0];
    for n in 1..=budget {
        let ne = sc.bx.len();
        for f in fs..fe {
            let (px, py) = (sc.bx[f], sc.by[f]);
            for d in 0..4 {
                let (qx, qy) = (px + DX[d], py + DY[d]); let qi = idx(qx, qy);
                if sc.seen[qi] == gen { continue; }
                let mut ok = true;
                for b in &gu.body { let ci = idx(qx + b.0, qy + b.1); if m.ground[ci] == 0 || sc.enemy[ci] == gen { ok = false; break; } }
                if !ok { continue; }
                sc.seen[qi] = gen; sc.bx.push(qx); sc.by.push(qy); sc.bs.push(n);
            }
        }
        fs = fe; fe = sc.bx.len();
        if ne == sc.bx.len() { break; }
    }
    sc.rpx.clear(); sc.rpy.clear(); sc.rst.clear();
    for i in 0..sc.bx.len() {
        let mut free = true;
        for b in &gu.body { if sc.taken[idx(sc.bx[i] + b.0, sc.by[i] + b.1)] == gen { free = false; break; } }
        if free { sc.rpx.push(sc.bx[i]); sc.rpy.push(sc.by[i]); sc.rst.push(sc.bs[i]); }
    }
    sc.rpx.len()
}

fn approach(m: &Model, sc: &mut Scratch, gi: usize, units: &[Unit], budget: i32) -> Option<(i32, i32)> {
    let rn = reachable(m, sc, gi, units, budget);
    let gu = &units[gi];
    let (mut bd, mut bn, mut bx, mut by, mut found) = (1e9f64, 0, gu.x, gu.y, false);
    for i in 0..rn {
        let mut d = 1e9f64;
        for o in units { if o.side != gu.side {
            for a in &gu.body { let (x, y) = (sc.rpx[i] + a.0, sc.rpy[i] + a.1);
                for b in &o.body { let v = ((x - o.x - b.0).abs() + (y - o.y - b.1).abs()) as f64; if v < d { d = v; } } }
        } }
        let (n, px, py) = (sc.rst[i], sc.rpx[i], sc.rpy[i]);
        if !found || d < bd || (d == bd && (n < bn || (n == bn && (px < bx || (px == bx && py < by))))) { found = true; bd = d; bn = n; bx = px; by = py; }
    }
    if found { Some((bx, by)) } else { None }
}

fn popcount(v: u32) -> i32 { v.count_ones() as i32 }

#[allow(clippy::too_many_arguments)]
pub fn choose(m: &Model, sc: &mut Scratch, gi: usize, units: &[Unit], skill: &USkill, budget: i32, prio_id: i32, rng: &mut Rng, tie_out: Option<&mut Vec<[i32; 4]>>) -> Option<Chosen> {
    let gu = &units[gi];
    let geo = &m.geos[skill.geo][gu.face];
    let lim = budget + geo.r;
    let mut near = false;
    'o: for o in units { if o.side != gu.side { for c in &o.body { if (o.x + c.0 - gu.x).abs() + (o.y + c.1 - gu.y).abs() <= lim { near = true; break 'o; } } } }
    if !near { return None; }
    let pn = reachable(m, sc, gi, units, budget);
    if pn == 0 { return None; }
    let (cn, k, np) = (geo.c, geo.k, geo.np);
    let foes: Vec<usize> = (0..units.len()).filter(|&i| units[i].side != gu.side).collect();
    sc.touched.clear();
    for (i, &fi) in foes.iter().enumerate() { let o = &units[fi]; let bit = 1u32 << i;
        for b in &o.body { let kx = idx(o.x + b.0, o.y + b.1); sc.mval[kx] |= bit; sc.touched.push(kx); } }
    if sc.cp.len() < pn * cn { let n = pn * cn; sc.cp.resize(n, 0); sc.cc.resize(n, 0); sc.ch.resize(n, 0); sc.cv.resize(n, 0.0); }
    let mut nc = 0usize;
    for pi in 0..pn {
        let (rx, ry) = (sc.rpx[pi], sc.rpy[pi]); let (px, py) = ((rx + PAD) as usize, (ry + PAD) as usize);
        for c in 0..cn {
            if m.ground[idx(rx + geo.cells[2 * c], ry + geo.cells[2 * c + 1])] == 0 { continue; }
            let mut hit = 0u32;
            if np > 0 {
                for j in 0..np {
                    let q = (c * np + j) * 2;
                    if sc.mval[((px as i32 + geo.pick[q]) as usize) * GH + (py as i32 + geo.pick[q + 1]) as usize] == 0 { continue; }
                    for kk in 0..k { let o = ((c * np + j) * k + kk) * 2; hit |= sc.mval[((px as i32 + geo.off[o]) as usize) * GH + (py as i32 + geo.off[o + 1]) as usize]; }
                }
            } else {
                for kk in 0..k { let o = (c * k + kk) * 2; hit |= sc.mval[((px as i32 + geo.off[o]) as usize) * GH + (py as i32 + geo.off[o + 1]) as usize]; }
            }
            if hit != 0 { sc.cp[nc] = pi as i32; sc.cc[nc] = c as i32; sc.ch[nc] = hit; nc += 1; }
        }
    }
    let mut result = None;
    if nc > 0 {
        let rules: &[u8] = m.prio.get(&prio_id).map_or(&[], |v| &v[..]);
        let mut cand = nc;
        let Scratch { rpx, rpy, rst, cp, cc, ch, cv, sm, ss, mval, .. } = sc;
        macro_rules! narrow { ($f:expr) => {{
            let mut mn = f64::INFINITY;
            for i in 0..cand { let v = $f(i); cv[i] = v; if v < mn { mn = v; } }
            let mut w = 0;
            for i in 0..cand { if cv[i] == mn { cp[w] = cp[i]; cc[w] = cc[i]; ch[w] = ch[i]; w += 1; } }
            cand = w;
        }}; }
        let tgt = |pi: i32, ci: i32, rpx: &Vec<i32>, rpy: &Vec<i32>| -> (i32, i32) { (rpx[pi as usize] + geo.cells[2 * ci as usize], rpy[pi as usize] + geo.cells[2 * ci as usize + 1]) };
        for &rule in rules {
            if cand == 1 { break; }
            match rule {
                R_MORE_HIT => narrow!(|i: usize| -(popcount(ch[i]) as f64)),
                R_SAFER => {
                    if sm.len() < pn { sm.resize(pn, f64::NAN); ss.resize(pn, f64::NAN); }
                    for i in 0..pn { sm[i] = f64::NAN; }
                    for i in 0..cand { let pi = cp[i] as usize;
                        if sm[pi].is_nan() {
                            let (mut mn, mut sum) = (1e9f64, 0.0f64);
                            for &fi in &foes { let o = &units[fi]; let mut gp = 1e9f64;
                                for b in &gu.body { let (x, y) = (rpx[pi] + b.0, rpy[pi] + b.1);
                                    for fc in &o.body { let d = ((x - o.x - fc.0).abs() + (y - o.y - fc.1).abs()) as f64; if d < gp { gp = d; } } }
                                if gp < mn { mn = gp; } sum += gp; }
                            sm[pi] = -mn; ss[pi] = -sum;
                        } }
                    narrow!(|i: usize| sm[cp[i] as usize]);
                    narrow!(|i: usize| ss[cp[i] as usize]);
                }
                R_MOVE => narrow!(|i: usize| rst[cp[i] as usize] as f64),
                R_TDIST => narrow!(|i: usize| { let (tx, ty) = tgt(cp[i], cc[i], rpx, rpy); let mut d = 1e9f64;
                    for b in &gu.body { let v = ((tx - gu.x - b.0).abs() + (ty - gu.y - b.1).abs()) as f64; if v < d { d = v; } } d }),
                R_LOWHP => narrow!(|i: usize| { let mut h = f64::INFINITY; let mk = ch[i];
                    for (b, &fi) in foes.iter().enumerate() { if (mk >> b) & 1 == 1 && units[fi].hp < h { h = units[fi].hp; } } h }),
                R_ENEMYPOS => {
                    narrow!(|i: usize| { let (tx, ty) = tgt(cp[i], cc[i], rpx, rpy); let (rx, ry) = (rpx[cp[i] as usize], rpy[cp[i] as usize]); let mut d = 1e9f64;
                        for b in &gu.body { let v = ((tx - rx - b.0).abs() + (ty - ry - b.1).abs()) as f64; if v < d { d = v; } } d });
                    narrow!(|i: usize| geo.same[cc[i] as usize] as f64);
                }
                R_PRIOR_TARGET => narrow!(|i: usize| { let (tx, ty) = tgt(cp[i], cc[i], rpx, rpy); if mval[idx(tx, ty)] == 0 { 1.0 } else { 0.0 } }),
                _ => {}
            }
        }
        if cand > 1 { narrow!(|i: usize| rst[cp[i] as usize] as f64); }
        if let Some(out) = tie_out { for i in 0..cand { let (tx, ty) = (geo.cells[2 * cc[i] as usize], geo.cells[2 * cc[i] as usize + 1]); out.push([rpx[cp[i] as usize], rpy[cp[i] as usize], tx, ty]); } }
        let pick = if cand > 1 { (rng.random() * cand as f64) as usize } else { 0 };
        let (pp, cc_) = (cp[pick] as usize, cc[pick] as usize);
        result = Some(Chosen { x: rpx[pp], y: rpy[pp], steps: rst[pp], cx: geo.cells[2 * cc_], cy: geo.cells[2 * cc_ + 1], nties: cand });
    }
    for &kx in &sc.touched { sc.mval[kx] = 0; }
    sc.touched.clear();
    result
}

// ---------------------------------------------------------------- fight
pub struct Fight<'a> { m: &'a Model, ctx: Rc<Ctx>, stage: usize, units: Vec<Unit>, burst: f64, windhits: i32, dealt: f64 }

fn new_unit(side: u8, x: i32, y: i32, face: usize, interval: f64, body: Vec<(i32, i32)>, centre: (f64, f64)) -> Unit {
    Unit { side, x, y, face, t: interval, interval, round: 0, hp: 0.0, ctrl_p: 0.0, ctrl_acc: 0.0, burn: None, skills: vec![], body, centre, resil: false, mv: 0, prio: (0, 0), kind: 0 }
}

pub fn get_ctx(m: &Model, sc: &mut Scratch, charms: &[i32], order: &[i32]) -> Rc<Ctx> {
    if sc.model_id != m.id { sc.ctx_cache.clear(); sc.model_id = m.id; }
    let hid = m.data.get("player").get("harmony_id").i();
    let mut key: Vec<i32> = charms.to_vec(); key.sort();
    let mut ks = key.iter().map(|c| c.to_string()).collect::<Vec<_>>().join(",");
    if charms.contains(&hid) { let mut els: Vec<usize> = order.iter().map(|o| m.skills[o].el).filter(|e| *e != EL_NONE).collect(); els.sort(); els.dedup(); ks += &format!("|{}", els.len()); }
    if let Some(c) = sc.ctx_cache.get(&ks) { return c.clone(); }
    let c = Rc::new(make_ctx(m, charms, order)); sc.ctx_cache.insert(ks, c.clone()); c
}

impl<'a> Fight<'a> {
    pub fn new(m: &'a Model, sc: &mut Scratch, order: &[i32], charms: &[i32], stage: usize) -> Fight<'a> {
        let ctx = get_ctx(m, sc, charms, order);
        let st = &m.stages[stage];
        let mut me = new_unit(0, m.player_pos.0, m.player_pos.1, m.player_face, ctx.interval, m.player_body.clone(), m.player_centre);
        me.hp = 1e9; me.mv = m.player_move; me.prio = m.ai_player;
        me.skills = order.iter().map(|id| { let s = &m.skills[id]; USkill { id: *id, cd: s.cd, last: 0, near: false, shape: s.shape, geo: s.geo, def: Some(*id) } }).collect();
        let mut units = vec![me];
        for &(k, x, y, f) in &st.units {
            let kind = &st.kinds[k];
            let mut u = new_unit(1, x, y, f, kind.interval, kind.body.clone(), kind.centre);
            u.hp = kind.stats["MaxHp"]; u.resil = kind.resil; u.mv = kind.mv; u.prio = kind.prio; u.kind = k;
            u.skills = kind.skills.iter().map(|s| USkill { id: s.id, cd: s.cd, last: s.last0, near: s.near, shape: s.shape, geo: s.geo, def: None }).collect();
            units.push(u);
        }
        Fight { m, ctx, stage, units, burst: 0.0, windhits: 0, dealt: 0.0 }
    }

    fn hit(&mut self, di: usize, fr: f64, fx: f64, el: usize, tech: bool, mut mult: f64) {
        let ctx = self.ctx.clone();
        let d = &self.units[di];
        if tech && ctx.has578 {
            let n = (d.burn.as_ref().map_or(false, |b| b.turns > 0) as i32) + (d.ctrl_p > 0.0) as i32;
            mult *= 1.0 + self.m.status_per * (n.min(3) as f64);
        }
        let tab = &ctx.tabs[self.stage][d.kind];
        let n0 = (tab.atk * fr + fx) * tab.den;
        let dmg = (n0 + (-self.m.fixed_limit * n0).max(tab.flat * fr)) * tab.mel[el] * mult;
        self.units[di].hp -= dmg; self.dealt += dmg;
        if !tech { return; }
        if ctx.has502 { let p = self.m.procs[&10502]; self.hit(di, p.0, p.1, EL_LIGHT, false, 0.3); }
        if ctx.has569 && el == EL_WIND {
            self.windhits += 1;
            if self.windhits >= 3 {
                self.windhits -= 3;
                let p = self.m.procs[&10569]; self.hit(di, p.0, p.1, EL_WIND, false, 0.3);
                if !self.units[di].resil { let iv = self.units[di].interval; self.units[di].t += 0.2 * iv * tab.ec(0.5) * 0.3; }
            }
        }
        if ctx.has512 { self.hit(di, 0.40, 0.0, EL_WIND, false, 0.25); }
    }

    fn control(&mut self, di: usize, base: f64) {
        if self.units[di].resil { return; }
        let p = self.ctx.tabs[self.stage][self.units[di].kind].ec(base);
        let d = &mut self.units[di]; d.ctrl_p = 1.0 - (1.0 - d.ctrl_p) * (1.0 - p);
    }

    fn free_at(&self, m: &Model, oi: usize, x: i32, y: i32) -> bool {
        let o = &self.units[oi];
        for c in &o.body { if m.ground[idx(x + c.0, y + c.1)] == 0 { return false; } }
        for (ui, u) in self.units.iter().enumerate() { if ui != oi { for c in &u.body { for d in &o.body { if u.x + c.0 == x + d.0 && u.y + c.1 == y + d.1 { return false; } } } } }
        true
    }

    fn in_area(&self, sc: &mut Scratch, oi: usize, area: &[(i32, i32)]) -> bool {
        sc.agen += 1; let g = sc.agen;
        for c in area { sc.area_mark[idx(c.0, c.1)] = g; }
        let o = &self.units[oi];
        o.body.iter().any(|c| sc.area_mark[idx(o.x + c.0, o.y + c.1)] == g)
    }

    fn gap(&self, a: usize, b: usize) -> i32 {
        let (a, b) = (&self.units[a], &self.units[b]); let mut d = 1_000_000_000;
        for c in &a.body { for e in &b.body { let v = (a.x + c.0 - b.x - e.0).abs() + (a.y + c.1 - b.y - e.1).abs(); if v < d { d = v; } } }
        d
    }

    #[allow(clippy::too_many_arguments)]
    fn cast(&mut self, sc: &mut Scratch, s: &USkill, px: i32, py: i32, cx: i32, cy: i32, rng: &mut Rng) {
        let m = self.m;
        let sd = &m.skills[&s.def.unwrap()]; let sh = &m.shapes[s.shape];
        let (tx, ty) = (px + cx, py + cy);
        let me_centre = self.units[0].centre; let me_face = self.units[0].face;
        let d = facing_idx(cx as f64 - me_centre.0, cy as f64 - me_centre.1, me_face);
        self.units[0].face = d;
        let foes: Vec<usize> = (1..self.units.len()).collect();
        let mut picks: Vec<(i32, i32)> = vec![];
        let areas: Vec<Vec<(i32, i32)>> = if sh.waves > 0 {
            picks = sh.pick.iter().map(|c| { let r = rotate(c.0, c.1, d, 0.0, 0.0); (tx + r.0, ty + r.1) }).collect();
            picks.iter().map(|p| sh.areas[0].iter().map(|c| (p.0 + c.0, p.1 + c.1)).collect()).collect()
        } else {
            sh.areas.iter().map(|a| a.iter().map(|c| {
                if sh.anchor == 0 && s.id != 14074 { let r = rotate(c.0, c.1, d, 0.0, 0.0); (tx + r.0, ty + r.1) }
                else { let r = rotate(c.0, c.1, d, me_centre.0, me_centre.1); (px + r.0, py + r.1) } }).collect()).collect()
        };
        let boost = 1.0 + self.burst; self.burst = 0.0;
        let fall = if sh.waves > 0 { 0.35 } else { sd.falloff };
        let mut seen: HashMap<usize, i32> = HashMap::new(); let mut struck: Vec<usize> = vec![];
        let has512 = self.ctx.has512;
        macro_rules! strike { ($o:expr) => {{
            let o: usize = $o;
            let n = *seen.get(&o).unwrap_or(&0); seen.insert(o, n + 1);
            self.hit(o, sd.fr, sd.fx, sd.el, true, boost * (1.0 - fall).powi(n));
            if sd.freeze > 0.0 && n == 0 { self.control(o, sd.freeze); }
            struck.push(o);
            if has512 && !self.units[o].resil && rng.random() < 0.25 * 0.6 {
                let v = (self.units[o].x - self.units[0].x, self.units[o].y - self.units[0].y);
                let sdir = facing_idx(v.0 as f64, v.1 as f64, self.units[0].face);
                let (nx, ny) = (self.units[o].x + FACES[sdir].0, self.units[o].y + FACES[sdir].1);
                if self.free_at(m, o, nx, ny) { self.units[o].x = nx; self.units[o].y = ny; }
            }
        }}; }
        if sh.waves > 0 {
            for _ in 0..sh.waves {
                let mut live: Vec<usize> = (0..areas.len()).filter(|&j| foes.iter().any(|&o| self.units[o].body.iter().any(|c| self.units[o].x + c.0 == picks[j].0 && self.units[o].y + c.1 == picks[j].1))).collect();
                if live.is_empty() { live = (0..areas.len()).collect(); }
                let a = live[rng.int(live.len())];
                for &o in &foes { if self.in_area(sc, o, &areas[a]) { strike!(o); } }
            }
        } else if s.id == 10001 {
            let h: Vec<usize> = foes.iter().copied().filter(|&o| self.in_area(sc, o, &areas[0])).collect();
            for _ in 0..sd.nhits { if !h.is_empty() { strike!(h[0]); } }
        } else {
            let n = if sd.each { sd.nhits } else { 1 };
            for i in 0..n {
                let area = &areas[(i as usize).min(areas.len() - 1)];
                let hl: Vec<usize> = foes.iter().copied().filter(|&o| self.in_area(sc, o, area)).collect();
                for o in hl { strike!(o); }
            }
            if s.id == 10030 && !struck.is_empty() {
                let mut last = struck[0]; let mut used = vec![last];
                for _ in 0..8 {
                    let nl: Vec<usize> = foes.iter().copied().filter(|&o| !used.contains(&o) && self.gap(o, last) <= 4).collect();
                    if nl.is_empty() { break; }
                    last = nl[rng.int(nl.len())]; used.push(last); strike!(last);
                }
            }
            if s.id == 10006 {
                let dd = |p: (i32, i32), q: (i32, i32)| (p.0 - q.0).abs() + (p.1 - q.1).abs();
                let tgt = (tx, ty);
                let mut uniq: Vec<usize> = vec![]; for &o in &struck { if !uniq.contains(&o) { uniq.push(o); } }
                uniq.sort_by_key(|&o| dd((self.units[o].x, self.units[o].y), tgt));
                for o in uniq {
                    if self.units[o].resil { continue; }
                    let mut spots = vec![]; for x in -3..=3 { for y in -3..=3 { spots.push((tx + x, ty + y)); } }
                    spots.sort_by_key(|&p| dd(p, tgt));
                    for p in spots {
                        if dd(p, tgt) >= dd((self.units[o].x, self.units[o].y), tgt) { break; }
                        if self.free_at(m, o, p.0, p.1) { self.units[o].x = p.0; self.units[o].y = p.1; break; }
                    }
                }
            }
        }
        if sd.el == EL_FIRE && self.ctx.has576 && !struck.is_empty() {
            let pr = 0.2; let p = m.procs[&10576];
            let mut uniq: Vec<usize> = vec![]; for &o in &struck { if !uniq.contains(&o) { uniq.push(o); } }
            for o in uniq {
                self.hit(o, p.0, p.1, EL_FIRE, false, pr);
                let old = self.units[o].burn.as_ref().map_or(0.0, |b| if b.turns > 0 { b.pr } else { 0.0 });
                self.units[o].burn = Some(Burn { turns: 3, fr: p.0, fx: p.1, pr: 1.0 - (1.0 - old) * (1.0 - pr) });
            }
        }
    }
}

/// One fight: returns (dealt, damage after 4 turns, missed casts)
pub fn run_fight(m: &Model, sc: &mut Scratch, order: &[i32], charms: &[i32], stage: usize, seed: u32, turns: i32) -> (f64, f64, i32) {
    sc.fights += 1;
    let mut f = Fight::new(m, sc, order, charms, stage);
    let mut rng = Rng::new(seed);
    let (mut n, mut early, mut missed) = (0, 0.0, 0);
    while n < turns {
        let mut gi = 0;
        for i in 1..f.units.len() { if f.units[i].t < f.units[gi].t { gi = i; } }
        { let g = &mut f.units[gi]; g.t += g.interval; g.round += 1; }
        let round = f.units[gi].round;
        let ready: Vec<usize> = (0..f.units[gi].skills.len()).filter(|&k| { let s = &f.units[gi].skills[k]; round - s.last > s.cd }).collect();
        let mut budget = f.units[gi].mv;
        if gi != 0 {
            if let Some(b) = f.units[gi].burn.clone() { if b.turns > 0 { f.hit(gi, b.fr, b.fx, EL_FIRE, false, b.pr); f.units[gi].burn.as_mut().unwrap().turns -= 1; } }
            { let g = &mut f.units[gi]; g.ctrl_acc += g.ctrl_p; g.ctrl_p = 0.0; if g.ctrl_acc >= 1.0 { g.ctrl_acc -= 1.0; continue; } }
            let mut best = None;
            if let Some(&k) = ready.first() {
                let s = f.units[gi].skills[k].clone();
                let prio = if s.near { m.ai_near } else { f.units[gi].prio.0 };
                best = choose(m, sc, gi, &f.units, &s, budget, prio, &mut rng, None);
                if let Some(b) = &best { let g = &mut f.units[gi]; g.x = b.x; g.y = b.y; g.skills[k].last = round; }
            }
            if best.is_none() { if let Some(p) = approach(m, sc, gi, &f.units, budget) { let g = &mut f.units[gi]; g.x = p.0; g.y = p.1; } }
            continue;
        }
        let mut cast_any = false;
        for (ri, &k) in ready.iter().enumerate() {
            let s = f.units[0].skills[k].clone();
            if m.skills[&s.def.unwrap()].burst { f.burst = 0.5; f.units[0].skills[k].last = round; continue; }
            let prio = if ri == ready.len() - 1 { f.units[0].prio.1 } else { f.units[0].prio.0 };
            let best = choose(m, sc, 0, &f.units, &s, budget, prio, &mut rng, None);
            let b = match best { None => { missed += 1; continue; } Some(b) => b };
            f.units[0].x = b.x; f.units[0].y = b.y; budget -= b.steps;
            f.cast(sc, &s, b.x, b.y, b.cx, b.cy, &mut rng); f.units[0].skills[k].last = round; cast_any = true;
        }
        if !ready.is_empty() && !cast_any { if let Some(p) = approach(m, sc, 0, &f.units, budget) { f.units[0].x = p.0; f.units[0].y = p.1; } }
        n += 1;
        if n == 4 { early = f.dealt; }
    }
    (f.dealt, early, missed)
}

/// Chooser test hook: tie set of one recorded Python call. units: positions and hp of [player, monsters...]
pub fn chooser_case(m: &Model, sc: &mut Scratch, c: &Json) -> Option<Vec<[i32; 4]>> {
    let st = m.stage_ix[c.get("stage").s()];
    let stage = &m.stages[st];
    let pos = c.get("pos").arr(); let hp = c.get("hp").arr();
    let mut me = new_unit(0, pos[0].pair().0, pos[0].pair().1, 0, 1.0, m.player_body.clone(), m.player_centre); me.hp = hp[0].f();
    let mut units = vec![me];
    for (i, &(k, _, _, f)) in stage.units.iter().enumerate() {
        let kind = &stage.kinds[k]; let p = pos[i + 1].pair();
        let mut u = new_unit(1, p.0, p.1, f, kind.interval, kind.body.clone(), kind.centre); u.hp = hp[i + 1].f(); u.kind = k; units.push(u);
    }
    let gi = c.get("g").i() as usize; units[gi].face = face_of(c.get("face").pair());
    let sid = c.get("skill").i();
    let skill = if gi == 0 { let d = &m.skills[&sid]; USkill { id: sid, cd: 0, last: 0, near: false, shape: d.shape, geo: d.geo, def: Some(sid) } }
        else { let ks = stage.kinds[units[gi].kind].skills.iter().find(|s| s.id == sid).unwrap(); USkill { id: sid, cd: 0, last: 0, near: false, shape: ks.shape, geo: ks.geo, def: None } };
    let mut ties = vec![]; let mut rng = Rng::new(1);
    let r = choose(m, sc, gi, &units, &skill, c.get("budget").i(), c.get("prio").i(), &mut rng, Some(&mut ties));
    if r.is_some() { Some(ties) } else { None }
}
