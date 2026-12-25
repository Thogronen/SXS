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
            groups.entry(r.get("GroupId").i()).or_default().push((r.get("RewardRuleId").clone(), r.get("NpcFriendshipReward").clone()));
        }
    }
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
        for (rr, fr) in &rows {
            affinity += pysum(fr.values()).f() / n;
            for rid in rr.arr() {
                for (iid, got) in rule_items(w, rid) {
                    *items.entry(iid).or_insert(0.0) += got / n;
                }
            }
        }
        let items: Vec<Val> = items.iter().map(|(k, v)| arr![*k, *v]).collect();
        out.push(obj! {"group" => gid, "map" => commission_maps[at], "weight" => weight.get(&gid).cloned().unwrap_or(Val::Int(0)),
            "affinity" => affinity, "items" => items});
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

/// A: the server's day 1 (facts PL036) and its release region; neither is in the tables.
pub(crate) const SERVER_DAY_1: (i64, i64, i64) = (2026, 12, 12);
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
    Some(civil(n[0], n[1], n[2]) - civil(SERVER_DAY_1.0, SERVER_DAY_1.1, SERVER_DAY_1.2) + 1)
}

/// Every dated event that opens on this server, with its parts (T: TbActivityInfo). A new event in a patch is picked
/// up by itself. Events whose date is before the server opened never run here.
pub(crate) fn dated_events(w: &World) -> Vec<(Part, Vec<Part>)> {
    let activity = w.d.t("TbActivityInfo");
    let part = |r: &Val| {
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

/// Expected (item, count) of one box (T: TbSpecialGachaInfo). A: guarantees are not counted.
fn box_items(w: &World, id: i64) -> (i64, Vec<(i64, f64)>) {
    let gacha = w.d.t("TbSpecialGachaInfo");
    let r = gacha.rows.iter().find(|r| r.get("GachaId").i() == id).unwrap_or_else(|| panic!("no box {id}"));
    let cost: i64 = r.get("Cost").obj().iter().next().unwrap().0.parse().unwrap();
    let groups = w.d.t("TbSpecialGachaAwardGroupInfo");
    let (odds, total) = (r.get("Weight"), pysum(r.get("Weight").arr()).f());
    let mut out = Vec::new();
    for (g, gid) in r.get("AwardGroups").arr().iter().enumerate() {
        let group = groups.first("GachaAwardGroupId", gid).unwrap_or_else(|| panic!("no award group {}", gid.i()));
        let inside = pysum(group.get("Weight").arr()).f();
        for (k, rid) in group.get("Awards").arr().iter().enumerate() {
            let p = odds.at(g).f() / total * group.get("Weight").at(k).f() / inside;
            out.extend(rule_items(w, rid).into_iter().map(|(i, n)| (i, n * p)));
        }
    }
    (cost, out)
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
    let mut boxes: Vec<(i64, Vec<(i64, f64)>)> = Vec::new();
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
                    for g in r.get("GachaIds").arr() {
                        let b = box_items(w, g.i());
                        // A: boxes that take the same ticket share their common pool
                        if !boxes.iter().any(|x| x.0 == b.0) {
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
    let spent: Vec<i64> = boxes.iter().map(|b| b.0).chain(shop.map(|s| s.1)).collect();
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
    for (cost, items) in &boxes {
        let opened = held.get(cost).copied().unwrap_or(0.0);
        if opened > 0.0 {
            let out = claims.0.entry((0, last)).or_default();
            for (i, n) in items {
                *out.entry(*i).or_insert(0.0) += n * opened;
            }
        }
    }
}

/// The weekly Grand Treasure Hunts: days, energy from their tasks, tiers and goods (T: TbActivityInfo "ActivePay",
/// TbActivePayInfo, TbTaskInfo, TbShopLevelGroupInfo, TbShopInfo, TbShopGoodsInfo).
pub fn hunts(w: &World) -> Val {
    let (info, tasks, levels) = (w.d.t("TbActivePayInfo"), w.d.t("TbTaskInfo"), w.d.t("TbShopLevelGroupInfo"));
    let (shops, goods) = (w.d.t("TbShopInfo"), w.d.t("TbShopGoodsInfo"));
    let mut out = Vec::new();
    for a in &w.d.t("TbActivityInfo").rows {
        let day = a.get("DaysSinceServerStart");
        if a.get("ActivityType").s() != "ActivePay" || day.is_null() || day.i() < 0 {
            continue;
        }
        let Some(r) = info.first("ActivityId", a.get("Id")) else { continue };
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
        assert!(sold.len() <= 64, "hunt {} sells more goods than the planner can track", a.get("Id").i());
        let bounds: Vec<Val> = tiers.iter().map(|l| l.get("ExpBoundary").clone()).collect();
        out.push(obj! {"day" => day.i() + 1, "days" => (a.get("Duration").i() + 23) / 24, "item" => energy,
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
    for kind in opens.keys() {
        assert!(COUNTED.contains(&kind.as_str()) || NOT_COUNTED.contains(&kind.as_str()),
            "a kind of activity the planner has never seen: {kind}. Count its free rewards in events(), or add it to NOT_COUNTED");
    }
    let of = |t: &str| opens.get(t).cloned().unwrap_or_default();

    let mut first: BTreeMap<i64, i64> = BTreeMap::new();
    for s in seasons {
        if let Some(&day) = w.era_start.get(&s.rank) {
            let e = first.entry(s.season).or_insert(day);
            *e = day.min(*e);
        }
    }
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
    let mut pass: Vec<(i64, i64, i64)> = activity
        .rows
        .iter()
        .filter(|r| {
            let day = r.get("DaysSinceServerStart");
            r.get("ActivityType").s() == "BattlePass" && !day.is_null() && day.i() >= 0 && r.get("Id").i() < 100
        })
        .map(|r| (0, r.get("DaysSinceServerStart").i() + 1, r.get("Id").i()))
        .collect();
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
    obj! {"pieces" => pieces, "shard_drop" => 3i64, "kinds" => kinds}
}
