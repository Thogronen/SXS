//! Daily tasks, commissions, event rewards and the Goddess Prayer.
use crate::account::Season;
use crate::economy::pycmp;
use crate::val::{pysum, OMap, Val};
use crate::world::*;
use crate::{arr, obj};
use std::collections::{BTreeMap, HashMap};

/// (item, expected count) of one draw of every listed reward rule
pub(crate) fn rule_items<'a>(w: &'a World, rid: &Val) -> Vec<(i64, f64)> {
    let Some((ids, weights, counts)) = w.reward_rules.get(&rid.i()) else { return Vec::new() };
    let total = pysum(weights.arr());
    let total = if total.truthy() { total.f() } else { 1.0 };
    let mut out = Vec::new();
    for (k, iid) in ids.arr().iter().enumerate() {
        if iid.i() > 0 && k < counts.arr().len() {
            let p = if k < weights.arr().len() { weights.at(k).f() / total } else { 1.0 };
            out.push((iid.i(), p * counts.at(k).f()));
        }
    }
    out
}

/// What the daily tasks pay, with the level or region that opens each.
pub fn daily_tasks(w: &World) -> Val {
    Val::Arr(tasks_of(w, "Daily").into_iter().map(|(_, level, region, items)| obj! {"level" => level, "region" => region, "items" => items}).collect())
}

/// The weekly tasks, in the daily tasks' layout with the first server day their season gate allows.
pub fn weekly_tasks(w: &World, seasons: &[Season]) -> Val {
    let conditions = w.d.t("TbConditionInfo");
    let rows = tasks_of(w, "Weekly").into_iter().map(|(gates, mut level, region, items)| {
        let mut day = 1i64;
        for id in gates.arr() {
            let c = or_json(conditions.one("ClassId", id.i()).get("Condition"), "{}");
            if c.has("Level") && c.get("Level").i() > level.i() {
                level = c.get("Level").clone();
            }
            if c.has("Season") {
                // A: season n starts with the first rank era the season tables put in it
                let first = seasons.iter().filter(|s| s.season >= c.get("Season").i()).filter_map(|s| w.era_start.get(&s.rank).copied()).min();
                day = day.max(first.unwrap_or(i64::from(u32::MAX)));
            }
            // a region gate that shuts out named servers only; this account's server is not one of them
            assert!(!c.has("RegionCodes") || c.get("Not").truthy(), "weekly task gate {} opens on named servers only", id.i());
            assert!(c.obj().iter().all(|(k, _)| ["Level", "Op", "Season", "Days", "SpecificSeason", "AdaptSeasonDaysScale", "RegionCodes", "Not", "Jumpable"].contains(&k.as_str())),
                "weekly task gate {} has a kind the planner does not read", id.i());
        }
        obj! {"level" => level, "region" => region, "items" => items, "day" => day}
    });
    Val::Arr(rows.collect())
}

/// Per task of one type: its gate ids, level, region and expected rewards.
fn tasks_of(w: &World, kind: &str) -> Vec<(Val, Val, Val, Vec<Val>)> {
    let tasks = w.d.t("TbTaskInfo");
    let mut rows: Vec<&Val> = tasks.rows.iter().filter(|r| r.get("TaskType").s() == kind).collect();
    rows.sort_by_key(|r| r.get("ClassId").i());
    rows.iter()
        .map(|r| {
            let mut items: BTreeMap<i64, f64> = BTreeMap::new();
            for (k, v) in r.get("Reward").obj() {
                *items.entry(k.parse().unwrap()).or_insert(0.0) += v.f();
            }
            for rid in r.get("RewardRuleId").arr() {
                for (iid, n) in rule_items(w, rid) {
                    *items.entry(iid).or_insert(0.0) += n;
                }
            }
            items.remove(&52); // Contribution Point is guild activity, not a held resource
            let c = or_json(r.get("AcquestCondition"), "{}");
            let level = if c.has("Level") { c.get("Level").clone() } else { Val::Int(10) };
            let region = if c.has("MapClassId") { arr![c.get("MapClassId"), c.get("Region")] } else { Val::Arr(vec![]) };
            let items: Vec<Val> = items.iter().map(|(k, v)| arr![*k, *v]).collect();
            let gates = if c.has("Ids") { c.get("Ids").clone() } else { Val::Arr(vec![]) };
            (gates, level, region, items)
        })
        .collect()
}

pub fn commissions(w: &World) -> Val {
    let settings = w.d.t("TbGameSettings");
    let weights = settings.rows[0].get("TaskSettings").get("DelegateTaskRefreshWeights");
    let weight: HashMap<i64, Val> = weights.obj().iter().map(|(k, v)| (k.parse().unwrap(), v.clone())).collect();
    let mut groups: BTreeMap<i64, Vec<(Val, Val)>> = BTreeMap::new();
    for r in &w.d.t("TbTaskInfo").rows {
        if r.get("TaskType").s() == "Delegate" {
            groups.entry(r.get("GroupId").i()).or_default().push((r.get("RewardRuleId").clone(), or_json(r.get("NpcFriendshipReward"), "{}")));
        }
    }
    let names: HashMap<i64, String> = w.d.csv("data/affinity_partners.csv").iter().map(|r| (r.get("id").i(), r.get("name").s().to_string())).collect();
    let commission_maps = &w.maps[1..]; // group n of a hundred belongs to the n-th island after the start
    let mut out = Vec::new();
    for (gid, rows) in groups {
        let at = gid.rem_euclid(100) as usize;
        if at >= commission_maps.len() {
            continue; // version 173 added groups for a map the planner does not model yet
        }
        let n = rows.len() as f64;
        let mut items: BTreeMap<i64, f64> = BTreeMap::new();
        let mut affinity = 0.0;
        // the affection goes to the Companion the commission is for: {Companion: points of an average commission}
        let mut to: BTreeMap<String, f64> = BTreeMap::new();
        for (rr, fr) in &rows {
            affinity += pysum(fr.values()).f() / n;
            for (id, v) in fr.obj() {
                let id: i64 = id.parse().unwrap();
                *to.entry(names.get(&id).unwrap_or_else(|| panic!("a commission is for Companion {id}, who is not in data/affinity_partners.csv")).clone()).or_insert(0.0) += v.f() / n;
            }
            for rid in rr.arr() {
                for (iid, got) in rule_items(w, rid) {
                    *items.entry(iid).or_insert(0.0) += got / n;
                }
            }
        }
        let items: Vec<Val> = items.iter().map(|(k, v)| arr![*k, *v]).collect();
        let mut row = obj! {"group" => gid, "map" => commission_maps[at], "weight" => weight.get(&gid).cloned().unwrap_or(Val::Int(0)),
            "affinity" => affinity, "items" => items};
        if !w.parity {
            let Val::Obj(o) = &mut row else { unreachable!() };
            o.push(("partners".into(), Val::Arr(to.into_iter().map(|(k, v)| arr![Val::Str(k), v]).collect())));
        }
        out.push(row);
    }
    Val::Arr(out)
}

#[derive(Default)]
struct Claims(BTreeMap<(i64, i64), BTreeMap<i64, f64>>);

impl Claims {
    fn add<'a>(&mut self, season: i64, day: i64, items: impl IntoIterator<Item = (&'a String, f64)>, scale: f64) {
        for (k, v) in items {
            *self.0.entry((season, day)).or_default().entry(k.parse().unwrap()).or_insert(0.0) += v * scale;
        }
    }
    fn add_obj(&mut self, season: i64, day: i64, items: &Val) {
        self.add(season, day, items.obj().iter().map(|(k, v)| (k, v.f())), 1.0);
    }
}

/// The server's day 1: `--opened yyyy-mm-dd`. Without it, A: the user's server (facts PL036). Not in the tables, nor is the region.
pub(crate) static OPENED: std::sync::OnceLock<(i64, i64, i64)> = std::sync::OnceLock::new();
/// `--dated none` or ids (209,226): only these holiday events. Without it every one that falls on this server.
pub(crate) static DATED: std::sync::OnceLock<Vec<i64>> = std::sync::OnceLock::new();
pub(crate) fn server_day_1() -> i64 {
    let (y, m, d) = *OPENED.get_or_init(|| (2026, 12, 12));
    civil(y, m, d)
}
pub(crate) const SERVER_REGION: &str = "US";

/// Days from 1970-01-01 to a calendar date.
pub(crate) fn civil(y: i64, m: i64, d: i64) -> i64 {
    let y = if m <= 2 { y - 1 } else { y };
    let (era, yoe) = (y.div_euclid(400), y.rem_euclid(400));
    let doy = (153 * ((m + 9) % 12) + 2) / 5 + d - 1;
    era * 146097 + yoe * 365 + yoe / 4 - yoe / 100 + doy - 719468
}

/// One part of a dated event: its activity id, kind, first server day and length.
pub(crate) struct Part {
    pub(crate) id: i64,
    pub(crate) kind: String,
    pub(crate) day0: i64,
    pub(crate) days: i64,
}

/// The server day a dated activity opens (T: TbRegionReleaseTimeInfo), if this region has a date for it.
pub(crate) fn server_day(w: &World, group: i64) -> Option<i64> {
    let times = w.d.t("TbRegionReleaseTimeInfo");
    let row = times
        .rows
        .iter()
        .find(|r| r.get("GroupId").i() == group && r.get("Region").key() == SERVER_REGION && r.get("ReleaseType").key() == "OpenTest")?;
    let mut text = String::new();
    crate::val::write(row.get("Date"), &mut text);
    let n: Vec<i64> = text.split(|c: char| !c.is_ascii_digit()).filter(|x| !x.is_empty()).take(3).map(|x| x.parse().unwrap()).collect();
    assert!(n.len() == 3 && n[0] >= 2000, "unreadable date {text}");
    Some(civil(n[0], n[1], n[2]) - server_day_1() + 1)
}

/// Is a condition (T: TbConditionInfo) that names servers or releases met on this server? Conditions made of others (`Ids`):
/// data/entities/composite_types.json says which ask for one of them; the others ask for all.
/// 999999999 is the tables' "never".
pub(crate) fn open_here(w: &World, id: i64) -> bool {
    if id <= 0 || w.parity { return true; }
    met_here(w, id).unwrap_or_else(|| panic!("condition {id} of an activity depends on something the planner does not know"))
}

/// None: not known here (the server's number). A: the server is an ordinary one (`DomainType` Normal), not a themed one.
fn met_here(w: &World, id: i64) -> Option<bool> {
    if id == 999_999_999 { return Some(false); }
    let c = or_json(w.d.t("TbConditionInfo").one("ClassId", id).get("Condition"), "{}");
    let has = |k: &str, x: &str| c.get(k).arr().iter().any(|v| v.s() == x);
    let yes = if c.has("RegionCodes") { Some(has("RegionCodes", SERVER_REGION)) }
        else if c.has("ReleaseTypes") { Some(has("ReleaseTypes", "OpenTest")) }
        else if c.has("DomainType") { Some(c.get("DomainType").s() == "Normal") }
        else if c.has("PlanesId") { None }
        else if c.has("Ids") {
            let any = w.d.json("data/entities/composite_types.json").get(&id.to_string()).s() == "Or";
            let parts: Vec<Option<bool>> = c.get("Ids").arr().iter().map(|x| met_here(w, x.i())).collect();
            // one part can settle it: a met one of "any", an unmet one of "all"
            if parts.contains(&Some(any)) { Some(any) } else if parts.contains(&None) { None } else { Some(!any) }
        } else { panic!("condition {id} of an activity has a kind the planner does not read") };
    yes.map(|y| y != c.get("Not").truthy())
}

/// Every dated event that opens on this server, with its parts (T: TbActivityInfo). A new event in a patch is picked
/// up by itself. Events whose date is before the server opened never run here.
pub(crate) fn dated_events(w: &World) -> Vec<(Part, Vec<Part>)> {
    let activity = w.d.t("TbActivityInfo");
    let part = |r: &Val| {
        if !open_here(w, r.get("OpenConditionId").i()) { return None; }
        let group = r.get("FixedStartDateGroupId").i();
        let day0 = if group > 0 { server_day(w, group)? } else { return None };
        Some(Part { id: r.get("Id").i(), kind: r.get("ActivityType").s().to_string(), day0, days: (r.get("Duration").i() + 23) / 24 })
    };
    let mut out = Vec::new();
    for r in activity.rows.iter().filter(|r| r.get("ActivityType").s() == "LinkageActivity" && r.get("Id").i() >= 200) {
        let Some(event) = part(r) else { continue };
        if event.day0 < 1 {
            continue;
        }
        let parts = activity
            .rows
            .iter()
            .filter(|p| p.get("FunctionType").key() == "LinkageActivity" && p.get("FunctionKey0").i() == event.id)
            .filter_map(part)
            .collect();
        out.push((event, parts));
    }
    // a new event laid out differently must not be missed either
    for r in activity.rows.iter().filter(|r| r.get("Id").i() >= 200) {
        let Some(p) = part(r).filter(|p| p.day0 >= 1) else { continue };
        let known = out.iter().any(|(_, parts): &(Part, Vec<Part>)| parts.iter().any(|x| x.id == p.id && x.kind == p.kind));
        assert!(known || ["AdvertActivity", "AppearanceGift"].contains(&p.kind.as_str()), "dated activity {} ({}) belongs to no event the planner counts", p.id, p.kind);
    }
    out.sort_by_key(|e| e.0.day0);
    out
}

/// The boxes one ticket opens (T: TbSpecialGachaInfo): per prize group the chance a draw, the draw by which it comes at the
/// latest (0: never sure) and its prizes as (share of the group, items); how many of the first group's prizes may be picked.
struct Box {
    ticket: i64,
    groups: Vec<(f64, i64, Vec<(f64, Vec<(i64, f64)>)>)>,
    big: usize,
    big_id: i64,
    picks: f64,
}

fn read_box(w: &World, id: i64, picks: f64) -> Box {
    let gacha = w.d.t("TbSpecialGachaInfo");
    let r = gacha.rows.iter().find(|r| r.get("GachaId").i() == id).unwrap_or_else(|| panic!("no box {id}"));
    let ticket: i64 = r.get("Cost").obj().iter().next().unwrap().0.parse().unwrap();
    let groups = w.d.t("TbSpecialGachaAwardGroupInfo");
    let (odds, total) = (r.get("Weight"), pysum(r.get("Weight").arr()).f());
    let (sure, big) = (r.get("HardGuaranteeds").arr(), r.get("BigAwardGroupId").i());
    let ids = r.get("AwardGroups").arr();
    let list = ids.iter().enumerate().map(|(g, gid)| {
        let group = groups.first("GachaAwardGroupId", gid).unwrap_or_else(|| panic!("no award group {}", gid.i()));
        let inside = pysum(group.get("Weight").arr()).f();
        let prizes = group.get("Awards").arr().iter().enumerate()
            .map(|(k, rid)| (group.get("Weight").at(k).f() / inside, rule_items(w, rid).into_iter().collect())).collect();
        (odds.at(g).f() / total, sure.get(g).map_or(0, |x| x.i()), prizes)
    }).collect();
    Box { ticket, groups: list, big: ids.iter().position(|x| x.i() == big).unwrap_or(0), big_id: big, picks }
}

/// Our own item numbers for a prize still to be picked: this plus its prize group.
const PRIZE_CHEST: i64 = 90_000_000;

/// The prize groups an event gacha lets you pick from (T: TbActivitySpecialGachaInfo.CanOptionAwardGroupId), as chests with a choice.
pub fn prize_chests(w: &World) -> Vec<(i64, Val)> {
    let groups = w.d.t("TbSpecialGachaAwardGroupInfo");
    let ids: std::collections::BTreeSet<i64> = w.d.t("TbActivitySpecialGachaInfo").rows.iter().flat_map(|r| r.get("CanOptionAwardGroupId").arr().iter().map(|x| x.i())).collect();
    ids.into_iter().filter_map(|id| groups.first("GachaAwardGroupId", &Val::Int(id)).map(|g| (id, g))).map(|(id, g)| {
        let choose: Vec<Val> = g.get("Awards").arr().iter()
            .map(|r| Val::Obj(rule_items(w, r).into_iter().map(|(i, n)| (i.to_string(), Val::Float(n))).collect())).collect();
        (PRIZE_CHEST + id, crate::obj! {"give" => Val::Obj(vec![]), "choose" => choose, "picks" => 1i64})
    }).collect()
}

/// What of those prizes is counted for itself: a relic as [item], a journal that brings its Companion as [item, Companion, stat
/// curve, liked gift] (T: TbNpcInfo.CanMeetCondition asks one journal).
pub fn prizes(w: &World) -> Val {
    let mut items: Vec<i64> = prize_chests(w).iter().flat_map(|c| c.1.get("choose").arr().iter().flat_map(|o| o.obj().iter().map(|x| x.0.parse::<i64>().unwrap())).collect::<Vec<_>>()).collect();
    items.sort();
    items.dedup();
    let npcs = w.d.t("TbNpcInfo");
    Val::Arr(items.into_iter().filter_map(|i| {
        if w.items.get(&i).is_some_and(|x| x.kind.s() == "Treasure") { return Some(Val::Arr(vec![Val::Int(i)])); }
        let npc = npcs.rows.iter().find(|r| { let c = r.get("CanMeetCondition"); c.get("ClassId").i() == i && c.get("Count").i() == 1 && r.get("LevelPropId").i() > 0 })?;
        Some(Val::Arr(vec![Val::Int(i), Val::Str(format!("prize {i}")), npc.get("LevelPropId").clone()]))
    }).collect())
}

/// An item's quality as the game ranks it (T: what a relic of that quality is worth to a companion, TbGameSettings).
fn quality_place(w: &World, item: i64) -> i64 {
    w.items.get(&item).map_or(0, |x| w.d.t("TbGameSettings").rows[0].get("TreasureNpcFriendshipQuality").get(&x.quality.key()).i())
}

/// How often a prize of `p` a draw comes in `n` draws when it is sure by the `sure`th draw without one.
fn hits(p: f64, sure: i64, n: i64) -> f64 {
    if sure <= 0 { return p * n as f64; }
    let mut dry = vec![0.0; sure as usize];     // chance of so many draws without one
    dry[0] = 1.0;
    let mut out = 0.0;
    for _ in 0..n {
        let hit: f64 = dry.iter().enumerate().map(|(k, x)| if k as i64 + 1 >= sure { *x } else { x * p }).sum();
        for k in (1..dry.len()).rev() { dry[k] = dry[k - 1] * (1.0 - p); }
        dry[0] = hit;
        out += hit;
    }
    out
}

impl Box {
    /// Expected items of `n` draws. A picked prize that is sure comes as a chest with that choice (`prize_chests`), which the plan
    /// opens for what adds the most. A: one that is not sure is the one of the highest quality (T: item quality; the same: the first).
    fn open(&self, w: &World, n: i64) -> Vec<(i64, f64)> {
        let mut times: Vec<f64> = self.groups.iter().map(|g| if g.1 > 0 { hits(g.0, g.1, n) } else { 0.0 }).collect();
        let left = (n as f64 - times.iter().sum::<f64>()).max(0.0);
        let common: f64 = self.groups.iter().filter(|g| g.1 <= 0).map(|g| g.0).sum();
        for (t, g) in times.iter_mut().zip(&self.groups) { if g.1 <= 0 && common > 0.0 { *t = left * g.0 / common; } }
        let mut out = Vec::new();
        for (k, (g, t)) in self.groups.iter().zip(&times).enumerate() {
            let sure = if k == self.big && g.2.len() > 1 { (t + 1e-9).min(self.picks).floor() } else { 0.0 };
            if sure > 0.0 { out.push((PRIZE_CHEST + self.big_id, sure)); }
            let picked = if k == self.big { t.min(self.picks) } else { 0.0 };
            if picked > sure {
                let worth = |x: &Vec<(i64, f64)>| x.iter().map(|y| quality_place(w, y.0)).max().unwrap_or(0);
                let best = g.2.iter().map(|x| worth(&x.1)).max().unwrap();
                let it = g.2.iter().find(|x| worth(&x.1) == best).unwrap();
                out.extend(it.1.iter().map(|&(i, c)| (i, c * (picked - sure))));
            }
            for (share, items) in &g.2 { out.extend(items.iter().map(|&(i, c)| (i, c * share * (t - picked)))); }
        }
        out
    }
}

/// A pass's free track over `days` days (T: TbBattlePassInfo, TbBattlePassLevelInfo; its tasks' points). A: every
/// task is done, one-off points spread over the pass. The paid track is not counted.
fn free_pass(w: &World, claims: &mut Claims, season: i64, day0: i64, days: i64, id: i64) {
    let (passes, levels, tasks) = (w.d.t("TbBattlePassInfo"), w.d.t("TbBattlePassLevelInfo"), w.d.t("TbTaskInfo"));
    let Some(row) = passes.first("Id", &Val::Int(id)) else { return };
    let need = w.level_exp(row.get("ExpCfgId").i());
    let ts: Vec<(String, Val)> = row.get("Tasks").arr().iter().filter_map(|t| tasks.first("ClassId", t)).map(|r| {
        let rt = r.get("RefreshType");
        (if rt.truthy() { rt.key() } else { "None".into() }, or_json(r.get("Reward"), "{}"))
    }).collect();
    let xp_item = row.get("ExpItemId").key();
    let per = |kind: &str| -> f64 {
        pysum(ts.iter().filter(|t| t.0 == kind).map(|t| if t.1.has(&xp_item) { t.1.get(&xp_item) } else { &Val::Int(0) })).f()
    };
    let (daily, weekly, once) = (per("Daily"), per("Weekly"), per("None"));
    let mut got = 0i64;
    for day in 1..=days {
        let xp = daily * day as f64 + weekly * (day + 6).div_euclid(7) as f64 + once * day as f64 / days as f64;
        let level = need.arr().iter().enumerate().filter(|(_, v)| v.f() <= xp).map(|(lv, _)| lv as i64).max().unwrap_or(0);
        for r in levels.by("Id", &Val::Int(id)) {
            let lv = r.get("Level").i();
            if lv > got && lv <= level {
                for rid in r.get("NormalReward").arr() {
                    // pass rewards are reward-rule numbers; a repeated item keeps its last amount
                    let mut m: BTreeMap<String, f64> = BTreeMap::new();
                    for (iid, n) in rule_items(w, rid) {
                        m.insert(iid.to_string(), n);
                    }
                    claims.add(season, day0 + day - 1, m.iter().map(|(k, v)| (k, *v)), 1.0);
                }
            }
        }
        got = got.max(level);
    }
}

/// What one dated event gives for free: sign-ins, daily and one-off tasks, story and fight stages, the bosses, the party
/// game, its shop and the boxes. A: every task done, every stage and boss difficulty won, the daily fights fought every
/// day, the party game played to its cap, and everything spent on the last day. Not counted (no fixed amount in the
/// tables, or paid): home visits, mini games, map pickups, the pass's paid track, score steps and rank rewards.
fn dated_event(w: &World, claims: &mut Claims, event: &Part, parts: &[Part]) {
    let rows = |table: &str, id: i64| -> Vec<Val> {
        w.d.t(table).rows.iter().filter(|r| r.get("ActivityId").i() == id).cloned().collect()
    };
    let sign = w.d.t("TbActivitySignDaysInfo");
    let tasks = w.d.t("TbTaskInfo");
    let mut boxes: Vec<Box> = Vec::new();
    for p in parts {
        let mut add = |day: i64, item: i64, n: f64| *claims.0.entry((0, day)).or_default().entry(item).or_insert(0.0) += n;
        match p.kind.as_str() {
            "ActivitySign" => {
                for r in sign.by("Id", &Val::Int(p.id)) {
                    for (k, v) in r.get("Rewards").obj() {
                        add(p.day0 + r.get("Days").i() - 1, k.parse().unwrap(), v.f());
                    }
                }
            }
            "ActivityTask" => {
                for row in rows("TbActivityTaskInfo", p.id) {
                    for t in row.get("Tasks").arr() {
                        let Some(r) = tasks.first("ClassId", t) else { continue };
                        let daily = r.get("RefreshType").key() == "Daily";
                        for (k, v) in r.get("Reward").obj() {
                            for d in 0..if daily { p.days } else { 1 } {
                                add(p.day0 + d, k.parse().unwrap(), v.f());
                            }
                        }
                    }
                }
            }
            "ActivityFestivalStage" => {
                for r in rows("TbActivityFestivalStageInfo", p.id) {
                    for (k, v) in r.get("Reward").obj() {
                        add(p.day0 + r.get("UnlockHours").i() / 24, k.parse().unwrap(), v.f());
                    }
                }
            }
            "ActivityDomainBoss" | "ActivityRandomBoss" | "DifficultyChallenge" => {
                let (table, key) = match p.kind.as_str() {
                    "ActivityDomainBoss" => ("TbActivityDomainBossInfo", "DailyChallengeAwardDict"),
                    "ActivityRandomBoss" => ("TbActivityRandomBossInfo", "DailyChallengeAwardDict"),
                    _ => ("TbActivityDifficultyChallengeInfo", "DailyAward"),
                };
                for row in rows(table, p.id) {
                    for (k, v) in row.get(key).obj() {
                        for d in 0..p.days {
                            add(p.day0 + d, k.parse().unwrap(), v.f());
                        }
                    }
                }
                if p.kind == "ActivityDomainBoss" {
                    for r in rows("TbActivityDomainBossDifficultyInfo", p.id) {
                        for rid in r.get("AwardRuleIds").arr() {
                            for (i, n) in rule_items(w, rid) {
                                add(p.day0, i, n);
                            }
                        }
                    }
                }
            }
            // the party game's cap is a total that rises over the event
            "ActivityGame" => {
                for r in rows("TbActivityAwardLimitInfo", p.id).iter().filter(|r| r.get("ActivityType").key() == "ActivityGame") {
                    let (items, limits) = (r.get("ItemIds"), r.get("Limits"));
                    add(p.day0, items.at(0).i(), limits.at(limits.arr().len() - 1).f());
                }
            }
            "ActivityGacha" => {
                for r in rows("TbActivitySpecialGachaInfo", p.id) {
                    for (k, g) in r.get("GachaIds").arr().iter().enumerate() {
                        // below zero: a pick every time
                        let picks = r.get("OptionAwardTimes").arr().get(k).map_or(0.0, |x| if x.i() < 0 { f64::INFINITY } else { x.f() });
                        let b = read_box(w, g.i(), picks);
                        // A: boxes that take the same ticket share their common pool
                        if !boxes.iter().any(|x| x.ticket == b.ticket) {
                            boxes.push(b);
                        }
                    }
                }
            }
            "BattlePass" => free_pass(w, claims, 0, p.day0, p.days, p.id),
            // no fixed free amount in the tables, paid, or handled below
            "LinkageActivity" | "ActivityFestivalShop" | "ActivityMap" | "ActivityHomeVisit" | "FestivalMinigame"
            | "LinkagePuzzleTask" | "ActivityPayGift" | "LinkagePayGift" | "ThirdPartyPayPopup" | "AppearanceGift" => {}
            new => panic!(
                "event {} has a kind the planner has never seen: {new} (activity {}). Count its free rewards in dated_event, or add it to the not-counted list",
                event.id, p.id
            ),
        }
    }

    // everything handed out in the event's own currencies is spent on the last day
    let shop = rows("TbActivityFestivalShopInfo", event.id).first().map(|r| (r.get("ShopId").i(), r.get("ItemId").i()));
    let spent: Vec<i64> = boxes.iter().map(|b| b.ticket).chain(shop.map(|s| s.1)).collect();
    let mut held: BTreeMap<i64, f64> = BTreeMap::new();
    for (key, items) in claims.0.iter_mut() {
        if key.0 == 0 && key.1 >= event.day0 && key.1 < event.day0 + event.days {
            for &c in &spent {
                if let Some(n) = items.remove(&c) {
                    *held.entry(c).or_insert(0.0) += n;
                }
            }
        }
    }
    let last = event.day0 + event.days - 1;
    if let Some((shop, coin)) = shop {
        let goods = w.d.t("TbShopGoodsInfo");
        let shops = w.d.t("TbShopInfo");
        let listed = shops.first("Id", &Val::Int(shop)).unwrap_or_else(|| panic!("no shop {shop}")).get("FixedGoodsList");
        let mut money = held.remove(&coin).unwrap_or(0.0);
        let mut rest = None;
        // A: bought in the shop's own order when the free currency does not cover all of it
        for g in listed.arr() {
            let r = goods.first("Id", g).unwrap_or_else(|| panic!("no goods {}", g.i()));
            let (item, count, price, stock) = (r.get("ItemId").i(), r.get("Count").f(), r.get("OriginalPrice").f(), r.get("Inventory").f());
            if stock < 0.0 {
                rest = Some((item, count, price));
                continue;
            }
            let n = if price > 0.0 { (money / price).floor().min(stock) } else { stock };
            money -= price * n;
            if spent.contains(&item) {
                *held.entry(item).or_insert(0.0) += count * n;
            } else if n > 0.0 {
                *claims.0.entry((0, last)).or_default().entry(item).or_insert(0.0) += count * n;
            }
        }
        if let Some((item, count, price)) = rest {
            let n = (money / price).floor();
            if n > 0.0 {
                *claims.0.entry((0, last)).or_default().entry(item).or_insert(0.0) += count * n;
            }
        }
    }
    for b in &boxes {
        let opened = held.get(&b.ticket).copied().unwrap_or(0.0);
        if opened > 0.0 {
            let out = claims.0.entry((0, last)).or_default();
            for (i, n) in b.open(w, opened.floor() as i64) {
                *out.entry(i).or_insert(0.0) += n;
            }
        }
    }
}

/// The first server day of each season.
fn season_first(w: &World, seasons: &[Season]) -> BTreeMap<i64, i64> {
    let mut first: BTreeMap<i64, i64> = BTreeMap::new();
    for s in seasons {
        if let Some(&day) = w.era_start.get(&s.rank) {
            let e = first.entry(s.season).or_insert(day);
            *e = day.min(*e);
        }
    }
    first
}

/// The standing events of every season, by kind: (first server day, days open, id) (T: TbSeasonLoopActivityInfo; C:
/// SeasonLoopActivityInfoParser.TryGetActivityInfo gives the group of a season day). The next one opens when the last
/// one's `KeepDays` are over, as the group its season lists for that day (recorded 2026-12-23 and 12-26: pass and hunt
/// 2, listed for the season's first day, opened when number 1 closed). TbActivityInfo lists the same events by server
/// day, but ends in season 4. The parity build keeps that older list.
pub fn standing(w: &World, seasons: &[Season]) -> BTreeMap<String, Vec<(i64, i64, i64)>> {
    let mut out: BTreeMap<String, Vec<(i64, i64, i64)>> = BTreeMap::new();
    if w.parity {
        for r in &w.d.t("TbActivityInfo").rows {
            let day = r.get("DaysSinceServerStart");
            if !day.is_null() && day.i() >= 0 {
                out.entry(r.get("ActivityType").key()).or_default().push((day.i() + 1, (r.get("Duration").i() + 23) / 24, r.get("Id").i()));
            }
        }
        return out;
    }
    let first = season_first(w, seasons);
    let end = first.values().max().unwrap() + crate::table_rules::season_days(w).i();
    let table = w.d.t("TbSeasonLoopActivityInfo");
    let mut kinds: BTreeMap<String, Vec<&Val>> = BTreeMap::new();
    for r in &table.rows {
        kinds.entry(r.get("ActivityType").key()).or_default().push(r);
    }
    for (kind, rows) in kinds {
        // the very first one opens on its own server day
        let start = rows.iter().min_by_key(|r| (r.get("SeasonId").i(), r.get("StartDay").i())).unwrap();
        let mut day = start.get("FirstServerDays").i() + 1;
        let mut row = Some(*start);
        let list = out.entry(kind).or_default();
        while day < end {
            if let Some(r) = row {
                list.push((day, (r.get("Duration").i() + 23) / 24, r.get("ActivityTemplateId").i()));
                day += r.get("KeepDays").i().max(1);
            } else {
                day += 1;
            }
            let (season, from) = first.iter().filter(|x| *x.1 <= day).last().map(|x| (*x.0, *x.1)).unwrap_or((0, 1));
            row = rows.iter().filter(|r| r.get("SeasonId").i() == season && r.get("StartDay").i() <= day - from).max_by_key(|r| r.get("StartDay").i()).copied();
        }
    }
    out
}

/// The Lucky Bingos, for the planner that plays them task by task: [id, first day, days].
pub fn bingos(w: &World, seasons: &[Season]) -> Val {
    Val::Arr(standing(w, seasons).get("BingoActivity").into_iter().flatten().map(|&(day, days, id)| arr![id, day, days]).collect())
}

/// The weekly Grand Treasure Hunts: days, energy from their tasks, tiers and goods (T: `standing` "ActivePay",
/// TbActivePayInfo, TbTaskInfo, TbShopLevelGroupInfo, TbShopInfo, TbShopGoodsInfo).
pub fn hunts(w: &World, seasons: &[Season]) -> Val {
    let (info, tasks, levels) = (w.d.t("TbActivePayInfo"), w.d.t("TbTaskInfo"), w.d.t("TbShopLevelGroupInfo"));
    let (shops, goods) = (w.d.t("TbShopInfo"), w.d.t("TbShopGoodsInfo"));
    let mut out = Vec::new();
    for (day, days, id) in standing(w, seasons).remove("ActivePay").unwrap_or_default() {
        let key = Val::Int(id);
        let Some(r) = info.first("ActivityId", &key) else { continue };
        let energy = r.get("ItemId").i();
        let (mut daily, mut once) = (0.0, 0.0);
        for t in r.get("TaskIdList").arr() {
            let Some(t) = tasks.first("ClassId", t) else { continue };
            let n: f64 = t.get("Reward").obj().iter().filter(|(k, _)| k.parse::<i64>() == Ok(energy)).map(|(_, v)| v.f()).sum();
            if t.get("RefreshType").key() == "Daily" { daily += n } else { once += n }
        }
        let mut tiers: Vec<&Val> = levels.by("Id", r.get("ShopLevelGroupId"));
        tiers.sort_by_key(|l| l.get("Level").i());
        let mut sold = Vec::new();
        for (level, l) in tiers.iter().enumerate() {
            let listed = shops.first("Id", l.get("ShopId")).map(|s| s.get("FixedGoodsList").arr().to_vec()).unwrap_or_default();
            for g in listed.iter().filter_map(|g| goods.first("Id", g)) {
                if g.get("Currency").i() == energy {
                    sold.push(arr![level as i64, g.get("ItemId").i(), g.get("Count").clone(), g.get("OriginalPrice").clone()]);
                }
            }
        }
        assert!(sold.len() <= 64, "hunt {id} sells more goods than the planner can track");
        let bounds: Vec<Val> = tiers.iter().map(|l| l.get("ExpBoundary").clone()).collect();
        out.push(obj! {"day" => day, "days" => days, "item" => energy,
            "daily" => daily, "once" => once, "tiers" => bounds, "goods" => sold});
    }
    out.sort_by_key(|h| h.get("day").i());
    Val::Arr(out)
}

/// Event rewards from the tables, as claims (season, day, items).
pub fn events(w: &World, seasons: &[Season]) -> Val {
    let mut claims = Claims::default();
    let d = &w.d;

    // activity type -> (season, first day, id)
    let mut opens: HashMap<String, Vec<(i64, i64, i64)>> = HashMap::new();
    let activity = d.t("TbActivityInfo");
    for r in &activity.rows {
        let day = r.get("DaysSinceServerStart");
        if !day.is_null() && day.i() >= 0 && r.get("Id").i() < 100 {
            opens.entry(r.get("ActivityType").key()).or_default().push((0, day.i() + 1, r.get("Id").i()));
        }
    }
    for r in &d.t("TbAstrologicalSeasonActivityInfo").rows {
        let off = r.get("OpenTimeOffset");
        if !off.is_null() && off.i() >= 0 {
            opens.entry(r.get("ActivityType").key()).or_default().push((r.get("Season").i(), off.i().div_euclid(24), r.get("Id").i()));
        }
    }
    // a new kind of activity stops the build instead of being missed
    const COUNTED: [&str; 8] = ["ActivePay", "ActivitySign", "SevenDayTask", "BattlePass", "ActivityGrowthFund", "Puzzle", "BingoActivity", "ScratchCard"];
    // paid, previews, or no fixed free amount in the tables
    const NOT_COUNTED: [&str; 17] = ["ActivePayShop", "ActivityComeback", "ActivityFestivalBoss", "ActivityGacha",
        "ActivityGrowthAcceleration", "ActivityHomeVisit", "ActivityOutputAddition", "ActivityPayGift", "ActivityPayRebate",
        "ActivitySeasonBadge", "AdvertActivity", "AppearanceGift", "LinkageActivity", "PrePay", "PreviewActivity", "TopUpRebate",
        "ThirdPartyPayPopup"];
    let looped = w.d.t("TbSeasonLoopActivityInfo").rows.iter().map(|r| r.get("ActivityType").key()).collect::<Vec<_>>();
    for kind in opens.keys().chain(&looped) {
        assert!(COUNTED.contains(&kind.as_str()) || NOT_COUNTED.contains(&kind.as_str()),
            "a kind of activity the planner has never seen: {kind}. Count its free rewards in events(), or add it to NOT_COUNTED");
    }
    let standing = standing(w, seasons);
    if !w.parity {      // these kinds go by the season list; the season's own pass (season above 0) stays
        for (kind, list) in &standing {
            let e = opens.entry(kind.clone()).or_default();
            e.retain(|x| x.0 != 0);
            e.extend(list.iter().map(|&(day, _, id)| (0, day, id)));
        }
    }
    let of = |t: &str| opens.get(t).cloned().unwrap_or_default();

    let first = season_first(w, seasons);
    // the last era, with no next date, lasts season_days
    let keep = crate::table_rules::season_days(w).i();
    let length: HashMap<i64, i64> = first.iter().map(|(&n, &v)| (n, first.get(&(n + 1)).copied().unwrap_or(v + keep) - v)).collect();
    let mut tasks: HashMap<i64, (String, Val)> = HashMap::new();
    for r in &d.t("TbTaskInfo").rows {
        let rt = r.get("RefreshType");
        let rt = if rt.truthy() { rt.key() } else { "None".into() };
        tasks.insert(r.get("ClassId").i(), (rt, or_json(r.get("Reward"), "{}")));
    }
    let of_tasks = |list: &Val| -> Vec<&(String, Val)> { list.arr().iter().filter_map(|t| tasks.get(&t.i())).collect() };

    // sign-ins: 1001 repeats 1 for another region, so one of the two
    let sign = d.t("TbActivitySignDaysInfo");
    for (season, day0, i) in of("ActivitySign") {
        if i == 1001 {
            continue;
        }
        for r in sign.by("Id", &Val::Int(i)) {
            claims.add_obj(season, day0 + r.get("Days").i() - 1, r.get("Rewards"));
        }
    }

    // dated events have no server day in the tables, only a calendar date per region
    for (event, parts) in if w.parity { Vec::new() } else { dated_events(w) } {
        if DATED.get().is_some_and(|ids| !ids.contains(&event.id)) { continue; }
        dated_event(w, &mut claims, &event, &parts);
    }

    // seven-day tasks and their score steps (A: class rewards as for the Mage)
    let (seven, phases, steps_t, days_t) = (d.t("TbSevenDayTaskActivityInfo"), d.t("TbSevenDayTaskPhaseInfo"),
        d.t("TbSevenDayTaskScoreRewardInfo"), d.t("TbSevenDayTaskInfo"));
    for (season, day0, i) in of("SevenDayTask") {
        let Some(item) = seven.first("ActivityId", &Val::Int(i)) else { continue };
        let item = item.get("ScoreItemId").key();
        let mut steps: Vec<(f64, Val)> = Vec::new();
        for p in phases.by("ActivityId", &Val::Int(i)) {
            for sid in p.get("Scores").arr() {
                steps.extend(steps_t.by("Id", sid).iter().map(|r| (r.get("Score").f(), r.get("Rewards").clone())));
            }
        }
        let mut days: Vec<&Val> = days_t.by("ActivityId", &Val::Int(i));
        days.sort_by(|a, b| {
            let text = |v: &Val| {
                let mut s = String::new();
                crate::val::write(v.get("Tasks"), &mut s);
                Val::Arr(vec![v.get("Days").clone(), Val::Str(s)])
            };
            pycmp(&text(a), &text(b))
        });
        let mut score = 0.0;
        let none = Val::Obj(vec![]);
        for r in days {
            let day = day0 + r.get("Days").i() - 1;
            let before = score;
            for t in r.get("Tasks").arr() {
                let rw = tasks.get(&t.i()).map(|x| &x.1).unwrap_or(&none);
                score += rw.get(&item).f();
                claims.add_obj(season, day, rw);
            }
            for (need, rw) in &steps {
                if before < *need && *need <= score {
                    claims.add_obj(season, day, if rw.has("Fashi") { rw.get("Fashi") } else { rw });
                }
            }
        }
    }

    // battle pass, free track
    let mut pass: Vec<(i64, i64, i64)> = standing.get("BattlePass").into_iter().flatten().filter(|x| !w.parity || x.2 < 100).map(|x| (0, x.0, x.2)).collect();
    pass.extend(of("BattlePass").into_iter().filter(|x| x.0 != 0));
    for (season, day0, i) in pass {
        let days = if season != 0 { length.get(&season).copied().unwrap_or(42) } else { 14 };
        free_pass(w, &mut claims, season, day0, days, i);
    }

    // season growth funds, free track (A: every step reached by the season's last day)
    let (funds, fund_rewards) = (d.t("TbActivityGrowthFundInfo"), d.t("TbActivityGrowthFundRewardInfo"));
    for (season, _, i) in of("ActivityGrowthFund") {
        if season == 0 {
            continue;
        }
        let closed = |r: &&Val| r.get("ActivityType").key() == "ActivityGrowthFund" && r.get("Id").i() == i && !open_here(w, r.get("OpenConditionId").i());
        if !w.parity && activity.rows.iter().find(closed).is_some() {
            continue;       // season 1 has two: the first is switched off, the second took its place
        }
        for r in &fund_rewards.rows {
            for f in funds.by("FundId", r.get("FundId")) {
                if f.get("GroupId").i() == i && !f.get("GroupId").is_null() {
                    claims.add_obj(season, length.get(&season).copied().unwrap_or(42) - 1, &or_json(r.get("Rewards"), "{}"));
                }
            }
        }
    }

    // puzzle: every level's award when it unlocks
    let puzzle = d.t("TbActivityPuzzleInfo");
    for (season, day0, i) in of("Puzzle") {
        if season != 0 {
            continue;
        }
        for r in puzzle.by("Id", &Val::Int(i)) {
            claims.add_obj(0, day0 + r.get("UnlockHours").i().div_euclid(24), r.get("Award"));
        }
    }

    // bingo: one draw opens one square; full boards pay squares, lines and the round award
    let (bingo, grids, lines) = (d.t("TbBingoActivityInfo"), d.t("TbBingoActivityGridInfo"), d.t("TbBingoActivityLineInfo"));
    for (season, day0, i) in of("BingoActivity") {
        if season != 0 {
            continue;
        }
        let Some(row) = bingo.first("Id", &Val::Int(i)) else { continue };
        let ticket = row.get("ItemId").key();
        let ts = of_tasks(row.get("TaskIdList"));
        let parts: Vec<Val> = ts
            .iter()
            .map(|t| {
                let v = if t.1.has(&ticket) { t.1.get(&ticket).clone() } else { Val::Int(0) };
                v.mul(&Val::Int(if t.0 == "Daily" { 7 } else { 1 }))
            })
            .collect();
        let mut draws = pysum(&parts).f() / row.get("SingleCostCount").f();
        let mut rounds: Vec<(i64, &Val)> = row.get("RoundAwardDict").obj().iter().map(|(k, v)| (k.parse().unwrap(), v)).collect();
        rounds.sort_by_key(|x| x.0);
        for (round, award) in rounds {
            let grid = grids.by("RoundId", &Val::Int(round));
            let f = (draws / grid.len().max(1) as f64).min(1.0).max(0.0);
            draws -= f * grid.len() as f64;
            let mut total: OMap<String, f64> = OMap::new();
            for g in &grid {
                for (k, v) in g.get("GridAward").obj() {
                    *total.entry(k.clone(), || 0.0) += v.f() * f;
                }
            }
            for l in lines.by("RoundId", &Val::Int(round)) {
                for (k, v) in l.get("LineAward").obj() {
                    *total.entry(k.clone(), || 0.0) += v.f() * f.powf(4.0); // A: chance all four squares of a line are open
                }
            }
            if f >= 1.0 {
                for (k, v) in award.obj() {
                    *total.entry(k.clone(), || 0.0) += v.f();
                }
            }
            for day in 0..7 {
                claims.add(0, day0 + day, total.iter().map(|(k, v)| (k, *v)), 1.0 / 7.0);
            }
        }
    }

    // scratch cards: expected prizes of the cards the tasks give (card colour = the card item's quality)
    let mut group: HashMap<i64, Vec<(Val, Val, Val)>> = HashMap::new();
    for r in &d.t("TbScratchCardActivityRewardInfo").rows {
        group.entry(r.get("GroupId").i()).or_default().push((r.get("Weight").clone(), r.get("Reward").clone(), r.get("RewardWeight").clone()));
    }
    let expect = |g: i64| -> OMap<String, f64> {
        let rows = group.get(&g).map(|v| v.as_slice()).unwrap_or(&[]);
        let total = pysum(rows.iter().map(|r| &r.0));
        let total = if total.truthy() { total.f() } else { 1.0 };
        let mut out: OMap<String, f64> = OMap::new();
        for (wt, rw, pw) in rows {
            let tot = pysum(pw.values());
            let tot = if tot.truthy() { tot.f() } else { 1.0 };
            for (prize, items) in rw.obj() {
                for (k, v) in items.obj() {
                    *out.entry(k.clone(), || 0.0) += v.f() * wt.f() / total * pw.get(prize).f() / tot;
                }
            }
        }
        out
    };
    let scratch = d.t("TbScratchCardActivityInfo");
    let items_t = d.t("TbItemInfo");
    for (season, day0, i) in of("ScratchCard") {
        if season != 0 {
            continue;
        }
        let Some(row) = scratch.first("Id", &Val::Int(i)) else { continue };
        let rules = row.get("CardGachaRules");
        let mut cards: OMap<i64, f64> = OMap::new();
        for (k, r) in of_tasks(row.get("TaskIdList")) {
            for (item, v) in r.obj() {
                *cards.entry(item.parse().unwrap(), || 0.0) += v.f() * if k == "Daily" { 7.0 } else { 1.0 };
            }
        }
        for (&item, &n) in cards.iter() {
            let colour = items_t.one("ClassId", item).get("Quality").key();
            // A: each listed pool is one of the card's prizes, weights pick between pools listed together
            for slot in rules.get(&colour).arr() {
                let tot = pysum(slot.values());
                let tot = if tot.truthy() { tot.f() } else { 1.0 };
                for (g, wt) in slot.obj() {
                    for day in 0..7 {
                        let e = expect(g.parse().unwrap());
                        claims.add(0, day0 + day, e.iter().map(|(k, v)| (k, *v)), n * wt.f() / tot / 7.0);
                    }
                }
            }
        }
    }

    let round4 = |v: f64| format!("{v:.4}").parse::<f64>().unwrap();
    Val::Arr(
        claims
            .0
            .iter()
            .map(|(&(season, day), items)| {
                let items: Vec<Val> = items.iter().map(|(&k, &v)| arr![k, round4(v)]).collect();
                arr![season, day, items]
            })
            .collect(),
    )
}

/// What a Goddess Prayer pays (shard cost of each skill rank, published drop rates, the Mage pool by quality).
pub fn prayer(w: &World) -> Val {
    let rank_t = w.d.t("TbSkillRankInfo");
    let mut rows: Vec<&Val> = rank_t.rows.iter().collect();
    rows.sort_by_key(|r| r.get("Rank").i());
    let pieces: Vec<Val> = rows.iter().map(|r| r.get("Piece").clone()).collect();
    let mut rate: HashMap<String, f64> = HashMap::new();
    for r in &w.d.t("TbGachaPityProbabilityInfo").rows {
        if r.get("GachaType").s() == "Skill" && r.get("GroupType").s() == "Skill" {
            rate.insert(r.get("Quality").key(), r.get("PityProbability").f() / 10000.0);
        }
    }
    let mut pool: HashMap<String, i64> = HashMap::new();
    for p in w.d.t("TbProfessionBaseInfo").by("Profession", &Val::from("Fashi")) {
        for s in p.get("Skills").arr() {
            if let Some(i) = w.items.get(&s.i()) {
                *pool.entry(i.quality.key()).or_insert(0) += 1;
            }
        }
    }
    let mut first: HashMap<String, i64> = HashMap::new();
    for r in &rank_t.rows {
        let e = first.entry(r.get("Quality").key()).or_insert(r.get("Rank").i());
        *e = r.get("Rank").i().min(*e);
    }
    let kinds: Vec<Val> = ["Blue", "Purple", "Orange"].iter().map(|q| arr![rate[*q], pool[*q], first[*q]]).collect();
    // the skill shard shop: goods priced in Skill Shard Vouchers (item 4), no limit; the smallest lot of one voucher
    let voucher_shards = w.d.t("TbShopGoodsInfo").rows.iter()
        .filter(|r| r.get("Currency").i() == 4 && r.get("OriginalPrice").i() == 1)
        .map(|r| r.get("Count").i()).min().unwrap_or(0);
    obj! {"pieces" => pieces, "shard_drop" => 3i64, "kinds" => kinds, "voucher_shards" => voucher_shards}
}
