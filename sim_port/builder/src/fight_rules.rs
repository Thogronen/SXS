//! Three fight rules the planner reads as optional fields (not in the Python exporter): recommended rating per region,
//! the combat rating gap bands, and what a monster's passives do to element damage.
use crate::data::msgpack;
use crate::val::{omap_obj, parse, OMap, Val};
use crate::world::World;
use crate::{arr, obj};
use std::collections::HashMap;

const ELEMENT_TYPES: [(i64, &str); 5] = [(100, "Wind"), (101, "Water"), (102, "Fire"), (103, "Light"), (104, "Dark")];
const ENTITIES: &str = "data/entities/fight_entities.jsonl";
const COMPONENT: &str = "FightStatusDamageElementComponent";

/// TbMapRegionInfo.CombatRatingLevelValues[RecommendCombatRatingIndex], 0 if there is none.
pub fn recommended(w: &World, region: &Val) -> Val {
    let index = w.d.t("TbGameSettings").rows[0].get("RecommendCombatRatingIndex").i() as usize;
    region.get("CombatRatingLevelValues").arr().get(index).cloned().unwrap_or(Val::Int(0))
}

/// {upper, bands: {monster level: [[RangeLimit, ParameterA, ParameterB]]}}; levels whose rows are all zero are left out.
pub fn gap(w: &World) -> Val {
    let settings = w.d.t("TbGameSettings");
    let upper = settings.rows[0].get("Battle").get("CombatRatingSuppressionUpperLimit");
    let upper = if upper.is_null() { Val::Float(1.0) } else { upper.clone() };
    let table = w.d.t("TbFightCombatRatingSuppressionInfo");
    let mut rows: Vec<&Val> = table.rows.iter().collect();
    rows.sort_by(|a, b| a.get("Level").i().cmp(&b.get("Level").i()).then(a.get("RangeLimit").f().total_cmp(&b.get("RangeLimit").f())));
    let mut levels: OMap<String, Vec<&Val>> = OMap::new();
    for r in rows {
        levels.entry(r.get("Level").key(), Vec::new).push(r);
    }
    let bands = levels
        .keys
        .iter()
        .zip(&levels.vals)
        .filter(|(_, v)| v.iter().any(|r| ["RangeLimit", "ParameterA", "ParameterB"].iter().any(|c| r.get(c).f() != 0.0)))
        .map(|(k, v)| (k.clone(), Val::Arr(v.iter().map(|r| arr![r.get("RangeLimit"), r.get("ParameterA"), r.get("ParameterB")]).collect())))
        .collect();
    obj! {"upper" => upper, "bands" => Val::Obj(bands)}
}

/// The status component's bytes: [_, _, _, [[nil, ElementType, Value as four raw big-endian float bytes], ...]].
fn element_values(hex: &str) -> Vec<(i64, f64)> {
    let b: Vec<u8> = (0..hex.len()).step_by(2).map(|i| u8::from_str_radix(&hex[i..i + 2], 16).unwrap()).collect();
    assert_eq!(b[0], 0x94, "unknown {COMPONENT} layout: {hex}");
    let mut i = 1;
    for _ in 0..3 {
        msgpack(&b, &mut i);
    }
    assert_eq!(b[i] & 0xf0, 0x90, "unknown {COMPONENT} layout: {hex}");
    let n = b[i] & 0x0f;
    i += 1;
    let mut out = Vec::new();
    for _ in 0..n {
        assert_eq!(b[i], 0x93, "unknown {COMPONENT} layout: {hex}");
        i += 1;
        msgpack(&b, &mut i);
        let element = msgpack(&b, &mut i).i();
        out.push((element, f32::from_be_bytes(b[i..i + 4].try_into().unwrap()) as f64));
        i += 4;
    }
    assert_eq!(i, b.len(), "unknown {COMPONENT} layout: {hex}");
    out
}

/// status entity id -> [(element type, Value)]; empty where the entity file is not there.
pub fn element_statuses(w: &World) -> HashMap<i64, Vec<(i64, f64)>> {
    if !w.d.path(ENTITIES).exists() {
        eprintln!("no {ENTITIES}: groups carry no element resistances");
        return HashMap::new();
    }
    w.d.text(ENTITIES)
        .lines()
        .filter(|l| l.contains(COMPONENT))
        .filter_map(|l| {
            let e = parse(l);
            let raw = e.get("comps").get(COMPONENT).get("_raw");
            (!raw.is_null()).then(|| (e.get("id").i(), element_values(raw.s())))
        })
        .collect()
}

/// Element -> damage taken multiplier (1 - Value) from a monster group's passives. A: the status sits on the passive skill
/// itself (its entity or PassiveStatusIdList), which holds for every such monster passive today.
pub fn element_taken(w: &World, statuses: &HashMap<i64, Vec<(i64, f64)>>, passives: &Val) -> Option<Val> {
    let mut out: OMap<String, Val> = OMap::new();
    let skills = w.d.t("TbSkillInfo");
    for p in passives.arr() {
        let Some(skill) = skills.first("ClassId", p) else { continue };
        let own = skill.get("EcEntityId");
        for id in std::iter::once(own).chain(skill.get("PassiveStatusIdList").arr()) {
            for &(element, value) in statuses.get(&id.i()).map(|v| v.as_slice()).unwrap_or(&[]) {
                if let Some((_, name)) = ELEMENT_TYPES.iter().find(|x| x.0 == element) {
                    out.set(name.to_string(), Val::Float(format!("{:.6}", 1.0 - value).parse().unwrap()));
                }
            }
        }
    }
    (!out.keys.is_empty()).then(|| omap_obj(&out))
}
