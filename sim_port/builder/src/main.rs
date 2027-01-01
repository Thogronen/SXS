//! Data builder: the Rust port of scripts\export_planner_model.py and what it pulls in.
//!
//!   sxs-builder build <data root> <out model.json> [--rules <out rules.json>] [--cached-regions] [--python-parity] [--opened yyyy-mm-dd] [--dated none|ids]
//!   sxs-builder compare <a.json> <b.json>
mod account;
mod achievements;
mod chests;
mod data;
mod economy;
mod event_export;
mod events;
mod extras;
mod fight_rules;
mod fighter;
mod partner_rewards;
mod pet_roll;
mod regions;
mod table_rules;
mod unlock;
mod val;
mod world;

use std::collections::BTreeSet;
use std::path::PathBuf;
use std::process::ExitCode;
use val::{Val, NULL};
use world::*;

/// engine\data\rules.json (scripts\engine_export.py): the fight constants.
fn rules(w: &World) -> Val {
    let settings = w.d.t("TbGameSettings");
    let battle = settings.rows[0].get("Battle");
    let setting = |name: &str, default: f64| {
        let v = battle.get(name);
        if v.is_null() {
            Val::Float(default)
        } else if v.f().abs() > 10.0 {
            Val::Float(v.f() / 10000.0)
        } else {
            v.clone()
        }
    };
    let mut offsets: Vec<(i64, f64)> = w
        .d
        .t("TbFightLevelOffsetDamageInfo")
        .rows
        .iter()
        .map(|r| (r.get("LevelOffset").i(), r.get("DamageScale").f() / 10000.0))
        .collect();
    offsets.sort_by_key(|x| x.0);
    offsets.dedup_by(|b, a| {
        let same = a.0 == b.0;
        if same {
            a.1 = b.1;
        }
        same
    });
    let rank = account::rank_of_name(SUBRANK);
    let scale = w
        .d
        .t("TbFightRankOffsetDamageInfo")
        .rows
        .iter()
        .filter(|r| r.get("Rank").s() == rank)
        .map(|r| r.get("DamageScale").f() / 10000.0)
        .last()
        .unwrap_or(0.0);
    assert_eq!(subranks()[SUBRANK_IDX], SUBRANK);
    obj! {
        "FIXED_LIMIT" => setting("FixedDmgLimitPercent", 0.5), "MIN_CRIT" => setting("MinCritPowerPercent", 1.3),
        "MIN_BLOCK" => setting("MinBlockValuePercent", 1.3), "PVP_GAP" => PVP_GAP, "ELEMENTS" => ELEMENTS.to_vec(),
        "LEVEL_OFFSET" => offsets.iter().map(|x| arr![x.0, x.1]).collect::<Vec<Val>>(),
        "PLAYER_RANK_SCALE" => scale, "READY_AT_START" => READY_AT_START.to_vec(),
    }
}

fn build(w: &World, cached_regions: bool) -> (Val, Val) {
    let d = &w.d;
    let have_placements = d.path("data/entities/map_instances.jsonl").exists() && d.path("work/cfg/unlock").exists();
    let stat = if cached_regions || !have_placements {
        eprintln!("regions read from data/planner_regions.json{}", if cached_regions { "" } else { " (no placement files here)" });
        regions::from_cache(w)
    } else {
        regions::build_static(w)
    };
    let text = account::SkillText::load(w);
    let fights = account::fights(w, &text, &stat);
    let (prof, level_props) = account::prof(w);
    let (kit, kit_rps) = account::kit(w, &text);

    let mut ids: BTreeSet<i64> = [1, 3, 50, 1801, 2010, 2051, 1200, 1210, 1211, 1212, 1213, 1214, 1215, 4030, 4031, 4032, 4033,
        4100, 4101, 4102, 4104, 5080, 5081, 5082].into_iter().collect();
    ids.extend((1000..1019).chain(1050..1069).chain(1100..1109).chain(1301..1308).chain(1351..1358).chain(1150..1181).chain(1250..1261).chain([1299]).chain(1500..1519).chain(1550..1569));
    ids.extend(level_props);
    ids.extend(fights.role.values().map(|v| v.i()));
    ids.extend(w.comp_curve.values().copied());
    ids.extend(fights.rank_props.iter().copied());
    ids.extend(kit_rps);
    let partners = if w.parity { Vec::new() } else { unlock::unlock(w) };
    ids.extend(partners.iter().map(|p| p.0));

    let seasons = account::seasons(w);
    let rules = rules(w);
    let rows = |id: &str, key: &str, value: &str| -> Val {
        let mut m = val::OMap::new();
        for r in &d.t(id).rows {
            m.set(r.get(key).key(), r.get(value).clone());
        }
        val::omap_obj(&m)
    };
    let bed = {
        let mut m = val::OMap::new();
        for r in d.t("TbFurnitureLevelRuleInfo").by("Id", &Val::Int(2)) {
            m.set(r.get("Level").key(), r.get("LevelNum").clone());
        }
        val::omap_obj(&m)
    };
    let slot = {
        let mut m = val::OMap::new();
        for r in &d.t("TbSkillSlotUpgradeMaterialInfo").rows {
            m.set(r.get("Level").key(), r.get("LevelCostItems").get("42200").clone());
        }
        val::omap_obj(&m)
    };
    let first = |v: Val| Val::Arr(v.arr().iter().take(w.max_lv + 1).cloned().collect());
    let companions = Val::Obj(
        w.map_companions
            .iter()
            .map(|(m, v)| {
                (m.to_string(), Val::Arr(v.iter().map(|n| arr![n.clone(), w.comp_curve[n]]).collect()))
            })
            .collect(),
    );
    let pairs = |a: &[(i64, i64)], b: &[(i64, i64)]| Val::Arr(a.iter().chain(b).map(|x| arr![x.0, x.1]).collect());
    let mut floats: Vec<String> = w.floats.iter().cloned().collect();
    floats.sort();
    let quality = table_rules::quality(&w);
    let assumed = obj! {
        "class_lv" => pairs(&CLASS_LV, &CLASS_LV_LATER), "affinity" => pairs(&DAY1_AFFINITY, &AFF_LATER),
        "quality" => quality, "s_rank" => false,
    };
    let items = Val::Obj(w.items.iter().map(|(k, v)| (k.to_string(), v.name.clone())).collect());

    let mut model: Vec<(String, Val)> = Vec::new();
    let mut put = |k: &str, v: Val| model.push((k.to_string(), v));
    put("schema", "sxs-planner-model-v1".into());
    put("level_exp", first(w.level_exp(1)));
    put("pet_exp", first(w.level_exp(2)));
    put("friend", account::friendship(w));
    put("bed", bed);
    put("ranks", account::ranks(w));
    put("era_start", val::omap_obj(&{
        let mut m = val::OMap::new();
        for (k, v) in w.era_start.iter() {
            m.set(k.clone(), Val::Int(*v));
        }
        m
    }));
    put("seasons", Val::Arr(seasons.iter().map(|s| s.out.clone()).collect()));
    put("promo_areas", promo_areas(w));
    put("daily_nodes", economy::daily_nodes(w));
    put("daily_tasks", events::daily_tasks(w));
    put("mop_up", economy::mop_up(w));
    put("gear_sources", economy::gear_sources(w));
    put("dawnium_offers", economy::dawnium_offers(w));
    put("events", events::events(w, &seasons));
    put("hunt", if w.parity { Val::Arr(vec![]) } else { events::hunts(w, &seasons) });
    if !w.parity { put("bingo", events::bingos(w, &seasons)); }
    put("relic_fight", relic_fight(w));
    put("income_relics", income_relics(w));
    put("monster_special", monster_special(w));
    put("travel", travel(w));
    put("standard_trees", fighter::standard_trees(w));
    put("gems", gems(w));
    put("refine", table_rules::refine(w));
    put("arena", economy::arena(w));
    put("prayer", events::prayer(w));
    put("guild", economy::guild_shop(w));
    put("general_shop", economy::general_shop(w));
    put("power_ach", economy::power_achievements(w));
    put("upg", rows("TbEquipUpgradeMatInfo", "UpgradeLevel", "Items"));
    put("slot", slot);
    put("items", items);
    put("daily_login", rows("TbDailyRewardInfo", "Days", "Reward"));
    put("maps", w.maps.clone().into());
    put("regions", regions::regions(w, &stat));
    put("companions", companions);
    put("day1_partners", DAY1_PARTNERS.to_vec().into());
    put("partner_stats", account::partner_stats(w));
    put("stages", fights.stages);
    put("groups", fights.groups);
    put("skills", fights.skills);
    put("role", fights.role);
    put("curves", account::curves(w, &ids));
    put("floats", floats.into());
    put("rules", rules.clone());
    put("gear", account::gear(w));
    put("prof", prof);
    put("resonance", account::resonance(w));
    put("kit", kit);
    put("suits", suit_pool(w));
    put("island", economy::island(w));
    put("gifts", economy::gifts(w));
    put("sand_ach", economy::sand_achievements(w));
    put("rating", account::rating_tables(w));
    put("classes", account::class_data(w));
    put("journals", economy::journals(w));
    put("vault", economy::vault_offers(w));
    put("market", economy::market(w));
    put("affection", economy::affection(w));
    put("relics", account::relics(w));
    put("commissions", events::commissions(w));
    put("appearance", account::appearance(w));
    put("appearance_items", account::appearance_items(w));
    put("dishes", economy::dishes(w));
    put("ingredient_nodes", economy::ingredient_nodes(w));
    put("quick_sources", economy::quick_sources(w));
    put("recipe_prices", economy::recipe_prices(w));
    put("table_rules", table_rules::table_rules(w));
    put("assumed", assumed);
    if !w.parity {
        put("astral_ladder", astral_ladder(w));
        put("side_statues", regions::side_statues(w));
        put("side_areas", regions::side_areas(w));
        put("gap", fight_rules::gap(w));
        put("chests", chests::chests(w));
        put("prizes", events::prizes(w));
        put("worth", chests::worth(w, events::prayer(w).get("voucher_shards").i()));
        put("home_rewards", chests::home_rewards(w));
        put("crops", chests::crops(w));
        put("pet_roll", pet_roll::pet_roll(w));
        put("pet_shop", pet_roll::pet_shop(w));
        let names: Vec<(i64, String)> = partners.iter().map(|p| (p.1, p.2.clone())).collect();
        put("partner_rewards", partner_rewards::partner_rewards(w, &names));
        let mut awards = achievements::level_achievements(w).arr().to_vec();
        awards.extend(achievements::growth_funds(w));
        put("level_achievements", Val::Arr(awards));
        put("counter_achievements", achievements::counter_achievements(w));
        put("box_points", achievements::box_points(w));
        let set = &w.d.t("TbGameSettings").rows[0];
        put("counted_by", obj! {"shop_score" => set.get("ShopScoreByCostOneDiamondItem").clone(), "conquest" => set.get("LegionBossDailyChallengeTimes").clone(),
            "arena_fights" => crate::or_json(set.get("ArenaSetting"), "{}").get("InitChallengeCount").clone(),
            "broken" => economy::ore_broken(w), "dishes" => achievements::dishes_known(w),
            "rifts_a_week" => set.get("VoidFissureWeeklyRewardTimes").clone(),
            "clash_attacks_a_week" => w.d.t("TbLegionFightPeriodInfo").rows.iter().filter(|r| r.get("PhaseStatus").key() == "Start").count() as i64
                * crate::or_json(set.get("LegionFightSettings"), "{}").get("MemberAttackCount").i(),
            "aptitude" => { let p = crate::or_json(set.get("PetSetting"), "{}"); arr![p.get("PetAbilityPowerLevel").i(), p.get("PetAbilityPowerCount").i()] }});
        put("odyssey", achievements::odyssey(w));
        put("demon", economy::demon_battlefield(w));
        put("daily_events", economy::daily_events(w));
        put("home_visitors", economy::home_visitors(w));
        put("weekly_tasks", events::weekly_tasks(w, &seasons));
        put("partner_achievements", achievements::partner_achievements(w, &names));
        put("unlock", Val::Arr(partners.into_iter().map(|p| p.3).collect()));
        put("trade_tax", trade_tax(w));
        put("destiny_fruit", destiny_fruit(w));
        put("destiny_score", destiny_score(w));
        put("destiny_sources", economy::destiny_sources(w));
        put("season_config", season_config(w));
        put("legion_library", extras::legion_library(w));
        put("guild_map", extras::guild_map(w));
        put("cabinet", extras::cabinet(w));
        put("quest_scroll", extras::quest_scroll(w));
        put("main_quests", extras::main_quests(w));
        put("drop_bless", extras::drop_bless(w));
        put("companion_talents", extras::companion_talents(w));
        put("plot_tools", extras::plot_tools(w));
        put("guild_boss", extras::guild_boss(w));
        put("guild_war_results", extras::guild_war_results(w));
        put("bounties", extras::bounties(w));
        put("team_challenges", extras::team_challenges(w));
        put("side_islands", extras::side_islands(w));
        put("timed_mail", extras::timed_mail(w));
        put("season_sign", extras::season_sign(w));
        put("seven_day_scores", extras::seven_day_scores(w));
        put("demon_king", extras::demon_king(w));
    }
    (Val::Obj(model), rules)
}

/// Progressive monthly tax brackets (TbTradeTaxRateInfo): [[source, money_id, start, end, normal_pct, priv_pct]].
fn trade_tax(w: &World) -> Val {
    Val::Arr(w.d.t("TbTradeTaxRateInfo").rows.iter().map(|r| arr![
        r.get("TradeSource").clone(), r.get("MoneyId").clone(),
        r.get("IncomeStart").clone(), r.get("IncomeEnd").clone(),
        r.get("NormalTaxRate").clone(), r.get("PrivilegeTaxRate").clone()
    ]).collect())
}

/// Destiny Fruit (115): Arborisfatum hourly output & cap (TbHangUpInfo/RewardInfo 100), LastMapRefreshOnly groups,
/// and per-island relic groups (TbMapEntityGroupInfo rows 1100..=1126, MapClassId 11..=25).
fn destiny_fruit(w: &World) -> Val {
    let hu_t = w.d.t("TbHangUpInfo");
    let hu = hu_t.one("Id", 100i64);
    let hr_t = w.d.t("TbHangUpRewardInfo");
    let hr = hr_t.one("Id", hu.get("RewardId").i());
    let hourly = hr.get("HourlyOutput").f();
    let cap_hours = hu.get("InitialExtraRewardSeconds").f() / 3600.0;
    let mut last_only: Vec<i64> = Vec::new();
    let mut relic_pools: val::OMap<i64, Vec<Val>> = val::OMap::new();
    for r in &w.d.t("TbMapEntityGroupInfo").rows {
        let id = r.get("Id").i();
        if r.get("LastMapRefreshOnly").truthy() { last_only.push(id); }
        let g = r.get("Group").i();
        if matches!(g, 1100 | 1101 | 1102) {
            let map = r.get("FilterCondition").get("MapClassId").i();
            if map > 0 {
                let item = r.get("ExtraDataInfos").at(0).get("AwardItemIds").at(0).i();
                relic_pools.entry(map, Vec::new).push(arr![g, item]);
            }
        }
    }
    last_only.sort();
    obj! {
        "hourly" => Val::Float(hourly),
        "daily" => Val::Float(hourly * 24.0),
        "cap_hours" => Val::Float(cap_hours),
        "last_map_only_groups" => last_only,
        "relic_pools" => Val::Obj(relic_pools.iter().map(|(k, v)| (k.to_string(), Val::Arr(v.clone()))).collect()),
    }
}

/// Fixed personal Destiny Score threshold rewards (TbDestinyScoreAwardInfo, Type = Gameplay).
fn destiny_score(w: &World) -> Val {
    Val::Arr(w.d.t("TbDestinyScoreAwardInfo").rows.iter()
        .filter(|r| r.get("Type").s() == "Gameplay")
        .map(|r| arr![r.get("Season").clone(), r.get("Grade").clone(), r.get("Score").clone(), r.get("AwardItems").clone()])
        .collect())
}

/// Season -> Astral Pact conversion & score weights (TbAstrologicalSeasonConfig).
fn season_config(w: &World) -> Val {
    Val::Arr(w.d.t("TbAstrologicalSeasonConfig").rows.iter().map(|r| obj! {
        "season" => r.get("Season").clone(),
        "rank" => r.get("Rank").clone(),
        "base_award" => r.get("BaseBlessAwardCount").clone(),
        "score_per_mat" => r.get("SourceStarRateMatrial").clone(),
        "w_player" => r.get("BlessPlayerLevelScoreRate").clone(),
        "w_equip" => r.get("BlessEquipLevelScoreRate").clone(),
        "w_relic" => r.get("BlessTreasureLevelScoreRate").clone(),
        "w_skill" => r.get("BlessSkillLevelScoreRate").clone(),
        "w_pet" => r.get("BlessPetLevelScoreRate").clone(),
        "gems" => r.get("InlayGemCount").clone(),
    }).collect())
}

/// The whole Astral Pact ladder: [[pact level, material cost, {prop: value}]], values as in the table.
fn astral_ladder(w: &World) -> Val {
    let mut rows = w.d.t("TbAstrologicalLevelInfo").rows.clone();
    rows.sort_by_key(|r| r.get("Level").i());
    Val::Arr(rows.iter().map(|r| arr![r.get("Level"), r.get("MaterialAmount"), r.get("Attribuate").clone()]).collect())
}

/// {item level: [suit ids]} the drop pieces of that tier can carry (none below 100).
fn suit_pool(w: &World) -> Val {
    let mut out: val::OMap<i64, BTreeSet<i64>> = val::OMap::new();
    for r in &w.d.t("TbEquipInfo").rows {
        if r.get("Level").i() > 0 && !r.get("SuitId").is_null() {
            let set = out.entry(r.get("Level").i(), BTreeSet::new);
            set.extend(r.get("SuitId").obj().iter().map(|(k, _)| k.parse::<i64>().unwrap()));
        }
    }
    Val::Obj(out.iter().filter(|(_, v)| !v.is_empty()).map(|(k, v)| (k.to_string(), v.iter().copied().collect::<Vec<i64>>().into())).collect())
}

/// Where each promotion item is gathered or dropped: item -> [[map, region]].
fn promo_areas(w: &World) -> Val {
    let need: BTreeSet<i64> = w
        .d
        .t("TbPlayerSubRankInfo")
        .rows
        .iter()
        .flat_map(|r| r.get("Items").obj().iter().map(|(k, _)| k.parse::<i64>().unwrap()))
        .collect();
    let mut out: val::OMap<String, Val> = val::OMap::new();
    for r in &w.d.t("TbItemMapLocationInfo").rows {
        let i = r.get("ItemId").i();
        if need.contains(&i) && i > 2 {
            let areas: Vec<Val> = r
                .get("Data")
                .get("AreaDatas")
                .arr()
                .iter()
                .flat_map(|a| a.get("Areas").arr().iter().map(|x| arr![a.get("MapClassId"), x]))
                .collect();
            out.set(i.to_string(), Val::Arr(areas));
        }
    }
    val::omap_obj(&out)
}

// ---------------------------------------------------------------- compare
struct Diff {
    values: usize,
    bad: usize,
    kinds: usize,
    shown: usize,
}

fn differ(d: &mut Diff, path: &str, what: String) {
    d.bad += 1;
    if d.shown < 40 {
        d.shown += 1;
        println!("  {path}: {what}");
    }
}

fn short(v: &Val) -> String {
    let mut s = String::new();
    val::write(v, &mut s);
    if s.chars().count() > 120 {
        s = s.chars().take(120).collect::<String>() + "...";
    }
    s
}

/// Value for value: objects by key in any order, lists in order, numbers bit-equal (1 and 1.0 count as equal,
/// and are tallied separately).
fn compare(d: &mut Diff, path: &str, a: &Val, b: &Val) {
    match (a, b) {
        (Val::Obj(x), Val::Obj(y)) => {
            let ym: std::collections::HashMap<&str, &Val> = y.iter().map(|(k, v)| (k.as_str(), v)).collect();
            for (k, v) in x {
                match ym.get(k.as_str()) {
                    Some(o) => compare(d, &format!("{path}.{k}"), v, o),
                    None => differ(d, &format!("{path}.{k}"), format!("only in first: {}", short(v))),
                }
            }
            let xk: std::collections::HashSet<&str> = x.iter().map(|(k, _)| k.as_str()).collect();
            for (k, v) in y {
                if !xk.contains(k.as_str()) {
                    differ(d, &format!("{path}.{k}"), format!("only in second: {}", short(v)));
                }
            }
        }
        (Val::Arr(x), Val::Arr(y)) => {
            if x.len() != y.len() {
                differ(d, path, format!("length {} vs {}", x.len(), y.len()));
            }
            for (n, (p, q)) in x.iter().zip(y).enumerate() {
                compare(d, &format!("{path}[{n}]"), p, q);
            }
        }
        (Val::Int(x), Val::Float(y)) | (Val::Float(y), Val::Int(x)) => {
            d.values += 1;
            d.kinds += 1;
            if *x as f64 != *y {
                differ(d, path, format!("{} vs {}", short(a), short(b)));
            }
        }
        _ => {
            d.values += 1;
            if a != b {
                differ(d, path, format!("{} vs {}", short(a), short(b)));
            }
        }
    }
}

/// Monsters a relic stat hits harder (TbMonsterSpecialPropTypeInfo): monster -> the stat. The fight engine knows
/// stats 1 to 4; a new one stops the build.
fn monster_special(w: &World) -> Val {
    Val::Obj(w.d.t("TbMonsterSpecialPropTypeInfo").rows.iter().map(|r| {
        let prop = r.get("DmgAdd").s().to_string();
        assert!((1..=4).any(|k| prop == format!("MonsterSpecialProp{k}")), "new monster stat {prop}: add it to the fight engine (battle.rs WEAK)");
        (r.get("MonsterId").i().to_string(), Val::Str(prop))
    }).collect())
}

/// Relics that add to income instead of stats (TbTreasureInfo): item -> what it adds to, and the share added at
/// stars 0..6 (the level curve's value times the star curve).
fn income_relics(w: &World) -> Val {
    let curves = data::Curves::load(&w.d);
    let value = |cid: i64, lv: i64, prop: &str| curves.row(cid, lv).iter().find(|x| &*x.0 == prop).map(|x| x.1 as f64 / 10000.0);
    let mut out = vec![];
    for r in &w.d.t("TbTreasureInfo").rows {
        let Some(prop) = r.get("LevelPropTypes").arr().iter().map(|p| p.s()).find(|p| {
            ["HangUp", "DailyDungeonFinaly", "GemAward", "TravelTreasure", "AddFinallyAwardExp"].iter().any(|k| p.starts_with(k))
        }) else { continue };
        let (Some(base), star) = (value(r.get("LevelPropId").get("0").i(), 1, prop), r.get("StarScalePropId").i()) else { continue };
        let stars: Vec<Val> = (0..7).map(|k| Val::Float(base * value(star, k, prop).unwrap_or(1.0))).collect();
        out.push((r.get("ClassId").i().to_string(), Val::Obj(vec![("prop".into(), Val::Str(prop.into())), ("stars".into(), Val::Arr(stars))])));
    }
    Val::Obj(out)
}

/// Partner adventures (TbGameSettings NpcAdventureSettings): trips a day, the Premium Treats each pays, the extra
/// reward's chance and contents by trip quality, the fruit a fruit tree grows an hour, and the stage that opens them.
/// Assumed: trip quality follows the refresh draw (no pity, no refreshing), and half of a trip's conditions are met.
fn travel(w: &World) -> Val {
    let settings = w.d.t("TbGameSettings");
    let set = settings.rows[0].get("NpcAdventureSettings");
    let n = |key: &str, q: &str| set.get(key).get(q).i() as f64;
    let trips = w.d.t("TbNpcAdventureTravelInfo");
    let pools = w.d.t("TbRewardRuleInfo");
    let qualities: Vec<Val> = ["Blue", "Purple", "Orange", "Gold"].iter().map(|q| {
        let rule = trips.rows.iter().find(|r| r.get("Quality").s() == *q).expect("travel quality").get("ExtraRewardRuleId").i();
        let pool = pools.rows.iter().find(|r| r.get("Id").i() == rule).expect("travel reward rule");
        let (ids, weights, counts) = (pool.get("IdList").arr(), pool.get("WeightList").arr(), pool.get("CountList").arr());
        let total: f64 = weights.iter().map(|x| x.i() as f64).sum();
        let items: Vec<Val> = ids.iter().enumerate().map(|(k, id)| {
            Val::Arr(vec![Val::Int(id.i()), Val::Float(weights[k].i() as f64 / total * counts[k].i() as f64)])
        }).collect();
        let chance = (n("QualityTravelExtraRewardBaseAddDict", q) + n("QualityTravelConditionCountDict", q) / 2.0 * n("QualityTravelExtraRewardConditionAddDict", q)) / 10000.0;
        Val::Obj(vec![
            ("share".into(), Val::Float(n("QualityTravelRefreshProbabilityDict", q) / 10000.0)),
            ("base_add".into(), Val::Float(n("QualityTravelBaseRewardAddDict", q) / 10000.0)),
            ("chance".into(), Val::Float(chance)),
            ("items".into(), Val::Arr(items)),
        ])
    }).collect();
    let stages = w.d.t("TbNpcAdventureInfo");
    let gate = stages.rows.iter().find(|r| r.get("MapGroupId").i() == 11 && r.get("RegionId").i() == 1 && r.get("NodeId").i() == 1).expect("first adventure stage");
    let items = w.d.t("TbItemInfo");
    let fruit = items.rows.iter().find(|r| r.get("ClassId").i() == 56).map_or(0.0, |r| r.get("Effects").arr().first().map_or(0.0, |e| e.get("IncreaseSpeed").f()));
    Val::Obj(vec![
        ("trips".into(), Val::Int(set.get("DailyStartTravelMaxCount").i())),
        ("base_item".into(), Val::Int(set.get("BaseRewardItemId").i())),
        ("base_count".into(), Val::Int(set.get("BaseRewardItemCount").i())),
        ("rank".into(), Val::Str(gate.get("SeasonSubRank").s().into())),
        ("rating".into(), Val::Int(gate.get("SeasonStageCombatRating").i())),
        ("qualities".into(), Val::Arr(qualities)),
        ("fruit_hour".into(), Val::Float(fruit)),
    ])
}

/// Gems: each line's fifteen tiers, what the merge of each tier takes, and when a gear piece's sockets open.
fn gems(w: &World) -> Val {
    let props = w.d.t("TbEquipAttributesPropsInfo");
    let parts = w.d.t("TbGemPartInfo");
    let mut lines = std::collections::BTreeMap::<i64, (Vec<Val>, Vec<Val>)>::new();
    for r in &parts.rows {
        let id = r.get("ClassId").i();
        if !(1..=15).contains(&(id % 100)) { continue; } // the other ids are unused placeholders
        let row = props.rows.iter().find(|x| x.get("Id").i() == r.get("SpecialPropId").i()).expect("gem props");
        let stats = row.get("Props").arr().first().expect("gem stat").clone();
        let line = lines.entry(id - id % 100).or_insert_with(|| (r.get("InlayEquipPos").arr().to_vec(), vec![]));
        line.1.push(Val::Arr(vec![Val::Int(id), stats]));
    }
    let merge: Vec<Val> = w.d.t("TbGemMergeInfo").rows.iter().map(|r| {
        let rate = if r.get("IsHighRankMerge").i() != 0 { r.get("BaseRate").f() / 10000.0 } else { 1.0 };
        Val::Arr(vec![Val::Int(r.get("Rank").i()), Val::Int(r.get("RequireCount").i()), Val::Int(r.get("NeedMaterialRank").i()), Val::Float(rate)])
    }).collect();
    // "a random T3 gem" and the like are items of their own: what each draws, as shares
    let pools: Vec<(String, Val)> = w.d.t("TbRandomRewardInfo").rows.iter().filter(|r| (51001..=51015).contains(&r.get("Id").i())).map(|r| {
        let (ids, weights) = (r.get("IdList").arr(), r.get("WeightOfIdList").arr());
        let total: f64 = weights.iter().map(|x| x.i() as f64).sum();
        let items = ids.iter().enumerate().map(|(k, id)| (id.i().to_string(), Val::Float(weights[k].i() as f64 / total))).collect();
        (r.get("Id").i().to_string(), Val::Obj(items))
    }).collect();
    let conditions = w.d.t("TbConditionInfo");
    // merges of a high tier have a door of their own
    let door = w.d.t("TbFunctionLimitInfo").rows.iter().find(|r| r.get("Type").s() == "HighRankGemMerge").expect("the door of the high merges").get("Condition").clone();
    let door = crate::world::or_json(&door, "{}");
    let high: Vec<Val> = w.d.t("TbGemMergeInfo").rows.iter().map(|r| Val::Arr(vec![Val::Int(r.get("Rank").i()), Val::Int((r.get("IsHighRankMerge").i() != 0) as i64)])).collect();
    let level = |id: i64| conditions.rows.iter().find(|x| x.get("ClassId").i() == id).expect("socket condition").get("Condition").get("Level").i();
    let sockets: Vec<Val> = w.d.t("TbEquipInlaySiteInfo").rows.iter().map(|r| {
        Val::Arr(vec![Val::Str(r.get("EquipPos").s().into()), Val::Int(level(r.get("CondtionId").i()))])
    }).collect();
    Val::Obj(vec![
        ("lines".into(), Val::Arr(lines.into_values().map(|(pos, tiers)| Val::Obj(vec![("slots".into(), Val::Arr(pos)), ("tiers".into(), Val::Arr(tiers))])).collect())),
        ("merge".into(), Val::Arr(merge)),
        ("high_merge".into(), Val::Arr(high)),
        ("high_rank".into(), Val::Str(crate::world::RANKS[door.get("Rank").i() as usize].into())),
        ("sockets".into(), Val::Arr(sockets)),
        ("level".into(), Val::Int(level(700))),
        ("pools".into(), Val::Obj(pools)),
        ("joint".into(), joint_gems(w)),
        ("team".into(), team_boxes(w)),
    ])
}

/// Gems a day Split Mirage (JointStrike) pays on top of its daily step list (economy::daily_events): the boxes of the
/// first three wave records of each phase (assumed that far), spread over the phases' days.
fn joint_gems(w: &World) -> Val {
    let pools = w.d.t("TbRewardRuleInfo");
    let gem = |id: i64| (5001..=5715).contains(&id) || (6450..=6454).contains(&id) || (51001..=51015).contains(&id);
    let drawn = |rule: i64| -> Vec<(i64, f64)> {
        let Some(r) = pools.rows.iter().find(|r| r.get("Id").i() == rule) else { return vec![] };
        let (ids, weights, counts) = (r.get("IdList").arr(), r.get("WeightList").arr(), r.get("CountList").arr());
        let total: f64 = weights.iter().map(|x| x.i() as f64).sum();
        ids.iter().enumerate().filter(|(_, id)| gem(id.i())).map(|(k, id)| (id.i(), weights[k].i() as f64 / total * counts[k].i() as f64)).collect()
    };
    let phases = w.d.t("TbJointStrikePhaseInfo");
    let (mut days, mut got) = (0.0, std::collections::BTreeMap::<i64, f64>::new());
    for p in &phases.rows {
        let open = p.get("OpenDays").i() as f64;
        days += open;
        let waves = p.get("RecordWavesToAwards");
        let mut records: Vec<(i64, Val)> = waves.obj().iter().map(|(k, v)| (k.parse().unwrap_or(0), v.clone())).collect();
        records.sort_by_key(|x| x.0);
        for (_, rules) in records.iter().take(3) {
            for rule in rules.arr() { for (item, n) in drawn(rule.i()) { *got.entry(item).or_insert(0.0) += n; } }
        }
    }
    Val::Arr(got.into_iter().map(|(item, n)| Val::Arr(vec![Val::Int(item), Val::Float(n / days)])).collect())
}

/// Domain Team Challenge's mail by rank: the boxes for taking part (not placing), per mode.
fn team_boxes(w: &World) -> Val {
    let awards = w.d.t("TbDomainTeamChallengePlanesAwardInfo");
    Val::Arr(awards.rows.iter().filter(|r| r.get("Type").s() == "Other").flat_map(|r| {
        r.get("Awards").obj().iter().filter(|(k, _)| k.starts_with("645")).map(|(k, v)| {
            Val::Arr(vec![Val::Str(r.get("PlanesRank").s().into()), Val::Str(r.get("PlayMode").s().into()), Val::Int(k.parse().unwrap_or(0)), Val::Int(v.i())])
        }).collect::<Vec<_>>()
    }).collect())
}

/// What each relic adds against the island bosses, per class, island (0 = the first) and stars 0..6, from the fight
/// simulations of scripts/hub_design/relics_modes.py. Empty without that file.
fn relic_fight(w: &World) -> Val {
    let path = w.d.path("scripts/hub_design/relics_modes.json");
    let Ok(text) = std::fs::read_to_string(&path) else {
        eprintln!("no relic fight values ({}): chest picks fall back to Power", path.display());
        return Val::Obj(vec![]);
    };
    let all = val::parse(&text);
    // the Python exporter knows the Mage line only
    let classes: &[&str] = if w.parity { &["Fashi", "Shushi"] } else { &["Fashi", "Shushi", "Xianzhe", "Zhanshi", "Huwei", "Doushi"] };
    Val::Obj(classes.iter().map(|class| (class.to_string(), Val::Arr((0..8).map(|i| {
        let x = all.get(&i.to_string()).get("bosses").get(class);
        if x.has("r") { x.get("r").clone() } else { Val::Obj(vec![]) }
    }).collect()))).collect())
}

fn main() -> ExitCode {
    let mut args: Vec<String> = std::env::args().skip(1).collect();
    if let Some(k) = args.iter().position(|a| a == "--opened") {
        let n: Vec<i64> = args.get(k + 1).map(|x| x.split('-').filter_map(|x| x.parse().ok()).collect()).unwrap_or_default();
        assert!(n.len() == 3 && n[0] >= 2000, "--opened asks for a date: yyyy-mm-dd");
        events::OPENED.set((n[0], n[1], n[2])).unwrap();
        args.drain(k..k + 2);
    }
    if let Some(k) = args.iter().position(|a| a == "--dated") {
        let ids = args.get(k + 1).expect("--dated asks for event ids or none");
        events::DATED.set(if ids == "none" { Vec::new() } else { ids.split(',').map(|x| x.parse().expect("an event id")).collect() }).unwrap();
        args.drain(k..k + 2);
    }
    let usage = || {
        eprintln!("usage: sxs-builder build <data root> <out.json> [--rules <rules.json>] [--cached-regions] [--python-parity] [--opened yyyy-mm-dd] [--dated none|ids]\n       sxs-builder events <data root> <today yyyy-mm-dd> <out.json>\n       sxs-builder fighter <data root> <account.json> [unit.json]\n       sxs-builder compare <a.json> <b.json>");
        ExitCode::from(2)
    };
    match args.first().map(|s| s.as_str()) {
        Some("compare") if args.len() == 3 => {
            let read = |p: &str| val::parse(&std::fs::read_to_string(p).unwrap_or_else(|e| panic!("cannot read {p}: {e}")));
            let (a, b) = (read(&args[1]), read(&args[2]));
            let mut d = Diff { values: 0, bad: 0, kinds: 0, shown: 0 };
            compare(&mut d, "$", &a, &b);
            println!("{} values compared, {} differences, {} int/float spelling differences", d.values, d.bad, d.kinds);
            if a.obj().len() > 1 {
                let same = a
                    .obj()
                    .iter()
                    .filter(|(k, v)| {
                        let mut x = Diff { values: 0, bad: 0, kinds: 0, shown: 40 };
                        compare(&mut x, k, v, if b.has(k) { b.get(k) } else { &NULL });
                        x.bad == 0
                    })
                    .count();
                println!("{same} of {} top-level blocks match", a.obj().len());
            }
            ExitCode::from((d.bad > 0) as u8)
        }
        Some("fighter") if args.len() == 3 || args.len() == 4 => {
            let world = World::load(data::Data::new(PathBuf::from(&args[1])));
            let account = val::parse(&std::fs::read_to_string(&args[2]).unwrap_or_else(|e| panic!("cannot read {}: {e}", args[2])));
            print!("{}", fighter::report(&world, &account));
            if let Some(out) = args.get(3) {
                let unit = fighter::unit(&world, &account, &fighter::build(&world, &account).0);
                std::fs::write(out, unit).unwrap_or_else(|e| panic!("cannot write {out}: {e}"));
            }
            ExitCode::SUCCESS
        }
        Some("sources") if args.len() == 3 => {
            let world = World::load(data::Data::new(PathBuf::from(&args[1])));
            let account = val::parse(&std::fs::read_to_string(&args[2]).unwrap_or_else(|e| panic!("cannot read {}: {e}", args[2])));
            print!("{}", fighter::sources_json(&world, &account));
            ExitCode::SUCCESS
        }
        Some("events") if args.len() == 4 => {
            let root = PathBuf::from(&args[1]);
            let version = data::Data::new(root.clone()).json("data/release.json").get("released").s().to_string();
            let world = World::load(data::Data::new(root.clone()));
            let released = World::load(data::Data::new(root.join("data/releases").join(&version)));
            let mut s = String::new();
            val::write(&event_export::export(&world, &released, &version, &args[2]), &mut s);
            std::fs::write(&args[3], s).unwrap_or_else(|e| panic!("cannot write {}: {e}", args[3]));
            println!("Wrote {}", args[3]);
            ExitCode::SUCCESS
        }
        Some("build") if args.len() >= 3 => {
            let (root, out) = (PathBuf::from(&args[1]), PathBuf::from(&args[2]));
            let mut rules_out = None;
            let mut cached = false;
            let mut parity = false;
            let mut rest = args[3..].iter();
            while let Some(a) = rest.next() {
                match a.as_str() {
                    "--rules" => match rest.next() {
                        Some(p) => rules_out = Some(PathBuf::from(p)),
                        None => return usage(),
                    },
                    "--cached-regions" => cached = true,
                    "--python-parity" => parity = true,
                    _ => return usage(),
                }
            }
            let mut world = World::load(data::Data::new(root));
            world.parity = parity;
            let (model, rules) = build(&world, cached);
            let write = |p: &PathBuf, v: &Val| {
                let mut s = String::new();
                val::write(v, &mut s);
                std::fs::write(p, s).unwrap_or_else(|e| panic!("cannot write {}: {e}", p.display()));
            };
            write(&out, &model);
            if let Some(p) = rules_out {
                write(&p, &rules);
            }
            // the hub's live events file comes out of every build, so a new patch needs no extra step
            // the public build's copy of the tree has no release.json: its data is the released data already
            if !parity && PathBuf::from(&args[1]).join("data/release.json").exists() {
                let root = PathBuf::from(&args[1]);
                let version = data::Data::new(root.clone()).json("data/release.json").get("released").s().to_string();
                let released = World::load(data::Data::new(root.join("data/releases").join(&version)));
                write(&out.with_file_name("events_daily.json"), &event_export::export(&world, &released, &version, &event_export::today()));
            }
            println!(
                "Wrote {}: {} regions, {} stages, {} monster groups, {} commission groups",
                out.display(),
                model.get("regions").arr().len(),
                model.get("stages").obj().len(),
                model.get("groups").obj().len(),
                model.get("commissions").arr().len()
            );
            ExitCode::SUCCESS
        }
        _ => usage(),
    }
}
