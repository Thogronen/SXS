// Core battle model (turn timeline, expected-value or rolled fights): a line-by-line port of
// scripts\battle_sim.py (Unit ... run) via engine\core.js. NOT the grid fight in lib.rs: that is the
// 5-stage Technique-set model (sim_fast); this is the model of the relic tier list, pets, partners and regions.
// Parity: src\bin\battle_parity.rs replays engine\test\cases.json (fights recorded from Python), every field bit-identical.
use crate::json::Json;
use std::collections::{BTreeMap, HashMap};

pub type Stats = BTreeMap<String, f64>;

// HP or shield gained in a fight is tracked in `healed` (the pet planner counts it as effective HP, scripts\pet_model.py _count_healing:
// a property setter that adds every increase). Same rule here: only a write that raises the value counts, by the difference.
#[macro_export] macro_rules! set_hp { ($u:expr, $v:expr) => {{ let nv = $v; if nv > $u.hp { $u.healed += nv - $u.hp; } $u.hp = nv; }} }
#[macro_export] macro_rules! set_sh { ($u:expr, $v:expr) => {{ let nv = $v; if nv > $u.shield { $u.healed += nv - $u.shield; } $u.shield = nv; }} }

// ------------------------------------------------------------------ Python's random.Random (MT19937)
#[derive(Clone)]
pub struct PyRandom { mt: [u32; 624], index: usize }

impl PyRandom {
    pub fn from_state(state: &[f64]) -> PyRandom {
        let mut mt = [0u32; 624];
        for i in 0..624 { mt[i] = state[i] as u32; }
        PyRandom { mt, index: state[624] as usize }
    }
    /// random.Random(seed) for a non-negative int below 2**32 (init_by_array with one key word)
    pub fn seeded(seed: u32) -> PyRandom {
        let mut mt = [0u32; 624];
        mt[0] = 19650218;
        for i in 1..624 {
            let p = mt[i - 1] ^ (mt[i - 1] >> 30);
            mt[i] = 1812433253u32.wrapping_mul(p).wrapping_add(i as u32);
        }
        let (mut i, mut j) = (1usize, 0usize);
        let key = [seed];
        for _ in 0..624 {
            let p = mt[i - 1] ^ (mt[i - 1] >> 30);
            mt[i] = (mt[i] ^ p.wrapping_mul(1664525)).wrapping_add(key[j]).wrapping_add(j as u32);
            i += 1; j += 1;
            if i >= 624 { mt[0] = mt[623]; i = 1; }
            if j >= 1 { j = 0; }
        }
        for _ in 0..623 {
            let p = mt[i - 1] ^ (mt[i - 1] >> 30);
            mt[i] = (mt[i] ^ p.wrapping_mul(1566083941)).wrapping_sub(i as u32);
            i += 1;
            if i >= 624 { mt[0] = mt[623]; i = 1; }
        }
        mt[0] = 0x80000000;
        PyRandom { mt, index: 624 }
    }
    fn uint32(&mut self) -> u32 {
        const N: usize = 624; const M: usize = 397;
        if self.index >= N {
            let mt = &mut self.mt;
            let mag = |y: u32| if y & 1 != 0 { 0x9908b0dfu32 } else { 0 };
            let mut kk = 0;
            while kk < N - M {
                let y = (mt[kk] & 0x80000000) | (mt[kk + 1] & 0x7fffffff);
                mt[kk] = mt[kk + M] ^ (y >> 1) ^ mag(y); kk += 1;
            }
            while kk < N - 1 {
                let y = (mt[kk] & 0x80000000) | (mt[kk + 1] & 0x7fffffff);
                mt[kk] = mt[kk + M - N] ^ (y >> 1) ^ mag(y); kk += 1;
            }
            let y = (mt[N - 1] & 0x80000000) | (mt[0] & 0x7fffffff);
            mt[N - 1] = mt[M - 1] ^ (y >> 1) ^ mag(y);
            self.index = 0;
        }
        let mut y = self.mt[self.index]; self.index += 1;
        y ^= y >> 11; y ^= (y << 7) & 0x9d2c5680; y ^= (y << 15) & 0xefc60000; y ^= y >> 18;
        y
    }
    pub fn random(&mut self) -> f64 {
        let a = (self.uint32() >> 5) as f64; let b = (self.uint32() >> 6) as f64;
        (a * 67108864.0 + b) * (1.0 / 9007199254740992.0)
    }
    fn getrandbits(&mut self, k: u32) -> u32 { if k == 0 { 0 } else { self.uint32() >> (32 - k) } }
    fn randbelow(&mut self, n: usize) -> usize {
        let k = 32 - (n as u32).leading_zeros();
        let mut r = self.getrandbits(k) as usize;
        while r >= n { r = self.getrandbits(k) as usize; }
        r
    }
    pub fn shuffle<T>(&mut self, x: &mut [T]) {
        let mut i = x.len();
        while i > 1 { i -= 1; let j = self.randbelow(i + 1); x.swap(i, j); }
    }
}

// ------------------------------------------------------------------ rules and data shapes
/// Set by the parity tools only: the Python recordings predate the monsters' damage cuts and element passives, so
/// the comparison leaves both out. Everything else runs with them.
pub static RECORDED_RULES: std::sync::atomic::AtomicBool = std::sync::atomic::AtomicBool::new(false);
pub(crate) fn recorded() -> bool { RECORDED_RULES.load(std::sync::atomic::Ordering::Relaxed) }

#[derive(Clone)]
pub struct Rules {
    pub fixed_limit: f64, pub min_crit: f64, pub min_block: f64, pub pvp_gap: f64,
    pub elements: Vec<String>, pub level_offset: Vec<(i64, f64)>, pub level_offset_max: f64,
    pub player_rank_scale: f64, pub ready_at_start: Vec<i64>,
    /// power-gap damage multiplier [your side, monsters] (region_sim.GAP)
    pub gap: Option<[f64; 2]>,
    /// where the damage comes from (explain): counts hits per cast and the HP each cast removes
    /// pet planner patch (scripts\pet_model.py _fix_sage_ally_heal): the pet's ally trigger also fires after an ally heal cast
    pub sage_pet_trigger: bool,
    pub low_hp_once: bool,
    /// entrance_sim sensitivity run: monsters cast only their first ready skill each turn
    pub mon_one_skill: bool,
    pub arena: bool,
    pub arena_turn: std::cell::Cell<f64>,
    pub fantasia_rank_scale: std::cell::Cell<f64>,
    pub trace: Option<std::rc::Rc<std::cell::RefCell<Trace>>>,
}
#[derive(Default)]
pub struct Trace { pub now: Option<i64>, pub rows: Vec<(i64, TraceRow)> }
#[derive(Default, Clone, Copy)]
pub struct TraceRow { pub casts: f64, pub hits: f64, pub removed: f64, pub procs: f64 }
impl Trace {
    pub fn row(&mut self, sid: i64) -> &mut TraceRow {
        if let Some(i) = self.rows.iter().position(|r| r.0 == sid) { return &mut self.rows[i].1; }
        self.rows.push((sid, TraceRow::default())); &mut self.rows.last_mut().unwrap().1
    }
    fn removed_sum(&self) -> f64 { let mut t = 0.0; for r in &self.rows { t += r.1.removed; } t }
}
fn hp_sum(units: &[Unit], es: &[usize]) -> f64 { let mut t = 0.0; for &e in es { t += units[e].hp.max(0.0); } t }
impl Rules {
    pub fn from_json(j: &Json) -> Rules {
        let lo: Vec<(i64, f64)> = j.get("LEVEL_OFFSET").arr().iter().map(|p| (p.arr()[0].f() as i64, p.arr()[1].f())).collect();
        let mx = lo.iter().fold(f64::NEG_INFINITY, |m, p| m.max(p.1));
        Rules {
            fixed_limit: j.get("FIXED_LIMIT").f(), min_crit: j.get("MIN_CRIT").f(), min_block: j.get("MIN_BLOCK").f(),
            pvp_gap: j.get("PVP_GAP").f(),
            elements: j.get("ELEMENTS").arr().iter().map(|e| e.s().to_string()).collect(),
            level_offset: lo, level_offset_max: mx, player_rank_scale: j.get("PLAYER_RANK_SCALE").f(),
            ready_at_start: j.get("READY_AT_START").arr().iter().map(|e| e.f() as i64).collect(), gap: None, sage_pet_trigger: false, low_hp_once: false, mon_one_skill: false, arena: false, arena_turn: std::cell::Cell::new(0.0), fantasia_rank_scale: std::cell::Cell::new(0.0), trace: None,
        }
    }
}

#[derive(Clone, Debug, Default)]
pub struct Skill {
    pub id: i64, pub el: String, pub hits: Vec<(f64, f64)>, pub area: f64, pub falloff: f64, pub cd: f64, pub ctrl: f64,
    pub each: bool, pub bounce: bool, pub ready: bool,
    pub summon: Option<(Summon, f64)>,
    pub heal: Option<(f64, f64)>,                 // _heal (frac of MaxHp, fixed) worked out by the exporter
    pub shield: Option<(String, f64)>,
    pub selfbuff: Option<(f64, Vec<(String, f64)>)>,
    pub amp: Option<f64>, pub ally_heal: Option<(f64, f64)>,
    pub prebuff: bool, pub prebuff_amount: Option<(f64, f64)>, pub bless: Option<(f64, f64, f64)>,
}
#[derive(Clone, Debug)]
pub enum Summon { Plain(f64), Own([f64; 5]) }

fn pair(j: &Json) -> (f64, f64) { let a = j.arr(); (a[0].f(), a[1].f()) }
impl Skill {
    pub fn from_json(j: &Json) -> Skill {
        let mut s = Skill { id: j.get("id").f() as i64, el: j.get("el").s().to_string(), area: j.get("area").f(), falloff: j.get("falloff").f(),
            cd: j.get("cd").f(), ctrl: j.get("ctrl").f(), each: j.get("each").b(), bounce: j.get("bounce").b(), ready: j.get("ready").b(), ..Default::default() };
        s.hits = j.get("hits").arr().iter().map(pair).collect();
        if j.has("summon") {
            let a = j.get("summon").arr();
            let sm = match &a[0] { Json::Arr(v) => Summon::Own([v[0].f(), v[1].f(), v[2].f(), v[3].f(), v[4].f()]), x => Summon::Plain(x.f()) };
            s.summon = Some((sm, a[1].f()));
        }
        if j.has("_heal") { s.heal = Some(pair(j.get("_heal"))); } else if j.has("heal") { s.heal = Some((0.0, 0.0)); }
        if j.has("shield") { let a = j.get("shield").arr(); s.shield = Some((a[0].s().to_string(), a[1].f())); }
        if j.has("selfbuff") {
            let b = j.get("selfbuff");
            s.selfbuff = Some((b.get("turns").f(), b.get("stats").obj().iter().map(|(k, v)| (k.clone(), v.f())).collect()));
        }
        if j.has("amp") { s.amp = Some(j.get("amp").f()); }
        if j.has("ally_heal") { s.ally_heal = Some(pair(j.get("ally_heal"))); }
        s.prebuff = j.has("prebuff");
        if j.has("bless") { let a = j.get("bless").arr(); s.bless = Some((a[0].f(), a[1].f(), a[2].f())); }
        s
    }
}

#[derive(Clone, Debug, Default)]
pub struct Procs {
    pub proc: Vec<(String, f64, f64, Option<Vec<String>>)>,
    pub burn: Option<(f64, f64)>, pub dot: Option<(f64, f64)>, pub lifesteal: f64, pub counter: Option<(f64, f64)>,
    pub block: f64, pub shield0: f64, pub cheat_death: bool,
}
impl Procs {
    pub fn from_json(j: &Json) -> Procs {
        let mut p = Procs::default();
        for x in j.get("proc").arr() {
            let a = x.arr();
            let only = if a[3].is_null() { None } else { Some(a[3].arr().iter().map(|e| e.s().to_string()).collect()) };
            p.proc.push((a[0].s().to_string(), a[1].f(), a[2].f(), only));
        }
        if j.has("burn") { p.burn = Some(pair(j.get("burn"))); }
        if j.has("dot") { p.dot = Some(pair(j.get("dot"))); }
        p.lifesteal = j.get("lifesteal").f();
        if j.has("counter") { p.counter = Some(pair(j.get("counter"))); }
        p.block = j.get("block").f(); p.shield0 = j.get("shield0").f(); p.cheat_death = j.get("cheat_death").b();
        p
    }
}

#[derive(Clone, Debug, Default)]
pub struct Pet {
    pub skill: i64, pub on: String, pub el: String, pub area: f64, pub hit: (f64, f64),
    pub limit: Option<(f64, f64)>, pub large: f64, pub weaken: Option<(f64, f64)>,
    pub heal: (f64, f64), pub below: f64, pub step: f64, pub max: f64, pub amount: Vec<(f64, f64)>,
    pub buff: Vec<(String, (f64, f64))>, pub stacks: f64, pub shield_amount: (f64, f64),
    pub fx: Option<Fx>,
}
/// Planner effects of the skill-less pets and Guardian Angel (notes\pets.md PT047; reference scripts\pet_model.py pet_fx_*). Stat lists are raw status props.
#[derive(Clone, Debug, Default)]
pub struct Fx {
    pub cd_cut: f64, pub guardian: Option<(i64, f64, Vec<(String, f64)>)>, pub timed: Option<(Vec<(String, f64)>, f64)>,
    pub sleep: Option<(Vec<(String, f64)>, Vec<(String, f64)>, i64)>, pub gleam: Option<(Vec<(String, f64)>, i64)>,
    pub xfx: Option<Xfx>,
}
/// Extra effects of damage pets (PT049). defdown = (cut per stack, turns, max stacks, base chance); quack = (attack cut, DEF cut, base chance);
/// grow = (growth per stack, max stacks); boost = (status stats, stack count that triggers it); heal = (fraction of max HP, flat).
#[derive(Clone, Debug, Default)]
pub struct Xfx {
    pub defdown: Option<(f64, f64, usize, f64)>, pub quack: Option<(f64, f64, f64)>, pub grow: Option<(f64, i64)>,
    pub boost: Option<(Vec<(String, f64)>, i64)>, pub heal: Option<(f64, f64)>,
}
impl Pet {
    pub fn from_json(j: &Json) -> Option<Pet> {
        if j.is_null() { return None; }
        let opt = |k: &str| if j.has(k) { Some(pair(j.get(k))) } else { None };
        Some(Pet {
            skill: j.get("skill").f() as i64, on: j.get("on").s().to_string(), el: j.get("el").s().to_string(), area: j.get("area").f(),
            hit: opt("hit").unwrap_or((0.0, 0.0)), limit: opt("limit"), large: j.get("large").f(), weaken: opt("weaken"),
            heal: opt("heal").unwrap_or((0.0, 0.0)), below: j.get("below").f(), step: j.get("step").f(), max: j.get("max").f(),
            amount: j.get("amount").arr().iter().map(pair).collect(),
            buff: j.get("buff").obj().iter().map(|(k, v)| (k.clone(), if let Json::Arr(_) = v { pair(v) } else { (0.0, 0.0) })).collect(),
            stacks: j.get("stacks").f(), shield_amount: opt("shield_amount").unwrap_or((0.0, 0.0)), fx: None,
        })
    }
}

#[derive(Clone, Debug)]
pub struct Unit {
    pub s: Stats, pub skills: Vec<Skill>, pub level: f64, pub side: i64, pub player: bool, pub procs: Procs, pub heal_scale: f64,
    pub max: f64, pub hp: f64, pub rank_scale: f64, pub shield: f64,
    pub cd: HashMap<i64, f64>, pub skip: bool, pub ctrl_acc: f64, pub ctrl_p: f64, pub summons: Vec<Summon>, pub cheat: bool,
    pub interval: f64, pub t: f64, pub dealt: f64, pub taken: f64, pub pet: Option<Pet>,
    /// Turns this unit has taken, over every wave (the fight round is their average).
    pub acted: f64,
    pub turns: i64, pub casts: i64, pub stacks: f64, pub pet_shields: f64, pub uses: HashMap<i64, i64>,
    pub buffs: Vec<(f64, Vec<(String, f64)>)>, pub weak: f64, pub hp_lost: f64, pub amp: f64, pub bless: Option<(f64, f64)>,
    pub pet_step: Option<f64>, pub healed: f64, pub blessed: bool, pub name: String,
    pub sleep_n: i64, pub sleep_add: Vec<Vec<(String, f64)>>, pub gleam_n: i64,
    pub debuffs: Vec<(f64, f64)>, pub defcut: f64, pub gf: i64, pub ga_end: bool, pub clear: i64, pub elm: [f64; 6],
}

fn g(m: &Stats, k: &str) -> f64 { *m.get(k).unwrap_or(&0.0) }
/// JS `a.BaseX` (undefined -> NaN): exporters always provide the Base* keys
fn gb(m: &Stats, k: &str) -> f64 { *m.get(k).unwrap_or(&f64::NAN) }

impl Unit {
    pub fn new(r: &Rules, mut stats: Stats, mut skills: Vec<Skill>, level: f64, side: i64, player: bool, procs: Procs, heal_scale: f64) -> Unit {
        let cd_red = g(&stats, "_suit_cd_red");
        if cd_red > 0.0 {
            if let Some(idx) = skills.iter().enumerate().filter(|(_, s)| s.cd > 0.0).max_by(|a, b| a.1.cd.partial_cmp(&b.1.cd).unwrap_or(std::cmp::Ordering::Equal)).map(|(i, _)| i) {
                skills[idx].cd = (skills[idx].cd - cd_red).max(0.0);
            }
        }
        let mut cd = HashMap::new();
        for s in &skills { if s.cd != 0.0 && !r.ready_at_start.contains(&s.id) && !s.ready { cd.insert(s.id, s.cd + 1.0); } }
        let interval = 100000.0 / stats.get("Speed").copied().unwrap_or(f64::NAN).max(1.0).sqrt();
        let max = g(&stats, "MaxHp");
        let rank_scale = stats.get("RankScale").copied().unwrap_or(r.player_rank_scale);
        let shield0 = max * (procs.shield0 + g(&stats, "_suit_shield0"));
        let cheat0 = procs.cheat_death || g(&stats, "_suit_cheat") > 0.0;
        let mut u = Unit { shield: shield0, cheat: cheat0, rank_scale, max, hp: max,
            s: stats, skills, level, side, player, procs, heal_scale, cd, skip: false, ctrl_acc: 0.0, ctrl_p: 0.0, summons: vec![],
            interval, t: interval, dealt: 0.0, taken: 0.0, pet: None, turns: 0, acted: 0.0, casts: 0, stacks: 0.0, pet_shields: 0.0, uses: HashMap::new(),
            buffs: vec![], weak: 0.0, hp_lost: 0.0, amp: 1.0, bless: None, pet_step: None, healed: 0.0, blessed: false, name: String::new(), sleep_n: 0, sleep_add: vec![], gleam_n: 0, debuffs: vec![], defcut: 0.0, gf: 0, ga_end: false, clear: 0, elm: [1.0; 6] };
        // monster element passives (T: FightStatusDamageElement), damage taken per attacking element
        for (i, e) in r.elements.iter().enumerate().take(5) { if let Some(v) = u.s.get(&format!("Taken:{e}")).filter(|_| !recorded()) { u.elm[i] = *v; } }
        let sk = u.skills.clone();
        for s in &sk {
            if let (Some((frac, flat, turns)), true) = (s.bless, player) {
                let bonus = u.max * frac + flat; set_sh!(u, u.shield + bonus); u.bless = Some((turns, bonus));
            }
        }
        u
    }
    /// A unit from a recorded state (battle recordings, engine\test\cases.json)
    pub fn from_state(r: &Rules, j: &Json) -> Unit {
        let skills: Vec<Skill> = j.get("skills").arr().iter().map(Skill::from_json).collect();
        let mut u = Unit::new(r, j.get("s").bmap(), skills, j.get("level").f(), j.get("side").f() as i64, j.get("player").b(),
            Procs::from_json(j.get("procs")), j.get("heal_scale").f());
        u.hp = j.get("hp").f(); u.max = j.get("max").f(); u.rank_scale = j.get("rank_scale").f(); u.shield = j.get("shield").f();
        u.t = j.get("t").f(); u.interval = j.get("interval").f();
        u.cd = j.get("cd").obj().iter().map(|(k, v)| (k.parse().unwrap(), v.f())).collect();
        u.pet = Pet::from_json(j.get("pet"));
        u
    }
}

// ------------------------------------------------------------------ combat
struct Who<'a> { s: &'a Stats, level: f64, player: bool, rank_scale: f64, defcut: f64, elm: [f64; 6] }
fn who(u: &Unit) -> Who<'_> { Who { s: &u.s, level: u.level, player: u.player, rank_scale: u.rank_scale, defcut: u.defcut, elm: u.elm } }

/// x**n for a small non-negative integer n, correctly rounded (double-double product), so native and WASM agree with
/// Python's and V8's pow to the last bit (powi differs between targets).
fn pow_int(x: f64, n: i32) -> f64 {
    if n == 0 { return 1.0; }
    let (mut hi, mut lo) = (x, 0.0f64);
    for _ in 1..n {
        let p = hi * x;
        let e = hi.mul_add(x, -p);
        let l = lo * x + e;
        hi = p + l;
        lo = l - (hi - p);
    }
    hi + lo
}

type Rng<'a> = Option<&'a mut PyRandom>;

fn arena_dmg_mult(r: &Rules) -> f64 {
    if !r.arena { return 1.0; }
    let t = r.arena_turn.get();
    0.20 * if t >= 12.0 { 1.0 + 0.10 * (t - 11.0) } else { 1.0 }
}
fn arena_heal_mult(r: &Rules) -> f64 {
    if !r.arena { return 1.0; }
    let t = r.arena_turn.get();
    if t >= 12.0 { (1.0 - 0.20 * (t - 11.0)).max(0.0) } else { 1.0 }
}

fn hit_damage(r: &Rules, a: &Who, d: &Who, frac: f64, fixed: f64, el: &str, pvp: bool, rng: &mut Rng, block_bonus: f64) -> (f64, f64) {
    if let Some(t) = &r.trace { if a.player { let mut t = t.borrow_mut(); if let Some(now) = t.now { let row = t.row(now); if rng.is_some() { row.hits += 1.0; } else { row.procs += 1.0; } } } }
    let mut out = hit_damage0(r, a, d, frac, fixed, el, pvp, rng, block_bonus);
    if let Some(gap) = r.gap { out.0 *= gap[if a.player { 0 } else { 1 }]; }
    if a.player && r.fantasia_rank_scale.get() != 0.0 { out.0 *= 1.0 + r.fantasia_rank_scale.get(); }
    out.0 *= arena_dmg_mult(r);
    out
}
/// (the mark on a monster, the relic stat that hits it harder), TbMonsterSpecialPropTypeInfo's stats.
const WEAK: [(&str, &str); 4] = [("Weak:MonsterSpecialProp1", "MonsterSpecialProp1"), ("Weak:MonsterSpecialProp2", "MonsterSpecialProp2"),
    ("Weak:MonsterSpecialProp3", "MonsterSpecialProp3"), ("Weak:MonsterSpecialProp4", "MonsterSpecialProp4")];

fn hit_damage0(r: &Rules, a: &Who, d: &Who, frac: f64, fixed: f64, el: &str, pvp: bool, rng: &mut Rng, block_bonus: f64) -> (f64, f64) {
    let (aa, dd) = (a.s, d.s);
    let atk = gb(aa, "Attack"); let deff = gb(dd, "Defence") * (1.0 - d.defcut);      // DEF cut on the target (PT049: Nyxarchon, Chomusuke, Quacked)
    // monsters' two cuts to damage from the player's side (T: BattleFormulaHandler): the first on the ratio and flat
    // parts, not on the skill's fixed part; the second on the whole. Both are 0 up to about Elite.
    let (cut1, cut2) = if a.player && !pvp && !recorded() { ((1.0 + g(dd, "PlayerSkillDmgReduceScale")).max(1.0), (1.0 + g(dd, "ProSkillDmgReduceScale")).max(1.0)) } else { (1.0, 1.0) };
    let mut n = (atk * frac / cut1 + fixed) * atk / (atk + deff);
    let crit_p = (1.0f64).min((0.0f64).max(0.05 + g(aa, "CritRatePercent") + g(aa, "CritRatePercentValue") / gb(aa, "BaseCritRatePercentValue")
        - g(dd, "CritAvoidPercent") - g(dd, "CritAvoidPercentValue") / gb(dd, "BaseCritAvoidPercentValue")));
    let block_p = (1.0f64).min((0.0f64).max(g(dd, "BlockPercent") + block_bonus + g(dd, "BlockPercentValue") / gb(dd, "BaseBlockPercentValue")
        - g(aa, "BlockAvoidPercent") - g(aa, "BlockAvoidPercentValue") / gb(aa, "BaseBlockAvoidPercentValue")));
    let flat = g(aa, "DmgAdd") + g(aa, "FixedStatusDmgAdd") - g(dd, "DmgReduce") - g(dd, "FixedStatusDmgReduce");
    n += (-r.fixed_limit * n).max(flat * frac / cut1);
    n /= cut2;
    let (add_, red, ma, mr);
    if el == "None" {
        let mut sa = 0.0; let mut sr = 0.0;
        for e in &r.elements { sa += g(aa, &format!("{}DamageAdd", e)); }
        for e in &r.elements { sr += g(dd, &format!("{}DamageReduce", e)); }
        add_ = sa / 5.0 / gb(dd, "BaseElementReduce");
        red = sr / 5.0 / gb(aa, "BaseElementAdd");
        ma = (0.0f64).max(g(aa, "KongFuMaster") / gb(dd, "BaseKongFuResistance"));
        mr = (0.0f64).max(g(dd, "KongFuResistance") / gb(aa, "BaseKongFuMaster"));
    } else {
        add_ = g(aa, &format!("{}DamageAdd", el)) / gb(dd, "BaseElementReduce");
        red = g(dd, &format!("{}DamageReduce", el)) / gb(aa, "BaseElementAdd");
        ma = (0.0f64).max(g(aa, "ElementMaster") / gb(dd, "BaseElementResistance"));
        mr = (0.0f64).max(g(dd, "ElementResistance") / gb(aa, "BaseElementMaster"));
    }
    n *= (1.0 + add_ + ma) / (1.0 + red + mr);
    let mut scale_a = g(aa, if d.player { "PlayerDmgAddScale" } else { "MonsterDmgAddScale" });
    // a relic against this very monster adds to the same term (T: BattleFormulaHandler.GetMonsterDmgAddSpecialProp)
    if !d.player { for (mark, stat) in WEAK { if g(dd, mark) > 0.0 { scale_a += g(aa, stat); } } }
    let scale_d = g(dd, if a.player { "PlayerDmgReduceScale" } else { "MonsterDmgReduceScale" });
    n *= (1.0 + g(aa, "DmgAddPercent") + scale_a) / (0.1f64).max(1.0 + g(dd, "DmgReducePercent") + scale_d);
    n *= (1.0 + g(aa, "StatusDmgAddPer")) / (0.1f64).max(1.0 + g(dd, "StatusDmgReducePer"));   // planner pets (PT047); 1/1 when absent
    if !pvp {
        let diff = a.level - d.level;
        let key = diff.abs() as i64;
        let k = 1.0 + r.level_offset.iter().find(|p| p.0 == key).map(|p| p.1).unwrap_or(r.level_offset_max);
        n = if diff > 0.0 { n * k } else { n / k };
        let gap = a.rank_scale - d.rank_scale;
        n = if gap > 0.0 { n * (1.0 + gap) } else { n / (1.0 - gap) };
    } else { n *= 1.0 + r.pvp_gap; }
    let cm = r.min_crit.max(1.0 + g(aa, "CritPowerPercent") - g(dd, "CritAvoidPercent"));
    let bm = r.min_block.max(1.0 + g(dd, "BlockValuePercent") - g(aa, "BlockAvoidPercent"));
    let el_idx = r.elements.iter().position(|e| e == el).unwrap_or(5);
    let elm_mult = d.elm[el_idx];
    match rng {
        None => (n * elm_mult * (block_p / bm + (1.0 - block_p) * (1.0 + crit_p * (cm - 1.0))), block_p),
        Some(rg) => {
            if rg.random() <= block_p { return (n * elm_mult / bm, 1.0); }
            (n * elm_mult * if rg.random() <= crit_p { cm } else { 1.0 }, 0.0)
        }
    }
}

fn chance(rng: &mut Rng, p: f64) -> f64 { match rng { None => p, Some(r) => if r.random() < p { 1.0 } else { 0.0 } } }

fn effect_chance(a: &Unit, d: &Unit, base: f64) -> f64 {
    (1.0f64).min(base * (1.0 + g(&a.s, "EffectRate") / gb(&a.s, "BaseEffectRate"))
        / (0.1f64).max(1.0 + g(&d.s, "EffectDodge") / gb(&d.s, "BaseEffectDodge")))
}

fn hurt(u: &mut Unit, dmg: f64) {
    let soak = u.shield.min(dmg);
    u.shield -= soak;
    u.hp -= dmg - soak;
    u.taken += dmg;
    if let Some(p) = &u.pet {
        if p.on == "hurt" {
            u.hp_lost += dmg - soak;
            while u.pet_shields < p.max && u.hp_lost >= p.step * u.max * (u.pet_shields + 1.0) {
                let (frac, flat) = p.amount[0];
                u.pet_shields += 1.0;
                set_sh!(u, u.shield + (g(&u.s, "Defence") * frac + flat) * u.heal_scale);
            }
        }
    }
    if u.hp <= 0.0 && u.cheat {
        u.cheat = false;
        let ch_heal = g(&u.s, "_suit_cheat_heal");
        let target_hp = if ch_heal > 0.0 { u.max * ch_heal } else { u.max * 0.25 };
        set_hp!(u, target_hp);
    }
    if u.hp > 0.0 && u.hp < u.max * 0.5 {
        let sp = g(&u.s, "_suit_spoils");
        if sp > 0.0 {
            *u.s.entry("SuckHpByDamage".to_string()).or_insert(0.0) += sp;
            u.s.insert("_suit_spoils".to_string(), 0.0);
        }
    }
    if u.hp <= 0.0 { pet_fx_lethal(u); }
}

fn add_stats(u: &mut Unit, stats: &[(String, f64)], sign: f64) {
    for (p, v) in stats { let e = u.s.entry(p.clone()).or_insert(0.0); *e = *e + v * sign; }
}

fn pick(units: &[Unit], ui: usize, enemies: &[usize], allies: &[usize]) -> Vec<usize> {
    let u = &units[ui];
    let value = |s: &Skill| -> f64 {
        if s.heal.is_some() { return if u.hp < 0.65 * u.max { 1e9 } else { -1.0 }; }
        if s.ally_heal.is_some() {
            return if std::iter::once(&ui).chain(allies.iter()).any(|&a| units[a].hp > 0.0 && units[a].hp < 0.65 * units[a].max) { 1e9 } else { -1.0 };
        }
        if s.prebuff || s.bless.is_some() { return -1.0; }
        if s.amp.is_some() { return if u.amp == 1.0 { 5.5e6 } else { -1.0 }; }
        if s.selfbuff.is_some() { return 5e6; }
        if s.shield.is_some() { return if u.shield <= 0.0 { 1e8 } else { -1.0 }; }
        if s.summon.is_some() { return if u.summons.is_empty() { 1e7 } else { -1.0 }; }
        let n = s.area.min(enemies.len() as f64);
        let mut sum = 0.0;
        for h in &s.hits { sum += h.0; }
        sum * if s.each || s.hits.len() == 1 { n } else { 1.0 + 0.5 * (n - 1.0) }
    };
    let mut ready: Vec<(f64, usize)> = vec![];
    for (i, s) in u.skills.iter().enumerate() {
        if u.cd.get(&s.id).copied().unwrap_or(0.0) <= 0.0 {
            let v = value(s);
            if v > 0.0 { ready.push((v, i)); }
        }
    }
    ready.sort_by(|a, b| b.0.partial_cmp(&a.0).unwrap());   // stable, like Python's sorted(reverse=True)
    ready.into_iter().map(|x| x.1).collect()
}

fn heal_by(r: &Rules, u: &mut Unit, amount: f64) { set_hp!(u, u.max.min(u.hp + amount * (1.0 + g(&u.s, "CureAddPercent")) * u.heal_scale * arena_heal_mult(r))); }

fn pet_trigger(r: &Rules, units: &mut [Unit], ui: usize, hit: Option<&[usize]>, enemies: &[usize], pvp: bool, rng: &mut Rng) {
    let pet = match &units[ui].pet { Some(p) => p.clone(), None => return };
    let hit = match hit {
        None => {
            if pet.on == "ally" { let u = &mut units[ui]; let a = u.max * pet.heal.0 + pet.heal.1; heal_by(r, u, a); }
            return;
        }
        Some(h) => h,
    };
    if pet.on != "damage" || hit.is_empty() { return; }
    if let Some((times, window)) = pet.limit {
        let u = &mut units[ui];
        let key = ((u.turns - 1) as f64 / window).floor() as i64;
        let used = u.uses.get(&key).copied().unwrap_or(0);
        if used as f64 >= times { return; }
        u.uses.insert(key, used + 1);
    }
    let mut order: Vec<usize> = enemies.iter().copied().filter(|t| hit.contains(t)).collect();
    order.extend(enemies.iter().copied().filter(|t| !hit.contains(t)));
    let n = (pet.area.max(0.0) as usize).min(order.len());
    for &t in &order[..n] {
        let mut dmg = hit_damage(r, &who(&units[ui]), &who(&units[t]), pet.hit.0, pet.hit.1, &pet.el, pvp, rng, 0.0).0 * pet_fx_grow(&units[ui]) * if r.arena { 3.0 } else { 1.0 };
        if pet.large != 0.0 && g(&units[t].s, "Resilience") != 0.0 { dmg *= 1.0 + pet.large; }
        hurt(&mut units[t], dmg);
        units[ui].dealt += dmg;
    }
    if let Some(x) = pet.fx.as_ref().and_then(|f| f.xfx.clone()) {      // extra effects (PT049), expected values when rng is None
        for &t in &order[..n] {
            for key in 0..2 {
                let base = match key { 0 => x.defdown.map(|d| d.3), _ => x.quack.map(|q| q.2) };
                let base = match base { Some(b) => b, None => continue };
                let p = effect_chance(&units[ui], &units[t], base) * if r.arena { 0.3334 } else { 1.0 };
                if let Some(rg) = rng.as_mut() { if rg.random() >= p { continue; } }
                let w = if rng.is_some() { 1.0 } else { p };
                if key == 0 { let (per, turns, mx, _) = x.defdown.unwrap(); fx_debuff(&mut units[t], turns, per, w, Some(mx)); }
                else { let (atk, dfn, _) = x.quack.unwrap(); let tw = units[t].weak; units[t].weak = tw.max(w * atk); fx_debuff(&mut units[t], 1.0, dfn, w, None); }
            }
        }
        if let Some((_, _)) = x.grow {
            units[ui].gf += 1;
            if let Some((st, n4)) = &x.boost { if units[ui].gf == *n4 { let r = fx_resolve(&units[ui], st); add_stats(&mut units[ui], &r, 1.0); } }
        }
        if let Some((frac, flat)) = x.heal { let u = &mut units[ui]; let a = u.max * frac + flat; heal_by(r, u, a); }
    }
    if let Some((base, cut)) = pet.weaken {
        let p = effect_chance(&units[ui], &units[order[0]], base);
        match rng {
            None => { let w = &mut units[order[0]].weak; *w = w.max(p * cut); }
            Some(rg) => if rg.random() < p { units[order[0]].weak = cut; },
        }
    }
}

fn act(r: &Rules, units: &mut [Unit], ui: usize, enemies: &[usize], pvp: bool, rng: &mut Rng, allies: &[usize]) {
    for v in units[ui].cd.values_mut() { *v -= 1.0; }
    let mut chosen = pick(units, ui, enemies, allies);
    if r.mon_one_skill && !units[ui].player { chosen.truncate(1); }
    for si in chosen {
        let s = units[ui].skills[si].clone();
        if s.cd != 0.0 { units[ui].cd.insert(s.id, s.cd + 1.0); }
        if let Some((frac, flat)) = s.ally_heal {
            let mut t: Option<usize> = None;
            for &a in std::iter::once(&ui).chain(allies.iter()) {
                if units[a].hp > 0.0 && (t.is_none() || units[a].hp / units[a].max < units[t.unwrap()].hp / units[t.unwrap()].max) { t = Some(a); }
            }
            let amount = (units[ui].max * frac + flat) * (1.0 + g(&units[ui].s, "CureAddPercent")) * units[ui].heal_scale;
            let tt = &mut units[t.unwrap()];
            set_hp!(tt, tt.max.min(tt.hp + amount));
            if r.sage_pet_trigger { pet_trigger(r, units, ui, None, enemies, pvp, rng); pet_fx_nondmg(&mut units[ui]); }
            continue;
        }
        if let Some((turns, stats)) = &s.selfbuff {
            pet_fx_nondmg(&mut units[ui]);
            units[ui].buffs.push((*turns, stats.clone()));
            add_stats(&mut units[ui], stats, 1.0);
            continue;
        }
        if let Some(a) = s.amp { units[ui].amp = a; pet_fx_nondmg(&mut units[ui]); continue; }
        if s.heal.is_some() || s.shield.is_some() { pet_fx_nondmg(&mut units[ui]); }
        let hit = if r.trace.is_some() && units[ui].player {
            let tr = r.trace.as_ref().unwrap();
            tr.borrow_mut().now = Some(s.id);
            let before = hp_sum(units, enemies);
            let out = cast(r, units, ui, &s, enemies, pvp, rng);
            let mut t = tr.borrow_mut();
            let row = t.row(s.id); row.casts += 1.0; row.removed += before - hp_sum(units, enemies);
            t.now = None;
            out
        } else { cast(r, units, ui, &s, enemies, pvp, rng) };
        if s.summon.is_none() {
            let mania = g(&units[ui].s, "_suit_mania");
            if mania > 0.0 { *units[ui].s.entry("StatusDmgAddPer".to_string()).or_insert(0.0) += mania; }
            let keen = g(&units[ui].s, "_suit_keen_edge");
            if keen > 0.0 && hit.as_ref().map_or(false, |h| h.len() == 1) {
                let pr = chance(rng, 0.30);
                if pr > 0.0 { *units[ui].s.entry("StatusDmgAddPer".to_string()).or_insert(0.0) += keen * pr; }
            }
            let mast = g(&units[ui].s, "_suit_masterful");
            if mast > 0.0 && hit.is_some() {
                let pr = chance(rng, mast);
                if pr > 0.0 {
                    let _ = cast(r, units, ui, &s, enemies, pvp, rng);
                }
            }
            pet_trigger(r, units, ui, hit.as_deref(), enemies, pvp, rng);
        } else {
            let res = g(&units[ui].s, "_suit_resonance");
            if res > 0.0 && !units[ui].summons.is_empty() {
                *units[ui].s.entry("Attack".to_string()).or_insert(0.0) *= 1.0 + res;
                units[ui].s.insert("_suit_resonance".to_string(), 0.0);
            }
        }
    }
}

fn cast(r: &Rules, units: &mut [Unit], ui: usize, s: &Skill, enemies: &[usize], pvp: bool, rng: &mut Rng) -> Option<Vec<usize>> {
    if let Some((frac, fixed)) = s.heal {
        let u = &mut units[ui];
        set_hp!(u, u.max.min(u.hp + (u.max * frac + fixed) * (1.0 + g(&u.s, "CureAddPercent")) * u.heal_scale));
        return None;
    }
    if let Some((stat, k)) = &s.shield {
        let u = &mut units[ui];
        set_sh!(u, u.shield.max(g(&u.s, stat) * k * u.heal_scale));
        return None;
    }
    if let Some((sm, n)) = &s.summon {
        units[ui].summons = (0..*n as usize).map(|_| sm.clone()).collect();
        return None;
    }
    let mut order: Vec<usize> = enemies.to_vec();
    match rng {
        Some(rg) => rg.shuffle(&mut order),
        None => if !units[ui].player && order.len() > 1 {
            let k = (units[ui].casts as usize) % order.len();
            order.rotate_left(k);
        },
    }
    units[ui].casts += 1;
    let amp = units[ui].amp;
    units[ui].amp = 1.0;
    let nt = (s.area.min(order.len() as f64)).max(1.0) as usize;
    let targets: Vec<usize> = order[..nt.min(order.len())].to_vec();
    let mut seen: HashMap<usize, i32> = HashMap::new();
    let mut plan: Vec<(usize, (f64, f64))> = vec![];
    if s.each {
        for h in &s.hits { for &t in &targets { plan.push((t, *h)); } }
    } else if s.hits.len() > 1 {
        for (i, h) in s.hits.iter().enumerate() { plan.push((targets[i % targets.len()], *h)); }
    } else {
        for &t in &targets { plan.push((t, s.hits[0])); }
    }
    if s.bounce { plan.truncate(targets.len()); }
    let mut controlled: Vec<usize> = vec![];
    for (t, (frac, fixed)) in plan {
        let cnt = seen.get(&t).copied().unwrap_or(0);
        let k = pow_int(1.0 - s.falloff, cnt);
        seen.insert(t, cnt + 1);
        let tb = units[t].procs.block;
        let (mut dmg, blocked) = hit_damage(r, &who(&units[ui]), &who(&units[t]), frac, fixed, &s.el, pvp, rng, tb);
        let rep = g(&units[ui].s, "_suit_repression");
        if rep > 0.0 && (units[t].ctrl_p > 0.0 || units[t].skip) { dmg *= 1.0 + rep; }
        dmg *= k;
        dmg *= amp;
        let procs = units[ui].procs.proc.clone();
        for (el, p, mult, only) in &procs {
            if only.as_ref().map_or(true, |o| o.contains(&s.el)) {
                let pr = chance(rng, *p);
                if pr != 0.0 { dmg += pr * hit_damage(r, &who(&units[ui]), &who(&units[t]), *mult, 0.0, el, pvp, &mut None, 0.0).0; }
            }
        }
        hurt(&mut units[t], dmg);
        units[ui].dealt += dmg;
        let suck = g(&units[ui].s, "SuckHpByDamage");
        let ls = units[ui].procs.lifesteal;
        if ls != 0.0 || suck != 0.0 {
            let heal_amt = dmg * (ls + suck * arena_heal_mult(r));
            let u = &mut units[ui];
            set_hp!(u, u.max.min(u.hp + heal_amt));
        }
        if let Some((p, mult)) = units[t].procs.counter {
            if units[t].hp > 0.0 {
                let pr = chance(rng, p * if units[t].procs.block != 0.0 { blocked } else { 1.0 });
                if pr != 0.0 {
                    let back = pr * hit_damage(r, &who(&units[t]), &who(&units[ui]), mult, 0.0, "None", pvp, &mut None, 0.0).0;
                    hurt(&mut units[ui], back);
                    units[t].dealt += back;
                }
            }
        }
        if s.ctrl != 0.0 && !controlled.contains(&t) && g(&units[t].s, "Resilience") == 0.0 {
            controlled.push(t);
            let p = effect_chance(&units[ui], &units[t], s.ctrl) * if r.arena { 0.3334 } else { 1.0 };
            match rng {
                None => { let tt = &mut units[t]; tt.ctrl_p = 1.0 - (1.0 - tt.ctrl_p) * (1.0 - p); }
                Some(rg) => if rg.random() < p { units[t].skip = true; },
            }
        }
    }
    Some(targets)
}

const LOWHP_KEY: i64 = i64::MIN;
/// pet_model._resolve: a status's props as changes to the unit's stats (AttackScale/DefenceScale = x current stat, FixedAttack/FixedDefence = flat)
fn fx_resolve(u: &Unit, st: &[(String, f64)]) -> Vec<(String, f64)> {
    let mut out: Vec<(String, f64)> = vec![];
    let mut put = |k: String, v: f64| { if let Some(e) = out.iter_mut().find(|e| e.0 == k) { e.1 = e.1 + v; } else { out.push((k, 0.0 + v)); } };
    for (k, v) in st {
        if k == "AttackScale" || k == "DefenceScale" { let t = &k[..k.len() - 5]; put(t.to_string(), g(&u.s, t) * v); }
        else if k == "FixedAttack" || k == "FixedDefence" { put(k[5..].to_string(), *v); }
        else { put(k.clone(), *v); }
    }
    out
}
fn fx_of(u: &Unit) -> Option<Fx> { u.pet.as_ref().and_then(|p| p.fx.clone()) }
fn pet_fx_start(u: &mut Unit) {
    let fx = match fx_of(u) { Some(f) => f, None => return };
    if u.turns != 1 { return; }
    if fx.cd_cut != 0.0 { for v in u.cd.values_mut() { *v = (0.0f64).max(*v - fx.cd_cut); } }
    if let Some((st, turns)) = &fx.timed { let r = fx_resolve(u, st); u.buffs.push((*turns, r.clone())); add_stats(u, &r, 1.0); }
}
/// Guardian Angel ends (3 turns up, or used up by a lethal hit): restore its share of the lost HP, then Power Unsealed for the rest of the battle
fn pet_fx_ga_end(u: &mut Unit, fx: &Fx) {
    if u.ga_end { return; }
    u.ga_end = true;
    let (_, frac, stats) = fx.guardian.as_ref().unwrap();
    let nv = u.max.min(u.hp + frac * (u.max - u.hp)); set_hp!(u, nv);
    add_stats(u, stats, 1.0);
}
fn pet_fx_end(u: &mut Unit) {
    if !u.debuffs.is_empty() {          // an enemy's DEF cuts tick down at the end of its own turn
        for e in u.debuffs.iter_mut() { e.0 -= 1.0; }
        u.debuffs.retain(|e| e.0 > 0.0);
        let cuts: Vec<f64> = u.debuffs.iter().map(|e| e.1).collect();
        u.defcut = crate::game::py_sum(&cuts);
    }
    let fx = match fx_of(u) { Some(f) => f, None => return };
    if let Some((turn, _, _)) = &fx.guardian { if u.turns == *turn { pet_fx_ga_end(u, &fx); } }
    if let Some((s1, s2, n)) = &fx.sleep {
        if u.sleep_n < *n {
            let st = fx_resolve(u, s1); u.sleep_add.push(st.clone()); add_stats(u, &st, 1.0); u.sleep_n += 1;
            if u.sleep_n == *n {
                let all = u.sleep_add.clone();
                for t in &all { add_stats(u, t, -1.0); }
                let pava = fx_resolve(u, s2); add_stats(u, &pava, 1.0);
            }
        }
    }
}
/// A hit took you to 0 HP or less: Guardian Angel (3 turns, every lethal hit leaves 1 HP, assumed) or Clear Heart (once: 1 HP + 20% of the lost HP, action 30% sooner)
fn pet_fx_lethal(u: &mut Unit) {
    let fx = match fx_of(u) { Some(f) => f, None => return };
    if fx.guardian.is_some() && !u.ga_end { set_hp!(u, 1.0); pet_fx_ga_end(u, &fx); }
    else if u.clear == 1 { u.clear = 2; let nv = 1.0 + 0.2 * (u.max - 1.0); set_hp!(u, nv); u.t -= 0.3 * u.interval; }
}
fn pet_fx_grow(u: &Unit) -> f64 {
    match u.pet.as_ref().and_then(|p| p.fx.as_ref()).and_then(|f| f.xfx.as_ref()).and_then(|x| x.grow) {
        Some((per, mx)) => 1.0 + per * (u.gf.min(mx) as f64), None => 1.0 }
}
fn fx_debuff(t: &mut Unit, turns: f64, cut: f64, w: f64, mx: Option<usize>) {
    match mx {
        Some(m) if t.debuffs.len() >= m => {
            let mut k = 0; for i in 1..t.debuffs.len() { if t.debuffs[i].0 < t.debuffs[k].0 { k = i; } }
            t.debuffs[k].0 = turns;      // at the stack cap: the entry with fewest turns left is refreshed
        }
        _ => t.debuffs.push((turns, cut * w)),
    }
    let cuts: Vec<f64> = t.debuffs.iter().map(|e| e.1).collect();
    t.defcut = crate::game::py_sum(&cuts);
}
fn pet_fx_nondmg(u: &mut Unit) {
    let fx = match fx_of(u) { Some(f) => f, None => return };
    if let Some((st, n)) = &fx.gleam {
        if u.gleam_n < *n {
            let r = fx_resolve(u, st); add_stats(u, &r, 1.0); u.gleam_n += 1;
            if u.gleam_n == *n { u.clear = 1; }       // Clear Heart is armed: the first lethal hit leaves 1 HP (PT049)
        }
    }
}
fn turn_start(r: &Rules, u: &mut Unit) {
    pet_fx_start(u);
    if let Some(p) = &u.pet {
        if p.on == "low_hp" && u.hp < p.below * u.max {       // Emergency Aid heals every turn while below the threshold (PT047, user-confirmed)
            let a = u.max * p.heal.0 + p.heal.1;
            let pet_heal = a * (1.0 + g(&u.s, "CureAddPercent")) * u.heal_scale;
            set_hp!(u, u.max.min(u.hp + pet_heal));
        }
    }
}

fn turn_end(u: &mut Unit) {
    pet_fx_end(u);
    for i in 0..u.buffs.len() {
        u.buffs[i].0 -= 1.0;
        if u.buffs[i].0 <= 0.0 { let st = u.buffs[i].1.clone(); add_stats(u, &st, -1.0); }
    }
    u.buffs.retain(|b| b.0 > 0.0);
    if let Some(b) = &mut u.bless {
        b.0 -= 1.0;
        if b.0 <= 0.0 { let amt = b.1; u.shield = (0.0f64).max(u.shield - amt); u.bless = None; }
    }
    let pet = match &u.pet { Some(p) if p.on == "turn_end" => p.clone(), _ => return };
    if pet.skill == 16005 && u.stacks == 0.0 {
        u.stacks = 1.0;
        let add: Vec<(String, f64)> = pet.buff.iter().map(|(p, (f, fl))| (p.clone(), g(&u.s, p) * f + fl)).collect();
        add_stats(u, &add, 1.0);
        u.interval = 100000.0 / g(&u.s, "Speed").sqrt();
    } else if pet.skill == 16007 {
        let (frac, flat) = pet.buff.iter().find(|b| b.0 == "Defence").unwrap().1;
        if u.pet_step.is_none() { u.pet_step = Some(g(&u.s, "Defence") * frac + flat); }
        let step = u.pet_step.unwrap();
        u.stacks += 1.0;
        if u.stacks < pet.stacks { add_stats(u, &[("Defence".to_string(), step)], 1.0); }
        else {
            add_stats(u, &[("Defence".to_string(), step)], -(u.stacks - 1.0));
            u.stacks = 0.0;
            set_sh!(u, u.shield + (g(&u.s, "Defence") * pet.shield_amount.0 + pet.shield_amount.1) * u.heal_scale);
        }
    }
}

fn turn(r: &Rules, units: &mut [Unit], ui: usize, enemies: &[usize], pvp: bool, rng: &mut Rng, allies: &[usize]) {
    {
        let u = &mut units[ui];
        u.turns += 1;
        u.ctrl_acc = u.ctrl_acc + u.ctrl_p;
        u.ctrl_p = 0.0;
        if u.skip || u.ctrl_acc >= 1.0 {
            if u.ctrl_acc >= 1.0 { u.ctrl_acc -= 1.0; }
            u.skip = false; u.weak = 0.0;
            return;
        }
        turn_start(r, u);
    }
    let weak = units[ui].weak;
    units[ui].weak = 0.0;
    let mut cut = 0.0;
    if weak != 0.0 { cut = g(&units[ui].s, "Attack") * weak; add_stats(&mut units[ui], &[("Attack".to_string(), -cut)], 1.0); }
    act(r, units, ui, enemies, pvp, rng, allies);
    if weak != 0.0 { add_stats(&mut units[ui], &[("Attack".to_string(), cut)], 1.0); }
    turn_end(&mut units[ui]);
    if enemies.is_empty() { return; }
    let mut extra = 0.0;
    if !units[ui].summons.is_empty() {
        match units[ui].summons.pop().unwrap() {
            Summon::Own([single, aoe, area, w, atkm]) => {
                let mut s2 = units[ui].s.clone();
                let a = g(&s2, "Attack") * atkm;
                s2.insert("Attack".to_string(), a);
                let n = (area.min(enemies.len() as f64)) as usize;
                let (lvl, pl, rs) = (units[ui].level, units[ui].player, units[ui].rank_scale);
                let av = Who { s: &s2, level: lvl, player: pl, rank_scale: rs, defcut: 0.0, elm: [1.0; 6] };
                let d1 = hit_damage(r, &av, &who(&units[enemies[0]]), single, 0.0, "None", pvp, &mut None, 0.0).0 * (w * 0.5);
                hurt(&mut units[enemies[0]], d1);
                units[ui].dealt += d1;
                for &t in &enemies[..n] {
                    let d2 = hit_damage(r, &av, &who(&units[t]), aoe, 0.0, "None", pvp, &mut None, 0.0).0 * (w * 0.5);
                    hurt(&mut units[t], d2);
                    units[ui].dealt += d2;
                }
            }
            Summon::Plain(x) => extra += x,
        }
    }
    let dot = units[ui].procs.dot.is_some();
    for key in [units[ui].procs.burn, units[ui].procs.dot] {
        if let Some((p, mult)) = key { extra += p * mult * 2.0; }
    }
    if extra != 0.0 {
        let t = enemies[0];
        let dmg = hit_damage(r, &who(&units[ui]), &who(&units[t]), extra, 0.0, if dot { "Dark" } else { "Fire" }, pvp, &mut None, 0.0).0;
        hurt(&mut units[t], dmg);
        units[ui].dealt += dmg;
    }
}

/// Fight until one side is dead or the round limit is reached. Sides in `immortal` cannot die.
pub fn run(r: &Rules, units: &mut [Unit], pvp: bool, rng: Option<&mut PyRandom>, max_rounds: f64, immortal: &[i64]) {
    run_from(r, units, pvp, rng, max_rounds, immortal, &mut 0.0)
}

/// `run` with the fight round carried in `round` (for fights of several waves).
/// Measured in game (notes/facts.md RT003-RT005): the round is the average number of turns of the units still alive,
/// rounded up, and it never falls. Summons and Fantomons are not units here, so they do not count. That the dead leave
/// the average is read from captured fights (final round exact in 33 of 37). Stages that limit your own turns
/// (IsPlayerRoundLimit) are not told apart. With RECORDED_RULES the old count of the first unit's turns is kept.
pub fn run_from(r: &Rules, units: &mut [Unit], pvp: bool, mut rng: Option<&mut PyRandom>, max_rounds: f64, immortal: &[i64], round: &mut f64) {
    let old = recorded();
    let mut turns = 0.0;
    while !old || turns < max_rounds {
        let live: Vec<usize> = (0..units.len()).filter(|&i| units[i].hp > 0.0 || immortal.contains(&units[i].side)).collect();
        let first_side = match live.first() { Some(&i) => units[i].side, None => break };
        if live.iter().all(|&i| units[i].side == first_side) { break; }
        let mut ui = live[0];
        for &x in &live { if units[x].t < units[ui].t { ui = x; } }
        if old {
            if !live.contains(&0) && units[ui].t > max_rounds * units[0].interval { break; }
        } else {
            let next = ((live.iter().map(|&i| units[i].acted).sum::<f64>() + 1.0) / live.len() as f64 - 1e-9).ceil();
            if next > max_rounds { break; }
            *round = round.max(next);
        }
        units[ui].acted += 1.0;
        units[ui].t += units[ui].interval;
        if ui == 0 { turns += 1.0; r.arena_turn.set(turns); }
        let side = units[ui].side;
        let foes: Vec<usize> = live.iter().copied().filter(|&e| units[e].side != side).collect();
        let mates: Vec<usize> = live.iter().copied().filter(|&a| units[a].side == side && a != ui).collect();
        if r.trace.is_some() && units[ui].player {
            let tr = r.trace.as_ref().unwrap();
            let before = hp_sum(units, &foes);
            let mark = tr.borrow().removed_sum();
            turn(r, units, ui, &foes, pvp, &mut rng, &mates);
            let now2 = tr.borrow().removed_sum();
            let rest = before - hp_sum(units, &foes) - (now2 - mark);
            if let Some(sm) = units[ui].skills.iter().find(|x| x.summon.is_some()) { if rest > 0.0 { let id = sm.id; tr.borrow_mut().row(id).removed += rest; } }
        } else { turn(r, units, ui, &foes, pvp, &mut rng, &mates); }
    }
}
