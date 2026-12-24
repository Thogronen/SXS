//! `partner_rewards`: one-time items a partner's story dialogues and profile pages hand out (not in the Python exporter).
use crate::val::Val;
use crate::world::World;
use crate::{arr, obj};
use std::collections::{BTreeMap, HashMap, HashSet};

/// What has to be true before a dialogue opens.
#[derive(Default)]
struct Gate {
    affinity: i64,
    map: i64,
    region: i64,
    level: i64,
}

fn gate(cond: &Val, conditions: &HashMap<i64, &Val>, npc: i64, out: &mut Gate) {
    for (key, v) in cond.obj() {
        match key.as_str() {
            "Ids" => {
                for id in v.arr() {
                    let c = conditions.get(&id.i()).unwrap_or_else(|| panic!("no condition {}", id.i()));
                    gate(c, conditions, npc, out);
                }
            }
            "FriendshipLevel" => {
                assert_eq!(cond.get("NpcClassId").i(), npc, "a dialogue of partner {npc} waits for another partner");
                out.affinity = out.affinity.max(v.i());
            }
            "MapClassId" => out.map = v.i(),
            "Region" => out.region = v.i(),
            "Level" => out.level = out.level.max(v.i()),
            "NpcClassId" | "IsReverse" | "Jumpable" | "Op" | "Progress" => {}
            "StoryKey" | "Status" | "Count" | "Id" => {} // A: the story step is done by the time the other gates are
            other => panic!("unknown dialogue condition {other} (partner {npc})"),
        }
    }
}

/// {partner name: {met: [[item, count]], levels: [[affinity level, item, count]],
/// story: [[affinity level (0 none), map, region, player level, item, count]]}}. `met` has the dialogues with no
/// condition, `levels` the profile pages and the dialogues that wait only for affinity, `story` those that also (or only)
/// wait for a region or a player level.
pub fn partner_rewards(w: &World, partners: &[(i64, String)]) -> Val {
    let table = w.d.t("TbConditionInfo");
    let mut conditions: HashMap<i64, &Val> = HashMap::new();
    for r in &table.rows {
        conditions.insert(r.get("ClassId").i(), r.get("Condition"));
    }
    let (npcs, dialogues, profiles) = (w.d.t("TbNpcInfo"), w.d.t("TbNpcDialogueInfo"), w.d.t("TbNpcProfileInfo"));
    let mut out = Vec::new();
    for (npc, name) in partners {
        let (mut met, mut levels, mut story): (Vec<[i64; 2]>, Vec<[i64; 3]>, Vec<[i64; 6]>) = Default::default();
        for p in profiles.by("Id", &Val::Int(*npc)) {
            let c = p.get("UnlockCondition");
            assert!(c.get("NpcClassId").i() == *npc && c.has("FriendshipLevel") && !c.get("IsReverse").truthy(), "profile of {npc}: {c:?}");
            for (item, count) in p.get("Reward").obj() {
                levels.push([c.get("FriendshipLevel").i(), item.parse().unwrap(), count.i()]);
            }
        }
        let mut todo: Vec<i64> = npcs.one("Id", *npc).get("Dialogues").arr().iter().map(|x| x.i()).collect();
        let mut seen = HashSet::new();
        while let Some(id) = todo.pop() {
            if !seen.insert(id) {
                continue;
            }
            let mut nodes: BTreeMap<i64, &Val> = BTreeMap::new();
            for r in dialogues.by("ClassId", &Val::Int(id)) {
                nodes.insert(r.get("Node").i(), r);
                todo.extend(r.get("NextIds").arr().iter().map(|x| x.i()));
            }
            let Some(first) = nodes.values().next() else { continue };
            let mut g = Gate::default();
            gate(first.get("UnlockCondition"), &conditions, *npc, &mut g);
            for node in nodes.values() {
                for (item, count) in node.get("RewardItem").obj() {
                    let (item, count) = (item.parse().unwrap(), count.i());
                    if g.map != 0 || g.level != 0 {
                        story.push([g.affinity, g.map, g.region, g.level, item, count]);
                    } else if g.affinity != 0 {
                        levels.push([g.affinity, item, count]);
                    } else {
                        met.push([item, count]);
                    }
                }
            }
        }
        met.sort();
        levels.sort();
        story.sort();
        let met: Vec<Val> = met.iter().map(|x| arr![x[0], x[1]]).collect();
        let levels: Vec<Val> = levels.iter().map(|x| arr![x[0], x[1], x[2]]).collect();
        let story: Vec<Val> = story.iter().map(|x| arr![x[0], x[1], x[2], x[3], x[4], x[5]]).collect();
        out.push((name.clone(), obj! {"met" => met, "levels" => levels, "story" => story}));
    }
    Val::Obj(out)
}
