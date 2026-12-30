//! Step 2.2 table exports: permanent progression systems and remaining paying tables, read straight from Luban JSON.
use crate::val::Val;
use crate::world::World;
use crate::{arr, obj};
use std::collections::BTreeMap;

/// Legion Library (TbLegionMapSkillStudyLevelInfo): [[skill_id, level, cost, player_props]].
pub fn legion_library(w: &World) -> Val {
    Val::Arr(w.d.t("TbLegionMapSkillStudyLevelInfo").rows.iter().map(|r| {
        arr![r.get("SkillClassId"), r.get("Level"), r.get("LevelUpCost").clone(), r.get("PlayerProps").clone()]
    }).collect())
}

/// Companion Talent Trees (TbNpcTalentTreeMapPropInfo): [[npc_id, node_id, prop_id, prop_level, prop_types]].
pub fn companion_talents(w: &World) -> Val {
    Val::Arr(w.d.t("TbNpcTalentTreeMapPropInfo").rows.iter().map(|r| {
        arr![r.get("NpcClassId"), r.get("NodeId"), r.get("PropId"), r.get("PropLevel"), r.get("PropTypes").clone()]
    }).collect())
}

/// Guild plot tools (TbLegionMapHangUpToolInfo): [[tool_id, level, hang_up_types, prop, rentable, rent_cost]].
pub fn plot_tools(w: &World) -> Val {
    Val::Arr(w.d.t("TbLegionMapHangUpToolInfo").rows.iter().map(|r| {
        arr![r.get("ToolId"), r.get("Level"), r.get("HangUpType").clone(), r.get("Prop").clone(), r.get("Rentable"), r.get("RentCost").clone()]
    }).collect())
}

/// Guild Boss daily rewards from TbGameSettings + TbRewardRuleInfo: {daily_fights, join: [[item, n]], kill: [[item, n]]}.
pub fn guild_boss(w: &World) -> Val {
    let gs = &w.d.t("TbGameSettings").rows[0];
    let times = gs.get("LegionBossDailyChallengeTimes").i();
    let rules_t = w.d.t("TbRewardRuleInfo");
    let expand = |key: &str| -> Val {
        let mut out: BTreeMap<i64, f64> = BTreeMap::new();
        for rid in gs.get(key).arr() {
            let row = rules_t.one("Id", rid.i());
            let pct = row.get("Percent").f();
            let ids = row.get("IdList").arr();
            let wts = row.get("WeightList").arr();
            let cnts = row.get("CountList").arr();
            let total: f64 = wts.iter().map(|x| x.f()).sum();
            if total <= 0.0 { continue; }
            for ((i, wt), c) in ids.iter().zip(wts).zip(cnts) {
                *out.entry(i.i()).or_insert(0.0) += pct * (wt.f() / total) * c.f();
            }
        }
        Val::Arr(out.into_iter().map(|(i, n)| arr![i, Val::Float(n)]).collect())
    };
    obj! {
        "daily_fights" => times,
        "join" => expand("LegionBossJoinReward"),
        "kill" => expand("LegionBossKillReward"),
    }
}

/// Guild War result rewards (TbLegionFightResultAwardInfo): [[rank_start, rank_end, result_award]].
pub fn guild_war_results(w: &World) -> Val {
    Val::Arr(w.d.t("TbLegionFightResultAwardInfo").rows.iter().map(|r| {
        arr![r.get("RankStart"), r.get("RankEnd"), r.get("ResultAward").clone()]
    }).collect())
}

/// Bounties (TbArrestMonsterInfo): {count, rules: [[rule_id, item_id, count, sub_rank_scale_id]]}.
pub fn bounties(w: &World) -> Val {
    let t = w.d.t("TbArrestMonsterInfo");
    let rules_t = w.d.t("TbRewardRuleInfo");
    let mut seen: BTreeMap<i64, Val> = BTreeMap::new();
    for r in &t.rows {
        for rid in r.get("PartInAwardRules").arr() {
            let id = rid.i();
            if seen.contains_key(&id) { continue; }
            let row = rules_t.one("Id", id);
            let scale = row.get("SubRankCountId").at(0).i();
            let item = row.get("IdList").at(0).i();
            let cnt = row.get("CountList").at(0).f();
            seen.insert(id, arr![id, item, Val::Float(cnt), scale]);
        }
    }
    obj! {
        "rows" => t.rows.len() as i64,
        "rules" => Val::Arr(seen.into_values().collect()),
    }
}

/// Team Challenge & Domain Team Challenge awards (TbTeamChallengeAwardInfo, TbDomainTeamChallengeAwardInfo).
pub fn team_challenges(w: &World) -> Val {
    let tc: Vec<Val> = w.d.t("TbTeamChallengeAwardInfo").rows.iter().map(|r| {
        arr![r.get("PlanesRank").clone(), r.get("PlayMode").clone(), r.get("Type").clone(), r.get("Awards").clone()]
    }).collect();
    let dtc: Vec<Val> = w.d.t("TbDomainTeamChallengeAwardInfo").rows.iter().map(|r| {
        arr![r.get("PlanesRank").clone(), r.get("PlayMode").clone(), r.get("Type").clone(), r.get("Awards").clone(), r.get("PlanesScore")]
    }).collect();
    obj! { "regular" => Val::Arr(tc), "domain" => Val::Arr(dtc) }
}

/// Side islands (TbMapWorldAloneInfo): [[entry_id, preparing_type, preparing_param, reward_rules]].
pub fn side_islands(w: &World) -> Val {
    Val::Arr(w.d.t("TbMapWorldAloneInfo").rows.iter().map(|r| {
        arr![r.get("AloneMapEntryId"), r.get("PreparingType").clone(), r.get("PreparingDataParam").clone(), r.get("FinishRewardRuleIds").clone()]
    }).collect())
}

/// Timed server mail (TbMailSendTimerInfo): [[id, server_day, award_dict]].
pub fn timed_mail(w: &World) -> Val {
    Val::Arr(w.d.t("TbMailSendTimerInfo").rows.iter().map(|r| {
        arr![r.get("Id"), r.get("SendServerStartDay"), r.get("AwardDict").clone()]
    }).collect())
}

/// Season sign-in rewards (TbSeasonSignAwardInfo): [[id, days, rewards]].
pub fn season_sign(w: &World) -> Val {
    Val::Arr(w.d.t("TbSeasonSignAwardInfo").rows.iter().map(|r| {
        arr![r.get("Id"), r.get("Days"), r.get("Rewards").clone()]
    }).collect())
}

/// Seven-Day Task score rewards (TbSevenDayTaskScoreRewardInfo): [[id, score, rewards]].
pub fn seven_day_scores(w: &World) -> Val {
    Val::Arr(w.d.t("TbSevenDayTaskScoreRewardInfo").rows.iter().map(|r| {
        arr![r.get("Id"), r.get("Score"), r.get("Rewards").clone()]
    }).collect())
}

/// Demon King top rewards (TbDemonKingTopInfo): [[rank_start, rank_end, reward]].
pub fn demon_king(w: &World) -> Val {
    Val::Arr(w.d.t("TbDemonKingTopInfo").rows.iter().map(|r| {
        arr![r.get("RankStart"), r.get("RankEnd"), r.get("Reward").clone()]
    }).collect())
}

/// Quest Scrolls: the item and the commissions a day without one (TbGameSettings.TaskSettings).
pub fn quest_scroll(w: &World) -> Val {
    let t = w.d.t("TbGameSettings").rows[0].get("TaskSettings").clone();
    obj! {"item" => t.get("DelegateTaskAddCountItemId").clone(), "free" => t.get("DelegateTaskInitCompleteCount").clone()}
}

/// The season level of gear that drops while the player has Season Levels (TbEquipDropBlessLevelInfo): by rank, then by the
/// player's Season Level from 1, [lowest, highest].
pub fn drop_bless(w: &World) -> Val {
    let mut out: Vec<(String, Vec<Val>)> = Vec::new();
    for r in &w.d.t("TbEquipDropBlessLevelInfo").rows {
        let rank = r.get("PlayerRank").s();
        if out.last().is_none_or(|x| x.0 != rank) { out.push((rank.to_string(), Vec::new())); }
        let list = &mut out.last_mut().unwrap().1;
        assert_eq!(r.get("PlayerBlessLevel").i(), list.len() as i64 + 1, "{rank}: rows are not in level order");
        list.push(arr![r.get("DropEquipBlessMin").clone(), r.get("DropEquipBlessMax").clone()]);
    }
    Val::Obj(out.into_iter().map(|(k, v)| (k, Val::Arr(v))).collect())
}

/// The main quest line (TbTaskInfo, TaskType Main): what each quest pays once and what has to be there first. `region` is the
/// region the quest or the last one before it in its chain asks for, `rank` a rank, `level` a player level, `gear` and
/// `skill` an enhancement level. A quest on a map the planner does not walk is left out, and so is everything after it; so
/// is one whose only gate is another condition.
pub fn main_quests(w: &World) -> Val {
    let tasks = w.d.t("TbTaskInfo");
    let rows: BTreeMap<i64, &Val> = tasks.rows.iter().filter(|r| r.get("TaskType").s() == "Main").map(|r| (r.get("ClassId").i(), r)).collect();
    // (region, rank, [level, gear, skill]) or None when it cannot be reached
    type Gate = (Option<(i64, i64)>, Option<String>, [i64; 3]);
    fn gate(w: &World, rows: &BTreeMap<i64, &Val>, id: i64, depth: usize) -> Option<Gate> {
        let r = rows.get(&id)?;
        if depth > rows.len() { return None; }
        let mut g: Gate = (None, None, [0; 3]);
        let start = r.get("AcquestCondition");
        for before in start.get("TaskClassIds").arr() {
            let b = gate(w, rows, before.i(), depth + 1)?;
            g = (b.0.or(g.0), b.1.or(g.1), std::array::from_fn(|i| b.2[i].max(g.2[i])));
        }
        for c in [start, r.get("FinishCondition")] {
            if c.get("MapClassId").truthy() {
                let at = (c.get("MapClassId").i(), c.get("Region").i());
                if !w.maps.contains(&at.0) { return None; }
                g.0 = Some(at);
            }
            if c.get("Op").truthy() && c.get("Level").truthy() { g.2[0] = g.2[0].max(c.get("Level").i()); }
            if c.get("SubRank").truthy() { g.1 = Some(c.get("SubRank").s().to_string()); }
        }
        // enhancement quests: one piece at a level, or the chain that leads to them (rewards in Refined Ore)
        let done = r.get("FinishCondition");
        if done.get("EquipPos").truthy() || (done.get("Count").truthy() && done.get("Level").truthy() && r.get("Reward").get("41301").truthy()) {
            g.2[1] = g.2[1].max(done.get("Level").i());
        }
        if done.get("SkillType").truthy() { g.2[2] = g.2[2].max(done.get("Level").i()); }
        let other = [start, done].iter().any(|c| c.get("Ids").truthy() || c.get("ClassId").truthy());
        if other && g.0.is_none() && g.1.is_none() && g.2 == [0; 3] { return None; }
        Some(g)
    }
    let mut out = Vec::new();
    for (id, r) in &rows {
        let items: Vec<Val> = r.get("Reward").obj().iter().map(|(k, v)| arr![k.parse::<i64>().unwrap(), v.clone()]).collect();
        let Some((region, rank, [level, gear, skill])) = gate(w, &rows, *id, 0) else { continue };
        if items.is_empty() { continue; }
        let region = region.map(|(m, r)| arr![m, r]).unwrap_or(Val::Null);
        out.push(obj! {"id" => *id, "region" => region, "rank" => rank.map(|x| Val::from(x.as_str())).unwrap_or(Val::Null), "level" => level, "gear" => gear, "skill" => skill, "items" => items});
    }
    Val::Arr(out)
}

/// The Equipment Cabinet of each season's rank: the grades (TbEquipCabinetEvaluateInfo: score, stat, amount) and what a
/// piece scores by quality and level (TbEquipCabinetScoreInfo), up to the highest item level a rank can wear.
pub fn cabinet(w: &World) -> Val {
    let mut out: Vec<(String, Val)> = Vec::new();
    for r in &w.d.t("TbAstrologicalSeasonConfig").rows {
        let rank = r.get("Rank").s().to_string();
        if !w.era_start.iter().any(|(k, _)| *k == rank) || out.iter().any(|x| x.0 == rank) { continue; }
        let mut grades = Vec::new();
        for g in w.d.t("TbEquipCabinetEvaluateInfo").by("Rank", &Val::from(rank.as_str())) {
            for (stat, v) in g.get("Attribuate").obj() { grades.push(arr![g.get("Score").clone(), stat.clone(), v.clone()]); }
        }
        let score: Vec<Val> = w.d.t("TbEquipCabinetScoreInfo").by("RankLimit", &Val::from(rank.as_str())).iter()
            .map(|x| arr![x.get("Level").clone(), x.get("Score").clone()]).collect();
        if !grades.is_empty() { out.push((rank, obj! {"grades" => grades, "score" => score})); }
    }
    Val::Obj(out)
}

/// The guild's shared economy: buildings (TbLegionMapBuildingLevelInfo, one row = a level's stats and what the NEXT level
/// costs and asks), the hall's rank gate (TbLegionMapBuildingLevelPartInfoHall), the player glyphs of the Library
/// (TbLegionMapSkillInfo / StudyLevelInfo) and the settings that pace them (TbGameSettings.LegionMapSetting).
pub fn guild_map(w: &World) -> Val {
    let gs = w.d.t("TbGameSettings").rows[0].get("LegionMapSetting").clone();
    let limit = |kind: &str| w.d.t("TbLegionMapHangUpInfo").rows.iter().find(|r| r.get("HangUpType").s() == kind).expect("guild job").get("HangUpMemberLimit").clone();
    let names: BTreeMap<i64, String> = w.d.t("TbLegionMapBuildingInfo").rows.iter().map(|r| (r.get("Id").i(), r.get("Type").s().to_string())).collect();
    let levels: Vec<Val> = w.d.t("TbLegionMapBuildingLevelInfo").rows.iter().map(|r| {
        let asks: Vec<Val> = r.get("UpgradeConditions").arr().iter()
            .map(|c| arr![c.get("BuildingType").clone(), c.get("Level").clone(), c.get("Exclud").clone()]).collect();
        arr![names[&r.get("Id").i()].clone(), r.get("Level").clone(), r.get("UpgradeCost").clone(), r.get("UpgradeProgressValue").clone(), r.get("Props").clone(), asks]
    }).collect();
    let hall: Vec<Val> = w.d.t("TbLegionMapBuildingLevelPartInfoHall").rows.iter().map(|r| arr![r.get("Level").clone(), r.get("UpgradeRankCondition").clone()]).collect();
    let skills = w.d.t("TbLegionMapSkillInfo");
    let glyphs: Vec<Val> = w.d.t("TbLegionMapSkillStudyLevelInfo").rows.iter().filter(|r| !r.get("PlayerProps").obj().is_empty()).map(|r| {
        let k = skills.one("SkillClassId", r.get("SkillClassId").i());
        arr![r.get("SkillClassId").clone(), r.get("Level").clone(), r.get("LevelUpCost").clone(), r.get("TotalValue").clone(), r.get("PlayerProps").clone(),
            k.get("UnlockLevel").clone(), k.get("TermSkillArr").clone()]
    }).collect();
    let free = w.d.t("TbLegionDonateInfo").rows.iter().find(|r| r.get("Times").i() == 1).expect("free donation").clone();
    obj! {
        "period" => gs.get("HangUpSettlePeriodic").clone(),
        "start" => gs.get("DefaultItems").clone(),
        "built" => Val::Arr(gs.get("DefaultBuildingIds").arr().iter().map(|i| Val::Str(names[&i.i()].clone())).collect()),
        "build_crew" => limit("BuildingUpgrade"),
        "study_crew" => limit("Study"),
        "donation" => free,
        "levels" => Val::Arr(levels),
        "hall_rank" => Val::Arr(hall),
        "glyphs" => Val::Arr(glyphs),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn main_quests_wait_for_their_chain() {
        let w = World::load(crate::data::Data::new(std::path::PathBuf::from("../..")));
        let all = main_quests(&w);
        let of = |id: i64| all.arr().iter().find(|q| q.get("id").i() == id).cloned();
        let q = of(1020).unwrap();
        assert_eq!((q.get("region").at(0).i(), q.get("region").at(1).i()), (10, 3));
        // 1070 asks for a Fantasia Ascent layer: it waits for the region of the quest before it
        assert_eq!(of(1070).unwrap().get("region").at(0).i(), 11);
        assert_eq!(of(2186).unwrap().get("gear").i(), 15);
        assert_eq!(of(2035).unwrap().get("rank").s(), "Silver1");
        assert_eq!((of(2001).unwrap().get("level").i(), of(2230).unwrap().get("level").i(), of(2221).unwrap().get("skill").i()), (20, 38, 15));
        assert!(of(2225).is_none(), "its gate is not one the planner knows");
        assert!(of(2500).is_none(), "map 16 is not walked");
    }
}
