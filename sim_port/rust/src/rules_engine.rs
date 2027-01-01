// Rule-driven fight engine in Rust: port of sim_port/rules/engine_rules.mjs (itself the hand-written engine with every skill / charm
// special case replaced by an interpreter over rows of rules*.json). GENERATED from lib.rs by rules/rust_gen/gen_rules_engine.py, then kept as source.
// The hand-written engine in lib.rs is untouched. Parity: rules/test_rust_parity.mjs (bit-identical to the JS rules engine).
use crate::json::{self, Json};
use std::collections::HashMap;
use std::sync::Arc as Rc;

#[path = "rules_engine/guest.rs"]
mod guest;
use guest::{GuestLink, GuestStage};

pub const PAD: i32 = 24;
const GH: usize = 112;          // maps reach square 58; plus the padding on both sides
const GN: usize = 112 * 112;
const FACES: [(i32, i32); 4] = [(0, 1), (0, -1), (-1, 0), (1, 0)];
pub const EL_FIRE: usize = 2; pub const EL_WATER: usize = 1; pub const EL_WIND: usize = 0; pub const EL_LIGHT: usize = 3; pub const EL_NONE: usize = 5;
const ELN: [&str; 5] = ["Wind", "Water", "Fire", "Light", "Dark"];
const R_MORE_HIT: u8 = 1; const R_SAFER: u8 = 2; const R_MOVE: u8 = 3; const R_TDIST: u8 = 4; const R_LOWHP: u8 = 5; const R_ENEMYPOS: u8 = 6; const R_PRIOR_TARGET: u8 = 7; const R_MORE_HIT_STATUS: u8 = 8; const R_STAY_AWAY: u8 = 9; const R_CLOSE_MATE: u8 = 10; const R_FRIEND_HP: u8 = 11; const R_BIG: u8 = 12; const R_BIG_COVER: u8 = 13;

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
#[derive(Clone, PartialEq)]
pub struct Shape { leap: bool, range: Vec<(i32, i32)>, near: bool, anchor: i32, waves: usize, pick: Vec<(i32, i32)>, areas: Vec<Vec<(i32, i32)>> }
pub struct Geo { c: usize, cells: Vec<i32>, same: Vec<u8>, off: Vec<i32>, k: usize, np: usize, pick: Vec<i32>, r: i32 }
#[derive(Clone, Copy, PartialEq)]
pub enum Mode { Balls, Hop, Once, Each, Single, Waves, SelfBuff, Summon }
#[derive(Clone)]
pub enum Post { Chain { jumps: i32, range: i32, revisit: bool }, Pull { radius: i32, skip_resil: bool }, Buff }
/// timed stat buff (self) or debuff (enemy): a status entity with FightStatusProp (mechanics.py); `mods` are (prop, value) already scaled by rank
#[derive(Clone)]
pub struct BuffDef { leech: f64, id: i32, self_: bool, rounds: i32, max: i32, add: i32, chance: f64, er: bool, mods: Vec<(String, f64)>, debuff: bool, taunt: bool, next: bool, start: bool, red_boost: f64, root: bool, wet: bool, blind: f64, lac: Option<KHit>, dodge: f64, pos: bool, ail: bool, dispel: bool }
/// damage tick left on struck enemies: round-start or on-action status (mechanics.py)
pub struct DotDef { id: i32, turns: i32, chance: f64, er: bool, el: usize, fr: f64, fx: f64 }
#[derive(Clone, Copy)]
pub struct SummonDef { life: i32, atk_mult: f64, factor: f64, el: usize, count: i32, once: bool }
#[derive(Clone)]
pub struct GridSummon { turns: i32, atk_mult: f64, factor: f64, el: usize }
pub struct SkillDef { pvp: f64, dash: i32, step_back: i32, tp_adj: bool, hits_rand: i32, fall_skip: i32, ball_r: i32, hp_bonus: Option<HpBonus>, hit_f: Vec<f64>, pub id: i32, pub name: String, el: usize, cd: i32, mode: Mode, hits_n: i32, control: f64, falloff: f64, burst_mult: f64, post: Vec<Post>, fr: f64, fx: f64, shape: usize, geo: usize, buffs: Vec<Rc<BuffDef>>, dots: Vec<DotDef>, fall_pow: Vec<f64>, break_v: f64, shields: Vec<ShieldDef>, heal: Option<(f64, f64)>, summon: Option<SummonDef>, control_each: bool, slices: Vec<usize>, zero_cd: bool, precast: bool, counter: Option<CounterState>, units: Option<UCast>, rank: i32, kit: SkillKit, fr2: f64, fx2: f64, single: bool, ally: Option<party::AllyDef>, move_prio: Option<(i32, i32)>, own_prio: Option<(i32, i32)>, no_keep: bool }
/// shield status (survival): amount = (int)(Defence x by_def) + (int)fixed, then the shield stat modifiers (BattleFormulaHandler.HandleAndAdditionStatusProps)
pub struct ShieldDef { id: i32, rounds: i32, by_def: f64, fixed: f64, by_hp: f64 }
#[derive(Clone)]
pub struct ShieldState { id: i32, amount: f64, left: i32, back: bool }
// ---- kit: conditional mechanics of Charms and Techniques (rows written by rules/kit.py; mirror of addKit / skillKit in engine_rules.mjs)
#[derive(Clone, Copy)]
pub struct KHit { fr: f64, fx: f64, el: usize, by_def: bool }
#[derive(Clone)]
pub struct CounterState { h: KHit, r: i32, stun: f64, chance: f64, charges: i32, turns: i32, live: f64, tech: bool }
#[derive(Clone)]
struct KCounter { block: bool, chance: f64, near: i32, every: i32, around_me: bool, r: i32, h: KHit, buffs: Vec<Rc<BuffDef>> }
#[derive(Clone)]
struct KLow { buffs: Vec<Rc<BuffDef>>, below: f64, shields: Vec<Rc<ShieldDef>>, once: bool, burst: Option<(i32, i32, KHit, f64)> }
#[derive(Clone)]
struct KAura { r: i32, h: Option<KHit>, buffs: Vec<Rc<BuffDef>>, lo: i32, hi: i32 }
#[derive(Clone)]
struct KTurn { first: i32, count: i32, per_el: Option<usize>, b: Rc<BuffDef> }
/// action of an event row (mkAct in engine_rules.mjs)
#[derive(Clone, Copy, PartialEq)]
enum AK { Buff, Hit, Over, Orb, Heal, Cd, Unstack, Dispel, Stack, Zeal, Dot, Tick, OverShield, Spawn, AdvUnit, UnitShield, MyShield, Knock, Consume, Warp, Ground, FireHeal, FireStacks, Mine, Recast, CapBuff, Fusion, Rime }
#[derive(Clone)]
struct KAct { ids: Vec<i32>, k: AK, w: bool, who: u8, at: bool, r: i32, sq: bool, pick: i32, n: i32, id: i32, frac: f64, add: f64, flat: f64, p: f64, need: i32, mul: bool, late: f64, ev: String, stacks: bool, quiet: bool, unit: i32, by_hp: f64, fixed: f64, red: f64, acts: Vec<KAct>, b: Option<Rc<BuffDef>>, h: Option<KHit>, heal: (f64, f64) }
/// something happens (ev) -> actions
#[derive(Clone)]
pub struct KOn { ev: String, el: i32, single: bool, crit: bool, need: i32, no: i32, p: f64, er: bool, every: i32, lim: i32, unit: f64, reset: bool, r: i32, sure: i32, sure2: i32, moving: bool, acts: Vec<KAct>, w: bool }
/// more damage for every share of max HP the target has lost (hp_bonus of the row)
#[derive(Clone, Copy)]
pub struct HpBonus { unit: f64, per: f64, max: f64 }
/// a heal's two factors as the game holds them: whole ten-thousandths / whole points, fractions dropped after each step (CalcSkillProps; facts AF017)
fn heal_raw(h: &Json, k_hp: f64, k_fixed: f64, base: f64) -> (f64, f64) {
    let raw = |x: f64| (x * 1e4).round();
    let (by_hp, fixed) = (raw(h.get("by_hp").get("v").f()), raw(h.get("fixed").get("v").f()));
    ((by_hp * raw(k_hp) / 1e4).trunc() / 1e4, ((base * raw(k_fixed) / 1e4).trunc() * fixed / 1e4).trunc())
}
fn hp_bonus_of(r: &Json) -> Option<HpBonus> { if !r.has("hp_bonus") { return None; } let v = r.get("hp_bonus").get("v"); Some(HpBonus { unit: v.get("unit").f(), per: v.get("per").f(), max: v.get("max").f() }) }
/// conditional bonus on Technique damage, or conditional damage reduction
#[derive(Clone)]
pub struct KMod { own_turn: bool, own_max: i32, foe_deb: bool, lost_u: f64, lost_max: f64, single: bool, el: i32, above: f64, near_r: i32, near_max: i32, orbs: i32, need: i32, type_per: f64, type_max: i32, over_r: i32, over_n: i32, add: f64, flat: f64 }
#[derive(Clone, Copy)]
pub struct KHex { add: f64, flat: f64, frac: f64, rounds: i32 }
#[derive(Clone)]
struct OnSt { cnt: i32, used: i32, acc: f64 }
/// conditional effects of the Charms in a set, merged
#[derive(Clone, Default)]
pub struct Kit {
    vigil: f64, aegis: Option<(f64, f64)>, revive: Option<(f64, f64, i32)>,
    push_immune: f64, anchor: Option<(i32, f64)>, shadow: Option<(Rc<BuffDef>, i32)>, fiend: Option<(i32, i32, i32)>,
    counters: Vec<KCounter>, boost_add: f64, boost_flat: f64, reflect: Vec<(usize, f64, f64)>, sigil: Vec<(f64, f64, f64)>, hurt: Vec<(bool, Rc<BuffDef>)>, shield_buffs: Vec<Rc<BuffDef>>,
    lac_add: f64, lac_flat: f64, lac_cast: Vec<i32>, pyre: Option<(i32, f64, f64, i32, i32)>, store: Option<(f64, f64, i32)>, precharge: i32, frost: Option<(Rc<BuffDef>, (f64, f64))>, surge: Option<(f64, f64, i32)>, burn_more: i32, rhythm: Option<(f64, Rc<BuffDef>, (f64, f64))>, phoenix: Option<(i32, f64, f64, i32, i32, f64)>, shield_break: Vec<(i32, KHit, Vec<Rc<BuffDef>>, bool, i32)>, low_hp: Vec<KLow>, start_shield: Vec<(i32, f64, Option<Rc<ShieldDef>>, f64, bool)>, hp_cost: f64, heal_shield: Option<(i32, i32)>,
    debuff_add: f64, debuff_flat: f64, taunt_red: f64, taunt_flat: f64, cold: Vec<(f64, f64, f64)>, hp_lost: Vec<(f64, Rc<BuffDef>)>, turn: Vec<KTurn>, idle: Vec<Rc<BuffDef>>, kill: Vec<Rc<BuffDef>>,
    hit_buffs: Vec<(Option<usize>, Rc<BuffDef>)>, aura: Vec<KAura>, suck: f64, suck_flat: f64, suck_cap: f64, charge_start: i32, charge_gain: i32, charge_cap: i32, charge_buffs: Vec<(i32, Rc<BuffDef>)>, stats: Vec<(String, f64)>,
    charge_el: Vec<(usize, i32, i32)>, own_end: Vec<(i32, KHit, i32, Rc<BuffDef>)>, own_start: Vec<(i32, Vec<Rc<BuffDef>>)>,
    on: Vec<KOn>, mods: Vec<KMod>, reds: Vec<KMod>, ign: Option<(f64, f64, f64, f64)>, orb_add: f64, orb_flat: f64, orb_more: Option<(f64, i32)>, orb_echo: i32, crown: Option<(i32, Rc<BuffDef>)>, lethal: Vec<Rc<BuffDef>>,
    dot_add: f64, dot_flat: f64, sum: Vec<KSum>, per_heal: Vec<(i32, Rc<BuffDef>)>, pot_buff: Option<Rc<BuffDef>>, guard: Option<(i32, f64, i32, i32)>, with_unit: Vec<Rc<BuffDef>>,
}
/// what a Charm does to summoned units
#[derive(Clone)]
pub struct KSum { mods: Vec<(String, f64)>, first: Vec<(String, f64)>, life: i32, cost: f64 }
/// a Technique of a summoned unit / the unit itself at one rank (rows: summons.py; mirror of unitDef in engine_rules.mjs)
pub struct UTech { id: i32, el: usize, cd: i32, mode: Mode, hits_n: i32, falloff: f64, slices: Vec<usize>, fr: f64, fx: f64, control: f64, buffs: Vec<Rc<BuffDef>>, zero: bool, shape: usize, geo: usize, heal: Option<(f64, f64)>, heal_all: bool, heal_r: i32 }
pub struct UDef { id: i32, key: String, far: bool, mv: i32, body: Vec<(i32, i32)>, centre: (f64, f64), mul: [f64; 4], add: [f64; 4], stats: Vec<(String, f64)>, enter: Option<(KHit, i32, f64, bool)>, shell: Option<(i32, f64)>, crit: Option<(KHit, i32)>, follow: Option<(KHit, i32, i32, i32)>, again: Option<(i32, f64)>, sure: Option<(i32, f64, f64)>, vigil: f64, advance: Option<(f64, i32)>, aura: Option<(Rc<BuffDef>, i32)>, skills: Vec<UTech> }
/// how a Technique summons
#[derive(Clone)]
pub struct UCast { unit: i32, n: i32, life: i32, at: u8, stealth: bool, wait: bool, once: bool }
const MAIN4: [&str; 4] = ["MaxHp", "Attack", "Defence", "Speed"];
pub struct UStat { key: String, s: HashMap<String, f64>, dmg: f64, red: f64 }
#[derive(Clone)]
pub struct Own { owner: usize, def: Rc<UDef>, st: Rc<UStat>, life: i32, stealth: bool, sh: Option<(f64, i32, f64)>, vig: bool, fol: i32, immune: bool }
impl Kit {
    fn merge(&mut self, o: &Kit) {
        if o.push_immune > 0.0 { self.push_immune = o.push_immune; } if o.anchor.is_some() { self.anchor = o.anchor; }
        self.counters.extend(o.counters.iter().cloned()); self.boost_add += o.boost_add; self.boost_flat += o.boost_flat; self.reflect.extend(o.reflect.iter().cloned()); self.sigil.extend(o.sigil.iter().cloned());
        self.hurt.extend(o.hurt.iter().cloned()); self.shield_buffs.extend(o.shield_buffs.iter().cloned()); self.shield_break.extend(o.shield_break.iter().cloned()); self.low_hp.extend(o.low_hp.iter().cloned());
        if o.vigil > 0.0 { self.vigil = o.vigil; } if o.aegis.is_some() { self.aegis = o.aegis; } if o.revive.is_some() { self.revive = o.revive; } self.start_shield.extend(o.start_shield.iter().cloned()); if o.hp_cost > 0.0 { self.hp_cost = o.hp_cost; } self.burn_more += o.burn_more; self.lac_add += o.lac_add; self.lac_flat += o.lac_flat; self.lac_cast.extend(o.lac_cast.iter().cloned()); self.precharge += o.precharge; if o.pyre.is_some() { self.pyre = o.pyre; } if o.store.is_some() { self.store = o.store; } if o.frost.is_some() { self.frost = o.frost.clone(); } if o.surge.is_some() { self.surge = o.surge; } if o.rhythm.is_some() { self.rhythm = o.rhythm.clone(); } if o.phoenix.is_some() { self.phoenix = o.phoenix; } if o.heal_shield.is_some() { self.heal_shield = o.heal_shield; }
        self.debuff_add += o.debuff_add; self.debuff_flat += o.debuff_flat; self.taunt_red += o.taunt_red; self.taunt_flat += o.taunt_flat; self.cold.extend(o.cold.iter().cloned()); self.hp_lost.extend(o.hp_lost.iter().cloned());
        self.turn.extend(o.turn.iter().cloned()); self.idle.extend(o.idle.iter().cloned()); self.kill.extend(o.kill.iter().cloned()); self.hit_buffs.extend(o.hit_buffs.iter().cloned()); self.aura.extend(o.aura.iter().cloned());
        self.suck += o.suck; self.suck_flat += o.suck_flat; if o.suck_cap > 0.0 { self.suck_cap = o.suck_cap; } self.charge_start += o.charge_start; self.charge_gain += o.charge_gain; self.charge_cap = self.charge_cap.max(o.charge_cap);
        self.charge_buffs.extend(o.charge_buffs.iter().cloned()); self.stats.extend(o.stats.iter().cloned());
        self.charge_el.extend(o.charge_el.iter().cloned()); self.own_end.extend(o.own_end.iter().cloned()); self.own_start.extend(o.own_start.iter().cloned());
        self.on.extend(o.on.iter().cloned()); self.mods.extend(o.mods.iter().cloned()); self.reds.extend(o.reds.iter().cloned()); if o.ign.is_some() { self.ign = o.ign; } self.orb_add += o.orb_add; self.orb_flat += o.orb_flat;
        if o.orb_more.is_some() { self.orb_more = o.orb_more; } if o.orb_echo > 0 { self.orb_echo = o.orb_echo; } if o.crown.is_some() { self.crown = o.crown.clone(); } self.lethal.extend(o.lethal.iter().cloned());
        if o.shadow.is_some() { self.shadow = o.shadow.clone(); } if o.fiend.is_some() { self.fiend = o.fiend; }
        self.dot_add += o.dot_add; self.dot_flat += o.dot_flat; self.sum.extend(o.sum.iter().cloned()); self.per_heal.extend(o.per_heal.iter().cloned()); if o.pot_buff.is_some() { self.pot_buff = o.pot_buff.clone(); } if o.guard.is_some() { self.guard = o.guard; } self.with_unit.extend(o.with_unit.iter().cloned());
    }
}
/// extra behaviour of single Techniques
#[derive(Clone, Default)]
pub struct SkillKit { counter_tech: bool, gather: Vec<(i32, i32)>, jump: Option<(i32, i32)>, next_cast: Option<(f64, f64, usize)>, self_adv: Option<(f64, f64)>, mines: Option<(i32, i32, KHit)>, fire_absorb: Option<(i32, f64, f64)>, fire_bonus: Option<(i32, f64)>, fire_extra: Option<(i32, KHit)>, burn: Option<(f64, i32, KHit)>, again: Option<(bool, f64, i32)>, ero_tick: i32, ero_burst: bool, dmg_shield: Option<(i32, f64, f64, i32)>, ramp: Option<(f64, i32)>, def_diff: Option<(f64, f64, f64)>, spend_shield: bool, charge_need: i32, charge_add: f64, recast_need: i32, react: Option<(i32, Rc<BuffDef>)>, charge_all: f64, charge_hit: i32, cold_buff: Option<(i32, Rc<BuffDef>)>, execute: Option<(f64, f64)>,
    diff_spd: bool, on: Vec<KOn>, mods: Vec<KMod>, reds: Vec<KMod>, next_vul: f64, aura: Option<(KHit, Rc<BuffDef>)>, suck: f64, suck_need: i32, recast_p: f64, recast_n: i32, also: Vec<(KHit, bool, i32, bool)>, hop: i32, hex: Option<KHex>, orbs: i32, orb_h: Option<KHit>, state_need: i32, state_add: f64,
    low_heal: Option<(f64, (f64, f64))>, ward: Option<(f64, f64, f64)>, heal_below: f64, heal_add: f64, per_debuff: Option<(KHit, i32)>, leave: Vec<(f64, Vec<KAct>)>, etch: Option<(f64, f64)>, clone: Option<(i32, f64, f64, f64)> }
/// what the readers of rows need: a hit and a heal at the row's rank
struct Mk<'a> { hit: &'a dyn Fn(&Json) -> KHit, heal: &'a dyn Fn(&Json) -> (f64, f64), rank: i32, hp_curve: f64 }
fn pv(o: &Json, k: &str) -> f64 { if !o.has(k) { return 0.0; } let x = o.get(k); match x { Json::Num(v) => *v, Json::Null => 0.0, _ => x.get("v").f() } }
fn oi(o: &Json, k: &str, d: i32) -> i32 { if o.has(k) { o.get(k).i() } else { d } }
fn ob(o: &Json, k: &str) -> bool { o.has(k) && o.get(k).b() }
fn oel(o: &Json) -> i32 { if o.has("el") { el_index(o.get("el").s()) as i32 } else { -1 } }
fn mk_act(a: &Json, mk: &Mk) -> KAct {
    let k = match a.get("k").s() { "buff" => AK::Buff, "hit" => AK::Hit, "over" => AK::Over, "orb" => AK::Orb, "heal" => AK::Heal, "cd" => AK::Cd, "unstack" => AK::Unstack, "dispel" => AK::Dispel, "stack" => AK::Stack, "zeal" => AK::Zeal, "dot" => AK::Dot, "tick" => AK::Tick, "over_shield" => AK::OverShield, "spawn" => AK::Spawn, "adv_unit" => AK::AdvUnit, "unit_shield" => AK::UnitShield, "myshield" => AK::MyShield, "knock" => AK::Knock, "consume" => AK::Consume, "warp" => AK::Warp, "ground" => AK::Ground, "fire_heal" => AK::FireHeal, "fire_stacks" => AK::FireStacks, "mine" => AK::Mine, "recast" => AK::Recast, "capbuff" => AK::CapBuff, "fusion" => AK::Fusion, "rime" => AK::Rime, x => panic!("unknown action {}", x) };
    KAct { ids: if a.has("ids") { a.get("ids").arr().iter().map(|x| x.i()).collect() } else { vec![] }, k, w: matches!(k, AK::Hit | AK::Over | AK::Heal), who: if !a.has("who") { 0 } else { match a.get("who").s() { "self" => 1, "near" => 2, _ => 0 } }, at: a.has("at") && matches!(a.get("at"), Json::Str(x) if x == "me"), r: oi(a, "r", 0), sq: ob(a, "sq"), pick: oi(a, "pick", 0), n: oi(a, "n", 1), id: oi(a, "id", 0),
        frac: pv(a, "frac"), add: pv(a, "add"), flat: pv(a, "flat"), p: pv(a, "p"), need: if k == AK::Stack { a.get("at").i() } else { 0 }, mul: ob(a, "mul"), late: pv(a, "late"), ev: if a.has("ev") { a.get("ev").s().to_string() } else { String::new() }, stacks: ob(a, "stacks"), quiet: ob(a, "quiet"), unit: oi(a, "unit", 0), by_hp: pv(a, "by_hp"), fixed: pv(a, "fixed"), red: pv(a, "red"), acts: if a.has("do") { a.get("do").arr().iter().map(|x| mk_act(x, mk)).collect() } else { vec![] },
        b: if a.has("buff") { Some(with_lac(mk_buff(a.get("buff")), a.get("buff"), mk)) } else { None }, h: if a.has("hit") { Some((mk.hit)(a.get("hit"))) } else { None }, heal: if a.has("heal") { (mk.heal)(a.get("heal")) } else { (0.0, 0.0) } }
}
fn mk_on(o: &Json, mk: &Mk) -> KOn {
    let acts: Vec<KAct> = o.get("do").arr().iter().map(|a| mk_act(a, mk)).collect(); let lim = oi(o, "lim", 0); let w = lim == 0 && acts.iter().all(|a| a.w);
    KOn { ev: o.get("ev").s().to_string(), el: oel(o), single: ob(o, "single"), crit: ob(o, "crit"), need: oi(o, "need", 0), no: oi(o, "no", 0), p: pv(o, "p"), er: ob(o, "er"), every: oi(o, "every", 0), lim, unit: pv(o, "unit"), reset: ob(o, "reset"), r: oi(o, "r", 0), sure: oi(o, "sure", 0), sure2: oi(o, "sure2", 0), moving: ob(o, "moving"), acts, w }
}
fn mk_mod(o: &Json) -> KMod {
    let sub = |k: &str, f: &str| if o.has(k) { o.get(k).get(f).i() } else { 0 };
    KMod { own_turn: ob(o, "ownTurn"), own_max: oi(o, "own_types", 0), foe_deb: ob(o, "foe_debuffed"), lost_u: if o.has("lost") { pv(o.get("lost"), "unit") } else { 0.0 }, lost_max: if o.has("lost") { o.get("lost").get("max").f() } else { 0.0 }, single: ob(o, "single"), el: oel(o), above: pv(o, "above"), near_r: sub("near", "r"), near_max: sub("near", "max"), orbs: oi(o, "orbs", 0), need: oi(o, "need", 0), type_per: if o.has("types") { pv(o.get("types"), "per") } else { 0.0 }, type_max: sub("types", "max"), over_r: sub("over", "r"), over_n: sub("over", "n"), add: pv(o, "add"), flat: pv(o, "flat") }
}
fn mk_buff(b: &Json) -> Rc<BuffDef> {
    let flag = |k: &str| b.has(k) && b.get(k).b();
    Rc::new(BuffDef { leech: pv(b, "leech"), root: flag("root"), wet: flag("wet"), blind: pv(b, "blind"), lac: None, dodge: pv(b, "dodge"), red_boost: pv(b, "red_boost"), id: b.get("id").i(), self_: b.get("target").s() == "self", rounds: b.get("rounds").get("v").i(), max: b.get("max_stacks").get("v").i(), add: b.get("add").get("v").i(), chance: b.get("chance").get("v").f(), er: flag("effect_rate"),
        mods: b.get("mods").arr().iter().map(|m| (m.get("prop").s().to_string(), m.get("val").get("v").f())).collect(), debuff: flag("debuff"), taunt: flag("taunt"), next: flag("next_cast"), start: flag("until_start"), pos: flag("pos"), ail: flag("ail"), dispel: flag("dispel") })
}
fn with_lac(mut d: Rc<BuffDef>, b: &Json, mk: &Mk) -> Rc<BuffDef> { if b.has("lac") { Rc::make_mut(&mut d).lac = Some((mk.hit)(b.get("lac"))); } d }
fn mk_buffs(r: &Json) -> Vec<Rc<BuffDef>> { if r.has("buffs") { r.get("buffs").arr().iter().map(mk_buff).collect() } else { vec![] } }
fn mk_shield(x: &Json) -> ShieldDef { ShieldDef { id: x.get("id").i(), rounds: x.get("rounds").get("v").i(), by_def: x.get("by_def").get("v").f(), fixed: x.get("fixed").get("v").f(), by_hp: pv(x, "by_hp") } }
fn slices_of(r: &Json) -> Vec<usize> { if r.has("slices") { r.get("slices").get("v").arr().iter().map(|x| x.i() as usize).collect() } else { vec![] } }
fn mk_kit(ops: &Json, mk: &Mk) -> Kit {
    let mk_hit = mk.hit;
    let mut k = Kit::default(); let v = |o: &Json, n: &str| o.get(n).get("v").f(); let vi = |o: &Json, n: &str| o.get(n).get("v").i();
    for o in ops.arr() { match o.get("op").s() {
        "counter" => k.counters.push(KCounter { block: o.get("when").s() == "block", chance: v(o, "chance"), near: vi(o, "near"), every: o.get("every").i(), around_me: o.get("area").s() == "me", r: o.get("r").i(), h: mk_hit(o.get("hit")), buffs: mk_buffs(o) }),
        "counter_boost" => { k.boost_add += v(o, "add"); k.boost_flat += v(o, "flat"); }
        "reflect" => k.reflect.push((el_index(o.get("el").s()), v(o, "frac"), v(o, "fixed"))),
        "sigil" => k.sigil.push((v(o, "chance"), v(o, "add"), v(o, "flat"))),
        "hurt_buff" => k.hurt.push((o.get("when").s() == "block", mk_buff(o.get("buff")))),
        "shield_buff" => k.shield_buffs.push(mk_buff(o.get("buff"))),
        "shield_break" => k.shield_break.push((vi(o, "r"), mk_hit(o.get("hit")), mk_buffs(o), ob(o, "sq"), oi(o, "knock", 0))),
        "burn_more" => k.burn_more += vi(o, "n"),
        "lac_boost" => { k.lac_add += v(o, "add"); k.lac_flat += v(o, "flat"); k.lac_cast.extend(o.get("cast").arr().iter().map(|x| x.i())); }
        "pyre" => k.pyre = Some((vi(o, "every"), v(o, "add"), v(o, "flat"), vi(o, "max"), vi(o, "r"))),
        "store" => k.store = Some((v(o, "pct"), v(o, "per"), vi(o, "n"))),
        "precharge" => k.precharge += vi(o, "n"),
        "frost" => k.frost = Some((mk_buff(o.get("buff")), (mk.heal)(o.get("heal")))),
        "surge" => k.surge = Some((v(o, "per"), v(o, "frac"), vi(o, "lim"))),
        "rhythm" => k.rhythm = Some((v(o, "above"), mk_buff(o.get("buff")), (mk.heal)(o.get("heal")))),
        "phoenix" => k.phoenix = Some((o.get("id").i(), v(o, "by_hp"), v(o, "fixed"), vi(o, "r"), vi(o, "turns"), v(o, "heal"))),
        "low_hp_shield" => k.low_hp.push(KLow { buffs: mk_buffs(o), below: v(o, "below"), shields: o.get("shields").arr().iter().map(|s| Rc::new(mk_shield(s))).collect(), once: o.has("once") && o.get("once").b(),
            burst: if o.has("burst") { let b = o.get("burst"); Some((b.get("id").i(), vi(b, "r"), mk_hit(b.get("hit")), v(b, "stun"))) } else { None } }),
        "push_immune" => k.push_immune = v(o, "p"),
        "anchor" => k.anchor = Some((vi(o, "n"), v(o, "per"))),
        "ally_vigil" => k.vigil = v(o, "share"),
        "ally_aegis" => k.aegis = Some((v(o, "below"), v(o, "red"))),
        "ally_revive" => k.revive = Some((v(o, "heal"), v(o, "cut"), v(o, "turns") as i32)),
        "start_shield" => k.start_shield.push((o.get("id").i(), if o.has("hp") { v(o, "hp") } else { 0.0 }, if o.has("shield") { Some(Rc::new(mk_shield(o.get("shield")))) } else { None }, pv(o, "fixed"), o.has("back") && o.get("back").b())),
        "start_hp_cost" => k.hp_cost = v(o, "frac"),
        "heal_shield" => k.heal_shield = Some((o.get("id").i(), vi(o, "rounds"))),
        "vs_debuff" => { k.debuff_add += v(o, "add"); k.debuff_flat += v(o, "flat"); }
        "vs_taunt" => { k.taunt_red += v(o, "reduce"); k.taunt_flat += v(o, "flat"); }
        "vs_cold" => k.cold.push((v(o, "reduce"), v(o, "flat"), v(o, "per"))),
        "hp_lost_buff" => k.hp_lost.push((v(o, "unit"), mk_buff(o.get("buff")))),
        "turn_buff" => k.turn.push(KTurn { first: o.get("first").i(), count: o.get("count").i(), per_el: if o.has("per_el") { Some(el_index(o.get("per_el").s())) } else { None }, b: mk_buff(o.get("buff")) }),
        "idle_buff" => k.idle.push(mk_buff(o.get("buff"))),
        "kill_buff" => k.kill.push(mk_buff(o.get("buff"))),
        "hit_buff" => k.hit_buffs.push((if o.has("el") { Some(el_index(o.get("el").s())) } else { None }, mk_buff(o.get("buff")))),
        "foe_turn_end" => { let t = o.get("times").arr(); k.aura.push(KAura { r: vi(o, "r"), h: if o.has("hit") && !o.get("hit").is_null() { Some(mk_hit(o.get("hit"))) } else { None }, buffs: mk_buffs(o), lo: t[0].i(), hi: t[1].i() }); }
        "lifesteal" => { k.suck += v(o, "by_dmg"); k.suck_flat += v(o, "fixed"); k.suck_cap = v(o, "cap"); }
        "charge" => { k.charge_start += o.get("start").i(); k.charge_gain += o.get("gain").i(); k.charge_cap = k.charge_cap.max(o.get("cap").i()); if o.has("buff") { k.charge_buffs.push((o.get("every").i(), mk_buff(o.get("buff")))); } }
        "charge_el" => { k.charge_el.push((el_index(o.get("el").s()), o.get("n").i(), o.get("gain").i())); k.charge_cap = k.charge_cap.max(o.get("cap").i()); }
        "own_turn_end" => k.own_end.push((vi(o, "r"), mk_hit(o.get("hit")), o.get("need").i(), mk_buff(o.get("buff")))),
        "own_turn_start" => k.own_start.push((vi(o, "r"), mk_buffs(o))),
        "stat" => k.stats.push((o.get("prop").s().to_string(), v(o, "v"))),
        "on" => k.on.push(mk_on(o, mk)),
        "mod" => k.mods.push(mk_mod(o)),
        "red" => k.reds.push(mk_mod(o)),
        "ignore_def" => k.ign = Some((v(o, "frac"), v(o, "fixed"), v(o, "per"), v(o, "max"))),
        "orb_boost" => { k.orb_add += v(o, "add"); k.orb_flat += v(o, "flat"); k.orb_more = Some((v(o, "p"), o.get("lim").i())); }
        "orb_echo" => k.orb_echo = o.get("r").i(),
        "crown" => k.crown = Some((vi(o, "every"), mk_buff(o.get("buff")))),
        "dot_boost" => { k.dot_add += v(o, "add"); k.dot_flat += v(o, "flat"); }
        "sum" => { let l = |n: &str| if o.has(n) { o.get(n).arr().iter().map(|m| (m.get("prop").s().to_string(), m.get("val").get("v").f())).collect() } else { vec![] }; k.sum.push(KSum { mods: l("mods"), first: l("first"), life: oi(o, "life", 0), cost: pv(o, "cost") }); }
        "per_heal" => k.per_heal.push((o.get("max").i(), mk_buff(o.get("buff")))),
        "potion_buff" => k.pot_buff = Some(mk_buff(o.get("buff"))),
        "shadow" => k.shadow = Some((mk_buff(o.get("buff")), o.get("cd").i())),
        "fiend" => k.fiend = Some((o.get("n").i(), o.get("unit").i(), mk.rank)),
        "guard" => k.guard = Some((o.get("turn").i(), v(o, "frac"), o.get("unit").i(), mk.rank)),
        "with_unit" => k.with_unit.push(mk_buff(o.get("buff"))),
        "lethal_buff" => k.lethal.push(mk_buff(o.get("buff"))),
        x => panic!("unknown kit op {}", x),
    } }
    k
}
/// (ops, factor of the second hit)
fn mk_skill_kit(r: &Json, mk: &Mk) -> (SkillKit, f64) {
    let mk_hit = mk.hit;
    let mut k = SkillKit::default(); let mut second = 0.0; if !r.has("kit") { return (k, second); }
    let v = |o: &Json, n: &str| o.get(n).get("v").f(); let vi = |o: &Json, n: &str| o.get(n).get("v").i();
    for o in r.get("kit").arr() { match o.get("op").s() {
        "dmg_shield" => k.dmg_shield = Some((o.get("id").i(), v(o, "frac"), v(o, "cap"), vi(o, "rounds"))),
        "ramp" => k.ramp = Some((v(o, "per"), vi(o, "max"))),
        "def_diff" => { k.def_diff = Some((v(o, "unit"), v(o, "per"), v(o, "max"))); k.diff_spd = o.has("prop") && o.get("prop").s() == "Speed"; }
        "spend_shield" => k.spend_shield = true,
        "charge_boost" => { k.charge_need = vi(o, "need"); k.charge_add = v(o, "add"); }
        "charge_recast" => k.recast_need = vi(o, "need"),
        "second_hit" => second = v(o, "factor"),
        "shield_react" => k.react = Some((o.get("id").i(), mk_buff(o.get("buff")))),
        "charge_all" => k.charge_all = v(o, "per"),
        "charge_hit" => k.charge_hit = o.get("gain").i(),
        "cold_hit_buff" => k.cold_buff = Some((o.get("need").i(), mk_buff(o.get("buff")))),
        "execute" => k.execute = Some((v(o, "below"), v(o, "add"))),
        "on" => k.on.push(mk_on(o, mk)),
        "mod" => k.mods.push(mk_mod(o)),
        "red" => k.reds.push(mk_mod(o)),
        "next_vul" => k.next_vul = v(o, "add"),
        "aura" => k.aura = Some((mk_hit(o.get("hit")), mk_buff(o.get("buff")))),
        "suck" => { k.suck = v(o, "frac"); k.suck_need = oi(o, "need", 0); }
        "recast" => { k.recast_p = v(o, "p"); k.recast_n = o.get("n").i(); }
        "again" => k.again = Some((o.get("when").s() == "kill", v(o, "p"), vi(o, "n"))),
        "ero_tick" => k.ero_tick = vi(o, "n"),
        "ero_burst" => k.ero_burst = true,
        "fire_absorb" => k.fire_absorb = Some((vi(o, "r"), v(o, "add"), v(o, "max"))),
        "fire_bonus" => k.fire_bonus = Some((vi(o, "r"), v(o, "add"))),
        "fire_extra" => k.fire_extra = Some((vi(o, "r"), mk_hit(o.get("hit")))),
        "self_adv" => k.self_adv = Some((v(o, "p"), v(o, "frac"))),
        "mines" => k.mines = Some((vi(o, "n"), vi(o, "turns"), mk_hit(o.get("hit")))),
        "burn_ground" => k.burn = Some((v(o, "p"), vi(o, "turns"), mk_hit(o.get("hit")))),
        "also" => k.also.push((mk_hit(o.get("hit")), o.get("at").s() == "me", o.get("r").i(), ob(o, "sq"))),
        "hop" => k.hop = o.get("r").i(),
        "hex" => k.hex = Some(KHex { add: v(o, "add"), flat: v(o, "flat"), frac: v(o, "frac"), rounds: o.get("rounds").i() }),
        "orbs" => { k.orbs = o.get("n").i(); k.orb_h = Some(mk_hit(o.get("hit"))); }
        "state_add" => { k.state_need = o.get("need").i(); k.state_add = v(o, "add"); }
        "low_heal" => k.low_heal = Some((v(o, "below"), (mk.heal)(o.get("heal")))),
        "counter_tech" => k.counter_tech = true,
        "gather" => k.gather = o.get("cells").pairs(),
        "jump" => k.jump = Some((o.get("need").i(), o.get("r").i())),
        "next_cast" => k.next_cast = Some((v(o, "add"), v(o, "flat"), el_index(o.get("el").s()))),
        "ward" => k.ward = Some((v(o, "above"), v(o, "add"), v(o, "flat"))),
        "heal_boost" => { k.heal_below = v(o, "below"); k.heal_add = v(o, "add"); }
        "per_debuff" => k.per_debuff = Some((mk_hit(o.get("hit")), o.get("max").i())),
        "leave" => k.leave.push((v(o, "p"), o.get("do").arr().iter().map(|a| mk_act(a, mk)).collect())),
        "etch" => k.etch = Some((v(o, "per"), v(o, "max"))),
        "clone" => { let gr = o.get("grp"); let g = if gr.has(&mk.rank.to_string()) { gr.get(&mk.rank.to_string()).f() } else { let top = gr.obj().iter().map(|(k, _)| k.parse::<i32>().unwrap()).max().unwrap(); gr.get(&top.to_string()).f() }; k.clone = Some((vi(o, "rounds"), v(o, "dfn"), v(o, "share") * g, v(o, "fix") * mk.hp_curve)); }
        x => panic!("unknown skill kit op {}", x),
    } }
    (k, second)
}
#[derive(Clone)]
pub struct Status { b: Rc<BuffDef>, left: i32, stacks: i32 }
#[derive(Clone)]
pub struct Dot { by: usize, id: i32, turns: i32, fr: f64, fx: f64, el: usize, pr: f64, uid: u32, ero: bool, late: f64, ev: String }
/// constants of the damage formula, read once from `formula` / `player`
pub struct FormulaC { lo: Vec<(f64, f64)>, max_lo: f64, min_crit: f64, min_block: f64, plevel: f64, prank: f64 }
#[derive(Clone)]
pub enum TOp { ExtraHit { fr: f64, fx: f64, el: usize, hp: Option<HpBonus> }, Delay { frac: f64, base: f64, skip_resil: bool }, Knockback { chance_factor: f64, skip_resil: bool }, Burn { fr: f64, fx: f64, el: usize, turns: i32 } }
#[derive(Clone)]
pub struct Trig { crit: bool, uid: usize, order: i32, chance: f64, filter_el: Option<usize>, counter: i32, ops: Vec<(bool, TOp)> }   // (phase == hit, op)
#[derive(Clone)]
pub struct HitMod { any: bool, flat: f64, per: f64, max: f64, burn: bool, control: bool }
pub struct StatMod { prop: String, per: f64, max: f64 }
/// pet assist (what-if extension, off unless the caller asks): after a damaging cast it hits one struck enemy, limited to `times` uses per `window` rounds
#[derive(Clone)]
pub struct PetDef { times: i32, window: i32, fr: f64, fx: f64, el: usize, radius: i32, large: f64, level: f64 }
/// heal passive (survival): `on` = when (item text), h = (MaxHp share, fixed) of the heal entity x rank curve
#[derive(Clone)]
pub struct HealPass { on: u8, n: i32, every: i32, cap: i32, start: i32, lock: i32, below: f64, mult: f64, h: (f64, f64), purge: bool }
struct HealState { start: Vec<(f64, f64)>, idle: Vec<(f64, f64)>, lock: Vec<((f64, f64), i32, i32)>, light: Vec<((f64, f64), i32, i32)>, lethal: Vec<((f64, f64), bool, bool)>, potion: Option<Potion> }
#[derive(Default, Clone, Copy)]
struct Ally { mx: f64, hp: f64, vigil: bool, aegis: i32, shared: bool, revived: bool, calm: i32 }
struct Potion { h: (f64, f64), count: i32, every: i32, cap: i32, below: f64, mult: f64, t: i32 }
pub struct CharmRow { stat: Option<HashMap<String, f64>>, stat_mods: Vec<StatMod>, hit_trig: Vec<Trig>, cast_trig: Vec<Trig>, hit_mods: Vec<HitMod>, heals: Vec<HealPass>, kit: Kit }
#[derive(Clone)]
pub struct KindSkill { id: i32, cd: i32, last0: i32, near: bool, shape: usize, geo: usize }
#[derive(Clone)]
pub struct Kind { rinfo: Option<(i32, f64, f64, i32)>, bar0: f64, elm: [f64; 6], stats: HashMap<String, f64>, body: Vec<(i32, i32)>, centre: (f64, f64), interval: f64, resil: bool, mv: i32, prio: (i32, i32), skills: Vec<KindSkill> }
#[derive(Clone)]
pub struct Stage { pub name: String, kinds: Vec<Kind>, units: Vec<(usize, i32, i32, usize)>, waves: Vec<Vec<(usize, i32, i32, usize)>>, level: f64, fixed_mon: f64, own_turns: bool, rules: Option<StageRules>, stype: String }
/// a carry-in effect (rules.effects): whole-battle statuses on the player, in the stage types it works in
struct Effect { only: Option<Vec<String>>, not: Vec<String>, buffs: Vec<Rc<BuffDef>>, name: String, kind: String, released: bool }
impl Effect { fn works(&self, stype: &str) -> bool { !stype.is_empty() && match &self.only { Some(o) => o.iter().any(|t| t == stype), None => !self.not.iter().any(|t| t == stype) } } }
/// a carry-in effect that works in a stage; `stats` = what it adds (prop, value)
pub struct BuffChoice { pub id: i32, pub name: String, pub kind: String, pub released: bool, pub stats: Vec<(String, f64)> }
/// stage rules on the player's side (rules.stage_sets): the status of each class, and the ramp from a given turn
/// rules.arena (extract_rules.arena_rules)
pub struct ArenaRules { char_: f64, summon: f64, chance: f64, from: i32, ramp: f64, ramp_summon: f64, ramp_max: i32, cure: f64, shield: f64, fade_max: i32 }
impl ArenaRules { fn read(a: &Json) -> ArenaRules { ArenaRules { char_: a.get("char").f(), summon: a.get("summon").f(), chance: a.get("chance").f(), from: a.get("from_round").i(), ramp: a.get("ramp").f(), ramp_summon: a.get("ramp_summon").f(), ramp_max: a.get("ramp_max").i(), cure: a.get("cure").f(), shield: a.get("shield").f(), fade_max: a.get("fade_max").i() } } }
#[derive(Clone)]
pub struct StageRules { ally: Vec<(String, Rc<BuffDef>)>, class_of: Rc<HashMap<i32, (i32, String)>>, ramp: Option<Rc<BuffDef>>, ramp_add: f64, from: i32, units: Vec<(String, f64)> }
/// survival: a monster skill that hits the player (rules.monster_skills, variant rules_surv.json). fr / fxk: factor x rank curve 2011; fx = stage.fixed_mon x fxk
pub struct MSkill { id: i32, el: usize, mode: Mode, hits_n: i32, falloff: f64, fr: f64, fxk: f64, shape: Option<usize>, buffs: Vec<Rc<BuffDef>>, fall_pow: Vec<f64>, slices: Vec<usize>, knock: i32, knock_p: f64, stance: Option<Rc<MSkill>> }
pub struct Model {
    /// Monotonically increasing unique ID so Scratch caches cannot collide on heap address reuse.
    id: u64,
    /// Techniques and Charms of a class above the character's rank (rules.char_rank): searches leave them out
    pub locked: std::collections::HashSet<i32>,
    pub data: Json, ground: Vec<u8>, prio: HashMap<i32, Vec<u8>>, shapes: Vec<Shape>, geos: Vec<Rc<[Geo; 4]>>,
    pub skills: HashMap<i32, SkillDef>, pub stages: Vec<Stage>, pub stage_ix: HashMap<String, usize>, charms: HashMap<i32, CharmRow>, n_trig: usize,
    player_body: Vec<(i32, i32)>, player_centre: (f64, f64), player_pos: (i32, i32), player_face: usize, player_move: i32,
    ai_player: (i32, i32), ai_cure: (i32, i32), ai_near: i32, pub ids: HashMap<String, i32>, pub names: HashMap<i32, String>,
    fixed_limit: f64, fc: FormulaC,
    surv: bool, mskills: HashMap<i32, MSkill>, atk_down: Rc<BuffDef>, cure_cap: (f64, f64), pet: Option<PetDef>, udefs: HashMap<(i32, i32), Rc<UDef>>,
    /// arena rules (JS buildModel opts.arena): damage x 0.2, chances on enemies x 0.3334, healing and shields fade from turn 12. Off after build; the caller sets it
    pub arena: bool,
    arena_rules: ArenaRules,
    effects: HashMap<i32, Effect>,
    /// how often a statue gives its strongest, middle and weakest blessing (rules.statue_weights)
    pub statue_weights: Vec<f64>,
    pvp: duel::PvpRules,
    charm_ranks: HashMap<i32, i32>,
    speed_scale: Vec<(f64, f64)>,
    /// pretend teammate (JS opts.ally): off after build; the caller sets it
    pub ally: bool,
    /// apply dash/step_back/tp_adj caster displacement (on by default; disabled in rules_parity when comparing against frozen JS)
    pub displacement: bool,
    /// monsters that behave as in the arena engine (royale::Guest), by stage index. Empty unless use_arena_monsters was called
    guests: HashMap<usize, GuestStage>,
}

fn centre_of(b: &[(i32, i32)]) -> (f64, f64) { (b.iter().map(|c| c.0 as f64).sum::<f64>() / b.len() as f64, b.iter().map(|c| c.1 as f64).sum::<f64>() / b.len() as f64) }

/// `geometry` for the four ways to face, worked out once for every shape: the year planner builds thousands of models with the same few hundred.
fn geometries(sh: &Shape, id: i32, centre: (f64, f64)) -> Rc<[Geo; 4]> {
    thread_local!(static KNOWN: std::cell::RefCell<HashMap<(i32, u64, u64), Vec<(Shape, Rc<[Geo; 4]>)>>> = Default::default());
    KNOWN.with(|known| {
        let mut known = known.borrow_mut();
        let same = known.entry((id, centre.0.to_bits(), centre.1.to_bits())).or_default();
        if let Some((_, g)) = same.iter().find(|(s, _)| s == sh) { return g.clone(); }
        let g = Rc::new([0, 1, 2, 3].map(|face| geometry(sh, id, centre, face)));
        same.push((sh.clone(), g.clone()));
        g
    })
}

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

/// rank inputs of a search request (see engine_rules.mjs rankSpec); `key()` identifies them so a Runner rebuilds its models only when they change
#[derive(Clone, PartialEq)]
pub struct RankSpec { pub rank: Option<i32>, pub ranks: Vec<(String, i32)>, pub charm_rank: Option<i32>, pub charm_ranks: Vec<(String, i32)> }
impl RankSpec {
    pub fn parse(rq: &Json) -> Option<RankSpec> {
        if !(rq.has("rank") || rq.has("ranks") || rq.has("charm_rank") || rq.has("charm_ranks")) { return None; }
        let opt = |k: &str| if rq.has(k) && !rq.get(k).is_null() { Some(rq.get(k).i()) } else { None };
        let map = |k: &str| rq.get(k).obj().iter().map(|(n, v)| (n.clone(), v.i())).collect::<Vec<_>>();
        Some(RankSpec { rank: opt("rank"), ranks: map("ranks"), charm_rank: opt("charm_rank"), charm_ranks: map("charm_ranks") })
    }
}
fn rank_overlay(rules: &mut Json, ids: &Json, sp: &RankSpec) {
    let id_of = |k: &str| -> String { if !k.is_empty() && k.bytes().all(|b| b.is_ascii_digit()) { k.to_string() } else { let v = ids.get(k); if v.is_null() { panic!("unknown name {}", k) } format!("{}", v.i()) } };
    let Json::Obj(top) = rules else { return };
    for (sec, all, one, kind) in [("skills", sp.rank, &sp.ranks, "skill"), ("charms", sp.charm_rank, &sp.charm_ranks, "charm")] {
        let want: HashMap<String, i32> = one.iter().map(|(k, v)| (id_of(k), *v)).collect();
        let Some((_, Json::Obj(rows))) = top.iter_mut().find(|(k, _)| k == sec) else { continue };
        for k in want.keys() { if !rows.iter().any(|(a, _)| a == k) { panic!("rank for unknown {} {}", kind, k); } }
        for (id, row) in rows.iter_mut() {
            let n = match want.get(id) { Some(n) => Some(*n), None => all };
            let Some(n) = n else { continue };
            if n == row.get("rank").get("v").i() { continue; }
            let patch = row.get("at_rank").get(&n.to_string()).clone();
            if patch.is_null() { panic!("{} {}: no rank table for rank {} (run rank_tabs.py)", kind, id, n); }
            let Json::Obj(fields) = row else { continue };
            for (k, v) in patch.obj() {
                if v.is_null() { fields.retain(|(a, _)| a != k); }
                else if let Some(f) = fields.iter_mut().find(|(a, _)| a == k) { f.1 = v.clone(); } else { fields.push((k.clone(), v.clone())); }
            }
        }
    }
}

impl Model {
    /// carry-in effects that work in this stage, by id
    pub fn buffs(&self, stage: usize) -> Vec<BuffChoice> {
        let stype = self.stages[stage].stype.as_str();
        let mut v: Vec<BuffChoice> = self.effects.iter().filter(|(_, e)| e.works(stype)).map(|(&id, e)| BuffChoice { id, name: e.name.clone(), kind: e.kind.clone(), released: e.released, stats: e.buffs.iter().flat_map(|b| b.mods.clone()).collect() }).collect();
        v.sort_by_key(|c| c.id); v
    }
    /// true when the rules have monster_skills (survival variant): hpLeft / deathTurn / taken are meaningful
    pub fn is_surv(&self) -> bool { self.surv }
    pub fn build(text: &str, rules_text: &str) -> Model { Model::build_ranked(text, rules_text, None) }
    /// ranks as an input (request fields rank / ranks / charm_rank / charm_ranks): the rows are overlaid with their at_rank[n] patch before the model is built (same as engine_rules.mjs rankedRules)
    pub fn build_ranked(text: &str, rules_text: &str, spec: Option<&RankSpec>) -> Model {
        Model::build_json(json::parse(text), json::parse(rules_text), spec)
    }
    /// the same from parsed files (the year planner puts its own together for every fight)
    pub fn build_json(data: Json, mut rules: Json, spec: Option<&RankSpec>) -> Model {
        if let Some(sp) = spec { rank_overlay(&mut rules, data.get("search").get("ids"), sp); }
        let speed_scale: Vec<(f64, f64)> = rules.get("speed_scale").arr().iter().map(|r| (r.arr()[0].f(), r.arr()[1].f())).collect();
        let mut ground = vec![0u8; GN];
        for g in data.get("ground").arr() { let (x, y) = g.pair(); ground[idx(x, y)] = 1; }
        let mut prio = HashMap::new();
        for (id, rules) in data.get("prio").obj() {
            let v: Vec<u8> = rules.arr().iter().filter_map(|r| match r.s() {
                "MoreHitCount" => Some(R_MORE_HIT), "MoreHitStatusCount" => Some(R_MORE_HIT_STATUS), "SaferPos" => Some(R_SAFER), "StayAwayFromEnemies" => Some(R_STAY_AWAY), "ShorterMoveDist" | "LeastMoveNearTarget" => Some(R_MOVE),
                "ShorterTargetDist" => Some(R_TDIST), "LowerTargetHp" => Some(R_LOWHP), "ShorterEnemyTargetPosDistAndSameDir" => Some(R_ENEMYPOS),
                "PriorTargetEntityPos" => Some(R_PRIOR_TARGET), "PriorCloserTeammate" => Some(R_CLOSE_MATE), "AttachOperateChildSkillFriendHp" => Some(R_FRIEND_HP), "BiggerBodyRange" => Some(R_BIG), "PriorBiggerBodyHitCoverage" => Some(R_BIG_COVER), _ => None }).collect();
            prio.insert(id.parse::<i32>().unwrap(), v);
        }
        let mk_shape = |s: &Json| Shape { leap: false, range: s.get("range").pairs(), near: s.get("near").b(), anchor: s.get("anchor").i(), waves: s.get("waves").i() as usize,
            pick: s.get("pick").pairs(), areas: s.get("areas").arr().iter().map(|a| a.pairs()).collect() };
        let mut shapes: Vec<Shape> = Vec::new(); let mut geos: Vec<Rc<[Geo; 4]>> = Vec::new();
        let mut shape_of: HashMap<String, usize> = HashMap::new();
        for (id, s) in data.get("shapes").obj() { shape_of.insert(id.clone(), shapes.len()); shapes.push(mk_shape(s)); }
        let player = data.get("player");
        let player_body = player.get("body").pairs(); let player_centre = centre_of(&player_body);
        let mut add_geo = |shapes: &Vec<Shape>, geos: &mut Vec<Rc<[Geo; 4]>>, sh: usize, id: i32, c: (f64, f64)| -> usize {
            geos.push(geometries(&shapes[sh], id, c)); geos.len() - 1 };
        let curves = rules.get("curves");
        let rc = |cid: &str, rank: i32, prop: &str| -> f64 { let c = curves.get(cid).get(&rank.to_string()); (if c.has(prop) { c.get(prop).f() } else { 10000.0 }) / 10000.0 };
        // level of the player's skill slots: the flat part of every player skill (extract_rules.py SLOT, facts SL001)
        let slot = if rules.has("slot_level") { rules.get("slot_level").i().to_string() } else { "38".to_string() };
        assert!(curves.get("1801").has(&slot), "no skill level {} in the rules", slot);
        // flat part of damage and heals: the curve of the row's group at the character's sub rank (rules.group_curve), at the skill slot level (facts SL003).
        // A curve without the prop gives 0; rows with no group (baseline rules) read curve 1801.
        // a row may carry its own slot_level (a built fighter's slots differ); otherwise the rules' one
        let slot_of = |row: &Json| -> String { if row.has("slot_level") && !row.get("slot_level").is_null() { row.get("slot_level").i().to_string() } else { slot.clone() } };
        let bases = |row: &Json| -> (f64, f64) {
            let group = if row.has("level_group") && !row.get("level_group").is_null() { row.get("level_group").i().to_string() } else { String::new() };
            let cid = if rules.has("group_curve") && rules.get("group_curve").has(&group) { rules.get("group_curve").get(&group).i().to_string() } else { "1801".to_string() };
            let slot = slot_of(row);
            if !curves.has(&cid) || !curves.get(&cid).has(&slot) { return (0.0, 0.0); }
            let at = curves.get(&cid).get(&slot); let v = |p: &str| if at.has(p) { at.get(p).f() } else { 0.0 };
            (v("SkillFixedAttack1"), v("SkillFixedCure"))
        };
        let mut uranks = vec![1]; let mut skills = HashMap::new(); let mut ids = HashMap::new(); let mut names = HashMap::new();
        for (id, r) in rules.get("skills").obj() {
            let id: i32 = id.parse().unwrap(); let (fixed_base, cure_base) = bases(r);
            let rank = r.get("rank").get("v").i(); let cv = r.get("rank_curve").get("v").i().to_string(); let f = r.get("factor").get("v").f();
            let fr = f * rc(&cv, rank, "SkillAttack1"); let fx = fixed_base * rc(&cv, rank, "SkillFixedAttack1") * f;
            let control = r.get("on_strike").arr().iter().find(|o| o.get("op").s() == "control").map_or(0.0, |o| o.get("base").get("v").f());
            let mode = match r.get("mode").get("v").s() { "once" => Mode::Once, "each" => Mode::Each, "single" => Mode::Single, "waves" => Mode::Waves, "self" => Mode::SelfBuff, "summon" => Mode::Summon, "hop" => Mode::Hop, "balls" => Mode::Balls, x => panic!("unknown mode {}", x) };
            let mut post = vec![]; let mut burst_mult = 0.0;
            for o in r.get("post").arr() { match o.get("op").s() {
                "chain" => post.push(Post::Chain { jumps: o.get("jumps").i(), range: o.get("range").i(), revisit: o.has("revisit") && o.get("revisit").b() }),
                "pull" => post.push(Post::Pull { radius: o.get("radius").i(), skip_resil: o.get("skip_resilient").b() }),
                "buff_next_cast" => { burst_mult = o.get("mult").f(); post.push(Post::Buff) }
                x => panic!("unknown post op {}", x) } }
            let shv = r.get("shape").get("v");
            let (sh, geo) = if shv.is_null() { (0, 0) } else { let sh = shapes.len(); let mut q = mk_shape(shv); if r.has("leap") { q.leap = true; q.anchor = 0; } shapes.push(q); (sh, add_geo(&shapes, &mut geos, sh, id, player_centre)) };
            let mk_hit = |h: &Json| -> KHit { let cvk = h.get("rank_curve").i().to_string(); let f = h.get("factor").get("v").f();
                KHit { fr: f * rc(&cvk, rank, "SkillAttack1"), fx: fixed_base * rc(&cvk, rank, "SkillFixedAttack1") * h.get("fixed").get("v").f(), el: el_index(h.get("el").get("v").s()), by_def: h.get("by_def").get("v").b() } };
            let mk_heal = |h: &Json| -> (f64, f64) { let c = h.get("rank_curve").i().to_string(); heal_raw(h, rc(&c, rank, "SkillCureByHp"), rc(&c, rank, "SkillFixedCure"), cure_base) };
            let mk = Mk { hit: &mk_hit, heal: &mk_heal, rank, hp_curve: rc("3030", rank, "MaxHp") };
            let buffs: Vec<Rc<BuffDef>> = if r.has("buffs") { r.get("buffs").arr().iter().map(|b| with_lac(mk_buff(b), b, &mk)).collect() } else { vec![] };
            let (kit, second) = mk_skill_kit(r, &mk);
            let dots: Vec<DotDef> = if r.has("dots") { r.get("dots").arr().iter().map(|d| {
                let f = d.get("factor").get("v").f(); let cvd = d.get("rank_curve").i().to_string();
                let (a, b2) = (d.get("rounds").get("v").i(), d.get("ticks").get("v").i());
                DotDef { id: d.get("id").i(), turns: (if a < 0 { 99 } else { a }).min(if b2 < 0 { 99 } else { b2 }), chance: d.get("chance").get("v").f(), er: d.has("effect_rate") && d.get("effect_rate").b(),
                    el: el_index(d.get("el").get("v").s()), fr: f * rc(&cvd, rank, "SkillAttack1"), fx: fixed_base * rc(&cvd, rank, "SkillFixedAttack1") * f } }).collect() } else { vec![] };
            skills.insert(id, SkillDef { dash: if r.has("dash") { r.get("dash").get("v").i() } else { 0 }, step_back: if r.has("step_back") { r.get("step_back").get("v").i() } else { 0 }, tp_adj: r.has("tp_adj") && r.get("tp_adj").get("v").b(), ally: party::AllyDef::read(r), own_prio: if r.has("own_prio") { let v = r.get("own_prio").get("v").arr(); Some((v[0].i(), v[1].i())) } else { None }, no_keep: r.has("no_keep"), move_prio: if r.has("move_prio") { let v = r.get("move_prio").get("v").arr(); Some((v[0].i(), v[1].i())) } else { None }, pvp: rules.get("pvp").get("scale").obj().iter().find(|(k, _)| k.parse::<i64>().ok() == Some(r.get("entity").i() as i64)).map_or(1.0, |(_, v)| v.f()), id, name: r.get("name").s().to_string(), el: el_index(r.get("el").get("v").s()), cd: r.get("cd").get("v").i(), mode, hits_n: r.get("hits_db").get("v").i(),
                control, falloff: r.get("falloff").get("v").f(), burst_mult, post, fr, fx, shape: sh, geo, buffs, dots, break_v: r.get("break").get("v").f(),
                shields: if r.has("shields") { r.get("shields").arr().iter().map(mk_shield).collect() } else { vec![] },
                control_each: r.get("on_strike").arr().iter().find(|o| o.get("op").s() == "control").map_or(false, |o| !(o.has("first_only") && o.get("first_only").b())),
                rank, units: if r.has("units") && rules.has("units") { let u = r.get("units").get("v"); uranks.push(rank); Some(UCast { unit: u.get("unit").i(), n: u.get("n").i(), life: u.get("life").i(), at: match u.get("at").s() { "back" => 1, "foe" => 2, _ => 0 }, stealth: ob(u, "stealth"), wait: ob(u, "wait"), once: ob(u, "once") }) } else { None },
                hits_rand: if r.has("hits_rand") { r.get("hits_rand").get("v").i() } else { 0 }, fall_skip: if r.has("fall_skip") { r.get("fall_skip").get("v").i() } else { 0 }, ball_r: if r.has("ball_r") { r.get("ball_r").get("v").i() } else { 0 }, hp_bonus: hp_bonus_of(r), hit_f: if r.has("hit_factors") { r.get("hit_factors").get("v").arr().iter().map(|x| x.f()).collect() } else { vec![] }, single: r.has("single"), slices: slices_of(r), zero_cd: r.has("zero_cd"), precast: r.has("precast"), kit, fr2: second * rc(&cv, rank, "SkillAttack1"), fx2: fixed_base * rc(&cv, rank, "SkillFixedAttack1") * second,
                counter: if r.has("counter") && matches!(r.get("counter").get("v").own(), Json::Obj(_)) { let c = r.get("counter").get("v"); let cvc = c.get("rank_curve").i().to_string(); let fc = c.get("factor").f();
                    let nz = |k: &str, d: f64| if c.has(k) && !c.get(k).is_null() { c.get(k).f() } else { d };
                    Some(CounterState { h: KHit { fr: fc * rc(&cvc, rank, "SkillAttack1"), fx: fixed_base * rc(&cvc, rank, "SkillFixedAttack1") * fc, el: el_index(r.get("el").get("v").s()), by_def: c.has("by_def") && c.get("by_def").b() },
                        r: nz("area_r", 0.0) as i32, stun: nz("stun", 0.0), chance: nz("chance", 1.0), charges: nz("charges", 99.0) as i32, turns: nz("turns", 99.0) as i32, live: 1.0, tech: false }) } else { None },
                heal: if r.has("heal") { Some(heal_raw(r.get("heal"), rc(&cv, rank, "SkillCureByHp"), rc(&cv, rank, "SkillFixedCure"), cure_base)) } else { None },
                summon: if r.has("summon") && r.get("summon").has("v") && !r.get("summon").get("v").is_null() {
                    let sv = r.get("summon").get("v");
                    let am = if sv.has("mult") && sv.get("mult").has("Attack") { sv.get("mult").get("Attack").f() } else { 1.0 };
                    let nz = |k: &str, d: f64| { let x = if sv.has(k) && !sv.get(k).is_null() { sv.get(k).f() } else { 0.0 }; if x == 0.0 { d } else { x } };
                    Some(SummonDef { life: nz("life", 5.0) as i32, atk_mult: am, factor: nz("hit_factor", 0.45), el: el_index(r.get("el").get("v").s()), count: nz("count", 1.0) as i32, once: sv.has("once") && sv.get("once").b() })
                } else { None },
                fall_pow: if rules.has("pow_table") && rules.get("pow_table").has(&id.to_string()) { rules.get("pow_table").get(&id.to_string()).arr().iter().map(|v| v.f()).collect() } else { vec![] } });
        }
        for (n, v) in data.get("search").get("ids").obj() { ids.insert(n.clone(), v.i()); names.insert(v.i(), n.clone()); }
        let mut charms: HashMap<i32, CharmRow> = HashMap::new(); let mut n_trig = 0usize;
        for (id, c) in rules.get("charms").obj() {
            let (fixed_base, cure_base) = bases(c);
            let rank = c.get("rank").get("v").i(); let order = c.get("order").get("v").i();
            let stat = if c.has("stat") { let s = c.get("stat").get("v").get(&rank.to_string()); if s.is_null() { None } else { Some(s.fmap()) } } else { None };
            let mut stat_mods = vec![];
            for sm in c.get("stat_mods").arr() {
                let prop = sm.get("prop").s().to_string(); let lvl = curves.get("1801").get(&slot_of(c)); let lv = if lvl.has(&prop) { lvl.get(&prop).f() } else { 225.0 };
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
                            else { ops.push((hitp, TOp::ExtraHit { fr, fx, el, hp: hp_bonus_of(o) })); }
                        }
                        "delay" => ops.push((hitp, TOp::Delay { frac: o.get("frac").get("v").f(), base: o.get("base").get("v").f(), skip_resil: o.get("skip_resilient").b() })),
                        "knockback" => ops.push((hitp, TOp::Knockback { chance_factor: o.get("chance_factor").get("v").f(), skip_resil: o.get("skip_resilient").b() })),
                        x => panic!("unknown trigger op {}", x),
                    }
                }
                let tr = Trig { crit: t.has("crit"), uid: n_trig, order, chance: t.get("chance").get("v").f(), filter_el, counter, ops }; n_trig += 1;
                if t.get("on").s() == "tech_hit" { hit_trig.push(tr) } else { cast_trig.push(tr) }
            }
            let mut hit_mods = vec![];
            for m in c.get("modifiers").arr() {
                assert!(m.get("op").s() == "mult_per_status", "unknown modifier");
                let sts: Vec<&str> = m.get("statuses").arr().iter().map(|s| s.s()).collect();
                hit_mods.push(HitMod { any: sts.contains(&"any"), per: m.get("per").get("v").f() * rc(&m.get("rank_curve").i().to_string(), rank, "StatusDmgAddPer"), flat: if m.has("flat") { m.get("flat").get("v").f() * rc(&m.get("rank_curve").i().to_string(), rank, "FixedStatusDmgAdd") } else { 0.0 }, max: m.get("max").get("v").f(), burn: sts.contains(&"burn"), control: sts.contains(&"control") });
            }
            let mut heals = vec![];
            if rules.has("monster_skills") && c.has("heals") {
                for hl in c.get("heals").arr() {
                    let on = match hl.get("on").get("v").s() { "turn_start" => 0u8, "turn_end_idle" => 1, "turn_end_lock" => 2, "light_casts" => 3, "lethal" => 4, "potion" => 5, "potion_mod" => 6, "charge_spent" => 7, x => panic!("unknown heal trigger {}", x) };
                    let gi = |k: &str| if hl.has(k) { hl.get(k).get("v").i() } else { 0 };
                    let h = if hl.has("heal") { let cvh = hl.get("heal").get("rank_curve").get("v").i().to_string();
                        heal_raw(hl.get("heal"), rc(&cvh, rank, "SkillCureByHp"), rc(&cvh, rank, "SkillFixedCure"), cure_base) } else { (0.0, 0.0) };
                    heals.push(HealPass { purge: hl.has("purge") && hl.get("purge").b(), on, n: gi("n"), every: gi("every"), cap: gi("cap"), start: gi("start"), lock: gi("lock"), below: if hl.has("below") { hl.get("below").get("v").f() } else { 0.0 }, mult: if hl.has("mult") { hl.get("mult").get("v").f() } else { 1.0 }, h });
                }
            }
            let mk_hit = |h: &Json| -> KHit { let cvk = h.get("rank_curve").i().to_string(); let f = h.get("factor").get("v").f();
                KHit { fr: f * rc(&cvk, rank, "SkillAttack1"), fx: fixed_base * rc(&cvk, rank, "SkillFixedAttack1") * h.get("fixed").get("v").f(), el: el_index(h.get("el").get("v").s()), by_def: h.get("by_def").get("v").b() } };
            let mk_heal = |h: &Json| -> (f64, f64) { let c = h.get("rank_curve").i().to_string(); heal_raw(h, rc(&c, rank, "SkillCureByHp"), rc(&c, rank, "SkillFixedCure"), cure_base) };
            let kit = if c.has("kit") { mk_kit(c.get("kit"), &Mk { hit: &mk_hit, heal: &mk_heal, rank, hp_curve: 1.0 }) } else { Kit::default() };
            charms.insert(id.parse().unwrap(), CharmRow { stat, stat_mods, hit_trig, cast_trig, hit_mods, heals, kit });
            let _ = order;
        }
        for r in rules.get("charms").obj().iter().filter(|(_, c)| c.has("kit")) { uranks.push(r.1.get("rank").get("v").i()); }
        uranks.sort(); uranks.dedup(); let mut udefs: HashMap<(i32, i32), Rc<UDef>> = HashMap::new();
        if rules.has("units") { for (uid, u) in rules.get("units").obj() { let uid: i32 = uid.parse().unwrap(); for &rank in &uranks {
            let (fixed_base, cure_base) = bases(u);
            let hit = |h: &Json| -> KHit { let cvk = h.get("rank_curve").i().to_string(); let f = h.get("factor").get("v").f();
                KHit { fr: f * rc(&cvk, rank, "SkillAttack1"), fx: fixed_base * rc(&cvk, rank, "SkillFixedAttack1") * h.get("fixed").get("v").f(), el: el_index(h.get("el").get("v").s()), by_def: h.get("by_def").get("v").b() } };
            let gt = u.get("rank_share").get("v"); let gr = if gt.has(&rank.to_string()) { gt.get(&rank.to_string()) } else { let top = gt.obj().iter().map(|(k, _)| k.parse::<i32>().unwrap()).max().unwrap(); gt.get(&top.to_string()) };
            let (mut mul, mut add) = ([0.0; 4], [0.0; 4]);
            for (i, p) in MAIN4.iter().enumerate() { mul[i] = u.get("share").get("v").get(p).f() * (if gr.has(p) { gr.get(p).f() } else { 1.0 }); let fx = u.get("fix").get("v"); add[i] = (if fx.has(p) { fx.get(p).f() } else { 0.0 }) * rc("3030", rank, p); }
            let body = u.get("body").pairs(); let centre = centre_of(&body);
            let mut us = vec![];
            for r in u.get("skills").arr() {
                let cv = r.get("rank_curve").get("v").i().to_string(); let f = r.get("factor").get("v").f(); let id = r.get("id").i(); let shv = r.get("shape").get("v");
                let mode = match r.get("mode").get("v").s() { "once" => Mode::Once, "each" => Mode::Each, "single" => Mode::Single, "waves" => Mode::Waves, "self" => Mode::SelfBuff, "summon" => Mode::Summon, x => panic!("unknown unit mode {}", x) };
                let (sh, geo) = if shv.is_null() { (0, 0) } else { let sh = shapes.len(); let mut q = mk_shape(shv); if ob(r, "leap") { q.leap = true; q.anchor = 0; } shapes.push(q); (sh, add_geo(&shapes, &mut geos, sh, id, centre)) };
                us.push(UTech { id, el: el_index(r.get("el").get("v").s()), cd: r.get("cd").get("v").i(), mode, hits_n: r.get("hits_db").get("v").i(), falloff: r.get("falloff").get("v").f(), slices: slices_of(r), fr: f * rc(&cv, rank, "SkillAttack1"), fx: fixed_base * rc(&cv, rank, "SkillFixedAttack1") * f,
                    control: r.get("on_strike").arr().iter().find(|o| o.get("op").s() == "control").map_or(0.0, |o| o.get("base").get("v").f()), buffs: mk_buffs(r), zero: r.has("zero_cd"), shape: sh, geo,
                    heal: if r.has("heal") { Some(heal_raw(r.get("heal"), rc(&cv, rank, "SkillCureByHp"), rc(&cv, rank, "SkillFixedCure"), cure_base)) } else { None }, heal_all: ob(r, "heal_all"), heal_r: oi(r, "heal_r", 0) });
            }
            let q = |k: &str| if u.has(k) && !u.get(k).is_null() { Some(u.get(k)) } else { None };
            udefs.insert((uid, rank), Rc::new(UDef { id: uid, key: format!("{}:{}", uid, rank), far: u.get("far").b(), mv: u.get("move").get("v").i(), body, centre, mul, add,
                stats: q("stats").map_or(vec![], |x| x.obj().iter().map(|(k, v)| (k.clone(), v.get("v").f())).collect()),
                enter: q("enter").map(|x| (hit(x.get("hit")), x.get("r").i(), pv(x, "taunt"), ob(x, "pull"))), shell: q("shell").map(|x| (x.get("turns").i(), pv(x, "red"))), crit: q("crit").map(|x| (hit(x.get("hit")), x.get("r").i())),
                follow: q("follow").map(|x| (hit(x.get("hit")), x.get("r").i(), x.get("max").i(), x.get("turns").i())), again: q("again").map(|x| (x.get("skill").i(), pv(x, "p"))), sure: q("sure").map(|x| (x.get("skill").i(), pv(x, "crit"), pv(x, "acc"))),
                vigil: if u.has("vigil") { pv(u, "vigil") } else { 0.0 }, advance: q("advance").map(|x| (pv(x, "frac"), x.get("r").i())),
                aura: q("aura").map(|x| (Rc::new(BuffDef { dispel: false, leech: 0.0, red_boost: 0.0, root: false, wet: false, blind: 0.0, lac: None, dodge: 0.0, id: x.get("id").i(), self_: true, rounds: 1, max: 1, add: 1, chance: 1.0, er: false, mods: vec![("AttackScale".to_string(), pv(x, "attack"))], debuff: false, taunt: false, next: false, start: false, pos: true, ail: false }), x.get("r").i())), skills: us }));
        } } }
        let surv = rules.has("monster_skills");
        let mut mskills: HashMap<i32, MSkill> = HashMap::new();
        let pet = if rules.has("pet") && !rules.get("pet").is_null() { let p = rules.get("pet"); let (fixed_base, _) = bases(p); let cvp = p.get("rank_curve").i().to_string(); let rk = p.get("rank").get("v").i(); let f = p.get("factor").get("v").f(); let lim = p.get("limit").get("v").arr();
            let level = if p.has("level") { p.get("level").f() } else { 0.0 };
            let (ra, rf) = (rc(&cvp, rk, "SkillAttack1"), rc(&cvp, rk, "SkillFixedAttack1"));
            // the account's Fantomon: scaled raws truncate as in the client
            let (fr, fx) = if level > 0.0 { (((f * 1e4).round() * ra + 1e-6).trunc() / 1e4, ((fixed_base * rf + 1e-6).trunc() * f + 1e-6).trunc()) } else { (f * ra, fixed_base * rf * f) };
            Some(PetDef { times: lim[0].i(), window: lim[1].i(), fr, fx, el: el_index(p.get("el").get("v").s()), radius: if level > 0.0 { p.get("radius").get("v").i() } else { 0 }, large: if level > 0.0 && p.has("large") { p.get("large").get("v").f() } else { 0.0 }, level }) } else { None };
        let cure_cap = if surv { (rules.get("cure_softcap").get("threshold").get("v").f(), rules.get("cure_softcap").get("overflow").get("v").f()) } else { (0.0, 0.0) };
        let atk_down = Rc::new(BuffDef { dispel: false, leech: 0.0, id: 24278, self_: false, rounds: 1, max: 1, add: 1, chance: 1.0, er: false, mods: vec![("AttackScale".to_string(), if surv { rules.get("monster_atk_down").get("v").f() } else { 0.0 })], debuff: false, taunt: false, next: false, start: false, red_boost: 0.0, root: false, wet: false, blind: 0.0, lac: None, dodge: 0.0, pos: false, ail: false });
        if surv {
            for (id, r) in rules.get("monster_skills").obj() {
                if r.has("error") { continue; }
                let id: i32 = id.parse().unwrap();
                let rank = r.get("rank").get("v").i(); let cv = r.get("rank_curve").get("v").i().to_string(); let f = r.get("factor").get("v").f();
                let mode = match r.get("mode").get("v").s() { "once" => Mode::Once, "each" => Mode::Each, "single" => Mode::Single, "waves" => Mode::Waves, "self" => Mode::SelfBuff, "summon" => Mode::Summon, x => panic!("unknown mode {}", x) };
                let shv = r.get("shape").get("v");
                let shape = if shv.is_null() { None } else { let sh = shapes.len(); shapes.push(mk_shape(shv)); Some(sh) };
                let buffs = mk_buffs(r);
                let stance = if r.has("stance") { let st = r.get("stance"); let scv = st.get("rank_curve").get("v").i().to_string(); let sf = st.get("factor").get("v").f();
                    Some(Rc::new(MSkill { id, el: el_index(st.get("el").get("v").s()), mode: Mode::Once, hits_n: 1, falloff: 0.0, fr: sf * rc(&scv, rank, "SkillAttack1"), fxk: rc(&scv, rank, "SkillFixedAttack1") * sf, shape: None, buffs: vec![], fall_pow: vec![], slices: vec![], knock: 0, knock_p: 0.0, stance: None })) } else { None };
                let (knock, knock_p) = if r.has("knock") { (r.get("knock").get("v").i(), r.get("knock_p").get("v").f()) } else { (0, 0.0) };
                mskills.insert(id, MSkill { knock, knock_p, stance, id, el: el_index(r.get("el").get("v").s()), mode, hits_n: r.get("hits_db").get("v").i(), falloff: r.get("falloff").get("v").f(), fr: f * rc(&cv, rank, "SkillAttack1"), fxk: rc(&cv, rank, "SkillFixedAttack1") * if r.has("fixed_factor") { r.get("fixed_factor").get("v").f() } else { f }, shape, buffs, slices: slices_of(r),
                    fall_pow: if rules.has("pow_table_m") && rules.get("pow_table_m").has(&id.to_string()) { rules.get("pow_table_m").get(&id.to_string()).arr().iter().map(|v| v.f()).collect() } else { vec![] } });
            }
        }
        let mut stages = Vec::new(); let mut stage_ix = HashMap::new();
        for (name, st) in data.get("stages").obj() {
            let mut kinds = Vec::new();
            for k in st.get("kinds").arr() {
                let mut stats = k.get("stats").fmap(); let body = k.get("body").pairs(); let centre = centre_of(&body);
                let mut ks = Vec::new();
                for s in k.get("skills").arr() {
                    let id = s.get("id").i(); let sh = shape_of[&id.to_string()];
                    let geo = add_geo(&shapes, &mut geos, sh, id, centre);
                    ks.push(KindSkill { id, cd: s.get("cd").i(), last0: s.get("last").i(), near: s.get("near").b(), shape: sh, geo });
                }
                let pg = power_gap(&rules, &data, st, stats.get("RankScale").copied());
                if pg != 1.0 { stats.insert("PowerGap".into(), pg); }
                let sp = *stats.get("Speed").unwrap_or(&0.0);
                let pr = k.get("prio").arr();
                let mut elm = [1.0f64; 6];            // monster element passives: damage taken per attacking element (rules.monster_elem, absent in the baseline variant)
                for (ei, en) in ELN.iter().enumerate() { let v = rules.get("monster_elem").get(k.get("name").s()).get(en).get("v"); if let crate::json::Json::Num(x) = v { elm[ei] = *x; } }
                let ri = rules.get("monster_resil").get(k.get("name").s());
                let rinfo = if matches!(ri.own(), Json::Obj(_)) { Some((ri.get("reset_round").get("v").i(), ri.get("hp_pct").get("v").f(), ri.get("atk_pct").get("v").f(), if ri.has("self_skill") && !ri.get("self_skill").is_null() { ri.get("self_skill").i() } else { 0 })) } else { None };
                kinds.push(Kind { rinfo, bar0: stats.get("Resilience").copied().unwrap_or(0.0), elm, resil: stats.get("Resilience").map_or(false, |v| *v != 0.0), mv: k.get("move").i(), prio: (pr[0].i(), pr[1].i()), interval: turn_time(sp, stats.get("RankScale").copied().unwrap_or(player.get("rank_scale").f()), &speed_scale), stats, body, centre, skills: ks });
            }
            let units = st.get("units").arr().iter().map(|u| { let p = u.get("pos").pair(); (u.get("kind").i() as usize, p.0, p.1, face_of(u.get("face").pair())) }).collect();
            let waves: Vec<Vec<(usize, i32, i32, usize)>> = if st.has("waves") {
                st.get("waves").arr().iter().map(|w| w.arr().iter().map(|u| { let p = u.get("pos").pair(); (u.get("kind").i() as usize, p.0, p.1, face_of(u.get("face").pair())) }).collect()).collect()
            } else { vec![] };
            stage_ix.insert(name.clone(), stages.len());
            stages.push(Stage { stype: st.get("type").s().to_string(), name: name.clone(), kinds, units, waves, level: st.get("level").f(), fixed_mon: if surv { curves.get("1801").get(&(st.get("level").f() as i64).to_string()).get("SkillFixedAttack1").f() } else { 0.0 }, own_turns: st.get("own_turns").b(), rules: None });
        }
        // every stage again as "name@set": the monsters' stats changed, the player's side kept for the fight (same in engine_rules.mjs)
        let mut class_of = HashMap::new();
        for (prof, c) in rules.get("classes").obj() { for k in ["skills", "fight_used"] { for id in c.get(k).get("v").arr() { class_of.insert(id.i(), (rules.get("class_depth").get(prof).i(), prof.clone())); } } }
        let class_of = Rc::new(class_of);
        let buff = |d: &Json, max: i32| Rc::new(BuffDef { dispel: false, leech: 0.0, id: d.get("status").i(), self_: true, rounds: -1, max, add: 1, chance: 1.0, er: false, mods: d.get("props").obj().iter().map(|(k, v)| (k.clone(), v.f())).collect(), debuff: false, taunt: false, next: false, start: false, red_boost: 0.0, root: false, wet: false, blind: 0.0, lac: None, dodge: 0.0, pos: false, ail: false });
        let base = stages.len();
        for (set, e) in rules.get("stage_sets").obj() {
            if e.has("unsupported") { continue; }
            let ramp = if e.has("round") { Some(buff(e.get("round"), e.get("round").get("max").i())) } else { None };
            let sr = StageRules { ally: e.get("ally").obj().iter().map(|(p, d)| (p.clone(), buff(d, 1))).collect(), class_of: class_of.clone(), units: e.get("units").obj().iter().map(|(k, v)| (k.clone(), v.f())).collect(), ramp, ramp_add: if e.has("round") { e.get("round").get("props").get("StatusDmgAddPer").f() } else { 0.0 }, from: e.get("from_round").i() };
            for i in 0..base {
                let mut s = stages[i].clone(); s.name = format!("{}@{}", s.name, set); s.rules = Some(sr.clone());
                for k in s.kinds.iter_mut() {
                    for (p, v) in e.get("monster").obj() {
                        let v = v.f();
                        match p.as_str() {
                            "AttackScale" => { *k.stats.get_mut("Attack").unwrap() *= 1.0 + v; }
                            "MaxHpScale" => { *k.stats.get_mut("MaxHp").unwrap() *= 1.0 + v; }
                            "StatusDmgAddPer" => { k.stats.insert("StageAdd".into(), v); }
                            "StatusDmgReducePer" => { k.stats.insert("StageRed".into(), v); }
                            "FinalCureScale" | "FinalShieldScale" => {}
                            _ => { *k.stats.entry(p.clone()).or_insert(0.0) += v; }
                        }
                    }
                }
                stage_ix.insert(s.name.clone(), stages.len()); stages.push(s);
            }
        }
        for (name, st) in data.get("stages").obj() {          // a stage that names its rule set fights under it
            if !st.has("stage_set") { continue; }
            if let Some(&v) = stage_ix.get(&format!("{}@{}", name, st.get("stage_set").i())) { let i = stage_ix[name.as_str()]; let mut s = stages[v].clone(); s.name = name.clone(); stages[i] = s; }
        }
        let names_of = |j: &Json| j.arr().iter().map(|x| x.s().to_string()).collect::<Vec<_>>();
        let effects: HashMap<i32, Effect> = rules.get("effects").obj().iter().map(|(id, e)| (id.parse().unwrap(), Effect { only: if e.has("only") { Some(names_of(e.get("only"))) } else { None }, not: names_of(e.get("not")), buffs: e.get("statuses").arr().iter().map(|d| buff(d, 1)).collect(), name: e.get("name").s().to_string(), kind: e.get("kind").s().to_string(), released: e.has("released") && e.get("released").b() })).collect();
        let ai = data.get("ai");
        let fcj = data.get("formula"); let lo_obj = fcj.get("LEVEL_OFFSET");
        let fc = FormulaC { lo: lo_obj.obj().iter().map(|(k, v)| (k.parse::<f64>().unwrap(), v.f())).collect(), max_lo: if rules.has("level_offset_beyond") { rules.get("level_offset_beyond").f() } else { lo_obj.obj().iter().map(|(_, v)| v.f()).fold(0.0, f64::max) },
            min_crit: fcj.get("MIN_CRIT").f(), min_block: fcj.get("MIN_BLOCK").f(), plevel: player.get("level").f(), prank: player.get("rank_scale").f() };
        let top = if rules.has("char_rank") { rules.get("char_rank").i() } else { 99 };
        let locked = ["skills", "charms"].iter().flat_map(|s| rules.get(s).obj().iter()).filter(|(_, r)| r.has("class_rank") && r.get("class_rank").i() > top).map(|(i, _)| i.parse().unwrap()).collect();
        static NEXT_MODEL_ID: std::sync::atomic::AtomicU64 = std::sync::atomic::AtomicU64::new(1);
        let id = NEXT_MODEL_ID.fetch_add(1, std::sync::atomic::Ordering::Relaxed);
        Model { id, locked, ground, prio, shapes, geos, skills, stages, stage_ix, charms, n_trig, player_body, player_centre, player_pos: player.get("pos").pair(),
            player_face: face_of(player.get("face").pair()), player_move: player.get("move").i(), ai_cure: (ai.get("CureSkillAiPriorityId").i(), ai.get("CureSkillLastAiPriorityId").i()), ai_player: (ai.get("PlayerAiPriorityId").i(), ai.get("PlayerLastAiPriorityId").i()),
            ai_near: ai.get("MonsterNearAiPriorityId").i(), ids, names, fixed_limit: data.get("formula").get("FIXED_LIMIT").f(), fc, surv, mskills, atk_down, cure_cap, pet, udefs, arena_rules: ArenaRules::read(rules.get("arena")), effects, speed_scale, pvp: { let p = rules.get("pvp"); duel::PvpRules { balance: p.get("balance").obj().iter().map(|(k, v)| (k.clone(), v.f())).collect(), avg_rank: p.get("avg_rank").arr().iter().map(|r| (r.arr()[0].i(), r.arr()[1].i())).collect(), rank_curve: p.get("rank_curve").arr().iter().map(|x| x.f()).collect(), min_survival: p.get("min_survival").f() } }, charm_ranks: rules.get("charms").obj().iter().map(|(k, v)| (k.parse().unwrap(), v.get("rank").get("v").i())).collect(), statue_weights: rules.get("statue_weights").arr().iter().map(|x| x.f()).collect(), arena: false, ally: false, displacement: true, guests: HashMap::new(), data }
    }
}

// ---------------------------------------------------------------- player context
#[derive(Clone)]
pub struct KindTab { psr: f64, den: f64, mel: [f64; 6], flat: f64, atk: f64, def: f64, foe_def: f64, block: f64, ec_a: f64, ec_d: f64, spd: f64, foe_spd: f64, pc: f64 }
impl KindTab { fn ec(&self, base: f64) -> f64 { (base * (1.0 + self.ec_a) / (1.0 + self.ec_d).max(0.1)).min(1.0) } }
pub struct Ctx { a: HashMap<String, f64>, interval: f64, hit_trig: Vec<Trig>, cast_trig: Vec<Trig>, hit_mods: Vec<HitMod>, knock: Vec<usize>, tabs: Vec<Vec<KindTab>>, kit: Kit }

fn g(m: &HashMap<String, f64>, k: &str) -> f64 { *m.get(k).unwrap_or(&0.0) }

/// sum of (value x stacks) per prop over the active statuses, in application order (props sorted: same order as the JS signature)
fn fold_mods(list: &[Status]) -> std::collections::BTreeMap<String, f64> {
    let mut add = std::collections::BTreeMap::new();
    for st in list { for (p, v) in &st.b.mods { *add.entry(p.clone()).or_insert(0.0) += *v * st.stacks as f64; } }
    add
}
fn apply_stats(stats: &HashMap<String, f64>, add: &std::collections::BTreeMap<String, f64>) -> HashMap<String, f64> {
    let mut o = stats.clone();
    let sc = |p: &str| match p { "AttackScale" => Some("Attack"), "SpeedScale" => Some("Speed"), "DefenceScale" => Some("Defence"), "MaxHpScale" => Some("MaxHp"), _ => None };
    for (p, v) in add { if let Some(k) = sc(p) { let cur = o[k]; o.insert(k.to_string(), cur * (1.0 + *v)); } }          // scales first: fixed points are added to the scaled stat (BattleFormulaHandler.HandleFixedProps)
    for (p, v) in add {
        if sc(p).is_some() || p == "StatusDmgAddPer" || p == "StatusDmgVulnerablePer" || p == "StatusDmgReducePer" || p == "SuckHpByDamage" { continue; }
        *o.entry(p.clone()).or_insert(0.0) += *v;
    }
    o
}

/// damage tables of the player stats `a` against a monster kind with stats `d` on a stage of level `st_level` (mirror of kindTables in engine_rules.mjs)
/// time between turns: a unit of a high rank has its Speed multiplied (rules.speed_scale = [rank damage scale, factor])
fn turn_time(speed: f64, rank: f64, table: &[(f64, f64)]) -> f64 { 100000.0 / (speed.max(1.0) * table.iter().find(|r| r.0 == rank).map_or(1.0, |r| r.1)).sqrt() }

fn kind_tab(m: &Model, a: &HashMap<String, f64>, d: &HashMap<String, f64>, elm: &[f64; 6], st_level: f64) -> KindTab {
    let fc = &m.fc;
    let crit_p = (0.05 + g(a, "CritRatePercent") + g(a, "CritRatePercentValue") / a["BaseCritRatePercentValue"] - g(d, "CritAvoidPercent") - g(d, "CritAvoidPercentValue") / d["BaseCritAvoidPercentValue"]).max(0.0).min(1.0);
    let block_p = (g(d, "BlockPercent") + g(d, "BlockPercentValue") / d["BaseBlockPercentValue"] - g(a, "BlockAvoidPercent") - g(a, "BlockAvoidPercentValue") / a["BaseBlockAvoidPercentValue"]).max(0.0).min(1.0);
    let flat = g(a, "DmgAdd") + g(a, "FixedStatusDmgAdd") + g(d, "FixedDmgVulnerable") + g(d, "FixedstatusDmgVulnerable") - g(d, "DmgReduce") - g(d, "FixedStatusDmgReduce");      // flat points, BattleFormulaHandler num3
    let diff = (fc.plevel - st_level).trunc();
    let lk = 1.0 + fc.lo.iter().find(|(kk, _)| *kk == diff.abs()).map_or(fc.max_lo, |(_, v)| *v);
    let gap = fc.prank - d.get("RankScale").copied().unwrap_or(fc.prank);
    let cm = fc.min_crit.max(1.0 + g(a, "CritPowerPercent") - g(d, "CritAvoidPercent") - g(d, "CritAvoidPercentValue") / d["BaseCritAvoidPercentValue"]);
    let bm = fc.min_block.max(1.0 + g(d, "BlockValuePercent") - g(a, "BlockAvoidPercent") - g(a, "BlockAvoidPercentValue") / a["BaseBlockAvoidPercentValue"]);
    let mut mel = [0.0; 6];
    for e in 0..6 {
        let (add_, red, ma, mr);
        if e == 5 {
            add_ = ELN.iter().map(|n| g(a, &format!("{}DamageAdd", n))).sum::<f64>() / 5.0 / d["BaseElementReduce"];
            red = ELN.iter().map(|n| g(d, &format!("{}DamageReduce", n))).sum::<f64>() / 5.0 / a["BaseElementAdd"];
            ma = (g(a, "KongFuMaster") / d["BaseKongFuResistance"]).max(0.0); mr = (g(d, "KongFuResistance") / a["BaseKongFuMaster"]).max(0.0);
        } else {
            let n = ELN[e];
            add_ = g(a, &format!("{}DamageAdd", n)) / d["BaseElementReduce"]; red = g(d, &format!("{}DamageReduce", n)) / a["BaseElementAdd"];
            ma = (g(a, "ElementMaster") / d["BaseElementResistance"]).max(0.0); mr = (g(d, "ElementResistance") / a["BaseElementMaster"]).max(0.0);
        }
        let mut n = (1.0 + add_ + ma) / (1.0 + red + mr);
        n /= (1.0 + g(d, "ProSkillDmgReduceScale")).max(1.0);      // monsters' second cut (BattleFormulaHandler, measured SL003)
        n *= (1.0 + g(a, "DmgAddPercent") + g(a, "MonsterDmgAddScale")) / (1.0 + g(d, "DmgReducePercent") + g(d, "PlayerDmgReduceScale")).max(0.1);
        n = if diff > 0.0 { n * lk } else { n / lk };
        n = if gap > 0.0 { n * (1.0 + gap) } else { n / (1.0 - gap) };
        mel[e] = n * (block_p / bm + (1.0 - block_p) * (1.0 + crit_p * (cm - 1.0))) * elm[e];
    }
    let cook = g(a, "CookFinalDmgAddPercent"); if cook != 0.0 { for v in mel.iter_mut() { *v *= 1.0 + cook; } }          // Dish DMG Boost: a factor of its own
    let cold = g(d, "CookFinalWaterDmgReducePercent"); if cold != 0.0 { mel[1] /= (1.0 + cold).max(0.1); }          // Cold
    let (cp, pc) = (g(a, "CritPower"), (1.0 - block_p) * crit_p);          // flat crit points, as their expected value
    if let Some(r) = d.get("StageRed") { for v in mel.iter_mut() { *v /= (1.0 + r).max(0.1); } }          // stage rule: monsters take less
    if let Some(&p) = d.get("PowerGap") { for v in mel.iter_mut() { *v *= p; } }
    // monsters only: the cut against player skills divides the Attack part and the flat part, not fixed damage
    KindTab { psr: (1.0 + g(d, "PlayerSkillDmgReduceScale")).max(1.0), spd: a["Speed"], foe_spd: d["Speed"], pc, den: a["Attack"] / (a["Attack"] + d["Defence"]), mel, flat: if cp != 0.0 { flat + pc * cm * cp / (block_p / bm + (1.0 - block_p) * (1.0 + crit_p * (cm - 1.0))) } else { flat }, atk: a["Attack"], def: a["Defence"], foe_def: d["Defence"], block: 0.0, ec_a: g(a, "EffectRate") / a["BaseEffectRate"], ec_d: g(d, "EffectDodge") / d["BaseEffectDodge"] }
}

/// Power gap (mirror of powerGap in engine_rules.mjs): the factor on the player's hits against this monster kind; monsters' hits on the player take the reciprocal.
fn power_gap(rules: &Json, data: &Json, st: &Json, mon_rank: Option<f64>) -> f64 {
    let player = data.get("player");
    if !rules.has("power_gap") || !player.has("power") { return 1.0; }
    let r = if st.has("recommended_power") { st.get("recommended_power").f() } else if data.has("recommended_power") { data.get("recommended_power").f() } else { return 1.0 };
    let power = player.get("power").f();
    let rank = player.get("rank_scale").f();
    if power == 0.0 || r == 0.0 || rank > mon_rank.unwrap_or(rank) { return 1.0; }
    let (x, lv, pg) = ((power - r) / r, st.get("level").f().floor(), rules.get("power_gap"));
    let mut best: Option<(f64, f64, f64)> = None;
    for row in pg.get("rows").arr() {
        let v: Vec<f64> = row.arr().iter().map(|n| n.f()).collect();
        if lv >= v[3] && lv <= v[4] && v[0] <= x && best.map_or(true, |b| v[0] > b.0) { best = Some((v[0], v[1], v[2])); }
    }
    let Some((_, a, b)) = best else { return 1.0 };
    let s = (a * x + b).min(pg.get("cap").f());
    if s > 0.0 { 1.0 + s } else { 1.0 / (1.0 - s) }
}

/// survival: damage tables of a MONSTER attacker (stats `a`) against the player (stats `d`): kind_tab with the roles swapped (mirror of inTables in engine_rules.mjs). Not verified against the game.
fn in_tab(m: &Model, a: &HashMap<String, f64>, d: &HashMap<String, f64>, st_level: f64) -> KindTab {
    let fc = &m.fc;
    let crit_p = (0.05 + g(a, "CritRatePercent") + g(a, "CritRatePercentValue") / a["BaseCritRatePercentValue"] - g(d, "CritAvoidPercent") - g(d, "CritAvoidPercentValue") / d["BaseCritAvoidPercentValue"]).max(0.0).min(1.0);
    let block_p = (g(d, "BlockPercent") + g(d, "BlockPercentValue") / d["BaseBlockPercentValue"] - g(a, "BlockAvoidPercent") - g(a, "BlockAvoidPercentValue") / a["BaseBlockAvoidPercentValue"]).max(0.0).min(1.0);
    let flat = g(a, "DmgAdd") + g(a, "FixedStatusDmgAdd") + g(d, "FixedDmgVulnerable") + g(d, "FixedstatusDmgVulnerable") - g(d, "DmgReduce") - g(d, "FixedStatusDmgReduce");      // flat points, BattleFormulaHandler num3
    let diff = (st_level - fc.plevel).trunc();
    let lk = 1.0 + fc.lo.iter().find(|(kk, _)| *kk == diff.abs()).map_or(fc.max_lo, |(_, v)| *v);
    let gap = a.get("RankScale").copied().unwrap_or(fc.prank) - fc.prank;
    let cm = fc.min_crit.max(1.0 + g(a, "CritPowerPercent") - g(d, "CritAvoidPercent") - g(d, "CritAvoidPercentValue") / d["BaseCritAvoidPercentValue"]);
    let bm = fc.min_block.max(1.0 + g(d, "BlockValuePercent") - g(a, "BlockAvoidPercent") - g(a, "BlockAvoidPercentValue") / a["BaseBlockAvoidPercentValue"]);
    let mut mel = [0.0; 6];
    for e in 0..6 {
        let (add_, red, ma, mr);
        if e == 5 {
            add_ = ELN.iter().map(|n| g(a, &format!("{}DamageAdd", n))).sum::<f64>() / 5.0 / d["BaseElementReduce"];
            red = ELN.iter().map(|n| g(d, &format!("{}DamageReduce", n))).sum::<f64>() / 5.0 / a["BaseElementAdd"];
            ma = (g(a, "KongFuMaster") / d["BaseKongFuResistance"]).max(0.0); mr = (g(d, "KongFuResistance") / a["BaseKongFuMaster"]).max(0.0);
        } else {
            let n = ELN[e];
            add_ = g(a, &format!("{}DamageAdd", n)) / d["BaseElementReduce"]; red = g(d, &format!("{}DamageReduce", n)) / a["BaseElementAdd"];
            ma = (g(a, "ElementMaster") / d["BaseElementResistance"]).max(0.0); mr = (g(d, "ElementResistance") / a["BaseElementMaster"]).max(0.0);
        }
        let mut n = (1.0 + add_ + ma) / (1.0 + red + mr);
        n *= (1.0 + g(a, "DmgAddPercent") + g(a, "PlayerDmgAddScale")) / (1.0 + g(d, "DmgReducePercent") + g(d, "MonsterDmgReduceScale")).max(0.1);
        n = if diff > 0.0 { n * lk } else { n / lk };
        n = if gap > 0.0 { n * (1.0 + gap) } else { n / (1.0 - gap) };
        mel[e] = n * (block_p / bm + (1.0 - block_p) * (1.0 + crit_p * (cm - 1.0)));
    }
    let cook = g(d, "CookFinalDmgReducePercent"); if cook != 0.0 { for v in mel.iter_mut() { *v /= (1.0 + cook).max(0.1); } }          // Dish DMG RES
    if let Some(&p) = a.get("PowerGap") { for v in mel.iter_mut() { *v /= p; } }
    let bf = g(d, "BlockFlat") + g(d, "BlockValue");          // fixed block points of a status or Charm, as their expected value
    KindTab { psr: 1.0, spd: 0.0, foe_spd: 0.0, pc: 0.0, den: a["Attack"] / (a["Attack"] + d["Defence"]), mel, flat: if bf != 0.0 { flat - block_p * bf } else { flat }, atk: a["Attack"], def: 0.0, foe_def: 0.0, block: block_p, ec_a: 0.0, ec_d: 0.0 }
}

fn make_ctx(m: &Model, charms: &[i32], order: &[i32]) -> Ctx {
    let p = m.data.get("player");
    let mut a = p.get("stats").fmap();
    for &c in charms {
        let row = match m.charms.get(&c) { Some(r) => r, None => continue };
        if let Some(st) = &row.stat { for (k, v) in st { *a.entry(k.clone()).or_insert(0.0) += *v; } }
        for sm in &row.stat_mods {
            let mut els: Vec<usize> = order.iter().map(|o| m.skills[o].el).filter(|e| *e != EL_NONE).collect(); els.sort(); els.dedup();
            *a.entry(sm.prop.clone()).or_insert(0.0) += sm.per * (els.len() as f64).min(sm.max);
        }
    }
    let mut kit = Kit::default(); for c in charms { if let Some(r) = m.charms.get(c) { kit.merge(&r.kit); } }
    for (p, v) in &kit.stats { *a.entry(p.clone()).or_insert(0.0) += *v; }
    let mut tabs = Vec::new();
    for st in &m.stages { tabs.push(st.kinds.iter().map(|k| kind_tab(m, &a, &k.stats, &k.elm, st.level)).collect()); }
    let rows: Vec<&CharmRow> = charms.iter().filter_map(|c| m.charms.get(c)).collect();
    let mut hit_trig: Vec<Trig> = rows.iter().flat_map(|r| r.hit_trig.iter().cloned()).collect(); hit_trig.sort_by_key(|t| t.order);
    let mut cast_trig: Vec<Trig> = rows.iter().flat_map(|r| r.cast_trig.iter().cloned()).collect(); cast_trig.sort_by_key(|t| t.order);
    let hit_mods: Vec<HitMod> = rows.iter().flat_map(|r| r.hit_mods.iter().cloned()).collect();
    let knock: Vec<usize> = (0..hit_trig.len()).filter(|&i| hit_trig[i].ops.iter().any(|o| matches!(o.1, TOp::Knockback { .. }))).collect();
    Ctx { interval: turn_time(a["Speed"], m.fc.prank, &m.speed_scale), a, hit_trig, cast_trig, hit_mods, knock, tabs, kit }
}

// ---------------------------------------------------------------- scratch + units
pub struct Scratch { pub standing: usize,
    /// health the next fight begins with (the rooms of a cave are fights in a row); taken by that fight
    pub start_hp: Option<f64>,
    /// turns until the last enemy fell in the last fight (0 = not cleared); `kill` of runFight in engine_rules.mjs
    pub kill: f64,
    /// pretend teammate's HP after the last fight (0 = dead, or switch off)
    pub ally_hp: f64,
    mates: Vec<usize>, gen: i32, taken: Vec<i32>, enemy: Vec<i32>, seen: Vec<i32>, mval: Vec<u32>, area_mark: Vec<i32>, agen: i32, touched: Vec<usize>,
    rpx: Vec<i32>, rpy: Vec<i32>, rst: Vec<i32>, bx: Vec<i32>, by: Vec<i32>, bs: Vec<i32>,
    cp: Vec<i32>, cc: Vec<i32>, ch: Vec<u32>, cv: Vec<f64>, sm: Vec<f64>, ss: Vec<f64>,
    model_id: u64, ctx_cache: HashMap<String, Rc<Ctx>>, pub fights: u64,
}
impl Scratch {
    pub fn new() -> Scratch {
        Scratch { standing: 0, start_hp: None, kill: 0.0, ally_hp: 0.0, mates: Vec::new(), gen: 0, taken: vec![0; GN], enemy: vec![0; GN], seen: vec![0; GN], mval: vec![0; GN], area_mark: vec![0; GN], agen: 0, touched: Vec::new(),
            rpx: vec![], rpy: vec![], rst: vec![], bx: vec![], by: vec![], bs: vec![], cp: vec![], cc: vec![], ch: vec![], cv: vec![], sm: vec![], ss: vec![], model_id: 0, ctx_cache: HashMap::new(), fights: 0 }
    }
}

#[derive(Clone)]
pub struct USkill { id: i32, cd: i32, last: i32, near: bool, shape: usize, geo: usize, def: Option<i32>, ut: usize }
#[derive(Clone)]
pub struct Burn { by: usize, turns: i32, fr: f64, fx: f64, pr: f64 }
#[derive(Clone)]
pub struct Unit {
    side: u8, x: i32, y: i32, face: usize, t: f64, interval: f64, round: i32, hp: f64, ctrl_p: f64, ctrl_acc: f64, burn: Option<Burn>,
    skills: Vec<USkill>, body: Vec<(i32, i32)>, centre: (f64, f64), resil: bool, bar: f64, r_left: i32, mv: i32, prio: (i32, i32), kind: usize,
    dots: Vec<Dot>, buffs: Vec<Status>, shields: Vec<ShieldState>, bsig: String, vuln: f64, dmg_mult: f64, sigil: f64, red: f64, lifesteal: f64, pvul: f64, suck_mul: f64, mv_add: f64, mv_pct: f64, fin: f64, next_vul: f64, hex: Option<(KHex, i32, f64)>, zeal: Option<(i32, f64, f64)>, hurt_me: f64,
    stance: Option<Rc<MSkill>>, own: Option<Own>, hid: bool, gone: bool, taunt_by: Option<usize>, etch: f64, rime: f64, blind_hit: bool, link: Option<usize>, clone_left: i32, kstats: Option<Rc<HashMap<String, f64>>>, mx: f64, gshield: f64, minion: bool,
}

const NO: usize = usize::MAX;
pub struct Chosen { x: i32, y: i32, steps: i32, cx: i32, cy: i32, pub nties: usize }

/// A monster that has died: not a target, and its squares are free.
#[inline] fn corpse(m: &Model, u: &Unit) -> bool { m.surv && u.side != 0 && u.hp <= 0.0 }

fn reachable(m: &Model, sc: &mut Scratch, gi: usize, units: &[Unit], budget: i32) -> usize {
    sc.gen += 1; let gen = sc.gen;
    let gu = &units[gi];
    for (oi, o) in units.iter().enumerate() { if oi != gi && !corpse(m, o) { for b in &o.body { let k = idx(o.x + b.0, o.y + b.1); sc.taken[k] = gen; if o.side != gu.side { sc.enemy[k] = gen; } } } }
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
        for o in units { if o.side != gu.side && !o.hid && !corpse(m, o) {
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
    'o: for o in units { if o.side != gu.side && !o.hid && !corpse(m, o) { for c in &o.body { if (o.x + c.0 - gu.x).abs() + (o.y + c.1 - gu.y).abs() <= lim { near = true; break 'o; } } } }
    if !near { return None; }
    let pn = reachable(m, sc, gi, units, budget);
    if pn == 0 { return None; }
    let (cn, k, np) = (geo.c, geo.k, geo.np); let leap = m.shapes[skill.shape].leap;
    let foes: Vec<usize> = (0..units.len()).filter(|&i| units[i].side != gu.side && !units[i].hid && !corpse(m, &units[i])).collect();
    sc.touched.clear();
    for (i, &fi) in foes.iter().enumerate() { let o = &units[fi]; let bit = 1u32 << i;
        for b in &o.body { let kx = idx(o.x + b.0, o.y + b.1); sc.mval[kx] |= bit; sc.touched.push(kx); } }
    if sc.cp.len() < pn * cn { let n = pn * cn; sc.cp.resize(n, 0); sc.cc.resize(n, 0); sc.ch.resize(n, 0); sc.cv.resize(n, 0.0); }
    let mut nc = 0usize;
    for pi in 0..pn {
        let (rx, ry) = (sc.rpx[pi], sc.rpy[pi]); let (px, py) = ((rx + PAD) as usize, (ry + PAD) as usize);
        for c in 0..cn {
            let ci = idx(rx + geo.cells[2 * c], ry + geo.cells[2 * c + 1]); if m.ground[ci] == 0 || (leap && sc.taken[ci] == sc.gen) { continue; }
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
        let mut mark = 0u32; if gu.side == 0 { for (i, &fi) in foes.iter().enumerate() { if units[fi].hex.is_some() || units[fi].link.is_some() { mark |= 1 << i; } } }          // Sinseal: the marked enemy is attacked first; so is a Decoy Clone
        if mark != 0 { let mut w = 0; for i in 0..nc { if sc.ch[i] & mark != 0 { sc.cp[w] = sc.cp[i]; sc.cc[w] = sc.cc[i]; sc.ch[w] = sc.ch[i]; w += 1; } } if w > 0 { nc = w; } }
        let mut cand = nc;
        let Scratch { rpx, rpy, rst, cp, cc, ch, cv, sm, ss, mval, mates, .. } = sc;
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
                R_MORE_HIT_STATUS => {}          // MoreHitStatusCount: the client only holds the name (which statuses count is not in it), so the rule decides nothing here. Same in engine_rules.mjs.
                R_SAFER | R_STAY_AWAY => {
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
                // enemies with a bigger body first, then the area that covers more of their squares (both read from the rule names; lists 10-13, 16-19)
                R_BIG => narrow!(|i: usize| { let mut n = 0usize; for (b, &fi) in foes.iter().enumerate() { if (ch[i] >> b) & 1 == 1 { n = n.max(units[fi].body.len()); } } -(n as f64) }),
                R_BIG_COVER => { let mut big = 0u32; for (b, &fi) in foes.iter().enumerate() { if units[fi].body.len() > 1 { big |= 1 << b; } }
                    if big != 0 { narrow!(|i: usize| { let (rx, ry) = (rpx[cp[i] as usize], rpy[cp[i] as usize]); let c = cc[i] as usize; let mut n = 0i32;
                        let (lo, hi) = if np > 0 { (c * np * k, (c + 1) * np * k) } else { (c * k, (c + 1) * k) };
                        for o in lo..hi { if mval[((rx + PAD + geo.off[2 * o]) as usize) * GH + (ry + PAD + geo.off[2 * o + 1]) as usize] & big != 0 { n += 1; } }
                        -(n as f64) }) } }
                R_PRIOR_TARGET => narrow!(|i: usize| { let (tx, ty) = tgt(cp[i], cc[i], rpx, rpy); if mval[idx(tx, ty)] == 0 { 1.0 } else { 0.0 } }),
                R_CLOSE_MATE => if gi == 0 && !mates.is_empty() { narrow!(|i: usize| mate_gap(gu, rpx[cp[i] as usize], rpy[cp[i] as usize], units, mates)) },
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

/// PriorCloserTeammate, read as in arena facts AR040: grids from the square cast from to the nearest living teammate (team fights only; empty list: the rule says nothing)
fn mate_gap(me: &Unit, x: i32, y: i32, units: &[Unit], mates: &[usize]) -> f64 {
    let mut d = 1_000_000; for &i in mates { let o = &units[i]; for a in &me.body { for b in &o.body { d = d.min((x + a.0 - o.x - b.0).abs() + (y + a.1 - o.y - b.1).abs()); } } } d as f64
}

// ---------------------------------------------------------------- fight
pub struct Fight<'a> { party: Option<Box<party::Party<'a>>>, heal_to: Option<usize>, revive_used: bool, calm: (i32, f64), duel: Option<*mut Fight<'a>>, taking: bool, outbox: Vec<duel::Thrown>, duel_scale: f64, cast_el: Option<usize>, cast_pvp: f64, ramp_n: i32, round_now: i32, guest: Option<GuestLink<'a>>, ally: Option<Ally>, conv: Option<i32>, my_turn: bool, in_stance: bool, anchor: i32, m: &'a Model, ctx: Rc<Ctx>, stage: usize, units: Vec<Unit>, burst: f64, counters: Vec<i32>, was_gap: i32, mines: Vec<(i32, i32, i32, KHit)>, marks: Vec<(f64, i32)>, stored: f64, fcnt: i32, energy: i32, fnext: f64, frosted: bool, surged: i32, again: bool, fire: HashMap<(i32, i32), (i32, f64)>, immo: i32, phoenix_used: bool, pub unsupported: i32, dealt: f64, btabs: HashMap<String, KindTab>, taken: f64, hl: HealState, pet_uses: HashMap<i32, i32>, summons: Vec<GridSummon>, rng: Rng, turn: i32, counter_state: Option<CounterState>, kcnt: Vec<i32>, low: Vec<bool>, burst_on: Vec<bool>, cel: Vec<i32>, heal_charge: Vec<((f64, f64), i32)>, had_shield: bool, charge: i32, spent: i32,
    hp_bonus: Option<HpBonus>, cast_add: f64, basis: f64, def_diff: Option<(f64, f64, f64)>, diff_spd: bool, cast_dmg: f64, casts: HashMap<i32, i32>, used_once: Vec<i32>, suppression: f64, mon_suppression: f64, fantasia_mult: f64, wave_idx: usize,
    ons: Rc<Vec<KOn>>, mods: Rc<Vec<KMod>>, reds: Rc<Vec<KMod>>, on_st: Vec<OnSt>, orbs: Vec<KHit>, orb_more: i32, crown: i32, single: bool, suck: f64, now: f64,
    n_units: i32, by: bool, strike_vul: f64, dot_tick: bool, dot_uid: u32, first_unit: bool, unit_rank: i32, shadow: bool, shadow_done: bool, deaths: i32, fiend_done: bool, next_cast: Option<(f64, f64, usize)>, totem: Option<usize>, cast_flat: f64, ward: Option<(f64, f64, f64)>, guard: f64, ustats: HashMap<String, Rc<UStat>> }

fn new_unit(side: u8, x: i32, y: i32, face: usize, interval: f64, body: Vec<(i32, i32)>, centre: (f64, f64)) -> Unit {
    Unit { side, x, y, face, t: interval, interval, round: 0, hp: 0.0, ctrl_p: 0.0, ctrl_acc: 0.0, burn: None, skills: vec![], body, centre, resil: false, bar: 0.0, r_left: 0, mv: 0, prio: (0, 0), kind: 0, dots: vec![], buffs: vec![], shields: vec![], bsig: String::new(), vuln: 1.0, dmg_mult: 1.0, suck_mul: 1.0, sigil: 0.0, red: 0.0, lifesteal: 0.0, pvul: 0.0, mv_add: 0.0, mv_pct: 0.0, fin: 0.0, next_vul: 0.0, hex: None, zeal: None, hurt_me: 0.0, own: None, hid: false, gone: false, taunt_by: None, etch: 0.0, rime: 0.0, blind_hit: false, link: None, clone_left: 0, kstats: None, mx: 0.0, stance: None, gshield: 0.0, minion: false }
}

pub fn get_ctx(m: &Model, sc: &mut Scratch, charms: &[i32], order: &[i32]) -> Rc<Ctx> {
    if sc.model_id != m.id { sc.ctx_cache.clear(); sc.mates.clear(); sc.model_id = m.id; }
    let harmony = charms.iter().any(|c| m.charms.get(c).map_or(false, |r| !r.stat_mods.is_empty()));
    let mut key: Vec<i32> = charms.to_vec(); key.sort();
    let mut ks = key.iter().map(|c| c.to_string()).collect::<Vec<_>>().join(",");
    if harmony { let mut els: Vec<usize> = order.iter().map(|o| m.skills[o].el).filter(|e| *e != EL_NONE).collect(); els.sort(); els.dedup(); ks += &format!("|{}", els.len()); }
    if let Some(c) = sc.ctx_cache.get(&ks) { return c.clone(); }
    let c = Rc::new(make_ctx(m, charms, order)); sc.ctx_cache.insert(ks, c.clone()); c
}

const COLD: i32 = 24266;
/// xf: extra flat points of a conditional effect; basis: what the factor multiplies (ATK unless the skill says DEF / shield strength)
#[allow(clippy::too_many_arguments)]
fn base_dmg(limit: f64, tab: &KindTab, fr: f64, fx: f64, el: usize, xf: f64, basis: f64, den: f64) -> f64 { let n0 = (basis * fr / tab.psr + fx) * den; (n0 + (-limit * n0).max((tab.flat + xf) * fr / tab.psr)) * tab.mel[el] }

fn taunted() -> Rc<BuffDef> { Rc::new(BuffDef { dispel: false, leech: 0.0, id: 24216, self_: false, rounds: 1, max: 1, add: 1, chance: 1.0, er: false, mods: vec![], debuff: true, taunt: true, next: false, start: false, red_boost: 0.0, root: false, wet: false, blind: 0.0, lac: None, dodge: 0.0, pos: false, ail: false }) }
/// BattleFormulaHandler.Cure (healAmount in engine_rules.mjs)
fn cure_bonus(m: &Model, a: &HashMap<String, f64>) -> f64 {      // BattleFormulaHandler.CalcCureAdd, soft-capped
    let mut x = g(a, "CureAddPercent") + g(a, "BeCureAddPercent") + (if g(a, "BaseCureAdd") != 0.0 { g(a, "CureAdd") / g(a, "BaseCureAdd") } else { 0.0 }) + (if g(a, "BaseBeCureAdd") != 0.0 { g(a, "BeCureAdd") / g(a, "BaseBeCureAdd") } else { 0.0 });
    let (t, o) = m.cure_cap;
    if x > t { x = t + (x - t) * o / x; }
    x
}
fn heal_amount(m: &Model, a: &HashMap<String, f64>, h: (f64, f64)) -> f64 {
    let x = cure_bonus(m, a);
    let mut num = a["MaxHp"] * h.0 + h.1;
    num *= 1.0 + x;
    num += g(a, "FinalCureScale") * num;
    num.max(0.0).trunc()
}
impl<'a> Fight<'a> {
    pub fn new(m: &'a Model, sc: &mut Scratch, order: &[i32], charms: &[i32], stage: usize, seed: u32) -> Fight<'a> {
        let ctx = get_ctx(m, sc, charms, order);
        let st = &m.stages[stage];
        let mut me = new_unit(0, m.player_pos.0, m.player_pos.1, m.player_face, ctx.interval, m.player_body.clone(), m.player_centre);
        me.hp = if m.surv { ctx.a["MaxHp"] } else { 1e9 }; me.mx = ctx.a["MaxHp"]; me.suck_mul = if m.surv { 1.0 + cure_bonus(m, &ctx.a) } else { 1.0 }; me.mv = m.player_move; me.prio = m.ai_player;
        me.skills = order.iter().map(|id| { let s = &m.skills[id]; USkill { id: *id, cd: s.cd, last: if s.zero_cd { -s.cd } else { 0 }, near: false, shape: s.shape, geo: s.geo, def: Some(*id), ut: 0 } }).collect();
        let mut units = vec![me];
        for &(k, x, y, f) in &st.units {
            let kind = &st.kinds[k];
            let mut u = new_unit(1, x, y, f, kind.interval, kind.body.clone(), kind.centre);
            u.hp = kind.stats["MaxHp"]; u.resil = kind.resil; u.bar = kind.bar0; u.mv = kind.mv; u.prio = kind.prio; u.kind = k;
            u.skills = kind.skills.iter().map(|s| USkill { id: s.id, cd: s.cd, last: s.last0, near: s.near, shape: s.shape, geo: s.geo, def: None, ut: 0 }).collect();
            units.push(u);
        }
        let mut heal_charge: Vec<((f64, f64), i32)> = vec![];
        let mut hl = HealState { start: vec![], idle: vec![], lock: vec![], light: vec![], lethal: vec![], potion: None };
        if m.surv {
            let mut modp: Option<(i32, f64)> = None;
            for c in charms { if let Some(row) = m.charms.get(c) { for e in &row.heals { match e.on {
                0 => hl.start.push(e.h), 1 => hl.idle.push(e.h), 2 => hl.lock.push((e.h, e.lock, 0)), 3 => hl.light.push((e.h, e.n, 0)), 4 => hl.lethal.push((e.h, false, e.purge)),
                5 => hl.potion = Some(Potion { h: e.h, count: e.start, every: e.every, cap: e.cap, below: e.below, mult: 1.0, t: 0 }),
                7 => heal_charge.push((e.h, e.n)),
                _ => modp = Some((e.every, e.mult)) } } } }
            if let (Some(p), Some((ev, mu))) = (hl.potion.as_mut(), modp) { p.every = ev; p.mult = mu; }
        }
        let (mut ons, mut mods, mut reds) = (ctx.kit.on.clone(), ctx.kit.mods.clone(), ctx.kit.reds.clone());
        for id in order { let k = &m.skills[id].kit; ons.extend(k.on.iter().cloned()); mods.extend(k.mods.iter().cloned()); reds.extend(k.reds.iter().cloned()); }
        let (kcnt, low, charge) = (vec![0; ctx.kit.counters.len()], vec![false; ctx.kit.low_hp.len()], ctx.kit.charge_cap.min(ctx.kit.charge_start));
        let guest = GuestLink::new(m, stage, seed);
        Fight { party: None, heal_to: None, revive_used: false, calm: (0, 0.0), duel: None, taking: false, outbox: vec![], duel_scale: 1.0, cast_el: None, cast_pvp: 1.0, guest, ramp_n: 0, round_now: 1, ally: None, conv: None, my_turn: false, in_stance: false, anchor: 0, shadow: false, shadow_done: false, deaths: 0, fiend_done: false, next_cast: None, totem: None, cast_flat: 0.0, was_gap: 0, mines: vec![], marks: vec![], stored: 0.0, fcnt: 0, energy: 0, fnext: 0.0, frosted: false, surged: 0, again: false, fire: HashMap::new(), immo: 0, phoenix_used: false, rng: Rng::new(seed), turn: 1, counter_state: None, kcnt, burst_on: low.clone(), cel: vec![0; ctx.kit.charge_el.len()], heal_charge, low, had_shield: false, charge, spent: 0, hp_bonus: None, cast_add: 0.0, basis: -1.0, def_diff: None, diff_spd: false, cast_dmg: 0.0, casts: HashMap::new(), used_once: vec![], suppression: 1.0, mon_suppression: 1.0, fantasia_mult: 1.0, wave_idx: 0, on_st: ons.iter().map(|_| OnSt { cnt: 0, used: 0, acc: 0.0 }).collect(), ons: Rc::new(ons), mods: Rc::new(mods), reds: Rc::new(reds), orbs: vec![], orb_more: 0, crown: 1, single: false, suck: 0.0, now: 0.0, m, ctx, stage, units, burst: 0.0, counters: vec![0; m.n_trig], unsupported: 0, dealt: 0.0, btabs: HashMap::new(), taken: 0.0, hl, pet_uses: HashMap::new(), summons: vec![], n_units: 0, by: false, strike_vul: 0.0, dot_tick: false, dot_uid: 0, first_unit: false, unit_rank: 1, ward: None, guard: 0.0, ustats: HashMap::new() }
    }

    fn hit(&mut self, di: usize, fr: f64, fx: f64, el: usize, tech: bool, mut mult: f64) {
        let ctx = self.ctx.clone();
        let mut flat = 0.0;
        if tech { let any = if ctx.hit_mods.iter().any(|h| h.any) { self.debuff_n(di) } else { 0.0 }; let d = &self.units[di]; for hm in &ctx.hit_mods {
            let mut n = 0.0;
            if hm.any { n += any; }
            if hm.burn && d.burn.as_ref().map_or(false, |b| b.turns > 0) { n += 1.0; }
            if hm.control && d.ctrl_p > 0.0 { n += 1.0; }
            mult *= 1.0 + hm.per * hm.max.min(n); flat += hm.flat * hm.max.min(n);
        } }
        let (mut add, mut xf, mut vul) = (0.0, flat, (if el == 5 { self.units[di].pvul } else { 0.0 }) + self.strike_vul);          // conditional bonuses join the additive StatusDmgAddPer / StatusDmgVulnerablePer sums
        if self.dot_tick { add += ctx.kit.dot_add; xf += ctx.kit.dot_flat; }
        if tech {
            let k = &ctx.kit; add += self.cast_add; xf += self.cast_flat;
            if k.debuff_add != 0.0 { let p = self.debuff_p(di); add += k.debuff_add * p; xf += k.debuff_flat * p; }
            if self.units[di].sigil > 0.0 { let sg = self.units[di].sigil; for s in &k.sigil { vul += s.1 * sg; xf += s.2 * sg; } self.units[di].sigil = 0.0; }
            if let Some((unit, per, max)) = self.def_diff { let t = self.tab_for(di); let q = if self.diff_spd { t.spd / t.foe_spd.max(1.0) } else { t.def / t.foe_def.max(1.0) }; add += max.min(((q - 1.0) / unit + 1e-9).floor().max(0.0) * per); }
        }
        if tech {
            let mods = self.mods.clone();
            for md in mods.iter() { let c = self.cond_k(md, di, el); if c > 0.0 { add += md.add * c; xf += md.flat * c; } }
            if self.units[di].next_vul > 0.0 { vul += self.units[di].next_vul; self.units[di].next_vul = 0.0; }
            if let Some(z) = self.units[di].zeal { vul += z.1; xf += z.2; self.units[di].zeal = if z.0 <= 1 { None } else { Some((z.0 - 1, z.1, z.2)) }; }
        }
        if let Some(h) = &self.units[di].hex { add += h.0.add; xf += h.0.flat; }
        let arena = self.arena_k(); let (dm, vuln) = (self.units[0].dmg_mult, self.units[di].vuln);
        let tabv: KindTab; let buffed = !self.units[0].bsig.is_empty() || !self.units[di].bsig.is_empty();
        let tab: &KindTab = if buffed || self.units[di].kstats.is_some() { tabv = self.tab_buffed(di); &tabv } else { &ctx.tabs[self.stage][self.units[di].kind] };
        let basis = if tech && self.basis >= 0.0 { self.basis } else { tab.atk };
        let mut den = tab.den; let pc = tab.pc;
        if tech { if let Some((frac, fixed, per, max)) = ctx.kit.ign { let x = 1.0 + per * max.min(self.units[0].buffs.iter().filter(|s| s.b.pos).count() as f64); den = tab.atk / (tab.atk + (tab.foe_def - tab.foe_def * frac * x - fixed * x).max(0.0)); } }
        let lost = if tech { self.hp_bonus.map_or(1.0, |h| 1.0 + self.hp_more(di, &h)) } else { 1.0 };      // more damage per share of HP lost: a factor of its own
        let dmg = base_dmg(self.m.fixed_limit, tab, fr, fx, el, xf, basis, den) * (mult * (dm + add + vuln - 1.0 + vul).max(0.0) * lost * self.suppression * self.fantasia_mult * self.special_mult(di) * arena);
        self.deal(di, dmg); if tech { self.cast_dmg += dmg; }
        if self.m.surv && self.units[0].hp > 0.0 {
            let mx = self.units[0].mx;
            if tech && ctx.kit.suck > 0.0 { self.units[0].hp = mx.min(self.units[0].hp + (ctx.kit.suck_cap * mx).min((dmg * ctx.kit.suck + ctx.kit.suck_flat * fr) * self.units[0].suck_mul).trunc()); }
            if tech { let mut ls = vec![]; for s in &self.units[di].buffs { if s.b.leech > 0.0 { ls.push(s.b.leech); } } let sm = self.units[0].suck_mul; for l in ls { self.units[0].hp = mx.min(self.units[0].hp + (0.5 * mx).min(dmg * l * sm).trunc()); } }          // Blood Source
            if self.units[0].lifesteal > 0.0 { let ls = self.units[0].lifesteal; self.units[0].hp = mx.min(self.units[0].hp + (dmg * ls * self.units[0].suck_mul).trunc()); }
        }
        if !tech { return; }
        if self.suck > 0.0 && self.m.surv && self.units[0].hp > 0.0 { let mx = self.units[0].mx; self.units[0].hp = mx.min(self.units[0].hp + (0.5 * mx).min(dmg * self.suck * self.units[0].suck_mul).trunc()); }
        for (fe, b) in &ctx.kit.hit_buffs { if fe.map_or(true, |e| e == el) { self.apply_buff_row(di, b); } }
        for t in &ctx.hit_trig {
            if let Some(fe) = t.filter_el { if el != fe { continue; } }
            if t.counter > 0 { self.counters[t.uid] += 1; if self.counters[t.uid] < t.counter { continue; } self.counters[t.uid] -= t.counter; }
            for (hitp, op) in &t.ops {
                if !*hitp { continue; }
                match op {
                    TOp::ExtraHit { fr, fx, el, hp } => { let w = t.chance * (if t.crit { pc } else { 1.0 }) * (match hp { Some(h) => 1.0 + self.hp_more(di, h), None => 1.0 }); self.hit(di, *fr, *fx, *el, false, w) },
                    TOp::Delay { frac, base, skip_resil } => if !(*skip_resil && self.units[di].resil) { let iv = self.units[di].interval; let ecv = self.tab_for(di).ec(*base); self.units[di].t += *frac * iv * ecv * t.chance; },
                    _ => {}
                }
            }
        }
        if !self.ons.is_empty() { let sg = self.single; self.emit("hit", di, el as i32, sg, dmg, pc); }
        if self.m.surv && !self.in_stance && self.units[di].hp > 0.0 && self.units[0].hp > 0.0 { if let Some(st) = self.units[di].stance.clone() { self.in_stance = true; self.mon_hit(di, &st, 1.0); self.in_stance = false; } }          // counterattack stance
    }

    /// Every enemy is down: the fight is over.
    fn cleared(&self) -> bool { !self.units.iter().any(|u| u.side != 0 && !u.gone && u.hp > 0.0) }

    // ---- kit helpers (mirror of the functions of the same purpose in engine_rules.mjs)
    fn deal(&mut self, di: usize, dmg: f64) { self.deal_t(di, dmg, false); }
    fn deal_t(&mut self, di: usize, dmg: f64, tru: bool) {          // the blow that brings an enemy to 0 counts as a kill
        if di == 1 && self.duel.is_some() { self.duel_hit(dmg); return; }
        if let Some(l) = self.units[di].link {          // Clone: what it loses, the enemy it is tied to loses too, as True damage
            let lost = dmg.min(self.units[di].hp.max(0.0)); self.units[di].hp -= dmg; if self.units[di].hp <= 0.0 { self.park(di); }
            if lost > 0.0 && self.units[l].hp > 0.0 { self.deal_t(l, lost, true); } return;
        }
        let was = self.units[di].hp; let soaked = if self.guest.is_some() { self.guest_soak(di, dmg) } else { dmg }; self.units[di].hp -= soaked; 
        self.dealt += if self.m.surv && self.units[di].side != 0 { soaked.min(was.max(0.0)) + (dmg - soaked) } else { dmg };          // overkill is not counted (facts B024)
        if !tru { if let Some(h) = self.units[di].hex.as_mut() { h.2 += dmg.min(was.max(0.0)); } }
        if was > 0.0 && self.units[di].hp <= 0.0 && self.by { self.emit("unit_kill", di, -1, false, 0.0, 1.0); return; }
        if was > 0.0 && self.units[di].hp <= 0.0 {
            let ctx = self.ctx.clone(); for b in &ctx.kit.kill { self.add_status(0, b); }
            if let Some((_, b)) = &ctx.kit.crown { if !self.has_st(0, b.id) { self.crown -= 1; } }
            let over = -self.units[di].hp; self.emit("kill", di, -1, false, over, 1.0);
        }
    }
    fn has_st(&self, ui: usize, id: i32) -> bool { self.units[ui].buffs.iter().any(|s| s.b.id == id) }
    fn hp_more(&self, di: usize, h: &HpBonus) -> f64 { h.max.min(((1.0 - self.units[di].hp / self.kst(di)["MaxHp"]) / h.unit + 1e-9).floor().max(0.0) * h.per) }
    fn debuff_n(&self, di: usize) -> f64 {
        let d = &self.units[di]; let o = |b: bool| if b { 1.0 } else { 0.0 };
        let mut n = d.buffs.iter().filter(|s| s.b.debuff).count() as f64 + d.ctrl_p + d.burn.as_ref().map_or(0.0, |b| if b.turns > 0 { b.pr } else { 0.0 }) + o(d.next_vul > 0.0) + o(d.hex.is_some()) + o(d.zeal.is_some());
        for t in &d.dots { if t.turns > 0 { n += t.pr; } }
        n
    }
    fn cond_k(&self, m: &KMod, di: usize, el: usize) -> f64 {
        if m.single && !self.single { return 0.0; }
        if m.el >= 0 && m.el != el as i32 { return 0.0; }
        if m.need != 0 && !self.has_st(0, m.need) { return 0.0; }
        if m.own_turn && !self.my_turn { return 0.0; }          // Spirit in Fire
        if m.foe_deb && !(self.debuff_n(di) > 0.0) { return 0.0; }          // Aberrancy
        if m.above > 0.0 && !(self.units[di].hp > m.above * self.kst(di)["MaxHp"]) { return 0.0; }
        if m.near_r > 0 && self.foes_near(0, m.near_r).len() as i32 > m.near_max { return 0.0; }
        if m.over_r > 0 && !(self.foes_near(0, m.over_r).len() as i32 > m.over_n) { return 0.0; }
        let mut k = 1.0;
        if m.own_max > 0 { let mut ids: Vec<i32> = self.units[0].buffs.iter().filter(|s| s.b.debuff).map(|s| s.b.id).collect(); ids.sort(); ids.dedup(); k *= m.own_max.min(ids.len() as i32) as f64; }          // Blight Armor
        if m.lost_u > 0.0 { k *= m.lost_max.min(((1.0 - self.units[di].hp / self.kst(di)["MaxHp"]) / m.lost_u + 1e-9).floor()); }
        if m.orbs > 0 { k *= m.orbs.min(self.orbs.len() as i32) as f64; }
        if m.type_max > 0 { k *= 1.0 + m.type_per * (m.type_max as f64).min(self.debuff_n(di)); }
        k
    }
    /// events (emit in engine_rules.mjs). di = the enemy concerned, or NO
    fn kst(&self, ui: usize) -> &HashMap<String, f64> { match &self.units[ui].kstats { Some(k) => k, None => &self.m.stages[self.stage].kinds[self.units[ui].kind].stats } }
    fn emit(&mut self, ev: &str, di: usize, el: i32, single: bool, dmg: f64, pc: f64) { self.emit_w(ev, di, el, single, dmg, pc, 1.0); }
    #[allow(clippy::too_many_arguments)]
    fn emit_w(&mut self, ev: &str, di: usize, el: i32, single: bool, dmg: f64, pc: f64, w0: f64) {
        let ons = self.ons.clone();
        for (i, e) in ons.iter().enumerate() {
            if e.ev != ev { continue; }
            if e.el >= 0 && e.el != el { continue; }
            if e.single && !single { continue; }
            if e.need != 0 && !self.has_st(0, e.need) { continue; }
            if e.no != 0 && self.has_st(0, e.no) { continue; }
            if e.r > 0 && di != NO && self.gap(0, di) > e.r { continue; }
            if ev == "enter" && !e.moving && self.was_gap <= e.r { continue; }
            if e.every > 0 { self.on_st[i].cnt += 1; if self.on_st[i].cnt < e.every { continue; } self.on_st[i].cnt = 0; }
            if e.lim > 0 && self.on_st[i].used >= e.lim { continue; }
            let mut p = if e.er && di != NO { self.tab_for(di).ec(e.p) } else { e.p }; if e.sure != 0 && di != NO && (self.has_st(di, e.sure) || (e.sure2 != 0 && self.has_st(di, e.sure2))) { p = 1.0; } if e.crit { p *= pc; } p *= w0;
            if !e.w { if p < 1.0 && self.rng.random() >= p { continue; } p = 1.0; }
            if p <= 0.0 { continue; }
            self.on_st[i].used += 1;
            for a in &e.acts { self.act(a, di, p, dmg, 1); }
        }
    }
    fn gap_sq(&self, a: usize, b: usize) -> i32 {
        let (a, b) = (&self.units[a], &self.units[b]); let mut d = 1_000_000_000;
        for c in &a.body { for e in &b.body { let v = (a.x + c.0 - b.x - e.0).abs().max((a.y + c.1 - b.y - e.1).abs()); if v < d { d = v; } } }
        d
    }
    fn foes_sq(&self, c: usize, r: i32) -> Vec<usize> { (1..self.units.len()).filter(|&o| self.units[o].side != 0 && self.units[o].hp > 0.0 && (o == c || self.gap_sq(o, c) <= r)).collect() }
    fn act(&mut self, a: &KAct, di: usize, w: f64, dmg: f64, stacks: i32) {
        match a.k {
            AK::MyShield => { if self.m.surv && self.units[0].hp > 0.0 { let amt = self.shield_cut((a.by_hp * self.units[0].mx + a.fixed).trunc()); self.push_shield(a.id, amt, a.n, false); } }
            AK::Knock => { let tg = if a.r > 0 { self.foes_near(0, a.r) } else if di != NO { vec![di] } else { vec![] }; for o in tg { if self.rng.random() < a.p * w { self.shove(o, a.n); } } }
            AK::Consume => { if di != NO && self.has_st(di, a.id) { self.units[di].buffs.retain(|s| s.b.id != a.id); self.refresh_side(di); for x in &a.acts { self.act(x, di, w, dmg, stacks); } } }
            AK::Warp => { let m = self.m; let (mx, my) = (self.units[0].x, self.units[0].y); let mut l: Vec<(i32, i32)> = vec![];
                for x in -a.r..=a.r { for y in -a.r..=a.r { if x.abs() + y.abs() <= a.r && (x != 0 || y != 0) && self.free_at(m, 0, mx + x, my + y) { l.push((mx + x, my + y)); } } }
                if !l.is_empty() { let p = l[self.rng.int(l.len())]; self.units[0].x = p.0; self.units[0].y = p.1; self.me_moved(); } }
            AK::Mine => { if di != NO && (a.p >= 1.0 || self.rng.random() < a.p * w) { let m = (self.units[di].x, self.units[di].y, a.n, a.h.unwrap()); self.mines.push(m); self.mine_check(); } }
            AK::Recast => self.again = true,
            AK::CapBuff => { let n: i32 = self.units[0].buffs.iter().filter(|s| a.ids.contains(&s.b.id)).map(|s| s.stacks).sum(); if n < a.n { self.apply_buff_row(0, a.b.as_ref().unwrap()); } }
            AK::Fusion => { self.fcnt += 1; if self.fcnt % a.n == 0 { self.fnext = a.add * self.energy as f64; self.energy = 0; } else { let r = self.rng.int(3) as i32; self.energy = a.r.min(self.energy + 1 + r); } }
            AK::Rime => { if di != NO && self.units[di].hp > 0.0 { self.units[di].rime += w; if self.units[di].rime >= a.n as f64 { self.units[di].rime = 0.0; self.apply_buff_row(di, a.b.as_ref().unwrap()); } } }
            AK::Ground => { let (mx, my) = (self.units[0].x, self.units[0].y); let mut cells = vec![]; for x in -a.r..=a.r { for y in -a.r..=a.r { if x.abs() + y.abs() <= a.r { cells.push((mx + x, my + y)); } } }
                let st = self.foes_near(0, a.r); let h = a.h.unwrap(); self.burn_ground(&cells, &st, &h, a.n, w); }
            AK::FireHeal => { let (mx, my) = (self.units[0].x, self.units[0].y); let n = self.count_fire(mx, my, a.r); if n > 0.0 && self.m.surv && self.units[0].hp > 0.0 { self.heal_me(a.heal, w * n.min(1.0) * (1.0 + a.add * (a.unit as f64).min((n - 1.0).max(0.0)))); } }
            AK::FireStacks => { let (mx, my) = (self.units[0].x, self.units[0].y); let n = self.count_fire(mx, my, a.r); self.set_stacks(a.b.as_ref().unwrap(), n.round() as i32); }
            AK::Buff => { let b = a.b.as_ref().unwrap();
                if a.who == 2 { for o in self.foes_near(0, a.r) { for _ in 0..a.n { self.apply_buff_row(o, b); } } }
                else { let u = if a.who == 1 { 0 } else { di }; if u != NO { match self.heal_to.filter(|_| a.who == 1) {          // "for that target"
                    Some(p) => { let other = p != self.me(); self.on_player(p, |f| { for _ in 0..a.n { f.apply_buff_row(0, b); }
                        // a self buff's rounds count the turn it is cast in; someone else's turn is not running, so they get one less (Hallowed Aegis: the table's 1)
                        if other && b.rounds > 1 { if let Some(s) = f.units[0].buffs.iter_mut().find(|s| s.b.id == b.id) { s.left = b.rounds - 1; } } }) }
                    None => for _ in 0..a.n { self.apply_buff_row(u, b); } } } } }
            AK::Hit => {
                let mut c = if a.at { 0 } else { di }; if c == NO { return; }
                if a.pick > 0 { let l: Vec<usize> = self.foes_near(c, a.pick).into_iter().filter(|&o| o != c).collect(); if l.is_empty() { return; } c = l[self.rng.int(l.len())]; }
                let tg = if a.r > 0 { if a.sq { self.foes_sq(c, a.r) } else { self.foes_near(c, a.r) } } else { vec![c] };
                let h = a.h.unwrap(); for o in tg { self.kit_hit(o, &h, w * (if a.mul { stacks as f64 } else { 1.0 }), 0.0, 0.0, -1.0); }
            }
            AK::Over => if di != NO && dmg > 0.0 { for o in self.foes_near(di, a.r) { self.deal_t(o, dmg * a.frac * w, true); } },
            AK::Orb => { let h = a.h.unwrap(); for _ in 0..a.n { self.add_orb(h); } }
            AK::Heal => if self.m.surv && self.units[0].hp > 0.0 { match self.heal_to { Some(p) => self.heal_around(p, 1, a.heal, w), None => { self.heal_me(a.heal, w); } } },
            AK::Cd => { let round = self.units[0].round; let l: Vec<usize> = (0..self.units[0].skills.len()).filter(|&i| { let s = &self.units[0].skills[i]; round - s.last <= s.cd }).collect(); if !l.is_empty() { let i = l[self.rng.int(l.len())]; self.units[0].skills[i].last -= a.n; } }
            AK::Unstack => { let s = self.units[0].buffs.iter().find(|s| s.b.id == a.id).map(|s| (s.b.clone(), s.stacks)); if let Some((b, n)) = s { self.set_stacks(&b, n - a.n); } }
            AK::Dispel => for _ in 0..a.n { let l: Vec<usize> = (0..self.units[0].buffs.len()).filter(|&i| self.units[0].buffs[i].b.debuff).collect(); if l.is_empty() { break; } let x = l[self.rng.int(l.len())]; self.units[0].buffs.remove(x); self.refresh_side(0); },
            AK::Stack => {
                let u = if a.who == 1 { 0 } else { di }; if u == NO { return; }
                let b = a.b.as_ref().unwrap(); self.add_status(u, b); let n = self.units[u].buffs.iter().find(|s| s.b.id == b.id).unwrap().stacks;
                if n >= a.need || (a.p > 0.0 && self.rng.random() < a.p) { self.units[u].buffs.retain(|s| s.b.id != b.id); self.refresh_side(u); for x in &a.acts { self.act(x, di, w, dmg, n); } }
            }
            AK::Dot => if di != NO { self.add_dot(di, a, false); },
            AK::Tick => { let l = if a.r > 0 { self.foes_near(0, a.r) } else if di != NO { vec![di] } else { vec![] };
                for o in l { let ds: Vec<u32> = self.units[o].dots.iter().filter(|d| d.ero).map(|d| d.uid).collect(); for q in ds { if let Some(dt) = self.units[o].dots.iter().find(|d| d.uid == q && d.turns > 0).cloned() { if self.units[o].hp > 0.0 { self.tick_dot(o, &dt); } } } } }
            AK::OverShield => if self.m.surv && dmg > 0.0 { let cut = self.shield_cut(dmg); let p = self.heal_to.unwrap_or(self.me()); let (id, n) = (a.id, a.n);          // on the one who was healed
                self.on_player(p, |f| { let old = f.units[0].shields.iter().find(|s| s.id == id).map_or(0.0, |s| s.amount); f.push_shield(id, cut + old, n, false); }); },
            AK::Spawn => if di != NO && (self.units.iter().filter(|u| !u.gone && u.own.as_ref().map_or(false, |o| o.def.id == a.unit && o.owner == self.me())).count() as i32) < a.n { let d = self.m.udefs[&(a.unit, self.unit_rank)].clone(); let (x, y) = (self.units[di].x, self.units[di].y); self.spawn_unit(&d, -1, x, y, false, false); },
            AK::AdvUnit => { let l: Vec<usize> = (0..self.units.len()).filter(|&i| self.units[i].own.as_ref().map_or(false, |o| o.owner == self.me()) && !self.units[i].gone && self.gap(i, 0) <= a.r).collect(); if !l.is_empty() { let u = l[self.rng.int(l.len())]; let now = self.now; let u = &mut self.units[u]; u.t = now.max(u.t - a.frac * u.interval); } }
            AK::UnitShield => { let l: Vec<usize> = (0..self.units.len()).filter(|&i| !self.units[i].gone && self.units[i].own.as_ref().map_or(false, |o| o.life < 0 && o.owner == self.me())).collect(); if !l.is_empty() { let u = l[self.rng.int(l.len())]; let am = a.by_hp * self.units[0].mx + a.fixed; self.units[u].own.as_mut().unwrap().sh = Some((am, a.n, a.red)); } }
            AK::Zeal => { let mut t = NO; for o in 1..self.units.len() { let u = &self.units[o]; if u.side != 0 && u.hp > 0.0 && u.hurt_me > 0.0 && (t == NO || u.hurt_me > self.units[t].hurt_me) { t = o; } } if t != NO { self.units[t].zeal = Some((a.n, a.add, a.flat)); } }
        }
    }
    // ---- damage over time (addDot / tickDot in engine_rules.mjs)
    fn add_dot(&mut self, di: usize, a: &KAct, tech: bool) {
        if self.m.arena && self.rng.random() >= self.arena_chance() { return; }
        let by = self.me(); let h = a.h.unwrap(); let ds = &mut self.units[di].dots;
        let old = if a.stacks { None } else { ds.iter().position(|x| x.id == a.id && x.turns > 0) };
        if let Some(i) = old { ds[i].turns += a.n; } else { ds.retain(|x| x.turns > 0); self.dot_uid += 1; ds.push(Dot { by, id: a.id, turns: a.n, fr: h.fr, fx: h.fx, el: h.el, pr: 1.0, uid: self.dot_uid, ero: a.ev.is_empty(), late: a.late, ev: a.ev.clone() }); }
        if tech { self.emit("debuffed", di, h.el as i32, false, 0.0, 1.0); }
        if a.ev.is_empty() && !a.quiet { self.emit("eroded", di, h.el as i32, false, 0.0, 1.0); }
    }
    fn tick_dot(&mut self, di: usize, dt: &Dot) {
        self.dot_tick = dt.ero; let pr = if dt.late > 0.0 && dt.turns as f64 <= dt.late { 2.0 * dt.pr } else { dt.pr };
        self.hit(di, dt.fr, dt.fx, dt.el, false, pr); self.dot_tick = false;
        if !dt.ev.is_empty() { self.emit(&dt.ev, di, dt.el as i32, false, 0.0, 1.0); }
    }
    fn tick_dots(&mut self, gi: usize) {
        if self.units[gi].dots.is_empty() { return; }
        let ds: Vec<u32> = self.units[gi].dots.iter().map(|d| d.uid).collect();
        for q in ds { if let Some(dt) = self.units[gi].dots.iter().find(|d| d.uid == q && d.turns > 0).cloned() { self.tick_dot(gi, &dt); if let Some(d) = self.units[gi].dots.iter_mut().find(|d| d.uid == q) { d.turns -= 1; } } }
    }
    // ---- summoned units (mirror of the functions of the same purpose in engine_rules.mjs)
    fn park(&mut self, ui: usize) { let u = &mut self.units[ui]; u.gone = true; u.hid = true; u.x = 40; u.y = 40; u.hp = 0.0; u.t = 1e18; }
    fn stage_unit(&self, st: Rc<UStat>) -> Rc<UStat> {          // the stage's status for summoned units, on their own stats
        let u = match &self.m.stages[self.stage].rules { Some(r) if !r.units.is_empty() => &r.units, _ => return st };
        let add: std::collections::BTreeMap<String, f64> = u.iter().cloned().collect();
        let gz = |k: &str| add.get(k).copied().unwrap_or(0.0);
        Rc::new(UStat { key: format!("{}@stage", st.key), s: apply_stats(&st.s, &add), dmg: st.dmg + gz("StatusDmgAddPer"), red: st.red + gz("StatusDmgReducePer") })
    }
    fn unit_stats(&mut self, def: &Rc<UDef>, first: bool) -> Rc<UStat> {
        let key = format!("{}{}", def.key, if first { "f" } else { "" }); if let Some(r) = self.ustats.get(&key) { return r.clone(); }
        let a = &self.ctx.a; let mut s0 = a.clone(); let mut add: std::collections::BTreeMap<String, f64> = std::collections::BTreeMap::new();
        for (i, p) in MAIN4.iter().enumerate() { s0.insert(p.to_string(), a[*p] * def.mul[i] + def.add[i]); }
        for (p, v) in &def.stats { *add.entry(p.clone()).or_insert(0.0) += *v; }
        for q in &self.ctx.kit.sum { for (p, v) in q.mods.iter().chain(if first { q.first.iter() } else { [].iter() }) { *add.entry(p.clone()).or_insert(0.0) += *v; } }
        let gz = |k: &str| add.get(k).copied().unwrap_or(0.0);
        let r = Rc::new(UStat { s: apply_stats(&s0, &add), dmg: gz("StatusDmgAddPer"), red: gz("StatusDmgReducePer"), key: key.clone() }); self.ustats.insert(key, r.clone()); r
    }
    fn unit_tab(&mut self, gi: usize, o: usize, sure: Option<(i32, f64, f64)>) -> KindTab {
        let st = self.units[gi].own.as_ref().unwrap().st.clone();
        let key = format!("u|{}{}|{}|{}|{}", st.key, if sure.is_some() { "s" } else { "" }, self.units[o].bsig, self.units[o].kind, self.units[o].kstats.is_some()); if let Some(t) = self.btabs.get(&key) { return t.clone(); }
        let a = match sure { Some((_, c, b)) => { let mut add = std::collections::BTreeMap::new(); add.insert("CritRatePercent".to_string(), c); add.insert("BlockAvoidPercent".to_string(), b); apply_stats(&st.s, &add) } None => st.s.clone() };
        let d = if self.units[o].bsig.is_empty() { self.kst(o).clone() } else { apply_stats(self.kst(o), &fold_mods(&self.units[o].buffs)) };
        let t = kind_tab(self.m, &a, &d, &self.m.stages[self.stage].kinds[self.units[o].kind].elm, self.m.stages[self.stage].level); self.btabs.insert(key, t.clone()); t
    }
    fn body_free(&self, body: &[(i32, i32)], skip: usize, x: i32, y: i32) -> bool {
        for c in body { if self.m.ground[idx(x + c.0, y + c.1)] == 0 { return false; } }
        for (ui, u) in self.units.iter().enumerate() { if ui != skip && !corpse(self.m, u) { for c in &u.body { for d in body { if u.x + c.0 == x + d.0 && u.y + c.1 == y + d.1 { return false; } } } } }
        true
    }
    fn free_spot(&self, body: &[(i32, i32)], x: i32, y: i32) -> Option<(i32, i32)> {
        for r in 0..=8i32 { for dx in -r..=r { let k = r - dx.abs(); for dy in if k != 0 { vec![-k, k] } else { vec![0] } { if self.body_free(body, NO, x + dx, y + dy) { return Some((x + dx, y + dy)); } } } }
        None
    }
    #[allow(clippy::too_many_arguments)]
    fn spawn_unit(&mut self, def: &Rc<UDef>, life: i32, x: i32, y: i32, stealth: bool, wait: bool) {
        let first = life < 0 && !self.first_unit; let st = self.unit_stats(def, first); let st = self.stage_unit(st); let iv = turn_time(st.s["Speed"], self.m.fc.prank, &self.m.speed_scale);
        let p = match self.free_spot(&def.body, x, y) { Some(p) => p, None => return };
        if first { self.first_unit = true; }
        let mut u = new_unit(0, p.0, p.1, self.units[0].face, iv, def.body.clone(), def.centre); u.mv = def.mv; u.mx = st.s["MaxHp"]; u.hp = u.mx; u.t = self.now + if wait { iv } else { 0.0 };
        let more: i32 = self.ctx.kit.sum.iter().map(|q| q.life).sum();
        u.own = Some(Own { owner: self.me(), def: def.clone(), st, life: if life > 0 { (life + more).max(1) } else { -1 }, stealth, sh: None, vig: false, fol: def.follow.as_ref().map_or(0, |f| f.2), immune: false });
        u.skills = def.skills.iter().enumerate().map(|(i, q)| USkill { id: q.id, cd: q.cd, last: if q.zero { -q.cd } else { 0 }, near: false, shape: q.shape, geo: q.geo, def: None, ut: i }).collect();
        let ui = self.units.len(); self.units.push(u); self.n_units += 1; self.sync_units();
        if let Some((h, r, taunt, pull)) = &def.enter {
            let l = self.foes_near(ui, *r); for &o in &l { self.unit_hit(ui, o, h, 1.0, None, false); if *taunt > 0.0 { self.taunt_foe(ui, o, *taunt); } }
            if *pull { for &o in &l { if self.units[o].hp > 0.0 && !self.units[o].resil && self.units[o].link.is_none() { let (x, y) = (self.units[ui].x, self.units[ui].y); if let Some(q) = self.pull_spot(o, x, y) { self.units[o].x = q.0; self.units[o].y = q.1; } } } }
        }
    }
    fn pull_spot(&self, o: usize, x: i32, y: i32) -> Option<(i32, i32)> {
        let d0 = (self.units[o].x - x).abs() + (self.units[o].y - y).abs();
        for r in 1..d0 { for dx in -r..=r { let k = r - dx.abs(); for dy in if k != 0 { vec![-k, k] } else { vec![0] } { if self.body_free(&self.units[o].body, o, x + dx, y + dy) { return Some((x + dx, y + dy)); } } } }
        None
    }
    fn taunt_foe(&mut self, u: usize, o: usize, p: f64) { if self.rng.random() < p * self.arena_chance() { let b = taunted(); self.add_status(o, &b); self.units[o].taunt_by = Some(u); } }
    fn sync_units(&mut self) { if !self.ctx.kit.with_unit.is_empty() { let me = self.me(); let n = self.units.iter().any(|u| u.own.as_ref().map_or(false, |o| o.owner == me) && !u.gone) as i32; let ctx = self.ctx.clone(); for b in &ctx.kit.with_unit { self.set_stacks(b, n); } } }
    fn unit_gone(&mut self, ui: usize) {
        let limited = self.units[ui].own.as_ref().unwrap().life >= 0; self.emit("unit_end", ui, -1, false, 0.0, 1.0); if limited { self.emit("unit_gone", ui, -1, false, 0.0, 1.0); } self.park(ui); self.n_units -= 1; self.sync_units();
        if let Some((n, unit, rank)) = self.ctx.kit.fiend { if !self.fiend_done { self.deaths += 1; if self.deaths >= n && self.units[0].hp > 0.0 {          // Soulweave
            self.fiend_done = true; let def = self.m.udefs[&(unit, rank)].clone(); let f = FACES[self.units[0].face]; let (x, y) = (self.units[0].x + f.0, self.units[0].y + f.1); self.spawn_unit(&def, -1, x, y, false, false); } } }
    }
    fn unit_hit(&mut self, gi: usize, o: usize, h: &KHit, w: f64, sure: Option<(i32, f64, f64)>, tech: bool) {
        let t = self.unit_tab(gi, o, sure); let am = self.arena_k(); let (dm, def) = { let u = self.units[gi].own.as_ref().unwrap(); (u.st.dmg, u.def.clone()) };
        let dmg = base_dmg(self.m.fixed_limit, &t, h.fr, h.fx, h.el, 0.0, t.atk, t.den) * (w * (self.units[o].vuln + if h.el == 5 { self.units[o].pvul } else { 0.0 } + dm + self.ramp()).max(0.0) * am);
        self.by = true; self.deal(o, dmg); self.by = false;
        if tech && h.el == 4 { if let Some((ch, r)) = &def.crit { for x in self.foes_near(o, *r) { self.unit_hit(gi, x, ch, w * t.pc, None, false); } } }
    }
    fn follow_up(&mut self, by: usize, struck: &[usize]) {
        if self.n_units == 0 || struck.is_empty() { return; }
        for u in 1..self.units.len() { if u == by || self.units[u].gone { continue; } let f = match &self.units[u].own { Some(o) if o.owner == self.me() && o.fol > 0 && o.def.follow.is_some() => o.def.follow.unwrap(), _ => continue };
            self.units[u].own.as_mut().unwrap().fol -= 1; let o = struck[self.rng.int(struck.len())]; for x in if self.units[o].hp > 0.0 { self.foes_near(o, f.1) } else { vec![o] } { self.unit_hit(u, x, &f.0, 1.0, None, false); } }
    }
    #[allow(clippy::too_many_arguments)]
    fn unit_cast(&mut self, sc: &mut Scratch, gi: usize, k: usize, px: i32, py: i32, cx: i32, cy: i32) {
        let m = self.m; let def = self.units[gi].own.as_ref().unwrap().def.clone(); let q = &def.skills[k]; let sh = &m.shapes[q.shape];
        let c0 = self.units[gi].centre; let d = facing_idx(cx as f64 - c0.0, cy as f64 - c0.1, self.units[gi].face); self.units[gi].face = d;
        let (picks, areas) = self.mon_areas(gi, sh, q.id, px, py, px + cx, py + cy, d);
        let foes: Vec<usize> = (1..self.units.len()).filter(|&o| self.units[o].side != 0 && !self.units[o].gone && !corpse(self.m, &self.units[o])).collect(); let sure = def.sure.filter(|s| s.0 == q.id);
        if sh.leap { self.units[gi].x = px + cx; self.units[gi].y = py + cy; }
        let mut seen: HashMap<usize, f64> = HashMap::new(); let mut struck: Vec<usize> = vec![]; let h = KHit { fr: q.fr, fx: q.fx, el: q.el, by_def: false };
        macro_rules! strike { ($o:expr) => {{ let o: usize = $o; let w = seen.get(&o).map_or(1.0, |v| v * (1.0 - q.falloff)); seen.insert(o, w); self.unit_hit(gi, o, &h, w, sure, true); if q.control != 0.0 && w == 1.0 { self.control(o, q.control, 1.0); } if !struck.contains(&o) { struck.push(o); } }}; }
        if q.mode == Mode::Waves {
            for _ in 0..sh.waves {
                let mut live: Vec<usize> = (0..areas.len()).filter(|&j| foes.iter().any(|&o| !self.units[o].gone && self.units[o].body.iter().any(|c| self.units[o].x + c.0 == picks[j].0 && self.units[o].y + c.1 == picks[j].1))).collect();
                if live.is_empty() { live = (0..areas.len()).collect(); }
                let a = live[self.rng.int(live.len())]; for &o in &foes { if !self.units[o].gone && self.in_area(sc, o, &areas[a]) { strike!(o); } }
            }
        } else if q.mode == Mode::Single { let t = foes.iter().copied().find(|&o| self.in_area(sc, o, &areas[0])); if let Some(o) = t { for _ in 0..q.hits_n { if self.units[o].gone { break; } strike!(o); } } }
        else { let n = if !q.slices.is_empty() { q.slices.len() } else if q.mode == Mode::Each { q.hits_n as usize } else { 1 };
            for i in 0..n { let a = if !q.slices.is_empty() { q.slices[i] } else { i.min(areas.len() - 1) }; for &o in &foes { if !self.units[o].gone && self.in_area(sc, o, &areas[a]) { strike!(o); } } } }
        for b in &q.buffs { for &o in &struck { if !self.units[o].gone { if b.taunt { self.taunt_foe(gi, o, b.chance); } else { self.apply_buff_row(o, b); } } } }
        self.follow_up(gi, &struck);
    }
    fn heal_unit(&mut self, gi: usize, h: (f64, f64), o: usize) {
        let st = self.units[gi].own.as_ref().unwrap().st.clone(); let v = heal_amount(self.m, &st.s, h); { let u = &mut self.units[o]; u.hp = u.mx.min(u.hp + v); }
        if o == 0 { self.hp_sync(); let l: Vec<usize> = (0..self.units[0].buffs.len()).filter(|&i| self.units[0].buffs[i].b.debuff).collect(); if !l.is_empty() { let x = l[self.rng.int(l.len())]; self.units[0].buffs.remove(x); self.refresh_side(0); } }
    }
    fn unit_turn(&mut self, sc: &mut Scratch, gi: usize) {
        let m = self.m; let def = self.units[gi].own.as_ref().unwrap().def.clone(); let round = self.units[gi].round;
        { let o = self.units[gi].own.as_mut().unwrap(); o.vig = false; if let Some(f) = &def.follow { if (round - 1) % f.3 == 0 { o.fol = f.2; } } }
        let ready: Vec<usize> = (0..self.units[gi].skills.len()).filter(|&k| { let s = &self.units[gi].skills[k]; round - s.last > s.cd }).collect(); let mut budget = self.units[gi].mv; let mut cast = false;
        for &k in &ready {
            let q = &def.skills[k];
            if let Some(h) = q.heal {
                if !m.surv { continue; }
                let l: Vec<usize> = (0..self.units.len()).filter(|&i| { let u = &self.units[i]; u.side == 0 && !u.gone && u.hp > 0.0 && u.hp < u.mx && self.gap(i, gi) <= q.heal_r }).collect(); if l.is_empty() { continue; }
                if q.heal_all { for &u in &l { self.heal_unit(gi, h, u); } } else { let f = |u: usize| self.units[u].hp / self.units[u].mx; let mut b = l[0]; for &u in &l { if f(u) < f(b) { b = u; } } self.heal_unit(gi, h, b); }
                self.units[gi].skills[k].last = round; cast = true; continue;
            }
            if let (Some((frac, r)), true) = (def.advance, q.mode == Mode::SelfBuff) { if self.gap(0, gi) <= r { let now = self.now; let me = &mut self.units[0]; me.t = now.max(me.t - frac * me.interval); self.units[gi].skills[k].last = round; cast = true; } continue; }
            let s = self.units[gi].skills[k].clone();
            let b = match choose(m, sc, gi, &self.units, &s, budget, if def.far { m.ai_player.1 } else { m.ai_player.0 }, &mut self.rng, None) { Some(b) => b, None => continue };
            self.units[gi].x = b.x; self.units[gi].y = b.y; budget -= b.steps; self.units[gi].skills[k].last = round; cast = true; self.unit_cast(sc, gi, k, b.x, b.y, b.cx, b.cy);
            if let Some((id, p)) = def.again { if id == q.id && self.rng.random() < p { let (x, y) = (self.units[gi].x, self.units[gi].y); self.unit_cast(sc, gi, k, x, y, b.cx, b.cy); } }
        }
        if !cast && !ready.is_empty() && budget > 0 { if let Some(p) = approach(m, sc, gi, &self.units, budget) { self.units[gi].x = p.0; self.units[gi].y = p.1; } }
        self.emit("unit_turn", gi, -1, false, 0.0, 1.0);
        let end = { let o = self.units[gi].own.as_mut().unwrap(); if def.vigil > 0.0 && round % 2 == 1 { o.vig = true; } if let Some(s) = o.sh.as_mut() { s.1 -= 1; if s.1 <= 0 { o.sh = None; } } if o.life > 0 { o.life -= 1; o.life == 0 } else { false } };
        if end { self.unit_gone(gi); }
    }
    fn unit_hurt(&mut self, gi: usize, sk: &MSkill, ui: usize, mult: f64) {          // a monster's Technique hits a summoned unit
        let mult = mult * self.mon_sum(gi, 0.0);
        if self.units[ui].own.as_ref().unwrap().immune { return; }
        let o = self.units[ui].own.clone().unwrap(); let key = format!("ui|{}|{}|{}", o.st.key, self.units[gi].bsig, self.units[gi].kind);
        let t = match self.btabs.get(&key) { Some(t) => t.clone(), None => { let a = if self.units[gi].bsig.is_empty() { self.kst(gi).clone() } else { apply_stats(self.kst(gi), &fold_mods(&self.units[gi].buffs)) }; let t = in_tab(self.m, &a, &o.st.s, self.m.stages[self.stage].level); self.btabs.insert(key, t.clone()); t } };
        let n0 = (t.atk * sk.fr + self.m.stages[self.stage].fixed_mon * sk.fxk) * t.den; let red = o.st.red + (match o.def.shell { Some(s) if self.units[ui].round <= s.0 => s.1, _ => 0.0 }) + (if o.vig { o.def.vigil } else { 0.0 }) + o.sh.map_or(0.0, |s| s.2);
        let mut x = (n0 + (-self.m.fixed_limit * n0).max(t.flat * sk.fr)) * t.mel[sk.el] * mult * self.arena_s() / (1.0 + red).max(0.1);
        if let Some(s) = self.units[ui].own.as_mut().unwrap().sh.as_mut() { let a = s.0.min(x); s.0 -= a; x -= a; }
        self.units[ui].hp -= x; if self.units[ui].hp <= 0.0 { self.unit_gone(ui); }
    }
    fn hide_for(&mut self, gi: usize) {          // whom monster gi may pick as target
        let mut t = self.units[gi].taunt_by; if let Some(x) = t { if self.units[x].gone || !self.units[gi].buffs.iter().any(|s| s.b.taunt) { t = None; self.units[gi].taunt_by = None; } }
        for i in 0..self.units.len() { let u = &mut self.units[i]; if u.side == 0 { u.hid = u.gone || match t { Some(x) => i != x, None => u.own.as_ref().map_or(false, |o| o.stealth) }; } }
    }
    fn make_clone(&mut self, c: (i32, f64, f64, f64)) {
        let mut l = NO; let mut b = 1_000_000_000; for o in 1..self.units.len() { let u = &self.units[o]; if u.side != 0 && u.hp > 0.0 && u.link.is_none() { let v = self.gap(o, 0); if v < b { b = v; l = o; } } } if l == NO { return; }
        for o in 1..self.units.len() { if self.units[o].link.is_some() && !self.units[o].gone { self.park(o); } }
        let mut ks = self.kst(l).clone(); ks.insert("Defence".to_string(), ks["Defence"] * c.1); ks.insert("MaxHp".to_string(), self.units[0].mx * c.2 + c.3); let hp = ks["MaxHp"];
        let f = FACES[self.units[0].face]; let p = match self.free_spot(&[(0, 0)], self.units[0].x + f.0, self.units[0].y + f.1) { Some(p) => p, None => return };
        let mut u = new_unit(1, p.0, p.1, 0, 1.0, vec![(0, 0)], (0.0, 0.0)); u.hp = hp; u.t = 1e18; u.kind = self.units[l].kind; u.kstats = Some(Rc::new(ks)); u.link = Some(l); u.clone_left = c.0; self.units.push(u);
    }
    fn cast_units(&mut self, id: i32) {
        let m = self.m; let sd = &m.skills[&id]; let w = sd.units.clone().unwrap(); let (mx, my) = (self.units[0].x, self.units[0].y); let f = FACES[self.units[0].face]; let (mut x, mut y) = (mx + f.0, my + f.1); if w.at == 1 { x = mx - f.0; y = my - f.1; }
        if w.at == 2 { let mut b = 1_000_000_000; for o in self.foes_near(0, 4) { let v = self.gap(o, 0); if v < b { b = v; x = self.units[o].x; y = self.units[o].y; } } }
        let ctx = self.ctx.clone(); for q in &ctx.kit.sum { if q.cost > 0.0 && m.surv { let me = &mut self.units[0]; me.hp = (me.hp - (me.mx * q.cost).trunc()).max(1.0); } }
        self.unit_rank = sd.rank; let d = m.udefs[&(w.unit, sd.rank)].clone(); for _ in 0..w.n { self.spawn_unit(&d, w.life, x, y, w.stealth, w.wait); }
    }
    fn pot_sync(&mut self) { let ctx = self.ctx.clone(); if let (Some(b), Some(p)) = (&ctx.kit.pot_buff, &self.hl.potion) { let n = p.count; self.set_stacks(b, n); } }
    fn cast_heal(&mut self, sd: &SkillDef, h: (f64, f64)) {          // a healing Technique; what is over full HP goes to the "tech_heal" rows
        if let Some(d) = self.team_reach(sd) { return self.team_heal(sd, d, h); }
        let was = self.units[0].hp; let v = self.heal_me(h, if sd.kit.heal_below > 0.0 && was < sd.kit.heal_below * self.units[0].mx { 1.0 + sd.kit.heal_add } else { 1.0 });
        let over = if self.ctx.kit.heal_shield.is_some() { 0.0 } else { (v - (self.units[0].mx - was)).max(0.0) }; self.emit("tech_heal", NO, sd.el as i32, sd.single, over, 1.0);
    }
    fn add_orb(&mut self, h: KHit) {
        if self.orbs.len() < 10 { self.orbs.push(h); }
        if let Some((p, lim)) = self.ctx.kit.orb_more { if self.orb_more < lim && self.rng.random() < p { self.orb_more += 1; if self.orbs.len() < 10 { self.orbs.push(h); } } }
    }
    fn fire_orbs(&mut self) {
        if self.orbs.is_empty() { return; }
        let l = self.foes_near(0, 4); if l.is_empty() { return; } let t = l[self.rng.int(l.len())];
        let (oa, of, echo) = (self.ctx.kit.orb_add, self.ctx.kit.orb_flat, self.ctx.kit.orb_echo);
        while !self.orbs.is_empty() && self.units[t].hp > 0.0 {
            let h = self.orbs.remove(0); self.kit_hit(t, &h, 1.0, oa, of, -1.0);
            if echo > 0 { let e: Vec<usize> = self.foes_near(t, echo).into_iter().filter(|&o| o != t).collect(); if !e.is_empty() { let o = e[self.rng.int(e.len())]; self.kit_hit(o, &h, 1.0, oa, of, -1.0); } }
        }
    }
    fn flame(&mut self, only: usize) {
        let m = self.m;
        for i in 0..self.units[0].skills.len() { let id = self.units[0].skills[i].def.unwrap(); if let Some((h, b)) = &m.skills[&id].kit.aura { if !self.has_st(0, b.id) { continue; }
            if only != NO { self.kit_hit(only, h, 1.0, 0.0, 0.0, -1.0); continue; }
            for o in self.foes_sq(0, 1) { self.kit_hit(o, h, 1.0, 0.0, 0.0, -1.0); } } }
    }
    fn foe_moved(&mut self, gi: usize, x: i32, y: i32) {
        if self.units[gi].x == x && self.units[gi].y == y { return; }
        let was = self.gap_sq(gi, 0) <= 1; self.was_gap = self.gap(gi, 0); self.units[gi].x = x; self.units[gi].y = y;
        if !was && self.gap_sq(gi, 0) <= 1 { self.flame(gi); }
        if self.units[gi].hp > 0.0 && self.units[gi].side != 0 { self.emit("enter", gi, -1, false, 0.0, 1.0); }
        if self.units[gi].side != 0 { self.lacerate(gi); self.mine_check(); }
    }
    // burning ground (grid -> turns left and chance it is burning); counts run over the diamond in a fixed order
    fn fire_at(&self, x: i32, y: i32) -> f64 { self.fire.get(&(x, y)).map_or(0.0, |c| c.1) }
    fn count_fire(&self, x: i32, y: i32, r: i32) -> f64 { let mut n = 0.0; for dx in -r..=r { for dy in -r..=r { if dx.abs() + dy.abs() <= r { n += self.fire_at(x + dx, y + dy); } } } n }
    fn clear_fire(&mut self, x: i32, y: i32, r: i32) { for dx in -r..=r { for dy in -r..=r { if dx.abs() + dy.abs() <= r { self.fire.remove(&(x + dx, y + dy)); } } } }
    fn ignite(&mut self, cells: &[(i32, i32)], turns: i32, p: f64) {
        let mut seen = std::collections::HashSet::new();
        for &c in cells { if !seen.insert(c) { continue; } let old = self.fire_at(c.0, c.1); self.fire.insert(c, (turns, 1.0 - (1.0 - old) * (1.0 - p))); }
    }
    fn burn_ground(&mut self, cells: &[(i32, i32)], struck: &[usize], h: &KHit, turns: i32, p: f64) {          // the grids catch fire; enemies standing there burn
        let n = turns + self.ctx.kit.burn_more; self.ignite(cells, n, p);
        for &o in struck {
            self.hit(o, h.fr, h.fx, h.el, false, p);
            let old = self.units[o].burn.as_ref().map_or(0.0, |b| if b.turns > 0 { b.pr } else { 0.0 });
            let by = self.me(); self.units[o].burn = Some(Burn { by, turns: n, fr: h.fr, fx: h.fx, pr: 1.0 - (1.0 - old) * (1.0 - p) });
        }
    }
    fn tick_burn(&mut self, gi: usize) {
        let b = match &self.units[gi].burn { Some(b) if b.turns > 0 => (b.fr, b.fx, b.pr), _ => return };
        self.hit(gi, b.0, b.1, EL_FIRE, false, b.2);
        let mut over = false; if let Some(x) = self.units[gi].burn.as_mut() { x.turns -= 1; over = x.turns == 0; }
        if over { self.emit_w("burn_end", gi, EL_FIRE as i32, false, 0.0, 1.0, b.2); }
    }
    fn cheat_death(&mut self) {          // effects that keep the player at 1 HP
        let ctx = self.ctx.clone();
        if let Some((_, b, heal)) = &ctx.kit.rhythm { if let Some(n) = self.units[0].buffs.iter().find(|s| s.b.id == b.id).map(|s| s.stacks) { self.units[0].hp = 1.0; self.set_stacks(b, n - 1); self.heal_me(*heal, 1.0); return; } }
        if let Some((b, cd)) = &ctx.kit.shadow { if !self.shadow_done {          // Shadow Vengeance
            self.shadow_done = true; self.shadow = true; self.units[0].hp = 1.0; self.add_status(0, b); for s in self.units[0].skills.iter_mut() { s.last -= *cd; } return; } }
        if let Some((id, by_hp, fixed, r, turns, _)) = ctx.kit.phoenix { if !self.phoenix_used {          // Phoenix Rise: a shield for every burning grid taken in, then Immolation
            self.phoenix_used = true; self.units[0].hp = 1.0; self.immo = turns;
            let (mx, my) = (self.units[0].x, self.units[0].y); let n = self.count_fire(mx, my, r); self.clear_fire(mx, my, r);
            if n > 0.0 { let amt = self.shield_cut(((by_hp * self.units[0].mx + fixed) * n).trunc()); self.push_shield(id, amt, turns, false); } } }
    }
    // Laceration: Wind damage each time the bearer moves (walking, knockback, pull)
    fn lacerate(&mut self, o: usize) {
        let (add, flat) = (self.ctx.kit.lac_add, self.ctx.kit.lac_flat);
        let l: Vec<(KHit, i32)> = self.units[o].buffs.iter().filter_map(|s| s.b.lac.map(|h| (h, s.stacks))).collect();
        for (h, n) in l { self.kit_hit(o, &h, n as f64, add, flat, -1.0); }
    }
    // Blast Spirit: a mine that goes off when an enemy is within its trigger range; the blast covers 2 grids around it
    fn foes_at(&self, x: i32, y: i32, r: i32) -> Vec<usize> { (1..self.units.len()).filter(|&o| self.units[o].side != 0 && self.units[o].hp > 0.0 && self.units[o].body.iter().any(|b| (self.units[o].x + b.0 - x).abs() + (self.units[o].y + b.1 - y).abs() <= r)).collect() }
    fn mine_check(&mut self) {
        let pyre = self.ctx.kit.pyre; let r = pyre.map_or(2, |p| p.4);
        let mut i = 0;
        while i < self.mines.len() {
            let (x, y, _, h) = self.mines[i];
            if self.foes_at(x, y, r).is_empty() { i += 1; continue; }
            self.mines.remove(i); i = 0;
            let (add, flat) = match pyre { Some((every, add, flat, max, _)) => { let n = max.min(self.units[0].round / every); (add * n as f64, flat * n as f64) } None => (0.0, 0.0) };
            for o in self.foes_at(x, y, 2) { self.kit_hit(o, &h, 1.0, add, flat, -1.0); }
        }
    }
    fn place_mines(&mut self, n: i32, turns: i32, h: KHit) {          // two grids ahead of the player, one to each side
        let l: Vec<usize> = (1..self.units.len()).filter(|&o| self.units[o].side != 0 && self.units[o].hp > 0.0).collect();
        if l.is_empty() { return; }
        let mut t = l[0]; for &o in &l { if self.gap(0, o) < self.gap(0, t) { t = o; } }
        let (mx, my) = (self.units[0].x, self.units[0].y);
        let f = FACES[facing_idx((self.units[t].x - mx) as f64, (self.units[t].y - my) as f64, self.units[0].face)];
        for i in 0..n { let side = if i % 2 != 0 { 1 } else { -1 }; self.mines.push((mx + 2 * f.0 + side * f.1, my + 2 * f.1 + side * f.0, turns, h)); }
        self.mine_check();
    }
    /// A knockback that cannot move its target (mirror of collide in engine_rules.mjs): min(10% of its Max HP, 0.6 x ATK), flat.
    fn collide(&mut self, o: usize) {
        let ki = self.units[o].kind;
        let hp = self.units[o].kstats.as_ref().map_or_else(|| self.m.stages[self.stage].kinds[ki].stats["MaxHp"], |s| s["MaxHp"]);
        let atk = self.tab_for(o).atk;
        self.deal(o, (hp * 0.1).trunc().min((atk * 0.6).trunc()));
    }
    fn shove(&mut self, o: usize, n: i32) {          // knocked back, straight away from the player
        if self.units[o].resil || self.units[o].hp <= 0.0 { return; }
        let m = self.m; let from = (self.units[o].x, self.units[o].y);
        let mut blocked = false;
        for _ in 0..n { let sd = facing_idx((self.units[o].x - self.units[0].x) as f64, (self.units[o].y - self.units[0].y) as f64, self.units[0].face); let (x, y) = (self.units[o].x + FACES[sd].0, self.units[o].y + FACES[sd].1);
            if !self.free_at(m, o, x, y) { blocked = true; break; } self.units[o].x = x; self.units[o].y = y; }
        if (self.units[o].x, self.units[o].y) != from { self.lacerate(o); self.mine_check(); }
        if blocked { self.collide(o); }
    }
    fn push_unit(&mut self, gi: usize, o: usize, n: i32, p: f64) {          // a monster's knockback: n grids straight away from it
        if self.units[o].hp <= 0.0 || self.units[o].own.as_ref().map_or(false, |w| w.immune) { return; }
        if p < 1.0 && self.rng.random() >= p { return; }
        if o == 0 {
            if self.shadow { return; }
            let ctx = self.ctx.clone(); let k = &ctx.kit;
            if k.push_immune > 0.0 && self.rng.random() < k.push_immune { return; }          // Divine Bulwark
            if self.anchor > 0 { if let Some((_, per)) = k.anchor { if self.rng.random() < per * self.anchor as f64 { self.anchor -= 1; return; } } }          // Anchor
        }
        let m = self.m; let from = (self.units[o].x, self.units[o].y);
        for _ in 0..n { let sd = facing_idx((self.units[o].x - self.units[gi].x) as f64, (self.units[o].y - self.units[gi].y) as f64, self.units[gi].face); let (x, y) = (self.units[o].x + FACES[sd].0, self.units[o].y + FACES[sd].1);
            if !self.free_at(m, o, x, y) { break; } self.units[o].x = x; self.units[o].y = y; }
        if o == 0 && (self.units[o].x, self.units[o].y) != from { self.mine_check(); }
    }
    fn me_moved(&mut self) { self.emit("moved", NO, -1, false, 0.0, 1.0); self.flame(NO); self.guest_moved(); }
    fn lost_hp(&mut self, gi: usize, x: f64) {
        let ons = self.ons.clone(); let mx = self.units[0].mx;
        for (i, e) in ons.iter().enumerate() { if e.ev != "lost" { continue; } self.on_st[i].acc += x / mx; while self.on_st[i].acc >= e.unit - 1e-9 { self.on_st[i].acc -= e.unit; for a in &e.acts { self.act(a, gi, 1.0, 0.0, 1); } } }
    }
    fn move_of(&self, ui: usize) -> i32 { let u = &self.units[ui]; if u.buffs.iter().any(|s| s.b.root) { return 0; } (((u.mv as f64 + u.mv_add) * (1.0 + u.mv_pct)).trunc()).max(0.0) as i32 }
    fn debuff_p(&self, di: usize) -> f64 {
        let d = &self.units[di];
        if d.buffs.iter().any(|s| s.b.debuff) { return 1.0; }
        let mut q = 1.0 - d.ctrl_p; if let Some(b) = &d.burn { if b.turns > 0 { q *= 1.0 - b.pr; } }
        for t in &d.dots { if t.turns > 0 { q *= 1.0 - t.pr; } }
        1.0 - q
    }
    // arena mode: the numbers of the Arena's stage rules, counted in fight-wide rounds; the damage scale goes by the target's type (engine_rules.mjs arenaScale)
    fn arena_stacks(&self, max: i32) -> f64 { 0.max(max.min(self.round_now - self.m.arena_rules.from + 1)) as f64 }
    fn arena_k(&self) -> f64 { let a = &self.m.arena_rules; if self.m.arena { (1.0 + a.char_ + a.ramp * self.arena_stacks(a.ramp_max)).max(0.0) } else { 1.0 } }
    fn arena_s(&self) -> f64 { let a = &self.m.arena_rules; if self.m.arena { (1.0 + a.summon + a.ramp_summon * self.arena_stacks(a.ramp_max)).max(0.0) } else { 1.0 } }
    fn arena_cure(&self) -> f64 { let a = &self.m.arena_rules; if self.m.arena { (1.0 + a.cure * self.arena_stacks(a.fade_max)).max(0.0) } else { 1.0 } }
    fn arena_shield(&self) -> f64 { let a = &self.m.arena_rules; if self.m.arena { (1.0 + a.shield * self.arena_stacks(a.fade_max)).max(0.0) } else { 1.0 } }
    fn arena_chance(&self) -> f64 { if self.m.arena { 1.0 + self.m.arena_rules.chance } else { 1.0 } }
    /// Relic boss marks (BattleFormulaHandler.GetMonsterDmgAddSpecialProp): adds MonsterSpecialProp1..4 into DmgAddPercent + MonsterDmgAddScale.
    fn special_mult(&self, di: usize) -> f64 {
        let Some(k) = self.m.stages[self.stage].kinds.get(self.units[di].kind) else { return 1.0 };
        let mut extra = 0.0;
        for (mark, stat) in [
            ("Weak:MonsterSpecialProp1", "MonsterSpecialProp1"),
            ("Weak:MonsterSpecialProp2", "MonsterSpecialProp2"),
            ("Weak:MonsterSpecialProp3", "MonsterSpecialProp3"),
            ("Weak:MonsterSpecialProp4", "MonsterSpecialProp4"),
        ] {
            if k.stats.get(mark).copied().unwrap_or(0.0) > 0.0 {
                extra += self.ctx.a.get(stat).copied().unwrap_or(0.0);
            }
        }
        if extra == 0.0 { return 1.0; }
        let base = (1.0 + self.ctx.a.get("DmgAddPercent").copied().unwrap_or(0.0) + self.ctx.a.get("MonsterDmgAddScale").copied().unwrap_or(0.0)).max(0.1);
        (base + extra) / base
    }
    #[allow(clippy::too_many_arguments)]
    fn kit_hit(&mut self, di: usize, h: &KHit, w: f64, add: f64, xf: f64, basis: f64) {
        if self.units[di].hp <= 0.0 { return; }
        let (mut add, mut xf) = (add, xf); if let Some(x) = &self.units[di].hex { add += x.0.add; xf += x.0.flat; }
        let t = self.tab_for(di); let b = if basis >= 0.0 { basis } else if h.by_def { t.def } else { t.atk };
        let dmg = base_dmg(self.m.fixed_limit, &t, h.fr, h.fx, h.el, xf, b, t.den) * (w * (self.units[0].dmg_mult + add + self.units[di].vuln - 1.0 + if h.el == 5 { self.units[di].pvul } else { 0.0 }).max(0.0) * self.suppression * self.fantasia_mult * self.special_mult(di) * self.arena_k());
        self.deal(di, dmg);
    }
    fn foes_near(&self, c: usize, r: i32) -> Vec<usize> { (1..self.units.len()).filter(|&o| self.units[o].side != 0 && self.units[o].hp > 0.0 && (o == c || self.gap(o, c) <= r)).collect() }
    #[allow(clippy::too_many_arguments)]
    fn tech_hit(&mut self, o: usize, h: &KHit, w: f64) {          // a triggered hit that counts as the caster's Technique (Light Sword Array)
        if self.units[o].hp <= 0.0 { return; }
        let (c, hb, su, dd, ba, si, cd, cf) = (self.cast_add, self.hp_bonus, self.suck, self.def_diff, self.basis, self.single, self.cast_dmg, self.cast_flat);
        self.cast_add = 0.0; self.hp_bonus = None; self.suck = 0.0; self.def_diff = None; self.basis = -1.0; self.single = false; self.cast_flat = 0.0;
        self.hit(o, h.fr, h.fx, h.el, true, w);
        self.cast_add = c; self.hp_bonus = hb; self.suck = su; self.def_diff = dd; self.basis = ba; self.single = si; self.cast_dmg = cd; self.cast_flat = cf;
    }
    fn counter_hit(&mut self, gi: usize, h: &KHit, w: f64, r: i32, around_me: bool, stun: f64, tech: bool) {
        let (ba, bf) = (self.ctx.kit.boost_add, self.ctx.kit.boost_flat);
        let tg = if r > 0 { self.foes_near(if around_me { 0 } else { gi }, r) } else { vec![gi] };
        for o in tg { if tech { self.tech_hit(o, h, w); } else { self.kit_hit(o, h, w, ba, bf, -1.0); } if stun > 0.0 { self.control(o, stun, w); } }
    }
    fn set_stacks(&mut self, b: &Rc<BuffDef>, n: i32) {
        let u = &mut self.units[0]; let i = u.buffs.iter().position(|s| s.b.id == b.id); let k = b.max.min(n); let old = i.map_or(0, |i| u.buffs[i].stacks);
        if k == old { return; }
        match i { Some(i) => if k <= 0 { u.buffs.remove(i); } else { u.buffs[i].stacks = k; }, None => u.buffs.push(Status { b: b.clone(), left: b.rounds, stacks: k }) }
        self.refresh_side(0);
    }
    fn hp_sync(&mut self) {
        if self.units[0].hp <= 0.0 { return; }
        let ctx = self.ctx.clone(); let k = &ctx.kit; let mx = self.units[0].mx;
        for (unit, b) in &k.hp_lost { let n = ((1.0 - self.units[0].hp / mx) / unit + 1e-9).floor().max(0.0) as i32; self.set_stacks(b, n); }
        for i in 0..k.low_hp.len() { let l = &k.low_hp[i]; let lo = self.units[0].hp < l.below * mx; if lo && !self.low[i] { for s in &l.shields { self.add_shield(s); } for b in &l.buffs { self.add_status(0, b); } } self.low[i] = lo || (l.once && self.low[i]); }
    }
    fn shield_sync(&mut self) {
        let has = !self.units[0].shields.is_empty();
        if !self.burst_on.is_empty() { let ctx = self.ctx.clone(); for (i, l) in ctx.kit.low_hp.iter().enumerate() { if let Some((id, r, h, stun)) = &l.burst {
            let on = self.units[0].shields.iter().any(|s| s.id == *id); let was = self.burst_on[i]; self.burst_on[i] = on;
            if was && !on { for o in self.foes_near(0, *r) { self.kit_hit(o, h, 1.0, 0.0, 0.0, -1.0); self.control(o, *stun, 1.0); } }
        } } }
        if has == self.had_shield { return; }
        self.had_shield = has; let ctx = self.ctx.clone();
        for b in &ctx.kit.shield_buffs { self.set_stacks(b, has as i32); }
        if !has { for (r, h, buffs, sq, knock) in &ctx.kit.shield_break { let tg = if *sq { self.foes_sq(0, *r) } else { self.foes_near(0, *r) }; for o in tg { self.kit_hit(o, h, 1.0, 0.0, 0.0, -1.0); for b in buffs { self.apply_buff_row(o, b); } if *knock > 0 { self.shove(o, *knock); } } } }
    }
    fn push_shield(&mut self, id: i32, amount: f64, rounds: i32, back: bool) {
        self.units[0].shields.retain(|s| s.id != id);
        if amount > 0.0 { self.units[0].shields.push(ShieldState { id, amount, left: rounds, back }); }
        self.shield_sync();
    }
    fn spend_charge(&mut self, n: i32) {
        self.charge -= n; self.spent += n; let ctx = self.ctx.clone();
        if self.m.surv { for i in 0..self.heal_charge.len() { let (h, need) = self.heal_charge[i]; if n >= need { self.heal_me(h, 1.0); } } }
        for (every, b) in &ctx.kit.charge_buffs { for _ in (self.spent - n) / every..self.spent / every { self.add_status(0, b); } }
    }
    fn gain_charge(&mut self, n: i32) { let cap = self.ctx.kit.charge_cap; self.charge = (if cap > 0 { cap } else { 20 }).min(self.charge + n); }
    fn kit_start(&mut self) {
        let ctx = self.ctx.clone(); let k = &ctx.kit;
        if self.m.surv {
            if k.hp_cost > 0.0 { self.units[0].hp -= (self.units[0].hp * k.hp_cost).trunc(); }
            for (id, hp, sh, fixed, back) in &k.start_shield { match sh { Some(s) => self.add_shield(s), None if *fixed != 0.0 => { let a = self.shield_cut((hp * self.units[0].mx + fixed).trunc()); self.push_shield(*id, a, -1, false); } None => { let a = (self.units[0].hp * hp).trunc(); self.units[0].hp -= a; self.push_shield(*id, a, -1, false); if *back { self.conv = Some(*id); } } } }
            self.hp_sync();
        }
        for (max, b) in &k.per_heal { let n = (*max).min(self.units[0].skills.iter().filter(|s| self.m.skills[&s.def.unwrap()].heal.is_some()).count() as i32); for _ in 0..n { self.add_status(0, b); } }
        self.pot_sync();
        if k.precharge > 0 { for i in 0..self.units[0].skills.len() { let id = self.units[0].skills[i].def.unwrap(); if !self.m.skills[&id].zero_cd { self.units[0].skills[i].last -= k.precharge; } } }          // Rapid Cast: initial cooldowns shortened
        for i in 0..self.units[0].skills.len() { let id = self.units[0].skills[i].def.unwrap(); if self.m.skills[&id].precast { self.self_cast(id); } }
    }
    fn self_cast(&mut self, id: i32) {
        let sd = &self.m.skills[&id]; self.burst = sd.burst_mult;
        for b in &sd.buffs {
            if b.self_ {
                match self.team_reach(sd) {
                    Some(d) => self.team_buff(d, b),
                    None => { self.apply_buff_row(0, b); }
                }
            }
        }
        if self.m.surv { for sh in &sd.shields { match self.team_reach(sd) { Some(d) => self.team_shield(d, sh), None => self.add_shield(sh) } } }
        if let Some(c) = &sd.counter { let mut c = c.clone(); c.tech = sd.kit.counter_tech; self.counter_state = Some(c); }
        if sd.kit.next_cast.is_some() { self.next_cast = sd.kit.next_cast; }
        for _ in 0..sd.kit.orbs { self.add_orb(sd.kit.orb_h.unwrap()); }
        if let Some((n, turns, h)) = sd.kit.mines { self.place_mines(n, turns, h); }
        if let Some((p, frac)) = sd.kit.self_adv { if self.rng.random() < p { let now = self.now; let u = &mut self.units[0]; u.t = now.max(u.t - frac * u.interval); } }
        if sd.kit.ward.is_some() { self.ward = sd.kit.ward; }
        if let Some((below, h)) = sd.kit.low_heal { if self.m.surv && self.units[0].hp > 0.0 && self.units[0].hp < below * self.units[0].mx { self.heal_me(h, 1.0); } }
        if let Some(c) = sd.kit.clone { self.make_clone(c); }
        if let Some((h, b)) = &sd.kit.aura { self.add_status(0, b); for o in self.foes_sq(0, 1) { self.kit_hit(o, h, 1.0, 0.0, 0.0, -1.0); } }
    }
    fn kit_turn_start(&mut self, round: i32) {
        if self.m.ally { self.ally_turn(); }
        let ctx = self.ctx.clone(); self.orb_more = 0;
        for i in 0..self.on_st.len() { self.on_st[i].used = 0; if self.ons[i].reset { self.on_st[i].acc = 0.0; } }
        if let Some((every, b)) = &ctx.kit.crown { self.crown -= 1; if self.crown <= 0 { self.add_status(0, b); self.crown = *every; } }
        if let Some((turn, _, unit, rank)) = ctx.kit.guard { if round == turn && self.m.surv { let d = self.m.udefs[&(unit, rank)].clone(); self.guard = self.unit_stats(&d, false).s["MaxHp"];          // Guardian Totem stands in front of the caster; enemies cannot damage it
            let f = FACES[self.units[0].face]; let (x, y) = (self.units[0].x + f.0, self.units[0].y + f.1); let at = self.units.len(); self.spawn_unit(&d, -1, x, y, true, true);
            if self.units.len() > at { self.totem = Some(at); self.units[at].own.as_mut().unwrap().immune = true; } } }
        if self.n_units > 0 { for i in 1..self.units.len() { if self.units[i].gone { continue; } let a = match &self.units[i].own { Some(o) if o.owner == self.me() => o.def.aura.clone(), _ => None }; if let Some((b, r)) = a { if self.gap(i, 0) <= r { self.add_status(0, &b); } } } }
        self.surged = 0;
        if self.frosted { self.frosted = false; if let Some((b, heal)) = &ctx.kit.frost { if self.m.surv && self.units[0].hp > 0.0 { self.heal_me(*heal, 1.0); } self.units[0].buffs.retain(|s| s.b.id != b.id); self.refresh_side(0); } }
        for i in 0..self.marks.len() {          // Fluidshift: the stored damage comes back on the nearest enemy, a third each turn
            let l: Vec<usize> = (1..self.units.len()).filter(|&o| self.units[o].side != 0 && self.units[o].hp > 0.0).collect(); if l.is_empty() { break; }
            let mut t = l[0]; for &o in &l { if self.gap(0, o) < self.gap(0, t) { t = o; } }
            let amt = self.marks[i].0; self.deal(t, amt); self.marks[i].1 -= 1;
        }
        self.marks.retain(|m| m.1 > 0);
        if let Some((_, _, n)) = ctx.kit.store { if self.stored > 0.0 { self.marks.push(((self.stored / n as f64).trunc(), n)); self.stored = 0.0; } }
        if let Some((above, b, _)) = &ctx.kit.rhythm { if self.units[0].hp > above * self.units[0].mx { self.add_status(0, b); } }
        self.emit("tstart", NO, -1, false, 0.0, 1.0); self.flame(NO);
        if self.units[0].buffs.iter().any(|s| s.b.start) { self.units[0].buffs.retain(|s| !s.b.start); self.refresh_side(0); }
        for (r, bs) in &ctx.kit.own_start { for o in self.foes_near(0, *r) { for b in bs { self.apply_buff_row(o, b); } } }
        for t in &ctx.kit.turn {
            if round < t.first || (t.count >= 0 && round >= t.first + t.count) { continue; }
            let n = match t.per_el { Some(e) => self.units[0].skills.iter().filter(|s| { let d = &self.m.skills[&s.def.unwrap()]; d.el == e && d.fr > 0.0 }).count(), None => 1 };
            for _ in 0..n { self.add_status(0, &t.b); }
        }
    }
    fn kit_turn_end(&mut self) {
        self.fire_orbs(); self.emit("tend", NO, -1, false, 0.0, 1.0);
        self.fire.retain(|_, c| { c.0 -= 1; c.0 > 0 });
        self.mines.retain_mut(|m| { m.2 -= 1; m.2 > 0 });
        for o in 1..self.units.len() { if self.units[o].link.is_some() && !self.units[o].gone { self.units[o].clone_left -= 1; if self.units[o].clone_left <= 0 { self.park(o); } } }
        for o in 1..self.units.len() { self.units[o].zeal = None; self.units[o].hurt_me = 0.0; }
        let ctx = self.ctx.clone();
        for (r, h, need, b) in &ctx.kit.own_end { for o in self.foes_near(0, *r) { self.kit_hit(o, h, 1.0, 0.0, 0.0, -1.0); if self.units[o].hp > 0.0 && self.units[o].buffs.iter().any(|s| s.b.id == *need) { self.apply_buff_row(o, b); } } }
    }
    fn end_foe(&mut self, gi: usize) {
        self.end_turn(gi); if self.units[gi].blind_hit { self.units[gi].blind_hit = false; self.units[gi].buffs.retain(|s| s.b.blind == 0.0); self.refresh_side(gi); }
        if self.units[gi].hp <= 0.0 || (self.m.surv && self.units[0].hp <= 0.0) { return; }
        self.foe_auras(gi);
    }
    fn foe_auras(&mut self, gi: usize) {
        let ctx = self.ctx.clone();
        for a in &ctx.kit.aura { if self.gap(gi, 0) <= a.r {
            if let Some(h) = &a.h { self.kit_hit(gi, h, 1.0, 0.0, 0.0, -1.0); }
            let n = if a.hi > a.lo { a.lo + self.rng.int((a.hi - a.lo + 1) as usize) as i32 } else { a.lo };
            for _ in 0..n { for b in &a.buffs { self.apply_buff_row(gi, b); } }
        } }
    }

    /// player buffs x unit debuffs -> damage tables (cached per fight; same numbers as tabOf in engine_rules.mjs)
    fn tab_buffed(&mut self, di: usize) -> KindTab {
        let (mb, db) = (self.units[0].bsig.clone(), self.units[di].bsig.clone());
        let key = format!("{}|{}|{}|{}|{}", mb, db, self.stage, self.units[di].kind, self.units[di].kstats.is_some());
        if let Some(t) = self.btabs.get(&key) { return t.clone(); }
        let m = self.m;
        let a2 = if mb.is_empty() { self.ctx.a.clone() } else { apply_stats(&self.ctx.a, &fold_mods(&self.units[0].buffs)) };
        let kind = &m.stages[self.stage].kinds[self.units[di].kind];
        let d2 = if db.is_empty() { self.kst(di).clone() } else { apply_stats(self.kst(di), &fold_mods(&self.units[di].buffs)) };
        let t = kind_tab(m, &a2, &d2, &kind.elm, m.stages[self.stage].level);
        self.btabs.insert(key, t.clone()); t
    }
    fn refresh_side(&mut self, ui: usize) {
        let add = fold_mods(&self.units[ui].buffs);
        let sig = add.iter().map(|(k, v)| format!("{}={}", k, v)).collect::<Vec<_>>().join(",");
        let u = &mut self.units[ui];
        u.bsig = sig;
        u.dmg_mult = 1.0 + add.get("StatusDmgAddPer").copied().unwrap_or(0.0);
        u.pvul = add.get("StatusDmgVulnerablePerPhysical").copied().unwrap_or(0.0);
        let gz = |k: &str| add.get(k).copied().unwrap_or(0.0); u.mv_add = gz("MoveDist"); u.mv_pct = gz("MoveDistPercent"); u.fin = gz("FinalDamageReducePercent");
        u.red = add.get("StatusDmgReducePer").copied().unwrap_or(0.0); u.lifesteal = add.get("SuckHpByDamage").copied().unwrap_or(0.0).max(0.0); u.vuln = 1.0 + add.get("StatusDmgVulnerablePer").copied().unwrap_or(0.0);
        if ui == 0 && self.m.surv { u.suck_mul = 1.0 + if u.bsig.is_empty() { cure_bonus(self.m, &self.ctx.a) } else { cure_bonus(self.m, &apply_stats(&self.ctx.a, &add)) }; }
        if ui == 0 { let mx = if u.bsig.is_empty() { self.ctx.a["MaxHp"] } else { apply_stats(&self.ctx.a, &add)["MaxHp"] }; if mx != u.mx { if self.m.surv && u.hp > 0.0 { u.hp = mx.min(u.hp + (mx - u.mx).max(0.0)); } u.mx = mx; } }
        if ui == 0 { u.interval = if u.bsig.is_empty() { self.ctx.interval } else { turn_time(apply_stats(&self.ctx.a, &add)["Speed"], self.m.fc.prank, &self.m.speed_scale) }; }
        else { let k = &self.m.stages[self.stage].kinds[u.kind]; u.interval = if u.bsig.is_empty() { k.interval } else { turn_time(apply_stats(&k.stats, &add)["Speed"], k.stats.get("RankScale").copied().unwrap_or(self.m.fc.prank), &self.m.speed_scale) }; }
    }
    fn add_status(&mut self, ui: usize, b: &Rc<BuffDef>) {
        if ui == 1 && self.duel.is_some() { self.duel_status(b); return; }          // the other character: the status goes on the real one
        let u = &mut self.units[ui];
        if let Some(c) = u.buffs.iter_mut().find(|s| s.b.id == b.id) { c.left = b.rounds; c.stacks = (c.stacks + b.add).min(b.max); }
        else { u.buffs.push(Status { b: b.clone(), left: b.rounds, stacks: b.add.min(b.max) }); }
        self.refresh_side(ui);
    }
    fn end_turn(&mut self, ui: usize) {
        if let Some(h) = self.units[ui].hex.as_mut() { h.1 -= 1; if h.1 <= 0 { let (d, _, acc) = self.units[ui].hex.take().unwrap(); if acc > 0.0 { self.deal_t(ui, acc * d.frac, true); } } }
        if !self.units[ui].shields.is_empty() {
            let mx = self.units[ui].mx; let mut back = vec![];
            for s in self.units[ui].shields.iter_mut() { if s.left > 0 { s.left -= 1; if s.left == 0 && s.back { back.push(s.amount); } } }
            for a in back { if self.units[ui].hp > 0.0 { self.units[ui].hp = mx.min(self.units[ui].hp + a); } }
            self.units[ui].shields.retain(|s| s.left != 0); if ui == 0 { self.shield_sync(); }
        }
        if (ui == 1 && self.duel.is_some()) || self.units[ui].buffs.is_empty() { return; }          // a duel stand-in: statuses count down on the real character only
        for s in self.units[ui].buffs.iter_mut() { if s.left > 0 { s.left -= 1; } }
        let n = self.units[ui].buffs.len(); self.units[ui].buffs.retain(|s| s.left != 0);
        if self.units[ui].buffs.len() != n { self.refresh_side(ui); }
    }
    fn apply_buff_row(&mut self, ui: usize, b: &Rc<BuffDef>) -> bool {
        let c = b.chance + if b.root && self.units[ui].buffs.iter().any(|s| s.b.wet) { 0.3 } else { 0.0 };          // Wet: more likely to be Frozen or Rimebound
        let p = (if b.self_ { c } else if b.er { self.tab_for(ui).ec(c) } else { c }) * (if ui != 0 { self.arena_chance() } else { 1.0 });
        if p >= 1.0 || self.rng.random() < p { self.add_status(ui, b); return true; } false
    }
    fn tab_for(&mut self, di: usize) -> KindTab {
        if !self.units[0].bsig.is_empty() || !self.units[di].bsig.is_empty() || self.units[di].kstats.is_some() { self.tab_buffed(di) } else { self.ctx.tabs[self.stage][self.units[di].kind].clone() }
    }

    /// resilience bar (mirror of breakHit): each strike of a break skill removes max(1, v); at 0 the monster takes min(hp_pct x MaxHp, atk_pct x player ATK), the bar refills after `reset` own turns
    fn break_hit(&mut self, sc: &mut Scratch, di: usize, v: f64) {
        let ki = self.units[di].kind;
        let ri = match self.m.stages[self.stage].kinds[ki].rinfo { Some(r) => r, None => return };
        if !self.units[di].resil || self.units[di].link.is_some() { return; }
        self.units[di].bar -= (v * (1.0 + self.ctx.a.get("BreakResiliencePercent").copied().unwrap_or(0.0))).max(1.0).trunc();
        if self.units[di].bar <= 0.0 {
            { let d = &mut self.units[di]; d.bar = 0.0; d.resil = false; d.r_left = ri.0; }
            let dmg = (ri.1 * self.m.stages[self.stage].kinds[ki].stats["MaxHp"]).min(ri.2 * self.ctx.a["Attack"]).max(0.0);
            self.deal(di, dmg);
            if self.m.surv {          // ATK -10% for 1 of its turns, and it casts its own skill on the player (timing: assumed immediate)
                let ad = self.m.atk_down.clone(); self.add_status(di, &ad);
                if let Some(sk) = self.m.mskills.get(&ri.3) { if self.units[di].hp > 0.0 { self.mon_self_cast(sc, di, sk); } }
            }
        }
    }

    // ---- survival: a monster skill hits the player (expected values). Mirror of monHit / monAreas / monCast / monsterSelfCast in engine_rules.mjs.
    fn in_tab_of(&mut self, gi: usize) -> KindTab {
        let (mb, db) = (self.units[0].bsig.clone(), self.units[gi].bsig.clone());
        let key = format!("in|{}|{}|{}|{}", mb, db, self.stage, self.units[gi].kind);
        if let Some(t) = self.btabs.get(&key) { return t.clone(); }
        let m = self.m;
        let d = if mb.is_empty() { self.ctx.a.clone() } else { apply_stats(&self.ctx.a, &fold_mods(&self.units[0].buffs)) };
        let kind = &m.stages[self.stage].kinds[self.units[gi].kind];
        let a = if db.is_empty() { kind.stats.clone() } else { apply_stats(&kind.stats, &fold_mods(&self.units[gi].buffs)) };
        let t = in_tab(m, &a, &d, m.stages[self.stage].level);
        self.btabs.insert(key, t.clone()); t
    }
    // pretend teammate (Model.ally, off by default): see engine_rules.mjs allyHit
    fn stage_start(&mut self, order: &[i32], charms: &[i32]) {
        let r = match &self.m.stages[self.stage].rules { Some(r) => r.clone(), None => return };
        // the player's class is the furthest one along the class tree among what is equipped (a Sorcerer also carries Mage skills)
        let mut best: Option<&(i32, String)> = None;
        for id in order.iter().chain(charms) { if let Some(c) = r.class_of.get(id) { if best.map_or(true, |b| c.0 > b.0) { best = Some(c); } } }
        let mine = best.and_then(|c| r.ally.iter().find(|a| a.0 == c.1)).or_else(|| r.ally.iter().find(|a| a.0 == "*")).map(|a| a.1.clone());
        if let Some(b) = mine { self.add_status(0, &b); }
    }
    fn effect_start(&mut self, ids: &[i32], stype: &str) {
        let m = self.m; let was = self.units[0].interval;
        for id in ids { if let Some(e) = m.effects.get(id) { if e.works(stype) { for b in &e.buffs { self.add_status(0, b); } } } }
        if self.units[0].t == was { self.units[0].t = self.units[0].interval; }          // a Speed effect counts from your first turn
    }
    // the ramp counts the fight-wide round (average turns of the living units, rounded up, never falling: facts RT003-RT006), not your own turns
    fn stage_turn(&mut self) {
        let (mut sum, mut live) = (0i64, 0i64);
        for (i, u) in self.units.iter().enumerate() { if u.own.is_none() && !u.minion && (i == 0 || u.hp > 0.0) { sum += u.round as i64; live += 1; } }
        self.round_now = self.round_now.max(((sum + 1 + live - 1) / live.max(1)) as i32);          // the fight-wide round: never falls
        let (b, from) = match &self.m.stages[self.stage].rules { Some(r) => match &r.ramp { Some(b) => (b.clone(), r.from), None => return }, None => return };
        let n = b.max.min(self.round_now - from + 1);
        if n <= self.ramp_n { return; }
        self.ramp_n = n;
        while self.units[0].buffs.iter().find(|s| s.b.id == b.id).map_or(0, |s| s.stacks) < n { self.add_status(0, &b); }
    }
    fn ramp(&self) -> f64 { self.m.stages[self.stage].rules.as_ref().map_or(0.0, |r| self.ramp_n as f64 * r.ramp_add) }
    /// the stage's FinalShieldScale, for shields that are not built by add_shield
    fn shield_cut(&self, amount: f64) -> f64 {
        if self.m.stages[self.stage].rules.is_none() || !(amount > 0.0) { return amount; }
        let mut fin = self.ctx.a.get("FinalShieldScale").copied().unwrap_or(0.0); for s in &self.units[0].buffs { for m in &s.b.mods { if m.0 == "FinalShieldScale" { fin += m.1 * s.stacks as f64; } } }
        if fin != 0.0 { (amount * (1.0 + fin)).trunc().max(0.0) } else { amount }
    }
    fn ally_of(&mut self) -> Ally { if self.ally.is_none() { let mx = self.units[0].mx; self.ally = Some(Ally { mx, hp: mx, ..Default::default() }); } self.ally.unwrap() }
    fn ally_turn(&mut self) { let mut a = self.ally_of(); a.vigil = self.ctx.kit.vigil > 0.0 && a.hp > 0.0; if a.aegis > 0 { a.aegis -= 1; } if a.calm > 0 { a.calm -= 1; } self.ally = Some(a); }
    fn ally_hit(&mut self, dmg: f64) -> f64 {
        let mut a = self.ally_of(); if a.hp <= 0.0 { return 0.0; }
        let (share, aegis, revive) = (self.ctx.kit.vigil, self.ctx.kit.aegis, self.ctx.kit.revive);
        if a.aegis > 0 { return dmg / (1.0 + aegis.unwrap().1); }
        let mut d = if a.calm > 0 { dmg * (1.0 - revive.unwrap().1) } else { dmg }; let mut extra = 0.0;
        if a.vigil { extra = d * share; d -= extra; }
        a.hp -= d;
        if let Some((below, _)) = aegis { if !a.shared && a.hp > 0.0 && a.hp < below * a.mx { a.shared = true; a.aegis = 1; } }
        if a.hp <= 0.0 { if let Some((heal, _, turns)) = revive { if !a.revived { a.revived = true; a.hp = heal * a.mx; a.calm = turns; } } }
        self.ally = Some(a); extra
    }
    /// a monster's damage bonuses and the target's vulnerability are one sum (BattleFormulaHandler: StatusDmgAddPer + StatusDmgVulnerablePer)
    fn mon_sum(&mut self, gi: usize, vul: f64) -> f64 { let stage = self.kst(gi).get("StageAdd").copied().unwrap_or(0.0); (self.units[gi].dmg_mult + vul + self.ramp() + stage).max(0.0) }
    /// one turn of the character (unit 0): every ready Technique in slot order, then what follows the casts. Returns whether one was used
    /// Where a healing or shielding Technique is cast from: a heal by the game's lists for heals (TbGameSettings.Battle.Ai CureSkill), a shield for others by its
    /// own lists (TbSkillInfo); one list for the turn's last cast. A heal only counts squares that reach someone below full health (None: nobody to heal).
    /// Heals fit one recorded dungeon (facts HM001); the shield walk is from the tables alone. Alone: a list with a safety rule backs away.
    fn heal_spot(&mut self, sc: &mut Scratch, sd: &SkillDef, budget: i32, last: bool) -> Option<(i32, i32, i32)> {
        let m = self.m;
        let here = (self.units[0].x, self.units[0].y, 0);
        let heals = sd.heal.is_some();
        let ids = sd.move_prio.unwrap_or(m.ai_cure);
        let rules: &[u8] = m.prio.get(&if last { ids.1 } else { ids.0 }).map_or(&[], |v| &v[..]);
        if rules.is_empty() { return if !heals || self.heal_wanted(sd) { Some(here) } else { None }; }          // older data without the lists: cast from here
        let team = self.team_reach(sd);
        let mates: Vec<(usize, f64)> = match team { Some(_) => (0..self.players()).map(|p| (self.unit_of(p), self.hp_share(p))).filter(|&(i, _)| self.units[i].hp > 0.0).collect(),
            None => vec![(0, self.units[0].hp / self.units[0].mx)] };
        let pn = reachable(m, sc, 0, &self.units, budget);
        let me = &self.units[0];
        let foes: Vec<&Unit> = self.units.iter().filter(|o| o.side != me.side && !o.hid && !corpse(m, o)).collect();
        struct Spot { x: i32, y: i32, steps: i32, count: usize, low: f64, friend: f64, near: f64, sum: f64, mate: f64 }
        let mut c: Vec<Spot> = vec![];
        for i in 0..pn {
            let (x, y) = (sc.rpx[i], sc.rpy[i]);
            let gap = |o: &Unit| { let mut d = 1_000_000; for a in &me.body { for b in &o.body { d = d.min((x + a.0 - o.x - b.0).abs() + (y + a.1 - o.y - b.1).abs()); } } d };
            let (mut n, mut low, mut friend) = (0usize, 2.0f64, 2.0f64);
            for &(u, share) in &mates { if u == 0 || team.map_or(true, |d| gap(&self.units[u]) <= d.r) { n += 1; low = low.min(share); if u != 0 { friend = friend.min(share); } } }
            if heals && low >= 1.0 { continue; }
            let (mut near, mut sum) = (1e9f64, 0.0f64);
            for o in &foes { let g = gap(o) as f64; near = near.min(g); sum += g; }
            let mate = if sc.mates.is_empty() { 0.0 } else { mate_gap(me, x, y, &self.units, &sc.mates) };
            c.push(Spot { x, y, steps: sc.rst[i], count: team.map_or(1, |d| d.hits(n)), low, friend, near, sum, mate });
        }
        fn narrow(c: &mut Vec<Spot>, f: impl Fn(&Spot) -> f64) { let mn = c.iter().map(&f).fold(f64::INFINITY, f64::min); c.retain(|s| f(s) == mn); }
        for &rule in rules {
            match rule {
                R_MORE_HIT => narrow(&mut c, |s| -(s.count as f64)),
                R_LOWHP => narrow(&mut c, |s| s.low),
                R_MOVE => narrow(&mut c, |s| s.steps as f64),
                R_SAFER | R_STAY_AWAY => { narrow(&mut c, |s| -s.near); narrow(&mut c, |s| -s.sum); }
                R_CLOSE_MATE => narrow(&mut c, |s| s.mate),
                R_FRIEND_HP => narrow(&mut c, |s| s.friend),          // read from the name: reach the teammate lowest on health
                _ => {}
            }
        }
        let best = c.iter().map(|s| (s.steps, s.x, s.y)).min().map(|(n, x, y)| (x, y, n));          // ties: fewest steps, then coordinates (same as engine_rules.mjs)
        best.or_else(|| if !heals || self.heal_wanted(sd) { Some(here) } else { None })
    }
    fn my_turn_play(&mut self, sc: &mut Scratch, mut ready: Vec<usize>, mut budget: i32, round: i32, n: i32, missed: &mut i32, pet: bool) -> bool {
        let m = self.m;
        let mut cast_any = false; let mut used_any = false;
        sc.mates.clear(); for p in 0..self.players() { let i = self.unit_of(p); if i != 0 && self.units[i].hp > 0.0 { sc.mates.push(i); } }
        self.kit_turn_start(round);
        if m.surv { for i in 0..self.hl.start.len() { let h = self.hl.start[i]; self.heal_me(h, 1.0); } }
        if self.immo > 0 { self.immo -= 1; if self.immo == 0 { let heal = self.ctx.kit.phoenix.unwrap().5; let u = &mut self.units[0]; u.hp = u.mx.min(u.hp + (heal * u.mx).trunc()); } else { ready.clear(); } self.hp_sync(); }          // Immolation: no move, no cast
        self.again = false; let mut next = 0;
            while next < ready.len() || (self.again && !ready.is_empty()) {
                if self.again { self.again = false; next -= 1; }
                let ri = next; next += 1; let k = ready[ri];
            let s = self.units[0].skills[k].clone();
            let sd0 = &m.skills[&s.def.unwrap()];
            if m.surv { if let Some(h) = sd0.heal {
                if let Some((x, y, steps)) = self.heal_spot(sc, sd0, budget, ri == ready.len() - 1) {
                    if (x, y) != (self.units[0].x, self.units[0].y) { self.units[0].x = x; self.units[0].y = y; budget -= steps; self.me_moved(); }
                    self.emit("cast_pre", NO, sd0.el as i32, sd0.single, 0.0, 1.0); self.cast_heal(sd0, h); self.units[0].skills[k].last = round; used_any = true; self.emit("cast", NO, sd0.el as i32, sd0.single, 0.0, 1.0); }
                continue; } }
            if sd0.mode == Mode::SelfBuff {
                if m.surv && sd0.move_prio.is_some() { if let Some((x, y, steps)) = self.heal_spot(sc, sd0, budget, ri == ready.len() - 1) {          // a shield for others: walk first
                    if (x, y) != (self.units[0].x, self.units[0].y) { self.units[0].x = x; self.units[0].y = y; budget -= steps; self.me_moved(); } } }
                self.emit("cast_pre", NO, sd0.el as i32, sd0.single, 0.0, 1.0); self.self_cast(sd0.id); self.units[0].skills[k].last = round; used_any = true; self.emit("cast", NO, sd0.el as i32, sd0.single, 0.0, 1.0); continue; }
            if sd0.mode == Mode::Summon {
                self.emit("cast_pre", NO, sd0.el as i32, sd0.single, 0.0, 1.0);
                if let Some(w) = &sd0.units { if !w.once || !self.used_once.contains(&sd0.id) { self.used_once.push(sd0.id); self.cast_units(sd0.id); } }
                else if let Some(sm) = sd0.summon { if !sm.once || !self.used_once.contains(&sd0.id) {
                    for _ in 0..sm.count { self.summons.push(GridSummon { turns: sm.life, atk_mult: sm.atk_mult, factor: sm.factor, el: sm.el }); }
                    if sm.once { self.used_once.push(sd0.id); } } }
                else { self.unsupported += 1; }
                self.units[0].skills[k].last = round; used_any = true; self.emit("cast", NO, sd0.el as i32, sd0.single, 0.0, 1.0); continue;
            }
            // the skill's own lists if it has them; a skill set not to keep its distance takes the first list even as the last cast (SkillAiCfg.DontKeepDistance)
            let lists = sd0.own_prio.unwrap_or(self.units[0].prio);
            let prio = if ri == ready.len() - 1 && !sd0.no_keep { lists.1 } else { lists.0 };
            let mut best: Option<Chosen> = None;
            if let Some((need, r)) = sd0.kit.jump { if self.has_st(0, need) {          // Cinder Rend in Stealth: beside the enemy with the lowest DEF
                let mut t: Option<usize> = None; for o in self.foes_near(0, r) { if t.map_or(true, |t| self.kst(o)["Defence"] < self.kst(t)["Defence"]) { t = Some(o); } }
                if let Some(t) = t { let mut spots: Vec<(i32, i32)> = vec![];
                    for bc in self.units[t].body.clone() { for fc in FACES { let p = (self.units[t].x + bc.0 + fc.0, self.units[t].y + bc.1 + fc.1); if self.free_at(m, 0, p.0, p.1) { spots.push(p); } } }
                    if !spots.is_empty() { let p = spots[self.rng.int(spots.len())]; let c0 = self.units[t].body[0];
                        best = Some(Chosen { x: p.0, y: p.1, cx: self.units[t].x + c0.0 - p.0, cy: self.units[t].y + c0.1 - p.1, steps: 0, nties: 0 }); self.units[0].x = p.0; self.units[0].y = p.1; self.me_moved(); } } } }
            if best.is_none() { best = choose(m, sc, 0, &self.units, &s, budget, prio, &mut self.rng, None); }
            let b = match best { None => { *missed += 1; continue; } Some(b) => b };
            self.units[0].x = b.x; self.units[0].y = b.y; budget -= b.steps; if b.steps > 0 { self.me_moved(); }
            self.emit("cast_pre", NO, sd0.el as i32, sd0.single, 0.0, 1.0);
            let struck = self.cast(sc, &s, b.x, b.y, b.cx, b.cy); self.units[0].skills[k].last = round; cast_any = true; used_any = true;
            if m.surv && sd0.el == 3 { for i in 0..self.hl.light.len() { self.hl.light[i].2 += 1; if self.hl.light[i].2 >= self.hl.light[i].1 { self.hl.light[i].2 = 0; let h = self.hl.light[i].0; self.heal_me(h, 1.0); } } }
            for i in 0..self.cel.len() { let (e, need, gain) = self.ctx.kit.charge_el[i]; if sd0.el == e { self.cel[i] += 1; if self.cel[i] >= need { self.cel[i] = 0; self.gain_charge(gain); } } }
            if pet || (self.duel.is_none() && self.m.pet.as_ref().map_or(false, |p| p.level > 0.0)) { self.pet_assist(&struck, round); }
            if sd0.kit.recast_need > 0 && self.charge >= sd0.kit.recast_need { self.spend_charge(sd0.kit.recast_need); self.cast(sc, &s, b.x, b.y, b.cx, b.cy); }
            for _ in 0..sd0.kit.recast_n { if struck.is_empty() || self.units[struck[0]].hp <= 0.0 || self.rng.random() >= sd0.kit.recast_p { break; } self.cast(sc, &s, b.x, b.y, b.cx, b.cy); }
            if let Some((kill, p, times)) = sd0.kit.again {          // cast again with a new target (engine_rules.mjs)
                let mut last = struck.clone();
                for _ in 0..times {
                    if last.is_empty() { break; }
                    let ok = if kill { self.units[last[0]].hp <= 0.0 } else { last.iter().any(|&o| { let t = self.tab_for(o); t.spd > t.foe_spd }) };
                    if !ok || !(p >= 1.0 || self.rng.random() < p) { break; }
                    let at = match choose(m, sc, 0, &self.units, &s, budget, prio, &mut self.rng, None) { Some(a) => a, None => break };
                    self.units[0].x = at.x; self.units[0].y = at.y; budget -= at.steps; if at.steps > 0 { self.me_moved(); }
                    last = self.cast(sc, &s, at.x, at.y, at.cx, at.cy);
                }
            }
            self.follow_up(0, &struck);
            if !struck.is_empty() { self.emit("cast_hit", struck[0], sd0.el as i32, sd0.single, 0.0, 1.0); }
            self.emit("cast", NO, sd0.el as i32, sd0.single, 0.0, 1.0);
        }
        // walk closer only when an attack was ready and nothing was in reach: with only heals, buffs or summons the character stays (recorded turns, facts HM006)
        let attack_ready = ready.iter().any(|&k| { let d = &m.skills[&self.units[0].skills[k].def.unwrap()]; !(m.surv && d.heal.is_some()) && d.mode != Mode::SelfBuff && d.mode != Mode::Summon });
        if attack_ready && !cast_any { if let Some(p) = approach(m, sc, 0, &self.units, budget) { if p.0 != self.units[0].x || p.1 != self.units[0].y { self.units[0].x = p.0; self.units[0].y = p.1; self.me_moved(); } } }
        if m.surv {
            if !used_any { for i in 0..self.hl.idle.len() { let h = self.hl.idle[i]; self.heal_me(h, 1.0); } }
            for i in 0..self.hl.lock.len() { if n >= self.hl.lock[i].2 { let (h, lk) = (self.hl.lock[i].0, self.hl.lock[i].1); self.heal_me(h, 1.0); self.hl.lock[i].2 = n + lk; } }
            if let Some(p) = self.hl.potion.as_mut() { p.t += 1; if p.t % p.every == 0 && p.count < p.cap { p.count += 1; self.pot_sync(); } }
        }
        if !self.summons.is_empty() {
            let (px, py) = (self.units[0].x, self.units[0].y);
            let mut best_di: Option<(usize, i32)> = None;
            for di in 1..self.units.len() {
                if self.units[di].hp <= 0.0 || self.units[di].side == 0 { continue; }
                let dist = (self.units[di].x - px).abs() + (self.units[di].y - py).abs();
                if best_di.map_or(true, |(_, bd)| dist < bd) { best_di = Some((di, dist)); }
            }
            let arena_sum = self.arena_k();
            if let Some((di, _)) = best_di {
                let tab = self.tab_for(di);
                for si in 0..self.summons.len() {
                    if self.units[di].hp <= 0.0 { break; }
                    let sm = self.summons[si].clone();
                    let dmg = (tab.atk / tab.psr * sm.atk_mult * sm.factor * tab.den * tab.mel[sm.el] * arena_sum * (1.0 + self.ramp())).trunc();
                    if dmg > 0.0 { self.deal(di, dmg); }
                    self.summons[si].turns -= 1;
                }
            } else {
                for sm in &mut self.summons { sm.turns -= 1; }
            }
            self.summons.retain(|sm| sm.turns > 0);
        }
        if let Some(c) = self.counter_state.as_mut() { c.turns -= 1; if c.turns <= 0 || c.charges <= 0 { self.counter_state = None; } }
        self.kit_turn_end();
        self.end_turn(0);
        if !used_any { let ctx = self.ctx.clone(); for b in &ctx.kit.idle { self.add_status(0, b); } if let Some((b, _)) = &ctx.kit.frost { self.add_status(0, b); self.frosted = true; } }
        if self.ctx.kit.charge_gain > 0 { self.charge = self.ctx.kit.charge_cap.min(self.charge + self.ctx.kit.charge_gain); }
        used_any
    }
    fn mon_hit(&mut self, gi: usize, sk: &MSkill, mult: f64) {
        if self.shadow { return; }          // Shadow Form: immune
        let v = self.units[0].vuln - 1.0 + if sk.el == 5 { self.units[0].pvul } else { 0.0 };
        let mult = mult * self.mon_sum(gi, v);
        let tab = self.in_tab_of(gi); let fx = self.m.stages[self.stage].fixed_mon * sk.fxk;
        let ctx = self.ctx.clone(); let k = &ctx.kit;
        let n0 = (tab.atk * sk.fr + fx) * tab.den;
        let mut red = self.units[0].red; let mut flat = tab.flat;
        if self.calm.0 > 0 { red += self.calm.1; }          // Revitalization after a teammate revived this player
        if k.taunt_red > 0.0 && self.units[gi].buffs.iter().any(|s| s.b.taunt) { red += k.taunt_red; flat -= k.taunt_flat; }
        if !k.cold.is_empty() { if let Some(c) = self.units[gi].buffs.iter().find(|s| s.b.id == COLD) { let st = c.stacks; for o in &k.cold { red += o.0 * (1.0 + o.2 * st.min(10) as f64); flat -= o.1; } } }
        let reds = self.reds.clone(); for md in reds.iter() { let c = self.cond_k(md, gi, sk.el); if c > 0.0 { red += md.add * c; flat -= md.flat * c; } }
        let (fl, ak, fin, msup) = (self.m.fixed_limit, self.arena_k(), self.units[0].fin, self.mon_suppression);
        for s in &self.units[0].buffs { if s.b.red_boost > 0.0 { let own: f64 = s.b.mods.iter().filter(|m| m.0 == "StatusDmgReducePer").map(|m| m.1).sum(); red += (red - own).max(0.0) * s.b.red_boost; } }      // Protective Rune
        let dg = self.units[0].buffs.iter().fold(1.0, |v, s| if s.b.dodge > 0.0 { v * (1.0 - s.b.dodge) } else { v });
        let mut bl = 1.0; for i in 0..self.units[gi].buffs.len() { let b = self.units[gi].buffs[i].b.blind; if b > 0.0 { bl *= 1.0 - b; self.units[gi].blind_hit = true; } }          // Blind: the next damaging Technique may miss
        let calc = |red: f64, flat: f64| (n0 + (-fl * n0).max(flat * sk.fr)) * tab.mel[sk.el] * mult * ak * msup / (1.0 + red).max(0.1) * (1.0 - fin) * dg * bl;
        let mut dmg = calc(red, flat);
        if let Some((above, add, fl2)) = self.ward { if dmg > above * self.units[0].mx { red += add; flat -= fl2; self.ward = None; dmg = calc(red, flat); } }          // Spirit Mark: used up by the first big hit
        self.take_hit(gi, dmg);
    }
    /// damage that has been worked out reaches the character: guard, shields, HP, then what reacts to being hit
    fn take_hit(&mut self, gi: usize, mut dmg: f64) {
        let ctx = self.ctx.clone(); let k = &ctx.kit; let tab = self.in_tab_of(gi);
        if self.guard > 0.0 { let a = self.guard.min(dmg * k.guard.unwrap().1); self.guard -= a; dmg -= a; if self.guard <= 0.0 { if let Some(t) = self.totem { if !self.units[t].gone { self.unit_gone(t); } } } }
        if self.m.ally { dmg += self.ally_hit(dmg); }
        let mut rest = dmg; let shielded = !self.units[0].shields.is_empty();          // shields absorb first (oldest first), the rest hurts
        let react: Vec<Rc<BuffDef>> = if shielded { self.units[0].skills.iter().filter_map(|s| self.m.skills[&s.def.unwrap()].kit.react.as_ref()).filter(|r| self.units[0].shields.iter().any(|x| x.id == r.0)).map(|r| r.1.clone()).collect() } else { vec![] };
        for s in self.units[0].shields.iter_mut() { let a = s.amount.min(rest); s.amount -= a; rest -= a; }
        if shielded { self.units[0].shields.retain(|s| s.amount > 0.0); self.shield_sync(); }
        self.units[0].hp -= rest; self.taken += rest; self.units[gi].hurt_me += rest; { let water = self.units[0].skills.iter().filter(|s| { let d = &self.m.skills[&s.def.unwrap()]; d.el == EL_WATER && d.fr > 0.0 }).count() as f64;
          if let Some((pct, per, _)) = self.ctx.kit.store { self.stored += (dmg * (pct + per * water)).trunc(); }
          if let Some((per, frac, lim)) = self.ctx.kit.surge { if self.surged < lim && self.rng.random() < per * water { self.surged += 1; let now = self.now; let u = &mut self.units[0]; u.t = now.max(u.t - frac * u.interval); } } }          // Surging Tide
        if self.units[0].hp <= 0.0 { self.cheat_death(); } self.after_hit(); self.hp_sync();
        if self.units[0].hp <= 0.0 { return; }
        if rest > 0.0 { self.lost_hp(gi, rest); }
        // reactions to a Technique hit (order assumed): own statuses, reflected damage, counterattacks
        for (block, b) in &k.hurt { let w = if *block { tab.block } else { 1.0 }; if w > 0.0 && (w >= 1.0 || self.rng.random() < w) { self.apply_buff_row(if b.self_ { 0 } else { gi }, b); } }
        for b in &react { self.apply_buff_row(gi, b); }
        for s in &k.sigil { let e = self.tab_for(gi).ec(s.0); let g = &mut self.units[gi]; g.sigil = 1.0 - (1.0 - g.sigil) * (1.0 - tab.block * e); }
        if shielded { for r in &k.reflect { self.kit_hit(gi, &KHit { fr: r.1, fx: r.2, el: r.0, by_def: false }, 1.0, 0.0, 0.0, dmg); } }
        if !self.ons.is_empty() && rest > 0.0 { self.emit("hurt", gi, -1, false, rest, 1.0); }
        for (i, c) in k.counters.iter().enumerate() {
            if c.near > 0 && self.gap(0, gi) > c.near { continue; }
            if c.every > 0 { self.kcnt[i] += 1; if self.kcnt[i] < c.every { continue; } self.kcnt[i] = 0; }
            let w = c.chance * (if c.block { tab.block } else { 1.0 }); if w > 0.0 { self.counter_hit(gi, &c.h, w, c.r, c.around_me, 0.0, false); if self.units[gi].hp > 0.0 { for b in &c.buffs { self.apply_buff_row(gi, b); } } }
        }
        if let Some(cs) = self.counter_state.clone() { if cs.charges > 0 && cs.turns > 0 {
            if cs.charges < 99 && cs.chance < 1.0 { self.counter_hit(gi, &cs.h, cs.chance * cs.live, cs.r, false, cs.stun, cs.tech); if let Some(c) = self.counter_state.as_mut() { c.live *= 1.0 - cs.chance; } }
            else { self.counter_hit(gi, &cs.h, cs.chance, cs.r, false, cs.stun, cs.tech); if let Some(c) = self.counter_state.as_mut() { c.charges -= 1; } }
        } }
    }
    fn heal_me(&mut self, h: (f64, f64), mult: f64) -> f64 {
        if self.shadow { return 0.0; }
        let a = if self.units[0].bsig.is_empty() { self.ctx.a.clone() } else { apply_stats(&self.ctx.a, &fold_mods(&self.units[0].buffs)) };
        let amt = (heal_amount(self.m, &a, h) * mult * self.arena_cure()).trunc();
        self.take_heal(amt, a["MaxHp"])
    }
    /// a heal that has been worked out reaches the character (some Charms turn it into a shield)
    fn take_heal(&mut self, amt: f64, max_hp: f64) -> f64 {
        if let Some((id, rounds)) = self.ctx.kit.heal_shield { if self.units[0].hp > 0.0 { let old = self.units[0].shields.iter().find(|s| s.id == id).map_or(0.0, |s| s.amount); self.push_shield(id, amt + old, rounds, true); return amt; } }
        self.units[0].hp = (self.units[0].hp + amt).min(max_hp); self.hp_sync(); amt
    }
    fn after_hit(&mut self) {
        if self.units[0].hp <= 0.0 { for i in 0..self.hl.lethal.len() { if !self.hl.lethal[i].1 { self.hl.lethal[i].1 = true; self.units[0].hp = 1.0; let ctx = self.ctx.clone(); for b in &ctx.kit.lethal { self.add_status(0, b); } let (h, _, purge) = self.hl.lethal[i]; self.heal_me(h, 1.0); if purge { self.units[0].buffs.retain(|s| !s.b.dispel); self.refresh_side(0); } break; } } }
        let mx = self.units[0].mx;
        let pt = self.hl.potion.as_ref().map(|p| (p.count, p.below, p.h, p.mult));
        if let Some((cnt, below, h, mult)) = pt { if self.units[0].hp > 0.0 && cnt > 0 && self.units[0].hp < below * mx { self.hl.potion.as_mut().unwrap().count -= 1; self.heal_me(h, mult); self.pot_sync(); } }
        if self.players() > 1 { self.ally_potion(); }
    }
    fn add_shield(&mut self, sh: &ShieldDef) {
        let num = self.shield_amount(sh);
        self.push_shield(sh.id, num, sh.rounds, false);
    }
    fn shield_amount(&mut self, sh: &ShieldDef) -> f64 {
        let a = if self.units[0].bsig.is_empty() { self.ctx.a.clone() } else { apply_stats(&self.ctx.a, &fold_mods(&self.units[0].buffs)) };
        let mut num = (a["Defence"] * sh.by_def).trunc() + sh.fixed.trunc() + (sh.by_hp * a["MaxHp"]).trunc();
        num = (num * (1.0 + g(&a, "StatusShieldAddPercent")) + g(&a, "StatusFixedShieldAdd")).max(0.0);
        if num > 0.0 { num = num.trunc(); }
        let fin = g(&a, "FinalShieldScale"); if fin != 0.0 && num != 0.0 { num = (num * (1.0 + fin)).trunc().max(0.0); }
        if self.m.arena && num > 0.0 { num = (num * self.arena_shield()).trunc(); }
        num
    }
    #[allow(clippy::too_many_arguments)]
    fn mon_areas(&self, gi: usize, sh: &Shape, sid: i32, px: i32, py: i32, tx: i32, ty: i32, d: usize) -> (Vec<(i32, i32)>, Vec<Vec<(i32, i32)>>) {
        let gc = self.units[gi].centre;
        if sh.waves > 0 {
            let picks: Vec<(i32, i32)> = sh.pick.iter().map(|c| { let r = rotate(c.0, c.1, d, 0.0, 0.0); (tx + r.0, ty + r.1) }).collect();
            let areas = picks.iter().map(|p| sh.areas[0].iter().map(|c| (p.0 + c.0, p.1 + c.1)).collect()).collect();
            return (picks, areas);
        }
        (vec![], sh.areas.iter().map(|a| a.iter().map(|c| {
            if sh.anchor == 0 && sid != 14074 { let r = rotate(c.0, c.1, d, 0.0, 0.0); (tx + r.0, ty + r.1) }
            else { let r = rotate(c.0, c.1, d, gc.0, gc.1); (px + r.0, py + r.1) } }).collect()).collect())
    }
    #[allow(clippy::too_many_arguments)]
    fn mon_cast(&mut self, sc: &mut Scratch, gi: usize, sk: &MSkill, px: i32, py: i32, cx: i32, cy: i32) {
        let sh = match sk.shape { Some(i) => &self.m.shapes[i], None => return };
        let gc = self.units[gi].centre;
        let d = facing_idx(cx as f64 - gc.0, cy as f64 - gc.1, self.units[gi].face); self.units[gi].face = d;
        if sk.mode == Mode::SelfBuff { if sk.stance.is_some() { self.units[gi].stance = sk.stance.clone(); } for b in &sk.buffs { if b.self_ { self.apply_buff_row(gi, b); } } return; }
        if sk.fr == 0.0 && sk.fxk == 0.0 { return; }
        let (picks, areas) = self.mon_areas(gi, sh, sk.id, px, py, px + cx, py + cy, d);
        let mut cnt: i32 = 0;
        let mine: Vec<usize> = if self.n_units > 0 { (1..self.units.len()).filter(|&u| self.units[u].own.is_some() && !self.units[u].gone).collect() } else { vec![] }; let mut tg: Vec<usize> = vec![]; #[allow(unused_assignments)] let mut on_me = true; let mut fw: HashMap<usize, f64> = HashMap::new();
        macro_rules! strike { () => {{
            let mult = if sk.falloff == 0.0 { 1.0 } else if (cnt as usize) < sk.fall_pow.len() { sk.fall_pow[cnt as usize] } else { (1.0 - sk.falloff).powi(cnt) };
            if on_me { self.mon_hit(gi, sk, mult); cnt += 1; }
            for &u in &tg { if !self.units[u].gone && self.units[gi].hp > 0.0 { let w = fw.get(&u).map_or(1.0, |v| v * (1.0 - sk.falloff)); fw.insert(u, w); self.unit_hurt(gi, sk, u, w); } }
        }}; }
        macro_rules! covers { ($a:expr) => {{ let a = $a; on_me = self.in_area(sc, 0, a); if !mine.is_empty() { tg = mine.iter().copied().filter(|&u| !self.units[u].gone && self.in_area(sc, u, a)).collect(); } on_me || !tg.is_empty() }}; }
        if sk.mode == Mode::Waves {
            for _ in 0..sh.waves {
                let mut live: Vec<usize> = (0..areas.len()).filter(|&j| std::iter::once(&0usize).chain(mine.iter()).any(|&u| self.units[u].body.iter().any(|c| self.units[u].x + c.0 == picks[j].0 && self.units[u].y + c.1 == picks[j].1))).collect();
                if live.is_empty() { live = (0..areas.len()).collect(); }
                let a = live[self.rng.int(live.len())];
                if covers!(&areas[a]) { strike!(); }
            }
        } else if sk.mode == Mode::Single {
            if covers!(&areas[0]) { for _ in 0..sk.hits_n { strike!(); } }
        } else {
            let n = if !sk.slices.is_empty() { sk.slices.len() } else if sk.mode == Mode::Each { sk.hits_n as usize } else { 1 };
            for i in 0..n { if covers!(&areas[if !sk.slices.is_empty() { sk.slices[i] } else { i.min(areas.len() - 1) }]) { strike!(); } }
        }
        if cnt > 0 { for b in &sk.buffs { if !b.self_ && (b.chance >= 1.0 || self.rng.random() < b.chance) { self.add_status(0, b); } } }
        if sk.knock > 0 { if cnt > 0 { self.push_unit(gi, 0, sk.knock, sk.knock_p); } for &u in &mine { if !self.units[u].gone && fw.contains_key(&u) { self.push_unit(gi, u, sk.knock, sk.knock_p); } } }
    }
    fn mon_self_cast(&mut self, sc: &mut Scratch, gi: usize, sk: &MSkill) {
        let sh = match sk.shape { Some(i) => &self.m.shapes[i], None => return };
        if sk.mode == Mode::SelfBuff { return; }
        let gc = self.units[gi].centre;
        for c in &sh.range {
            let d = facing_idx(c.0 as f64 - gc.0, c.1 as f64 - gc.1, self.units[gi].face);
            let (gx, gy) = (self.units[gi].x, self.units[gi].y);
            let (_, areas) = self.mon_areas(gi, sh, sk.id, gx, gy, gx + c.0, gy + c.1, d);
            if self.in_area(sc, 0, &areas[0]) { self.mon_cast(sc, gi, sk, gx, gy, c.0, c.1); return; }
        }
    }
    fn control(&mut self, di: usize, base: f64, w: f64) {
        if self.units[di].resil { return; }
        let p = self.tab_for(di).ec(base) * self.arena_chance() * w;
        let d = &mut self.units[di]; d.ctrl_p = 1.0 - (1.0 - d.ctrl_p) * (1.0 - p);
    }

    fn free_at(&self, m: &Model, oi: usize, x: i32, y: i32) -> bool {
        let o = &self.units[oi];
        for c in &o.body { if m.ground[idx(x + c.0, y + c.1)] == 0 { return false; } }
        for (ui, u) in self.units.iter().enumerate() { if ui != oi && !corpse(m, u) { for c in &u.body { for d in &o.body { if u.x + c.0 == x + d.0 && u.y + c.1 == y + d.1 { return false; } } } } }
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
    fn pet_assist(&mut self, struck: &[usize], round: i32) {
        let pet = match &self.m.pet { Some(p) => p.clone(), None => return };
        if struck.is_empty() { return; }
        let key = (round - 1).div_euclid(pet.window);
        if *self.pet_uses.get(&key).unwrap_or(&0) >= pet.times { return; }
        *self.pet_uses.entry(key).or_insert(0) += 1;
        let o = struck[self.rng.int(struck.len())];
        if pet.level <= 0.0 { self.hit(o, pet.fr, pet.fx, pet.el, false, 1.0); return; }          // the what-if pet (Kels)
        let fc = &self.m.fc; let mon = self.m.stages[self.stage].level;
        let lk = |l: f64| { let d = (l - mon).trunc(); let k = 1.0 + fc.lo.iter().find(|(kk, _)| *kk == d.abs()).map_or(fc.max_lo, |(_, v)| *v); if d > 0.0 { k } else { 1.0 / k } };
        let lv = lk(pet.level) / lk(fc.plevel);          // its own level difference, not the player's
        let mut targets = vec![o];
        if pet.radius > 0 {
            let (a, side) = (&self.units[o], self.units[o].side);
            for (i, u) in self.units.iter().enumerate() {
                if i != o && u.side == side && u.hp > 0.0 && !u.gone && u.body.iter().any(|c| a.body.iter().any(|e| (u.x + c.0 - a.x - e.0).abs() + (u.y + c.1 - a.y - e.1).abs() <= pet.radius)) { targets.push(i); }
            }
        }
        for t in targets { let big = if self.units[t].body.len() > 1 { 1.0 + pet.large } else { 1.0 }; self.hit(t, pet.fr, pet.fx, pet.el, false, lv * big); }
    }
    fn cast(&mut self, sc: &mut Scratch, s: &USkill, px: i32, py: i32, cx: i32, cy: i32) -> Vec<usize> {
        let m = self.m;
        let sd = &m.skills[&s.def.unwrap()]; let sh = &m.shapes[s.shape];
        let (tx, ty) = (px + cx, py + cy);
        let me_centre = self.units[0].centre; let me_face = self.units[0].face;
        let d = facing_idx(cx as f64 - me_centre.0, cy as f64 - me_centre.1, me_face);
        self.units[0].face = d;
        let foes: Vec<usize> = (1..self.units.len()).filter(|&o| self.units[o].side != 0 && !self.units[o].gone && !corpse(self.m, &self.units[o])).collect();
        let mut picks: Vec<(i32, i32)> = vec![];
        let mut areas: Vec<Vec<(i32, i32)>> = if sh.waves > 0 {
            picks = sh.pick.iter().map(|c| { let r = rotate(c.0, c.1, d, 0.0, 0.0); (tx + r.0, ty + r.1) }).collect();
            picks.iter().map(|p| sh.areas[0].iter().map(|c| (p.0 + c.0, p.1 + c.1)).collect()).collect()
        } else {
            sh.areas.iter().map(|a| a.iter().map(|c| {
                if sh.anchor == 0 && s.id != 14074 { let r = rotate(c.0, c.1, d, 0.0, 0.0); (tx + r.0, ty + r.1) }
                else { let r = rotate(c.0, c.1, d, me_centre.0, me_centre.1); (px + r.0, py + r.1) } }).collect()).collect()
        };
        { let d = &self.m.skills[&s.def.unwrap()]; self.cast_el = Some(d.el); self.cast_pvp = d.pvp; }
        let boost = 1.0 + self.burst; self.burst = 0.0;
        let mut el = sd.el; self.cast_flat = 0.0; let mut next_add = 0.0;
        if sd.fr > 0.0 { if let Some((a, f, e)) = self.next_cast.take() { next_add = a; self.cast_flat = f; el = e; } }          // Frostcast
        let fall = sd.falloff;
        let mut seen: HashMap<usize, i32> = HashMap::new(); let mut struck: Vec<usize> = vec![];
        let ctx = self.ctx.clone(); let kt = &sd.kit;
        self.hp_bonus = sd.hp_bonus; let mut part = 1.0;
        self.cast_add = self.fnext + next_add; self.fnext = 0.0; self.basis = -1.0; self.def_diff = kt.def_diff; self.diff_spd = kt.diff_spd; self.cast_dmg = 0.0; self.single = sd.single; self.suck = if kt.suck > 0.0 && (kt.suck_need == 0 || self.has_st(0, kt.suck_need)) { kt.suck } else { 0.0 };
        if sh.leap { self.units[0].x = tx; self.units[0].y = ty; }          // lands first, then strikes
        if m.displacement && sd.dash > 0 {          // straight-line dash/charge: move up to sd.dash empty grids along facing (stops before enemies >4 grids)
            let fv = FACES[self.units[0].face];
            for _ in 0..sd.dash {
                let (nx, ny) = (self.units[0].x + fv.0, self.units[0].y + fv.1);
                if self.free_at(m, 0, nx, ny) { self.units[0].x = nx; self.units[0].y = ny; } else { break; }
            }
        }
        if m.displacement && sd.tp_adj {          // teleport to an empty square adjacent to the chosen target
            if let Some(&o) = foes.first() {
                let (ox, oy) = (self.units[o].x, self.units[o].y);
                for d in FACES {
                    if self.free_at(m, 0, ox + d.0, oy + d.1) { self.units[0].x = ox + d.0; self.units[0].y = oy + d.1; break; }
                }
            }
        }
        if kt.state_need != 0 && self.has_st(0, kt.state_need) { self.cast_add += kt.state_add; }
        if let Some((per, max)) = kt.ramp { let c = self.casts.entry(sd.id).or_insert(0); self.cast_add += per * max.min(*c) as f64; *c += 1; }
        if kt.charge_need > 0 && self.charge >= kt.charge_need { self.spend_charge(kt.charge_need); self.cast_add += kt.charge_add; }
        let used = if kt.charge_all > 0.0 { self.charge } else { 0 }; let cm = 1.0 + kt.charge_all * used as f64;
        if kt.spend_shield { let mut b = 0.0; for x in &self.units[0].shields { b += x.amount; } self.basis = b; self.units[0].shields.clear(); }
        if let Some((r, add, max)) = kt.fire_absorb {          // Flare Eruption: takes in the burning grids around the target first
            self.cast_add += add * max.min(self.count_fire(tx, ty, r)); self.clear_fire(tx, ty, r);
            for &o in &foes { if self.units[o].body.iter().any(|b| (self.units[o].x + b.0 - tx).abs() + (self.units[o].y + b.1 - ty).abs() <= r) { self.units[o].burn = None; } } }
        macro_rules! strike { ($o:expr) => {{
            let o: usize = $o;
            let n = *seen.get(&o).unwrap_or(&0); seen.insert(o, n + 1);
            if let Some(hx) = kt.hex { self.units[o].hex = Some((hx, hx.rounds, 0.0)); struck.push(o); } else {
            let ex = match kt.execute { Some((below, add)) if self.units[o].hp < below * self.kst(o)["MaxHp"] => 1.0 + add, _ => 1.0 };
            if let Some((per, _)) = kt.etch { self.strike_vul = per * self.units[o].etch; }
            let add0 = self.cast_add; if let Some((r, add)) = kt.fire_bonus { let (x, y) = (self.units[o].x, self.units[o].y); self.cast_add += add * self.count_fire(x, y, r); }
            self.hit(o, sd.fr, sd.fx, el, true, boost * { let m = (n - sd.fall_skip).max(0); if (m as usize) < sd.fall_pow.len() { sd.fall_pow[m as usize] } else { (1.0 - fall).powi(m) } } * cm * ex * part);
            self.cast_add = add0;
            if let Some((_, max)) = kt.etch { self.strike_vul = 0.0; let e = &mut self.units[o]; e.etch = max.min(e.etch + 1.0); }
            if kt.charge_hit > 0 { self.gain_charge(kt.charge_hit); }
            if let Some((need, b)) = &kt.cold_buff { if self.units[o].buffs.iter().any(|s| s.b.id == *need) { self.add_status(0, b); } }
            if sd.break_v > 0.0 { self.break_hit(sc, o, sd.break_v); }
            if sd.control > 0.0 && (n == 0 || sd.control_each) { let wb = if sd.el == EL_WATER && self.units[o].buffs.iter().any(|s| s.b.wet) { 0.3 } else { 0.0 }; self.control(o, sd.control + wb, 1.0); if !self.ons.is_empty() { let w0 = self.tab_for(o).ec(sd.control); self.emit_w("ailed", o, sd.el as i32, false, 0.0, 1.0, w0); } }
            struck.push(o);
            for &ti in &ctx.knock { let tr = &ctx.hit_trig[ti]; for (_, op) in &tr.ops { if let TOp::Knockback { chance_factor, skip_resil } = op {
                if !(*skip_resil && self.units[o].resil) && self.rng.random() < tr.chance * *chance_factor {
                    let v = (self.units[o].x - self.units[0].x, self.units[o].y - self.units[0].y);
                    let sdir = facing_idx(v.0 as f64, v.1 as f64, self.units[0].face);
                    let (nx, ny) = (self.units[o].x + FACES[sdir].0, self.units[o].y + FACES[sdir].1);
                    if self.free_at(m, o, nx, ny) { self.units[o].x = nx; self.units[o].y = ny; self.lacerate(o); self.mine_check(); }
                    else if self.units[o].hp > 0.0 { self.collide(o); }
                }
            } } }
            }
        }}; }
        if !kt.gather.is_empty() {          // Hunter's Judgment: the chosen square is pulled in front of the caster, then every part strikes there
            let front: Vec<(i32, i32)> = kt.gather.iter().map(|c| { let r = rotate(c.0, c.1, d, me_centre.0, me_centre.1); (self.units[0].x + r.0, self.units[0].y + r.1) }).collect();
            let (mx, my) = (self.units[0].x, self.units[0].y);
            let mut l: Vec<usize> = vec![]; for &o in &foes { if self.units[o].hp > 0.0 && self.in_area(sc, o, &areas[0]) { l.push(o); } }
            l.sort_by_key(|&o| (self.units[o].x - mx).abs() + (self.units[o].y - my).abs());
            let mut near = front.clone(); near.sort_by_key(|p| (p.0 - mx).abs() + (p.1 - my).abs());
            for o in l { if self.units[o].resil || self.in_area(sc, o, &front) { continue; }
                for p in &near { if self.free_at(m, o, p.0, p.1) { self.units[o].x = p.0; self.units[o].y = p.1; self.lacerate(o); self.mine_check(); break; } } }
            for a in areas.iter_mut() { *a = front.clone(); }
        }
        if sd.mode == Mode::Waves {
            for _ in 0..sh.waves {
                let mut live: Vec<usize> = (0..areas.len()).filter(|&j| foes.iter().any(|&o| self.units[o].body.iter().any(|c| self.units[o].x + c.0 == picks[j].0 && self.units[o].y + c.1 == picks[j].1))).collect();
                if live.is_empty() { live = (0..areas.len()).collect(); }
                let a = live[self.rng.int(live.len())];
                for &o in &foes { if self.in_area(sc, o, &areas[a]) { strike!(o); } }
            }
        } else if sd.mode == Mode::Balls {          // Lightning Grid: each ball lands on a different grid of the area and hits one random enemy within its reach
            let mut pool: Vec<(i32, i32)> = areas[0].clone();
            for _ in 0..sd.hits_n { if pool.is_empty() { break; }
                let c = pool.remove(self.rng.int(pool.len()));
                let l: Vec<usize> = foes.iter().copied().filter(|&o| self.units[o].hp > 0.0 && self.units[o].body.iter().any(|b| (self.units[o].x + b.0 - c.0).abs() + (self.units[o].y + b.1 - c.1).abs() <= sd.ball_r)).collect();
                if !l.is_empty() { let t = l[self.rng.int(l.len())]; strike!(t); } }
        } else if sd.mode == Mode::Hop {
            for _ in 0..sd.hits_n {
                let l = self.foes_near(0, kt.hop); if l.is_empty() { break; }
                let o = l[self.rng.int(l.len())]; let mut spots: Vec<(i32, i32)> = vec![];
                for b in self.units[o].body.clone() { for fc in FACES { let p = (self.units[o].x + b.0 + fc.0, self.units[o].y + b.1 + fc.1); if self.free_at(m, 0, p.0, p.1) && !spots.contains(&p) { spots.push(p); } } }
                if spots.is_empty() { if self.gap(0, o) > 1 { continue; } } else { let p = spots[self.rng.int(spots.len())]; self.units[0].x = p.0; self.units[0].y = p.1; }
                strike!(o);
            }
        } else if sd.mode == Mode::Single {
            let mut h: Vec<usize> = foes.iter().copied().filter(|&o| self.in_area(sc, o, &areas[0])).collect();
            if sh.leap { h.sort_by_key(|&o| std::cmp::Reverse(self.units[o].body.len())); }          // Darkness Descends: large targets first
            let times = if sd.hits_rand > 0 { 1 + self.rng.int(sd.hits_rand as usize) as i32 } else { sd.hits_n };          // "hits 1 to 3 times at random"
            for i in 0..times { if !h.is_empty() { part = sd.hit_f.get(i as usize).copied().unwrap_or(1.0); strike!(h[0]); } }
        } else {
            let n = if !sd.slices.is_empty() { sd.slices.len() } else if sd.mode == Mode::Each { sd.hits_n as usize } else { 1 };          // slices: different parts of one attack, every part strikes
            for i in 0..n {
                let area = &areas[if !sd.slices.is_empty() { sd.slices[i] } else { i.min(areas.len() - 1) }];
                let hl: Vec<usize> = foes.iter().copied().filter(|&o| self.in_area(sc, o, area)).collect();
                part = sd.hit_f.get(i).copied().unwrap_or(1.0);
                for o in hl { strike!(o); }
            }
            for op in &sd.post {
                match op {
                    Post::Chain { jumps, range, revisit } => if !struck.is_empty() {
                        let mut last = struck[0]; let mut used = vec![last];
                        for _ in 0..*jumps {
                            let nl: Vec<usize> = foes.iter().copied().filter(|&o| (if *revisit { o != last } else { !used.contains(&o) }) && self.gap(o, last) <= *range).collect();
                            if nl.is_empty() { break; }
                            last = nl[self.rng.int(nl.len())]; used.push(last); strike!(last);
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
                            let mut spots = vec![]; for x in -r..=r { for y in -r..=r { if x.abs() + y.abs() <= r { spots.push((tx + x, ty + y)); } } }
                            spots.sort_by_key(|&p| dd(p, tgt));
                            for p in spots {
                                if dd(p, tgt) >= dd((self.units[o].x, self.units[o].y), tgt) { break; }
                                if self.free_at(m, o, p.0, p.1) { self.units[o].x = p.0; self.units[o].y = p.1; self.lacerate(o); self.mine_check(); break; }
                            }
                        }
                    }
                    Post::Buff => {}
                }
            }
        }
        { let flat: Vec<(i32, i32)> = areas.concat(); let mut uniq: Vec<usize> = vec![]; for &o in &struck { if !uniq.contains(&o) { uniq.push(o); } }
            for tr in &ctx.cast_trig {
                if let Some(fe) = tr.filter_el { if sd.el != fe { continue; } }
                if struck.is_empty() { continue; }
                for (_, op) in &tr.ops { if let TOp::Burn { fr, fx, el, turns } = op { let h = KHit { fr: *fr, fx: *fx, el: *el, by_def: false }; self.burn_ground(&flat, &uniq, &h, *turns, tr.chance); } }
            }
            if let Some((p, turns, h)) = &kt.burn { self.burn_ground(&flat, &uniq, h, *turns, *p); }          // the Technique leaves burning ground under what it struck
            if let Some((r, h)) = &kt.fire_extra { for &o in &foes { if self.units[o].hp <= 0.0 { continue; }          // Emberfall Inferno: one extra hit for each burning grid of its area next to the enemy
                let mut w = 0.0; let mut seen_c: Vec<(i32, i32)> = vec![];
                for c in &flat { if seen_c.contains(c) { continue; } seen_c.push(*c); if self.units[o].body.iter().any(|b| (self.units[o].x + b.0 - c.0).abs() + (self.units[o].y + b.1 - c.1).abs() <= *r) { w += self.fire_at(c.0, c.1); } }
                if w > 0.0 { self.kit_hit(o, h, w, 0.0, 0.0, -1.0); } } }
        }
        for (h, at_me, r, sq) in &kt.also {
            let tg: Vec<usize> = foes.iter().copied().filter(|&o| { if *at_me { return (if *sq { self.gap_sq(o, 0) } else { self.gap(o, 0) }) <= *r; }
                self.units[o].body.iter().any(|b| { let (x, y) = ((self.units[o].x + b.0 - tx).abs(), (self.units[o].y + b.1 - ty).abs()); (if *sq { x.max(y) } else { x + y }) <= *r }) }).collect();
            for o in tg { self.hit(o, h.fr, h.fx, h.el, true, boost); struck.push(o); }
        }
        if let Some((h, max)) = &kt.per_debuff { let mut uniq: Vec<usize> = vec![]; for &o in &struck { if !uniq.contains(&o) { uniq.push(o); } } for o in uniq { let n = self.debuff_n(o); for i in 0..*max { let w = (n - i as f64).min(1.0); if w > 0.0 { self.hit(o, h.fr, h.fx, h.el, true, boost * w); } } } }
        if kt.ero_tick > 0 { let mut uniq: Vec<usize> = vec![]; for &o in &struck { if !uniq.contains(&o) { uniq.push(o); } }          // Erosion already on the target goes off again
            for o in uniq { for _ in 0..kt.ero_tick { let dots = self.units[o].dots.clone(); for dt in &dots { if dt.ero && dt.turns > 0 && self.units[o].hp > 0.0 { self.tick_dot(o, dt); } } } } }
        if kt.ero_burst { let mut uniq: Vec<usize> = vec![]; for &o in &struck { if !uniq.contains(&o) { uniq.push(o); } }
            for o in uniq { let dots = self.units[o].dots.clone(); for dt in &dots { if !dt.ero { continue; } let mut left = dt.turns; while left > 0 && self.units[o].hp > 0.0 { let mut now = dt.clone(); now.turns = left; self.tick_dot(o, &now); left -= 1; } if let Some(x) = self.units[o].dots.iter_mut().find(|x| x.uid == dt.uid) { x.turns = left; } } } }
        if used > 0 { self.spend_charge(used); }
        if sd.fr2 > 0.0 { let mut uniq: Vec<usize> = vec![]; for &o in &struck { if !uniq.contains(&o) { uniq.push(o); } } for o in uniq { self.hit(o, sd.fr2, sd.fx2, sd.el, true, boost); } }
        if ctx.kit.lac_cast.contains(&sd.id) { let mut uniq: Vec<usize> = vec![]; for &o in &struck { if !uniq.contains(&o) { uniq.push(o); } } for o in uniq { self.lacerate(o); } }          // Rupture Storm: a launch sets Laceration off once
        if self.units[0].buffs.iter().any(|x| x.b.next) { self.units[0].buffs.retain(|x| !x.b.next); self.refresh_side(0); }          // used up by this Technique
        self.cast_add = 0.0; self.hp_bonus = None; self.basis = -1.0; self.def_diff = None; self.suck = 0.0;
        if kt.next_vul > 0.0 { for &o in &struck { self.units[o].next_vul = kt.next_vul; } }
        if kt.spend_shield { self.shield_sync(); }
        if let Some((id, frac, cap, rounds)) = kt.dmg_shield { if m.surv { let a = self.shield_cut((cap * self.units[0].mx).min(self.cast_dmg * frac).trunc()); self.push_shield(id, a, rounds, false); } }
        if !sd.buffs.is_empty() || !sd.dots.is_empty() {          // statuses a damaging skill leaves on the enemies it struck
            let mut uniq: Vec<usize> = vec![]; for &o in &struck { if !uniq.contains(&o) { uniq.push(o); } }
            for b in &sd.buffs {
                if b.self_ {
                    match self.team_reach(sd) {
                        Some(d) => self.team_buff(d, b),
                        None => { self.apply_buff_row(0, b); }
                    }
                } else { for &o in &uniq { if self.apply_buff_row(o, b) { if b.taunt && self.n_units > 0 { self.units[o].taunt_by = Some(0); } if b.debuff { self.emit(if b.ail { "ailed" } else { "debuffed" }, o, sd.el as i32, false, 0.0, 1.0); } } } }
            }
            let me = self.me(); for dt in &sd.dots { for &o in &uniq {
                let pr = (if dt.er { self.tab_for(o).ec(dt.chance) } else { dt.chance }) * self.arena_chance();
                self.dot_uid += 1; let uid = self.dot_uid; let u = &mut self.units[o];
                if let Some(old) = u.dots.iter_mut().find(|x| x.id == dt.id) { let p0 = if old.turns > 0 { old.pr } else { 0.0 }; let p1 = 1.0 - (1.0 - p0) * (1.0 - pr);          // Erosion: durations add up (engine_rules.mjs)
                    let turns = if dt.el == 4 && p1 > 0.0 { ((p0 * old.turns.max(0) as f64 + pr * dt.turns as f64) / p1).round().min(100.0) as i32 } else { dt.turns };
                    old.pr = p1; old.turns = turns; old.fr = dt.fr; old.fx = dt.fx; old.el = dt.el; old.by = me; }
                else { u.dots.push(Dot { by: me, id: dt.id, turns: dt.turns, fr: dt.fr, fx: dt.fx, el: dt.el, pr, uid, ero: dt.el == 4, late: 0.0, ev: String::new() }); }
                if !self.ons.is_empty() { self.emit_w("debuffed", o, dt.el as i32, false, 0.0, 1.0, pr); if dt.el == 4 { self.emit_w("eroded", o, dt.el as i32, false, 0.0, 1.0, pr); } }
            } }
        }
        for (p, acts) in &kt.leave { let mut uniq: Vec<usize> = vec![]; for &o in &struck { if !uniq.contains(&o) { uniq.push(o); } } for o in uniq { if self.rng.random() < self.tab_for(o).ec(*p) { for a in acts { self.add_dot(o, a, true); } } } }
        if m.displacement && sd.step_back > 0 {          // Phantom Assault: move back up to sd.step_back empty grids opposite facing after striking
            let fv = FACES[self.units[0].face];
            for _ in 0..sd.step_back {
                let (nx, ny) = (self.units[0].x - fv.0, self.units[0].y - fv.1);
                if self.free_at(m, 0, nx, ny) { self.units[0].x = nx; self.units[0].y = ny; } else { break; }
            }
        }
        if m.surv { self.hp_sync(); }
        struck
    }

    /// Spawn the next wave of enemies in a multi-wave stage (carrying player HP, shields, cooldowns, and round forward).
    fn spawn_next_wave(&mut self) -> bool {
        let st = &self.m.stages[self.stage];
        if self.wave_idx >= st.waves.len() { return false; }
        let wave = st.waves[self.wave_idx].clone();
        self.wave_idx += 1;
        let (mt, mi, mround) = (self.units[0].t, self.units[0].interval, self.units[0].round);
        for &(k, x, y, f) in &wave {
            let kind = &st.kinds[k];
            let mut u = new_unit(1, x, y, f, kind.interval, kind.body.clone(), kind.centre);
            u.hp = kind.stats["MaxHp"]; u.resil = kind.resil; u.bar = kind.bar0; u.mv = kind.mv; u.prio = kind.prio; u.kind = k;
            u.t = (mt - mi + kind.interval).max(mt); u.round = mround;
            u.skills = kind.skills.iter().map(|s| USkill { id: s.id, cd: s.cd, last: s.last0, near: s.near, shape: s.shape, geo: s.geo, def: None, ut: 0 }).collect();
            self.units.push(u);
        }
        true
    }
}

/// Stat-bearing 4-piece gear set pre-battle bonuses (mirrors game.rs::apply_suit4_prebattle).
pub fn suit4_stats(suit_id: i64) -> &'static [(&'static str, f64)] {
    match suit_id {
        26 => &[("MoveDist", 2.0)],
        41 => &[("DmgAddPercent", 0.15), ("DmgReducePercent", 0.15)],
        69 => &[("BeCureAddPercent", 0.10), ("BeCureAdd", 1469.0)],
        70 => &[("DmgReducePercent", 0.04)],
        78 => &[("DmgReducePercent", 0.10)],
        _ => &[],
    }
}

// Ranking (engine_rules.mjs TIE, rankScore, beats): score first, then fewer turns to kill
pub const TIE: f64 = 1e-6;
pub fn rank_score(score: f64, kill: f64, turns: f64) -> f64 { if kill > 0.0 { score * (if turns > 0.0 { turns / kill } else { 1.0 }).max(1.0) * (1.0 + TIE * (1.0 - kill.min(1000.0) / 1000.0)) } else { score } }
pub fn beats(a: f64, b: f64, margin: f64) -> bool { a > b * (1.0 + margin) || (a > b && a <= b * (1.0 + 2.0 * TIE)) }

/// One fight: returns (dealt, damage after 4 turns, missed casts)
pub fn run_fight(m: &Model, sc: &mut Scratch, order: &[i32], charms: &[i32], stage: usize, seed: u32, turns: i32) -> (f64, f64, i32) {
    let r = run_fight_ex(m, sc, order, charms, stage, seed, turns); (r.0, r.1, r.2)
}
/// Same, plus the survival numbers (player HP left, player turn of death or 0, damage taken); those are 0 when the rules have no monster_skills
pub fn run_fight_ex(m: &Model, sc: &mut Scratch, order: &[i32], charms: &[i32], stage: usize, seed: u32, turns: i32) -> (f64, f64, i32, f64, i32, f64) { run_fight_pet(m, sc, order, charms, stage, seed, turns, false) }
/// with the pet assist switched on or off (JS: runFight opts.pet)
#[allow(clippy::too_many_arguments)]
pub fn run_fight_pet(m: &Model, sc: &mut Scratch, order: &[i32], charms: &[i32], stage: usize, seed: u32, turns: i32, pet: bool) -> (f64, f64, i32, f64, i32, f64) { run_fight_opts(m, sc, order, charms, stage, seed, turns, pet, 1.0) }
/// + `suppression`: factor on all damage the player deals (JS: runFight opts.suppressionMult)
#[allow(clippy::too_many_arguments)]
pub fn run_fight_opts(m: &Model, sc: &mut Scratch, order: &[i32], charms: &[i32], stage: usize, seed: u32, turns: i32, pet: bool, suppression: f64) -> (f64, f64, i32, f64, i32, f64) { run_fight_with(m, sc, order, charms, stage, seed, turns, pet, suppression, &[], None) }
/// + carry-in effects (ids of rules.effects; JS opts.effects) and the stage type they are judged against (default: the stage's own)
#[allow(clippy::too_many_arguments)]
pub fn run_fight_with(m: &Model, sc: &mut Scratch, order: &[i32], charms: &[i32], stage: usize, seed: u32, turns: i32, pet: bool, suppression: f64, effects: &[i32], stage_type: Option<&str>) -> (f64, f64, i32, f64, i32, f64) {
    run_fight_full(m, sc, order, charms, stage, seed, turns, pet, suppression, 1.0, 1.0, effects, stage_type)
}
/// + bidirectional suppression (`mon_suppression` scales monster damage to player) and Fantasia Ascent rank-offset multiplier (`fantasia_mult`)
#[allow(clippy::too_many_arguments)]
pub fn run_fight_full(m: &Model, sc: &mut Scratch, order: &[i32], charms: &[i32], stage: usize, seed: u32, turns: i32, pet: bool, suppression: f64, mon_suppression: f64, fantasia_mult: f64, effects: &[i32], stage_type: Option<&str>) -> (f64, f64, i32, f64, i32, f64) {
    sc.fights += 1;
    let mut f = Fight::new(m, sc, order, charms, stage, seed);
    f.suppression = suppression;
    f.mon_suppression = mon_suppression;
    f.fantasia_mult = fantasia_mult;
    let (mut n, mut early, mut missed) = (0, 0.0, 0); let mut death_turn = 0;
    f.anchor = f.ctx.kit.anchor.map_or(0, |a| a.0);
    f.stage_start(order, charms);
    f.effect_start(effects, stage_type.unwrap_or(m.stages[stage].stype.as_str()));
    f.kit_start();
    if let Some(hp) = sc.start_hp.take() { f.units[0].hp = hp; }
    // `turns` is the limit, counted the way the stage says (notes/facts.md RT001, RT003-RT006): a stage with a player-turn
    // limit counts your own turns; every other one a round, the average turns of the units still alive (summons left out), rounded up.
    let own_turns = m.stages[f.stage].own_turns;
    loop {
        if own_turns && n >= turns { break; }
        f.turn = n + 1;
        f.guest_flush();
        if m.surv && f.cleared() && !f.spawn_next_wave() { break; }
        let mut gi = 0;
        for i in 1..f.units.len() { if f.units[i].t < f.units[gi].t { gi = i; } }
        if !own_turns {
            let (mut sum, mut live) = (0i64, 0i64);
            for (i, u) in f.units.iter().enumerate() { if u.own.is_none() && !u.minion && (i == 0 || u.hp > 0.0) { sum += u.round as i64; live += 1; } }
            if (sum + 1 + live - 1) / live > turns as i64 { break; }
        }
        f.stage_turn();
        f.now = f.units[gi].t; { let g = &mut f.units[gi]; g.t += g.interval; g.round += 1; }
        if gi != 0 && f.units[gi].r_left > 0 { f.units[gi].r_left -= 1; if f.units[gi].r_left == 0 { let ki = f.units[gi].kind; f.units[gi].resil = true; f.units[gi].bar = f.m.stages[f.stage].kinds[ki].bar0; } }
        let round = f.units[gi].round;
        f.my_turn = gi == 0; if gi != 0 { f.units[gi].stance = None; }
        if f.units[gi].own.is_some() { f.unit_turn(sc, gi); continue; }
        if gi != 0 { if f.n_units + (f.units[gi].taunt_by.is_some() as i32) > 0 { f.hide_for(gi); } else { f.units[0].hid = false; } }
        let mut ready: Vec<usize> = (0..f.units[gi].skills.len()).filter(|&k| { let s = &f.units[gi].skills[k]; round - s.last > s.cd }).collect();
        let mut budget = f.move_of(gi);
        if gi != 0 && m.surv {        // survival: dead monsters do nothing; every ready skill is cast in slot order (recorded fights, facts AI001)
            if f.units[gi].hp <= 0.0 { f.end_turn(gi); continue; }
            f.tick_burn(gi);
            f.tick_dots(gi);
            { let g = &mut f.units[gi]; g.ctrl_acc += g.ctrl_p; g.ctrl_p = 0.0; if g.ctrl_acc >= 1.0 { g.ctrl_acc -= 1.0; f.guest_skip(gi); f.emit("thaw", gi, -1, false, 0.0, 1.0); if f.units[gi].hp > 0.0 { f.end_foe(gi); } continue; } }
            if f.guest_plays(gi) {          // arena behaviour: the arena engine plays the turn
                f.guest_turn(gi, budget);
                f.end_foe(gi);
                if f.units[0].hp <= 0.0 { death_turn = n; break; }
                continue;
            }
            let mut acted = false;
            for (n_k, &k) in ready.iter().enumerate() {
                let s = f.units[gi].skills[k].clone();
                if let Some((sk, st)) = m.mskills.get(&s.id).and_then(|sk| sk.stance.clone().map(|st| (sk, st))) {          // a stance needs no target
                    f.units[gi].skills[k].last = round; f.units[gi].stance = Some(st); f.emit("foe_cast", gi, sk.el as i32, false, 0.0, 1.0); continue;
                }
                let prio = if s.near { m.ai_near } else if n_k == ready.len() - 1 { f.units[gi].prio.1 } else { f.units[gi].prio.0 };
                if let Some(b) = choose(m, sc, gi, &f.units, &s, budget, prio, &mut f.rng, None) {
                    f.units[gi].skills[k].last = round; acted = true; budget -= b.steps; f.foe_moved(gi, b.x, b.y); if f.units[gi].hp <= 0.0 { break; }
                    if let Some(sk) = m.mskills.get(&s.id) { f.mon_cast(sc, gi, sk, b.x, b.y, b.cx, b.cy); if f.units[0].hp > 0.0 && f.units[gi].hp > 0.0 { f.emit("foe_cast", gi, sk.el as i32, false, 0.0, 1.0); } }
                    if f.units[0].hp <= 0.0 || f.units[gi].hp <= 0.0 { break; }
                }
            }
            if !acted { if let Some(p) = approach(m, sc, gi, &f.units, budget) { f.foe_moved(gi, p.0, p.1); } }
            f.end_foe(gi);
            if f.units[0].hp <= 0.0 { death_turn = n; break; }
            continue;
        }
        if gi != 0 {
            f.tick_burn(gi);
            f.tick_dots(gi);
            { let g = &mut f.units[gi]; g.ctrl_acc += g.ctrl_p; g.ctrl_p = 0.0; if g.ctrl_acc >= 1.0 { g.ctrl_acc -= 1.0; f.emit("thaw", gi, -1, false, 0.0, 1.0); if f.units[gi].hp > 0.0 { f.end_foe(gi); } continue; } }
            let mut acted = false;
            for (n_k, &k) in ready.iter().enumerate() {
                let s = f.units[gi].skills[k].clone();
                let prio = if s.near { m.ai_near } else if n_k == ready.len() - 1 { f.units[gi].prio.1 } else { f.units[gi].prio.0 };
                if let Some(b) = choose(m, sc, gi, &f.units, &s, budget, prio, &mut f.rng, None) {
                    f.units[gi].skills[k].last = round; acted = true; budget -= b.steps; f.foe_moved(gi, b.x, b.y); if f.units[gi].hp <= 0.0 { break; }
                    f.emit("foe_cast", gi, -1, false, 0.0, 1.0);
                }
            }
            if !acted { if let Some(p) = approach(m, sc, gi, &f.units, budget) { f.foe_moved(gi, p.0, p.1); } }
            f.end_foe(gi);
            continue;
        }
        f.guest_host_turn();
        if f.units[0].hp <= 0.0 { death_turn = n; break; }
        let used_any = f.my_turn_play(sc, ready, budget, round, n, &mut missed, pet);
        n += 1;
        if n == 4 { early = f.dealt; }
        if f.shadow { if f.units.iter().any(|o| o.side != 0 && o.hp > 0.0) { f.units[0].hp = 0.0; death_turn = n; break; } f.shadow = false; }          // Shadow Form is over: not won, so the caster dies
        if m.surv && f.units[0].hp <= 0.0 { death_turn = n; break; }          // a counterattack stance can kill during your own turn
    }
    if let Some(id) = f.conv { if m.surv && f.units[0].hp > 0.0 && !f.units.iter().any(|o| o.side != 0 && o.hp > 0.0) { let back: f64 = f.units[0].shields.iter().filter(|s| s.id == id).map(|s| s.amount.trunc()).sum(); let u = &mut f.units[0]; u.hp = u.mx.min(u.hp + back); } }          // Soul Protection
    sc.ally_hp = if m.ally { f.ally_of().hp.max(0.0) } else { 0.0 };
    if m.surv && n < 4 && f.cleared() { early = f.dealt; }
    let kill = if !(m.surv && f.cleared()) { 0.0 } else if own_turns { (n as f64).max(0.5) } else {
        let (mut sum, mut live) = (0i64, 0i64);
        for u in f.units.iter() { if u.own.is_none() && !u.minion && u.t < 1e17 { sum += u.round as i64; live += 1; } }
        (sum as f64 / live as f64).max(0.5) };
    let standing = f.units.iter().filter(|u| u.side == 1 && u.own.is_none() && u.hp > 0.0).count();
    let out = if m.surv { (f.dealt, early, missed, f.units[0].hp.max(0.0), death_turn, f.taken) } else { (f.dealt, early, missed, 0.0, 0, 0.0) };
    drop(f);
    sc.standing = standing;          // monsters still up when the fight ended
    sc.kill = kill;
    out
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
    let skill = if gi == 0 { let d = &m.skills[&sid]; USkill { id: sid, cd: 0, last: 0, near: false, shape: d.shape, geo: d.geo, def: Some(sid), ut: 0 } }
        else { let ks = stage.kinds[units[gi].kind].skills.iter().find(|s| s.id == sid).unwrap(); USkill { id: sid, cd: 0, last: 0, near: false, shape: ks.shape, geo: ks.geo, def: None, ut: 0 } };
    let mut ties = vec![]; let mut rng = Rng::new(1);
    let r = choose(m, sc, gi, &units, &skill, c.get("budget").i(), c.get("prio").i(), &mut rng, Some(&mut ties));
    if r.is_some() { Some(ties) } else { None }
}

mod duel;
mod party;
pub use party::{run_party, run_party_from, Seat, Member, TeamResult};
pub use duel::{duel_stage, run_duel, DuelResult, Duelist, DUEL_GAP};

// ---------------------------------------------------------------- WASM C ABI of the rules engine (browser / Node). No crates, memory exchanged through sxr_alloc buffers.
//   sxr_init(sim,len, rules,len)    sxs_sim.json + rules_*.json (UTF-8) -> 0 ok
//   sxr_run_jobs(jobs,n,out)        jobs: n x 11 i32 [order x4, charms x4, stage index, seed, turns | 0x10000 for the pet assist]; out: n x 3 f64 [dealt, dealt after 4 turns, missed casts]
pub mod wasm_rules {
    use super::*;
    struct State { m: Model, sc: Scratch }
    static mut STATE: Option<State> = None;
    static mut KILLS: Vec<f64> = Vec::new();
    /// turns to kill of every job of the last sxr_run_jobs_ex (0 = not cleared)
    #[allow(static_mut_refs)]
    #[no_mangle] pub extern "C" fn sxr_kills() -> *const f64 { unsafe { KILLS.as_ptr() } }
    #[allow(static_mut_refs)]
    fn st() -> &'static mut State { unsafe { STATE.as_mut().unwrap() } }
    #[no_mangle] pub extern "C" fn sxr_alloc(n: usize) -> *mut u8 { let mut v = Vec::<u8>::with_capacity(n.max(8)); let p = v.as_mut_ptr(); std::mem::forget(v); p }
    #[no_mangle] pub extern "C" fn sxr_free(p: *mut u8, n: usize) { unsafe { drop(Vec::from_raw_parts(p, 0, n.max(8))); } }
    #[no_mangle] pub extern "C" fn sxr_init(sim: *const u8, sim_len: usize, rules: *const u8, rules_len: usize) -> i32 {
        let a = unsafe { std::str::from_utf8_unchecked(std::slice::from_raw_parts(sim, sim_len)) };
        let b = unsafe { std::str::from_utf8_unchecked(std::slice::from_raw_parts(rules, rules_len)) };
        unsafe { STATE = Some(State { m: Model::build(a, b), sc: Scratch::new() }); }
        0
    }
    /// like sxr_run_jobs, 6 f64 per job: [dealt, dealt after 4 turns, missed casts, player HP left, turn of death (0 = alive), damage taken] (the last three are 0 without monster_skills in the rules)
    #[no_mangle] pub extern "C" fn sxr_run_jobs_ex(jobs: *const i32, n: usize, out: *mut f64) {
        let s = st(); let j = unsafe { std::slice::from_raw_parts(jobs, n * 11) }; let o = unsafe { std::slice::from_raw_parts_mut(out, n * 6) };
        #[allow(static_mut_refs)]
        let kills = unsafe { KILLS.clear(); &mut KILLS };
        for i in 0..n { let b = &j[i * 11..i * 11 + 11]; let r = run_fight_pet(&s.m, &mut s.sc, &b[0..4], &b[4..8], b[8] as usize, b[9] as u32, b[10] & 0xffff, b[10] & 0x10000 != 0);
            o[i * 6] = r.0; o[i * 6 + 1] = r.1; o[i * 6 + 2] = r.2 as f64; o[i * 6 + 3] = r.3; o[i * 6 + 4] = r.4 as f64; o[i * 6 + 5] = r.5; kills.push(s.sc.kill); }
    }
    #[no_mangle] pub extern "C" fn sxr_run_jobs(jobs: *const i32, n: usize, out: *mut f64) {
        let s = st(); let j = unsafe { std::slice::from_raw_parts(jobs, n * 11) }; let o = unsafe { std::slice::from_raw_parts_mut(out, n * 3) };
        for i in 0..n { let b = &j[i * 11..i * 11 + 11]; let r = run_fight(&s.m, &mut s.sc, &b[0..4], &b[4..8], b[8] as usize, b[9] as u32, b[10]); o[i * 3] = r.0; o[i * 3 + 1] = r.1; o[i * 3 + 2] = r.2 as f64; }
    }
}

#[cfg(test)]
mod step3_tests {
    use super::*;

    fn load_base_model() -> Model {
        let sim = std::fs::read_to_string(concat!(env!("CARGO_MANIFEST_DIR"), "/../data/sxs_sim.json")).expect("sxs_sim.json");
        let rules = std::fs::read_to_string(concat!(env!("CARGO_MANIFEST_DIR"), "/../rules/out_all/rules_surv.json")).expect("rules_surv.json");
        Model::build(&sim, &rules)
    }

    #[test]
    fn wave_spawn_preserves_player_state_and_round() {
        let mut m = load_base_model();
        let st_idx = 0;
        let wave2 = vec![(0usize, 5i32, 3i32, 0usize)];
        m.stages[st_idx].waves = vec![wave2];
        let mut sc = Scratch::new();
        let order = vec![m.ids["Frosty Nova"], m.ids["Ice Spike"], m.ids["Iron Thorn"], m.ids["Fireball"]];
        let charms: Vec<i32> = m.data.get("search").get("equipped").arr().iter().map(|n| m.ids[n.s()]).collect();
        let mut f = Fight::new(&m, &mut sc, &order, &charms, st_idx, 101);
        f.units[0].hp = f.units[0].mx * 0.7;
        f.units[0].round = 3;
        f.units[0].skills[0].last = 2;
        f.push_shield(999, 1234.0, 2, false);
        let hp_before = f.units[0].hp;
        let shields_before = f.units[0].shields.len();
        let last_before = f.units[0].skills[0].last;
        // kill wave 1 enemies
        for u in f.units.iter_mut().skip(1) { u.hp = 0.0; u.gone = true; }
        assert!(f.cleared());
        assert!(f.spawn_next_wave());
        assert!(!f.cleared());
        assert_eq!(f.units[0].hp, hp_before);
        assert_eq!(f.units[0].round, 3);
        assert_eq!(f.units[0].shields.len(), shields_before);
        assert_eq!(f.units[0].skills[0].last, last_before);
        assert!(!f.spawn_next_wave(), "only one queued wave should spawn");
    }

    #[test]
    fn mon_suppression_and_fantasia_mult_scale_damage() {
        let m = load_base_model();
        let order = vec![m.ids["Frosty Nova"], m.ids["Ice Spike"], m.ids["Iron Thorn"], m.ids["Fireball"]];
        let charms: Vec<i32> = m.data.get("search").get("equipped").arr().iter().map(|n| m.ids[n.s()]).collect();
        let mut sc = Scratch::new();
        let base = run_fight_full(&m, &mut sc, &order, &charms, 0, 101, 10, false, 1.0, 1.0, 1.0, &[], None);
        let boosted_p = run_fight_full(&m, &mut sc, &order, &charms, 0, 101, 10, false, 1.0, 1.0, 2.0, &[], None);
        let boosted_m = run_fight_full(&m, &mut sc, &order, &charms, 0, 101, 10, false, 1.0, 2.0, 1.0, &[], None);
        assert!(boosted_p.0 >= base.0, "fantasia_mult=2.0 should not reduce player damage ({} vs {})", boosted_p.0, base.0);
        if base.5 > 0.0 {
            assert!(boosted_m.5 > base.5, "mon_suppression=2.0 should increase damage taken ({} vs {})", boosted_m.5, base.5);
        }
    }

    #[test]
    fn displacement_stays_in_bounds_and_off_occupied() {
        let mut m = load_base_model();
        let sid = m.ids["Fireball"];
        if let Some(sd) = m.skills.get_mut(&sid) { sd.dash = 5; sd.step_back = 0; sd.tp_adj = false; }
        let order = vec![sid, m.ids["Frosty Nova"], m.ids["Ice Spike"], m.ids["Iron Thorn"]];
        let charms: Vec<i32> = m.data.get("search").get("equipped").arr().iter().map(|n| m.ids[n.s()]).collect();
        let mut sc = Scratch::new();
        let mut f = Fight::new(&m, &mut sc, &order, &charms, 0, 101);
        let (px, py) = (f.units[0].x, f.units[0].y);
        let fv = FACES[f.units[0].face];
        // ensure tile immediately ahead is free before testing dash
        if f.free_at(&m, 0, px + fv.0, py + fv.1) {
            let s = f.units[0].skills[0].clone();
            let _ = f.cast(&mut sc, &s, px, py, 0, 1);
            let (nx, ny) = (f.units[0].x, f.units[0].y);
            assert!(nx != px || ny != py, "dash should move caster when ahead cell is free");
            assert!(m.ground[idx(nx, ny)] != 0, "caster must remain in bounds");
            for u in f.units.iter().skip(1).filter(|u| !u.gone && u.hp > 0.0) {
                for b in &u.body {
                    assert!(!(u.x + b.0 == nx && u.y + b.1 == ny), "caster must not land on occupied cell");
                }
            }
        }
        // check disabled displacement preserves position
        m.displacement = false;
        let mut f2 = Fight::new(&m, &mut sc, &order, &charms, 0, 101);
        let (px2, py2) = (f2.units[0].x, f2.units[0].y);
        let s2 = f2.units[0].skills[0].clone();
        let _ = f2.cast(&mut sc, &s2, px2, py2, 0, 1);
        assert_eq!((f2.units[0].x, f2.units[0].y), (px2, py2));
    }

    #[test]
    fn party_team_buff_reaches_in_range_ally() {
        let m = load_base_model();
        let order = vec![m.ids["Frosty Nova"], m.ids["Ice Spike"], m.ids["Iron Thorn"], m.ids["Fireball"]];
        let charms: Vec<i32> = m.data.get("search").get("equipped").arr().iter().map(|n| m.ids[n.s()]).collect();
        let mut sc = Scratch::new();
        let mut f = Fight::new(&m, &mut sc, &order, &charms, 0, 101);
        let mut spare = vec![Fight::new(&m, &mut sc, &order, &charms, 0, 101), Fight::new(&m, &mut sc, &order, &charms, 0, 101)];
        spare[1].units[0].x = f.units[0].x + 1;
        spare[1].units[0].y = f.units[0].y;
        let u1 = spare[1].units[0].clone();
        f.units.push(u1);
        let idx1 = f.units.len() - 1;
        f.party = Some(Box::new(party::Party { spare, slot: vec![0, idx1], active: 0 }));
        let buff = Rc::new(BuffDef { dispel: false, leech: 0.0, id: 99991, self_: true, rounds: 3, max: 1, add: 1, chance: 1.0, er: false, mods: vec![("AttackScale".into(), 0.2)], debuff: false, taunt: false, next: false, start: false, red_boost: 0.0, root: false, wet: false, blind: 0.0, lac: None, dodge: 0.0, pos: true, ail: false });
        // AllyDef pick=1 (all), r=5
        let row = json::parse("{\"ally\":{\"v\":{\"pick\":\"all\",\"r\":5}}}");
        let ad = party::AllyDef::read(&row).unwrap();
        f.team_buff(ad, &buff);
        assert!(f.units[0].buffs.iter().any(|b| b.b.id == 99991), "caster should receive team buff");
        assert!(f.units[f.unit_of(1)].buffs.iter().any(|b| b.b.id == 99991), "nearby ally should receive team buff");
    }
}
