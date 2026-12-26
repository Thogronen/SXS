//! `unlock`: how each companion partner is met (not in the Python exporter).
use crate::arr;
use crate::val::Val;
use crate::world::World;
use std::collections::HashMap;

/// Normal partners: islands 11-14 (84xx) and 17-23 (105xx-108xx). Costume variants (101xx-104xx) are left out, and so are
/// the StarGod partners (three-item meeting) and island 25 (not modelled).
const PARTNER_IDS: [std::ops::RangeInclusive<i64>; 2] = [8401..=8455, 10501..=10899];

/// [[name, stat curve, map, player level needed, journal item, journal count]] by partner id. The level is 0 for a journal
/// meeting, the item and count 0 for a level (or automatic) one; map 0 where the waiting condition names no map.
pub fn unlock(w: &World) -> Vec<(i64, i64, String, Val)> {
    let names: HashMap<i64, String> =
        w.d.csv("data/affinity_partners.csv").iter().map(|r| (r.get("id").i(), r.get("name").s().to_string())).collect();
    let conditions = w.d.t("TbConditionInfo");
    let table = w.d.t("TbNpcInfo");
    let mut rows: Vec<&Val> = table.rows.iter().filter(|r| {
        PARTNER_IDS.iter().any(|x| x.contains(&r.get("Id").i())) && r.get("NpcRoleType").s() != "StarGod" && r.get("CanDevelop").truthy()
    }).collect();
    rows.sort_by_key(|r| r.get("Id").i());
    rows.iter()
        .map(|r| {
            let id = r.get("Id").i();
            let name = names.get(&id).unwrap_or_else(|| panic!("partner {id} is not in data/affinity_partners.csv")).clone();
            let wait = r.get("WaitMeetCondition");
            let map = wait
                .get("Ids")
                .arr()
                .iter()
                .filter_map(|c| conditions.first("ClassId", c))
                .map(|c| c.get("Condition").get("MapClassId").i())
                .chain(std::iter::once(wait.get("MapClassId").i()))
                .find(|&m| m != 0)
                .unwrap_or(0);
            let meet = r.get("CanMeetCondition");
            let (level, item, count) = if meet.has("Level") {
                (meet.get("Level").i(), 0, 0)
            } else if meet.has("ClassId") {
                (0, meet.get("ClassId").i(), meet.get("Count").i())
            } else {
                panic!("partner {id}: unknown CanMeetCondition")
            };
            let curve = r.get("LevelPropId").i();
            // the gifts the partner likes (T: TbNpcInfo.PreferenceGiftType), in the order of the gift items' id blocks
            let pref = ["Book", "Valuables", "Commodity", "Flower"].iter().position(|x| *x == r.get("PreferenceGiftType").s()).map_or(-1, |x| x as i64);
            (curve, id, name.clone(), arr![name, curve, map, level, item, count, pref])
        })
        .collect()
}
