//! events_daily.json for the hub's live events view: what each dated event asks for and pays, in game text.
//!
//!   sxs-builder events <data root> <today yyyy-mm-dd> <out.json>
//!
//! An event is released when the released game version (data\release.json) has it and it has started. Its entry then
//! comes from that version's own snapshot (data\releases\<version>), so nothing newer can show through it.
use crate::events::{civil, dated_events, Part, SERVER_DAY_1, SERVER_REGION};
use crate::val::Val;
use crate::world::World;
use crate::{arr, obj};
use std::collections::BTreeSet;

/// The calendar date of a server day.
fn date(day: i64) -> String {
    let z = civil(SERVER_DAY_1.0, SERVER_DAY_1.1, SERVER_DAY_1.2) + day - 1 + 719468;
    let (era, doe) = (z.div_euclid(146097), z.rem_euclid(146097));
    let yoe = (doe - doe / 1460 + doe / 36524 - doe / 146096) / 365;
    let doy = doe - (365 * yoe + yoe / 4 - yoe / 100);
    let mp = (5 * doy + 2) / 153;
    let (d, m) = (doy - (153 * mp + 2) / 5 + 1, (mp + 2) % 12 + 1);
    format!("{:04}-{:02}-{:02}", yoe + era * 400 + (m <= 2) as i64, m, d)
}

struct Text(Val);

impl Text {
    /// The client's English for a key (language 5eaa2fd3 in data\text\resolved_keys.json).
    fn en(&self, key: &str) -> Option<String> {
        let v = self.0.get("keys").get(key).get("5eaa2fd3");
        (!v.is_null()).then(|| v.s().trim().to_string())
    }
    fn item(&self, id: i64) -> Val {
        self.en(&format!("item_{id}_name")).map(Val::Str).unwrap_or(Val::Null)
    }
    fn rewards(&self, items: &Val) -> Vec<Val> {
        items.obj().iter().map(|(k, v)| obj! {"item" => self.item(k.parse().unwrap()), "n" => v.clone()}).collect()
    }
}

fn span(p: &Part) -> (Val, Val) {
    (Val::Str(date(p.day0)), Val::Str(date(p.day0 + p.days - 1)))
}

fn entry(w: &World, text: &Text, event: &Part, parts: &[Part]) -> Vec<(String, Val)> {
    let rows = |table: &str, id: i64| -> Vec<Val> {
        w.d.t(table).rows.iter().filter(|r| r.get("ActivityId").i() == id).cloned().collect()
    };
    let name_of = |p: &Part| {
        text.en(&format!("activity_name_{}_{}", p.kind, p.id))
            .or_else(|| text.en(&format!("activity_name_LinkageActivity_{}", event.id)))
            .map(Val::Str)
            .unwrap_or(Val::Null)
    };
    let (mut list, mut tasks, mut sign, mut daily, mut stages, mut boxes) = (vec![], vec![], vec![], vec![], vec![], vec![]);
    for p in parts {
        let (from, to) = span(p);
        list.push(obj! {"kind" => Val::Str(p.kind.clone()), "name" => name_of(p), "from" => from.clone(), "to" => to.clone()});
        match p.kind.as_str() {
            "ActivitySign" => {
                for r in w.d.t("TbActivitySignDaysInfo").by("Id", &Val::Int(p.id)) {
                    sign.push(obj! {"date" => Val::Str(date(p.day0 + r.get("Days").i() - 1)),
                        "rewards" => text.rewards(r.get("Rewards"))});
                }
            }
            "ActivityTask" => {
                let all = w.d.t("TbTaskInfo");
                for row in rows("TbActivityTaskInfo", p.id) {
                    for t in row.get("Tasks").arr() {
                        let Some(r) = all.first("ClassId", t) else { continue };
                        let count = r.get("FinishCondition").get("Count").clone();
                        let words = |k: &str| {
                            text.en(&format!("task_{}_{k}", t.i()))
                                .map(|s| Val::Str(if count.is_null() { s } else { s.replace("{0}", &count.i().to_string()) }))
                                .unwrap_or(Val::Null)
                        };
                        tasks.push(obj! {"title" => words("title"), "text" => words("desc"), "count" => count.clone(),
                            "rewards" => text.rewards(r.get("Reward")),
                            "reset" => Val::Str(if r.get("RefreshType").key() == "Daily" { "daily" } else { "once per event" }.into()),
                            "from" => from.clone(), "to" => to.clone()});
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
                    daily.push(obj! {"name" => name_of(p), "rewards_per_day" => text.rewards(row.get(key)),
                        "from" => from.clone(), "to" => to.clone()});
                }
            }
            "ActivityGame" => {
                for r in rows("TbActivityAwardLimitInfo", p.id).iter().filter(|r| r.get("ActivityType").key() == "ActivityGame") {
                    daily.push(obj! {"name" => name_of(p), "reward_item" => text.item(r.get("ItemIds").at(0).i()),
                        "total_limit_as_it_rises" => r.get("Limits").clone(), "from" => from.clone(), "to" => to.clone()});
                }
            }
            "ActivityFestivalStage" => {
                for r in rows("TbActivityFestivalStageInfo", p.id) {
                    stages.push(obj! {"stage" => r.get("StageId").clone(), "kind" => r.get("Type").clone(),
                        "opens" => Val::Str(date(p.day0 + r.get("UnlockHours").i() / 24)),
                        "rewards" => text.rewards(r.get("Reward"))});
                }
            }
            "ActivityGacha" => {
                for r in rows("TbActivitySpecialGachaInfo", p.id) {
                    for g in r.get("GachaIds").arr() {
                        let gacha = w.d.t("TbSpecialGachaInfo");
                        let Some(b) = gacha.rows.iter().find(|x| x.get("GachaId").i() == g.i()) else { continue };
                        let ticket: i64 = b.get("Cost").obj()[0].0.parse().unwrap();
                        boxes.push(obj! {"name" => name_of(p), "ticket" => text.item(ticket), "open_by" => to.clone()});
                    }
                }
            }
            _ => {}
        }
    }
    // boxes that differ only in their pick share a name and a ticket
    boxes.dedup();
    let mut shop = Val::Null;
    if let Some(s) = rows("TbActivityFestivalShopInfo", event.id).first() {
        let (shops, goods) = (w.d.t("TbShopInfo"), w.d.t("TbShopGoodsInfo"));
        let listed = shops.first("Id", s.get("ShopId")).map(|r| r.get("FixedGoodsList").arr().to_vec()).unwrap_or_default();
        let items: Vec<Val> = listed
            .iter()
            .filter_map(|g| goods.first("Id", g))
            .map(|r| {
                let stock = if r.get("Inventory").i() < 0 { Val::Null } else { r.get("Inventory").clone() };
                obj! {"item" => text.item(r.get("ItemId").i()), "count" => r.get("Count").clone(),
                    "price" => r.get("OriginalPrice").clone(), "stock_unlimited_if_null" => stock}
            })
            .collect();
        shop = obj! {"currency" => text.item(s.get("ItemId").i()), "spend_by" => span(event).1, "goods" => items};
    }
    let (start, end) = span(event);
    obj! {
        "id" => event.id,
        "name" => text.en(&format!("activity_name_LinkageActivity_{}", event.id)).map(Val::Str).unwrap_or(Val::Null),
        "start" => start, "last_day" => end, "start_server_day" => event.day0,
        "dates" => Val::Str("fixed calendar date for the region".into()),
        "assumed" => arr!["region", "start_server_day"],
        "parts" => list, "tasks" => tasks, "sign_in" => sign, "daily" => daily, "stages" => stages, "shop" => shop, "boxes" => boxes,
    }
    .obj()
    .to_vec()
}

pub fn export(w: &World, released: &World, version: &str, today: &str) -> Val {
    let load = |x: &World| Text(x.d.json("data/text/resolved_keys.json"));
    let (now_text, old_text) = (load(w), load(released));
    let old = dated_events(released);
    let old_ids: BTreeSet<i64> = old.iter().map(|e| e.0.id).collect();
    let now = server_day_of(today);
    let mut out = Vec::new();
    for (event, parts) in dated_events(w) {
        let public = old_ids.contains(&event.id) && event.day0 <= now;
        let mut e = match old.iter().find(|x| x.0.id == event.id) {
            Some((event, parts)) if public => entry(released, &old_text, event, parts),
            _ => entry(w, &now_text, &event, &parts),
        };
        e.insert(2, ("released".into(), Val::Int(public as i64)));
        for (key, value) in &mut e {
            if key == "parts" || key == "daily" {
                let Val::Arr(list) = value else { continue };
                for x in list {
                    let open = public && server_day_of(x.get("from").s()) <= now;
                    let Val::Obj(o) = x else { continue };
                    o.push(("released".into(), Val::Int(open as i64)));
                }
            }
        }
        out.push(Val::Obj(e));
    }
    obj! {
        "today" => Val::Str(today.into()), "released_version" => Val::Str(version.into()),
        "region" => Val::Str(SERVER_REGION.into()), "server_day_1" => Val::Str(date(1)),
        "assumed" => arr![Val::Str("region".into()), Val::Str("server_day_1".into())],
        "note" => Val::Str("Show on public pages only what has released = 1; tasks, stages and sign-ins only from their own date. An event ends the morning after last_day. A task count of null means the number is only in its title.".into()),
        "events" => out,
    }
}

/// Today's date (UTC), for the release flags.
pub fn today() -> String {
    let days = std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).expect("clock").as_secs() / 86400;
    date(days as i64 - civil(SERVER_DAY_1.0, SERVER_DAY_1.1, SERVER_DAY_1.2) + 1)
}

fn server_day_of(today: &str) -> i64 {
    let n: Vec<i64> = today.split('-').map(|x| x.parse().expect("today is yyyy-mm-dd")).collect();
    civil(n[0], n[1], n[2]) - civil(SERVER_DAY_1.0, SERVER_DAY_1.1, SERVER_DAY_1.2) + 1
}
