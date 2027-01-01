//! The planner's test fights: a planned character against an area's fight, on the grid engine.
//!
//! Everything comes from the fight pack (sim_port/data/planner_fights, written by export_planner_fights.py): the fight's own
//! floor, places and monsters; the monsters play as in the arena engine (data/royale_pve); the character brings the searched
//! set of its class (what it owns of it), at the skill ranks, slot level and Fantomon level of the plan.
//! Not in the fight: Companions, dishes and statue blessings, Fantomons other than Falko.
use super::combat::{self, Build};
use super::model::{model, Model as PModel};
use crate::battle::Stats;
use crate::json::{parse, Json};
use crate::royale::Data;
use crate::rules_engine::{duel_stage, run_duel, run_fight_full, run_party_from, Seat, suit4_stats, Duelist, Model as RModel, RankSpec, Scratch, DUEL_GAP};
use std::cell::RefCell;
use std::collections::HashMap;
use std::rc::Rc;

/// Turn limit of a stage that has none in the tables (assumed; as rules_stage).
const NO_LIMIT: i32 = 30;

/// Real grid combat metrics for a PvE stage evaluation.
#[derive(Clone, Copy, Debug, Default)]
pub struct GridEval {
    pub win_rate: f64,
    pub ehp: f64,
    pub dps: f64,
    pub avg_turns: f64,
    pub hp_left_ratio: f64,
}

/// The pack's files, read when first needed and kept.
struct Pack { sim: Json, rules: Json, floors: Json, files: RefCell<HashMap<String, Rc<Json>>> }

fn read(path: &str) -> Json {
    let text = std::fs::read_to_string(format!("{}/../data/{path}", env!("CARGO_MANIFEST_DIR")))
        .or_else(|_| std::fs::read_to_string(format!("sim_port/data/{path}")))
        .unwrap_or_else(|e| panic!("{path}: {e} (run python sim_port/export_planner_fights.py)"));
    parse(&text)
}

impl Pack {
    fn file(&self, path: String) -> Rc<Json> {
        self.files.borrow_mut().entry(path).or_insert_with_key(|p| Rc::new(if p.contains("/rows_") { rows(read(p)) } else if p.contains("/stages_") { read(p).share(2) } else { read(p) })).clone()
    }
}

/// Skill rows with their fields shared; the rows themselves are changed for each build (rules_engine::rank_overlay).
fn rows(of: Json) -> Json {
    let Json::Obj(v) = of else { return of };
    Json::Obj(v.into_iter().map(|(k, x)| match x {
        Json::Obj(rows) if k == "skills" || k == "charms" => (k, Json::Obj(rows.into_iter().map(|(id, r)| (id, r.share(3))).collect())),
        x => (k, Json::Shared(std::sync::Arc::new(x))),
    }).collect())
}

fn with_pack<T>(f: impl FnOnce(&Pack) -> T) -> T {
    thread_local!(static PACK: Pack = Pack {
        sim: read("planner_fights/sim.json").share(1), rules: read("planner_fights/rules.json").share(3), floors: read("planner_fights/floors.json").share(2), files: RefCell::new(HashMap::new()),
    });
    PACK.with(f)
}

fn num(v: f64) -> Json { Json::Num(v) }
fn obj(v: Vec<(&str, Json)>) -> Json { Json::Obj(v.into_iter().map(|(k, x)| (k.to_string(), x)).collect()) }
/// `of` with some fields set
fn with(of: &Json, set: Vec<(&str, Json)>) -> Json {
    let mut out: Vec<(String, Json)> = of.obj().iter().filter(|(k, _)| !set.iter().any(|x| x.0 == k)).cloned().collect();
    out.extend(set.into_iter().map(|(k, v)| (k.to_string(), v)));
    Json::Obj(out)
}
fn keep(of: &Json, ids: &[String]) -> Json { Json::Obj(ids.iter().filter(|i| of.has(i)).map(|i| (i.clone(), of.get(i).clone())).collect()) }

const REQUIRED_DIVISORS: &[&str] = &[
    "BaseCritRatePercentValue",
    "BaseCritAvoidPercentValue",
    "BaseBlockPercentValue",
    "BaseBlockAvoidPercentValue",
    "BaseEffectRate",
    "BaseEffectDodge",
    "BaseElementAdd",
    "BaseElementReduce",
    "BaseElementMaster",
    "BaseElementResistance",
    "BaseKongFuMaster",
    "BaseKongFuResistance",
    "BaseCureAdd",
    "BaseBeCureAdd",
    "Attack",
    "Defence",
    "MaxHp",
    "Speed",
];

fn ensure_required_stats(stats: &mut Stats, fallback: Option<&Json>) {
    for &k in REQUIRED_DIVISORS {
        let cur = stats.get(k).copied().unwrap_or(0.0);
        if !cur.is_finite() || cur <= 0.0 {
            let fb = fallback
                .map(|j| j.get(k).f())
                .filter(|v| v.is_finite() && *v > 0.0)
                .unwrap_or(1.0);
            stats.insert(k.to_string(), fb);
        }
    }
}

/// Analytical EHP derived from the exact `rules_engine.rs` mitigation formula against monster attack `mon_atk`.
pub fn analytical_ehp(stats: &Stats, mon_atk: f64) -> f64 { ehp_of(&|k: &str| stats.get(k).copied().unwrap_or(if k == "MaxHp" { 1.0 } else { 0.0 }), mon_atk) }
/// The same from any sheet: `g` gives a stat of it, 0 if it has none.
pub fn ehp_of(g: &impl Fn(&str) -> f64, mon_atk: f64) -> f64 {
    let max_hp = g("MaxHp").max(1.0);
    let def = g("Defence").max(0.0);
    let atk = mon_atk.max(1.0);
    let def_mult = (atk + def) / atk;
    let dmg_red = (1.0 + g("DmgReducePercent")).max(0.1);
    let mon_red = (1.0 + g("MonsterDmgReduceScale")).max(0.1);
    let block_p = g("BlockPercent").clamp(0.0, 0.9);
    let block_v = g("BlockValuePercent").max(0.0);
    let eff_block_mult = block_p / (1.0 + block_v) + (1.0 - block_p);
    max_hp * def_mult * dmg_red * mon_red / eff_block_mult.max(0.1)
}

fn major_rank_idx(m: &PModel, sub: &str) -> usize {
    fn maj(s: &str) -> &str { s.trim_end_matches(|c: char| c.is_ascii_digit()) }
    m.ranks.iter().position(|r| maj(&r.sub) == maj(sub)).unwrap_or(0)
}

/// What the gap between your Power and the recommended one does to damage: (yours, the monsters'), from
/// TbFightCombatRatingSuppressionInfo. The monsters' is the reciprocal, above the recommended Power as below it
/// (measured, facts AF012: 17 recorded monster hits at exactly 1/1.1111).
pub fn gap_suppression(b: &Build, rcmd: f64, mlevel: f64, msub: &str) -> (f64, f64) {
    let m = model();
    if rcmd <= 0.0 || major_rank_idx(m, &m.ranks[b.idx].sub) > major_rank_idx(m, msub) {
        return (1.0, 1.0);
    }
    let Some(bands) = m.gap_bands.get(&(mlevel as i64)) else { return (1.0, 1.0) };
    let x = (combat::power(b) - rcmd) / rcmd;
    let s = crate::region::suppression(bands, x, m.gap_upper);
    if s > 0.0 { (1.0 + s, 1.0 / (1.0 + s)) } else { (1.0 / (1.0 - s), 1.0 - s) }
}

/// Scale the four core combat stats (`Attack`, `Defence`, `MaxHp`, `Speed`) for binary search of required power.
fn scale_stats(base: &Stats, k: f64) -> Stats {
    let mut out = base.clone();
    if (k - 1.0).abs() < 1e-9 { return out; }
    for key in ["Attack", "Defence", "MaxHp", "Speed"] {
        if let Some(v) = out.get_mut(key) { *v *= k; }
    }
    out
}

/// The Techniques and Charms a build brings: `want` ("packs", "boss" or "arena") is the class's searched set. A skill it is
/// not likely to own yet is left out; the class's other skills fill the gap, best quality first.
struct Loadout { order: Vec<i32>, charms: Vec<i32>, ranks: Vec<(String, i32)>, charm_ranks: Vec<(String, i32)> }

fn sub_of(b: &Build) -> &'static str { match model().ranks[b.idx].sub.as_str() { "None" => "Norank", x => x } }

fn loadout(p: &Pack, rows: &Json, b: &Build, want: &str) -> Loadout {
    let m = model();
    let kit = p.rules.get("kits").get(combat::current_class(b));
    assert!(!kit.is_null(), "no searched set for class {}", combat::current_class(b));
    // slots open with the rank, as in combat::account
    let (techniques, charms) = (if b.idx >= 2 { 4 } else { 3 }, match b.idx { 0..=1 => 1, 2 => 2, 3..=4 => 3, _ => 4 });
    let pick = |part: usize, section: &str, slots: usize| -> Vec<(String, i32)> {
        let rows = rows.get(section);
let first = |id: &str| -> usize { p.rules.get("first_rank").get(id).i() as usize };
        let mut spare: Vec<String> = kit.get("spare").arr().iter().map(|x| x.i().to_string()).filter(|id| rows.has(id) && !rows.get(id).has("noop")).collect();
        spare.sort_by_key(|id| std::cmp::Reverse(first(id)));
        let mut out: Vec<(String, i32)> = vec![];
        for id in kit.get(want).arr()[part].arr().iter().map(|x| x.i().to_string()).chain(spare) {
            if out.len() == slots { break; }
            if out.iter().any(|x| x.0 == id) { continue; }
            assert!(rows.has(&id), "skill {id} is not in the fight pack");
            let Some(kind) = m.prayer_kinds.iter().position(|k| k.2 == first(&id)) else { continue };
            let (owned, rank) = combat::skill_rank(m, kind, b.pulled as f64, b.gifted);
            if owned >= 0.5 { out.push((id, (rank.floor() as i32).clamp(1, 34))); }
        }
        out
    };
    let ids = |v: &[(String, i32)]| v.iter().map(|x| x.0.parse().unwrap()).collect();
    let (t, c) = (pick(0, "skills", techniques), pick(1, "charms", charms));
    Loadout { order: ids(&t), charms: ids(&c), ranks: t, charm_ranks: c }
}

/// The rules of one fight: the shared ones, this build's skill rows and curves, and the rows of the stage's monsters.
fn rules_for(p: &Pack, rows: &Json, b: &Build, load: &Loadout, stage: Option<(&Json, &str)>) -> Json {
    let r = &p.rules;
    let sub = sub_of(b);
    let group = r.get("group").get(sub);
    let (slot, pet) = (b.slot.max(1).to_string(), b.pet_lv.max(1).to_string());
    // the flat part of hits and heals at this slot (and Fantomon) level, on the curves of this sub rank
    let mut curves = r.get("curves").obj().to_vec();
    let mut done: Vec<String> = vec![];
    for (_, c) in group.obj() {
        let c = c.i().to_string();
        if c == "1801" || done.contains(&c) { continue; }
        curves.push((c.clone(), keep(r.get("flat").get(&c), &[slot.clone(), pet.clone()])));
        done.push(c);
    }
    let own = group.get("1").i().to_string();
    let mut first = vec![(slot.clone(), r.get("first").get(&own).get(&slot).clone())];
    if pet != slot { first.push((pet, r.get("first").get(&own).get(&b.pet_lv.max(1).to_string()).clone())); }
    let (mut monsters, mut falloff) = (Json::Obj(vec![]), Json::Obj(vec![]));
    if let Some((st, msub)) = stage {
        // the engine reads the monsters' flat part on "1801" at the stage's level: give it their own rank's curve
        let lv = st.get("level").i().to_string();
        if !first.iter().any(|x| x.0 == lv) { first.push((lv.clone(), r.get("first").get(&r.get("group").get(msub).get("1").i().to_string()).get(&lv).clone())); }
        let pm = model();
        let mut ids: Vec<String> = vec![];
        for k in st.get("kinds").arr() {
            let (mid, g) = k.get("name").s()[1..].split_once('_').expect("monster_variant");
            if r.has("kind_skills") { ids.extend(r.get("kind_skills").get(k.get("name").s()).arr().iter().map(|i| i.i().to_string())); }
            else if let Some(x) = pm.groups.get(&(mid.parse().unwrap(), g.parse().unwrap())) { ids.extend(x.skills.iter().map(|i| i.to_string())); }
            let brk = r.get("monster_resil").get(k.get("name").s()).get("self_skill");
            if !brk.is_null() { ids.push(brk.i().to_string()); }
        }
        ids.sort();
        ids.dedup();
        monsters = keep(r.get("monster_skills"), &ids);
        falloff = keep(r.get("pow_table_m"), &ids);
    }
    curves.push(("1801".into(), Json::Obj(first)));
    let names = |v: &[(String, i32)]| v.iter().map(|x| x.0.clone()).collect::<Vec<_>>();
    let skip = ["curves", "flat", "first", "group", "kits", "first_rank", "monster_skills", "kind_skills", "pow_table", "pow_table_m", "pet"];
    let shared = Json::Obj(r.obj().iter().filter(|(k, _)| !skip.contains(&k.as_str())).cloned().collect());
    with(&shared, vec![
        ("slot_level", num(b.slot.max(1) as f64)), ("sub_rank", Json::Str(sub.into())), ("char_rank", rows.get("char_rank").clone()), ("group_curve", group.clone()),
        ("curves", Json::Obj(curves)), ("skills", keep(rows.get("skills"), &names(&load.ranks))), ("charms", keep(rows.get("charms"), &names(&load.charm_ranks))),
        ("units", rows.get("units").clone()), ("monster_skills", monsters), ("pow_table_m", falloff), ("pow_table", keep(r.get("pow_table"), &names(&load.ranks))),
        ("pet", with(r.get("pet"), vec![("level", num(b.pet_lv.max(1) as f64)), ("slot_level", num(b.pet_lv.max(1) as f64))])),
    ])
}

/// What the Daily Dungeons add to the pack: their rooms and routes, and the shared rules with the rows of their own monsters.
struct Dungeons { rooms: Json, pack: Pack }

fn with_dungeons<T>(f: impl FnOnce(&Dungeons) -> T) -> T {
    thread_local!(static D: Dungeons = with_pack(|p| {
        let d = read("planner_fights/dungeons.json").share(3);
        let own = ["monster_elem", "monster_resil", "monster_skills", "kind_skills"].map(|k| (k, d.get(k).clone())).to_vec();
        Dungeons { pack: Pack { sim: p.sim.clone(), rules: with(&p.rules, own), floors: d.get("floors").clone(), files: RefCell::new(HashMap::new()) }, rooms: d }
    }));
    D.with(f)
}

/// How a Daily Dungeon goes for a team: you and the others, each as strong (user's rule) and by themselves of another class (assumed).
#[derive(Clone, Copy, Debug, Default)]
pub struct DungeonEval { pub cleared: f64, pub hp_left: f64, pub rooms: f64 }

/// The rooms of a run as the game picks them by itself (C: DailyDungeonMapGroupInfoParser.TryGetNextStageId, FindBestRoom): the campfire
/// when the team is at `bonfire_below` of its HP or less, else the way with the most bosses, then elites, then ordinary monsters.
fn next_room(d: &Json, room: i64, hp: f64) -> Option<i64> {
    fn tiers(d: &Json, room: i64) -> [i32; 4] {
        let r = d.get("rooms").get(&room.to_string());
        let mut best = r.get("next").arr().iter().map(|x| tiers(d, x.i() as i64)).max().unwrap_or_default();
        if let Some(i) = ["FinalBoss", "Boss", "EliteMonster", "NormalMonster"].iter().position(|t| *t == r.get("type").s()) { best[i] += 1; }
        best
    }
    let r = d.get("rooms").get(&room.to_string());
    if r.get("type").s() == "FinalBoss" { return None; }
    let next: Vec<i64> = r.get("next").arr().iter().map(|x| x.i() as i64).collect();
    let fire = next.iter().find(|x| hp <= d.get("bonfire_below").f() && d.get("rooms").get(&x.to_string()).get("type").s() == "Bonfire");
    if let Some(&x) = fire { return Some(x); }
    let mut best: Option<(i64, [i32; 4])> = None;
    for x in next { let t = tiers(d, x); if best.is_none_or(|b| t > b.1) { best = Some((x, t)); } }
    best.map(|b| b.0)
}

/// Dungeon `run` ("<island + 100 x tier>", with " Hard" for the Hard run) played whole, `runs` times: every room of the way won one after the
/// other, HP carried along (a player who falls stays down until a campfire, which heals everyone: assumed). `decide`: as in `play`.
/// Hard has Normal's rooms and monsters in the tables, and recorded Normal runs show no factor for the Power gap: none is used (Hard: assumed).
fn play_dungeon(d: &Dungeons, run: &str, team: &[(&Build, &Stats)], want: &str, runs: u32, decide: bool) -> DungeonEval {
    let p = &d.pack;
    let who: Vec<_> = team.iter().map(|&(b, stats)| {
        let rows = p.file(format!("planner_fights/rows_{}.json", sub_of(b)));
        let load = loadout(p, &rows, b, want);
        (b, stats, rows, load)
    }).collect();
    let offsets: Vec<(i32, i32)> = p.rules.get("team_pos").arr().iter().map(|v| (v.arr()[0].i(), v.arr()[1].i())).collect();
    let b = team[0].0;
    let pet = b.level >= 10 && b.pet_lv > 0 && b.pets.is_none_or(|x| x.iter().sum::<f64>() >= 1.0);
    let mut built: HashMap<i64, (Vec<RModel>, i32)> = HashMap::new();
    let mut sc = Scratch::new();
    let (mut wins, mut left, mut rooms) = (0u32, 0.0, 0.0);
    let start = d.rooms.get("runs").get(run).get("start").i() as i64;
    for i in 0..runs.max(1) {
        let mut hp: Option<Vec<f64>> = None;          // none: everyone is at full HP
        let mut share = 1.0;
        let mut room = Some(start);
        while let Some(at) = room {
            let r = d.rooms.get("rooms").get(&at.to_string());
            if r.get("type").s() == "Bonfire" { hp = None; share = 1.0; }
            let sid = r.get("stage").i().to_string();
            let st = d.rooms.get("stages").get(&sid);
            if !st.is_null() {
                let (rms, limit) = built.entry(at).or_insert_with(|| {
                    let spots: Vec<(i32, i32, i32)> = st.get("spots").arr().iter().map(|s| { let v = s.arr(); (v[0].i(), v[1].i(), v[2].i()) }).collect();
                    let mut ids: Vec<i32> = spots.iter().map(|s| s.0).collect();
                    ids.extend(st.get("summons").obj().iter().map(|x| x.0.parse::<i32>().unwrap()));
                    let behaviour = p.file(format!("royale_pve/g{}.json", st.get("group").i()));
                    let rms = who.iter().map(|(b, stats, rows, load)| {
                        let mut rm = character(p, b, stats, load, rows, Some(("fight", st, st.get("sub").s())));
                        rm.use_arena_monsters("fight", Data::of(&behaviour, Some(&ids)), &spots).unwrap_or_else(|e| panic!("{e}"));
                        rm
                    }).collect();
                    (rms, if st.get("limit").i() > 0 { st.get("limit").i() } else { NO_LIMIT })
                });
                let seats: Vec<Seat> = rms.iter().zip(&who).map(|(m, w)| Seat { m, order: &w.3.order, charms: &w.3.charms }).collect();
                let got = run_party_from(&seats, &mut sc, &offsets, rms[0].stage_ix["fight"], 100 + i, *limit, hp.as_deref(), pet).unwrap_or_else(|e| panic!("dungeon {run}, room {at}: {e}"));
                share = got.members.iter().map(|m| m.hp).sum::<f64>() / got.members.iter().map(|m| m.max_hp).sum::<f64>().max(1.0);
                hp = Some(got.members.iter().map(|m| m.hp).collect());
                if !got.cleared || share <= 0.0 { share = 0.0; break; }
            }
            rooms += 1.0;
            room = next_room(&d.rooms, at, share);
        }
        if room.is_none() { wins += 1; }
        left += share;
        if decide && (2 * wins >= runs.max(1) || 2 * (i + 1 - wins) > runs.max(1)) { break; }
    }
    let n = runs.max(1) as f64;
    DungeonEval { cleared: wins as f64 / n, hp_left: left / n, rooms: rooms / n }
}

/// The team with each worn-set choice: the player's sets, with every other player on their own set of the same number.
fn team_stats(team: &[Build]) -> Vec<Vec<Stats>> {
    let all: Vec<Vec<Stats>> = team.iter().map(fight_stats).collect();
    (0..all[0].len()).map(|i| all.iter().map(|s| s[i.min(s.len() - 1)].clone()).collect()).collect()
}

/// The dungeon with the worn sets and Technique sets that do best in it. `team`: you first.
pub fn eval_dungeon(team: &[Build], run: &str, runs: u32) -> DungeonEval {
    with_dungeons(|d| {
        let mut best = DungeonEval::default();
        for stats in team_stats(team) { for want in ["packs", "boss"] {
            let got = play_dungeon(d, run, &team.iter().zip(&stats).collect::<Vec<_>>(), want, runs, false);
            if (got.cleared, got.hp_left, got.rooms) > (best.cleared, best.hp_left, best.rooms) { best = got; }
        } }
        best
    })
}

/// Is this dungeon cleared in at least half of the tries? What `eval_dungeon` says, sooner.
pub fn dungeon_won(team: &[Build], run: &str, runs: u32) -> bool {
    with_dungeons(|d| team_stats(team).iter().any(|s| ["packs", "boss"].iter().any(|w| play_dungeon(d, run, &team.iter().zip(s).collect::<Vec<_>>(), w, runs, true).cleared >= 0.5)))
}

/// A build as a character of the engine, with its monsters when a stage is given.
fn character(p: &Pack, b: &Build, stats: &Stats, load: &Loadout, rows: &Json, stage: Option<(&str, &Json, &str)>) -> RModel {
    let base = p.sim.get("player");
    let mut stats = stats.clone();
    ensure_required_stats(&mut stats, Some(base.get("stats")));
    let mv = stats.remove("MoveDist").unwrap_or(4.0).round().clamp(1.0, 10.0);
    let floor = stage.map(|(_, st, _)| &p.floors.arr()[st.get("floor").i() as usize]);
    let mut set = vec![("level", num(b.level as f64)), ("rank_scale", num(model().ranks[b.idx].rank_scale)), ("move", num(mv)),
        ("stats", Json::Obj(stats.into_iter().filter(|x| x.1.is_finite()).map(|(k, v)| (k, num(v))).collect()))];
    if let (Some(f), Some((_, st, _))) = (floor, stage) { set.push(("pos", if st.has("start") { st.get("start") } else { f.get("start") }.clone())); }
    let ground = floor.map_or_else(|| p.floors.arr()[0].get("ground").clone(), |f| f.get("ground").clone());
    if floor.is_none() { set.push(("pos", p.floors.arr()[0].get("start").clone())); }
    let stages = stage.map_or(Json::Obj(vec![]), |(name, st, _)| obj(vec![(name, st.clone())]));
    let sim = with(&p.sim, vec![("player", with(base, set)), ("ground", ground), ("stages", stages)]);
    let spec = RankSpec { rank: None, ranks: load.ranks.clone(), charm_rank: None, charm_ranks: load.charm_ranks.clone() };
    RModel::build_json(sim, rules_for(p, rows, b, load, stage.map(|(_, st, sub)| (st, sub))), Some(&spec))
}

/// One fight `fights` times, with the set `want`. `decide`: only until it is sure whether half of them are won; then the win rate is
/// at least a half or below it as it would be in the end, and the other numbers mean nothing.
fn play(p: &Pack, st: &Json, b: &Build, stats: &Stats, want: &str, msub: &str, sup: (f64, f64), fantasia_mult: f64, fights: u32, decide: bool) -> GridEval {
    let rows = p.file(format!("planner_fights/rows_{}.json", sub_of(b)));
    let load = loadout(p, &rows, b, want);
    let behaviour = p.file(format!("royale_pve/g{}.json", st.get("group").i()));
    // rooms fought one after the other: each is a fight of its own, begun with the health left from the one before
    // (cooldowns and shields start anew, and every wave has the stage's whole round limit: assumed)
    let sizes: Vec<usize> = if st.has("per_wave") { st.get("per_wave").arr().iter().map(|n| n.i() as usize).collect() } else { vec![st.get("units").arr().len()] };
    let mut from = 0;
    let waves: Vec<RModel> = sizes.iter().enumerate().map(|(w, n)| {
        let part = |k: &str| Json::Arr(st.get(k).arr()[from..from + n].to_vec());
        let mut set = vec![("units", part("units")), ("spots", part("spots")), ("waves", num(1.0))];
        if st.has("wave_starts") { set.push(("start", st.get("wave_starts").arr()[w].clone())); }
        let wave = with(st, set);
        from += n;
        let mut rm = character(p, b, stats, &load, &rows, Some(("fight", &wave, msub)));
        let spots: Vec<(i32, i32, i32)> = wave.get("spots").arr().iter().map(|s| { let v = s.arr(); (v[0].i(), v[1].i(), v[2].i()) }).collect();
        let mut ids: Vec<i32> = spots.iter().map(|s| s.0).collect();
        ids.extend(st.get("summons").obj().iter().map(|x| x.0.parse::<i32>().unwrap()));
        rm.use_arena_monsters("fight", Data::of(&behaviour, Some(&ids)), &spots).unwrap_or_else(|e| panic!("{e}"));
        rm
    }).collect();
    let rounds = if st.get("limit").i() > 0 { st.get("limit").i() } else { NO_LIMIT };
    let mon_atk = st.get("kinds").arr().iter().map(|k| k.get("stats").get("Attack").f()).fold(1.0, f64::max);
    let max_hp = stats.get("MaxHp").copied().unwrap_or(1.0).max(1.0);
    let pet = b.level >= 10 && b.pet_lv > 0 && b.pets.is_none_or(|x| x.iter().sum::<f64>() >= 1.0);
    let mut sc = Scratch::new();
    let (mut wins, mut dealt, mut turns, mut left) = (0u32, 0.0, 0.0, 0.0);
    for i in 0..fights.max(1) {
        let (mut hp, mut won) = (0.0, true);
        for (w, rm) in waves.iter().enumerate() {
            sc.start_hp = (w > 0).then_some(hp);
            let r = run_fight_full(rm, &mut sc, &load.order, &load.charms, rm.stage_ix["fight"], 100 + i, rounds, pet, sup.0, sup.1, fantasia_mult, &[], None);
            dealt += r.0;
            turns += if sc.kill > 0.0 { sc.kill } else { rounds as f64 };
            hp = r.3;
            won = r.3 > 0.0 && sc.standing == 0;
            if !won { break; }
        }
        if won { wins += 1; }
        left += (hp / max_hp).clamp(0.0, 1.0);
        if decide && (2 * wins >= fights.max(1) || 2 * (i + 1 - wins) > fights.max(1)) { break; }
    }
    let n = fights.max(1) as f64;
    GridEval { win_rate: wins as f64 / n, ehp: analytical_ehp(stats, mon_atk), dps: dealt / turns.max(1.0), avg_turns: turns / n, hp_left_ratio: left / n }
}

/// The fight with these stats; a fight not won every time is tried with the class's other set too, and the better one counts.
fn eval_with_stats(stats: &Stats, b: &Build, sid: i64, mlevel: f64, msub: &str, rcmd: f64, fantasia_mult: f64, fights: u32) -> GridEval {
    with_sets(b, sid, mlevel, msub, rcmd, |p, st, sup, sets| {
        let mut best = play(p, st, b, stats, sets[0], msub, sup, fantasia_mult, fights, false);
        if best.win_rate < 1.0 {
            let other = play(p, st, b, stats, sets[1], msub, sup, fantasia_mult, fights, false);
            if (other.win_rate, other.hp_left_ratio) > (best.win_rate, best.hp_left_ratio) { best = other; }
        }
        best
    })
}

/// Whether `eval_with_stats` would give a win rate of at least a half for any of these stats, without playing on once that is sure.
fn wins_half(all: &[Stats], b: &Build, sid: i64, mlevel: f64, msub: &str, rcmd: f64, fights: u32) -> bool {
    with_sets(b, sid, mlevel, msub, rcmd, |p, st, sup, sets| all.iter().any(|s| sets.iter().any(|w| play(p, st, b, s, w, msub, sup, 1.0, fights, true).win_rate >= 0.5)))
}

/// Is this area fight won in at least half of the tries? What `eval_pve_stage` says, sooner.
pub fn pve_won(b: &Build, sid: i64, mlevel: f64, msub: &str, rcmd: f64, fights: u32) -> bool {
    wins_half(&fight_stats(b), b, sid, mlevel, msub, rcmd, fights)
}

/// The fight's stage, what the gap to its recommended Power does, and the class's sets in the order they are tried.
fn with_sets<T>(b: &Build, sid: i64, mlevel: f64, msub: &str, rcmd: f64, f: impl FnOnce(&Pack, &Json, (f64, f64), [&str; 2]) -> T) -> T {
    with_pack(|p| {
        let key = format!("{sid}@{}@{msub}", mlevel as i64);
        let file = islands(sid).into_iter().map(|m| p.file(format!("planner_fights/stages_{m}.json"))).find(|f| f.has(&key))
            .unwrap_or_else(|| panic!("fight {key} is not in the fight pack (run python sim_port/export_planner_fights.py)"));
        let st = file.get(&key);
        let sup = gap_suppression(b, rcmd, mlevel + model().stages.get(&sid).map_or(0.0, |s| s.add), msub);
        let sets = if st.get("units").arr().len() == 1 { ["boss", "packs"] } else { ["packs", "boss"] };
        f(p, st, sup, sets)
    })
}

/// The islands a map fight is on (a few are on more than one).
fn islands(sid: i64) -> Vec<i64> {
    thread_local!(static AT: HashMap<i64, Vec<i64>> = {
        let mut at: HashMap<i64, Vec<i64>> = HashMap::new();
        for r in &model().regions {
            for s in r.fights.iter().map(|f| f.sid).chain((r.ent > 0).then_some(r.ent)) {
                let v = at.entry(s).or_default();
                if !v.contains(&r.map) { v.push(r.map); }
            }
        }
        at
    });
    AT.with(|a| a.get(&sid).cloned().unwrap_or_default())
}

/// The build's fight stats with each worn-set choice: the two 2-piece sets it wears, then every 4-piece set of its tier
/// whose effect the grid engine has.
fn fight_stats(b: &Build) -> Vec<Stats> {
    let one = |b: &Build| {
        let mut stats = combat::account_of(b, false).0;
        for (id, pieces) in combat::worn_sets(b) {
            if pieces >= 4 { for &(p, v) in suit4_stats(id) { *stats.entry(p.to_string()).or_insert(0.0) += v; } }
        }
        stats
    };
    let mut out = vec![one(b)];
    if b.sets.is_none() && b.idx >= 5 {
        for id in model().suits.get(&combat::tier_spec(b.idx).2).into_iter().flatten().filter(|i| !suit4_stats(**i).is_empty()) {
            out.push(one(&Build { sets: Some(vec![(*id, 4)]), ..b.clone() }));
        }
    }
    out
}

/// The area fight `sid`, whose area has this level, rank and recommended Power.
pub fn eval_pve_stage(b: &Build, sid: i64, mlevel: f64, msub: &str, rcmd: f64, fantasia_mult: f64, fights: u32) -> GridEval {
    let mut best: Option<GridEval> = None;
    for stats in fight_stats(b) {
        let got = eval_with_stats(&stats, b, sid, mlevel, msub, rcmd, fantasia_mult, fights);
        if best.is_none_or(|x| (got.win_rate, got.hp_left_ratio) > (x.win_rate, x.hp_left_ratio)) { best = Some(got); }
        if best.is_some_and(|x| x.win_rate >= 1.0) { break; }
    }
    best.unwrap()
}

/// For a fight won less than half the time: how much larger the four main stats have to be (1 to 4) to win half of them.
pub fn required_power_mult(b: &Build, sid: i64, mlevel: f64, msub: &str, rcmd: f64) -> f64 {
    let all = fight_stats(b);
    let wins = |k: f64| wins_half(&all.iter().map(|s| scale_stats(s, k)).collect::<Vec<_>>(), b, sid, mlevel, msub, rcmd, 4);
    if wins(1.0) { return 1.0; }
    let (mut lo, mut hi) = (1.0f64, 4.0f64);
    for _ in 0..6 {
        let mid = 0.5 * (lo + hi);
        if wins(mid) { hi = mid; } else { lo = mid; }
    }
    hi
}

/// Evaluate a 1v1 PvP duel against a benchmark peer build via `rules_engine::duel`.
pub fn eval_pvp_duel(b: &Build, peer: &Build, server_day: i32, fights: u32) -> f64 {
    with_pack(|p| {
        let side = |b: &Build| {
            let rows = p.file(format!("planner_fights/rows_{}.json", sub_of(b)));
            let load = loadout(p, &rows, b, "arena");
            let m = character(p, b, &fight_stats(b)[0], &load, &rows, None);
            (m, load)
        };
        let ((mut ma, la), (mut mb, lb)) = (side(b), side(peer));
        duel_stage(&mut ma, &mb, &lb.order, &lb.charms, true, DUEL_GAP);
        duel_stage(&mut mb, &ma, &la.order, &la.charms, false, DUEL_GAP);
        let da = Duelist { m: &ma, order: la.order, charms: la.charms, rank: b.idx as i32 };
        let db = Duelist { m: &mb, order: lb.order, charms: lb.charms, rank: peer.idx as i32 };
        let n = fights.max(1);
        (0..n).filter(|i| run_duel(&da, &db, 1000 + i, server_day, 100, None).winner == 0).count() as f64 / n as f64
    })
}

/// Evaluate a 4v4 PvP matchup via `rules_engine::duel` pairing across all 4 slots (Team A vs Team B).
/// Returns Team A's fraction of won rounds (0.0..=1.0).
pub fn eval_pvp_4v4(team_a: &[&Build; 4], team_b: &[&Build; 4], server_day: i32, fights: u32) -> f64 {
    let mut total_win = 0.0;
    let per_pair = (fights / 4).max(1);
    for (i, ba) in team_a.iter().enumerate() {
        total_win += eval_pvp_duel(ba, team_b[i], server_day, per_pair);
    }
    total_win / 4.0
}

thread_local! {
    static EVAL_CACHE: RefCell<HashMap<(i64, i64, String), GridEval>> = RefCell::new(HashMap::new());
}

pub fn clear_eval_cache() {
    EVAL_CACHE.with(|c| c.borrow_mut().clear());
}

/// The same fight for the same build is played once.
pub fn eval_pve_cached(b: &Build, sid: i64, mlevel: f64, msub: &str, rcmd: f64, fights: u32) -> GridEval {
    let key = (sid, mlevel as i64, format!("{fights} {rcmd} {msub} {b:?}"));
    if let Some(v) = EVAL_CACHE.with(|c| c.borrow().get(&key).copied()) { return v; }
    let v = eval_pve_stage(b, sid, mlevel, msub, rcmd, 1.0, fights);
    EVAL_CACHE.with(|c| c.borrow_mut().insert(key, v));
    v
}

#[cfg(test)]
mod tests {
    use super::*;

    /// The short way to a yes or no says the same as the whole number of tries.
    #[test]
    fn won_or_not_is_the_same_sooner() {
        let m = model();
        let (mut yes, mut no) = (0, 0);
        for r in m.regions.iter().filter(|r| r.rcmd > 0.0).step_by(23) {
            let idx = m.ranks.iter().position(|x| x.sub == r.sub).unwrap();
            for (lv, up) in [(0.8, 0.5), (1.0, 1.0), (1.0, 1.6)] {
                let level = (r.level * lv).max(1.0) as u32;
                let b = Build { idx, level, slot: (level as f64 * up) as u32, up: (level as f64 * up).min(200.0) as u32, ..Build::default() };
                for f in r.fights.iter().take(2) {
                    let whole = eval_pve_stage(&b, f.sid, r.level, &r.sub, r.rcmd, 1.0, 6).win_rate >= 0.5;
                    assert_eq!(whole, pve_won(&b, f.sid, r.level, &r.sub, r.rcmd, 6), "fight {} at level {level}", f.sid);
                    if whole { yes += 1 } else { no += 1 }
                }
            }
        }
        assert!(yes > 5 && no > 5, "{yes} won, {no} lost");
    }

    /// Every fight of every area can be set up: monsters, their behaviour, the floor and this rank's skill rows are there.
    #[test]
    fn every_area_fight_can_be_played() {
        let m = model();
        let mut seen = 0;
        for r in m.regions.iter().filter(|r| r.rcmd > 0.0) {
            let idx = m.ranks.iter().position(|x| x.sub == r.sub).unwrap();
            let b = Build { idx, level: r.level.max(1.0) as u32, slot: r.level.max(1.0) as u32, ..Build::default() };
            for f in &r.fights {
                let ev = eval_with_stats(&fight_stats(&b)[0], &b, f.sid, r.level, &r.sub, r.rcmd, 1.0, 1);
                assert!(ev.dps.is_finite() && ev.avg_turns >= 0.0);
                seen += 1;
            }
        }
        assert!(seen > 2500, "{seen}");
    }
}
