//! Arena vote fights: one monster group against another on the grid, with movement, cast ranges, areas, statuses,
//! summons and the round buffs. Data: data/royale.json (python scripts/royale_export.py).
//! Where a number does not come from the game tables it is marked MEASURED (read from one captured game) or ASSUMED.
use crate::json::{self, Json};
use crate::{facing_idx, idx, rotate, Rng, GN};
use std::collections::{HashMap, HashSet};

/// The arena's monsters inside another fight (the player engine).
#[path = "royale/guest.rs"]
mod guest;
pub use guest::{Event, Guest, Landed, Mods, State};
#[cfg(test)]
pub(crate) use guest::tests as guest_tests_support;

type P = (i32, i32);

// ---- where the two teams stand. MEASURED: anchor of team key 0, team key 127 is 8 cells up and turned half a circle
// (left and right swap too; all units of 13 recorded fights).
const ANCHOR: P = (15, 14);
const MIRROR: i32 = 8;
// MEASURED: every unit of all six captured fights starts, and is capped, at 40% of its stat-table HP.
const HP_SCALE: f64 = 0.4;
// MEASURED: every captured arena unit carries healing -60% and shields -40% (FinalCureScale, FinalShieldScale)
const CURE_SCALE: f64 = 0.4;
const SHIELD_SCALE: f64 = 0.6;
// MEASURED: all damage grows by 20% per combat round after the third.
const RAMP_PER_ROUND: f64 = 0.2;
const RAMP_FREE: i32 = 3;
// TbStageInfo MaxRound of the arena stages. ASSUMED: at the cut-off the side with more HP share left wins.
const MAX_ROUND: i32 = 40;
// MEASURED: critical and block chances match the captured stats with these bases.
const BASE_CRIT: f64 = 0.05;
const BLOCK_BASE: f64 = 1.0;
/// The round buffs of the captured game (TbBattleRoyaleFightBuffInfo ids), used when none are given.
pub const DEFAULT_BUFFS: [i32; 5] = [12, 15, 1131, 1102, 1112];

// ---------------------------------------------------------------- data
#[derive(Clone, Copy, PartialEq)]
enum Kind { Area, Random, Summon, Trap }

struct Hit {
    ally: i32, others: bool, heal: f64, convert: f64,   // for the caster's own side: 1 every one in the area, 2 the most hurt
    timed: bool,                               // a ground item only its own turn sets off
    no_repeat: bool, need_target: bool,        // random picks: the game's placement flags
    kind: Kind, src: bool, cells: Vec<P>, f: f64, leech: f64, statuses: Vec<usize>, child: Vec<usize>,
    subs: Vec<Hit>, mid: i32, spots: Vec<P>, rounds: i32, after: Vec<usize>,   // after: summon end or trap skills
    chain: i32, pool: Vec<i32>,        // extra jumps of a chain; minions picked at random
    fuse: Vec<usize>,                  // trap: what goes off when its time runs out
    waits: bool,                       // trap: does not fire as it lands, only later
    near: Vec<P>,                      // trap: the squares round it from which an enemy sets it off (empty: its own)
    direct: bool,                      // trap: the summon itself also hits who stands there
    rates: Vec<f64>,                   // trap: chance each cell keeps the ground item
    t: f64,                            // seconds into the cast
    enter: bool, once: bool,           // trap: fires on being walked onto; fires only once
}

struct Skill { cd: i32, limit: i32, range: Vec<P>, own: bool, pos: bool, moves: bool, back: i32, prio: Vec<String>, hits: Vec<Hit>, name: String, form: i32, switch: bool, id: i32, el: i32, heal: f64, gain: Vec<usize>, die: bool, alts: Vec<(usize, f64)> }

#[derive(Default)]
struct StatusDef {
    id: i32, rounds: i32, stacks: i32, pct: f64, to_self: bool, mods: Vec<(String, f64)>, start: Vec<usize>, start_times: i32, each: bool,
    on_stack_n: i32, on_stack: Vec<usize>, falloff: f64, falloff_max: i32, counter: Vec<usize>,
    init: i32, only: Vec<i32>, consume: bool, on_block: bool, shed: bool, immobile: bool, seal: bool, shield: f64, delay: f64,
    on_move: Vec<usize>, unlock: Vec<usize>,
}

#[derive(Clone, Copy, PartialEq)]
enum On { Element, Lost, Below, Taken, Dealt, TurnStart, TurnEnd, Start, Near, Every, Shielded }

/// One trigger of a monster passive.
struct Passive {
    on: On, pct: f64, max: i32, chance: f64, cells: Vec<P>, skill: Option<usize>, status: Vec<usize>,
    res: HashMap<i32, f64>, summon: Option<(i32, i32, i32)>, die: bool, unlock: Option<usize>, n: i32, once: bool,
    phase: u8, swap: bool,
}

struct Monster {
    name: String, hp: f64, atk: f64, def: f64, speed: f64, mv: i32, crit: f64, crit_avoid: f64, crit_power: f64,
    block: f64, block_avoid: f64, add: f64, red: f64, body: Vec<P>, centre: (f64, f64), skills: Vec<usize>,
    passives: Vec<Passive>,
    prio: Vec<String>,                  // TABLE: the priority list of an attack that names none of its own
    elem_add: [f64; 5], elem_red: [f64; 5], base_add: f64, base_red: f64,      // Wind, Water, Fire, Light, Dark
}

/// Element bonus over element resistance; a physical hit uses the average of the five. Chaos (200) has neither.
fn element(a: &Monster, t: &Monster, el: i32) -> f64 {
    let pick = |v: &[f64; 5]| match el { 0 => v.iter().sum::<f64>() / 5.0, 100..=104 => v[(el - 100) as usize], _ => 0.0 };
    (1.0 + pick(&a.elem_add) / t.base_red.max(1.0)) / (1.0 + pick(&t.elem_red) / a.base_add.max(1.0))
}

/// One round buff with its table numbers (see buffs() in scripts/royale_export.py).
#[derive(Clone)]
pub struct Buff { pub name: String, pub desc: String, params: Vec<f64>, vals: HashMap<String, f64>, hits: Vec<(Vec<P>, f64, f64, i32)> }

impl Buff {
    fn rate(&self) -> f64 { self.params.first().map_or(0.0, |x| x / 10000.0) }
    fn val(&self, k: &str) -> f64 { *self.vals.get(k).unwrap_or(&0.0) }
}

pub struct Data {
    buffs: HashMap<i32, Buff>,
    ground: Vec<bool>, groups: HashMap<i32, Vec<(i32, i32, i32)>>, monsters: HashMap<i32, Monster>, skills: Vec<Skill>,
    statuses: Vec<StatusDef>, prio: HashMap<i32, Vec<String>>, keep_away: i32, prefer: (f64, f64), unmodelled: HashMap<String, Vec<String>>,
}

fn strings(j: &Json) -> Vec<String> { j.arr().iter().map(|x| x.s().to_string()).collect() }

impl Data {
    pub fn load(path: &str) -> Data {
        let text = std::fs::read_to_string(path).unwrap_or_else(|e| panic!("{path}: {e} (run python scripts/royale_export.py)"));
        Data::of(&json::parse(&text), None)
    }

    /// `only`: read just these monsters
    pub fn of(j: &Json, only: Option<&[i32]>) -> Data {
        let mut ground = vec![false; GN];
        for c in j.get("ground").arr() { let p = c.pair(); ground[idx(p.0, p.1)] = true; }
        let groups = j.get("groups").obj().iter().map(|(k, v)| (k.parse().unwrap(),
            v.arr().iter().map(|m| { let a = m.arr(); (a[0].i(), a[1].i(), a[2].i()) }).collect())).collect();
        let prio = j.get("prio").obj().iter().map(|(k, v)| (k.parse().unwrap(), strings(v))).collect();
        let unmodelled = j.get("unmodelled").obj().iter().map(|(k, v)| (k.clone(), strings(v))).collect();
        let buffs = j.get("buffs").obj().iter().map(|(k, b)| (k.parse().unwrap(), Buff {
            name: b.get("name").s().to_string(), desc: b.get("desc").s().to_string(),
            params: b.get("params").arr().iter().map(|x| x.f()).collect(),
            vals: if b.has("vals") { b.get("vals").obj().iter().map(|(k, v)| (k.clone(), v.f())).collect() } else { HashMap::new() },
            hits: b.get("hits").arr().iter().map(|h| (h.get("cells").pairs(), h.get("f").f(), h.get("flat").f(), h.get("el").i())).collect(),
        })).collect();
        let keep_away = j.get("keep_away").i();
        let prefer = (j.get("preferred_distance").f(), j.get("too_close_penalty").f());
        let mut d = Data { buffs, ground, groups, monsters: HashMap::new(), skills: vec![], statuses: vec![], prio, keep_away, prefer, unmodelled };
        for (mid, m) in j.get("monsters").obj() {
            if only.is_some_and(|o| !o.contains(&mid.parse().unwrap())) { continue; }
            let s = m.get("stats");
            let pc = |k: &str| s.get(k).f() / 10000.0;
            let body = m.get("body").pairs();
            let n = body.len() as f64;
            let centre = (body.iter().map(|c| c.0 as f64).sum::<f64>() / n, body.iter().map(|c| c.1 as f64).sum::<f64>() / n);
            let skills = m.get("skills").arr().iter().map(|x| d.skill(x)).collect();
            let passives: Vec<Passive> = m.get("passives").arr().iter().map(|x| d.passive(x)).collect();
            let five = |k: &str| ["Wind", "Water", "Fire", "Light", "Dark"].map(|e| s.get(&format!("{e}{k}")).f());
            d.monsters.insert(mid.parse().unwrap(), Monster {
                elem_add: five("DamageAdd"), elem_red: five("DamageReduce"), base_add: s.get("BaseElementAdd").f(), base_red: s.get("BaseElementReduce").f(),
                name: m.get("name").s().to_string(), hp: s.get("MaxHp").f() * HP_SCALE, atk: s.get("Attack").f(), def: s.get("Defence").f(),
                speed: s.get("Speed").f(), mv: s.get("MoveDist").i(), crit: pc("CritRatePercent"), crit_avoid: pc("CritAvoidPercent"),
                crit_power: pc("CritPowerPercent"), block: pc("BlockPercent"), block_avoid: pc("BlockAvoidPercent"),
                add: pc("DmgAddPercent"), red: pc("DmgReducePercent"), body, centre, skills,
                passives, prio: { let p = strings(m.get("prio")); if p.is_empty() { MONSTER_LIST.map(String::from).to_vec() } else { p } } });
        }
        d
    }

    fn skill(&mut self, j: &Json) -> usize {
        let hits = j.get("hits").arr().iter().map(|h| self.hit(h)).collect();
        let limit = if j.has("limit") { j.get("limit").i() } else { -1 };
        let alts = if j.has("alts") { j.get("alts").arr().iter().map(|a| { let k = self.skill(a.get("skill")); (k, a.get("weight").f()) }).collect() } else { vec![] };
        let gain = if j.has("gain") { j.get("gain").arr().iter().map(|s| self.status(s)).collect() } else { vec![] };
        self.skills.push(Skill { cd: j.get("cd").i(), limit, range: j.get("range").pairs(), own: j.get("self").b(), pos: j.get("pos").b(),
            moves: j.get("move").b(), back: if j.has("back") { j.get("back").f() as i32 } else { 0 }, prio: strings(j.get("prio")), hits, name: j.get("name").s().to_string(),
            form: j.get("form").i(), switch: j.get("switch").b(), id: j.get("id").i(), el: j.get("el").i(),
            heal: if j.has("heal") { j.get("heal").f() } else { 0.0 }, gain, die: j.has("die") && j.get("die").b(), alts });
        self.skills.len() - 1
    }

    fn passive(&mut self, j: &Json) -> Passive {
        let on = match j.get("on").s() {
            "element" => On::Element, "lost" => On::Lost, "below" => On::Below, "taken" => On::Taken, "dealt" => On::Dealt,
            "turn_start" => On::TurnStart, "turn_end" => On::TurnEnd, "start" => On::Start, "near" => On::Near,
            "every" => On::Every, "shielded" => On::Shielded, x => panic!("unknown passive trigger {x}"),
        };
        let num = |k: &str, d: f64| if j.has(k) { j.get(k).f() } else { d };
        let skill = if j.has("skill") { Some(self.skill(j.get("skill"))) } else { None };
        let unlock = if j.has("unlock") { Some(self.skill(j.get("unlock"))) } else { None };
        let status = if j.has("status") { j.get("status").arr().iter().map(|s| self.status(s)).collect() } else { vec![] };
        Passive { on, pct: num("pct", 0.0), max: num("max", 0.0) as i32, chance: num("chance", 1.0), skill, unlock, status,
            cells: if j.has("cells") { j.get("cells").pairs() } else { vec![] },
            res: if j.has("res") { j.get("res").obj().iter().map(|(k, v)| (k.parse().unwrap(), v.f())).collect() } else { HashMap::new() },
            summon: if j.has("summon") { Some((j.get("summon").i(), j.get("n").i(), j.get("life").i())) } else { None },
            die: j.has("die") && j.get("die").b(), n: num("n", 1.0) as i32, once: j.has("once") && j.get("once").b(),
            phase: num("phase", 0.0) as u8, swap: j.has("swap") }
    }

    fn hit(&mut self, j: &Json) -> Hit {
        let kind = match j.get("kind").s() { "random" => Kind::Random, "summon" => Kind::Summon, "trap" => Kind::Trap, _ => Kind::Area };
        let subs = j.get("subs").arr().iter().map(|h| self.hit(h)).collect();
        let statuses = j.get("statuses").arr().iter().map(|s| self.status(s)).collect();
        let child = j.get("child").arr().iter().map(|s| self.skill(s)).collect();
        let key = if kind == Kind::Trap { "skills" } else { "end" };
        let after = j.get(key).arr().iter().map(|s| self.skill(s)).collect();
        let fuse = if kind == Kind::Trap { j.get("end").arr().iter().map(|s| self.skill(s)).collect() } else { vec![] };
        let flag = |k: &str| j.has(k) && j.get(k).b();
        let near = if j.has("near") { j.get("near").pairs() } else { vec![] };
        Hit { waits: flag("waits"), near, ally: j.get("ally").i(), others: flag("others"), heal: j.get("heal").f(), convert: j.get("convert").f(), timed: flag("timed"), no_repeat: flag("no_repeat"), need_target: flag("need_target"), kind, enter: !j.has("enter") || j.get("enter").b(), once: j.has("once") && j.get("once").b(), t: if j.has("t") { j.get("t").f() } else { 0.0 }, direct: j.has("direct") && j.get("direct").b(), rates: j.get("rates").arr().iter().map(|x| x.f()).collect(), src: j.get("src").b(), cells: j.get("cells").pairs(), f: j.get("f").f(), leech: j.get("leech").f(), statuses, child,
            subs, mid: j.get("mid").i(), spots: j.get("spots").pairs(), rounds: j.get("rounds").i(), after, fuse,
            chain: if j.has("chain") { j.get("chain").i() } else { 0 },
            pool: if j.has("pool") { j.get("pool").arr().iter().map(|x| x.i()).collect() } else { vec![] } }
    }

    fn status(&mut self, j: &Json) -> usize {
        let mut s = StatusDef { id: j.get("id").i(), rounds: j.get("rounds").i(), stacks: j.get("stacks").i().max(1), pct: if j.has("pct") { j.get("pct").f() } else { 1.0 },
            to_self: j.get("to_self").b(), mods: j.get("mods").obj().iter().map(|(k, v)| (k.clone(), v.f())).collect(), ..Default::default() };
        let start = j.get("start");
        s.start_times = start.get("times").i();
        s.each = j.get("each").b();
        s.start = start.get("skills").arr().iter().map(|x| self.skill(x)).collect();
        let st = j.get("on_stack");
        s.on_stack_n = st.get("n").i();
        s.on_stack = st.get("skills").arr().iter().map(|x| self.skill(x)).collect();
        if j.has("falloff") { let a = j.get("falloff").arr(); s.falloff = a[0].f(); s.falloff_max = a[1].i(); }
        if j.has("counter") { s.counter = vec![self.skill(j.get("counter"))]; }
        s.on_block = j.has("on_block") && j.get("on_block").b();
        s.init = if j.has("init") { j.get("init").i().max(1) } else { 1 };
        if j.has("only") { s.only = j.get("only").arr().iter().map(|x| x.i()).collect(); }
        let flag = |k: &str| j.has(k);
        (s.consume, s.shed) = (flag("consume") && j.get("consume").i() > 0, flag("shed"));
        (s.immobile, s.seal) = (flag("immobile"), flag("seal"));
        if flag("shield") { s.shield = j.get("shield").f(); }
        if flag("delay") { s.delay = j.get("delay").f(); }
        if flag("on_move") { s.on_move = j.get("on_move").arr().iter().map(|x| self.skill(x)).collect(); }
        if flag("unlock") { s.unlock = j.get("unlock").arr().iter().map(|x| self.skill(x)).collect(); }
        self.statuses.push(s);
        self.statuses.len() - 1
    }

    /// Every round buff the game can offer, by id.
    pub fn buffs(&self) -> Vec<(i32, &Buff)> {
        let mut v: Vec<(i32, &Buff)> = self.buffs.iter().map(|(k, b)| (*k, b)).collect();
        v.sort_by_key(|x| x.0);
        v
    }
    /// A buff by id, by its in-game name, or by a part of the name or description that fits only one.
    pub fn find_buff(&self, what: &str) -> Result<i32, String> {
        let w = what.trim().to_lowercase();
        if let Ok(i) = w.parse::<i32>() { return if self.buffs.contains_key(&i) { Ok(i) } else { Err(format!("no round buff {i}")) }; }
        let all = self.buffs();
        if let Some(x) = all.iter().find(|x| x.1.name.to_lowercase() == w) { return Ok(x.0); }
        let hit: Vec<&(i32, &Buff)> = all.iter().filter(|x| x.1.name.to_lowercase().contains(&w) || x.1.desc.to_lowercase().contains(&w)).collect();
        match hit.len() {
            1 => Ok(hit[0].0),
            0 => Err(format!("no round buff called '{what}'")),
            _ => Err(format!("'{what}' fits {}", hit.iter().map(|x| format!("{} {}", x.0, x.1.name)).collect::<Vec<_>>().join(" | "))),
        }
    }
    pub fn has_group(&self, g: i32) -> bool { self.groups.contains_key(&g) }
    /// "8 Fox Spirit, 2 Six-Tailed Fox"
    pub fn describe(&self, g: i32) -> String {
        let mut order: Vec<(i32, usize)> = vec![];
        for &(m, _, _) in &self.groups[&g] { match order.iter_mut().find(|x| x.0 == m) { Some(x) => x.1 += 1, None => order.push((m, 1)) } }
        order.iter().map(|&(m, n)| format!("{n} {}", self.monsters[&m].name)).collect::<Vec<_>>().join(", ")
    }
    /// What the export could not decode for the monsters of these groups (summons included by name).
    pub fn gaps(&self, groups: &[i32]) -> Vec<(String, String)> {
        let mut seen = HashSet::new();
        let mut out = vec![];
        for g in groups { for &(m, _, _) in &self.groups[g] {
            let name = &self.monsters[&m].name;
            if seen.insert(name.clone()) { if let Some(v) = self.unmodelled.get(name) { out.push((name.clone(), v.join(", "))); } }
        } }
        out
    }
}

// ---------------------------------------------------------------- rules
#[derive(Clone)]
pub struct Rules { on: HashMap<i32, Buff> }

impl Rules {
    /// Trigger chances come from the tables.
    pub fn new(data: &Data, buffs: &[i32]) -> Rules {
        Rules { on: buffs.iter().filter_map(|i| data.buffs.get(i).map(|b| (*i, b.clone()))).collect() }
    }
    fn get(&self, i: i32) -> Option<&Buff> { self.on.get(&i) }
    fn val(&self, i: i32, k: &str) -> f64 { self.on.get(&i).map_or(0.0, |b| b.val(k)) }
}

// ---------------------------------------------------------------- fight state
#[derive(Clone)]
struct Active { def: usize, stacks: i32, left: i32, times: i32, by: usize, own: bool }    // own: put on oneself during one's own turn

struct Unit {
    m: i32, side: usize, pos: P, face: usize, hp: f64, next: f64, turns: i32, last: Vec<i32>, used: Vec<i32>, st: Vec<Active>,
    alive: bool, owner: Option<usize>, life: i32, end: Vec<usize>, soul_round: i32, replay_turn: i32, form: i32,
    shield: f64, guard: f64, guard_left: i32, guard_own: bool,        // lasting shield, and one that runs out after some turns
    evade: f64, evade_left: i32, void_used: bool, eye: i32, marks: i32, dodges: i32, cut: Option<usize>,
    skills: Vec<usize>, lost: f64, fired: Vec<i32>, phase: u8, casts: i32,
}

struct Trap { side: usize, cell: P, until: i32, by: usize, skills: Vec<usize>, fuse: Vec<usize>, enter: bool, once: bool, at: Option<f64>, timed: bool, near: Vec<P> }

impl Trap {
    /// Does an enemy on `c` set this item off? Most only on their own square; Seed Trap also from the squares beside it.
    fn reaches(&self, c: P) -> bool { if self.near.is_empty() { self.cell == c } else { self.near.iter().any(|r| add(self.cell, *r) == c) } }
}

pub struct Outcome { pub winner: usize, pub rounds: i32, pub left: [usize; 2], pub hp: [f64; 2] }

struct Fight<'a> {
    d: &'a Data, rules: &'a Rules, rng: Rng, units: Vec<Unit>, traps: Vec<Trap>, round: i32, occ: Vec<u16>, acting: usize,
    log: Option<Vec<String>>, falls: HashMap<(usize, usize), i32>,
    later: Vec<(f64, Later)>,          // effects waiting while the segments of an attack land
    now: Option<f64>,                  // time of the segment landing
    scorch: HashMap<(usize, usize), i32>,   // repeat hits from ground items, kept until the end of the victim's turn
    eyes: i32,                                          // Eye for an Eye stacks of the technique being cast
    el: i32, sid: i32,                                  // element and id of the skill now landing
    pending: Vec<(usize, usize)>,                       // passives due once the hit has landed (unit, passive)
    affix: bool,                                        // a round buff is dealing the damage now
    tag: String,                                        // what is dealing damage now, for the log
    nbest: usize,
    probe: Option<(P, P)>,                              // test aid: a recorded (stand, aim) to rank
    probed: (Option<[i64; 8]>, [i64; 8], Vec<String>),  // its key, the best key, the rule names
    ties: Vec<(P, P)>,                                  // test aid: every equal-best (stand, aim) of the last probed choice
    sink: Option<usize>,                                // guest fight: units below this number stand in for players; hits on them are handed back
    events: Vec<Event>,                                 // guest fight: what happened, for the host
    mv_over: Option<i32>,                               // guest fight: steps the host allows this turn
}

/// TABLE: what an on-hit effect takes to land (the hit delay of Blazing Momentum 11150 and Soul Splash 11280).
const EFFECT_DELAY: f64 = 0.15;

/// What a hit sets off.
enum Later { Hit(usize, usize, bool, bool), Kill(usize, usize, f64, bool) }

/// TABLE: list 7 (MonsterAiPriorityId), for data files written before each monster carried its list.
const MONSTER_LIST: [&str; 7] = ["MoreHitStatusCount", "MoreHitCount", "ShorterTargetDist", "ShorterMoveDist", "ShorterEnemyTargetPosDistAndSameDir", "PriorTargetEntityPos", "PriorCloserTeammate"];

/// How a hit is being dealt: an active skill's own hit (can set off buffs), something triggered, an answer to being
/// hit, or Rebound (which uses the holder's defence in place of attack).
#[derive(Clone, Copy, PartialEq)]
enum Src { Skill, Proc, Counter, Rebound }

fn add(a: P, b: P) -> P { (a.0 + b.0, a.1 + b.1) }
fn man(a: P, b: P) -> i32 { (a.0 - b.0).abs() + (a.1 - b.1).abs() }

impl<'a> Fight<'a> {
    fn mon(&self, u: usize) -> &'a Monster { &self.d.monsters[&self.units[u].m] }
    fn cells(&self, u: usize) -> impl Iterator<Item = P> + 'a {
        let p = self.units[u].pos;
        self.mon(u).body.iter().map(move |c| add(p, *c))
    }
    fn say(&mut self, s: impl FnOnce(&Fight) -> String) {
        if self.log.is_some() { let line = s(self); self.log.as_mut().unwrap().push(line); }
    }
    fn label(&self, u: usize) -> String { format!("{}#{}({})", self.mon(u).name, u, if self.units[u].side == 0 { "A" } else { "B" }) }

    fn spawn(&mut self, mid: i32, side: usize, pos: P, owner: Option<usize>, life: i32, end: Vec<usize>) -> usize {
        let m = &self.d.monsters[&mid];
        let n = m.skills.len();
        let now = owner.map_or(0.0, |o| self.units[o].next);
        let u = self.units.len();
        self.units.push(Unit { m: mid, side, pos, face: 0, hp: m.hp, next: now + 100000.0 / m.speed.max(1.0).sqrt(), turns: 0,
            last: vec![0; n], used: vec![0; n], st: vec![], alive: true, owner, life, end, soul_round: 0, replay_turn: 0, form: 1,
            shield: 0.0, guard: 0.0, guard_left: 0, guard_own: false, evade: 0.0, evade_left: 0, void_used: false, eye: 0, marks: 0, dodges: 0, cut: None,
            skills: m.skills.clone(), lost: 0.0, fired: vec![0; m.passives.len()], phase: 0, casts: 0 });
        if self.rules.get(1116).is_some() {
            // the technique with the longest cool-down waits one turn less
            let cut = (0..n).filter(|&i| self.d.skills[m.skills[i]].cd > 0).max_by_key(|&i| (self.d.skills[m.skills[i]].cd, n - i));
            self.units[u].cut = cut;
        }
        self.place(u, pos);
        if let Some(n) = self.sink { if owner.is_some() { self.events.push(Event::Spawn { k: u - n, mid, pos }); } }
        u
    }

    /// Statuses a monster brings into the fight.
    fn open(&mut self, u: usize) {
        let m = self.mon(u);
        for x in m.passives.iter().filter(|x| x.on == On::Start) { for &s in &x.status { self.apply(u, u, s); } }
    }

    fn lift(&mut self, u: usize) { for c in self.cells(u) { if self.occ[idx(c.0, c.1)] == u as u16 + 1 { self.occ[idx(c.0, c.1)] = 0; } } }
    fn place(&mut self, u: usize, p: P) { self.units[u].pos = p; for c in self.cells(u) { self.occ[idx(c.0, c.1)] = u as u16 + 1; } }

    /// The body of `u` fits at p: on the ground and on nobody else.
    fn fits(&self, u: usize, p: P) -> bool {
        self.mon(u).body.iter().all(|c| { let k = idx(p.0 + c.0, p.1 + c.1); self.d.ground[k] && (self.occ[k] == 0 || self.occ[k] == u as u16 + 1) })
    }
    /// Nearest free spot to `want`.
    fn near_free(&self, u: usize, want: P) -> Option<P> {
        for r in 0..8i32 {
            for dx in -r..=r {
                let dy = r - dx.abs();
                for p in [(want.0 + dx, want.1 + dy), (want.0 + dx, want.1 - dy)] { if self.fits(u, p) { return Some(p); } }
            }
        }
        None
    }

    /// Positions reachable in `budget` steps: anyone can be walked through, nobody can be stood on.
    fn reachable(&self, u: usize, budget: i32) -> Vec<(P, i32)> {
        let start = self.units[u].pos;
        let body = &self.mon(u).body;
        let mut seen = vec![(start, 0)];
        let mut mark = [false; GN];
        mark[idx(start.0, start.1)] = true;
        let mut at = 0;
        while at < seen.len() {
            let (p, n) = seen[at];
            at += 1;
            if n >= budget { continue; }
            for s in [(0, 1), (0, -1), (-1, 0), (1, 0)] {
                let q = add(p, s);
                if mark[idx(q.0, q.1)] { continue; }
                let ok = body.iter().all(|c| {
                    // MEASURED: a walker passes through units of either side (recorded attacks made from a square the
                    // engine could not walk to: 291 of 6963 with only its own side passable, 41 with both); it cannot
                    // stop on one
                    self.d.ground[idx(q.0 + c.0, q.1 + c.1)]
                });
                if ok { mark[idx(q.0, q.1)] = true; seen.push((q, n + 1)); }
            }
        }
        seen.retain(|&(p, _)| self.fits(u, p));
        seen
    }

    fn holds(&self, u: usize, f: impl Fn(&StatusDef) -> bool) -> bool { self.units[u].st.iter().any(|a| f(&self.d.statuses[a.def])) }
    fn move_dist(&self, u: usize) -> i32 {
        if self.holds(u, |s| s.immobile) { return 0; }
        (self.mon(u).mv as f64 + self.modsum(u, "MoveDist") * 10000.0).max(0.0) as i32
    }
    /// Damage bonus from the attacker's statuses; some count for one technique only.
    fn status_boost(&self, u: usize) -> f64 {
        self.units[u].st.iter().map(|a| {
            let s = &self.d.statuses[a.def];
            if !s.only.is_empty() && !s.only.contains(&self.sid) { return 0.0; }
            s.mods.iter().filter(|x| x.0 == "StatusDmgAddPer").map(|x| x.1 * a.stacks as f64).sum()
        }).sum()
    }
    fn active(&self, u: usize, x: &Passive) -> bool { x.phase == 0 || x.phase == self.units[u].phase + 1 }
    fn modsum(&self, u: usize, key: &str) -> f64 {
        let mut v = 0.0;
        for a in &self.units[u].st { for (k, x) in &self.d.statuses[a.def].mods { if k == key { v += x * a.stacks as f64; } } }
        v
    }

    // ---- geometry
    fn facing(&self, u: usize, cell: P) -> usize {
        let c = self.mon(u).centre;
        facing_idx(cell.0 as f64 - c.0, cell.1 as f64 - c.1, self.units[u].face)
    }
    /// Absolute cells of a hit cast from `pos` at `target`, facing d.
    fn area(&self, u: usize, h: &Hit, pos: P, target: P, d: usize) -> impl Iterator<Item = P> + '_ {
        let c = self.mon(u).centre;
        let src = h.src;
        h.cells.clone().into_iter().map(move |cell| {
            if src { add(pos, rotate(cell.0, cell.1, d, c.0, c.1)) } else { add(target, rotate(cell.0, cell.1, d, 0.0, 0.0)) }
        })
    }
    /// The cells a ground item lands on: from the caster (turned about its body centre) or from the aim point.
    fn spots(&self, u: usize, h: &Hit, pos: P, target: P, d: usize) -> impl Iterator<Item = P> + '_ {
        let (from, c) = if h.src { (pos, self.mon(u).centre) } else { (target, (0.0, 0.0)) };
        h.spots.clone().into_iter().map(move |s| add(from, rotate(s.0, s.1, d, c.0, c.1)))
    }
    fn foes_on(&self, cells: impl Iterator<Item = P>, side: usize) -> Vec<usize> {
        let mut out: Vec<usize> = vec![];
        for c in cells {
            let o = self.occ[idx(c.0, c.1)];
            if o > 0 { let o = o as usize - 1; if self.units[o].side != side && !out.contains(&o) { out.push(o); } }
        }
        out
    }

    // ---- damage
    fn shielded(&self, u: usize) -> bool { self.units[u].shield > 0.0 || self.units[u].guard > 0.0 }

    fn hurt(&mut self, a: usize, t: usize, f: f64, flat: f64, src: Src) -> f64 {
        if !self.units[t].alive || (f <= 0.0 && flat <= 0.0) { return 0.0; }
        let (am, tm) = (self.mon(a), self.mon(t));
        let rules = self.rules;
        if self.rng.random() < self.modsum(t, "DodgePercent") + self.units[t].evade { self.say(|s| format!("    {} dodges", s.label(t))); return 0.0; }
        if let Some(b) = rules.get(1109) {
            if self.units[t].dodges < b.params.get(1).map_or(0, |x| *x as i32) && self.rng.random() < b.rate() { self.units[t].dodges += 1; return 0.0; }
        }
        let (mut up, mut extra, mut boost) = (0.0, 0.0, 0.0);      // attack share, flat attack, damage share
        let mut flat = flat;
        let sealed = self.holds(a, |s| s.seal);              // Charm Seal turns the round buffs off
        if self.shielded(a) {
            if !sealed { up += rules.val(11, "AttackScale"); extra += rules.val(11, "FixedAttack"); }
            for x in am.passives.iter().filter(|x| x.on == On::Shielded) {
                for &s in &x.status { up += self.d.statuses[s].mods.iter().filter(|m| m.0 == "AttackScale").map(|m| m.1).sum::<f64>(); }
            }
        }
        if self.sink.map_or(false, |n| t < n) {
            if f > 0.0 && a > 0 {
                let mods = self.state_mods(a);
                self.events.push(Event::Hit(Landed { to: t, by: a - self.hosts(), f, el: self.el, sid: self.sid, mods }));
                if src == Src::Skill { match self.now { Some(at) => self.later.push((at + EFFECT_DELAY, Later::Hit(a, t, false, false))), None => self.on_hit(a, t, false, false) } }
            }
            return 1.0;
        }
        boost += self.status_boost(a) + self.modsum(t, "StatusDmgVulnerablePer") - self.modsum(t, "StatusDmgReducePer");
        // MEASURED (AR051): a stored boost for one technique counts for the first target only
        let (d, sid) = (self.d, self.sid);
        self.units[a].st.retain(|x| { let s = &d.statuses[x.def]; !(s.consume && s.only.contains(&sid)) });
        if src == Src::Skill && !sealed {
            boost += self.eyes as f64 * rules.val(0, "StatusDmgAddPer");
            flat += self.eyes as f64 * rules.val(0, "FixedStatusDmgAdd");
            if self.shielded(t) { boost += rules.val(1001, "StatusDmgAddPer"); }
        }
        if !sealed && self.units[t].owner.is_some() { boost += rules.val(1002, "StatusDmgAddPer"); }
        if !sealed && (src == Src::Counter || src == Src::Rebound) { boost += rules.val(1005, "StatusDmgAddPer"); }
        let base = if src == Src::Rebound { am.def } else { am.atk };
        let atk = base * (1.0 + self.modsum(a, "AttackScale") + up).max(0.0) + extra;
        let def = tm.def * (1.0 + self.modsum(t, "DefenceScale")).max(0.0) * (1.0 - self.modsum(a, "StatusIgnoreDefence")).max(0.0);
        let mut n = (atk * f + flat) * atk / (atk + def).max(1.0);
        n *= (1.0 + am.add + self.modsum(a, "DmgAddPercent") + boost) / (1.0 + tm.red + self.modsum(t, "DmgReducePercent")).max(0.1);
        n *= element(am, tm, self.el);
        n *= 1.0 + RAMP_PER_ROUND * (self.round - RAMP_FREE).max(0) as f64;
        for x in tm.passives.iter().filter(|x| x.on == On::Element) { n *= (1.0 - x.res.get(&self.el).copied().unwrap_or(0.0)).max(0.0); }
        if n <= 0.0 { return 0.0; }
        let (mut crit, mut blocked) = (false, false);
        if self.rng.random() < BASE_CRIT + am.crit + self.modsum(a, "CritRatePercent") + if sealed { 0.0 } else { rules.val(15, "CritRatePercent") } - tm.crit_avoid {
            crit = true;
            n *= 1.0 + (am.crit_power + self.modsum(a, "CritPowerPercent") - tm.crit_avoid).max(0.0);
        }
        if self.rng.random() < tm.block + self.modsum(t, "BlockPercent") + if self.holds(t, |s| s.seal) { 0.0 } else { rules.val(34, "BlockPercent") } - am.block_avoid {
            blocked = true;
            n /= (1.0 + BLOCK_BASE - am.block_avoid).max(1.0);
        }
        let held = self.wound(t, n);
        self.say(|s| format!("    {} takes {:.0}{}{} ({:.0} left) [{}]", s.label(t), n, if crit { " crit" } else { "" },
            if held > 0.0 { format!(", {held:.0} on shields") } else { String::new() }, s.units[t].hp.max(0.0), s.tag));
        if src == Src::Skill {
            match self.now { Some(at) => self.later.push((at + EFFECT_DELAY, Later::Hit(a, t, crit, blocked))), None => self.on_hit(a, t, crit, blocked) }
        }
        if self.units[t].hp <= 0.0 && self.units[t].alive { let over = -self.units[t].hp; self.kill(a, t, over); }
        n
    }

    /// Damage past the shields; Void Bubble answers the first fall below half HP.
    fn wound(&mut self, t: usize, n: f64) -> f64 {
        let max = self.mon(t).hp;
        let rules = self.rules;
        let u = &mut self.units[t];
        let a = u.guard.min(n);
        u.guard -= a;
        let b = u.shield.min(n - a);
        u.shield -= b;
        u.hp -= n - a - b;
        u.lost += n - a - b;
        self.watch(t);
        let u = &mut self.units[t];
        if let Some(v) = rules.get(6) {
            if !u.void_used && u.hp > 0.0 && u.hp < 0.5 * max {
                u.void_used = true;
                u.guard += (v.val("ShieldByTargetHp") * max + v.val("SkillFixedShield")) * SHIELD_SCALE;
                u.guard_left = 2;
                u.evade = v.val("dodge");
                u.evade_left = 2;
            }
        }
        a + b
    }

    /// Passives that answer lost HP are queued, to act once the hit has landed.
    fn watch(&mut self, t: usize) {
        let m = self.mon(t);
        for (i, x) in m.passives.iter().enumerate() {
            if !self.active(t, x) { continue; }
            let (u, max) = (&self.units[t], m.hp);
            let due = match x.on {
                On::Lost => { let k = (u.lost / (x.pct * max)) as i32; let k = if x.max > 0 { k.min(x.max) } else { k }; k - u.fired[i] }
                On::Below => (u.fired[i] == 0 && u.hp < x.pct * max) as i32,
                _ => 0,
            };
            for _ in 0..due.max(0) { self.units[t].fired[i] += 1; self.pending.push((t, i)); }
        }
    }

    fn drain(&mut self) {
        let mut guard = 0;
        while !self.pending.is_empty() && guard < 200 {
            guard += 1;
            let (u, i) = self.pending.remove(0);
            if !self.units[u].alive { continue; }
            self.fire(u, i, None);
        }
        self.pending.clear();
    }

    /// One passive acting; `at` is the enemy it answers, if any.
    fn fire(&mut self, u: usize, i: usize, at: Option<usize>) {
        let x = &self.mon(u).passives[i];
        let here = self.units[u].pos;
        if let Some((mid, n, life)) = x.summon {
            for _ in 0..n {
                let side = self.units[u].side;
                let id = self.spawn(mid, side, (0, 0), Some(u), life, vec![]);
                self.lift(id);
                match self.near_free(id, here) { Some(p) => self.place(id, p), None => self.units[id].alive = false }
            }
        }
        for &s in &x.status { let t = at.filter(|_| x.on == On::Dealt).unwrap_or(u); self.apply(u, t, s); }
        if let Some(k) = x.skill {
            let p = at.map_or(here, |t| self.units[t].pos);
            self.proc(u, k, p, 1);
        }
        if let Some(k) = x.unlock { self.unlock(u, k); }
        if x.swap { self.units[u].phase = 1; }
        if x.die && self.units[u].alive { self.units[u].alive = false; self.lift(u); }
    }

    /// A technique that opens up mid-fight; the Primordial Loong also changes element.
    fn unlock(&mut self, u: usize, k: usize) {
        let x = &mut self.units[u];
        if x.skills.iter().any(|&s| self.d.skills[s].id == self.d.skills[k].id) { return; }
        x.skills.push(k);
        x.last.push(0);
        x.used.push(0);
        if x.skills.iter().any(|&s| self.d.skills[s].form == 2 && !self.d.skills[s].switch) && !x.skills.iter().any(|&s| self.d.skills[s].switch) { x.form = 2; }
    }

    /// The damage skill of a buff, cast by `by` on the cell `at`.
    fn burst(&mut self, by: usize, buff: i32, at: P, src: Src) {
        let Some(b) = self.rules.get(buff) else { return };
        let side = self.units[by].side;
        let (el, sid) = (self.el, self.sid);
        let outer = std::mem::replace(&mut self.affix, true);
        let tag = self.retag(&b.name);
        for (cells, f, flat, element) in &b.hits {
            (self.el, self.sid) = (*element, 0);
            for o in self.foes_on(cells.iter().map(|c| add(at, *c)), side) { self.hurt(by, o, *f, *flat, src); }
        }
        (self.el, self.sid) = (el, sid);
        self.tag = tag;
        self.affix = outer;
    }

    /// Name what is dealing damage (only kept when a log is wanted); returns the previous name.
    fn retag(&mut self, name: &str) -> String {
        if self.log.is_none() { return String::new(); }
        std::mem::replace(&mut self.tag, name.to_string())
    }

    /// Does the buff fire this time?
    fn roll(&mut self, buff: i32) -> bool {
        match self.rules.get(buff) { Some(b) => { let r = b.rate(); self.rng.random() < r } None => false }
    }

    /// Round buffs and counters set off by an active skill's hit of a on t.
    fn on_hit(&mut self, a: usize, t: usize, crit: bool, blocked: bool) {
        let at = self.units[t].pos;
        let rules = self.rules;
        // the attacker's buffs
        let buffed = !self.holds(a, |s| s.seal);
        if buffed && crit { self.burst(a, 12, at, Src::Proc); }
        // TABLE: Blazing Burst and Electric Arc are flagged to answer critical hits only
        if buffed && crit && self.roll(1112) { self.burst(a, 1112, at, Src::Proc); }
        for b in [7, 21] { if buffed && self.roll(b) { self.burst(a, b, at, Src::Proc); } }
        if buffed && rules.get(28).is_some() {
            self.units[t].marks += 1;
            if self.units[t].marks >= 10 { self.units[t].marks = 0; self.burst(a, 28, at, Src::Proc); }
        }
        // the attacker's passives
        let m = self.mon(a);
        for (i, x) in m.passives.iter().enumerate() {
            if x.on == On::Dealt && self.units[a].alive && self.active(a, x) && self.rng.random() < x.chance { self.fire(a, i, Some(t)); }
        }
        // what the one being hit answers with: its passives, then stacks it loses
        self.answer(t, a);
        for s in &mut self.units[t].st { if self.d.statuses[s.def].shed { s.stacks -= 1; } }
        self.units[t].st.retain(|s| s.stacks > 0);
        if self.holds(t, |s| s.seal) { return self.counters(a, t, blocked); }
        // the buffs of the one being hit
        if crit && self.roll(1102) { self.chain(t, a); }
        if self.units[t].alive {
            if self.roll(1100) { let p = self.units[t].pos; self.burst(t, 1100, p, Src::Counter); }
            if self.roll(1103) {
                let max = self.mon(t).hp;
                self.units[t].guard += rules.val(1103, "ShieldByTargetHp") * max * SHIELD_SCALE;
                self.units[t].guard_left = 2;
            }
            if self.roll(1108) { self.blink(t); }
            if blocked && rules.get(3).is_some() { let p = self.units[a].pos; self.burst(t, 3, p, Src::Rebound); }
            if rules.get(0).is_some() { self.units[t].eye = (self.units[t].eye + 1).min(10); }
        }
        self.counters(a, t, blocked);
    }

    /// Counter stances from statuses.
    fn counters(&mut self, a: usize, t: usize, blocked: bool) {
        // TABLE: some stances answer a blocked hit only
        let counters: Vec<usize> = self.units[t].st.iter().filter(|x| blocked || !self.d.statuses[x.def].on_block)
            .flat_map(|x| self.d.statuses[x.def].counter.iter().copied()).collect();
        for s in counters { let p = self.units[a].pos; self.proc(t, s, p, 1); }
    }

    /// Electric Arc: the attacker, then a random other enemy within 4 grids of the last one, 9 times, each only once.
    fn chain(&mut self, holder: usize, first: usize) {
        let Some(b) = self.rules.get(1102) else { return };
        let Some(&(_, f, flat, el)) = b.hits.first() else { return };
        let before = self.el;
        let outer = std::mem::replace(&mut self.affix, true);
        let tag = self.retag(&b.name);
        let side = self.units[first].side;
        let mut done = vec![first];
        let mut now = first;
        for jump in 0..10 {
            self.el = el;
            self.hurt(holder, now, f, flat, Src::Counter);
            if jump == 9 { break; }
            let here = self.units[now].pos;
            let near: Vec<usize> = (0..self.units.len())
                .filter(|&o| self.units[o].alive && self.units[o].side == side && !done.contains(&o) && man(self.units[o].pos, here) <= 4).collect();
            if near.is_empty() { break; }
            now = near[self.rng.int(near.len())];
            done.push(now);
        }
        self.el = before;
        self.tag = tag;
        self.affix = outer;
    }

    /// Gear Affixes: jump to a random free cell within 2 grids.
    fn blink(&mut self, u: usize) {
        let p = self.units[u].pos;
        let spots: Vec<P> = (-2..=2).flat_map(|x: i32| (-2..=2).map(move |y: i32| (x, y)))
            .filter(|c| c.0.abs() + c.1.abs() <= 2 && *c != (0, 0)).map(|c| add(p, c)).filter(|&q| self.fits(u, q)).collect();
        if spots.is_empty() { return; }
        let q = spots[self.rng.int(spots.len())];
        self.lift(u);
        self.place(u, q);
    }

    fn gap(&self, u: usize, from: P, cell: P) -> i32 { self.mon(u).body.iter().map(|c| man(add(from, *c), cell)).min().unwrap_or(0) }

    /// u has just moved from `from`: Repelling Wind and Thunder Strike answer for every enemy whose range it entered.
    fn entered(&mut self, u: usize, from: P) {
        if from == self.units[u].pos { return; }
        let due: Vec<(usize, usize)> = self.units[u].st.iter().flat_map(|a| self.d.statuses[a.def].on_move.iter().map(move |&k| (a.by, k))).collect();
        for (by, k) in due { if self.units[u].alive { let p = self.units[u].pos; self.proc(by, k, p, 1); } }
        for h in 0..self.units.len() {
            if !self.units[u].alive { return; }
            if !self.units[h].alive || self.units[h].side == self.units[u].side { continue; }
            let m = self.mon(h);
            let hp = self.units[h].pos;
            for x in m.passives.iter().filter(|x| x.on == On::Near) {
                let inside = |p: P| self.mon(u).body.iter().any(|c| x.cells.iter().any(|r| add(hp, *r) == add(p, *c)));
                if inside(self.units[u].pos) && !inside(from) { if let Some(k) = x.skill { let p = self.units[u].pos; self.proc(h, k, p, 1); } }
            }
        }
        for (buff, range) in [(31, 2), (1118, 3)] {
            if self.rules.get(buff).is_none() { continue; }
            for h in 0..self.units.len() {
                if !self.units[u].alive { return; }
                if !self.units[h].alive || self.units[h].side == self.units[u].side { continue; }
                let (hp, now) = (self.units[h].pos, self.units[u].pos);
                if self.gap(u, now, hp) > range || self.gap(u, from, hp) <= range || !self.roll(buff) { continue; }
                self.burst(h, buff, now, Src::Counter);
                if buff == 31 && self.units[u].alive {
                    // knocked back 2 grids, straight away from the holder, as far as there is room
                    let (dx, dy) = (now.0 - hp.0, now.1 - hp.1);
                    let step = if dx.abs() >= dy.abs() { (dx.signum(), 0) } else { (0, dy.signum()) };
                    for _ in 0..2 {
                        let q = add(self.units[u].pos, step);
                        if !self.fits(u, q) { break; }
                        self.lift(u);
                        self.place(u, q);
                    }
                }
            }
        }
    }

    fn kill(&mut self, a: usize, t: usize, over: f64) {
        self.units[t].alive = false;
        self.lift(t);
        self.say(|s| format!("    {} dies", s.label(t)));
        for o in 0..self.units.len() { if self.units[o].owner == Some(t) && self.units[o].alive { self.units[o].alive = false; self.lift(o); } }
        match self.now { Some(at) => self.later.push((at + EFFECT_DELAY, Later::Kill(a, t, over, self.affix))), None => self.fallen(a, t, over, self.affix) }
    }

    /// What a kill sets off.
    fn fallen(&mut self, a: usize, t: usize, over: f64, by_affix: bool) {
        if !self.units[a].alive || self.units[a].side == self.units[t].side { return; }
        let rules = self.rules;
        // Obsession: the fallen one strikes back at its killer. MEASURED (AR049): never when a round buff dealt the kill
        let outer = std::mem::replace(&mut self.affix, true);
        if let Some(b) = rules.get(1126).filter(|_| !by_affix) {
            let tag = self.retag(&b.name);
            for &(_, f, flat, el) in &b.hits { self.el = el; self.hurt(t, a, f, flat, Src::Counter); }
            self.tag = tag;
        }
        // Soul Devour's numbers are (times per round, chance), unlike the other buffs'
        let chance = rules.get(1131).and_then(|b| b.params.get(1)).map_or(0.0, |x| x / 10000.0);
        if self.units[a].soul_round != self.round && chance > 0.0 && self.rng.random() < chance {
            self.units[a].soul_round = self.round;
            let max = self.mon(a).hp;
            self.units[a].hp = (self.units[a].hp + rules.val(1131, "heal") * max * CURE_SCALE).min(max);
            self.say(|s| format!("    {} heals ({:.0} left)", s.label(a), s.units[a].hp));
        }
        // Soul Splash: a share of the damage beyond the kill, as true damage around the fallen unit
        let tag = self.retag("Soul Splash");
        let spill = over * rules.val(13, "overflow");
        if spill > 0.0 {                        // MEASURED: any kill by the caster sets it off, its own splash included
            let at = self.units[t].pos;
            let side = self.units[a].side;
            let ring = (-2..=2).flat_map(|x: i32| (-2..=2).map(move |y: i32| (x, y))).filter(|c| c.0.abs() + c.1.abs() <= 2).map(|c| add(at, c));
            for o in self.foes_on(ring, side) {
                self.wound(o, spill);
                self.say(|s| format!("    {} takes {:.0} ({:.0} left) [{}]", s.label(o), spill, s.units[o].hp.max(0.0), s.tag));
                if self.units[o].hp <= 0.0 && self.units[o].alive { let more = -self.units[o].hp; self.kill(a, o, more); }
            }
        }
        self.tag = tag;
        self.affix = outer;
    }

    /// Passives of t that answer being hit by a.
    fn answer(&mut self, t: usize, a: usize) {
        let at = self.units[t].pos;
        let m = self.mon(t);
        let from = self.units[a].pos;
        for x in m.passives.iter() {
            if x.on != On::Taken || !self.units[t].alive || !self.active(t, x) { continue; }
            let near = x.cells.is_empty() || self.cells(a).any(|c| x.cells.iter().any(|r| add(at, *r) == c));
            if near && self.units[a].alive && self.rng.random() < x.chance {
                for &s in &x.status { self.apply(t, t, s); }
                if let Some(k) = x.skill { self.proc(t, k, from, 1); }
            }
        }
    }

    fn state_mods(&self, u: usize) -> Mods {
        let mut mods: Mods = vec![];
        for a in &self.units[u].st {
            for (name, v) in &self.d.statuses[a.def].mods {
                match mods.iter_mut().find(|m| m.0 == *name) { Some(m) => m.1 += v * a.stacks as f64, None => mods.push((name.clone(), v * a.stacks as f64)) }
            }
        }
        mods
    }

    fn apply(&mut self, by: usize, t: usize, def: usize) {
        let s = &self.d.statuses[def];
        let t = if s.to_self { by } else { t };
        if !self.units[t].alive || (s.pct < 1.0 && self.rng.random() >= s.pct) { return; }
        let left = if s.rounds < 0 { i32::MAX } else { s.rounds };
        let own = by == t && self.acting == t;
        let again = !s.each && self.units[t].st.iter().any(|a| self.d.statuses[a.def].id == s.id);
        // `each`: every hit adds its own copy, with its own ticks; otherwise the new one replaces the old
        let stacks = match self.units[t].st.iter_mut().find(|a| !s.each && self.d.statuses[a.def].id == s.id) {
            Some(a) => { a.stacks = (a.stacks + s.init.max(1)).min(s.stacks.max(1)); a.left = left; a.by = by; a.times = s.start_times; a.own = own; a.stacks }
            None => { let n = s.init.max(1).min(s.stacks.max(1)); self.units[t].st.push(Active { def, stacks: n, left, times: s.start_times, by, own }); n }
        };
        if s.shield > 0.0 {
            let max = self.mon(t).hp;
            // the same shield again refreshes it (MEASURED: recorded shields took 4.5% of damage over 31 rounds;
            // replacing gives 5.2% here, stacking 35%)
            let n = s.shield * max * SHIELD_SCALE;
            self.units[t].guard = if again { self.units[t].guard.max(n) } else { self.units[t].guard + n };
            self.units[t].guard_left = if s.rounds < 0 { i32::MAX } else { s.rounds };
            self.units[t].guard_own = own;
        }
        if s.delay > 0.0 { let m = self.mon(t); self.units[t].next += s.delay * 100000.0 / m.speed.max(1.0).sqrt(); }
        for &k in &s.unlock { self.unlock(t, k); }
        if s.on_stack_n > 0 && stacks >= s.on_stack_n {
            self.units[t].st.retain(|a| self.d.statuses[a.def].id != s.id);
            let p = self.units[t].pos;
            for &k in &s.on_stack { self.proc(by, k, p, 1); }
        }
    }

    /// Damage multiplier for a repeat hit on the same unit from a status that carries a falloff.
    fn falloff(&mut self, t: usize, h: &Hit) -> f64 {
        for &i in &h.statuses {
            let s = &self.d.statuses[i];
            if s.falloff > 0.0 {
                let n = self.falls.entry((t, s.id as usize)).or_insert(0);
                let k = if s.falloff_max >= 0 { (*n).min(s.falloff_max) } else { *n };
                *n += 1;
                return (1.0 - s.falloff).powi(k);
            }
        }
        1.0
    }

    /// Effects that have landed by `by` seconds into the attack, earliest first.
    fn flush(&mut self, by: f64) {
        let was = self.now.take();
        while let Some(i) = (0..self.later.len()).filter(|&i| self.later[i].0 < by - 1e-6).min_by(|&i, &j| self.later[i].0.total_cmp(&self.later[j].0)) {
            match self.later.remove(i).1 {
                Later::Hit(a, t, crit, blocked) => self.on_hit(a, t, crit, blocked),
                Later::Kill(a, t, over, affix) => self.fallen(a, t, over, affix),
            }
        }
        self.now = was;
    }

    /// The monsters a summon hit calls, placed around `from`.
    fn summon(&mut self, u: usize, h: &'a Hit, from: P, d: usize) {
        for s in &h.spots {
            let want = add(from, rotate(s.0, s.1, d, 0.0, 0.0));
            let side = self.units[u].side;
            let mid = if h.pool.is_empty() { h.mid } else { h.pool[self.rng.int(h.pool.len())] };
            let id = self.spawn(mid, side, (0, 0), Some(u), h.rounds.max(1), h.after.clone());
            self.lift(id);
            match self.near_free(id, want) { Some(p) => self.place(id, p), None => self.units[id].alive = false }
        }
    }

    /// One area of one hit landing on the enemies in `cells`.
    fn strike(&mut self, u: usize, h: &'a Hit, cells: Vec<P>, src: Src, depth: u8) {
        let side = self.units[u].side;
        // a skill aimed at the caster only (buff): no damage, statuses go to the caster
        if h.f <= 0.0 && h.statuses.is_empty() { return; }
        let mut targets = self.foes_on(cells.into_iter(), side);
        // a chain goes on to a random enemy within 4 grids of the last, each only once
        if h.chain > 0 {
            targets.truncate(1);
            for _ in 0..h.chain {
                let Some(&last) = targets.last() else { break };
                let here = self.units[last].pos;
                let near: Vec<usize> = (0..self.units.len())
                    .filter(|&o| self.units[o].alive && self.units[o].side != side && !targets.contains(&o) && man(self.units[o].pos, here) <= 4).collect();
                if near.is_empty() { break; }
                targets.push(near[self.rng.int(near.len())]);
            }
        }
        for t in targets {
            let k = self.falloff(t, h);
            let dealt = self.hurt(u, t, h.f * k, 0.0, src);
            if h.leech > 0.0 && dealt > 0.0 { let max = self.mon(u).hp; self.units[u].hp = (self.units[u].hp + h.leech * dealt * CURE_SCALE).min(max); }
            if h.f > 0.0 && dealt == 0.0 { continue; }
            for &s in &h.statuses { self.apply(u, t, s); }
            if depth < 3 { let p = self.units[t].pos; for &c in &h.child { self.proc(u, c, p, depth + 1); } }
        }
    }

    /// Resolve every hit of a skill cast by u from `pos` at `target`.
    fn resolve(&mut self, u: usize, sk: &'a Skill, pos: P, target: P, d: usize, src: Src, depth: u8) {
        let before = (self.el, self.sid);
        (self.el, self.sid) = (sk.el, sk.id);
        let tag = self.retag(&sk.name);
        if sk.heal > 0.0 { let max = self.mon(u).hp; self.units[u].hp = (self.units[u].hp + sk.heal * max * CURE_SCALE).min(max); }
        let outer = depth == 0 && src == Src::Skill;
        for h in &sk.hits {
            if outer {
                // a later segment lands before the effects of an earlier one when it follows closely enough
                let held = h.kind == Kind::Area;
                self.flush(if held { h.t } else { f64::INFINITY });
                self.now = held.then_some(h.t);
            }
            match h.kind {
                Kind::Area => {
                    if h.ally > 0 { self.aid(u, sk, h, pos, target, d); continue; }
                    if sk.own { for &s in &h.statuses { self.apply(u, u, s); } continue; }
                    let cells: Vec<P> = self.area(u, h, pos, target, d).collect();
                    self.strike(u, h, cells, src, depth);
                }
                Kind::Random => {
                    let spots: Vec<P> = self.area(u, h, pos, target, d).filter(|c| self.d.ground[idx(c.0, c.1)]).collect();
                    let mut picked: Vec<P> = vec![];
                    for sub in &h.subs {
                        let side = self.units[u].side;
                        if sub.kind == Kind::Summon {
                            // any listed square (even odds), taken ones included unless the data says a target is
                            // needed; a monster whose square is taken goes to the nearest free one, as other summons do
                            let open: Vec<P> = spots.iter().copied().filter(|c| !(h.no_repeat && picked.contains(c))
                                && (!h.need_target || { let o = self.occ[idx(c.0, c.1)]; o > 0 && self.units[o as usize - 1].side != side })).collect();
                            if open.is_empty() { break; }
                            let at = open[self.rng.int(open.len())];
                            picked.push(at);
                            self.summon(u, sub, at, d);
                            continue;
                        }
                        if sub.kind == Kind::Trap {
                            // Seed Trap: an item on any listed square, which strikes at once if an enemy is in its reach
                            let open: Vec<P> = spots.iter().copied().filter(|c| !(h.no_repeat && picked.contains(c))).collect();
                            if open.is_empty() { break; }
                            let at = open[self.rng.int(open.len())];
                            picked.push(at);
                            self.lay(u, sub, side, at);
                            if !sub.waits { if let Some(i) = self.traps.iter().position(|t| t.cell == at && t.side == side && t.skills == sub.after) { self.spring(i, depth); } }
                            continue;
                        }
                        let live: Vec<P> = spots.iter().copied().filter(|c| { let o = self.occ[idx(c.0, c.1)]; o > 0 && self.units[o as usize - 1].side != side }).collect();
                        if live.is_empty() { break; }
                        let at = live[self.rng.int(live.len())];
                        let cells: Vec<P> = self.area(u, sub, pos, at, d).collect();
                        self.strike(u, sub, cells, src, depth);
                    }
                }
                Kind::Summon => self.summon(u, h, if h.src { pos } else { target }, d),
                Kind::Trap => {
                    let side = self.units[u].side;
                    let mut new: Vec<P> = vec![];
                    if h.direct {
                        let cells: Vec<P> = self.spots(u, h, pos, target, d).filter(|c| self.d.ground[idx(c.0, c.1)]).collect();
                        self.strike(u, h, cells, src, depth);
                    }
                    for (i, cell) in self.spots(u, h, pos, target, d).collect::<Vec<_>>().into_iter().enumerate() {
                        if self.rng.random() >= h.rates.get(i).copied().unwrap_or(1.0) { continue; }
                        if !self.d.ground[idx(cell.0, cell.1)] { continue; }
                        self.lay(u, h, side, cell);
                        new.push(cell);
                    }
                    for cell in new { if h.waits { break; } if let Some(i) = self.traps.iter().position(|t| t.cell == cell && t.side == side && t.skills == h.after) { self.spring(i, depth); } }
                }
            }
        }
        if outer { self.flush(f64::INFINITY); self.now = None; }
        (self.el, self.sid) = before;
        self.tag = tag;
    }

    fn lay(&mut self, u: usize, h: &Hit, side: usize, cell: P) {
        self.traps.retain(|t| !(t.cell == cell && t.side == side && t.skills == h.after));      // a new one replaces the old
        self.traps.push(Trap { side, cell, until: self.round + h.rounds, by: u, skills: h.after.clone(), fuse: h.fuse.clone(), enter: h.enter, once: h.once || !h.fuse.is_empty(), at: None, timed: h.timed, near: h.near.clone() });
    }

    /// Heals, shields and boosts for the caster's side. MEASURED: Ice Shield, Nature's Awakening and the rest reach teammates.
    fn aid(&mut self, u: usize, sk: &'a Skill, h: &'a Hit, pos: P, target: P, d: usize) {
        let side = self.units[u].side;
        let mut cells: Vec<P> = self.area(u, h, pos, target, d).collect();
        if h.ally == 2 { cells.extend(sk.range.iter().map(|c| add(pos, *c))); }
        let mut mates: Vec<usize> = (0..self.units.len())
            .filter(|&o| self.units[o].alive && self.units[o].side == side && !(h.others && o == u) && self.cells(o).any(|c| cells.contains(&c))).collect();
        if h.ally == 2 {
            mates.sort_by(|&a, &b| (self.units[a].hp / self.mon(a).hp).total_cmp(&(self.units[b].hp / self.mon(b).hp)));
            mates.truncate(1);
        }
        // MEASURED: a heal is a share of the CASTER's max HP, whoever gets it (all 876 heals recorded in 31 rounds)
        let heal = h.heal * self.mon(u).hp * CURE_SCALE;
        for t in mates {
            let max = self.mon(t).hp;
            let x = &mut self.units[t];
            if heal > 0.0 { x.hp = (x.hp + heal).min(max); }
            if h.convert > 0.0 { let n = x.hp * h.convert; x.hp -= n; x.shield += n; }
            for &s in &h.statuses { self.apply(u, t, s); }
        }
    }

    /// An enemy is on a ground item. MEASURED: it fires on landing, on being walked onto and at the start of the
    /// turn, every item under the body; repeats on one unit are weaker until that unit's turn ends.
    fn spring(&mut self, i: usize, depth: u8) {
        let (by, side, cell, skills, once) = { let t = &self.traps[i]; (t.by, t.side, t.cell, t.skills.clone(), t.once) };
        if self.traps[i].timed { return; }       // a time bomb: only its own turn sets it off
        let enemy = |c: P| { let o = self.occ[idx(c.0, c.1)]; o > 0 && self.units[o as usize - 1].side != side };
        let near = &self.traps[i].near;
        if !(if near.is_empty() { enemy(cell) } else { near.iter().any(|r| enemy(add(cell, *r))) }) { return; }
        if once { self.traps.remove(i); }
        std::mem::swap(&mut self.falls, &mut self.scorch);
        for k in skills { self.proc(by, k, cell, depth + 1); }
        std::mem::swap(&mut self.falls, &mut self.scorch);
    }

    fn new_round(&mut self) {
        let round = self.round;
        let (done, live): (Vec<Trap>, Vec<Trap>) = std::mem::take(&mut self.traps).into_iter().partition(|t| t.at.is_none() && t.until <= round);
        self.traps = live;
        for t in done { for k in t.fuse { self.falls.clear(); self.proc(t.by, k, t.cell, 1); } }
        self.water();
        self.drain();
    }

    /// Water Blast: a chance at the start of every round.
    fn water(&mut self) {
        if self.rules.get(1134).is_none() { return; }
        for u in 0..self.units.len() {
            if self.units[u].alive && self.units[u].owner.is_none() && self.roll(1134) { let p = self.units[u].pos; self.burst(u, 1134, p, Src::Proc); }
        }
    }

    /// A triggered skill: it lands on `at`, with no movement or choice.
    fn proc(&mut self, u: usize, skill: usize, at: P, depth: u8) {
        if depth > 3 { return; }
        let sk = &self.d.skills[skill];
        let pos = self.units[u].pos;
        let d = self.facing(u, (at.0 - pos.0, at.1 - pos.1));
        // a summon's parting skill is centred on itself
        let at = if sk.hits.iter().all(|h| h.src) { pos } else { at };
        self.resolve(u, sk, pos, at, d, Src::Proc, depth);
    }

    /// u is standing somewhere: at the start of its turn (`from` None) or after moving there from `from`.
    fn traps_on(&mut self, u: usize, from: Option<P>) {
        let side = self.units[u].side;
        let body = &self.mon(u).body;
        let was: Vec<P> = from.map_or(vec![], |f| body.iter().map(|b| add(f, *b)).collect());
        let mut found: Vec<P> = vec![];
        for c in self.cells(u) {
            for t in self.traps.iter().filter(|t| t.side != side && t.reaches(c) && (from.is_none() || (t.enter && !was.iter().any(|&w| t.reaches(w))))) {
                if !found.contains(&t.cell) { found.push(t.cell); }
            }
        }
        for cell in found {
            if !self.units[u].alive { break; }
            if let Some(i) = self.traps.iter().position(|t| t.side != side && t.cell == cell) { self.spring(i, 0); }
        }
    }

    /// Where and at what to cast: the best (position, steps, target, facing) by the AI's rule list.
    fn choose(&mut self, u: usize, sk: &'a Skill, budget: i32) -> Option<(P, i32, P, usize)> {
        let side = self.units[u].side;
        let pos0 = self.units[u].pos;
        let foes: Vec<usize> = (0..self.units.len()).filter(|&o| self.units[o].alive && self.units[o].side != side).collect();
        let foe_cells: Vec<Vec<P>> = foes.iter().map(|&o| self.cells(o).collect()).collect();
        let reach: i32 = sk.range.iter().map(|c| c.0.abs() + c.1.abs()).max().unwrap_or(0)
            + sk.hits.iter().flat_map(|h| h.cells.iter()).map(|c| c.0.abs() + c.1.abs()).max().unwrap_or(0) + 4;
        // TABLE: the technique's own priority list, else the monster's (TbGameSettings.Battle.Ai). How each rule name is
        // scored is not in the client; the readings below are the ones that match most of 3954 recorded arena attacks.
        let own = if sk.prio.is_empty() { &self.mon(u).prio } else { &sk.prio };
        let rules: Vec<&str> = own.iter().map(|s| s.as_str()).collect();
        let mates: Vec<P> = (0..self.units.len()).filter(|&o| o != u && self.units[o].alive && self.units[o].side == side).map(|o| self.units[o].pos).collect();
        let damaging: Vec<&Hit> = sk.hits.iter().filter(|h| h.kind != Kind::Summon).collect();
        // MEASURED: a bomb whose priority list asks for no target (Deep Water Bomb) is laid with no enemy anywhere near
        let lays = !damaging.is_empty() && damaging.iter().all(|h| h.kind == Kind::Trap) && !rules.contains(&"MoreHitCount");
        if !lays && !foe_cells.iter().flatten().any(|c| man(*c, pos0) <= budget + reach) { return None; }
        let body: Vec<P> = self.mon(u).body.clone();
        let mut best: Vec<(P, i32, P, usize)> = vec![];
        let mut best_key = [i64::MAX; 8];
        let mut tc: HashMap<(i32, i32, usize), (Vec<usize>, i64)> = HashMap::new();   // who is hit and lowest HP, by aim point
        let mut marked = vec![0u8; self.units.len()];
        for (pos, steps) in self.reachable(u, budget) {
            for &cell in &sk.range {
                let target = add(pos, cell);
                if !self.d.ground[idx(target.0, target.1)] { continue; }
                if sk.moves && sk.pos && !self.fits(u, target) { continue; }
                let d = self.facing(u, cell);
                let src_anchored = damaging.iter().any(|h| h.src);
                let key = if src_anchored { (pos.0, pos.1, d) } else { (target.0, target.1, d) };
                let (hit, low) = match tc.entry(key) {
                    std::collections::hash_map::Entry::Occupied(e) => e.into_mut(),
                    std::collections::hash_map::Entry::Vacant(e) => {
                        marked.iter_mut().for_each(|x| *x = 0);
                        let (mut n, mut low) = (vec![], i64::MAX);
                        for h in &damaging {
                            let spots: Vec<P> = if h.kind == Kind::Trap { self.spots(u, h, pos, target, d).collect() }
                                else { self.area(u, h, pos, target, d).collect() };
                            for c in spots {
                                let o = self.occ[idx(c.0, c.1)];
                                if o == 0 { continue; }
                                let o = o as usize - 1;
                                if o != u && self.units[o].side != side && marked[o] == 0 { marked[o] = 1; n.push(o); low = low.min(self.units[o].hp as i64); }
                            }
                        }
                        e.insert((n, low))
                    }
                };
                let (count, low) = (hit.len(), *low);
                // steps between a body standing at `from` and the nearest enemy the attack hits
                let to_hit = |from: P| hit.iter().flat_map(|&o| self.cells(o))
                    .map(|c| body.iter().map(|b| man(c, add(from, *b))).min().unwrap()).min().unwrap_or(99) as i64;
                if count == 0 && rules.contains(&"MoreHitCount") { continue; }   // a bomb may be laid with nobody under it
                let mut k = [0i64; 8];
                for (i, rule) in rules.iter().take(7).enumerate() {
                    k[i] = match *rule {
                        "MoreHitCount" => -(count as i64),
                        "LowerTargetHp" => low,
                        "ShorterMoveDist" => steps as i64,
                        // fewest steps, then ending near what is hit
                        "LeastMoveNearTarget" => steps as i64 * 1000 + to_hit(pos),
                        // the enemy hit is near where the unit stands now
                        "ShorterTargetDist" => to_hit(pos0),
                        "ShorterMovedTargetDist" => body.iter().map(|b| man(target, add(pos0, *b))).min().unwrap() as i64,
                        // the hit enemies' centres are near the aim point, then no turning
                        "ShorterEnemyTargetPosDistAndSameDir" => {
                            let far: f64 = hit.iter().map(|&o| {
                                let (p, c) = (self.units[o].pos, self.mon(o).centre);
                                (p.0 as f64 + c.0 - target.0 as f64).abs() + (p.1 as f64 + c.1 - target.1 as f64).abs()
                            }).sum();
                            (far * 1000.0).round() as i64 * 2 + (d != self.units[u].face) as i64 * 1000
                        }
                        "PriorCloserTeammate" => mates.iter().map(|m| man(pos, *m)).min().unwrap_or(0) as i64,
                        "PriorTargetEntityPos" => !foes.iter().any(|&o| self.units[o].pos == target) as i64,   // MEASURED: the centre square
                        "ShorterEnemyDistToTargetPos" => foe_cells.iter().flatten().map(|c| man(*c, target)).min().unwrap_or(99) as i64,
                        "SaferPos" | "StayAwayFromEnemies" => -(foe_cells.iter().flatten().map(|c| body.iter().map(|b| man(*c, add(pos, *b))).min().unwrap()).min().unwrap_or(0) as i64),
                        _ => 0,
                    };
                }
                k[7] = steps as i64;
                if self.probe == Some((pos, target)) { self.probed.0 = Some(k); }
                if k < best_key { best_key = k; best.clear(); }
                if k == best_key { best.push((pos, steps, target, d)); }
            }
        }
        if self.probe.is_some() { self.probed.1 = best_key; self.probed.2 = rules.iter().map(|r| r.to_string()).collect(); }
        self.nbest = best.len();
        if self.probe.is_some() { self.ties = best.iter().map(|b| (b.0, b.2)).collect(); }
        if best.is_empty() { None } else { let i = self.rng.int(best.len()); Some(best[i]) }
    }

    /// Cast one skill if it has something to do. Returns the steps used.
    fn cast(&mut self, u: usize, k: usize, budget: i32) -> Option<i32> {
        let mut sk = &self.d.skills[k];
        // a technique that may turn into another one
        if !sk.alts.is_empty() {
            let mut at = self.rng.random() * sk.alts.iter().map(|a| a.1).sum::<f64>();
            for &(v, w) in &sk.alts { at -= w; if at <= 0.0 { sk = &self.d.skills[v]; break; } }
        }
        // a stance skill only works in its stance; MEASURED: the fight starts in the first one
        if sk.form != 0 && sk.form != self.units[u].form { return None; }
        if (sk.moves || sk.back > 0) && self.holds(u, |s| s.immobile) { return None; }
        if sk.switch {
            self.units[u].form = 3 - self.units[u].form;
            self.say(|s| format!("  {} casts {}", s.label(u), sk.name));
            let before = self.host_statuses();
            self.say_cast(u, sk.id, before);
            return Some(0);
        }
        let summon_only = !sk.hits.is_empty() && sk.hits.iter().all(|h| h.kind == Kind::Summon);
        let (pos, steps, target, d) = if sk.own || summon_only {
            let p = self.units[u].pos;
            (p, 0, p, self.units[u].face)
        } else {
            self.choose(u, sk, budget)?
        };
        self.perform(u, sk, pos, target, d);
        Some(steps)
    }

    /// The chosen cast, carried out: from `pos` at `target`, facing `d`.
    fn perform(&mut self, u: usize, sk: &'a Skill, pos: P, target: P, d: usize) {
        self.say(|s| format!("  {} casts {} from {:?} at {:?}", s.label(u), sk.name, pos, target));
        if !self.holds(u, |s| s.seal) && self.roll(1107) { let p = self.units[u].pos; self.burst(u, 1107, p, Src::Proc); }    // Assault: as the action starts
        if !self.units[u].alive { return; }
        let from = self.units[u].pos;
        let before = self.host_statuses();
        if pos != from { self.lift(u); self.place(u, pos); self.say_at(u); self.traps_on(u, Some(from)); }
        if self.units[u].alive { self.entered(u, from); }
        if !self.units[u].alive { return; }
        let pos = self.units[u].pos;           // a knock-back may have moved it
        self.eyes = if sk.hits.iter().any(|h| h.f > 0.0 || !h.subs.is_empty()) { std::mem::take(&mut self.units[u].eye) } else { 0 };
        self.units[u].face = d;
        self.falls.clear();
        // areas tied to the caster are measured from where the cast starts; then a leap or charge carries it over
        if sk.moves {
            let src_first = sk.hits.iter().any(|h| h.src);
            if src_first { self.resolve(u, sk, pos, target, d, Src::Skill, 0); }
            if self.units[u].alive {
                self.lift(u);
                let land = self.near_free(u, target).unwrap_or(pos);
                self.place(u, land);
                self.say_at(u);
                self.traps_on(u, Some(pos));
            }
            if !src_first && self.units[u].alive { let p = self.units[u].pos; self.resolve(u, sk, p, target, d, Src::Skill, 0); }
        } else {
            self.resolve(u, sk, pos, target, d, Src::Skill, 0);
            // a skill that hops away: straight back from the target, as far as there is room
            if sk.back > 0 && target != pos && self.units[u].alive && self.units[u].pos == pos {
                let (dx, dy) = (target.0 - pos.0, target.1 - pos.1);
                let step = if dx.abs() >= dy.abs() { (-dx.signum(), 0) } else { (0, -dy.signum()) };
                let mut to = pos;
                for _ in 0..sk.back { if !self.fits(u, add(to, step)) { break; } to = add(to, step); }
                if to != pos { self.lift(u); self.place(u, to); self.say_at(u); self.traps_on(u, Some(pos)); }
            }
        }
        self.eyes = 0;
        // what the technique grants its caster, and "every N techniques" passives
        for &s in &sk.gain { if self.units[u].alive { self.apply(u, u, s); } }
        if self.units[u].alive {
            // a boost meant for this technique is used up by it
            self.units[u].st.retain(|a| { let s = &self.d.statuses[a.def]; !(s.consume && s.only.contains(&sk.id)) });
            self.units[u].casts += 1;
            let n = self.units[u].casts;
            let m = self.mon(u);
            for x in m.passives.iter().filter(|x| x.on == On::Every) { if n % x.n.max(1) == 0 { for &s in &x.status { self.apply(u, u, s); } } }
        }
        if sk.die && self.units[u].alive { self.units[u].alive = false; self.lift(u); }
        self.drain();
        self.say_cast(u, sk.id, before);
        // Flaming Heel: after moving on its own
        if self.units[u].alive && self.units[u].pos != from { let p = self.units[u].pos; self.burst(u, 35, p, Src::Proc); }
    }

    /// Everything before the holder chooses what to do; false when its turn is already over.
    fn turn_start(&mut self, u: usize) -> bool {
        self.units[u].turns += 1;
        self.falls.clear();
        // MEASURED (AR057): what a unit put on itself lasts until its own turn comes round again, through every
        // turn in between, so it is counted down as the turn starts; what others put on it counts down at its end
        self.acting = u;
        for a in &mut self.units[u].st { if a.own && a.left != i32::MAX { a.left -= 1; } }
        self.units[u].st.retain(|a| a.left > 0);
        let x = &mut self.units[u];
        if x.guard_own && x.guard_left > 0 && x.guard_left != i32::MAX { x.guard_left -= 1; if x.guard_left == 0 { x.guard = 0.0; } }
        // statuses that fire at the start of the holder's turn
        let d = self.d;
        let mut due: Vec<(usize, usize)> = vec![];
        for a in self.units[u].st.iter_mut().filter(|a| a.times != 0) {
            for &k in &d.statuses[a.def].start { due.push((a.by, k)); a.times -= 1; }
        }
        for (by, k) in due {
            let p = self.units[u].pos;
            self.proc(by, k, p, 1);
            if !self.units[u].alive { return false; }
        }
        self.traps_on(u, None);
        if !self.units[u].alive { return false; }
        // passives at the start of the turn: the holder's own, and its aura on whoever is inside
        let m = self.mon(u);
        for (i, x) in m.passives.iter().enumerate() {
            if !self.units[u].alive || !self.active(u, x) { continue; }
            if x.on == On::TurnStart && !(x.once && self.units[u].fired[i] > 0) { self.units[u].fired[i] += 1; self.fire(u, i, None); }
            if x.on == On::Near {
                let (side, here) = (self.units[u].side, self.units[u].pos);
                for o in self.foes_on(x.cells.iter().map(|c| add(here, *c)), side) { if let Some(k) = x.skill { let p = self.units[o].pos; self.proc(u, k, p, 1); } }
            }
        }
        self.drain();
        if !self.units[u].alive { return false; }
        let m = self.mon(u);
        let copy = self.units[u].owner.is_some() && (!self.units[u].end.is_empty() || m.skills.is_empty());
        if self.units[u].owner.is_some() && !copy {
            // a real minion fights until its time is up
            self.units[u].life -= 1;
            if self.units[u].life < 0 { self.units[u].alive = false; self.lift(u); return false; }
        }
        if copy {
            // a summoned copy only waits; when its time is up it strikes around itself and vanishes
            self.units[u].life -= 1;
            if self.units[u].life <= 0 {
                let p = self.units[u].pos;
                for k in self.units[u].end.clone() { self.proc(u, k, p, 1); }
                self.units[u].alive = false;
                self.lift(u);
            }
            return false;
        }
        true
    }

    fn turn(&mut self, u: usize) {
        if !self.turn_start(u) { return; }
        let m = self.mon(u);
        let turns = self.units[u].turns;
        let skills = self.units[u].skills.clone();
        let ready: Vec<usize> = (0..skills.len()).filter(|&i| {
            let s = &self.d.skills[skills[i]];
            turns - self.units[u].last[i] > s.cd - (self.units[u].cut == Some(i)) as i32 && (s.limit < 0 || self.units[u].used[i] < s.limit)
        }).collect();
        let mut budget = self.mv_over.unwrap_or_else(|| self.move_dist(u));
        let (mut cast, mut missed, mut hopped) = (false, false, false);
        for i in ready.iter().copied() {
            if !self.units[u].alive || !self.units.iter().any(|o| o.alive && o.side != self.units[u].side) { break; }
            if cast && self.lays(&self.d.skills[skills[i]]) { budget -= self.retreat(u, budget); }
            if !self.units[u].alive { break; }
            if let Some(steps) = self.cast(u, skills[i], budget) {
                budget -= steps;
                cast = true;
                hopped |= self.d.skills[skills[i]].back > 0;
                self.units[u].last[i] = turns;
                self.units[u].used[i] += 1;
                if self.units[u].replay_turn != turns && self.units[u].alive && !self.holds(u, |s| s.seal) && self.roll(1115) {
                    self.units[u].replay_turn = turns;
                    if let Some(steps) = self.cast(u, skills[i], budget) { budget -= steps; }
                }
            } else {
                missed = true;
            }
        }
        // MEASURED on Hot Spring Crabs (124 of 142 turns): after a hop back, with a ready skill unused, it walks in again
        if (!cast || (hopped && missed)) && !ready.is_empty() && self.units[u].alive { self.approach(u, budget); }
        self.turn_end(u);
    }

    fn turn_end(&mut self, u: usize) {
        let m = self.mon(u);
        for (i, x) in m.passives.iter().enumerate() { if x.on == On::TurnEnd && self.units[u].alive && self.active(u, x) { self.fire(u, i, None); } }
        self.drain();
        self.scorch.retain(|k, _| k.0 != u);
        for a in &mut self.units[u].st { if !a.own && a.left != i32::MAX { a.left -= 1; } }
        self.units[u].st.retain(|a| a.left > 0);
        let x = &mut self.units[u];
        if !x.guard_own && x.guard_left > 0 { x.guard_left -= 1; if x.guard_left == 0 { x.guard = 0.0; } }
        if x.evade_left > 0 { x.evade_left -= 1; if x.evade_left == 0 { x.evade = 0.0; } }
        self.acting = usize::MAX;
    }

    /// A bomb that asks for no target (its priority list has no hit count) and can be laid anywhere.
    fn lays(&self, sk: &Skill) -> bool {
        let damaging: Vec<&Hit> = sk.hits.iter().filter(|h| h.kind != Kind::Summon).collect();
        !damaging.is_empty() && damaging.iter().all(|h| h.kind == Kind::Trap) && !sk.prio.is_empty() && !sk.prio.iter().any(|s| s == "MoreHitCount")
    }

    /// Before laying such a bomb a unit that has already attacked backs off (one that has not lays where it stands: 264
    /// of 273 recorded Hot Spring Crab turns). MEASURED on Hot Spring Crabs (13 fights): they walk away first and
    /// never end further from the nearest enemy than the table's HasEnemyRoundDistanceAfterKeepAway (6).
    fn retreat(&mut self, u: usize, budget: i32) -> i32 {
        match self.retreat_to(u, budget) { Some((p, n)) => { self.walk(u, p); n } None => 0 }
    }
    fn retreat_to(&self, u: usize, budget: i32) -> Option<(P, i32)> {
        let side = self.units[u].side;
        let foes: Vec<P> = (0..self.units.len()).filter(|&o| self.units[o].alive && self.units[o].side != side).flat_map(|o| self.cells(o)).collect();
        if foes.is_empty() || budget <= 0 { return None; }
        // a data file written before the setting was carried has none: move distance plus one, the same for the crabs
        let cap = if self.d.keep_away > 0 { self.d.keep_away } else { self.move_dist(u) + 1 };
        let body = &self.mon(u).body;
        let away = |p: P| foes.iter().map(|f| body.iter().map(|b| man(*f, add(p, *b))).min().unwrap()).min().unwrap().min(cap);
        let from = self.units[u].pos;
        match self.reachable(u, budget).into_iter().min_by_key(|&(p, n)| (-away(p), n, p)) {
            Some((p, n)) if away(p) > away(from) => Some((p, n)),
            _ => None,
        }
    }

    fn walk(&mut self, u: usize, p: P) {
        let from = self.units[u].pos;
        self.say(|s| format!("  {} walks to {:?}", s.label(u), p));
        self.lift(u);
        self.place(u, p);
        self.say_at(u);
        self.traps_on(u, Some(from));
        if self.units[u].alive { self.entered(u, from); }
        if self.units[u].alive { let p = self.units[u].pos; self.burst(u, 35, p, Src::Proc); }
    }

    /// A turn without an attack walks toward the square whose distance to the nearest enemy (between the units' own
    /// squares) is closest to the table's PreferredDistance, too close counting TooClosePenalty times; fewest steps
    /// among equals. The reading is MEASURED: 43% of 586 recorded walks end on that square (the game often stops short).
    fn approach(&mut self, u: usize, budget: i32) {
        let side = self.units[u].side;
        let foes: Vec<P> = self.units.iter().filter(|o| o.alive && o.side != side).map(|o| o.pos).collect();
        let (want, close) = self.d.prefer;
        let off = |p: P| {
            let d = foes.iter().map(|f| man(*f, p)).min().unwrap_or(0) as f64;
            ((if d < want { (want - d) * close } else { d - want }) * 1000.0) as i64
        };
        // MEASURED (1733 recorded walks): among equally good squares it drifts sideways as little as it can, then goes on
        let (x0, fwd) = (self.units[u].pos.0, if side == 0 { 1 } else { -1 });
        let best = self.reachable(u, budget).into_iter().min_by_key(|&(p, n)| (off(p), n, (p.0 - x0).abs(), -p.1 * fwd, p));
        if let Some((p, _)) = best {
            let from = self.units[u].pos;
            if p != from && !foes.is_empty() { self.walk(u, p); }
        }
    }

    /// Let the fight run from where it stands to its end; the winning side.
    fn finish(&mut self, window: f64) -> usize {
        loop {
            let (n, _) = self.standing();
            if n[0] == 0 || n[1] == 0 { return if n[0] > 0 { 0 } else { 1 }; }
            let mut best: Vec<usize> = vec![];
            let mut t = f64::INFINITY;
            for (i, u) in self.units.iter().enumerate() {
                if !u.alive { continue; }
                if u.next < t - 1e-9 { t = u.next; best.clear(); }
                if (u.next - t).abs() <= 1e-9 { best.push(i); }
            }
            // MEASURED (109 recorded Deep Water Bombs): an item that goes off takes its own place in the turn order, one of
            // its layer's turn intervals after laying (ASSUMED: before a unit due at the same moment)
            if let Some(i) = (0..self.traps.len()).filter(|&i| self.traps[i].at.map_or(false, |a| a <= t + 1e-9))
                .min_by(|&a, &b| self.traps[a].at.partial_cmp(&self.traps[b].at).unwrap()) {
                let x = self.traps.remove(i);
                for k in x.fuse { self.falls.clear(); self.proc(x.by, k, x.cell, 1); }
                self.drain();
                let (n, _) = self.standing();
                if n[0] == 0 || n[1] == 0 { return if n[0] > 0 { 0 } else { 1 }; }
                continue;
            }
            // units due at the same moment act in random order
            let u = best[self.rng.int(best.len())];
            let round = ((t / window) - 1e-9).ceil().max(1.0) as i32;
            if round != self.round { self.round = round; self.say(|s| { let n = s.standing().0; format!("round {} (standing A {}, B {})", s.round, n[0], n[1]) }); self.new_round(); }
            if round > MAX_ROUND { let (_, hp) = self.standing(); return if hp[0] >= hp[1] { 0 } else { 1 }; }
            self.turn(u);
            self.after_turn(u, t);
            let (n, _) = self.standing();
            if n[0] == 0 || n[1] == 0 { return if n[0] > 0 { 0 } else { 1 }; }
        }
    }

    /// The holder's next turn comes one of its turn intervals after `t`.
    fn after_turn(&mut self, u: usize, t: f64) {
        let m = self.mon(u);
        self.units[u].next = t + 100000.0 / (m.speed * (1.0 + self.modsum(u, "SpeedScale")).max(0.1)).max(1.0).sqrt();
        let next = self.units[u].next;
        for x in self.traps.iter_mut().filter(|x| x.by == u && x.at.is_none() && !x.fuse.is_empty()) { x.at = Some(next); }
    }

    fn standing(&self) -> ([usize; 2], [f64; 2]) {
        let (mut n, mut hp, mut max) = ([0usize; 2], [0.0; 2], [0.0; 2]);
        for u in &self.units {
            if u.owner.is_some() { continue; }
            let m = &self.d.monsters[&u.m];
            max[u.side] += m.hp;
            if u.alive { n[u.side] += 1; hp[u.side] += u.hp + u.shield + u.guard; }
        }
        (n, [hp[0] / max[0].max(1.0), hp[1] / max[1].max(1.0)])
    }
}

/// One fight. Group `a` stands as team key 0 (bottom), `b` as team key 127 (top, turned half a circle). Winner 0 = a, 1 = b.
pub fn fight(d: &Data, rules: &Rules, a: i32, b: i32, seed: u32, log: Option<&mut Vec<String>>) -> Outcome {
    let mut f = Fight { d, rules, rng: Rng::new(seed), units: vec![], traps: vec![], round: 1, occ: vec![0; GN], acting: usize::MAX,
        log: log.as_ref().map(|_| vec![]), falls: HashMap::new(), later: vec![], now: None, scorch: HashMap::new(), eyes: 0,
        el: 0, sid: 0, pending: vec![], affix: false, tag: String::new(), probe: None, probed: (None, [0; 8], vec![]), ties: vec![], nbest: 0, sink: None, events: vec![], mv_over: None };
    for (side, g) in [a, b].into_iter().enumerate() {
        for &(mid, x, y) in &d.groups[&g] {
            let body = &d.monsters[&mid].body;
            let across = body.iter().map(|c| c.0).max().unwrap() + body.iter().map(|c| c.0).min().unwrap();
            let span = body.iter().map(|c| c.1).max().unwrap() + body.iter().map(|c| c.1).min().unwrap();
            let want = if side == 0 { (ANCHOR.0 + x, ANCHOR.1 + y) } else { (ANCHOR.0 - x - across, ANCHOR.1 + MIRROR - y - span) };
            let u = f.spawn(mid, side, (0, 0), None, 0, vec![]);
            f.lift(u);
            let p = f.near_free(u, want).expect("no room for a monster");
            f.place(u, p);
        }
    }
    if let Some(share) = rules.get(29).map(|b| b.val("share")) {
        // Soul Protection: part of the HP turns into a shield before the fight
        for u in &mut f.units { u.shield = u.hp * share; u.hp -= u.shield; }
    }
    for u in 0..f.units.len() { f.open(u); }
    f.water();
    f.drain();
    let window = f.units.iter().map(|u| u.next).fold(0.0, f64::max);   // one combat round of the slowest unit
    let winner = f.finish(window);
    let (left, hp) = f.standing();
    let rounds = f.round.min(MAX_ROUND);
    if let Some(out) = log { out.extend(f.log.take().unwrap_or_default()); }
    Outcome { winner, rounds, left, hp }
}

/// Test aid: play a recorded fight's moves with the engine's damage rules. Every unit is put where, and at the
/// health, the recording has it before each attack, so only what an attack does is the engine's.
/// Script lines: `R round` | `M key x y` (moved) | `U key monster x y` | `S key x y hp` (hp <= 0: fallen) | `C key skill x y n`
pub fn replay(d: &Data, rules: &Rules, a: i32, b: i32, script: &str, seed: u32) -> Vec<String> {
    let mut f = Fight { d, rules, rng: Rng::new(seed), units: vec![], traps: vec![], round: 1, occ: vec![0; GN], acting: usize::MAX,
        log: Some(vec![]), falls: HashMap::new(), later: vec![], now: None, scorch: HashMap::new(), eyes: 0,
        el: 0, sid: 0, pending: vec![], affix: false, tag: String::new(), probe: None, probed: (None, [0; 8], vec![]), ties: vec![], nbest: 0, sink: None, events: vec![], mv_over: None };
    let mut keys: HashMap<i32, usize> = HashMap::new();
    // whole-fight replay: whose turn is open, and what each unit had left when the recording says it fell
    let (mut open, mut fell): (Option<usize>, HashMap<usize, f64>) = (None, HashMap::new());
    // `H n`: copy the recording for n combat rounds only, then the engine finishes the fight by itself
    let (mut hand, mut window, mut now): (Option<i64>, f64, f64) = (None, 0.0, 0.0);
    for line in script.lines() {
        let mut it = line.split_whitespace();
        let Some(kind) = it.next() else { continue };
        let n: Vec<i64> = it.map(|x| x.parse().unwrap_or(0)).collect();
        match kind {
            "U" => {
                let side = n.get(4).map_or_else(|| if d.groups[&a].iter().any(|g| g.0 == n[1] as i32) { 0 } else { debug_assert!(d.groups[&b].iter().any(|g| g.0 == n[1] as i32)); 1 }, |&x| (x != 0) as usize);
                if !d.monsters.contains_key(&(n[1] as i32)) { continue; }
                // a summon the engine has already made itself answers to the recording's key
                if let Some(u) = (0..f.units.len()).find(|&u| f.units[u].owner.is_some() && f.units[u].alive && f.units[u].m == n[1] as i32 && !keys.values().any(|&v| v == u)) {
                    keys.insert(n[0] as i32, u);
                    continue;
                }
                let u = f.spawn(n[1] as i32, side, (n[2] as i32, n[3] as i32), None, 0, vec![]);
                f.open(u);
                keys.insert(n[0] as i32, u);
            }
            "H" => hand = Some(n[0]),
            "R" => {
                if hand.map_or(false, |h| n[0] > h) { break; }
                f.round = n[0] as i32;
                f.new_round();
            }
            "S" => {
                let Some(&u) = keys.get(&(n[0] as i32)) else { continue };
                f.lift(u);
                f.units[u].alive = n[3] > 0;
                if f.units[u].alive {
                    f.units[u].hp = n[3] as f64;
                    let p = (n[1] as i32, n[2] as i32);
                    f.place(u, p);
                }
            }
            // a recorded move: ground items answer it
            "M" => {
                let Some(&u) = keys.get(&(n[0] as i32)) else { continue };
                if !f.units[u].alive { continue; }
                let (was, p) = (f.units[u].pos, (n[1] as i32, n[2] as i32));
                f.lift(u);
                f.place(u, p);
                f.scorch.retain(|k, _| k.0 != u);      // its turn has come round again
                if p != was { f.traps_on(u, Some(was)); }
                f.drain();
            }
            // what would the engine do here? `Q key skill budget standx standy aimx aimy n attacked`
            "Q" => {
                let Some(&u) = keys.get(&(n[0] as i32)) else { continue };
                if !f.units[u].alive { continue; }
                let Some(k) = f.units[u].skills.iter().copied().find(|&k| d.skills[k].id == n[1] as i32) else { continue };
                let stand = (n[3] as i32, n[4] as i32);
                f.probe = Some((stand, (n[5] as i32, n[6] as i32)));
                f.probed = (None, [0; 8], vec![]);
                f.ties = vec![];
                let reach = f.reachable(u, n[2] as i32).iter().any(|r| r.0 == stand);
                let from = f.units[u].pos;
                let mut budget = n[2] as i32;
                if n.get(8).map_or(true, |&x| x != 0) && f.lays(&d.skills[k]) { if let Some((p, steps)) = f.retreat_to(u, budget) { budget -= steps; f.lift(u); f.place(u, p); } }
                let got = f.choose(u, &d.skills[k], budget);
                if f.units[u].pos != from { f.lift(u); f.place(u, from); }
                let ties: String = f.ties.iter().map(|t| format!("{},{},{},{};", (t.0).0, (t.0).1, (t.1).0, (t.1).1)).collect();
                let out = format!("Q {} {} | {} | {:?} | {:?} | {:?} | {}", n[7], reach as u8, f.probed.2.join(","), f.probed.0, got.map(|_| f.probed.1), format!("{:?}", got.map(|g| (g.0, g.2))) + &format!(" n={}", f.nbest), ties);
                f.say(|_| out);
                f.probe = None;
            }
            // the way a recorded cast left it facing: `F key aimx aimy`
            "F" => {
                let Some(&u) = keys.get(&(n[0] as i32)) else { continue };
                let p = f.units[u].pos;
                f.units[u].face = f.facing(u, (n[1] as i32 - p.0, n[2] as i32 - p.1));
            }
            // and where would it walk with nothing in reach? `A key budget x y n`
            "A" => {
                let Some(&u) = keys.get(&(n[0] as i32)) else { continue };
                if !f.units[u].alive { continue; }
                let from = f.units[u].pos;
                f.approach(u, n[1] as i32);
                let p = f.units[u].pos;
                f.say(|_| format!("A {} {} {} {} {}", n[4], p.0, p.1, n[2], n[3]));
                f.lift(u);
                f.place(u, from);
            }
            // Whole-fight lines: recorded turns, moves and aims; damage, statuses and deaths are the engine's.
            // `G` the fight starts | `T key` its turn | `P key x y` put | `W key x y` walks | `D key skill x y` casts |
            // `B x y` a ground item goes off | `X key` fell in the recording | `Z` what everyone has left
            "G" => {
                window = f.units.iter().map(|u| u.next).fold(0.0, f64::max);
                if let Some(share) = rules.get(29).map(|b| b.val("share")) {
                    for u in &mut f.units { u.shield = u.hp * share; u.hp -= u.shield; }
                }
                f.water();
                f.drain();
            }
            "T" => {
                if let Some(u) = open.take() { if f.units[u].alive { f.turn_end(u); let t = f.units[u].next; f.after_turn(u, t); } }
                let Some(&u) = keys.get(&(n[0] as i32)) else { continue };
                if f.units[u].alive { now = now.max(f.units[u].next); if f.turn_start(u) { open = Some(u); } else if f.units[u].alive { let t = f.units[u].next; f.after_turn(u, t); } }
            }
            "P" | "W" => {
                let Some(&u) = keys.get(&(n[0] as i32)) else { continue };
                let p = (n[1] as i32, n[2] as i32);
                if !f.units[u].alive || f.units[u].pos == p { continue; }
                if kind == "W" { f.walk(u, p); f.drain(); } else { f.lift(u); f.place(u, p); }
            }
            "D" => {
                let Some(&u) = keys.get(&(n[0] as i32)) else { continue };
                if !f.units[u].alive { f.say(|_| "lost cast".into()); continue; }
                let id = n[1] as i32;
                let found = f.units[u].skills.iter().copied().find_map(|k| if d.skills[k].id == id { Some(k) } else { d.skills[k].alts.iter().map(|a| a.0).find(|&v| d.skills[v].id == id) });
                let Some(k) = found else { f.say(|_| "lost cast".into()); continue };
                // the cast uses up the Technique as in a fight: its cooldown and its uses carry on after a hand-over
                if let Some(i) = f.units[u].skills.iter().position(|&s| s == k || d.skills[s].alts.iter().any(|a| a.0 == k)) {
                    f.units[u].last[i] = f.units[u].turns;
                    f.units[u].used[i] += 1;
                }
                let sk = &d.skills[k];
                if sk.switch { f.units[u].form = 3 - f.units[u].form; }
                let (pos, target) = (f.units[u].pos, (n[2] as i32, n[3] as i32));
                let facing = if target == pos { f.units[u].face } else { f.facing(u, (target.0 - pos.0, target.1 - pos.1)) };
                f.falls.clear();
                if !sk.switch { f.perform(u, sk, pos, target, facing); }
            }
            "B" => {
                let c = (n[0] as i32, n[1] as i32);
                if let Some(i) = (0..f.traps.len()).find(|&i| f.traps[i].cell == c && !f.traps[i].fuse.is_empty()) {
                    let x = f.traps.remove(i);
                    for k in x.fuse { f.falls.clear(); f.proc(x.by, k, x.cell, 1); }
                    f.drain();
                }
            }
            "X" => {
                if hand.is_some() { continue; }      // then only the engine's own damage may kill
                let Some(&u) = keys.get(&(n[0] as i32)) else { continue };
                if open == Some(u) { open = None; }
                let left = if f.units[u].alive { f.units[u].hp + f.units[u].shield + f.units[u].guard } else { 0.0 };
                fell.insert(u, left);
                f.lift(u);
                f.units[u].alive = false;
            }
            "Z" => {
                let mut got: Vec<(i32, usize)> = keys.iter().map(|(&k, &u)| (k, u)).collect();
                got.sort();
                for (k, u) in got {
                    let x = &f.units[u];
                    let now = if x.alive { x.hp + x.shield + x.guard } else { 0.0 };
                    let line = format!("Z {} {} {:.0} {:.0} {}", k, x.side, d.monsters[&x.m].hp, fell.get(&u).copied().unwrap_or(now), fell.contains_key(&u) as u8);
                    f.say(|_| line);
                }
            }
            "C" => {
                let Some(&u) = keys.get(&(n[0] as i32)) else { continue };
                if !f.units[u].alive { continue; }
                let Some(k) = f.units[u].skills.iter().copied().find(|&k| d.skills[k].id == n[1] as i32) else { continue };
                let sk = &d.skills[k];
                let (pos, target) = (f.units[u].pos, (n[2] as i32, n[3] as i32));
                let facing = f.facing(u, (target.0 - pos.0, target.1 - pos.1));
                f.say(|_| format!("cast {}", n[4]));
                f.falls.clear();
                f.resolve(u, sk, pos, target, facing, Src::Skill, 0);
                for &s in &sk.gain { if f.units[u].alive { f.apply(u, u, s); } }
                f.drain();
            }
            _ => {}
        }
    }
    if hand.is_some() {
        if let Some(u) = open.take() { if f.units[u].alive { f.turn_end(u); let t = f.units[u].next; f.after_turn(u, t); } }
        // a unit the game killed and the engine kept had no turns meanwhile: it does not get them back
        for u in 0..f.units.len() { while f.units[u].alive && f.units[u].next < now - 1e-9 { let t = f.units[u].next; f.after_turn(u, t); } }
        let w = f.finish(window);
        f.say(|_| format!("W {w}"));
    }
    f.log.take().unwrap_or_default()
}
