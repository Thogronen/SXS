//! Day-by-day playback of a year plan (a port of year_calc/frame.py `play`), fast enough to search with.
use crate::{badges, battle::Stats, json::Json};
use std::{collections::HashMap, hash::{BuildHasher, RandomState}, sync::{atomic::{AtomicU64, Ordering::Relaxed}, Arc, RwLock}};
pub mod lp;
type Amt = Vec<(usize, f64)>;
pub struct Step { pub cost: Amt, pub gives: Amt, pub flow: Amt, pub needs: Vec<(usize, i32)>, pub day: i32, pub power: f64 }
pub struct Ladder { pub name: String, pub start: i32, /** slots that hold a level of their own: a step is one of them */ pub slots: i32, pub free: bool, pub within: i32, pub s0: i32, pub s1: i32, pub alone: bool, pub factor: Option<(f64, Vec<(usize, Vec<f64>)>)>, pub pool: Vec<usize>, pub steps: Vec<Step>, pub cum: Vec<Amt> }
pub struct Use { pub name: String, /** `luck` of its name */ luck: f64, pub cost: Amt, pub scaled: Amt, pub flat: Amt, pub needs: Vec<(usize, i32)>, pub caps: [f64; 5], pub d0: i32, pub d1: i32, pub group: i32, pub gper: usize, pub glim: f64, pub gw: f64, pub gown: bool, pub sid: i32, pub ur: i32, pub uk: i32, /** Power asked every time */ pub power: f64, /** the rank from which it is not asked, 0 = always asked */ pub outrank: i32, pub versions: Vec<usize>,
    /// bonuses of the Astral Pact: (which, scaled and flat amounts it adds at 100%)
    pub pact: Vec<(usize, Amt, Amt)> }
pub struct Model {
    /// materials belong to the upgrades that are due for them, the earliest due first (`Player::claim`)
    pub own: bool,
    /// what the score counts an evening's Power and real stats for (shares of 1)
    pub worth: (f64, f64),
    /// a use the plan names is the one that is done, as long as it can be; only else the best version of it
    pub exact: bool,
    pub first: i32, pub last: i32, pub items: Vec<String>, pub ladders: Vec<Ladder>, pub uses: Vec<Use>, have: Amt, base: Amt, once: Vec<Vec<(usize, f64)>>, hold: Vec<(usize, Vec<f64>)>, counted: Vec<(usize, Vec<usize>)>,
    mult: Vec<f64>, comm: Vec<(i64, usize)>, tutors: Vec<(i32, i32)>, awards: Vec<Award>, power0: f64, past: Past, xp: usize, pact: Vec<f64>, pacts: Vec<Vec<f64>>, gems: Option<(usize, usize)>, lost: Vec<f64>, side: Vec<(usize, Vec<f64>)>, tp: usize, premium: usize, voucher_item: usize, maps: Vec<(i64, i32)>, /** relic pools that open later than their island: (pool, island, day) */ late_pools: Vec<(i64, i64, i32)>, class_start: String, class_line: String,
    badges: Vec<Option<usize>>, core: Vec<Option<usize>>, sockets: Vec<Option<usize>>, trees: Vec<Option<usize>>, dungeons: Vec<(String, usize)>, seasons: Vec<(i32, i32, i32)>, /** last day of the tables' last season, and how many days later it is played again */ again: (i32, i32), season_l: Vec<Vec<Option<usize>>>, offs: Vec<Option<usize>>, refine: Vec<Option<usize>>,
    pub rank: usize, pub region: usize, level: usize, prayer: Option<usize>, pet_gacha: Option<usize>, vou: Option<usize>, copy: Option<usize>, mythic: Option<usize>, prizes: Vec<Option<usize>>, astral: Option<usize>,
    tpbands: Vec<usize>, firsts: Vec<usize>, flowing: Vec<usize>, mats: Vec<(usize, Amt)>, rank_items: Vec<usize>, roll: Vec<Vec<usize>>, pub deciding: Vec<usize>,
}
/// Where a plan goes on from, if not from the account's first day: caps used, uses still owed, relics as they were drawn.
struct Past { came: Option<Amt>, wk: i32, mo: i32, day: Amt, week: Amt, month: Amt, season: Amt, once: Amt, group: Vec<(i32, i32, f64)>, late: Vec<(u32, f64)>, tutors: Vec<(i32, i32)>, drawn: Vec<(i32, i32, Vec<i64>, [u32; 8])> }
impl Past {
    fn load(j: &Json) -> Past {
        let (n, got) = (|k: &str| j.get(k).i(), |k: &str| amt(j.get(k)));
        Past { came: if j.get("came").is_null() { None } else { Some(got("came")) }, wk: n("wk"), mo: n("mo"), day: got("day"), week: got("week"), month: got("month"), season: got("season"), once: got("once"),
            group: j.get("group").arr().iter().map(|g| { let g = g.arr(); (g[0].i(), g[1].i(), g[2].f()) }).collect(), late: got("late").into_iter().map(|x| (x.0 as u32, x.1)).collect(), tutors: j.get("tutors").pairs(),
            drawn: j.get("drawn").arr().iter().map(|d| { let d = d.arr(); let mut p = [0u32; 8]; for (k, x) in d[3].arr().iter().enumerate() { p[k] = x.f() as u32; } (d[0].i(), d[1].i(), d[2].arr().iter().map(|x| x.f() as i64).collect(), p) }).collect() }
    }
}
/// What a season's end pays: one grade of the Gameplay score of what is cleared by then (season.py `season_score`).
struct Award { day: i32, dungeons: Vec<(i32, Option<usize>, f64, Option<usize>, bool, f64)>, demon: Vec<(Vec<f64>, Vec<[f64; 4]>)>, ranks: Vec<f64>, fixed: f64, grades: Vec<(f64, Amt)> }
impl Award {
    fn load(j: &Json) -> Award {
        let at = |x: &Json| if x.f() < 0.0 { None } else { Some(x.f() as usize) }; let nums = |x: &Json| x.arr().iter().map(|v| v.f()).collect::<Vec<f64>>();
        Award { day: j.get("day").i(), dungeons: j.get("dungeons").arr().iter().map(|d| { let d = d.arr(); (d[0].i(), at(&d[1]), d[2].f(), at(&d[3]), d[4].b(), d[5].f()) }).collect(),
            demon: j.get("demon").arr().iter().map(|d| { let d = d.arr(); (nums(&d[0]), d[1].arr().iter().map(|r| { let r = nums(r); [r[0], r[1], r[2], r[3]] }).collect()) }).collect(),
            ranks: nums(j.get("ranks")), fixed: j.get("fixed").f(), grades: j.get("grades").arr().iter().map(|g| { let g = g.arr(); (g[0].f(), amt(&g[1])) }).collect() }
    }
    fn pays(&self, lv: &[i32], region: usize, rank: usize, power: f64) -> Option<&Amt> {
        let mut score = self.fixed + self.ranks[lv[rank] as usize]; let open = |g: Option<usize>| g.is_some_and(|i| lv[i] != 0);
        for (r, hard, a, gate, free, b) in &self.dungeons { if lv[region] < *r { continue; } if open(*hard) { score += a } else if *free || open(*gate) { score += b } }
        for (need, rows) in &self.demon { let passed = need.iter().filter(|n| **n <= power).count() as f64; if let Some(r) = rows.iter().find(|r| r[0] <= passed && passed <= r[1]) { score += r[2] + (r[3] - r[2]) * (passed - r[0]) / (r[1] - r[0]).max(1.0); } }
        self.grades.iter().filter(|g| g.0 <= score).fold(None, |b: Option<&(f64, Amt)>, g| if b.is_none_or(|b| g.0 > b.0) { Some(g) } else { b }).map(|g| &g.1)
    }
}
fn amt(j: &Json) -> Amt { j.arr().iter().map(|p| { let a = p.arr(); (a[0].f() as usize, a[1].f()) }).collect() }
/// Whole times to do now of a wish of `x`: the nearest, and what it is off by stays in the wish for the days after.
fn wanted(x: f64) -> f64 { (x + 0.5).floor() }
/// The whole times in `x`; parts that add up to one within rounding count as one.
fn whole(x: f64) -> f64 { (x + 1e-9 * x.max(1.0)).floor() }
/// Where in its turn a chance offer starts, 0 to 1, from its name alone (FNV-1a): so they do not all come on one day.
fn luck(name: &str) -> f64 { name.bytes().fold(0xcbf29ce484222325u64, |h, b| (h ^ b as u64).wrapping_mul(0x100000001b3)) as f64 / 2f64.powi(64) }
/// How many are there in this period: a whole limit is always there, one of 0.3 a day comes whole on 3 days in 10.
fn offered(cap: f64, luck: f64, period: i32) -> f64 { if cap == cap.floor() { cap } else { (cap * (period + 1) as f64 + luck).floor() - (cap * period as f64 + luck).floor() } }
fn add(a: &mut Amt, i: usize, v: f64) { match a.iter_mut().find(|x| x.0 == i) { Some(x) => x.1 += v, None => a.push((i, v)) } }
fn owe(a: &mut Vec<(u32, f64)>, u: u32, v: f64) { match a.iter_mut().find(|x| x.0 == u) { Some(x) => x.1 += v, None => a.push((u, v)) } }
fn needs(j: &Json) -> Vec<(usize, i32)> { j.arr().iter().map(|p| { let a = p.arr(); (a[0].f() as usize, a[1].f() as i32) }).collect() }
impl Model {
    pub fn give(&mut self, item: &str, x: f64, day: i32) { let i = self.items.iter().position(|n| n == item).expect("item"); self.once[(day - self.first) as usize].push((i, x)); }
    /// Whether use `u` is open on this day with these levels.
    pub fn is_open(&self, u: usize, day: i32, lv: &[i32]) -> bool {
        let u = &self.uses[u]; day >= u.d0 && day <= u.d1 && (u.ur <= 0 || lv[self.region] < u.ur) && (u.uk <= 0 || lv[self.rank] < u.uk) && u.needs.iter().all(|(a, b)| lv[*a] >= *b)
    }
    /// How much of item `i` one use brings at these levels (without the Astral Pact's bonus).
    pub fn brings(&self, u: usize, i: usize, lv: &[i32]) -> f64 {
        let u = &self.uses[u]; let of = |a: &Amt| a.iter().filter(|x| x.0 == i).map(|x| x.1).sum::<f64>(); of(&u.flat) + of(&u.scaled) * self.mult[lv[self.rank] as usize]
    }
    /// The most that can be kept of each item overnight, and what comes in each day by itself.
    pub fn kept_most(&self) -> Vec<f64> { let mut out = vec![f64::INFINITY; self.items.len()]; for (i, x) in &self.hold { out[*i] = x.iter().copied().fold(0.0, f64::max); } out }
    pub fn daily(&self) -> Vec<f64> { let mut out = vec![0.0; self.items.len()]; for (i, v) in &self.base { out[*i] += v; } out }
    pub fn load(j: &Json) -> Model {
        let ladders: Vec<Ladder> = j.get("ladders").arr().iter().map(|l| {
            let steps: Vec<Step> = l.get("steps").arr().iter().map(|s| { let s = s.arr(); Step { cost: amt(&s[0]), gives: amt(&s[1]), flow: amt(&s[2]), needs: needs(&s[3]), day: s[4].f() as i32, power: s[5].f() } }).collect();
            let mut cum: Vec<Amt> = vec![];
            if steps.iter().any(|s| !s.flow.is_empty()) {
                let mut c: Amt = vec![]; cum.push(c.clone());
                for s in &steps { for (i, v) in &s.flow { match c.iter_mut().find(|x| x.0 == *i) { Some(x) => x.1 += v, None => c.push((*i, *v)) } } cum.push(c.clone()); }
            }
            let f = l.get("factor");
            Ladder { name: l.get("name").s().into(), start: l.get("start").i(), slots: if l.get("slots").is_null() { 1 } else { l.get("slots").i() }, free: l.get("free").b(), within: l.get("within").i(), s0: l.get("s0").i(), s1: l.get("s1").i(), alone: l.get("alone").b(),
                factor: if f.is_null() { None } else { let a = f.arr(); Some((a[0].f(), a[1].arr().iter().map(|t| { let t = t.arr(); (t[0].f() as usize, t[1].arr().iter().map(|x| x.f()).collect()) }).collect())) },
                pool: l.get("pool").arr().iter().map(|x| x.f() as usize).collect(), steps, cum }
        }).collect();
        let uses: Vec<Use> = j.get("uses").arr().iter().map(|u| { let c: Vec<f64> = u.get("caps").arr().iter().map(|x| x.f()).collect(); Use { luck: luck(u.get("name").s()), name: u.get("name").s().into(), cost: amt(u.get("cost")), scaled: amt(u.get("scaled")), flat: amt(u.get("flat")), needs: needs(u.get("needs")), caps: [c[0], c[1], c[2], c[3], c[4]],
            d0: u.get("d0").i(), d1: u.get("d1").i(), group: u.get("group").i(), gper: u.get("gper").i() as usize, glim: u.get("glim").f(), gw: u.get("gw").f(), gown: u.get("gown").b(), sid: u.get("sid").i(), ur: u.get("ur").i(), uk: u.get("uk").i(), power: if u.get("power").is_null() { 0.0 } else { u.get("power").f() }, outrank: if u.get("outrank").is_null() { 0 } else { u.get("outrank").i() }, versions: u.get("versions").arr().iter().map(|x| x.f() as usize).collect(),
            pact: u.get("pact").arr().iter().map(|p| { let p = p.arr(); (p[0].f() as usize, amt(&p[1]), amt(&p[2])) }).collect() } }).collect();
        let at = |n: &str| ladders.iter().position(|l| l.name == n);
        let (first, last) = (j.get("first").i(), j.get("last").i());
        let mut once = vec![vec![]; (last - first + 1) as usize];
        for o in j.get("once").arr() { let o = o.arr(); once[(o[0].i() - first) as usize].push((o[1].f() as usize, o[2].f())); }
        let mut order: Vec<usize> = (0..uses.len()).collect(); order.sort_by(|a, b| uses[*a].name.cmp(&uses[*b].name));
        let mats_i: Vec<usize> = j.get("materials").arr().iter().map(|x| x.f() as usize).collect();
        let rank = at("rank").unwrap();
        let counted = j.get("counted").arr().iter().map(|x| { let i = x.f() as usize; (i, uses.iter().enumerate().filter(|(_, u)| u.cost.len() == 1 && u.cost[0] == (i, 1.0) && u.caps[0] == 0.0 && u.caps[1] == 0.0 && u.caps[2] == 0.0 && u.caps[4] == 0.0 && !(u.group >= 0 && u.gown)).map(|x| x.0).collect()) }).collect();
        let seasons: Vec<(i32, i32, i32)> = j.get("seasons").arr().iter().map(|s| { let s = s.arr(); (s[0].i(), s[1].i(), s[2].i()) }).collect();
        let names = |k: &str| j.get(k).arr().iter().map(|x| at(x.s())).collect::<Vec<_>>();
        let same = |a: &Amt, b: &Amt| { let (mut a, mut b) = (a.clone(), b.clone()); a.sort_by_key(|x| x.0); b.sort_by_key(|x| x.0); a == b };
        let roll = uses.iter().map(|u| if u.ur <= 0 { vec![] } else { uses.iter().enumerate().filter(|(_, c)| c.ur != u.ur && same(&c.cost, &u.cost) && (c.ur > u.ur || c.ur == 0)).map(|x| x.0).collect() }).collect();
        Model { worth: if j.get("worth").is_null() { (1.0, 0.0) } else { let w = j.get("worth").arr(); let (a, b) = (w[0].f(), w[1].f()); (a / (a + b), b / (a + b)) }, own: !j.get("own").is_null() && j.get("own").f() > 0.0, exact: !j.get("exact").is_null() && j.get("exact").f() > 0.0, first, last, items: j.get("items").arr().iter().map(|x| x.s().to_string()).collect(), have: amt(j.get("have")), base: amt(j.get("base")), once,
            hold: j.get("hold").arr().iter().map(|h| { let h = h.arr(); (h[0].f() as usize, h[1].arr().iter().map(|x| x.f()).collect()) }).collect(), counted,
            mult: j.get("mult").arr().iter().map(|x| x.f()).collect(), tutors: j.get("tutors").pairs(), awards: j.get("awards").arr().iter().map(Award::load).collect(), power0: j.get("power0").f(), past: Past::load(j.get("past")),
            xp: j.get("xp").f() as usize, pact: j.get("pact").arr().iter().map(|x| x.f()).collect(), pacts: j.get("pacts").arr().iter().map(|p| p.arr().iter().map(|x| x.f()).collect()).collect(),
            gems: { let g = j.get("gems").arr(); (g.len() == 2).then(|| (g[0].f() as usize, g[1].f() as usize)) }, lost: j.get("lost").arr().iter().map(|x| x.f()).collect(), side: j.get("side").arr().iter().map(|a| { let a = a.arr(); (a[0].f() as usize, a[1].arr().iter().map(|x| x.f()).collect()) }).collect(),
            tp: j.get("tp").f() as usize, premium: j.get("premium").f() as usize, comm: j.get("comm").arr().iter().map(|a| { let a = a.arr(); (a[0].i() as i64, a[1].i() as usize) }).collect(), voucher_item: j.get("voucher").f() as usize, maps: j.get("maps").arr().iter().map(|a| { let a = a.arr(); (a[0].f() as i64, a[1].i()) }).collect(), late_pools: j.get("late_pools").arr().iter().map(|a| { let a = a.arr(); (a[0].f() as i64, a[1].f() as i64, a[2].f() as i32) }).collect(), class_start: j.get("class_start").s().into(), class_line: j.get("class_line").s().into(),
            badges: names("badges"), core: names("core"), sockets: names("sockets"), trees: names("trees"), dungeons: j.get("dungeons").arr().iter().filter_map(|x| at(x.s()).map(|i| (x.s()[8..].to_string(), i))).collect(),
            again: { let a = j.get("again").arr(); if a.len() == 2 { (a[0].i(), a[1].i()) } else { (i32::MAX, 0) } },
            season_l: seasons.iter().map(|s| ["level", "gear", "skill", "relic", "pet"].iter().map(|k| at(&format!("season {} {k}", s.0))).collect()).collect(), offs: seasons.iter().map(|s| at(&format!("season {} offhand", s.0))).collect(), refine: seasons.iter().map(|s| at(&format!("season {} refine", s.0))).collect(), seasons,
            rank, region: at("region").unwrap(), level: at("level").unwrap(), prayer: at("prayer"), pet_gacha: at("pet_gacha"), vou: at("voucher"), copy: at("pet_copy"), mythic: at("pet_mythic"), prizes: names("prizes"), astral: at("astral"),
            tpbands: order.iter().copied().filter(|u| uses[*u].name.starts_with("tp tax band ")).collect(), firsts: (0..ladders.len()).filter(|i| ladders[*i].free || *i == rank).collect(), flowing: (0..ladders.len()).filter(|i| !ladders[*i].cum.is_empty()).collect(),
            mats: uses.iter().enumerate().filter(|(_, u)| u.scaled.is_empty() && u.caps[4] == 0.0).map(|(k, u)| (k, u.flat.iter().filter(|(i, v)| mats_i.contains(i) && *v > 0.0).copied().collect::<Vec<_>>())).filter(|x| !x.1.is_empty()).collect(), rank_items: mats_i.clone(),
            roll, deciding: (0..ladders.len()).filter(|i| !ladders[*i].free && *i != rank && !ladders[*i].steps.is_empty()).collect(), ladders, uses }
    }
}
/// Levels wanted and uses made, per day from the first.
#[derive(Clone)]
pub struct Plan { pub levels: Vec<Vec<f64>>, pub uses: Vec<Vec<(u32, f64)>>, }        // levels[ladder][day]; uses[day] = (use, times)
/// Relics as drawn so far. `id` names what they are (pulls, weights, islands) and `made` the pulls alone, whatever way they
/// came about: the same relics are never worked out twice.
pub struct Relics { id: u64, made: u64, pulls: badges::Pulls, weight: Arc<Vec<f64>>, maps: Vec<i64>, stats: RwLock<HashMap<super::strength::RelicKey, Arc<Vec<(u16, f64)>>>> }
#[derive(Clone)]
pub struct State { pub lv: Vec<i32>, pub have: Vec<f64>, came: Vec<f64>, owed: Vec<(u32, f64)>, late: Vec<(u32, f64)>, uw: Vec<f64>, um: Vec<f64>, us: Vec<f64>, uo: Vec<f64>, grp: HashMap<(i32, i32), f64>, tutor: Vec<Option<i32>>, relics: Option<Arc<Relics>>, rkey: (Vec<i64>, [u32; 8]), wk: i32, mo: i32, pub last_p: f64, /** the evening's score: log Power and log real stats, weighed */ pub last_w: f64 }
pub struct Player<'a> { pub m: &'a Model, /** what the last day threw away: more than may be kept */ pub lost: Vec<(usize, f64)>, /** the least left of an item right after something was paid with it, that day */ pub low: Vec<(usize, f64)>, pub draws: u64, pub powers: u64, pub tw: f64, pub tr: f64, pub tp: f64, /** the draws of relics so far: rank, level, islands, badges */ pub trail: Vec<(i32, i32, Vec<i64>, [u32; 8])>, /** a limit of a day that was passed (`run`) */ over: Option<usize>, kept: Arc<Kept> }
type Draw = (u64, i32, i32, Vec<i64>, [u32; 8]);
/// Nanoseconds spent, for measuring: copying a state, relic stats, strength, drawing.
pub static SPENT: [AtomicU64; 4] = [const { AtomicU64::new(0) }; 4];
const KEPT: usize = 12_000;       // answers held per shelf before they are thrown away
/// What has been worked out for a model, for every thread that plays it: relics drawn, their weights, and Power.
pub struct Kept { hash: RandomState, power: Vec<RwLock<HashMap<(u64, super::fast::Question), (f64, f64)>>>, drawn: RwLock<HashMap<Draw, Arc<Relics>>>, same: RwLock<HashMap<(u64, i32, i32, Vec<i64>), Arc<Relics>>>, made: RwLock<HashMap<badges::Pulls, u64>>, weights: RwLock<HashMap<(i32, i32), Arc<Vec<f64>>>>, ids: AtomicU64 }
impl Default for Kept { fn default() -> Self { Kept { hash: RandomState::new(), power: (0..64).map(|_| Default::default()).collect(), drawn: Default::default(), same: Default::default(), made: Default::default(), weights: Default::default(), ids: AtomicU64::new(0) } } }
struct Day { /** the planned one of several offers is not open yet: the evening's upgrades may still open it */ hold: bool, low: Vec<f64>, wait: Vec<(i32, i32)>, ver: u64, pkey: (u64, f64, usize), pval: f64, flow: Vec<f64>, touched: Vec<usize>, made: Vec<f64>, /** per item, what due upgrades need of it: (day due, ladder, amount), earliest first */ claims: Vec<Vec<(i32, usize, f64)>> }
impl State {
    /// As much of it as its strength asks for: levels, what came in, tutors and relics.
    fn light(&self) -> State { State { lv: self.lv.clone(), came: self.came.clone(), tutor: self.tutor.clone(), relics: self.relics.clone(), rkey: self.rkey.clone(), have: vec![], owed: vec![], late: vec![], uw: vec![], um: vec![], us: vec![], uo: vec![], grp: HashMap::new(), wk: self.wk, mo: self.mo, last_p: self.last_p, last_w: self.last_w } }
}
impl<'a> Player<'a> {
    pub fn new(m: &'a Model) -> Self { Player::with(m, Default::default()) }
    /// One of several players of the same model that share what they work out.
    pub fn with(m: &'a Model, kept: Arc<Kept>) -> Self { Player { m, lost: vec![], low: vec![], draws: 0, powers: 0, tw: 0.0, tr: 0.0, tp: 0.0, trail: vec![], over: None, kept } }
    pub fn start(&mut self) -> State {
        let m = self.m; let mut have = vec![0.0; m.items.len()]; for (i, v) in &m.have { have[*i] += v; }
        let u = m.uses.len();
        let mut s = State { lv: m.ladders.iter().map(|l| l.start).collect(), came: have.clone(), have, owed: vec![], late: vec![], uw: vec![0.0; u], um: vec![0.0; u], us: vec![0.0; u], uo: vec![0.0; u], grp: HashMap::new(), tutor: vec![None; m.tutors.len()], relics: None, rkey: (vec![], [u32::MAX; 8]), wk: -1, mo: -1, last_p: m.power0, last_w: 0.0 };
        let p = &m.past; let fill = |to: &mut Vec<f64>, from: &Amt| for (i, v) in from { to[*i] = *v; };
        if let Some(c) = &p.came { fill(&mut s.came, c); }
        (s.wk, s.mo) = (p.wk, p.mo); fill(&mut s.uw, &p.week); fill(&mut s.um, &p.month); fill(&mut s.us, &p.season); fill(&mut s.uo, &p.once);
        for (g, k, v) in &p.group { s.grp.insert((*g, *k), *v); } s.late = p.late.clone();
        for (i, v) in &p.tutors { if let Some(k) = m.tutors.iter().position(|t| t.0 == *i) { s.tutor[k] = Some(*v); } }
        for (rk, lv, maps, pulls) in &p.drawn { self.draw(&mut s, *rk, *lv, maps.clone(), *pulls); }
        s
    }
    /// The relics with these pulls made, from those held before.
    fn draw(&mut self, s: &mut State, rk: i32, lv: i32, maps: Vec<i64>, pulls: [u32; 8]) {
        if s.relics.is_none() || s.rkey != (maps.clone(), pulls) {
            self.trail.push((rk, lv, maps.clone(), pulls));
            let draw: Draw = (s.relics.as_ref().map_or(0, |r| r.made), rk, lv, maps.clone(), pulls);
            let had = self.kept.drawn.read().unwrap().get(&draw).cloned(); if let Some(r) = had { s.relics = Some(r); s.rkey = (maps, pulls); } else {
            self.draws += 1;
            let c0 = std::time::Instant::now(); let w = self.kept.weights.read().unwrap().get(&(rk, lv)).cloned(); let w = w.unwrap_or_else(|| { let w = Arc::new(super::strength::weights(rk as usize, lv as u32, false, &self.m.class_line)); self.kept.weights.write().unwrap().entry((rk, lv)).or_insert(w).clone() });
            self.tw += c0.elapsed().as_secs_f64(); let c0 = std::time::Instant::now(); let t = badges::tables(); let open = badges::open_pools(&maps);
            let mut p = s.relics.as_ref().map_or(vec![], |r| r.pulls.clone());
            let mut drawer = badges::Drawer::new(std::mem::take(&mut p), 10, &w);
            for b in [3usize, 2, 4, 1, 0, 7, 6, 5] { if b >= t.badges.len() { continue; } loop {
                let done: u32 = drawer.pulls.iter().filter(|x| x.0.badge == b).map(|x| x.1).sum(); let left = pulls[b].saturating_sub(done); if left == 0 { break; }
                if !drawer.pull(b, (left / 4).max(10).min(left), left.max(100), &open) { break; }
            } }
            p = drawer.pulls;
            for b in [7usize, 6, 5] { loop {
                let done: u32 = p.iter().filter(|x| x.0.badge == b).map(|x| x.1).sum(); let left = pulls[b].saturating_sub(done); if left == 0 { break; }
                let Some(spot) = badges::bought_spot(b, &p, &open) else { break }; badges::put(&mut p, spot, 1);
            } }
            p.sort();
            let new = || self.kept.ids.fetch_add(1, Relaxed) + 1;
            let made = { let mut d = self.kept.made.write().unwrap(); if d.len() > KEPT { d.clear(); } *d.entry(p.clone()).or_insert_with(new) };
            let r = { let mut d = self.kept.same.write().unwrap(); if d.len() > KEPT { d.clear(); } d.entry((made, rk, lv, maps.clone())).or_insert_with(|| Arc::new(Relics { id: new(), made, pulls: p, weight: w, maps: maps.clone(), stats: Default::default() })).clone() };
            // two threads may have drawn the same at once: the first in the store is the one all use
            let r = { let mut d = self.kept.drawn.write().unwrap(); if d.len() > KEPT { d.clear(); } d.entry(draw).or_insert(r).clone() };
            s.relics = Some(r); s.rkey = (maps, pulls); self.tr += c0.elapsed().as_secs_f64(); }
        }
    }
    /// The score of an evening (`last_w`) had these ladders stood elsewhere. `before`: the evenings of the plan up to it, for with fewer
    /// badges the relics are those of the last evening that had no more of any, and what is drawn from there.
    pub fn with_levels(&mut self, s: &State, day: i32, other: &[(usize, i32)], before: &[State]) -> f64 {
        let c1 = std::time::Instant::now(); let mut n = s.light(); SPENT[0].fetch_add(c1.elapsed().as_nanos() as u64, Relaxed); for (k, l) in other { n.lv[*k] = *l; }
        let few = |x: &State| self.m.badges.iter().flatten().all(|b| x.lv[*b] <= n.lv[*b]);
        if !few(s) { let e = before.iter().rev().find(|x| few(x)); n.relics = e.and_then(|e| e.relics.clone()); n.rkey = e.map_or((vec![], [u32::MAX; 8]), |e| e.rkey.clone()); }
        self.power(&mut n, day); n.last_w
    }
    fn power(&mut self, s: &mut State, day: i32) -> f64 {
        let m = self.m; let g = |o: Option<usize>| o.map_or(0, |i| s.lv[i]);
        let maps: Vec<i64> = m.maps.iter().filter(|(_, k)| s.lv[m.region] > *k).map(|x| x.0).collect(); let mut maps = if maps.is_empty() { vec![0] } else { maps };
        for (p, island, from) in &m.late_pools { if day >= *from && maps.contains(island) { maps.push(-p); } }
        let mut pulls = [0u32; 8]; for (k, b) in m.badges.iter().enumerate() { pulls[k] = g(*b).min(60000) as u32; }
        let (rk, lv) = (s.lv[m.rank], s.lv[m.level]);
        let c1 = std::time::Instant::now(); self.draw(s, rk, lv, maps, pulls); SPENT[3].fetch_add(c1.elapsed().as_nanos() as u64, Relaxed);
        let g = |o: Option<usize>| o.map_or(0, |i| s.lv[i]);
        let c0 = std::time::Instant::now(); let prayers = g(m.prayer) * 10;
        let tut = |i: i32| m.tutors.iter().position(|t| t.0 == i).filter(|k| s.lv[m.region] >= m.tutors[*k].1).map_or("-".to_string(), |k| s.tutor[k].unwrap_or(prayers).to_string());
        let top = m.tutors.iter().map(|t| t.0).max().unwrap_or(0);
        let class = format!("{};{};{}", m.class_start, (1..=top).map(tut).collect::<Vec<_>>().join(","), s.came[m.premium] as i64);
        // a level of slots bought one by one: (12, 2) is level 12 with two of them at 13
        let part = |o: Option<usize>| { let (l, n) = (g(o), o.map_or(1, |i| m.ladders[i].slots)); ((l / n) as u32, (l % n) as u32) };
        let core = |k: usize| part(m.core.get(k).copied().flatten()); let whole = |k: usize| core(k).0;
        let same = if day > m.again.0 { day - m.again.1 } else { day };     // the season after the last one in the tables is that one again (stand_in.py)
        let now = m.seasons.iter().position(|x| x.1 <= day && day <= x.2); let mut season = super::strength::Season::default();
        if let Some(n) = now { let l = |k: usize| part(m.season_l[n][k]); (season.player, season.gear, season.skill, season.relic, season.pet) = (l(0).0, l(1), l(2), l(3), l(4).0); }
        for (to, v) in season.past.iter_mut().zip(m.seasons.iter().enumerate().filter(|x| x.1.2 < same).map(|(k, _)| g(m.season_l[k][0]))) { *to = v as u32; }
        season.off = now.map_or(0, |n| g(m.offs[n])) as u32; season.refine = now.map_or(0, |n| g(m.refine[n])) as u32;
        for (to, o) in season.gems.iter_mut().zip(&m.sockets) { *to = g(*o) as u32; }
        season.vouchers = m.vou.map_or(s.came[m.voucher_item] as i32, |i| s.lv[i]) as u32; season.copies = g(m.copy) as u32; season.mythic = g(m.mythic) as u32;
        season.prizes = m.prizes.iter().enumerate().filter(|x| g(*x.1) > 0).map(|x| 1u64 << x.0).sum();
        for (to, x) in season.comm.iter_mut().zip(m.comm.iter().map(|(map, i)| (*map as u32, (s.came[*i] / 500.0) as u32)).filter(|x| x.1 != 0)) { *to = x; }
        let tree = |k: usize| g(m.trees.get(k).copied().flatten()) as u32;
        let q = super::fast::Question { prayers: prayers as u32, idx: whole(0) as usize, level: whole(1), gear: core(2), skill: core(3), relic: core(4), pet_lv: whole(5), aff: whole(6), class, astral: whole(8), library: whole(9), dish: whole(11),
            gacha: (g(m.pet_gacha) * 10) as u32, day: same as u32, trees: [tree(0), tree(1), tree(2)], runs: m.dungeons.iter().filter_map(|(n, i)| Some((n.parse().ok()?, s.lv[*i] as u32))).collect(), season };
        let r = s.relics.clone().unwrap(); let key = (r.id, q); let shelf = self.kept.hash.hash_one(&key) as usize % self.kept.power.len(); let had = self.kept.power[shelf].read().unwrap().get(&key).copied(); if let Some((p, w)) = had { (s.last_p, s.last_w) = (p, w); return p; }
        self.powers += 1; let q = &key.1; let relic = super::strength::relic_key_of(q.idx, q.relic, &q.season);
        let c1 = std::time::Instant::now(); let had = r.stats.read().unwrap().get(&relic).cloned();
        let st = had.unwrap_or_else(|| { let x = Arc::new(super::fast::relics(&super::strength::relic_stats(&r.pulls, &relic, &r.weight))); r.stats.write().unwrap().insert(relic, x.clone()); x }); SPENT[1].fetch_add(c1.elapsed().as_nanos() as u64, Relaxed);
        let c1 = std::time::Instant::now(); let (p, f) = super::fast::answer(q, &r.maps, &st, &m.class_line); SPENT[2].fetch_add(c1.elapsed().as_nanos() as u64, Relaxed);
        // whole numbers, as the line answers say them
        let (p, f) = (p.round_ties_even(), f.round_ties_even()); let w = m.worth.0 * p.max(1.0).ln() + if m.worth.1 > 0.0 { m.worth.1 * f.max(1.0).ln() } else { 0.0 };
        self.tp += c0.elapsed().as_secs_f64(); { let mut h = self.kept.power[shelf].write().unwrap(); if h.len() > KEPT { h.clear(); } h.insert(key, (p, w)); } (s.last_p, s.last_w) = (p, w); p
    }
    /// Is the account strong enough for `u` now: the Power it asks, unless the rank held is past it?
    fn strong(&mut self, s: &mut State, d: &mut Day, day: i32, u: &Use) -> bool { u.power <= 0.0 || (u.outrank > 0 && s.lv[self.m.rank] >= u.outrank) || self.now(s, d, day) >= u.power }
    /// Power at this moment of the day.
    fn now(&mut self, s: &mut State, d: &mut Day, day: i32) -> f64 {
        let k = (d.ver, s.came[self.m.premium], s.tutor.iter().flatten().count()); if d.pkey != k { d.pval = self.power(s, day); d.pkey = k; } d.pval
    }
    fn open(&mut self, s: &mut State, d: &mut Day, n: usize, day: i32) -> bool {
        let m = self.m; let w = d.wait[n]; if w.0 == -2 { if day < w.1 { return false; } d.wait[n] = (-1, 0); } else if w.0 >= 0 { if s.lv[w.0 as usize] < w.1 { return false; } d.wait[n] = (-1, 0); }
        let l = &m.ladders[n]; let lv = s.lv[n]; if lv as usize >= l.steps.len() { return false; }
        if l.s0 != 0 && day < l.s0 { return false; } if l.s1 != 0 && day > l.s1 { return false; }
        let st = &l.steps[lv as usize]; if day < st.day { d.wait[n] = (-2, st.day); return false; }
        for (a, b) in &st.needs { if s.lv[*a] < *b { d.wait[n] = (*a as i32, *b); return false; } }
        if l.within >= 0 && lv >= s.lv[l.within as usize] { return false; }
        for (i, v) in &st.cost { if s.have[*i] < *v - 1e-9 * v.max(1.0) { return false; } }
        if st.power > 0.0 && self.now(s, d, day) < st.power { return false; }
        true
    }
    fn take(&self, s: &mut State, d: &mut Day, n: usize) {
        let st = &self.m.ladders[n].steps[s.lv[n] as usize]; for (i, v) in &st.cost { s.have[*i] -= v; d.low[*i] = d.low[*i].min(s.have[*i]); } for (i, v) in &st.gives { s.have[*i] += v; s.came[*i] += v; } s.lv[n] += 1; d.ver += 1;
    }
    fn firsts(&mut self, s: &mut State, d: &mut Day, day: i32) { let m = self.m; loop { let mut moved = false; for n in &m.firsts { while self.open(s, d, *n, day) { self.take(s, d, *n); moved = true; } } if !moved { break; } } }
    fn flow(&self, s: &State, d: &mut Day, day: i32) {
        let m = self.m; for i in &d.touched { d.flow[*i] = 0.0; } d.touched.clear();
        let put = |i: usize, v: f64, d: &mut Day| { if v == 0.0 { return; } if d.flow[i] == 0.0 { d.touched.push(i); } d.flow[i] += v; };
        for (i, v) in &m.base { put(*i, *v, d); }
        for n in &m.flowing { let l = &m.ladders[*n]; if l.s1 != 0 && day > l.s1 { continue; } let f = l.factor.as_ref().map_or(1.0, |(b, t)| b + t.iter().map(|(k, x)| x[s.lv[*k] as usize]).sum::<f64>()); for (i, v) in &l.cum[s.lv[*n] as usize] { put(*i, v * f, d); } }
        let more: f64 = m.side.iter().map(|(n, x)| x[s.lv[*n] as usize]).sum(); let a = m.astral.map_or(0, |i| s.lv[i]) as usize;
        d.flow[m.xp] *= (1.0 + m.pact[a.min(m.pact.len() - 1)]) * (1.0 + more / (1.0 + 0.01 * m.lost[s.lv[m.region] as usize]));
        if let Some((i, p)) = m.gems { d.flow[i] *= 1.0 + m.pacts[p][a]; }
    }
    /// The day the plan wants step `k` of ladder `n`, seen from day index `t`.
    fn due(p: &Plan, n: usize, k: i32, t: usize) -> i32 { let mut t = t; while t > 0 && (p.levels[n][t - 1] + 1e-3).floor() as i32 > k { t -= 1; } t as i32 }
    /// Whose the materials are: every upgrade that is due and lacks nothing else claims what it costs.
    fn claim(&self, s: &State, d: &mut Day, day: i32, p: &Plan, t: usize, rank_goal: i32) {
        let m = self.m; if !m.own { return; }
        for c in d.claims.iter_mut() { c.clear(); }
        for (n, l) in m.ladders.iter().enumerate() {
            if l.free || !l.pool.is_empty() || (l.s0 != 0 && day < l.s0) || (l.s1 != 0 && day > l.s1) { continue; }
            let top = if n == m.rank { rank_goal } else { (p.levels[n][t] + 1e-3).floor() as i32 }.min(l.steps.len() as i32);
            for k in s.lv[n]..top {
                let st = &l.steps[k as usize];
                if day < st.day || st.needs.iter().any(|(a, b)| s.lv[*a] < *b) || (l.within >= 0 && k >= s.lv[l.within as usize]) { break; }
                let at = Self::due(p, n, k, t); for (i, v) in &st.cost { d.claims[*i].push((at, n, *v)); }
            }
        }
        for c in d.claims.iter_mut() { if c.len() > 1 { c.sort_by_key(|x| (x.0, x.1)); } }
    }
    /// What upgrades due before `at` (of the same day: of an earlier ladder than `n`) still need of item `i`.
    fn claimed(d: &Day, i: usize, at: i32, n: usize) -> f64 { d.claims.get(i).map_or(0.0, |c| c.iter().take_while(|x| (x.0, x.1) < (at, n)).map(|x| x.2).sum()) }
    /// The first due upgrade a use helps: one that lacks something the use gives. None: nothing due waits for it.
    fn helps(s: &State, d: &Day, u: &Use) -> (i32, usize) {
        let mut best = (i32::MAX, usize::MAX);
        for (i, _) in u.scaled.iter().chain(&u.flat) { let mut sum = 0.0; for x in &d.claims[*i] { if (x.0, x.1) >= best { break; } sum += x.2; if sum > s.have[*i] { best = (x.0, x.1); break; } } }
        best
    }
    /// Do what can be done of `want` times use `n`; returns how many were done.
    fn make(&mut self, s: &mut State, d: &mut Day, n: usize, want: f64, day: i32, used: &mut Option<Vec<(u32, f64)>>) -> f64 {
        let m = self.m; if want <= 1e-9 { return 0.0; }
        let mut u = &m.uses[n]; let mut made = n;
        let named = m.exact && u.versions.contains(&n) && day >= u.d0 && day <= u.d1 && !(u.ur > 0 && s.lv[m.region] >= u.ur) && !(u.uk > 0 && s.lv[m.rank] >= u.uk) && u.needs.iter().all(|(a, b)| s.lv[*a] >= *b) && self.strong(s, d, day, u);
        // not open yet, but it may be after this evening's upgrades: an older one is taken only once nothing moves any more
        if d.hold && !u.versions.is_empty() && !named && day >= u.d0 && day <= u.d1 && !(u.ur > 0 && s.lv[m.region] >= u.ur) && !(u.uk > 0 && s.lv[m.rank] >= u.uk) { return 0.0; }
        if !u.versions.is_empty() && !named { made = u.versions.iter().rev().copied().find(|v| { let v = &m.uses[*v]; v.needs.iter().all(|(a, b)| s.lv[*a] >= *b) && self.strong(s, d, day, v) }).unwrap_or(n); u = &m.uses[made]; }
        if day < u.d0 || day > u.d1 || (u.ur > 0 && s.lv[m.region] >= u.ur) || (u.uk > 0 && s.lv[m.rank] >= u.uk) || u.needs.iter().any(|(a, b)| s.lv[*a] < *b) || !self.strong(s, d, day, u) { return 0.0; }
        let mut k = wanted(want); let of = if m.own { Self::helps(s, d, u) } else { (0, 0) }; for (i, c) in &u.cost { if *c > 0.0 { k = k.min(whole((s.have[*i] - Self::claimed(d, *i, of.0, of.1)).max(0.0) / c)); } }
        if u.caps[0] > 0.0 { k = k.min((offered(u.caps[0], u.luck, day) - d.made[n]).max(0.0)); } if u.caps[1] > 0.0 { k = k.min((offered(u.caps[1], u.luck, s.wk) - s.uw[n]).max(0.0)); } if u.caps[2] > 0.0 { k = k.min((offered(u.caps[2], u.luck, s.mo) - s.um[n]).max(0.0)); }
        if u.caps[3] > 0.0 { k = k.min((offered(u.caps[3], u.luck, u.sid) - s.us[n]).max(0.0)); } if u.caps[4] > 0.0 { k = k.min((offered(u.caps[4], u.luck, 0) - s.uo[n]).max(0.0)); }
        let gk = (u.group, match u.gper { 0 => day, 1 => s.wk, 2 => s.mo, 3 => u.sid, _ => 0 });
        if u.group >= 0 && u.glim > 0.0 { k = k.min(whole((u.glim - s.grp.get(&gk).copied().unwrap_or(0.0)).max(0.0) / u.gw)); }
        if k <= 1e-9 { return 0.0; }
        for (i, c) in &u.cost { s.have[*i] -= c * k; d.low[*i] = d.low[*i].min(s.have[*i]); } let x = m.mult[s.lv[m.rank] as usize]; for (i, v) in &u.scaled { s.have[*i] += v * x * k; s.came[*i] += v * x * k; } for (i, v) in &u.flat { s.have[*i] += v * k; s.came[*i] += v * k; }
        for (p, sc, fl) in &u.pact {
            let b = k * m.pacts[*p][m.astral.map_or(0, |i| s.lv[i]) as usize]; if b == 0.0 { continue; }
            for (i, v) in sc { s.have[*i] += v * x * b; s.came[*i] += v * x * b; } for (i, v) in fl { s.have[*i] += v * b; s.came[*i] += v * b; }
        }
        d.made[n] += k; s.uw[n] += k; s.um[n] += k; s.us[n] += k; s.uo[n] += k; if u.group >= 0 { *s.grp.entry(gk).or_insert(0.0) += k * u.gw; }
        if let Some(o) = used { o.push((made as u32, k)); }
        k
    }
    /// Today's part of the plan first, then what earlier days left undone.
    fn drain(&mut self, s: &mut State, d: &mut Day, day: i32, used: &mut Option<Vec<(u32, f64)>>) -> bool {
        let mut did = false;
        for i in 0..s.owed.len() { let (n, x) = s.owed[i]; let k = self.make(s, d, n as usize, x, day, used); if k > 0.0 { s.owed[i].1 -= k; did = true; } }
        for i in 0..s.late.len() { let (n, x) = s.late[i]; let k = self.make(s, d, n as usize, x, day, used); if k > 0.0 { s.late[i].1 -= k; did = true; } }
        did
    }
    /// Gather what a rank that is due still asks for. Is anything still missing?
    fn for_rank(&mut self, s: &mut State, d: &mut Day, day: i32, goal: i32, used: &mut Option<Vec<(u32, f64)>>) -> bool {
        let m = self.m; let mut need: Amt = vec![];
        for st in m.ladders[m.rank].steps.iter().take(goal.max(0) as usize).skip(s.lv[m.rank] as usize) { for (i, v) in &st.cost { if m.rank_items.contains(i) { add(&mut need, *i, *v); } } }
        if need.iter().all(|(i, v)| s.have[*i] >= *v) { return false; }
        for (u, f) in &m.mats {
            let k = f.iter().filter_map(|(i, v)| need.iter().find(|n| n.0 == *i && n.1 > s.have[*i]).map(|n| (n.1 - s.have[*i]) / v)).fold(0.0, f64::max); if k <= 0.0 { continue; }
            let mut done = self.make(s, d, *u, (k - 1e-9).ceil(), day, used);
            for q in [&mut s.owed, &mut s.late] { if let Some(x) = q.iter_mut().find(|x| x.0 as usize == *u) { let less = done.min(x.1); if less > 0.0 { x.1 -= less; done -= less; } } }
        }
        true
    }
    fn advance(&mut self, s: &mut State, d: &mut Day, day: i32, p: &Plan, t: usize, rank_goal: i32) {
        let m = self.m;
        loop { let mut moved = false;
            for n in 0..m.ladders.len() { let l = &m.ladders[n];
                let mut top = if l.free { l.steps.len() as i32 } else if n == m.rank { rank_goal } else { (p.levels[n][t] + 1e-3).floor() as i32 };
                if !l.pool.is_empty() { top = (l.steps.len() as i32).min((l.pool.iter().map(|q| p.levels[*q][t] - if *q != n { s.lv[*q] as f64 } else { 0.0 }).sum::<f64>() + 1e-3).floor() as i32); }
                while s.lv[n] < top || (l.alone && (s.lv[n] as usize) < l.steps.len()) { if !self.open(s, d, n, day) { break; } if m.own { let st = &l.steps[s.lv[n] as usize]; let at = Self::due(p, n, s.lv[n], t); if st.cost.iter().any(|(i, v)| s.have[*i] - Self::claimed(d, *i, at, n) < *v - 1e-9 * v.max(1.0)) { break; } } self.take(s, d, n); self.claim(s, d, day, p, t, rank_goal); moved = true; }
            }
            if !moved { break; }
        }
    }
    /// One day from the evening before. Returns the Power that evening.
    pub fn day(&mut self, s: &mut State, p: &Plan, day: i32, used: &mut Option<Vec<(u32, f64)>>) -> f64 {
        let m = self.m; let t = (day - m.first) as usize; let nd = (m.last - m.first) as usize;
        let mut d = Day { hold: m.exact, low: vec![f64::INFINITY; m.items.len()], wait: vec![(-1, 0); m.ladders.len()], ver: 0, pkey: (u64::MAX, 0.0, 0), pval: 0.0, flow: vec![0.0; m.items.len()], touched: vec![], made: vec![0.0; m.uses.len()], claims: vec![vec![]; if m.own { m.items.len() } else { 0 }] };
        if t == 0 { for (u, k) in &m.past.day { d.made[*u] = *k; } }
        let rank_goal = (p.levels[m.rank][(t + 1).min(nd)] - 1e-3).ceil() as i32;
        let (wk, mo) = ((day - 1) / 7, (day - 1) / 30); if wk != s.wk { s.uw.iter_mut().for_each(|x| *x = 0.0); s.wk = wk; } if mo != s.mo { s.um.iter_mut().for_each(|x| *x = 0.0); s.mo = mo; }
        for a in &m.awards { if a.day == day { if let Some(g) = a.pays(&s.lv, m.region, m.rank, s.last_p) { for (i, v) in g { s.have[*i] += v; s.came[*i] += v; } } } }
        for (i, v) in &m.once[t] { s.have[*i] += v; s.came[*i] += v; }
        s.late.retain(|x| x.1.abs() > 1e-9); for (u, x) in std::mem::take(&mut s.owed) { if x.abs() > 1e-9 { owe(&mut s.late, u, x); } }
        // parts of one wish on several days add up to whole ones
        for (u, x) in &p.uses[t] { let mut x = *x; if let Some(l) = s.late.iter_mut().find(|l| l.0 == *u) { let part = l.1 - wanted(l.1); l.1 -= part; x += part; } owe(&mut s.owed, *u, x); }
        let (mut seen, mut missing) = (u64::MAX, true);
        for _ in 0..26 { missing = missing && self.for_rank(s, &mut d, day, rank_goal, used); self.firsts(s, &mut d, day); if d.ver != seen { seen = d.ver; missing = true; self.flow(s, &mut d, day); } for i in &d.touched { let v = d.flow[*i] * (1.0 / 26.0); s.have[*i] += v; s.came[*i] += v; } }
        self.for_rank(s, &mut d, day, rank_goal, used);
        while self.open(s, &mut d, m.rank, day) { self.take(s, &mut d, m.rank); }
        self.claim(s, &mut d, day, p, t, rank_goal);
        for _ in 0..4 { if !self.drain(s, &mut d, day, used) { break; } self.firsts(s, &mut d, day); }
        self.advance(s, &mut d, day, p, t, rank_goal);
        for old in [true, false] { for i in 0..if old { s.late.len() } else { s.owed.len() } { let (n, x) = if old { s.late[i] } else { s.owed[i] }; let u = &m.uses[n as usize];
            if x > 1e-9 && u.ur > 0 && s.lv[m.region] >= u.ur { if let Some(c) = m.roll[n as usize].iter().copied().find(|c| { let c = &m.uses[*c]; (c.ur == 0 || s.lv[m.region] < c.ur) && !c.needs.iter().any(|(a, b)| s.lv[*a] < *b) }) { if old { s.late[i].1 = 0.0; } else { s.owed[i].1 = 0.0; } owe(&mut s.owed, c as u32, x); } } } }
        // what comes back from a purchase the same evening is spent the same evening: again until nothing moves (`exact`), else once
        for turn in 0..if m.exact { 16 } else { 1 } {
        if turn == 8 { d.hold = false; }
        if s.have[m.tp] > 1e-9 { for &n in &m.tpbands { let left = s.have[m.tp]; if left <= 1e-9 { break; } let u = &m.uses[n]; let mut k = left; if u.caps[2] > 0.0 { k = k.min((u.caps[2] - s.um[n]).max(0.0)); }
            if k > 1e-9 { for (i, c) in &u.cost { s.have[*i] -= c * k; } for (i, v) in &u.flat { s.have[*i] += v * k; s.came[*i] += v * k; } s.um[n] += k; if let Some(o) = used { o.push((n as u32, k)); } } } }
        for (i, us) in &m.counted { let left = s.have[*i]; if left <= 1e-6 { continue; } let mut best: Option<usize> = None;
            for &n in us { let u = &m.uses[n]; if day < u.d0 || day > u.d1 || (u.ur > 0 && s.lv[m.region] >= u.ur) || u.needs.iter().any(|(a, b)| s.lv[*a] < *b) { continue; } if best.is_none_or(|b| u.ur > 0 && m.uses[b].ur == 0) { best = Some(n); } }
            if let Some(n) = best { let u = &m.uses[n]; for (i, c) in &u.cost { s.have[*i] -= c * left; } let x = m.mult[s.lv[m.rank] as usize]; for (i, v) in &u.scaled { s.have[*i] += v * x * left; s.came[*i] += v * x * left; } for (i, v) in &u.flat { s.have[*i] += v * left; s.came[*i] += v * left; } } }
        let mut any = false; for _ in 0..4 { if self.drain(s, &mut d, day, used) { any = true; self.firsts(s, &mut d, day); } else { break; } }
        let before = d.ver; if any || m.exact { self.advance(s, &mut d, day, p, t, rank_goal); } if !any && d.ver == before { if d.hold { d.hold = false; continue; } break; }
        }
        self.over = m.uses.iter().zip(&d.made).position(|(u, k)| u.caps[0] > 0.0 && *k > u.caps[0].ceil() + 1e-6);
        self.low.clear(); for (i, x) in d.low.iter().enumerate() { if x.is_finite() { self.low.push((i, *x)); } }
        self.lost.clear(); for (i, c) in &m.hold { let c = c[s.lv[m.rank] as usize]; if s.have[*i] > c { self.lost.push((*i, s.have[*i] - c)); s.have[*i] = c; } }
        let pr = m.prayer.map_or(0, |i| s.lv[i]) * 10; for (k, x) in m.tutors.iter().enumerate() { if s.lv[m.region] >= x.1 && s.tutor[k].is_none() { s.tutor[k] = Some(pr); } }
        self.power(s, day)
    }
}
/// Everything a plan really does, day by day, as the callers of year_calc/frame.py `play` read it: Power, levels, stocks, what has
/// come so far, relic draws and uses of every day; what was thrown away in all; and for the evenings in `snaps` all that a plan going
/// on from there needs. Stocks and levels are given where they changed. `check`: no stock below zero, no gate crossed, no limit passed.
pub fn run(m: &Model, p: &Plan, stop: i32, snaps: &[i32], check: bool) -> Result<String, String> {
    use std::fmt::Write;
    fn amounts(out: &mut String, x: impl Iterator<Item = (usize, f64)>) { out.push('['); let mut first = true; for (i, v) in x { if !first { out.push(','); } first = false; let _ = write!(out, "[{i},{v}]"); } out.push(']'); }
    let mut pl = Player::new(m); let mut s = pl.start(); pl.trail.clear(); let mut out = String::from("{\"days\":["); let mut states = String::new(); let mut lost = vec![0.0; m.items.len()];
    let (mut have, mut came, mut lv) = (vec![f64::NAN; m.items.len()], vec![f64::NAN; m.items.len()], s.lv.clone());
    for day in m.first..=m.last.min(stop) {
        let mut used = Some(vec![]); let power = pl.day(&mut s, p, day, &mut used); for (i, v) in &pl.lost { lost[*i] += v; }
        if check { verify(m, &pl, &s, &lv, day)?; }
        if day > m.first { out.push(','); }
        let _ = write!(out, "[{day},{power},"); amounts(&mut out, s.lv.iter().enumerate().filter(|(n, v)| day == m.first || **v != lv[*n]).map(|(n, v)| (n, *v as f64)));
        for (now, was) in [(&s.have, &mut have), (&s.came, &mut came)] { out.push(','); amounts(&mut out, now.iter().copied().enumerate().filter(|(i, v)| *v != was[*i])); was.clone_from(now); }
        out.push(','); amounts(&mut out, used.unwrap().into_iter().map(|(u, k)| (u as usize, k)));
        out.push(','); amounts(&mut out, s.tutor.iter().enumerate().filter_map(|(k, x)| x.map(|x| (m.tutors[k].0 as usize, x as f64))));
        out.push_str(",["); for (k, (rk, l, maps, pulls)) in pl.trail.drain(..).enumerate() { if k > 0 { out.push(','); } let _ = write!(out, "[{rk},{l},{maps:?},{pulls:?}]"); } let _ = write!(out, "],{}]", s.last_w);
        lv.clone_from(&s.lv);
        if snaps.contains(&day) {
            if !states.is_empty() { states.push(','); }
            let _ = write!(states, "\"{day}\":{{\"wk\":{},\"mo\":{},\"late\":", s.wk, s.mo); amounts(&mut states, s.late.iter().map(|x| (x.0 as usize, x.1))); states.push_str(",\"owed\":"); amounts(&mut states, s.owed.iter().map(|x| (x.0 as usize, x.1)));
            for (k, x) in [("w", &s.uw), ("m", &s.um), ("s", &s.us), ("o", &s.uo)] { let _ = write!(states, ",\"{k}\":"); amounts(&mut states, x.iter().copied().enumerate().filter(|x| x.1 != 0.0)); }
            let mut g: Vec<_> = s.grp.iter().map(|(k, v)| (k.0, k.1, *v)).collect(); g.sort_by_key(|x| (x.0, x.1)); states.push_str(",\"g\":["); for (k, x) in g.iter().enumerate() { if k > 0 { states.push(','); } let _ = write!(states, "[{},{},{}]", x.0, x.1, x.2); } states.push_str("]}");
        }
    }
    out.push_str("],\"lost\":"); amounts(&mut out, lost.into_iter().enumerate().filter(|x| x.1 != 0.0)); let _ = write!(out, ",\"states\":{{{states}}}}}"); Ok(out)
}
/// The rules once more, apart from the playback itself. `was`: the levels of the evening before.
fn verify(m: &Model, pl: &Player, s: &State, was: &[i32], day: i32) -> Result<(), String> {
    for (i, v) in s.have.iter().enumerate() { if *v < -1e-6 * v.abs().max(1.0) { return Err(format!("day {day}: {} at {v}", m.items[i])); } }
    for (n, l) in m.ladders.iter().enumerate() {
        for st in &l.steps[was[n].min(s.lv[n]) as usize..s.lv[n] as usize] { if st.day > day || st.needs.iter().any(|(a, b)| s.lv[*a] < *b) { return Err(format!("day {day}: {} {} past a gate", l.name, s.lv[n])); } }
        if l.within >= 0 && s.lv[n] > s.lv[l.within as usize].max(l.start) { return Err(format!("day {day}: {} above {}", l.name, m.ladders[l.within as usize].name)); }
    }
    if let Some(u) = pl.over { return Err(format!("day {day}: {} exceeded daily cap", m.uses[u].name)); }
    for (k, x, what) in [(1, &s.uw, "weekly"), (2, &s.um, "monthly"), (4, &s.uo, "lifetime")] { for (u, v) in m.uses.iter().zip(x) { if u.caps[k] > 0.0 && *v > u.caps[k].ceil() + 1e-6 { return Err(format!("day {day}: {} exceeded {what} cap", u.name)); } } }
    Ok(())
}
