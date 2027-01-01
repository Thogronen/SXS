//! `level_achievements` and `partner_achievements` (not in the Python exporter). Claim rules follow the client's
//! AchievementRawInfoParser and AchievementDataLevelUp.GenerateCycleData.
use crate::arr;
use crate::val::Val;
use crate::world::World;

/// CompleteParams / GroupParams are `{Name:number}`; 0 when the string is empty.
fn param(row: &Val, column: &str, name: &str) -> i64 {
    let s = row.get(column).s().trim();
    if s.is_empty() {
        return 0;
    }
    s.strip_prefix('{')
        .and_then(|x| x.strip_suffix('}'))
        .and_then(|x| x.strip_prefix(name))
        .and_then(|x| x.strip_prefix(':'))
        .and_then(|x| x.trim().parse().ok())
        .unwrap_or_else(|| panic!("achievement {}: {column} is not {{{name}:n}}: {s}", row.get("Id").i()))
}

fn items(row: &Val) -> Val {
    Val::Arr(row.get("Reward").obj().iter().map(|(k, v)| arr![k.parse::<i64>().unwrap(), v.i()]).collect())
}

fn rows_of<'a>(rows: &'a [Val], kind: &str) -> Vec<&'a Val> {
    let mut out: Vec<&Val> = rows.iter().filter(|r| r.get("AchievementType").s() == kind).collect();
    out.sort_by_key(|r| r.get("Id").i());
    out
}

/// The free track of the growth funds that are open from the start (T: groups with no activity, so not a season's),
/// each step claimed at its player level, in the level award layout. A: the free track needs no purchase. Funds only
/// open to a test server are left out; the paid track is not counted.
pub fn growth_funds(w: &World) -> Vec<Val> {
    let groups: Vec<i64> = w.d.t("TbActivityGrowthFundGroupInfo").rows.iter()
        .filter(|g| g.get("ActivityId").i() == 0).map(|g| g.get("GroupId").i()).collect();
    let funds: Vec<i64> = w.d.t("TbActivityGrowthFundInfo").rows.iter()
        .filter(|f| groups.contains(&f.get("GroupId").i()) && !f.get("OpenCondition").has("ReleaseTypes"))
        .map(|f| f.get("FundId").i()).collect();
    w.d.t("TbActivityGrowthFundRewardInfo").rows.iter()
        .filter(|r| funds.contains(&r.get("FundId").i()))
        .map(|r| {
            let items: Vec<Val> = r.get("Rewards").obj().iter().map(|(k, v)| arr![k.parse::<i64>().unwrap(), v.clone()]).collect();
            arr![r.get("TargetVal").i(), 0i64, 1i64, Val::Arr(items)]
        })
        .collect()
}

/// [[player level, repeat step (0 = once), repeat count, [[item, count]]]]. A group's row with a CycleCount is claimed
/// once at its own level; the rows after it with an increment take turns, CycleCount rounds of them.
pub fn level_achievements(w: &World) -> Val {
    let table = w.d.t("TbAchievementRawInfo");
    let rows = rows_of(&table.rows, "LevelUp");
    let group = |r: &Val| r.get("Group").i();
    let increment = |r: &Val| param(r, "CycleIncrementParams", "Level");
    let mut out = Vec::new();
    for r in &rows {
        let cycles = r.get("CycleCount").i();
        if cycles == 0 && !r.get("CycleIncrementParams").s().is_empty() {
            continue;
        }
        let start = param(r, "CompleteParams", "Level");
        out.push(arr![start, 0i64, 1i64, items(r)]);
        if cycles > 0 {
            let turn: Vec<&&Val> =
                rows.iter().filter(|x| group(x) == group(r) && x.get("CycleCount").i() == 0 && increment(x) > 0).collect();
            let step: i64 = turn.iter().map(|x| increment(x)).sum();
            let mut level = start;
            for x in turn {
                level += increment(x);
                out.push(arr![level, step, cycles, items(x)]);
            }
        }
    }
    Val::Arr(out)
}

/// [[partner name, affinity level, [[item, count]]]] in the order of `partners`.
pub fn partner_achievements(w: &World, partners: &[(i64, String)]) -> Val {
    let table = w.d.t("TbAchievementRawInfo");
    let rows = rows_of(&table.rows, "NpcFriendshipLevel");
    let mut out = Vec::new();
    for (npc, name) in partners {
        for r in rows.iter().filter(|r| param(r, "GroupParams", "NpcClassId") == *npc) {
            assert!(r.get("CycleCount").i() == 0, "achievement {} repeats", r.get("Id").i());
            out.push(arr![name.clone(), param(r, "CompleteParams", "Level"), items(r)]);
        }
    }
    Val::Arr(out)
}

/// {badge: points}: what one pull of each relic box adds to the box points (TbGachaInfo.RewardScoreId, TbChestInfo.Rewards).
pub fn box_points(w: &World) -> Val {
    let chests = w.d.t("TbChestInfo");
    let mut out = Vec::new();
    for g in &w.d.t("TbGachaInfo").rows {
        if g.get("ScoreAchievementType").s() != "PreciousChestScoreCount" {
            continue;
        }
        let points = chests.one("ClassId", g.get("ChestId").i()).get("Rewards").get(&g.get("RewardScoreId").key()).clone();
        out.push((g.get("CostItemId").key(), points));
    }
    assert!(!out.is_empty(), "no relic box pays points");
    Val::Obj(out.into_iter().collect())
}

/// How many dishes are known from the start, on each island, and by each recipe (TbCookingInfo.Condition; C: GetLearnedCount).
pub fn dishes_known(w: &World) -> Val {
    let (mut start, mut island, mut recipe) = (0i64, std::collections::BTreeMap::<i64, i64>::new(), std::collections::BTreeMap::<i64, i64>::new());
    for r in &w.d.t("TbCookingInfo").rows {
        let c = crate::or_json(r.get("Condition"), "{}");
        if c.get("MapClassId").truthy() { *island.entry(c.get("MapClassId").i()).or_insert(0) += 1; }
        else if c.get("ClassId").truthy() { *recipe.entry(c.get("ClassId").i()).or_insert(0) += 1; }
        else { start += 1; }
    }
    let rows = |m: std::collections::BTreeMap<i64, i64>| Val::Arr(m.into_iter().map(|(k, n)| arr![k, n]).collect());
    crate::obj! {"start" => start, "island" => rows(island), "recipe" => rows(recipe)}
}

/// The stages of the Bond Odyssey in order: [season, recommended Power, rank, season score, [[item, flat, times the rank]]]
/// (TbNpcAdventureInfo; each is won once and pays its stage's awards).
pub fn odyssey(w: &World) -> Val {
    let (table, stages) = (w.d.t("TbNpcAdventureInfo"), w.d.t("TbStageInfo"));
    let mut rows: Vec<&Val> = table.rows.iter().collect();
    rows.sort_by_key(|r| (r.get("MapGroupId").i(), r.get("RegionId").i(), r.get("NodeId").i()));
    Val::Arr(rows.into_iter().map(|r| {
        let mut pays = Vec::new();
        for rule in stages.one("Id", r.get("StageId").clone()).get("Awards").arr() {
            for x in crate::regions::rule_rewards(w, rule) {
                if let Some(i) = x.item { pays.push(if x.ranked { arr![i, 0.0f64, x.value] } else { arr![i, x.value, 0.0f64] }); }
            }
        }
        arr![r.get("Season").i(), r.get("SeasonStageCombatRating").i(), r.get("SeasonSubRank").clone(), r.get("SeasonScore").i(), Val::Arr(pays)]
    }).collect())
}

/// The number after `name:` in a params string such as `{ItemId:115,SourceOperate:'x'}`; None when absent.
fn field(row: &Val, column: &str, name: &str) -> Option<i64> {
    let s = row.get(column).s();
    let at = s.find(&format!("{name}:"))? + name.len() + 1;
    s[at..].chars().take_while(|c| c.is_ascii_digit()).collect::<String>().parse().ok()
}

/// [[counter, first threshold, repeat step (0 = once), repeat count, [[item, count]]]]: achievements on things the
/// planner counts. Repeating rows follow the level awards' claim rule. A: a daily dungeon is taken to reach grade S
/// on Normal once its island is entered (as the gear source assumes); the higher difficulties are not claimed.
pub fn counter_achievements(w: &World) -> Val {
    const KINDS: [(&str, &str, &str); 40] = [
        ("SkillGacha", "prayers", "Count"),
        ("SkillGachaScoreCount", "prayers", "Count"),
        ("TotalProfessionLevel", "class_levels", "Level"),
        ("CostItem", "spent", "Count"),
        ("DailyDungeonGetRewardCount", "dungeon_days", "Count"),
        ("MapGroupProgress", "map", "Progress"),
        ("DemonBattlefield", "demon", "Layer"),
        ("PetGacha", "pet_rolls", "Count"),
        ("PetMaxExpCost", "pet_xp", "Count"),
        ("NpcAdventureTravelFinishedCount", "trips", "Count"),
        // Premium Prayers, the points and the pulls of the relic boxes, Elemental boxes, the season's Astral Pact score
        ("SkillSeniorGacha", "premium", "Count"),
        ("SkillSeniorGachaScoreCount", "premium", "Count"),
        ("PreciousChestScoreCount", "box_points", "Count"),
        ("PreciousChestGacha", "box_pulls", "Count"),
        ("OpenElementChestCount", "element_pulls", "Count"),
        ("PetGachaScoreCount", "pet_points", "Count"),
        ("AstrologicalScoreCount", "season_score", "Score"),
        // Dawnium spent, gem merges, Conquest and Arena attempts; and what the whole server has to reach. A: the best of the
        // server is never behind this account, so those are paid when the account itself is there
        ("ShopScoreCount", "shop_score", "Count"),
        ("GemMergeCount", "gem_merges", "Count"),
        ("LegionBossBattleCount", "conquest", "Count"),
        ("ArenaChallengeCount", "arena_fights", "Count"),
        ("AllMapGroupProgressTop", "map", "MapGroupProgress"),
        ("DemonBattlefieldTop", "demon", "Layer"),
        // ore broken with a tool, by the tool; gear melted; dishes and skill quality known; relic stars; aptitude of all Fantomons
        ("MopUpBreak", "broken", "Count"),
        ("EquipSplitCount", "melted", "Count"),
        ("CookingLearnedCount", "dishes", "Count"),
        ("SkillScoreCount", "skill_points", "Count"),
        ("TreasureStarCount", "relic_stars", "Count"),
        ("PetMaxAbility", "aptitude", "Count"),
        // days and attempts of what is played daily or weekly
        ("JoinSecretAreaDayCount", "crucible_days", "Count"),
        ("JoinJointStrikeDayCount", "mirage_days", "Count"),
        ("VoidFissureAwardCount", "rifts", "Count"),
        ("LegionFightJoinBattleCount", "clash_attacks", "Count"),
        ("TeamChallengeJoin", "tournaments", "Count"),
        ("TeamChallengeGuess", "guesses", "Count"),
        ("FriendGacha", "affection", "Count"),
        ("FriendGachaScoreCount", "affection", "Count"),
        // stages of the Odyssey, and the server's best there and in Conquest
        ("NpcAdventureNode", "odyssey", "Count"),
        ("NpcAdventureNodeTop", "odyssey", "Count"),
        ("LegionBossProgressTop", "conquest_floor", "Layer"),
    ];
    let table = w.d.t("TbAchievementRawInfo");
    let mut out = Vec::new();
    for (kind, counter, name) in KINDS {
        let rows = rows_of(&table.rows, kind);
        for r in &rows {
            let cycles = r.get("CycleCount").i();
            if cycles == 0 && !r.get("CycleIncrementParams").s().is_empty() {
                continue;
            }
            let counter = match counter {
                "spent" => format!("spent:{}", field(r, "GroupParams", "ItemId").expect("CostItem without an item")),
                "map" => format!("map:{}", field(r, "GroupParams", "MapGroupId").expect("map achievement without a map")),
                "season_score" => format!("season_score:{}", field(r, "GroupParams", "SeasonId").expect("season score without a season")),
                "demon" => format!("demon:{}", field(r, "GroupParams", "EntryIndex").expect("layer achievement without a track")),
                "broken" => {
                    let of = r.get("GroupParams").s();
                    let realms = w.d.t("TbMopUpDungeonInfo");
                    let realm = realms.rows.iter().find(|d| of.contains(&format!("'{}'", d.get("Type").s()))).expect("ore achievement without a realm");
                    format!("broken:{}", realm.get("CostDict").obj().iter().next().expect("realm without a tool").0)
                }
                c => c.to_string(),
            };
            // a repeating row with no threshold of its own comes one increment after the group's last single step
            let start = field(r, "CompleteParams", name).unwrap_or_else(|| {
                let last = rows.iter().filter(|x| x.get("Group").i() == r.get("Group").i()).filter_map(|x| field(x, "CompleteParams", name)).max().unwrap_or(0);
                last + field(r, "CycleIncrementParams", name).unwrap_or_else(|| panic!("achievement {}: no {name}", r.get("Id").i()))
            });
            out.push(arr![counter.clone(), start, 0i64, 1i64, items(r)]);
            if cycles > 0 {
                let turn: Vec<&&Val> = rows.iter().filter(|x| x.get("Group").i() == r.get("Group").i()
                    && x.get("CycleCount").i() == 0 && field(x, "CycleIncrementParams", name).is_some_and(|n| n > 0)).collect();
                let step: i64 = turn.iter().filter_map(|x| field(x, "CycleIncrementParams", name)).sum();
                let mut at = start;
                for x in turn {
                    at += field(x, "CycleIncrementParams", name).unwrap_or(0);
                    out.push(arr![counter.clone(), at, step, cycles, items(x)]);
                }
            }
        }
    }
    let battles = w.d.t("TbDailyDungeonBattleInfo");
    // the server's milestones (4, 40 and 100 teams at S) pay everyone to whom the dungeon is open (C: DailyDungeonCountryAchievementRedDotItem)
    for r in rows_of(&table.rows, "DailyDungeonPersonalGrade").into_iter().chain(rows_of(&table.rows, "DailyDungeonGradeTop")) {
        let hard = r.get("GroupParams").s().contains("'Hard'");
        if !hard && !r.get("GroupParams").s().contains("'Normal'") {
            continue;
        }
        let id = field(r, "GroupParams", "DungeonId").expect("grade achievement without a dungeon");
        let Some(b) = battles.first("DungeonBattleId", &Val::Int(id)) else { continue };
        // the Power the Normal run asks for, where the table has an entry condition
        let gate = b.get("EntryConditionIdDict").get("Normal");
        let rating = if gate.truthy() {
            let c = crate::or_json(w.d.t("TbConditionInfo").one("ClassId", gate.clone()).get("Condition"), "{}");
            if c.get("CombatRating").truthy() { c.get("CombatRating").f() } else { 0.0 }
        } else { 0.0 };
        let of = if r.get("AchievementType").s() == "DailyDungeonGradeTop" { "_teams" } else { "" };
        out.push(arr![format!("{}{of}:{}:{}", if hard { "hard" } else { "grade" }, b.get("EntryMapClassId").i(), rating as i64), 1i64, 0i64, 1i64, items(r)]);
    }
    Val::Arr(out)
}
