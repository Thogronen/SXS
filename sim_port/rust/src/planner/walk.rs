//! One account playing hour by hour from server day 1: the map walk, fights, promotion, upgrades, Bed,
//! stamina, dailies, commissions, shops and events. Port of scripts/planner.py plus the systems the old
//! planner.rs had. `// A:` marks a number that is assumed (not a table value); they are listed by `ASSUMPTIONS`.
use super::combat::{self, Build, Worn};
use super::decide::{item_name, Worth};
use super::model::{model, Cond, Dish, Dungeon, GearDrop, Loot, Model, Region, Season};
use crate::badges;
use crate::battle::Stats;
use std::cell::RefCell;
use std::collections::{BTreeMap, HashMap, HashSet};

pub const ROLLA: i64 = 1;
pub const DAWN: i64 = 2;
pub const LUMINIUM: i64 = 15;
pub const TOOL_FRUIT: i64 = 115;
pub const STELL: i64 = 110;
pub const ORE: i64 = 41300;
pub const REFINED: i64 = 41301;
pub const SAND: i64 = 41400;
pub const BE: i64 = 42200;
const COVENITE: i64 = 118;
pub(crate) const STAMINA: i64 = 57;
const GUILD_TOKEN: i64 = 5;
/// The most a Shop building reaches at guild Hall 9 (T: TbLegionMapBuildingLevelInfo); A: it stays there all run.
const GUILD_SHOP_LEVEL: usize = 4;
const ARENA_TOKEN: i64 = 7;
/// The Power a purchase adds is read off a block of this much currency, so lumpy gains (ten badges a pull, one gear
/// level) are not missed.
pub(crate) const VALUE_BLOCK: f64 = 1_000.0;
fn m_guild_tokens() -> f64 { model().guild_tokens }
const RARE_BADGE: i64 = 301;
const EPIC_BADGE: i64 = 302;
const LEGEND_BADGE: i64 = 303;
const MYTHIC_BADGE: i64 = 304;
pub(crate) const SANDS: [i64; 4] = [41400, 41401, 41402, 41403];
/// The statue bonus name of each Cart income, in the order of CARTS (T: GoddessActivePropAwardDict)
const CART_STATUE: [&str; 7] = ["Wood", "Stone", "Money", "RoughStone", "Sand", "Ganwu", "PetFood"];
/// Relic slots (T: LM015), all raised together.
pub(crate) const RELIC_COUNT: f64 = 20.0;
/// Fantomon slots: one per team share (T: PetFormationPropChangeFactor).
fn pet_slots() -> f64 { model().tr.pet_slots.len().max(1) as f64 }
/// affinity from a gift the partner likes, against any other (T: TbNpcInfo.PreferenceGiftType; factor as scripts/affinity.py)
const GIFT_LIKED: f64 = 1.25;
const ASTRAL_STATS: [&str; 4] = ["BaseAttackPercent", "BaseDefencePercent", "BaseSpeedPercent", "BaseMaxHpPercent"];
pub(super) const BADGES_PER_PULL: f64 = 1.78; // T: 8.91 shards a prayer, 0.2 badges a shard (notes/goddess_prayer.md)
fn consts() -> &'static super::model::Consts { &model().tr.consts }
pub(crate) fn skill_slots() -> f64 { consts().skill_slots }
pub(crate) fn stamina_cap() -> f64 { consts().stamina_cap }
pub(crate) fn stamina_regen() -> f64 { consts().stamina_regen }
pub(crate) fn stamina_cost() -> f64 { consts().stamina_cost }
pub(crate) fn treats() -> &'static [(i64, f64)] { &consts().treats }
const RANK_NAMES: [&str; 12] = ["None", "Norank", "Blackiron", "Bronze", "Silver", "Gold", "Saint", "Legend", "Angel", "Godtouched1", "Godtouched2", "Godtouched3"];

/// Every input that is not a table value.
pub const ASSUMPTIONS: &[&str] = &[
    "Play hours: day 1 hours 0-14, days 2-3 8:00 for 12 h, days 4-7 8 h, then 6 h; everything open and winnable is done in that time",
    "XP per map object: measured points 11 (level 17), 35 (level 44), 50 (level 66), straight lines between, flat outside (server-side value)",
    "Fight placements give the same XP as an object; stamina kills give none (user-measured)",
    "Object and fight loot: expected value of the class reward rules in entity_rewards.csv",
    "Fight win = at least half of 6 seeded fights in the fight model (uncalibrated)",
    "Pet team make-up by rank follows planner.py's schedule; companion affinity is split evenly over the day-1 partners",
    "Modelled gear quality is the Blue/Purple average, item level = player level up to the tier cap",
    "An account without its own Fantomon keeps one basic Fantomon per tree material, essence in the first place",
    "Stamina starts at 150; tap yields 1,200 Rolla, 120 Raw Ore, 150 Battle Essence per 5 stamina x rank multiplier",
    "Daily tasks: all done each day once their level or region is met; a mop-up tool is bought by what it pays at the next rank; held tools are used to reach the next region's Power, or when this season ends before the next rank, and otherwise kept for it",
    "Mop-up: one tool pays the measured hit at Elite I times the rank multiplier; side resources are the table's one swing; break rewards and free chests are left out",
    "Commissions: 4 orders a day dealt by table weight over entered islands; all finished; delivery costs not charged",
    "Arena weekly shop: 3 Stellatie; guild: 500 tokens a day; weekly guild-shop picks as listed in weekly_legion",
    "General shop: each stock holds the table average; Stellatie, Rare badges and treats are bought, materials only while the next upgrades lack them; refreshed while Rolla is spare",
    "Event rewards and days come from the tables (sign-ins, seven-day tasks, free pass, season growth funds, bingo, scratch cards, puzzle); every task, level and game is assumed done as it opens",
    "Dawnium goes to the offer with the most Power x days per Dawnium, keeping what better offers in the next 30 days need beyond income (notes/decision_engine.md); an item with no Power now or after the next rank is never bought",
    "Extra Daily Dungeon runs, cooking, guild donations and booths are not bought: their payoffs are not read from the tables yet",
    "Gear and slot levels share no material: every affordable step is taken; gear waits only for a relic level with more Power per Rolla",
    "Appearance levels: none unless the player enters appearance exp (table: +1% of one stat per level)",
    "Gear sets: from Expert, the two 2-piece sets with the most Power are owned; a 4-piece effect set is swapped in for a fight the pairs do not win",
    "Fights: Power against the region's recommended Power changes your damage, not the monsters' (unknown); no recommended Power, no change",
    "Chests: opened the day they arrive, at their expected contents (pity rewards not counted); a choice takes the line with the most Power x days, and a chest with nothing the planner can value stays shut",
    "Season levels: each adds an ordinary level's stats; a gear cost is per piece, a relic cost per slot, each of 4 Fantomon slots has its own; bought when affordable. Primostars = base + score / (rate / 1000), scale unconfirmed; Astral Pact dungeon and gem bonuses not applied",
    "Daily Dungeon: three others of equal strength, grade S on Normal once its island, Power and rank are met; free runs are held a day when a higher one opens tomorrow",
    "Crucible of Hieromon and Split Mirage: open every day once unlocked, phases in table order from the rank era's first day, the whole daily step track finished",
    "Demon Battlefield: a layer is cleared once, as soon as Power reaches what the game recommends; no daily limit is assumed",
    "Classes: the line of the class picked (Mage and Sorcerer when none is), each taken once its levels are there and its tutor's area is reached; levels are bought with the badges earned",
    "Power achievements: the planner's Power is taken as the in-game number",
    "Capped map nodes (Refined Ore, gems): every one is found each day, from the day dailies open",
    "Cart: output collected every day; an upgrade is bought when its extra output to the end of the next season adds more Power than its cost",
    "Island, guild and Arena shops: the line with the most Power x days per coin first; days run to the end of the next season, shorter when free income gets there anyway",
    "Relic badges are spent as they come, each badge in the open region where the next 20 pulls gain the most Power",
    "An island's second and third relic region are taken as open with the island (in game they need a finished task there)",
    "Relic slots: all 20 raised one level at a time up to the rank's cap, when that gives more Power per Rolla than the next gear step; treats are fed up to the Fantomon cap",
    "Every skill shard is ranked up, so class badges arrive as prayers are made; each next class is taken as soon as it can be",
    "Covenite is spent until the next class is open, then held; Bond Trinkets open the Fantomon chest from level 50 (expected pets; skill colours, aptitude and pets from shops or events are not valued)",
    "Ingredients are sold weekly at the standard price, buyers assumed; tax bracket per sale",
    "Gems are merged (a failed merge loses the materials only) and socketed, and a tier 5 is sold when that is worth more; the socket level is taken as the gear + level (assumed)",
    "Gem income assumes every Split Mirage daily tier is cleared, three of its milestones each rotation, and the smallest Nexus Tournament server reward every two weeks",
    "Home visit shops: one home visited a day (not in the tables), open from the daily task level (unlock not found), the good still in stock; rolls are spread evenly at their table odds and nothing is held for them",
    "Blessing cards: one companion card and one player's card a day, and every card held sent (only the companion's is in the tables); rewards at their expected value",
    "Home: one animal or leaf pile appears per refresh interval (how many a refresh brings is server-side) and all are picked up; furniture slots are left out",
    "Companion visits: two a day, the base one and the extra one; every gift that comes in is given at once",
    "A real account: levels stay with the team slot (treats go to the first slot), a better Fantomon takes a slot over, and ability trees stay as they are",
    "Weekly tasks: all done, paid on each week's last day, once their level, region and season gates are met",
    "Growth funds open from the start: the free track is claimed at each player level without buying anything",
    "Vault offers turn up at their table odds; discounts assumed equally likely (80% of list on average)",
    "A season ends when the next rank era opens (days 47, 114, 215); a season level adds the stats of an ordinary level; the skill score counts all 8 slots",
    "Promotion items are farmed with stamina as if their drop area were reached; the readiness table says when it is not",
    "Season levels are kept for player and skill slots only; gear, relic and Fantomon levels do not reach their caps; spare Fantomon XP is kept",
    "Each dish use adds 0.008% to the four base stats per diminishing dish point",
];

#[derive(Clone, Debug)]
pub struct Block { pub day: u32, pub hour: u32, pub region: usize, pub level: u32, pub power: f64, pub win: f64 }

/// The idle income each cart pays, by the relic stat that raises it (cart order: Wood, Stone, Rolla, Raw Ore,
/// Chrono Sand, Battle Essence, Treats).
const CART_RELIC: [&str; 7] = ["HangUpWoodAddPercent", "HangUpStoneAddPercent", "HangUpMoneyAddPercent", "HangUpRoughStoneAddPercent", "HangUpSandAddPercent", "HangUpGanwuAddPercent", "HangUpPetFoodAddPercent"];
/// Stars of a Mythic relic held `n` times (60 shards a copy; TbTreasureUpgradeInfo).
/// How much a caster can use the stat a relic raises, for chest lines without fight values: damage, then Speed, then
/// HP and Defence (assumed order, user: a mage would rather not have HP). None when the line is not one relic.
fn relic_use(line: &[(i64, f64)]) -> Option<f64> {
    let t = badges::tables();
    let [(id, _)] = line else { return None };
    let prop = t.props[t.relics[t.relic(*id)?].main].as_str();
    Some(if prop.contains("MaxHp") || prop.contains("Defence") || prop.contains("Reduce") || prop.contains("Avoid") || prop.contains("Block") { 0.0 }
        else if prop.contains("Speed") { 1.0 }
        else { 2.0 })
}

/// How much a gem's stat does in a fight for a caster, per point (facts SW020, model result): used to choose gems, so
/// Attack comes before HP and Defence whatever their Power.
fn gem_weight(prop: &str) -> f64 {
    match prop {
        "BaseAttackPercent" => 13.6, "BaseMaxHpPercent" => 6.3, "BaseSpeedPercent" => 5.6, "DmgAddPercent" => 10.2,
        "DmgReducePercent" => 6.2, "BaseDefencePercent" => 3.1, "CritRatePercent" => 4.0, _ => 0.0,
    }
}

fn income_star(n: f64) -> usize { [120.0, 240.0, 420.0, 660.0, 960.0].iter().take_while(|c| n * 60.0 >= **c).count() }

/// The class the account is played as. `Any`: none chosen, so relics are judged by what serves every class.
/// Only relic fight values follow it: skills and Power are still the Mage line's until the fight engine has the others.
#[derive(Clone, Copy, PartialEq, Debug)]
pub enum Class { Sorcerer, Sage, Knight, Duelist, Any }

impl Class {
    pub fn parse(s: &str) -> Option<Class> {
        [Class::Sorcerer, Class::Sage, Class::Knight, Class::Duelist, Class::Any].into_iter().find(|c| format!("{c:?}").eq_ignore_ascii_case(s))
    }

    /// The classes levelled, first to last. With none chosen, the Mage and Sorcerer line.
    pub fn line(self) -> &'static [super::model::ClassStep] {
        let key = match self { Class::Sage => "Xianzhe", Class::Knight => "Huwei", Class::Duelist => "Doushi", _ => "Shushi" };
        &model().lines.iter().find(|l| l.0 == key).expect("class line").1
    }

    /// Fight values of one relic by stars, on an island (the first is fought as the base class).
    fn values(self, island: usize, relic: i64) -> Option<std::borrow::Cow<'static, [f64]>> {
        let lines: &[[&str; 2]] = match self {
            Class::Sorcerer => &[["Fashi", "Shushi"]],
            Class::Sage => &[["Fashi", "Xianzhe"]],
            Class::Knight => &[["Zhanshi", "Huwei"]],
            Class::Duelist => &[["Zhanshi", "Doushi"]],
            Class::Any => &[["Fashi", "Shushi"], ["Fashi", "Xianzhe"], ["Zhanshi", "Huwei"], ["Zhanshi", "Doushi"]],
        };
        let found: Vec<&'static Vec<f64>> = lines.iter().filter_map(|l| model().relic_fight.get(&(l[(island > 0) as usize].to_string(), island, relic))).collect();
        match found.as_slice() {
            [] => None,
            [one] => Some(std::borrow::Cow::Borrowed(one.as_slice())),
            all => Some(std::borrow::Cow::Owned((0..7).map(|s| all.iter().map(|v| v[s]).sum::<f64>() / all.len() as f64).collect())),
        }
    }
}

/// classes in the longest line
pub const CLASS_RANKS: usize = 9;

/// A collection that copies of the account share until one of them changes it, so what-if copies cost little.
#[derive(Clone, Default, Debug)]
pub struct Shared<T: Clone>(std::sync::Arc<T>);
impl<T: Clone> std::ops::Deref for Shared<T> { type Target = T; fn deref(&self) -> &T { &self.0 } }
impl<T: Clone> std::ops::DerefMut for Shared<T> { fn deref_mut(&mut self) -> &mut T { std::sync::Arc::make_mut(&mut self.0) } }
impl<T: Clone> From<T> for Shared<T> { fn from(x: T) -> Self { Shared(std::sync::Arc::new(x)) } }

#[derive(Clone, Debug)]
pub struct State {
    /// what came in and went out: (item, source file, source line, stretch of the calendar, came in) -> amount
    pub ledger: Shared<BTreeMap<(i64, &'static str, u32, u32, bool), f64>>,
    /// whose relics are being collected
    pub class: Class,
    pub day: u32,
    pub hour: u32,
    pub xp: f64,
    pub idx: usize,
    pub inv: Shared<BTreeMap<i64, f64>>,
    /// per item: (ever received, ever spent)
    pub flow: Shared<BTreeMap<i64, (f64, f64)>>,
    pub stamina: f64,
    /// AFK gear: (slot, piece's curve, quality) -> expected copies dropped, and the piece
    pub gear_drops: Shared<BTreeMap<(usize, i64, String), (f64, GearDrop)>>,
    /// Mythic pieces each daily gear dungeon has paid (shards counted as fractions)
    pub mythics: Shared<Vec<f64>>,
    /// change stamps (`stamp()`) of the gear owned, and of the maps entered and journals received: copies share
    /// them, so what is derived from those is worked out once
    gear_rev: u64,
    pub(crate) people_rev: u64,
    pub up: u32,
    pub slot: u32,
    pub entered: Shared<Vec<bool>>,
    pub cleared: Vec<bool>,
    done_obj: Vec<u32>,
    done_fight: HashMap<(usize, i64), u32>,
    statue_done: Vec<bool>,
    pub goddess: u32,
    pub lost_statues: u32,
    /// extra share of each Cart income from those statues
    pub cart_bonus: [f64; 7],
    bed_store: f64,
    bed_on: bool,
    claimed: u32,
    vault_day: u32,
    /// the hunt running (its number, 0 = none), energy spent in it and the goods already bought
    pub(crate) hunt_on: u32,
    pub(crate) hunt_spent: f64,
    pub(crate) hunt_bought: u64,
    pub pulled: u32,
    /// [Mage, Sorcerer] class level and unspent class badges; Sorcerer once its gate is met
    pub class_lv: [u32; CLASS_RANKS],
    pub class_badges: [f64; CLASS_RANKS],
    /// which class of the line is held: 0 Mage, 1 Sorcerer, ...
    pub class_at: usize,
    pub covenite: f64,
    /// Dawnium earned by selling on the Trading Post
    pub sold: f64,
    /// Gross Dawnium sold on the Trading Post in the current 30-day cycle (TbTradeTaxRateInfo progressive brackets)
    pub monthly_gross: f64,
    /// companion affinity points (commissions and gifts), all partners together
    pub affinity_fp: f64,
    /// how much of it came as gifts of each kind: a partner takes a quarter more from the kind it likes
    pub gift_fp: [f64; 4],
    pub pet_xp: f64,
    /// a real account: experience of the three team slots after the first
    pub slot_xp: [f64; 3],
    /// a real account: per held Fantomon, its next tree step and the tree's stats so far
    pub pet_trees: Vec<(usize, crate::battle::Stats)>,
    /// pulls made on the Fantomon chest
    pub pet_rolls: f64,
    /// partner rewards already taken (row of the table)
    pub partner_paid: Shared<HashSet<usize>>,
    /// fights (region, stage) this account can win, and those it lost with the push (day, level, rank) and win rate then
    beaten: HashSet<(usize, i64)>,
    /// what items are worth, and the account at the goal, for one push (day, level, rank)
    pub(crate) prices: RefCell<((u32, u32, usize), HashMap<i64, f64>)>,
    pub(crate) goal: RefCell<Option<((u32, u32, usize), std::rc::Rc<(State, f64)>)>>,
    /// The account at later days of the long run: (days from now, account, its Power), for pricing over time.
    pub(crate) line: RefCell<Option<((u32, u32, usize), std::rc::Rc<Vec<(f64, State, f64)>>)>>,
    lost_at: HashMap<(usize, i64), ((u32, u32, usize), f64)>,
    /// claims made on each level award (row of the table)
    pub awards_taken: Shared<HashMap<usize, u32>>,
    pub merch_rolls: f64,
    /// Lost Goddess Statue visits whose character-level draw has been paid out
    pub(crate) statue_paid: f64,
    /// times each permanent-stat dish has been eaten
    pub cooked: Shared<Vec<u32>>,
    /// Power the last Dawnium purchase added per Dawnium: what a sale is worth
    pub dawn_rate: f64,
    pub appearance_exp: f64,
    /// island shop offers bought (by offer index)
    pub island_bought: Shared<HashMap<usize, u32>>,
    pub cart_lv: [u32; 7],
    pub sand_claimed: usize,
    pub power_claimed: usize,
    /// pieces and slots already bought of the level being worked on (each is bought on its own)
    /// mop-up tools bought so far, per tool (ids 100-103): for Dawnium, in the Rolla shop, with island coins, with weekly tokens
    pub tool_buys: [[f64; 4]; 4],
    pub gear_part: u32,
    pub slot_part: u32,
    pub relic_part: u32,
    /// claims taken per counter achievement, and the days a daily dungeon was run
    pub counter_claimed: Shared<Vec<f64>>,
    pub dungeon_days: f64,
    /// every Dawnium purchase: (day, what, price, Power at the goal per Dawnium)
    pub dawn_log: Vec<(u32, String, f64, f64)>,
    /// daily dungeon runs not yet used
    pub dungeon_runs: f64,
    /// Demon Battlefield layers cleared, and partner adventure trips made
    pub demon_done: usize,
    pub trips: f64,
    /// average relic level paid for (0 = none yet), and the Chrono Sand spent on it in plain-sand units
    pub relic_lv: u32,
    pub sand_used: f64,
    /// where every badge pull went, and what the relics from them are expected to give at `relic_lv`
    pub relic_pulls: Shared<badges::Pulls>,
    pub chosen: Shared<badges::Chosen>,
    pub relics: std::sync::Arc<(Stats, f64)>,
    pub monthly_pass: bool,
    /// what a real account holds in place of the standard account's (guide.rs)
    pub real: std::sync::Arc<Real>,
    pub xp_lost: f64,
    /// XP past the rank's cap in the running season, and season levels bought on every skill slot
    pub season_xp: f64,
    pub skill_season: u32,
    /// season levels of every gear piece and relic slot, and the season XP of each Fantomon slot
    pub gear_season: u32,
    pub relic_season: u32,
    pub pet_season_xp: f64,
    /// Primostars earned, and the Astral Pact bonuses they have bought
    pub stars: f64,
    pub astral: std::sync::Arc<Stats>,
    /// buy season skill levels with Battle Essence (false = keep it for the next rank's slot levels)
    pub season_skills: bool,
    /// finished seasons: (season, player season levels, skill season levels per slot, score)
    pub past_seasons: Vec<(u32, u32, u32, f64)>,
    /// XP by source over the whole run: objects, fights, bed
    pub xp_objects: f64,
    pub xp_fights: f64,
    pub xp_bed: f64,
    pub history: Vec<(u32, &'static str)>,
    /// island map -> (day first entered, level then)
    pub arrived: BTreeMap<i64, (u32, u32)>,
    /// why today's purchases were made and reserves held, and when each was last written to the log
    pub why: Vec<(u32, String)>,
    pub(crate) noted: HashMap<String, u32>,
    /// today's choice from the policy being played (search.rs)
    pub choice: super::Choice,
    /// spent on what the year solver may move, [Rolla, ore, rare ore, Battle Essence, sand, -], and what stamina farmed:
    /// taps, then [Rolla, ore, essence] got by them (export.rs)
    pub spent: [f64; 6],
    pub taps: [f64; 4],
    /// Dawnium received in total at the end of recent days
    pub(crate) dawn_in: Shared<Vec<f64>>,
    pub log: Vec<(u32, u32, String)>,
    pub last_blocked: Option<Block>,
}

/// A real account's holdings. `id` is 0 for the standard account and marks the Power caches otherwise.
#[derive(Clone, Debug, Default)]
pub struct Real {
    pub id: u64,
    /// affinity points each companion already has, by name; None = the standard account's companions
    pub companion_fp: Option<HashMap<String, f64>>,
    /// partners open at the start that the account does not have
    pub not_held: HashSet<String>,
    /// stats no purchase changes (extra stats, Visage), raw
    pub fixed: Stats,
    /// worn gear sets; None = the assumed pair of the tier
    pub sets: Option<Vec<(i64, i64)>>,
    /// Fantomons held by quality [Epic, Legendary, Mythic]
    pub pets: Option<[f64; 3]>,
    pub team: Option<combat::Team>,
    /// Shop building level of the account's guild, and its glyph bonus on Guild Tokens
    pub shop_level: Option<usize>,
    pub token_bonus: f64,
    /// Monthly gross Dawnium sold on Trading Post so far (from PLAYER_CONNECT_TRADE_DATAS)
    pub monthly_gross: f64,
    /// Membership Badge (330) trade tax privilege active
    pub trade_privilege: bool,
    /// per held Fantomon, the node levels of its ability tree still to buy, in order
    pub trees: std::sync::Arc<Vec<Vec<TreeStep>>>,
}

#[derive(Clone, Debug, Default)]
pub struct TreeStep {
    /// lowest rank (place in the rank list) that can buy it
    pub rank: usize,
    pub cost: Vec<(i64, f64)>,
    pub add: crate::battle::Stats,
}

impl TreeStep {
    /// From [rank it needs, [item, n, ...], {stat: added}]; `rank_at` gives a rank's place in the list.
    pub(crate) fn parse(need: &crate::json::Json, cost: &crate::json::Json, add: &crate::json::Json, rank_at: impl Fn(&str) -> Option<usize>) -> TreeStep {
        let need = need.s();
        TreeStep {
            rank: if need.is_empty() { 0 } else { rank_at(&need).unwrap_or(usize::MAX) },
            cost: cost.arr().chunks(2).map(|c| (c[0].f() as i64, c[1].f())).collect(),
            add: add.obj().iter().map(|(k, v)| (k.clone(), v.f())).collect(),
        }
    }
}

#[derive(Clone, Debug)]
pub struct DayRecord { pub day: u32, pub level: u32, pub cap: u32, pub rank: String, pub power: f64, pub up: u32, pub slot: u32, pub cleared: usize, pub goddess: u32, pub rolla: f64, pub ore: f64, pub refined: f64, pub dawnium: f64 }

thread_local!(static FIGHTS: RefCell<HashMap<((i64, i64, usize), u32, usize, u32, u32, i64, i64, u32, u32, u32, usize, (i64, i64)), f64>> = RefCell::new(HashMap::new()));
/// Long-run drop chance of each chest row per pull, its guarantees included (T: rules; a fixed seeded run). The
/// tenth pull's own guarantees count only tenth pulls, so they never bind: with that the rates are the chest's own
/// preview (PT008), Legendary Fantomon 1.7% against 1.96% shown.
fn pet_rates() -> &'static [f64] {
    static RATES: std::sync::OnceLock<Vec<f64>> = std::sync::OnceLock::new();
    RATES.get_or_init(|| {
        let r = &model().pet_roll;
        let total: f64 = r.rows.iter().map(|x| x.weight).sum();
        let (mut since, mut got) = (vec![0u32; r.rows.len()], vec![0.0; r.rows.len()]);
        let (mut seed, pulls) = (0x9E37_79B9_7F4A_7C15u64, 1_000_000u32);
        for n in 1..=pulls {
            for c in since.iter_mut() { *c += 1; }
            let due = (0..r.rows.len()).find(|i| r.rows[*i].pity[0] > 0 && since[*i] >= r.rows[*i].pity[0]);
            let k = due.unwrap_or_else(|| {
                seed ^= seed << 13; seed ^= seed >> 7; seed ^= seed << 17;
                let mut u = (seed >> 11) as f64 / (1u64 << 53) as f64 * total;
                r.rows.iter().position(|x| { u -= x.weight; u < 0.0 }).unwrap_or(r.rows.len() - 1)
            });
            since[k] = 0;
            got[k] += 1.0;
        }
        got.iter().map(|g| g / pulls as f64).collect()
    })
}

fn stars_of(s: &super::model::Season, score: f64) -> f64 {
    s.star_base + if s.star_divisor > 0.0 { (score / (s.star_divisor / 1000.0)).floor() } else { 0.0 }
}

/// A number never handed out before.
pub(crate) fn stamp() -> u64 {
    static NEXT: std::sync::atomic::AtomicU64 = std::sync::atomic::AtomicU64::new(1);
    NEXT.fetch_add(1, std::sync::atomic::Ordering::Relaxed)
}

/// One tap's payout before the rank multiplier.
pub(crate) fn tap(item: i64) -> f64 { consts().tap.get(&item).copied().unwrap_or(0.0) }

/// The fights of a region, hardest first.
fn toughest_first(i: usize) -> &'static [usize] {
    static ORDER: std::sync::OnceLock<Vec<std::sync::OnceLock<Vec<usize>>>> = std::sync::OnceLock::new();
    let m = model();
    ORDER.get_or_init(|| m.regions.iter().map(|_| Default::default()).collect())[i].get_or_init(|| {
        let d = &m.regions[i];
        let mut v: Vec<(f64, usize)> = d.fights.iter().enumerate().map(|(k, f)| (combat::toughness(f.sid, d.level, &d.sub), k)).collect();
        v.sort_by(|a, b| b.0.total_cmp(&a.0));
        v.into_iter().map(|x| x.1).collect()
    })
}

thread_local!(static POWERS: RefCell<HashMap<(u32, usize, u32, u32, u32, u32, u32, i64, i64, usize, i64), f64>> = RefCell::new(HashMap::new()));


fn active_hours(day: u32) -> (u32, u32) {
    if day == 1 { return (0, 14); }
    let n = if day <= 3 { 12 } else if day <= 7 { 8 } else { 6 };
    (8, 8 + n)
}

impl State {
    pub fn new_day1() -> Self {
        let m = model();
        let n = m.regions.len();
        State {
            class: Class::Sorcerer, day: 0, hour: 0, xp: 0.0, idx: 1, inv: Default::default(), flow: Default::default(), stamina: 150.0, up: 0, slot: 1,
            entered: vec![false; n].into(), cleared: vec![false; n], done_obj: vec![0; n], done_fight: HashMap::new(), statue_done: vec![false; n],
            goddess: 0, lost_statues: 0, cart_bonus: [0.0; 7], bed_store: 0.0, bed_on: false, claimed: 0, vault_day: 0, hunt_on: 0, hunt_spent: 0.0, hunt_bought: 0, pulled: 0, gear_rev: stamp(), people_rev: stamp(), gear_drops: Default::default(), mythics: vec![0.0; model().gear_dungeons.len()].into(),
            class_lv: [1; CLASS_RANKS], class_badges: [0.0; CLASS_RANKS], class_at: 0, covenite: 0.0, sold: 0.0, monthly_gross: 0.0,
            affinity_fp: 0.0, gift_fp: [0.0; 4], pet_xp: 0.0, slot_xp: [0.0; 3], pet_trees: vec![Default::default(); model().standard_trees.len()], pet_rolls: 0.0, partner_paid: Default::default(), prices: Default::default(), goal: Default::default(), line: Default::default(), beaten: HashSet::new(), lost_at: HashMap::new(), awards_taken: Default::default(), merch_rolls: 0.0, statue_paid: 0.0, cooked: vec![0; model().dishes.len()].into(), dawn_rate: 0.0, appearance_exp: 0.0,
            island_bought: Default::default(), cart_lv: [1; 7], sand_claimed: 0, power_claimed: 0, tool_buys: Default::default(), gear_part: 0, slot_part: 0, relic_part: 0, counter_claimed: Default::default(), dungeon_days: 0.0, dawn_log: vec![], dungeon_runs: 0.0, demon_done: 0, trips: 0.0, relic_lv: 1, sand_used: 0.0, relic_pulls: Default::default(), chosen: Default::default(), relics: Default::default(), monthly_pass: false, real: Default::default(), xp_lost: 0.0, season_xp: 0.0, skill_season: 0, season_skills: true, gear_season: 0, relic_season: 0, pet_season_xp: 0.0, stars: 0.0, astral: Default::default(), past_seasons: vec![], xp_objects: 0.0, xp_fights: 0.0, xp_bed: 0.0,
            history: vec![], arrived: BTreeMap::new(), log: vec![], last_blocked: None, why: vec![], noted: HashMap::new(), choice: Default::default(), spent: [0.0; 6], taps: [0.0; 4], dawn_in: Default::default(), ledger: Default::default(),
        }
    }

    // ---------------------------------------------------------------- small helpers
    pub fn have(&self, i: i64) -> f64 { self.inv.get(&i).copied().unwrap_or(0.0) }
    /// Where an amount came from or went to: the line that asked for it.
    #[track_caller]
    pub(crate) fn book(&mut self, i: i64, v: f64) {
        if v == 0.0 { return; }
        let at = std::panic::Location::caller();
        let stretch = [12, 47, 114, 215, 316].iter().take_while(|d| self.day >= **d).count() as u32;
        *self.ledger.entry((i, at.file(), at.line(), stretch, v > 0.0)).or_insert(0.0) += v.abs();
    }
    #[track_caller]
    pub fn give(&mut self, i: i64, v: f64) {
        // a seed, chick or sheep is planted as soon as it is held: its expected harvest comes in instead
        if v > 0.0 {
            if let Some(harvest) = model().crops.get(&i) {
                for (item, n) in harvest { self.give(*item, n * v); }
                return;
            }
        }
        self.book(i, v);
        // a gift that comes in goes to a partner, whatever it came from
        if v > 0.0 && model().gifts.contains_key(&i) { self.gift(i, v); } else { *self.inv.entry(i).or_insert(0.0) += v; }
        // a relic by name: it is held, each copy a relic's worth of shards, and every price is worked out anew
        if let Some(k) = badges::tables().relic(i).filter(|_| v >= 1.0) {
            let t = badges::tables();
            let shards = v as i32 * t.cost[t.relics[k].q][0];
            match self.chosen.iter_mut().find(|x| x.0 == k) { Some(x) => x.1 += shards, None => { self.chosen.push((k, shards)); self.chosen.sort(); } }
            self.relic_stats();
            *self.goal.borrow_mut() = None;
            self.prices.borrow_mut().1.clear();
        }
        if model().unlock.iter().any(|u| u.item == i) { self.people_rev = stamp(); }
        let f = self.flow.entry(i).or_insert((0.0, 0.0));
        // the first copy of a cosmetic adds appearance exp
        if v > 0.0 && f.0 <= 0.0 { self.appearance_exp += model().appearance_items.get(&i).copied().unwrap_or(0.0); }
        if v > 0.0 { f.0 += v } else { f.1 -= v }
    }
    pub fn level(&self) -> u32 {
        let e = &model().level_exp;
        let mut lo = e.partition_point(|x| *x <= self.xp).saturating_sub(1).max(1);
        if lo + 1 >= e.len() { lo = e.len() - 1; }
        lo as u32
    }
    // ---------------------------------------------------------------- seasons
    pub fn season(&self) -> Option<&'static Season> { model().seasons.iter().find(|s| s.start <= self.day && self.day < s.end) }
    /// Season levels open at the season's top sub-rank (T: TbSystemLevelLimitInfo, only Silver3, Gold3, ... have them).
    pub fn season_open(&self) -> bool { self.season().is_some_and(|s| s.sub == model().ranks[self.idx].sub) }
    pub fn season_level(&self) -> u32 {
        match self.season() { Some(s) if self.season_open() => s.exp.partition_point(|x| *x <= self.season_xp) as u32, _ => 0 }
    }
    /// Level the stats are read at. A: a season level adds the stats of an ordinary level.
    pub fn stat_level(&self) -> u32 { self.level() + self.season_level() }

    /// The last hours before a season ends: stored Bed XP and stamina are cleared at the reset (T: game text), so both
    /// are used first; then season levels are recorded and removed.
    fn end_season(&mut self) {
        let Some(s) = model().seasons.iter().find(|s| s.end == self.day + 1) else { return };
        for _ in 0..8 { self.stamina = (self.stamina + self.regen()).min(stamina_cap()); self.bed_tick(); }
        self.hour = 8;
        self.bed_collect();
        self.spend_stamina(true);
        self.spend_upgrades();
        let lv = self.season_level();
        // A: every slot counts, as the score is per total season level
        let pet = self.pet_season_level();
        let score = self.season_score(s);
        let stars = stars_of(s, score);
        self.stars += stars;
        let bought = self.climb_pact();
        self.note(format!("season {} ends: {lv} season levels; per slot {} skill, {} gear, {} relic, {pet} Fantomon; score {score:.0}, {stars:.0} Primostars, Astral Pact level {bought}", s.num, self.skill_season, self.gear_season, self.relic_season));
        self.past_seasons.push((s.num, lv, self.skill_season, score));
        (self.season_xp, self.skill_season, self.stamina, self.bed_store) = (0.0, 0, 0.0, 0.0);
        if self.up >= self.equip_cap() { self.gear_part = 0; }
        if self.slot >= self.level_cap() { self.slot_part = 0; }
        if self.relic_lv >= self.relic_cap() { self.relic_part = 0; }
        (self.gear_season, self.relic_season, self.pet_season_xp) = (0, 0, 0.0);
        self.relic_stats();
    }

    /// The score the season's levels would give if it ended now.
    fn season_score(&self, s: &super::model::Season) -> f64 {
        // every piece and slot counts on its own
        let part = |p: u32, season: bool| if season { p as f64 } else { 0.0 };
        self.season_level() as f64 * s.player_score
            + (self.skill_season as f64 * skill_slots() + part(self.slot_part, self.slot >= self.level_cap())) * s.skill_score
            + (self.gear_season as f64 * self.pieces() + part(self.gear_part, self.up >= self.equip_cap())) * s.equip_score
            + (self.relic_season as f64 * RELIC_COUNT + part(self.relic_part, self.relic_lv >= self.relic_cap())) * s.relic_score
            + self.pet_season_slots() * s.pet_score
    }

    /// Power the Pact levels bought by this season's score would add, for every season after it.
    pub(crate) fn pact_gain(&self) -> f64 {
        let Some(s) = self.season() else { return 0.0 };
        let mut t = self.clone_light();
        t.stars += stars_of(s, self.season_score(s));
        t.climb_pact();
        (t.power() - self.power()).max(0.0)
    }

    /// Spend the Primostars on the Pact ladder, in order, and return the level reached.
    fn climb_pact(&mut self) -> usize {
        let (mut left, mut lv, mut sum) = (self.stars, 0, Stats::new());
        for (cost, bonus) in &model().astral {
            if *cost > left { break; }
            left -= cost;
            lv += 1;
            for (p, v) in bonus { *sum.entry(p.clone()).or_insert(0.0) += v; }
        }
        self.astral = std::sync::Arc::new(sum);
        lv
    }
    /// A Pact bonus as a share (table values are in 1/10000).
    pub(crate) fn pact(&self, prop: &str) -> f64 { self.astral.get(prop).copied().unwrap_or(0.0) / 10000.0 }

    /// The season level cap for this player season level, 0 when season levels are not open.
    pub(crate) fn season_cap(&self, pick: fn(&Season) -> &Vec<u32>) -> u32 {
        match self.season() {
            Some(s) if self.season_skills && self.season_open() => pick(s).get(self.season_level() as usize).copied().unwrap_or(0),
            _ => 0,
        }
    }
    pub fn pet_season_level(&self) -> u32 {
        match self.season() {
            Some(s) => (s.pet_exp.partition_point(|x| *x <= self.pet_season_xp) as u32).min(self.season_cap(|s| &s.pet_cap)),
            None => 0,
        }
    }
    /// Fantomon slot levels of the season, counting the slots already past the last whole level.
    fn pet_season_slots(&self) -> f64 {
        let lv = self.pet_season_level();
        let whole = lv as f64 * pet_slots();
        let Some(s) = self.season() else { return whole };
        if lv >= self.season_cap(|s| &s.pet_cap) { return whole; }
        let from = if lv == 0 { 0.0 } else { s.pet_exp[lv as usize - 1] };
        let Some(next) = s.pet_exp.get(lv as usize) else { return whole };
        whole + ((self.pet_season_xp - from) / (next - from).max(1.0) * pet_slots()).floor().clamp(0.0, pet_slots() - 1.0)
    }
    /// Materials already paid towards the levels being worked on.
    pub(crate) fn paid(&self, item: i64) -> f64 {
        let of = |c: Option<Vec<(i64, f64)>>| c.into_iter().flatten().filter(|x| x.0 == item).map(|x| x.1).sum::<f64>();
        let gear = if self.gear_part > 0 { of(self.gear_cost()) * self.gear_part as f64 } else { 0.0 };
        let slot = if self.slot_part > 0 { of(self.slot_cost()) * self.slot_part as f64 } else { 0.0 };
        let relic = if self.relic_part > 0 { of(self.relic_next()) * self.relic_part as f64 } else { 0.0 };
        gear + slot + relic
    }
    /// The next relic level of one slot: (item, amount). Season levels follow once the slots are at the rank's cap.
    fn relic_next(&self) -> Option<Vec<(i64, f64)>> {
        let cost = if self.relic_lv < self.relic_cap() {
            &model().level_costs.iter().find(|x| x.0 == self.relic_lv + 1)?.1
        } else {
            if self.relic_season >= self.season_cap(|s| &s.relic_cap) { return None; }
            self.season()?.relic_cost.get(self.relic_season as usize)?
        };
        Some(cost.to_vec())
    }
    /// One slot up; the stats follow once every slot has the level.
    fn add_relic(&mut self) {
        self.relic_part += 1;
        if (self.relic_part as f64) < RELIC_COUNT { self.relic_stats(); return; }
        self.relic_part = 0;
        if self.relic_lv < self.relic_cap() { self.relic_lv += 1 } else { self.relic_season += 1 }
        self.relic_stats();
    }
    fn add_gear(&mut self) {
        self.gear_part += 1;
        if (self.gear_part as f64) < self.pieces() { return; }
        self.gear_part = 0;
        if self.up < self.equip_cap() { self.up += 1 } else { self.gear_season += 1 }
    }

    pub fn level_cap(&self) -> u32 { model().ranks[self.idx].level_limit }
    pub fn equip_cap(&self) -> u32 { model().ranks[self.idx].equip_cap }
    pub fn relic_cap(&self) -> u32 { badges::tables().slot_cap(&model().ranks[self.idx].sub).unwrap_or(1) }
    pub fn pet_cap(&self) -> u32 { model().ranks[self.idx].pet_cap }
    pub fn rank_name(&self) -> &'static str { &model().ranks[self.idx].name }
    pub fn mult(&self) -> f64 { model().ranks[self.idx].mult }
    pub fn pieces(&self) -> f64 { if self.idx >= 2 { 5.0 } else { 4.0 } } // T: Off-Hand from Apprentice (AU003)
    pub fn cleared_count(&self) -> usize { self.cleared.iter().filter(|c| **c).count() }
    pub fn pet_lv(&self) -> u32 {
        let e = &model().pet_exp;
        let lv = e.partition_point(|x| *x <= self.pet_xp).saturating_sub(1).max(1) as u32;
        lv.min(self.pet_cap().max(1))
    }
    pub(crate) fn note(&mut self, text: impl Into<String>) { self.log.push((self.day, self.hour, text.into())); }

    /// Journals of one partner: how many count towards unlocking it, how many unlock it, and how many are spare.
    /// A: a partner needing one journal gets it from its island's story (not in the tables; the user's account has
    /// all of those), so each one commissions pay is spare.
    fn journals_of(&self, u: &super::model::Unlock) -> (f64, f64, f64) {
        if u.item == 0 { return (0.0, 0.0, 0.0); }
        let paid = self.flow.get(&u.item).map_or(0.0, |x| x.0);
        if u.count <= 1.0 { (u.count, u.count, paid) } else { (paid, u.count, (paid - u.count).max(0.0)) }
    }

    /// The partners unlocked: the island reached, then the player level or enough journals (T: CanMeetCondition).
    fn unlocked(&self) -> Vec<&'static super::model::Unlock> {
        let m = model();
        // every map entered, once: this runs on each Power rating
        let mut maps: Vec<i64> = m.regions.iter().zip(self.entered.iter()).filter(|(_, e)| **e).map(|(r, _)| r.map).collect();
        maps.dedup();
        m.unlock.iter().filter(|u| {
            let (have, need, _) = self.journals_of(u);
            let there = u.map == 0 || maps.contains(&u.map);
            there && self.level() >= u.level && have >= need - 1e-6 && !self.real.not_held.contains(&u.name)
        }).collect()
    }

    /// Each unlocked partner and its affinity level. A partner's spare journals are its own; gifts and commission
    /// affinity are one pool, spent level by level where a point buys the most Power. The rank caps the level (T).
    pub fn partners(&self) -> std::rc::Rc<Vec<(String, u32)>> {
        type Now = (u64, usize, u32, u64);
        thread_local!(static SEEN: RefCell<HashMap<Now, std::rc::Rc<Vec<(String, u32)>>>> = RefCell::new(HashMap::new()));
        let now: Now = (self.people_rev, self.idx, self.level(), self.affinity_fp.to_bits() ^ self.gift_fp.iter().fold(0u64, |a, x| a.rotate_left(13) ^ x.to_bits()));
        if let Some(v) = SEEN.with(|c| c.borrow().get(&now).cloned()) { return v; }
        let v = self.share_affinity();
        SEEN.with(|c| { let mut c = c.borrow_mut(); if c.len() > 20_000 { c.clear(); } c.insert(now, v.clone()); });
        v
    }

    fn share_affinity(&self) -> std::rc::Rc<Vec<(String, u32)>> {
        type Key = (usize, u32, i64, [i64; 4], Vec<(usize, i64)>);
        thread_local!(static CACHE: RefCell<HashMap<Key, std::rc::Rc<Vec<(String, u32)>>>> = RefCell::new(HashMap::new()));
        let m = model();
        let open = self.unlocked();
        let own: Vec<f64> = open.iter().map(|u| {
            m.journals.get(&u.item).map_or(0.0, |v| v * self.journals_of(u).2)
                + self.real.companion_fp.as_ref().and_then(|x| x.get(&u.name)).copied().unwrap_or(0.0)
        }).collect();
        let key: Key = (self.idx, self.level() / 5, (self.affinity_fp / 100.0) as i64, self.gift_fp.map(|x| (x / 100.0) as i64),
            open.iter().zip(&own).map(|(u, o)| (u.curve as usize * 64 + u.name.len(), (*o / 100.0) as i64)).collect());
        if let Some(v) = CACHE.with(|c| c.borrow().get(&key).cloned()) { return v; }
        let top = m.friend.iter().enumerate().filter(|(_, (_, sub))| m.ranks.iter().position(|r| &r.sub == sub).is_some_and(|x| x <= self.idx)).map(|(i, _)| i + 1).max().unwrap_or(1);
        let exp = |lv: usize| m.friend[lv - 1].0;
        let worth: Vec<std::rc::Rc<Vec<f64>>> = open.iter().map(|u| {
            thread_local!(static W: RefCell<HashMap<(String, usize, u32, usize), std::rc::Rc<Vec<f64>>>> = RefCell::new(HashMap::new()));
            let k = (u.name.clone(), self.idx, self.level() / 5, top);
            W.with(|c| c.borrow_mut().entry(k).or_insert_with(|| std::rc::Rc::new(combat::partner_worths(self.idx, self.level() / 5 * 5, &u.name, top as u32, ""))).clone())
        }).collect();
        let mut lv: Vec<usize> = own.iter().map(|o| (1..=top).filter(|l| exp(*l) <= *o).max().unwrap_or(1)).collect();
        let mut spent: Vec<f64> = own.clone();
        // gifts by kind, and last what suits no one in particular
        let mut pool = [self.gift_fp[0], self.gift_fp[1], self.gift_fp[2], self.gift_fp[3], 0.0];
        pool[4] = (self.affinity_fp - self.gift_fp.iter().sum::<f64>()).max(0.0);
        let liked: Vec<Option<usize>> = open.iter().map(|u| (0..4).contains(&u.pref).then_some(u.pref as usize)).collect();
        loop {
            let mut best: Option<(f64, usize, usize, f64)> = None;
            for i in 0..open.len() {
                for to in lv[i] + 1..=top.min(lv[i] + 10) {
                    let cost = (exp(to) - spent[i]).max(0.0);
                    // the points handed over: fewer when the liked kind is there to give
                    let fine = liked[i].map_or(0.0, |k| pool[k] * GIFT_LIKED).min(cost);
                    let raw = fine / GIFT_LIKED + (cost - fine);
                    let rest = pool.iter().sum::<f64>() - fine / GIFT_LIKED;
                    let rate = (worth[i][to] - worth[i][lv[i]]) / raw.max(1.0);
                    if cost - fine <= rest && rate > best.map_or(0.0, |b| b.0) { best = Some((rate, i, to, cost)); }
                }
            }
            let Some((_, i, to, cost)) = best else { break };
            let mut left = cost;
            if let Some(k) = liked[i] {
                let fine = (pool[k] * GIFT_LIKED).min(left);
                pool[k] -= fine / GIFT_LIKED;
                left -= fine;
            }
            // the rest from what no one likes better first, then the largest pile
            let mut order = [4usize, 0, 1, 2, 3];
            order[1..].sort_by(|a, b| pool[*b].total_cmp(&pool[*a]));
            for k in order {
                let take = pool[k].min(left);
                pool[k] -= take;
                left -= take;
            }
            spent[i] += cost;
            lv[i] = to;
        }
        let out = std::rc::Rc::new(open.iter().zip(&lv).map(|(u, l)| (u.name.clone(), *l as u32)).collect::<Vec<_>>());
        CACHE.with(|c| c.borrow_mut().insert(key, out.clone()));
        out
    }

    fn companions(&self) -> Vec<String> { self.partners().iter().map(|x| x.0.clone()).collect() }

    /// All partners' affinity levels together.
    pub fn affinity_level(&self) -> u32 { self.partners().iter().map(|x| x.1).sum() }

    /// Lost Goddess Statues met so far, expected (T: TbExploreTokenGroupInfo): the chance per Destiny Fruit, the
    /// pity count's guarantee for a block of throws without one, and one visit per token held.
    pub fn statue_visits(&self) -> f64 {
        let t = &model().tr;
        let pity = if t.statue_pity > 0.0 { (self.merch_rolls / t.statue_pity).floor() * (1.0 - t.statue_per_throw).powf(t.statue_pity) } else { 0.0 };
        self.merch_rolls * t.statue_per_throw + pity + self.have(t.statue_token)
    }

    /// The statue's character-level draw: that share of the next level's XP for each new visit.
    fn statue_levels(&mut self) {
        let visits = self.statue_visits();
        let new = visits - self.statue_paid;
        if new <= 0.0 { return; }
        self.statue_paid = visits;
        let e = &model().level_exp;
        let level = self.level() as usize;
        let need = e.get(level + 1).map_or(0.0, |next| next - e[level]);
        self.add_xp(new * model().tr.statue_level_up * need);
    }

    /// Appearance levels and dishes (T), raw values with 10000 = 100%.
    /// Worked out once for each set of things it depends on: every Power check asks for it.
    fn bonus(&self) -> std::sync::Arc<Stats> {
        use std::hash::{Hash, Hasher};
        thread_local!(static SEEN: RefCell<HashMap<u64, std::sync::Arc<Stats>>> = RefCell::new(HashMap::new()));
        let mut h = std::collections::hash_map::DefaultHasher::new();
        (self.appearance_exp.to_bits(), self.statue_visits().to_bits(), self.real.id).hash(&mut h);
        for k in ASTRAL_STATS { self.astral.get(k).map(|v| v.to_bits()).hash(&mut h); }
        self.cooked.hash(&mut h);
        let g = &model().gems;
        (self.level() >= g.level, self.up + self.gear_season, self.gem_top()).hash(&mut h);
        for t in g.lines.iter().flat_map(|l| &l.tiers) { self.have(t.0).to_bits().hash(&mut h); }
        let key = h.finish();
        if let Some(v) = SEEN.with(|c| c.borrow().get(&key).cloned()) { return v; }
        let v = std::sync::Arc::new(self.bonus_now());
        SEEN.with(|c| c.borrow_mut().insert(key, v.clone()));
        v
    }

    fn bonus_now(&self) -> Stats {
        let m = model();
        let mut out = Stats::new();
        let lv = m.appearance_exp.iter().skip(1).filter(|x| **x <= self.appearance_exp).count();
        for row in m.appearance_attr.iter().take(lv + 1) { combat::add(&mut out, row, 1.0); }
        // the Destiny exploration statue's stat draws; map Lost Statues give idle income only
        combat::add(&mut out, &model().tr.statue_stats, self.statue_visits());
        for k in ASTRAL_STATS {
            if let Some(v) = self.astral.get(k) { *out.entry(k.into()).or_insert(0.0) += v; }
        }
        for (k, &n) in self.cooked.iter().enumerate() {
            let d = &m.dishes[k];
            for (p, v) in &d.props { *out.entry(p.clone()).or_insert(0.0) += v * dish_uses_worth(&d.tiers, n); }
        }
        self.gem_stats(&mut out);
        combat::add(&mut out, &self.real.fixed, 1.0);
        out
    }

    /// The highest gem tier that can be merged: the high-rank merge (tier 6 up) opens at Champion.
    fn gem_top(&self) -> usize { if self.rank_reached("Gold") { 15 } else { 5 } }
    fn rank_reached(&self, rank: &str) -> bool { model().ranks.iter().position(|r| r.sub.starts_with(rank)).is_some_and(|i| self.idx >= i) }

    /// The best gems the holdings (in tier 1 gems, by line) can be merged into for the sockets a gear "+" level opens:
    /// (socket, line and tier held), and what each line has left over.
    fn gem_fill(&self, plus: u32) -> (Vec<(&'static str, Option<(usize, usize)>)>, Vec<f64>) {
        let g = &model().gems;
        let mut left: Vec<f64> = g.lines.iter().map(|l| l.tiers.iter().zip(&g.cost).map(|(t, c)| self.have(t.0) * c).sum()).collect();
        // the socket's level is taken to be the piece's "+" level (assumed)
        let mut open: Vec<(&'static str, Option<(usize, usize)>)> = g.sockets.iter().filter(|x| x.1 <= plus).map(|x| (x.0.as_str(), None)).collect();
        // fill or raise whichever socket gains the most per gem spent
        loop {
            let mut best: Option<(f64, usize, usize, usize, f64)> = None;
            for (s, held) in open.iter().enumerate() {
                for (l, t, price, rate) in self.gem_steps(held) {
                    if price <= left[l] && rate > 0.0 && best.is_none_or(|b| rate > b.0) { best = Some((rate, s, l, t, price)); }
                }
            }
            let Some((_, s, l, t, price)) = best else { break };
            left[l] -= price;
            open[s].1 = Some((l, t));
        }
        (open, left)
    }

    /// What one socket can take next: (line, tier, tier 1 gems it costs, fight worth gained per tier 1 gem).
    fn gem_steps(&self, socket: &(&str, Option<(usize, usize)>)) -> Vec<(usize, usize, f64, f64)> {
        let g = &model().gems;
        let worth = |line: usize, tier: usize| g.lines[line].tiers[tier].1.iter().map(|(p, v)| gem_weight(p) * v).sum::<f64>();
        let step = |l: usize, t: usize, price: f64, was: f64| (l, t, price, (worth(l, t) - was) / price);
        match socket.1 {
            Some((l, t)) => if t + 1 < g.lines[l].tiers.len().min(self.gem_top()) { vec![step(l, t + 1, g.cost[t + 1] - g.cost[t], worth(l, t))] } else { vec![] },
            None => (0..g.lines.len()).filter(|&l| g.lines[l].slots.iter().any(|x| x == socket.0)).map(|l| step(l, 0, g.cost[0], 0.0)).collect(),
        }
    }

    /// The stats of the gems socketed now.
    fn gem_stats(&self, out: &mut Stats) {
        let g = &model().gems;
        if self.level() < g.level || g.lines.iter().flat_map(|l| &l.tiers).all(|t| self.have(t.0) <= 0.0) { return; }
        for (_, held) in self.gem_fill(self.up + self.gear_season).0 {
            if let Some((l, t)) = held { for (p, v) in &g.lines[l].tiers[t].1 { *out.entry(p.clone()).or_insert(0.0) += v; } }
        }
    }

    /// Sell a tier 5 gem (the only tier traded) when the Power its Dawnium buys (dawn_rate, from the last Dawnium
    /// purchase) is more than the Power the same gems add kept, in the best next step of their line with every socket open.
    fn sell_gems(&mut self) {
        let m = model();
        let day = self.day;
        for t in m.market.iter().filter(|t| t.kind == "Gem" && day >= t.opens) {
            let Some((line, tier)) = m.gems.lines.iter().enumerate().find_map(|(l, x)| x.tiers.iter().position(|y| y.0 == t.item).map(|k| (l, k))) else { continue };
            let price = m.gems.cost[tier];
            let (mut sold, mut gross) = (0u32, 0.0);
            loop {
                let held: f64 = m.gems.lines[line].tiers.iter().take(tier + 1).zip(&m.gems.cost).map(|(x, c)| self.have(x.0) * c).sum();
                if held < price { break; }
                let (open, _) = self.gem_fill(u32::MAX);
                let base = self.build();
                let now = combat::power(&base);
                let mut kept = 0.0f64;
                for socket in &open {
                    for (l, next, cost, _) in self.gem_steps(socket) {
                        if l != line { continue; }
                        let mut b = base.clone();
                        for (p, v) in &m.gems.lines[l].tiers[next].1 { *b.bonus.entry(p.clone()).or_insert(0.0) += v; }
                        if let Some((hl, ht)) = socket.1 { for (p, v) in &m.gems.lines[hl].tiers[ht].1 { *b.bonus.entry(p.clone()).or_insert(0.0) -= v; } }
                        kept = kept.max((combat::power(&b) - now) / cost);
                    }
                }
                let rate = super::market::tax_rate("TradingPost", self.monthly_gross + gross, self.real.trade_privilege);
                if t.std * (1.0 - rate) * self.dawn_rate <= kept * price { break; }
                // taken from the smallest gems up
                let mut need = price;
                for (x, c) in m.gems.lines[line].tiers.iter().take(tier + 1).zip(&m.gems.cost) {
                    let n = (need / c).min(self.have(x.0));
                    if n > 0.0 { self.give(x.0, -n); need -= n * c; }
                }
                sold += 1;
                gross += t.std;
                if sold >= 200 { break; }
            }
            if sold == 0 { continue; }
            let net = super::market::net_sale("TradingPost", gross, self.monthly_gross, self.real.trade_privilege);
            self.monthly_gross += gross;
            self.give(DAWN, net);
            self.sold += net;
        }
    }

    /// Split Mirage's wave record boxes (from Champion, once unlocked) and the Nexus Tournament server
    /// reward boxes (from Champion; the tournament is every two weeks, in-game text).
    fn gem_day(&mut self) {
        let m = model();
        if !self.rank_reached("Gold") { return; }
        if self.event_open(1) {
            for &(item, n) in &m.gems.joint { let more = 1.0 + self.income_bonus("GemAwardProp"); self.give(item, n * more); }
        }
        if self.day % 14 != 0 || !self.has_entered(12) { return; }
        for (r, mode, item, n) in &m.gems.team {
            if m.ranks[self.idx].sub.starts_with(r.as_str()) && (mode == "TeamChallenge4v4" || self.rank_reached("Saint")) { self.give(*item, *n); }
        }
    }

    // ---------------------------------------------------------------- classes
    /// Whether the class levels for the next class are already there.
    /// The class levels and total the next class asks are there (T: TbProfessionBaseInfo.PromoteConditon).
    pub fn gate_met(&self) -> bool {
        self.class.line().get(self.class_at + 1).is_some_and(|c| self.class_lv[self.class_at] >= c.gate.0 && self.class_total() >= c.gate.1)
    }

    fn class_total(&self) -> u32 { self.class_lv[..=self.class_at].iter().sum() }

    /// Whether the area of the next class's tutor has been reached.
    fn tutor_reached(&self) -> bool {
        let m = model();
        self.class.line().get(self.class_at + 1).and_then(|c| c.tutor).is_some_and(|k| m.region_index.get(&k).is_some_and(|i| self.entered[*i]))
    }

    /// Standard Prayers: skill ranks pay badges to the skill's class. Only the current class's badges can be spent.
    pub fn pulls(&mut self, n: u32) {
        self.pulled += n;
        let line = self.class.line();
        let at = self.class_at;
        let lower: f64 = line[..at].iter().map(|c| c.pool).sum();
        let share = super::classes::highest_share(line, at);
        // the lower classes' drops still level them
        for c in 0..at { self.class_badges[c] += BADGES_PER_PULL * n as f64 * (1.0 - share) * line[c].pool / lower; }
        self.class_badges[at] += BADGES_PER_PULL * n as f64 * share;
        self.level_classes();
    }

    /// Covenite (Premium Prayer) pays the current class only, so it is held once the next class is open.
    pub fn level_classes(&mut self) {
        let line = self.class.line();
        // Covenite from commissions and shops arrives as an item
        let n = self.have(COVENITE).floor();
        if n > 0.0 && !self.gate_met() { self.give(COVENITE, -n); self.covenite += n; }
        loop {
            for c in 0..=self.class_at {
                while let Some((_, cost)) = line[c].cost.iter().find(|x| x.0 == self.class_lv[c] + 1) {
                    if self.class_badges[c] < *cost { break; }
                    self.class_badges[c] -= cost;
                    self.class_lv[c] += 1;
                }
            }
            if self.gate_met() && self.tutor_reached() {
                self.class_at += 1;
                self.note(format!("took the {} class", line[self.class_at].name));
                continue;
            }
            if self.covenite >= 1.0 && !self.gate_met() {
                self.covenite -= 1.0;
                self.pulled += 1;
                self.class_badges[self.class_at] += BADGES_PER_PULL;
                continue;
            }
            break;
        }
    }

    /// Cook while ingredients last, each dish eaten (permanent stats) or sold, whichever adds more Power: a sale is
    /// worth what the Dawnium buys. Ingredients are sold raw only past what dishes can use. The seasoning Rolla must
    /// not eat into what the next rank or relic level is waiting for. An ingredient a dish is short of is fetched
    /// from its node or monsters when they refresh without a daily cap.
    fn cook(&mut self, spare: bool) {
        let m = model();
        loop {
            let hold = self.hold(ROLLA);
            let relic = self.relic_target().filter(|t| t.2 <= 0.0);
            let (relic_bar, saving) = relic.map_or((0.0, hold), |t| (t.0, hold + t.1.min(self.have(ROLLA))));
            // gear counts even while its ore is still to come: the Rolla spent today would be missing then
            let bar = relic_bar.max(self.gear_step_gain());
            let upgrades = hold + self.next_costs().get(&ROLLA).copied().unwrap_or(0.0);
            let saving = saving.max(upgrades);
            let base = self.power();
            // (value, dish, seasoning Rolla, Dawnium if sold)
            let mut best: Option<(f64, usize, f64, f64)> = None;
            for (k, d) in m.dishes.iter().enumerate() {
                if !self.knows(d) { continue; }
                let rolla: f64 = d.mats.iter().filter_map(|(i, n)| m.seasonings.get(i).map(|p| p * n)).sum();
                if rolla > 0.0 && self.have(ROLLA) - rolla < hold { continue; }
                if !self.can_fill(d) { continue; }
                let sale = self.sale(d.id, 1.0);
                let mut t = self.clone_light();
                t.cooked[k] += 1;
                let eat = t.power() - base;
                let sold = sale * self.dawn_rate;
                let value = eat.max(sold);
                // seasoning Rolla: see the upgrades it competes with
                // before upgrades and the shop only a dish beating them takes Rolla; after, what they left may
                if rolla > 0.0 && value / rolla <= bar && (!spare || self.have(ROLLA) - rolla < saving) { continue; }
                // eating or cooking gives up what the raw ingredients would have sold for
                let raw: f64 = d.mats.iter().filter(|(i, _)| !m.seasonings.contains_key(i)).map(|(i, n)| self.sale(*i, *n)).sum();
                if value > raw * self.dawn_rate && best.is_none_or(|b| value > b.0) { best = Some((value, k, rolla, if sold > eat { sale } else { 0.0 })); }
            }
            let Some((_, k, rolla, sale)) = best else { break };
            for (i, n) in &m.dishes[k].mats {
                if m.seasonings.contains_key(i) { continue; }
                let short = n - self.have(*i);
                if short > 0.0 { self.give(*i, short); }
                self.give(*i, -n);
            }
            self.give(ROLLA, -rolla);
            if sale > 0.0 { self.give(DAWN, sale); self.sold += sale; } else { self.cooked[k] += 1; }
        }
    }

    /// What `n` of an item brings on the Trading Post after tax, in Dawnium (0 if it is not traded or not open).
    fn sale(&self, item: i64, n: f64) -> f64 {
        let m = model();
        let Some(t) = m.market.iter().find(|x| x.item == item && self.day >= x.opens) else { return 0.0 };
        let gross = n * t.std;
        super::market::net_sale("TradingPost", gross, self.monthly_gross, self.real.trade_privilege)
    }

    /// Whether everything `d` is short of can be fetched on a map entered (time spent is not limited).
    fn can_fill(&self, d: &Dish) -> bool {
        d.mats.iter().filter(|(i, n)| !model().seasonings.contains_key(i) && self.have(*i) < *n).all(|(i, _)| self.fetchable(*i))
    }

    fn fetchable(&self, item: i64) -> bool {
        let m = model();
        let entered = |map: i64| map == 0 || m.regions.iter().enumerate().any(|(i, r)| self.entered[i] && r.map == map);
        m.quick_sources.iter().any(|x| x.0 == item && entered(x.1))
    }

    /// The dish worth buying ingredients for on the Trading Post (at the standard price, listings assumed): Power per
    /// Dawnium, counting what the ingredients already held would have sold for. Returns (score, dish, Dawnium paid).
    pub fn dish_offer(&self) -> Option<(f64, usize, f64)> {
        let m = model();
        let base = self.power();
        let mut best: Option<(f64, usize, f64)> = None;
        'dish: for (k, d) in m.dishes.iter().enumerate() {
            if !self.knows(d) { continue; }
            let rolla: f64 = d.mats.iter().filter_map(|(i, n)| m.seasonings.get(i).map(|p| p * n)).sum();
            if rolla > 0.0 && self.have(ROLLA) - rolla < self.hold(ROLLA) { continue; }
            let (mut price, mut held) = (0.0, 0.0);
            for (i, n) in &d.mats {
                if m.seasonings.contains_key(i) { continue; }
                held += self.sale(*i, self.have(*i).min(*n));
                let short = n - self.have(*i);
                if short <= 0.0 || self.fetchable(*i) { continue; }
                let Some(t) = m.market.iter().find(|x| x.item == *i && self.day >= x.opens) else { continue 'dish };
                price += short * t.std;
            }
            if price <= 0.0 { continue; }
            let mut t = self.clone_light();
            t.cooked[k] += 1;
            let score = (t.power() - base) / (price + held);
            if score > 1e-9 && best.is_none_or(|b| score > b.0) { best = Some((score, k, price)); }
        }
        best
    }

    /// What Dawnium (or Luminium, 1:1) is worth paying, at today's Power and `rate`, the Power a Dawnium buys
    /// elsewhere. Per dish: (dish, Power of the next cook, most to pay for its ingredients,
    /// their Trading Post price, most to pay for the recipe, cooks worth buying). The recipe figure is what every later
    /// cook is still worth after paying for its ingredients. Dishes with an ingredient not traded yet are left out.
    pub fn dish_prices(&self, rate: f64) -> Vec<(usize, f64, f64, f64, f64, u32)> {
        let m = model();
        if rate <= 0.0 { return vec![]; }
        let mut out = vec![];
        'dish: for (k, d) in m.dishes.iter().enumerate() {
            let mut cost = 0.0;
            for (i, n) in d.mats.iter().filter(|(i, _)| !m.seasonings.contains_key(i)) {
                let Some(t) = m.market.iter().find(|x| x.item == *i && self.day >= x.opens) else { continue 'dish };
                cost += n * t.std;
            }
            let (mut t, mut last) = (self.clone_light(), self.power());
            let (mut next, mut recipe, mut cooks) = (0.0, 0.0, 0);
            for n in 0..500 {
                t.cooked[k] += 1;
                let now = t.power();
                let worth = (now - last) / rate;
                if n == 0 { next = now - last; }
                last = now;
                if worth <= cost { break; }
                recipe += worth - cost;
                cooks += 1;
            }
            out.push((k, next, next / rate, cost, recipe, cooks));
        }
        out
    }

    /// Buy what `dish_offer` found short, cook it and eat it.
    pub fn buy_dish(&mut self, k: usize, price: f64) {
        let m = model();
        self.give(DAWN, -price);
        for (i, n) in &m.dishes[k].mats {
            let short = n - self.have(*i);
            if !m.seasonings.contains_key(i) && short > 0.0 { self.give(*i, short); }
        }
        self.eat(k);
    }

    /// Recipes for Luminium, which exchanges 1:1 to Dawnium: one is bought only when it brings back more than it
    /// costs before the season ends. Each cook its ingredients allow is worth the better of the sale (after tax, less
    /// what the raw ingredients would have sold for and the seasoning) and the Power eating it adds, in Dawnium at
    /// what Dawnium buys now. The best return per Luminium goes first. Buyers for listed dishes are assumed.
    fn buy_recipes(&mut self) {
        let m = model();
        loop {
            let budget = self.have(LUMINIUM);
            if budget <= 0.0 { return; }
            let left = self.season().map_or(model().tr.season_days, |s| if s.end == u32::MAX { model().tr.season_days } else { s.end - self.day }) as f64;
            let mut best: Option<(f64, i64, f64, f64, u32, u32)> = None;
            for (k, d) in m.dishes.iter().enumerate() {
                if self.knows(d) { continue; }
                let Some(&price) = m.recipe_prices.get(&d.recipe) else { continue };
                if price > budget { continue; }
                // a day of an ingredient: what has arrived per day, or a capped node on a map entered
                let supply = |i: i64| {
                    let node = m.ingredient_nodes.iter().flat_map(|(cap, maps)| maps.iter()
                        .filter(|x| m.regions.iter().enumerate().any(|(j, r)| self.entered[j] && r.map == x.0))
                        .flat_map(move |x| x.1.iter().filter(move |y| y.0 == i).map(move |y| y.1 * cap))).fold(0.0, f64::max);
                    let fetched = if self.fetchable(i) { f64::INFINITY } else { 0.0 };
                    self.supply(i).max(node).max(fetched)
                };
                let cooks = d.mats.iter().filter(|(i, _)| !m.seasonings.contains_key(i))
                    .map(|(i, n)| (self.have(*i) + supply(*i) * left) / n).fold(left, f64::min).floor() as u32;
                let raw: f64 = d.mats.iter().filter(|(i, _)| !m.seasonings.contains_key(i)).map(|(i, n)| self.sale(*i, *n)).sum();
                // seasoning is paid in Rolla, priced by what a Dawnium buys of it
                let rolla: f64 = d.mats.iter().filter_map(|(i, n)| m.seasonings.get(i).map(|p| p * n)).sum();
                let rolla_cost = if self.dawn_rate > 0.0 { rolla * self.gear_step_gain() / self.dawn_rate } else { 0.0 };
                let listed = m.market.iter().any(|x| x.item == d.id && (x.opens as f64) < self.day as f64 + left);
                let std = m.market.iter().find(|x| x.item == d.id).map_or(0.0, |x| x.std);
                let net = super::market::net_sale("TradingPost", std, self.monthly_gross, self.real.trade_privilege);
                let sale = if listed { net - raw - rolla_cost } else { 0.0 };
                let (mut t, mut last) = (self.clone_light(), self.power());
                let (mut back, mut sold, mut eaten) = (0.0, 0, 0);
                for _ in 0..cooks {
                    t.cooked[k] += 1;
                    let now = t.power();
                    let eat = if self.dawn_rate > 0.0 { (now - last) / self.dawn_rate - raw } else { 0.0 };
                    if eat >= sale && eat > 0.0 { back += eat; eaten += 1; last = now; }
                    else if sale > 0.0 { back += sale; sold += 1; t.cooked[k] -= 1; }
                    else { break; }
                }
                if back > price && best.is_none_or(|b| back / price > b.0) { best = Some((back / price, d.recipe, price, back, sold, eaten)); }
            }
            let Some((_, recipe, price, back, sold, eaten)) = best else { return };
            self.give(LUMINIUM, -price);
            self.give(recipe, 1.0);
            self.note(format!("bought {} for {price:.0} Luminium: {back:.0} Dawnium back expected, {sold} to sell, {eaten} to eat",
                m.items.get(&recipe).cloned().unwrap_or_default()));
        }
    }

    /// A recipe bought, or counted as dropped: recipes drop at random, so as many different ones are counted as
    /// the chances so far make expected (sum of 1 - e^-n), the likeliest first.
    pub(crate) fn knows(&self, d: &Dish) -> bool {
        if d.recipe == 0 { return true; }
        let got = |r: i64| self.flow.get(&r).map_or(0.0, |f| f.0);
        let n = got(d.recipe);
        if n >= 1.0 { return true; }
        if n <= 0.0 { return false; }
        let (mut expected, mut ahead) = (0.0, 0);
        for o in &model().dishes {
            let v = got(o.recipe);
            if v <= 0.0 || v >= 1.0 { continue; }
            expected += 1.0 - (-v).exp();
            if v > n || (v == n && o.recipe < d.recipe) { ahead += 1; }
        }
        ahead < expected as usize
    }

    /// What a day of an ingredient can be expected to bring in: what has arrived so far, per day played.
    fn supply(&self, item: i64) -> f64 { self.flow.get(&item).map_or(0.0, |f| f.0) / self.day.max(1) as f64 }

    /// How many cooks of `d` the other ingredients allow within `days`, seasonings not counted (they are bought).
    pub(crate) fn cooks_possible(&self, d: &Dish, but: i64, days: f64) -> f64 {
        d.mats.iter().filter(|(i, _)| *i != but && !model().seasonings.contains_key(i))
            .map(|(i, n)| (self.have(*i) + self.supply(*i) * days) / n).fold(f64::INFINITY, f64::min)
    }

    /// Ingredient nodes are capped per day but the map is free to choose: each group is gathered on the map whose
    /// drop is worth most to the dishes known, valued by the Power one more cook adds per ingredient used. An
    /// ingredient counts for less when the dish's other ingredients arrive too slowly for a week of cooking.
    fn gather_ingredients(&mut self) {
        let m = model();
        if m.ingredient_nodes.is_empty() { return; }
        let base = self.power();
        let gains: Vec<(usize, f64)> = m.dishes.iter().enumerate().filter(|(_, d)| self.knows(d)).map(|(k, _)| {
            let mut t = self.clone_light();
            t.cooked[k] += 1;
            (k, t.power() - base)
        }).filter(|x| x.1 > 0.0).collect();
        for (cap, maps) in &m.ingredient_nodes {
            let entered = |map: i64| m.regions.iter().enumerate().any(|(i, r)| self.entered[i] && r.map == map);
            let worth = |items: &[(i64, f64)]| -> (f64, f64) {
                let power = items.iter().map(|(i, v)| v * gains.iter().map(|(k, g)| {
                    let d = &m.dishes[*k];
                    if !d.mats.iter().any(|x| x.0 == *i) { return 0.0; }
                    let used: f64 = d.mats.iter().filter(|x| !m.seasonings.contains_key(&x.0)).map(|x| x.1).sum();
                    g / used * (self.cooks_possible(d, *i, 7.0)).min(1.0)
                }).fold(0.0, f64::max)).sum();
                // nothing to cook with it: what it would sell for
                (power, items.iter().map(|(i, v)| v * m.market.iter().find(|x| x.item == *i).map_or(0.0, |x| x.std)).sum())
            };
            let best = maps.iter().filter(|x| entered(x.0)).map(|x| (worth(&x.1), &x.1))
                .max_by(|a, b| a.0 .0.total_cmp(&b.0 .0).then(a.0 .1.total_cmp(&b.0 .1)));
            if let Some((_, items)) = best { for (i, v) in items { self.give(*i, v * cap); } }
        }
    }

    /// Sell, at the standard price, gems and whatever ingredients no known dish can still use before the season
    /// ends. Tax bracket is taken per sale (assumed).
    fn sell_surplus(&mut self) {
        let m = model();
        for t in &m.market {
            if t.kind != "CookingMaterial" || self.day < t.opens { continue; }
            let left = self.season().map_or(model().tr.season_days, |s| if s.end == u32::MAX { model().tr.season_days } else { s.end - self.day }) as f64;
            let keep = m.dishes.iter().filter(|d| self.knows(d)).filter_map(|d| {
                let need = d.mats.iter().find(|x| x.0 == t.item)?.1;
                Some(need * self.cooks_possible(d, t.item, left).min(left).ceil())
            }).fold(0.0, f64::max);
            let n = (self.have(t.item) - keep).floor();
            if n < 1.0 { continue; }
            let gross = n * t.std;
            let net = super::market::net_sale("TradingPost", gross, self.monthly_gross, self.real.trade_privilege);
            self.monthly_gross += gross;
            self.give(t.item, -n);
            self.give(DAWN, net);
            self.sold += net;
        }
    }

    /// (expected raw relic stats, relics owned)
    pub fn relic_info(&self) -> &(Stats, f64) { &self.relics }

    /// Power per raw point of each relic stat for an account like this one.
    fn relic_weights(&self) -> std::rc::Rc<Vec<f64>> {
        thread_local!(static CACHE: RefCell<HashMap<(usize, u32), std::rc::Rc<Vec<f64>>>> = RefCell::new(HashMap::new()));
        let key = (self.idx, self.level() / 5);
        if let Some(w) = CACHE.with(|c| c.borrow().get(&key).cloned()) { return w; }
        const STEP: f64 = 10_000.0;
        let at = |p: Option<&String>| combat::power(&Build { worn: self.worn(), level: key.1 * 5 + 2, idx: self.idx, up: 0, slot: 1, relics: p.map(|p| (p.clone(), STEP)).into_iter().collect(), ..Default::default() });
        let zero = at(None);
        let w = std::rc::Rc::new(badges::tables().props.iter().map(|p| (at(Some(p)) - zero) / STEP).collect::<Vec<f64>>());
        CACHE.with(|c| c.borrow_mut().insert(key, w.clone()));
        w
    }

    /// Pull ten badges at a time into the open region (and element) that gains the most. A pull is worth what the
    /// worn relics add in the class's fights and what every relic owned adds in stats, worn or not. Nothing is held
    /// back for a later region. Under the recommended Power, only Power counts (user's ruling, facts PL116).
    /// Order: Mythic, Legendary, Elemental, Epic, Rare.
    pub fn pull_relics(&mut self) {
        let m = model();
        let t = badges::tables();
        // no badge left to place: nothing to plan
        if (0..5).all(|b| (self.have(t.badges[b].item) / t.badges[b].per) as u32 <= self.relic_pulls.iter().filter(|x| x.0.badge == b).map(|x| x.1).sum::<u32>()) { return; }
        let weights = self.relic_weights();
        let worth = |pulls: &badges::Pulls, level: u32| -> f64 {
            let x = badges::plan_stats(pulls, &self.chosen, level, &weights).0;
            t.props.iter().zip(weights.iter()).map(|(p, w)| x.get(p).copied().unwrap_or(0.0) * w).sum()
        };
        let maps: HashSet<i64> = m.regions.iter().enumerate().filter(|(i, r)| self.entered[*i] && r.map >= 11).map(|(_, r)| r.map).collect();
        // A: an island's second and third relic region open with the island (T: they need a finished task there)
        let open: Vec<usize> = (0..t.pools.len()).filter(|p| maps.contains(&t.pools[*p].map)).collect();
        if open.is_empty() { return; }
        let level = self.relic_lv + self.relic_season;
        let mut changed = false;
        for b in [3usize, 2, 4, 1, 0] {
            loop {
                let done: u32 = self.relic_pulls.iter().filter(|x| x.0.badge == b).map(|x| x.1).sum();
                let want = (self.have(t.badges[b].item) / t.badges[b].per) as u32;
                if want <= done { break; }
                let n = ((want - done) / 4).max(10).min(want - done);
                // ten pulls, or a quarter of a large pile; one set of ten from a fresh region rarely beats anything worn, so regions are compared over a long run
                let look = (want - done).max(100);
                // what is worn is judged by the class's fights; by Power only while under the recommended Power
                let by_fight = self.power_short().is_none() && self.fight_worth(&self.relic_pulls) >= 0.0 && !m.relic_fight.is_empty();
                // fight values are 10,000 x the log gain in the fights; owned stats go on the same scale as a share of today's Power
                // A: a gain in Power is worth the same gain in fights
                let now = self.power().max(1.0);
                let rate = |p: &badges::Pulls| if by_fight { self.fight_worth(p) + 1e4 * worth(p, level) / now } else { worth(p, level) };
                let base = rate(&self.relic_pulls);
                let each = |s: badges::Spot| { let mut p = self.relic_pulls.clone(); badges::put(&mut p, s, look); (rate(&p) - base) / look as f64 };
                let best = |pools: &[usize]| if by_fight {
                    badges::spots(b, pools).into_iter().map(|s| (each(s), s)).max_by(|a, b| a.0.total_cmp(&b.0)).map(|x| x.1)
                } else {
                    badges::plan_choose(&self.relic_pulls, &self.chosen, b, n, look, pools, level, &weights)
                };
                let Some(spot) = best(&open) else { break };
                badges::put(&mut self.relic_pulls, spot, n);
                changed = true;
            }
        }
        if changed { self.relic_stats(); }
    }
    /// Power per badge of kind `b` once `coming` of them have been placed where they gain most among the open regions.
    pub(crate) fn badge_gain(&self, b: usize, coming: f64) -> f64 {
        let t = badges::tables();
        let maps: HashSet<i64> = model().regions.iter().enumerate().filter(|(i, r)| self.entered[*i] && r.map >= 11).map(|(_, r)| r.map).collect();
        let open: Vec<usize> = (0..t.pools.len()).filter(|p| maps.contains(&t.pools[*p].map)).collect();
        let (weights, level) = (self.relic_weights(), self.relic_lv + self.relic_season);
        let worth = |pulls: &badges::Pulls| -> f64 {
            let x = badges::plan_stats(pulls, &self.chosen, level, &weights).0;
            t.props.iter().zip(weights.iter()).map(|(p, w)| x.get(p).copied().unwrap_or(0.0) * w).sum()
        };
        let done: u32 = self.relic_pulls.iter().filter(|x| x.0.badge == b).map(|x| x.1).sum();
        let more = ((coming / t.badges[b].per) as u32).saturating_sub(done);
        let mut p = self.relic_pulls.clone();
        for n in [more, 10] {
            if n == 0 { continue; }
            let Some(spot) = badges::plan_choose(&p, &self.chosen, b, n, n, &open, level, &weights) else { return 0.0 };
            if n == more && more != 10 { badges::put(&mut p, spot, n); continue; }
            let before = worth(&p);
            badges::put(&mut p, spot, 10);
            return (worth(&p) - before).max(0.0) / (10.0 * t.badges[b].per);
        }
        0.0
    }

    /// Power from one more level on all 20 relic slots
    fn relic_gain(&self) -> f64 {
        let mut t = self.clone_light();
        t.relic_lv += 1; // one level more, whichever kind it is
        t.relic_stats();
        t.power() - self.power()
    }
    /// Power per Rolla of the next gear step (0 = gear is at its cap, or its materials are not held)
    fn gear_gain(&self) -> f64 {
        let Some(cost) = self.gear_cost() else { return 0.0 };
        if cost.iter().any(|(i, v)| *i != ROLLA && self.have(*i) < *v) { return 0.0; }
        self.gear_step_gain()
    }

    /// Power per Rolla of the next gear level, whether or not its materials are here.
    fn gear_step_gain(&self) -> f64 {
        let Some(cost) = self.gear_cost() else { return 0.0 };
        let mut t = self.clone_light();
        t.up += 1;
        (t.power() - self.power()) / (cost.iter().filter(|x| x.0 == ROLLA).map(|x| x.1).sum::<f64>() * self.pieces()).max(1.0)
    }
    pub(crate) fn relic_stats(&mut self) {
        let (lv, w) = (self.relic_lv + self.relic_season, self.relic_weights());
        let mut now = badges::plan_stats(&self.relic_pulls, &self.chosen, lv, &w);
        if self.relic_part > 0 {
            let next = badges::plan_stats(&self.relic_pulls, &self.chosen, lv + 1, &w);
            let share = self.relic_part as f64 / RELIC_COUNT;
            for (p, v) in &next.0 { let e = now.0.entry(p.clone()).or_insert(0.0); *e += (v - *e) * share; }
            now.1 += (next.1 - now.1) * share;
        }
        self.relics = std::sync::Arc::new(now);
    }
    /// The gear and slot levels held, pieces ahead included, as one number each for the caches.
    fn up_key(&self) -> u32 { (self.up + self.gear_season) * 16 + self.gear_part }
    fn slot_key(&self) -> u32 { (self.slot + self.skill_season) * 16 + self.slot_part }

    /// The next relic level as a target: (Power per Rolla, its Rolla, plain sand still missing). Missing sand is
    /// priced at the shop, so a level short of it can still be saved for.
    fn relic_target(&self) -> Option<(f64, f64, f64)> {
        let m = model();
        if self.relics.1 <= 0.0 { return None; }
        let mats = self.relic_next()?;
        let (mut rolla, mut missing) = (0.0, 0.0);
        for (item, v) in &mats {
            if *item == ROLLA { rolla += v; continue; }
            let Some(k) = SANDS.iter().position(|x| x == item) else { continue };
            let held: f64 = (0..=k).map(|j| self.have(SANDS[j]) * 5f64.powi(j as i32)).sum();
            missing += (v * 5f64.powi(k as i32) - held).max(0.0);
        }
        let price = m.shop_offers.get(self.idx)?.iter().filter(|x| x.0 == SAND).map(|x| x.2 / x.1).fold(f64::INFINITY, f64::min);
        if missing > 0.0 && !price.is_finite() { return None; }
        let all = rolla + if missing > 0.0 { missing * price } else { 0.0 };
        Some((self.relic_gain() / (all * RELIC_COUNT).max(1.0), rolla, missing))
    }

    /// Raise all 20 relic slots a level at a time while the sand and Rolla last, up to the rank's cap (T: TbSystemLevelLimitInfo).
    /// Levels belong to the slots, so the number of relics does not matter. Rare and higher sand is merged
    /// from the one below, five to one (T: TbItemMergeInfo); costs are TbTreasureLevelInfo's.
    pub(crate) fn upgrade_relics(&mut self) {
        let m = model();
        loop {
            if self.relics.1 <= 0.0 { return; }
            let Some(mats) = self.relic_next() else { return };
            let rolla: f64 = mats.iter().filter(|x| x.0 == ROLLA).map(|x| x.1).sum();
            if self.have(ROLLA) < self.hold(ROLLA) + rolla { return; }
            let mut held: Vec<f64> = SANDS.iter().map(|i| self.have(*i)).collect();
            for (item, v) in &mats {
                let Some(k) = SANDS.iter().position(|x| x == item) else { continue };
                let mut need = *v;
                // take what is held of this kind, then merge the rest from the kinds below
                for j in (0..=k).rev() {
                    let rate = 5f64.powi((k - j) as i32);
                    let used = held[j].min(need * rate);
                    held[j] -= used;
                    need -= used / rate;
                }
                if need > 1e-6 { return; }
            }
            // gear waits on Rolla too: the better Power per Rolla goes first (the sand has no other use), but only
            // while the next gear step is short of nothing else; a step waiting on ore does not hold relics back
            let gear_ready = self.gear_cost().is_some_and(|c| c.iter().all(|(i, v)| *i == ROLLA || self.have(*i) >= *v));
            if gear_ready && self.relic_gain() / (rolla * RELIC_COUNT) < self.gear_gain() { return; }
            for (j, id) in SANDS.iter().enumerate() {
                let used = self.have(*id) - held[j];
                if used > 0.0 { self.give(*id, -used); self.sand_used += used * 5f64.powi(j as i32); if self.relic_lv < self.relic_cap() { self.spent[4] += used * 5f64.powi(j as i32); } }
            }
            if self.relic_lv < self.relic_cap() { self.count_spent(ROLLA, rolla); }
            self.give(ROLLA, -rolla);
            self.add_relic();
        }
    }

    /// One day of gear: the AFK rolls of this rank, and the free runs of the best dungeon on each island entered.
    fn gear_day(&mut self) {
        let m = model();
        if self.level() < 10 { return; } // A: the idle rewards and dungeon open at level 10
        if let Some(rows) = m.bed_gear("Shushi", &m.ranks[self.idx].sub) {
            let rolls = 24.0 * m.gear_per_hour * (1.0 + self.income_bonus("HangUpEquipAddPercent"));
            for (slot, d, chance) in rows {
                self.gear_rev = stamp();
                let e = self.gear_drops.entry((*slot, d.e.mc, d.quality.clone())).or_insert((0.0, d.clone()));
                e.0 += rolls * chance;
            }
        }
        // every roll beyond the one worn is melted
        if let Some(rows) = m.gear_melt.get(&format!("Shushi|{}", m.ranks[self.idx].sub)) {
            for &(item, n) in rows { self.give(item, n * 24.0 * m.gear_per_hour); }
        }
    }

    /// The highest daily dungeon the account may run: island entered, its Power and rank met. Three others of the
    /// same strength fill the party and the run ends at grade S (user).
    pub(crate) fn best_dungeon(&self) -> Option<usize> {
        let m = model();
        (0..m.gear_dungeons.len()).filter(|&i| { let d = &m.gear_dungeons[i]; self.has_entered(d.map) && self.meets(d, self.idx) }).max_by_key(|&i| (m.gear_dungeons[i].map, i))
    }

    fn meets(&self, d: &Dungeon, idx: usize) -> bool {
        let m = model();
        (d.rank.is_empty() || m.ranks.iter().position(|r| r.sub.starts_with(&d.rank)).is_some_and(|x| idx >= x)) && self.level() >= d.level
            && (d.days == 0 || m.era_start.get(&d.rank).is_some_and(|open| self.day >= open + d.days)) && self.power() >= d.rating
    }

    /// Whether the rank opening tomorrow, with its cost already held, brings a higher dungeon within reach.
    fn better_dungeon_tomorrow(&self, best: usize) -> bool {
        let m = model();
        let Some((cost, need, day)) = self.promo_cost() else { return false };
        if day != self.day + 1 || self.level() < need || cost.iter().any(|(i, v)| self.have(*i) < *v) { return false; }
        let idx = self.idx + 1;
        (best + 1..m.gear_dungeons.len()).any(|i| {
            let d = &m.gear_dungeons[i];
            let island = self.has_entered(d.map) || m.maps.iter().position(|x| *x == d.map).filter(|k| *k > 0).is_some_and(|k| {
                m.regions.iter().any(|r| r.map == d.map && r.r == 0 && m.ranks.iter().position(|x| x.sub == r.sub).is_some_and(|x| idx >= x))
                    && m.regions.iter().enumerate().any(|(j, r)| r.map == m.maps[k - 1] && self.cleared[j])
            });
            island && self.meets(d, idx)
        })
    }

    /// The day's free dungeon runs, after the day's play. They are held for a day when a higher dungeon opens
    /// tomorrow and there is room for them (T: held runs are capped).
    fn dungeon_day(&mut self) {
        let m = model();
        if self.level() < 10 { return; }
        let Some(i) = self.best_dungeon() else { return };
        let d = &m.gear_dungeons[i];
        self.dungeon_runs = (self.dungeon_runs + d.runs).min(d.hold);
        if self.dungeon_runs + d.runs <= d.hold && self.better_dungeon_tomorrow(i) { return; }
        let days = self.dungeon_runs / d.runs;
        self.dungeon_runs = 0.0;
        self.gear_rev = stamp();
        self.add_mythics(i, d.per_day * days * (1.0 + self.income_bonus("DailyDungeonFinalyAwardProp")));
        for &(item, n) in &d.ore { self.give(item, n * days); }
        self.dungeon_days += 1.0;
        self.spend_upgrades();
    }

    /// Every Demon Battlefield layer the account's Power reaches is cleared once, in order; a track opens with its
    /// island and rank (T: TbFunctionLimitInfo) after the one before it.
    fn demon_day(&mut self) {
        let m = model();
        loop {
            let power = self.power();
            let mut got: Vec<(i64, f64)> = vec![];
            while let Some((track, need, rewards)) = m.demon_layers.get(self.demon_done) {
                let (map, region, rank) = &m.demon_gates[*track - 1];
                let open = self.has_entered(*map) && (*region < 0 || m.region_index.get(&(*map, *region)).is_some_and(|i| self.cleared[*i]))
                    && m.ranks.iter().position(|r| r.sub.starts_with(rank.trim_end_matches('1'))).is_some_and(|x| self.idx >= x);
                if !open || power < *need { break; }
                self.demon_done += 1;
                for &(i, v) in rewards { match got.iter_mut().find(|x| x.0 == i) { Some(x) => x.1 += v, None => got.push((i, v)) } }
            }
            if got.is_empty() { break; }
            for (i, v) in got { if !self.grant(i, v) { self.use_item(i, v); } }
        }
    }

    /// Whether a region that opens the event is cleared (0 = Crucible of Hieromon, 1 = Split Mirage).
    fn event_open(&self, event: usize) -> bool {
        let m = model();
        m.daily_events.get(event).is_some_and(|e| e.0.iter().any(|k| m.region_index.get(k).is_some_and(|i| self.cleared[*i])))
    }

    /// Crucible of Hieromon and Split Mirage, once unlocked: today's phase of the rank era the
    /// server is in pays its whole daily step track. A: phases follow one another in table order from the day the
    /// era opens, both events run every day, and the track is finished (all but Rolla and gifts comes by 800 score).
    fn daily_event_day(&mut self) {
        let m = model();
        for (event, (_, ranks)) in m.daily_events.iter().enumerate() {
            if !self.event_open(event) { continue; }
            // the latest rank era that has opened and has phases
            let Some((start, phases)) = ranks.iter().filter_map(|(rank, phases)| {
                let era = m.ranks.iter().find(|r| r.sub.trim_end_matches(char::is_numeric) == rank.trim_end_matches(char::is_numeric) && (!rank.ends_with(char::is_numeric) || r.sub == *rank))?.era;
                self.era_day(era).filter(|d| *d <= self.day).map(|d| (d, phases))
            }).max_by_key(|x| x.0) else { continue };
            let all: u32 = phases.iter().map(|p| p.0).sum();
            if all == 0 { continue; }
            let mut at = (self.day - start) % all;
            let Some(today) = phases.iter().find(|p| { if at < p.0 { true } else { at -= p.0; false } }) else { continue };
            for &(i, v) in &today.1 {
                let gem = (5001..=5715).contains(&i) || (6450..=6454).contains(&i) || (51001..=51015).contains(&i);
                let v = if gem { v * (1.0 + self.income_bonus("GemAwardProp")) } else { v };
                if !self.grant(i, v) { self.use_item(i, v); }
            }
        }
    }

    /// The worn gear as one deterministic hash, for the caches of Power and fights.
    fn worn_key(&self) -> i64 {
        thread_local!(static SEEN: RefCell<HashMap<(u64, u32), i64>> = RefCell::new(HashMap::new()));
        let now = (self.gear_rev, self.level());
        if let Some(v) = SEEN.with(|c| c.borrow().get(&now).copied()) { return v; }
        let mut h: u64 = 0xcbf2_9ce4_8422_2325;
        let mix = |h: &mut u64, x: u64| { *h ^= x; *h = h.wrapping_mul(0x0100_0000_01b3); };
        for (slot, items) in self.worn().iter().enumerate() {
            mix(&mut h, slot as u64);
            for x in items {
                mix(&mut h, x.e.mc as u64);
                mix(&mut h, x.e.sc as u64);
                mix(&mut h, x.ilv as u64);
                mix(&mut h, (x.w * 10_000.0).round() as u64);
                for &b in x.quality.as_bytes() { mix(&mut h, b as u64); }
            }
        }
        let v = h as i64;
        SEEN.with(|c| { let mut c = c.borrow_mut(); if c.len() > 20_000 { c.clear(); } c.insert(now, v); });
        v
    }

    /// A piece the player already has: enough expected copies that its chance of being owned is 1.
    pub(crate) fn wear(&mut self, slot: usize, d: GearDrop) {
        self.gear_drops.insert((slot, d.e.mc, d.quality.clone()), (50.0, d));
        self.gear_rev = stamp();
    }

    /// What each slot wears: the strongest piece owned, weighted by the chance of owning it.
    fn worn(&self) -> Vec<Vec<Worn>> {
        let m = model();
        let level = self.level() as i64;
        let ilv = |d: &GearDrop| if d.level > 0 { d.level } else { level.min(d.cap) };
        let score = |d: &GearDrop| {
            let bonus = m.rating.quality.get(&d.quality).map_or(0.0, |c| m.raw(*c, 1, &d.e.main));
            m.raw(d.e.mc, ilv(d), &d.e.main) * (1.0 + bonus / 10000.0)
        };
        (0..5).map(|slot| {
            let mut found: Vec<(&GearDrop, f64)> = self.gear_drops.iter().filter(|(k, _)| k.0 == slot).map(|(_, (n, d))| (d, 1.0 - (-n).exp())).collect();
            // shards choose their slot, so a dungeon's pieces fill the slots one after another
            for (i, dg) in m.gear_dungeons.iter().enumerate() {
                if self.mythics[i] > slot as f64 { found.push((&dg.pieces[slot], (self.mythics[i] - slot as f64).min(1.0))); }
            }
            found.sort_by(|a, b| score(b.0).total_cmp(&score(a.0)));
            let mut left = 1.0;
            let mut out = Vec::new();
            for (d, p) in found {
                let w = left * p;
                if w > 0.001 { out.push(Worn { e: d.e.clone(), quality: d.quality.clone(), ilv: ilv(d), w, bless: 0 }); left -= w; }
            }
            // whatever is left is the story's first gear
            if left > 0.001 {
                if let Some(e) = m.starter.get(slot) { out.push(Worn { e: e.clone(), quality: "White".into(), ilv: 3, w: left, bless: 0 }); }
            }
            out
        }).collect()
    }

    pub fn build(&self) -> Build {
        Build {
            worn: self.worn(),
            skill_up: self.statue_visits() * model().tr.statue_skill_up,
            level: self.stat_level(), idx: self.idx, up: self.up + self.gear_season, slot: self.slot + self.skill_season, up_extra: self.gear_part, slot_extra: self.slot_part, pulled: self.pulled,
            aff_lv: 1, aff: self.partners().iter().map(|x| x.1).collect(), pet_lv: self.pet_lv() + self.pet_season_level(), pets: Some(self.pets_owned()), relics: self.relics.0.clone(), bonus: (*self.bonus()).clone(),
            companions: self.companions(), sets: self.real.sets.clone(), team: self.team_now(),
            trees: if self.real.team.is_some() { vec![] } else { self.pet_trees.iter().map(|x| x.1.clone()).collect() },
            classes: self.class.line().iter().zip(self.class_lv).take(1 + self.class_at).map(|c| (c.0.id.clone(), c.1 as i64)).collect(),
            ..Default::default()
        }
    }

    pub fn power(&self) -> f64 {
        let r = self.relic_info();
        let sum: f64 = r.0.values().sum();
        let key = (self.stat_level(), self.idx, self.up_key(), self.slot_key(), self.pulled / 10, self.affinity_level(), self.pet_lv() + self.pet_season_level() + 1000 * self.pet_rolls as u32 + self.team_key(), sum as i64, self.bonus().values().sum::<f64>() as i64, self.companions().len().wrapping_add((self.real.id as usize).wrapping_mul(1 << 48)).wrapping_add(16usize.wrapping_mul(self.class_lv.iter().fold(0usize, |a, x| a.wrapping_mul(1_000_003).wrapping_add(*x as usize)))),
            self.worn_key());
        if let Some(v) = POWERS.with(|c| c.borrow().get(&key).copied()) { return v; }
        let v = combat::power(&self.build());
        POWERS.with(|c| c.borrow_mut().insert(key, v));
        v
    }

    // ---------------------------------------------------------------- experience
    fn xp_top(&self) -> f64 {
        let e = &model().level_exp;
        let cap = self.level_cap() as usize;
        if cap + 1 < e.len() { e[cap + 1] - 1.0 } else { e[cap.min(e.len() - 1)] }
    }
    fn add_xp(&mut self, x: f64) {
        let season = self.season().filter(|_| self.season_open());
        // in season, XP past the cap goes to season levels instead of the next level's bar
        let top = match season { Some(_) => model().level_exp[self.level_cap() as usize], None => self.xp_top() };
        let new = (self.xp + x).min(top).max(self.xp);
        let over = self.xp + x - new;
        self.xp = new;
        match season {
            Some(s) => {
                let held = (self.season_xp + over).min(s.exp.last().copied().unwrap_or(0.0));
                self.xp_lost += self.season_xp + over - held;
                self.season_xp = held;
            }
            None => self.xp_lost += over,
        }
    }
    fn object_xp(&self) -> f64 { model().tr.object_xp * model().ranks[self.idx].xpf }

    #[track_caller]
    fn gain(&mut self, loot: &[Loot], scale: f64) {
        let mult = self.mult();
        for l in loot {
            let v = (l.fixed + l.ranked * mult) * scale;
            if v != 0.0 { self.give(l.item, v); }
        }
    }

    // ---------------------------------------------------------------- region access
    pub(crate) fn era_day(&self, era: i64) -> Option<u32> {
        RANK_NAMES.get(era as usize).and_then(|n| model().era_start.get(*n)).copied()
    }

    /// Some(false) = closed; None = depends on something the planner does not track (story keys).
    fn cond(&self, c: &Cond) -> Option<bool> {
        let m = model();
        match c {
            Cond::True => Some(true),
            Cond::False => Some(false),
            Cond::Unknown => None,
            Cond::Level(op, v) => { let l = self.level() as f64; Some(match op.as_str() { ">" => l > *v, "<=" => l <= *v, "<" => l < *v, "==" | "=" => l == *v, _ => l >= *v }) }
            Cond::Day(d) => Some(self.day >= *d),
            Cond::Region(mp, r) => Some(m.region_index.get(&(*mp, *r)).is_some_and(|i| self.cleared[*i])),
            Cond::Map(mp) => Some(m.regions.iter().enumerate().any(|(i, r)| r.map == *mp && self.cleared[i])),
            Cond::And(v) => { let p: Vec<_> = v.iter().map(|c| self.cond(c)).collect(); if p.contains(&Some(false)) { Some(false) } else if p.contains(&None) { None } else { Some(true) } }
            Cond::Or(v) => { let p: Vec<_> = v.iter().map(|c| self.cond(c)).collect(); if p.contains(&Some(true)) { Some(true) } else if p.contains(&None) { None } else { Some(false) } }
        }
    }

    fn accessible(&self, i: usize) -> bool {
        let m = model();
        let d: &Region = &m.regions[i];
        if d.conds.iter().any(|c| self.cond(c) == Some(false)) { return false; }
        if self.level() < d.limit { return false; }
        if d.map == 10 && d.r == 0 { return true; }
        if d.r == 0 {
            if let Some(k) = m.maps.iter().position(|x| *x == d.map).filter(|k| *k > 0) {
                let prev = m.maps[k - 1];
                if m.ranks.iter().position(|x| x.sub == d.sub).is_some_and(|x| self.idx < x) { return false; }
                return m.regions.iter().enumerate().any(|(j, r)| r.map == prev && self.cleared[j]);
            }
        }
        d.adj.iter().any(|a| m.region_index.get(&(d.map, *a)).is_some_and(|j| self.entered[*j]))
    }

    fn fight_win(&self, sid: i64, i: usize) -> f64 {
        let d = &model().regions[i];
        let r = self.relic_info();
        let sum: f64 = r.0.values().sum();
        let bonus: f64 = self.bonus().values().sum();
        let subkey = model().ranks.iter().position(|x| x.sub == d.sub).unwrap_or(0);
        let key = ((sid, d.level as i64, subkey), self.stat_level(), self.idx, self.up_key(), self.slot_key(), sum as i64, bonus as i64, self.pulled / 10, self.affinity_level(), self.pet_lv() + self.pet_season_level() + 1000 * self.pet_rolls as u32 + self.team_key(), self.companions().len().wrapping_add((self.real.id as usize).wrapping_mul(1 << 48)).wrapping_add(16usize.wrapping_mul(self.class_lv.iter().fold(0usize, |a, x| a.wrapping_mul(1_000_003).wrapping_add(*x as usize)))), (d.rcmd as i64, self.worn_key()));
        if let Some(v) = FIGHTS.with(|c| c.borrow().get(&key).copied()) { return v; }
        let b = self.build();
        // a stage the tables cannot build (no monster stats) counts as lost
        let v = combat::fight(&b, &combat::account(&b), sid, d.level, &d.sub, d.rcmd, 6).map(|x| x.0).unwrap_or(0.0);
        FIGHTS.with(|c| c.borrow_mut().insert(key, v));
        v
    }

    // ---------------------------------------------------------------- doing a region
    /// (objects left, [(fight slot, placements the account can win)], entrance won, any fight lost)
    fn region_state(&mut self, i: usize) -> (u32, Vec<(usize, u32)>, bool, bool) {
        let d = &model().regions[i];
        let left = d.objs.saturating_sub(self.done_obj[i]);
        let (mut wins, mut lost) = (vec![], false);
        let ent_ok = d.ent == 0 || self.entered[i] || self.beats(d.ent, i) >= 0.5;
        if !ent_ok { return (left, wins, false, true); }
        // hardest first: what it beats, it beats with everything easier
        let mut sure = false;
        for &k in toughest_first(i) {
            let f = &d.fights[k];
            let n = f.n.saturating_sub(self.done_fight.get(&(i, f.sid)).copied().unwrap_or(0));
            if n == 0 { continue; }
            if sure { self.beaten.insert((i, f.sid)); }
            if self.beats(f.sid, i) >= 0.5 { wins.push((k, n)); sure = true; } else { lost = true; }
        }
        wins.sort();
        (left, wins, ent_ok, lost)
    }

    /// Win rate, fought once per push: a fight won stays won, a lost one is tried again on a new day, level or rank.
    fn beats(&mut self, sid: i64, i: usize) -> f64 {
        if self.beaten.contains(&(i, sid)) { return 1.0; }
        let push = (self.day, self.level(), self.idx);
        if let Some((at, win)) = self.lost_at.get(&(i, sid)) { if *at == push { return *win; } }
        let win = self.fight_win(sid, i);
        if win >= 0.5 { self.beaten.insert((i, sid)); self.lost_at.remove(&(i, sid)); } else { self.lost_at.insert((i, sid), (push, win)); }
        win
    }

    fn mark_cleared(&mut self, i: usize) {
        if !self.cleared[i] {
            self.cleared[i] = true;
        }
    }

    /// The next region with something to do. `--gate entrance`: the entrance fight decides.
    fn pick_region(&mut self) -> Option<(usize, u32, Vec<(usize, u32)>)> {
        let m = model();
        let mut blocked = None;
        for i in 0..m.regions.len() {
            if self.cleared[i] || !self.accessible(i) { continue; }
            let (left, wins, ent_ok, _) = self.region_state(i);
            if !ent_ok {
                if blocked.is_none() {
                    blocked = Some(Block { day: self.day, hour: self.hour, region: i, level: self.level(), power: self.power(), win: self.beats(m.regions[i].ent, i) });
                }
                continue;
            }
            if left > 0 || !wins.is_empty() {
                self.last_blocked = blocked;
                return Some((i, left, wins));
            }
            if self.entered[i] { self.mark_cleared(i); }
        }
        self.last_blocked = blocked;
        None
    }

    fn work(&mut self, mut budget: u32) -> u32 {
        let m = model();
        let mut used = 0;
        while budget > 0 {
            let Some((i, left, wins)) = self.pick_region() else { break };
            let d = &m.regions[i];
            self.entered[i] = true;
            self.people_rev = stamp();
            let (day, level) = (self.day, self.level());
            self.arrived.entry(d.map).or_insert((day, level));
            let n = budget.min(left);
            if n > 0 {
                self.done_obj[i] += n;
                let xp = self.object_xp() * n as f64;
                self.add_xp(xp);
                self.xp_objects += xp;
                self.gain(&d.loot, n as f64 / d.objs.max(1) as f64);
                budget -= n;
                used += n;
                if self.done_obj[i] >= d.objs && (d.goddess > 0 || d.lost > 0) && !self.statue_done[i] {
                    self.statue_done[i] = true;
                    self.goddess += d.goddess;
                    self.lost_statues += d.lost;
                    if let Some(c) = CART_STATUE.iter().position(|k| *k == d.cart.0) { self.cart_bonus[c] += d.cart.1 * d.lost as f64; }
                }
            }
            for (k, cnt) in wins {
                if budget == 0 { break; }
                let n = cnt.min(budget);
                let f = &d.fights[k];
                *self.done_fight.entry((i, f.sid)).or_insert(0) += n;
                let xp = self.object_xp() * n as f64;
                self.add_xp(xp);
                self.xp_fights += xp;
                self.gain(&f.loot, n as f64);
                budget -= n;
                used += n;
            }
            let (left, wins, _, _) = self.region_state(i);
            if left == 0 && wins.is_empty() { self.mark_cleared(i); }
        }
        used
    }

    // ---------------------------------------------------------------- Bed
    pub fn bed_rate(&self) -> f64 {
        let m = model();
        let max = m.bed.keys().max().copied().unwrap_or(1);
        let base = m.bed.get(&(self.goddess + 1)).or_else(|| m.bed.get(&max)).copied().unwrap_or(1.0);
        let pass = if self.monthly_pass { 1.05 } else { 1.0 };
        50.0 * base * (1.0 + 0.01 * self.lost_statues as f64) * pass * (1.0 + self.pact("AddFinallyAwardExpPercent") + self.income_bonus("AddFinallyAwardExpPercent")) // T formula
    }
    fn bed_tick(&mut self) {
        if !self.bed_on {
            if self.level() >= consts().bed_level { self.bed_on = true; }
            return;
        }
        let rate = self.bed_rate();
        self.bed_store = (self.bed_store + rate).min(consts().store_hours * rate);
    }
    fn bed_collect(&mut self) {
        if self.bed_store <= 0.0 { return; }
        let s = self.bed_store;
        self.xp_bed += s;
        self.add_xp(s);
        self.bed_store = 0.0;
    }
    fn bed_decision(&mut self, stuck: bool) {
        if self.bed_store <= 0.0 { return; }
        if self.season_open() { return self.bed_collect(); } // nothing is wasted: past the cap it is season XP
        let room = self.xp_top() - self.xp;
        if room > 0.0 && (self.bed_store <= room || stuck) { self.bed_collect(); }
    }

    // ---------------------------------------------------------------- promotion
    /// (items still missing, level needed, first server day)
    pub fn promo_cost(&self) -> Option<(&'static [(i64, f64)], u32, u32)> {
        let m = model();
        let next = m.ranks.get(self.idx + 1)?;
        Some((&next.promo, m.ranks[self.idx].level_limit, self.era_day(next.era).unwrap_or(u32::MAX)))
    }
    /// Whether the account has reached a place the item comes from (an item without a listed place counts as open).
    pub fn can_gather(&self, item: i64) -> bool {
        let m = model();
        // Report only: the walk still farms it, because the fight model that decides what is reached is uncalibrated
        m.promo_areas.get(&item).is_none_or(|a| a.iter().any(|k| m.region_index.get(k).is_some_and(|i| self.entered[*i])))
    }

    fn try_promote(&mut self) -> bool {
        let Some((cost, need_level, first_day)) = self.promo_cost() else { return false };
        if self.level() < need_level || self.day < first_day || !cost.iter().all(|(i, v)| self.have(*i) >= *v) { return false; }
        for (i, v) in cost { self.count_spent(*i, *v); self.give(*i, -v); }
        self.idx += 1;
        let t = format!("promoted to {}", self.rank_name());
        self.note(t);
        self.bed_collect();
        true
    }

    /// Held back for the next rank: the part of its cost that the income so far would not bring in again before the
    /// day its era opens.
    pub fn hold(&self, item: i64) -> f64 {
        let Some((cost, _, day)) = self.promo_cost() else { return 0.0 };
        let need: f64 = cost.iter().filter(|x| x.0 == item).map(|x| x.1).sum();
        if need <= 0.0 { return 0.0; }
        if day == u32::MAX || self.choice.keep == 2 { return 0.0; }
        if self.choice.keep == 1 { return need; }
        // the promotion can be paid only once the era is open and the level is reached; experience so far a day
        let level = self.promo_cost().map_or(0, |p| p.1) as usize;
        let xp = model().level_exp.get(level).copied().unwrap_or(0.0);
        let to_level = ((xp - self.xp).max(0.0) / (self.xp / self.day.max(1) as f64).max(1.0)).floor();
        let left = (day.saturating_sub(self.day) as f64).max(to_level);
        let rate = self.flow.get(&item).map_or(0.0, |f| f.0) / self.day.max(1) as f64;
        (need - rate * left).max(0.0)
    }

    // ---------------------------------------------------------------- upgrades
    pub fn gear_cost(&self) -> Option<Vec<(i64, f64)>> {
        if self.up + 1 > self.equip_cap() {
            if self.gear_season >= self.season_cap(|s| &s.equip_cap) { return None; }
            return self.season()?.equip_cost.get(self.gear_season as usize).map(|c| c.to_vec());
        }
        model().upg.get(&(self.up + 1)).map(|c| c.to_vec())
    }
    pub fn slot_cost(&self) -> Option<Vec<(i64, f64)>> {
        if self.slot + 1 > self.level() { return self.season_slot_cost(); } // T: skill cap = player level (LM003)
        model().slot.get(&self.slot).map(|v| vec![(BE, *v)])
    }

    /// The next season skill level: only once every slot is at the rank's cap (T: game text), up to the cap that the
    /// player's season level allows.
    fn season_slot_cost(&self) -> Option<Vec<(i64, f64)>> {
        let s = self.season()?;
        if !self.season_skills || !self.season_open() || self.slot < self.level_cap() { return None; }
        if self.skill_season >= s.skill_cap.get(self.season_level() as usize).copied().unwrap_or(0) { return None; }
        s.skill_cost.get(self.skill_season as usize).map(|v| vec![(BE, *v)])
    }

    /// Gear and skill slot levels use different materials, so every affordable step is taken. Gear waits only for a
    /// relic level that adds more Power per Rolla (the one resource the two share). Nothing is kept from season
    /// levels for next season: spending it now tested stronger and scored higher in both seasons (facts SC005).
    pub(crate) fn spend_upgrades(&mut self) {
        loop {
            let mut bought = false;
            if let Some(cost) = self.slot_cost() {
                if cost.iter().all(|(i, v)| self.have(*i) - self.hold(*i) >= *v) {
                    for (i, v) in cost { if self.slot < self.level() { self.count_spent(i, v); } self.give(i, -v); }
                    self.add_slot();
                    bought = true;
                }
            }
            if let Some(cost) = self.gear_cost() {
                if cost.iter().all(|(i, v)| self.have(*i) - self.hold(*i) >= *v) {
                    let rolla: f64 = cost.iter().filter(|x| x.0 == ROLLA).map(|x| x.1).sum();
                    let relic_first = self.relic_target().is_some_and(|(ratio, need, missing)| missing <= 0.0 && self.have(ROLLA) - self.hold(ROLLA) - rolla < need && ratio > self.gear_gain());
                    if !relic_first {
                        for (i, v) in cost { if self.up < self.equip_cap() { self.count_spent(i, v); } self.give(i, -v); }
                        self.add_gear();
                        bought = true;
                    }
                }
            }
            if !bought { break; }
        }
    }

    fn count_spent(&mut self, item: i64, v: f64) {
        if let Some(k) = [ROLLA, ORE, 41301, BE].iter().position(|x| *x == item) { self.spent[k] += v; }
    }

    fn add_slot(&mut self) {
        self.slot_part += 1;
        if (self.slot_part as f64) < skill_slots() { return; }
        self.slot_part = 0;
        if self.slot < self.level() { self.slot += 1 } else { self.skill_season += 1 }
    }

    /// A copy without the logs, for what-if Power.
    pub(crate) fn clone_light(&self) -> State {
        State { ledger: Default::default(), history: vec![], dawn_log: vec![], why: vec![], noted: HashMap::new(), dawn_in: self.dawn_in.clone(), arrived: BTreeMap::new(), log: vec![], inv: self.inv.clone(), flow: self.flow.clone(), entered: self.entered.clone(), cleared: vec![], done_obj: vec![], done_fight: HashMap::new(), statue_done: vec![], island_bought: self.island_bought.clone(), partner_paid: self.partner_paid.clone(), prices: Default::default(), goal: Default::default(), line: Default::default(), beaten: HashSet::new(), lost_at: HashMap::new(), awards_taken: self.awards_taken.clone(), last_blocked: None, relic_pulls: self.relic_pulls.clone(), chosen: self.chosen.clone(), relics: self.relics.clone(), astral: self.astral.clone(), past_seasons: vec![], cooked: self.cooked.clone(), gear_drops: self.gear_drops.clone(), mythics: self.mythics.clone(), counter_claimed: self.counter_claimed.clone(), real: self.real.clone(), pet_trees: self.pet_trees.clone(), ..*self }
    }

    // ---------------------------------------------------------------- stamina
    /// What every upgrade step up to today's caps still costs.
    fn next_costs(&self) -> HashMap<i64, f64> {
        let m = model();
        let mut need: HashMap<i64, f64> = HashMap::new();
        for up in self.up + 1..=self.equip_cap() {
            if let Some(c) = m.upg.get(&up) { for (i, v) in c { *need.entry(*i).or_insert(0.0) += v * self.pieces(); } }
        }
        for lv in self.slot..self.level() {
            if let Some(v) = m.slot.get(&lv) { *need.entry(BE).or_insert(0.0) += v * skill_slots(); }
        }
        if self.season_skills && self.season_open() && self.slot >= self.level_cap() {
            if let Some(x) = self.season() {
                let cap = x.skill_cap.get(self.season_level() as usize).copied().unwrap_or(0);
                for k in self.skill_season..cap { if let Some(v) = x.skill_cost.get(k as usize) { *need.entry(BE).or_insert(0.0) += v * skill_slots(); } }
            }
        }
        if let Some(x) = self.season() {
            for k in self.gear_season..self.season_cap(|s| &s.equip_cap) {
                if let Some(c) = x.equip_cost.get(k as usize) { for (i, v) in c { *need.entry(*i).or_insert(0.0) += v * self.pieces(); } }
            }
        }
        if let Some((cost, _, _)) = self.promo_cost() { for (i, v) in cost { *need.entry(*i).or_insert(0.0) += v; } }
        for (i, v) in need.iter_mut() { *v = (*v - self.paid(*i)).max(0.0); }
        need
    }

    fn spend_stamina(&mut self, all: bool) {
        let mult = self.mult();
        // stamina is kept only as long as it would not overflow before the next session
        let (from, to) = active_hours(self.day.max(1));
        let keep = (stamina_cap() - self.regen() * (24 - (to - from)) as f64).max(0.0);
        let (bank, why) = if all { (0.0, String::new()) } else { self.stamina_bank() };
        if bank > 0.0 && self.noted.get("stamina").is_none_or(|d| self.day > *d) {
            self.noted.insert("stamina".into(), self.day);
            self.why.push((self.day, why.clone()));
            self.note(why);
        }
        // promotion items no monster drops are picked from map nodes: no stamina, no daily cap in the tables
        // (A: reached, as for monster drops)
        if let Some((cost, _, _)) = self.promo_cost() {
            for (i, v) in cost {
                let picked = ![ROLLA, DAWN, ORE, BE].contains(i) && !model().tr.promo_drop.contains_key(i);
                if picked && self.have(*i) < *v { let n = *v - self.have(*i); self.give(*i, n); }
            }
        }
        while self.stamina >= stamina_cost() && self.stamina - stamina_cost() >= bank {
            // the next rank's own materials: farmed once the days left are only what farming them takes
            let rank_items: Vec<i64> = self.promo_cost().map(|(c, _, day)| c.iter().filter(|(i, v)| *i != ROLLA && *i != DAWN && *i != ORE && *i != BE && self.have(*i) < *v)
                .filter(|(i, v)| { let Some(p) = model().tr.promo_drop.get(i) else { return false }; let days = (v - self.have(*i)) / p * stamina_cost() / (stamina_regen() * 24.0); day != u32::MAX && day.saturating_sub(self.day) as f64 <= days.ceil() })
                .map(|x| x.0).collect()).unwrap_or_default();
            if !rank_items.is_empty() {
                for i in rank_items { self.give(i, model().tr.promo_drop[&i]); } // T: drop chance per kill (A: on the right map)
                self.give(BE, consts().tap[&BE] * mult);
                self.taps[3] += consts().tap[&BE] * mult;
            } else {
                // farm whatever is the most days short of the upgrades open today
                let need = self.next_costs();
                // days short is counted per point of stamina
                let short = [ROLLA, ORE, BE].map(|i| (i, consts().tap[&i] / stamina_cost())).map(|(i, d)| (i, (need.get(&i).copied().unwrap_or(0.0) - self.have(i)) / (d * mult)));
                let mut pick = short[0];
                for s in short { if s.1 > pick.1 { pick = s; } }
                let mut item = pick.0;
                if self.choice.farm > 0 {
                    item = [ROLLA, ORE, BE][self.choice.farm as usize - 1];
                } else if pick.1 <= 0.0 {
                    if self.stamina <= keep && !all { break; }
                    item = ROLLA;
                }
                let y = consts().tap[&item];
                self.give(item, y * mult);
                if let Some(k) = [ROLLA, ORE, BE].iter().position(|x| *x == item) { self.taps[k + 1] += y * mult; }
            }
            self.stamina -= stamina_cost();
            self.taps[0] += 1.0;
        }
    }

    // ---------------------------------------------------------------- dailies, commissions, shops
    pub(crate) fn has_entered(&self, map: i64) -> bool { model().regions.iter().enumerate().any(|(i, r)| self.entered[i] && r.map == map) }

    /// Open every chest held. A choice goes to the line with the most Power x days; one the planner cannot value
    /// (all worth nothing) stays shut until something in it does. Gifts go straight to the partners.
    pub(crate) fn open_chests(&mut self) {
        let m = model();
        // twice: a chest can hold chests
        for _ in 0..2 {
            for (&id, c) in &m.chests {
                let n = self.have(id).floor();
                if n < 1.0 { continue; }
                let mut got: Vec<(i64, f64)> = c.give.clone();
                if !c.choose.is_empty() && c.picks > 0 {
                    let mut scored: Vec<(f64, usize)> = c.choose.iter().enumerate().map(|(k, line)| (line.iter().map(|&(i, v)|
                        m.gifts.get(&i).map_or_else(|| self.worth(i).power * v, |_| self.worth(i).power * v)).sum::<f64>(), k)).collect();
                    scored.sort_by(|a, b| b.0.total_cmp(&a.0));
                    if scored[0].0 <= 1e-6 { continue; }
                    // which relic is picked goes by fights, not Power (user's ruling, facts GH009)
                    let fights: Vec<Option<f64>> = scored.iter().map(|x| self.relic_fight(&c.choose[x.1])).collect();
                    // a relic without fight values: by the stat it raises
                    let value: Option<Vec<f64>> = if fights.iter().all(|x| x.is_some()) && fights.iter().any(|x| x.unwrap() > 0.0) {
                        Some(fights.iter().map(|x| x.unwrap()).collect())
                    } else {
                        scored.iter().map(|x| relic_use(&c.choose[x.1])).collect()
                    };
                    if let Some(value) = value {
                        let mut by: Vec<(f64, (f64, usize))> = value.into_iter().zip(scored.iter().copied()).collect();
                        by.sort_by(|a, b| b.0.total_cmp(&a.0));
                        // under the recommended Power, a choice that closes the gap comes first
                        if let Some(gap) = self.power_short() {
                            by.sort_by_key(|x| x.1.0 * c.choose[x.1.1].first().map_or(1.0, |l| l.1) < gap);
                        }
                        scored = by.into_iter().map(|x| x.1).collect();
                    }
                    for &(_, k) in scored.iter().take(c.picks as usize) {
                        got.extend(c.choose[k].iter().copied());
                        for (i, _) in &c.choose[k] { if let Some(r) = badges::tables().relic(*i) { self.note(format!("Chose the relic {} from {}", badges::tables().relics[r].name, m.items.get(&id).cloned().unwrap_or_default())); } }
                    }
                }
                self.give(id, -n);
                for (i, v) in got {
                    if m.gifts.contains_key(&i) { self.gift(i, v * n); } else { self.give(i, v * n); }
                }
            }
        }
    }

    /// Mythic pieces from dungeon `i`; those beyond one a slot are melted.
    fn add_mythics(&mut self, i: usize, n: f64) {
        let d = &model().gear_dungeons[i];
        let spare = |x: f64| (x - d.pieces.len() as f64).max(0.0);
        let melted = spare(self.mythics[i] + n) - spare(self.mythics[i]);
        self.mythics[i] += n;
        if melted > 0.0 { for &(item, k) in &d.melt { self.give(item, k * melted); } }
    }

    /// Share added to the income `prop` by the relics held (copies are stars; 60 shards a copy, Mythic).
    pub(crate) fn income_bonus(&self, prop: &str) -> f64 {
        model().income_relics.iter().filter(|x| x.1.0 == prop).map(|(id, x)| {
            let n = self.have(*id).floor();
            if n < 1.0 { 0.0 } else { x.1[income_star(n)] }
        }).sum()
    }

    /// What one more copy of an income relic brings in over the days ahead: (items, Power from gear pieces that
    /// still find an empty slot). None: not an income relic; empty for an income the walk does not model.
    pub(crate) fn income_yield(&self, item: i64) -> Option<(Vec<(i64, f64)>, f64)> {
        let m = model();
        let (prop, stars) = m.income_relics.get(&item)?;
        let n = self.have(item).floor();
        let delta = stars[income_star(n + 1.0)] - if n < 1.0 { 0.0 } else { stars[income_star(n)] };
        let days = self.horizon().1;
        let mut got: Vec<(i64, f64)> = vec![];
        let mut power = 0.0;
        match prop.as_str() {
            "HangUpTiliAddPercent" => got.push((STAMINA, stamina_regen() * 24.0 * delta * days)),
            "HangUpFateFruitAddPercent" => got.push((TOOL_FRUIT, m.travel.fruit_hour * 24.0 * delta * days)),
            "TravelTreasureBaseRewardAddPercent" | "TravelTreasureExtraRewardAddProbability" if self.travel_open() => {
                let now = self.travel_items(0.0, 0.0);
                let with = if prop.contains("Base") { self.travel_items(delta, 0.0) } else { self.travel_items(0.0, delta) };
                for (a, b) in now.iter().zip(&with) { got.push((a.0, (b.1 - a.1) * days)); }
            }
            // more Bed XP, as the Power the levels it buys would add
            "AddFinallyAwardExpPercent" if self.bed_on => {
                let now = 1.0 + self.pact(prop) + self.income_bonus(prop);
                let mut t = self.clone_light();
                t.add_xp(self.bed_rate() / now * delta * 24.0 * days);
                power = (t.power() - self.power()).max(0.0);
            }
            "DailyDungeonFinalyAwardProp" => {
                let i = self.best_dungeon();
                if let Some(i) = i {
                    let d = &m.gear_dungeons[i];
                    let more = d.per_day * delta * days;
                    let open = (d.pieces.len() as f64 - self.mythics[i]).max(0.0);
                    if open > 0.0 {
                        let mut t = self.clone_light();
                        t.mythics[i] += more.min(open);
                        t.gear_rev = stamp();
                        power = (t.power() - self.power()).max(0.0);
                    }
                    for &(item, k) in &d.melt { got.push((item, k * (more - open).max(0.0))); }
                }
            }
            "HangUpEquipAddPercent" => {
                let mut t = self.clone_light();
                for (slot, d, chance) in m.bed_gear("Shushi", &m.ranks[self.idx].sub).into_iter().flatten() {
                    let e = t.gear_drops.entry((*slot, d.e.mc, d.quality.clone())).or_insert((0.0, d.clone()));
                    e.0 += 24.0 * m.gear_per_hour * chance * delta * days;
                }
                t.gear_rev = stamp();
                power = (t.power() - self.power()).max(0.0);
            }
            // more gems for the sockets, at the pace they have come in so far
            "GemAwardProp" => {
                let mut t = self.clone_light();
                for x in m.gems.lines.iter().flat_map(|l| &l.tiers) {
                    let got_so_far = self.flow.get(&x.0).map_or(0.0, |f| f.0);
                    if got_so_far > 0.0 { t.give(x.0, got_so_far / self.day.max(1) as f64 * delta * days); }
                }
                power = (t.power() - self.power()).max(0.0);
            }
            _ => {
                if let Some(c) = CART_RELIC.iter().position(|k| k == prop).filter(|c| self.level() >= consts().carts[*c].1) {
                    got.push((consts().carts[c].0, self.cart_hourly(c, self.cart_lv[c]) * 24.0 * delta * days));
                }
            }
        }
        Some((got, power))
    }

    fn cart_hourly(&self, c: usize, l: u32) -> f64 {
        let m = model();
        if l <= 1 { return m.carts[c].first().map(|r| r.4 / 1.1).unwrap_or(0.0); }
        m.carts[c].iter().rev().find(|r| r.0 <= l).map(|r| r.4).unwrap_or(0.0)
    }

    /// Fight value of what is held after these pulls: per element the four best, by the class's boss fights.
    pub fn fight_worth(&self, pulls: &badges::Pulls) -> f64 {
        let t = badges::tables();
        let island = self.relic_island();
        let mut by: [Vec<f64>; 5] = Default::default();
        for (i, star) in badges::plan_all(pulls, &self.chosen) {
            let Some(v) = self.class.values(island, t.relics[i].id) else { continue };
            let x: f64 = (0..7).map(|k| star[k] * v[k]).sum();
            if x > 0.0 { by[t.relics[i].e].push(x); }
        }
        by.iter_mut().map(|l| { l.sort_by(|a, b| b.total_cmp(a)); l.iter().take(4).sum::<f64>() }).sum()
    }

    /// The island the fight values are read for: the furthest one entered.
    fn relic_island(&self) -> usize {
        let mut maps: Vec<i64> = badges::tables().pools.iter().map(|p| p.map).collect();
        maps.sort();
        maps.dedup();
        maps.iter().rposition(|x| self.has_entered(*x)).unwrap_or(0)
    }

    /// The recommended Power the account should not be under: the lowest of the areas open to it and not yet
    /// cleared. None when it meets that.
    fn power_short(&self) -> Option<f64> {
        let m = model();
        if self.cleared.is_empty() { return None; } // a trial copy has no map
        let need = (0..m.regions.len()).filter(|&i| !self.cleared[i] && m.regions[i].rcmd > 0.0 && self.accessible(i)).map(|i| m.regions[i].rcmd).fold(f64::MAX, f64::min);
        let have = self.power();
        (need < f64::MAX && have < need).then(|| need - have)
    }

    /// What a chest line that is one relic adds in boss fights for this account: a new relic its value, one held in
    /// part only what the next star adds. None when the line is not a relic with fight values.
    fn relic_fight(&self, line: &[(i64, f64)]) -> Option<f64> {
        let m = model();
        let [(id, _)] = line else { return None };
        let k = badges::tables().relic(*id)?;
        let island = self.relic_island();
        // a relic from an island not reached yet is judged where it first appears (assumed: that is when it is used)
        let v = (island..8).find_map(|i| self.class.values(i, *id))?;
        let star = badges::plan_star(&self.relic_pulls, &self.chosen, k);
        let none = (1.0 - star.iter().sum::<f64>()).max(0.0);
        Some(none * v[0] + (0..6).map(|s| star[s] * (v[s + 1] - v[s]).max(0.0)).sum::<f64>())
    }

    pub(crate) fn count_buy(&mut self, item: i64, n: f64, source: usize) {
        if (100..104).contains(&item) { self.tool_buys[(item - 100) as usize][source] += n; }
    }

    /// Put `n` of an item to use the way the walk does, so its worth shows up as Power.
    #[track_caller]
    pub(crate) fn use_item(&mut self, item: i64, n: f64) {
        let m = model();
        let banked: Vec<(i64, f64)> = m.mop_up.iter().map(|x| (x.0, self.have(x.0))).collect();
        if item == STAMINA { self.stamina += n; self.spend_stamina(true); }
        else if m.gifts.contains_key(&item) { self.gift(item, n); }
        else { self.give(item, n); }
        self.level_classes();
        // only what this item brought is used: banked tools are not its worth
        for (tool, was) in banked { let new = self.have(tool) - was; if new > 0.0 { self.swing(tool, new); } }
        self.pull_stellatie();
        self.open_pets();
        self.feed_pet();
        self.feed_trees();
        self.pull_relics();
        self.upgrade_relics();
        self.spend_upgrades();
    }

    /// A gift taken: its points, and its kind (T: TbNpcGiftInfo; the items come in blocks of ten by kind).
    pub(crate) fn gift(&mut self, item: i64, n: f64) {
        let fp = model().gifts.get(&item).copied().unwrap_or(0.0) * n;
        self.affinity_fp += fp;
        if let Some(k) = self.gift_fp.get_mut(((item - 1100) / 10) as usize) { *k += fp; }
    }

    fn claim_dailies(&mut self) {
        let m = model();
        if self.claimed == self.day || self.level() < consts().daily_level { return; }
        self.claimed = self.day;
        let mult = self.mult();
        self.daily_tasks();
        self.weekly_tasks();
        self.visitor_cards();
        // the home's animals and leaf piles (A: open with the daily tasks)
        for &(i, v) in &m.home_rewards {
            if !self.grant(i, v) { self.give(i, v); }
        }
        if let Some(r) = m.daily_login.get(&self.day) { for (i, v) in r { self.give(*i, *v); } } // T: TbDailyRewardInfo
        self.level_awards();
        self.use_tools();
        self.commissions();
        self.partner_rewards();
        self.daily_nodes();
        self.gather_ingredients();
        self.cart_day();
        self.island_shops();
        self.pull_relics();
        self.upgrade_relics();
        self.sand_achievements();
        self.power_achievements();
        self.counter_achievements();
        self.open_pets();
        self.feed_pet();
        self.feed_trees();
    }

    /// The open weekly tasks, paid on each week's last day (T: rewards and gates; A: all done).
    fn weekly_tasks(&mut self) {
        if self.day % 7 != 0 { return; }
        let lv = self.level();
        for (need, at, items, from) in &model().weekly_tasks {
            if lv < *need || self.day < *from || at.is_some_and(|k| !model().region_index.get(&k).is_some_and(|i| self.entered[*i])) { continue; }
            for &(i, v) in items {
                if !self.grant(i, v) { self.give(i, v); }
            }
        }
    }

    /// A day of blessing cards: the companion's card, the players' cards received, and the cards held sent
    /// (A: every card is sent as soon as it is held; open with the daily tasks).
    fn visitor_cards(&mut self) {
        let v = &model().visitors;
        let came = crate::planner::CARDS_IN_A_DAY.min(v.received_cap);
        let held = self.have(v.card).max(0.0);
        if held > 0.0 { self.give(v.card, -held); }
        for (list, n) in [(&v.companion, 1.0), (&v.received, came), (&v.sent, held)] {
            for &(i, x) in list {
                if !self.grant(i, x * n) { self.give(i, x * n); }
            }
        }
    }

    /// Tools are a stock: what is used today works from today, what is kept pays more at the next rank.
    fn use_tools(&mut self) {
        let share = self.tool_share();
        if share <= 0.0 || !self.swing_share(share) { return; }
        self.upgrade_relics();
        self.spend_upgrades();
    }

    fn swing_share(&mut self, share: f64) -> bool {
        let mut any = false;
        for (tool, _) in &model().mop_up {
            let n = (self.have(*tool).floor() * share).ceil();
            if n >= 1.0 { self.swing(*tool, n); any = true; }
        }
        any
    }

    /// How much of the held tools is worth using today. All of them when waiting gains nothing: no larger payout
    /// comes, or this season's levels are open and the season ends first (T: rank payouts, season dates). Otherwise
    /// only as many as reach a target today (T: the next region's recommended Power), and none when none would.
    fn tool_share(&self) -> f64 {
        let m = model();
        if self.choice.tools > 0 { return if self.choice.tools == 1 { 1.0 } else { 0.0 }; }
        if !m.mop_up.iter().any(|t| self.have(t.0) >= 1.0) { return 0.0; }
        let Some(next) = m.ranks.get(self.idx + 1) else { return 1.0 };
        let Some(open) = self.era_day(next.era) else { return 1.0 };
        if next.mult <= self.mult() { return 1.0; }
        let need_xp = m.level_exp.get(m.ranks[self.idx].level_limit as usize).copied().unwrap_or(0.0);
        let to_level = ((need_xp - self.xp).max(0.0) / (self.xp / self.day.max(1) as f64).max(1.0)).ceil() as u32;
        let up = open.max(self.day + to_level);
        if self.season_open() && self.season().is_some_and(|s| s.end <= up) { return 1.0; }
        let Some(gap) = self.power_short() else { return 0.0 };
        let goal = self.power() + gap;
        let reaches = |share: f64| {
            let mut t = self.clone_light();
            if !t.swing_share(share) { return false; }
            t.upgrade_relics();
            t.spend_upgrades();
            t.power() >= goal
        };
        if !reaches(1.0) { return 0.0; }
        let (mut low, mut high) = (0.0, 1.0);
        for _ in 0..4 {
            let mid = (low + high) / 2.0;
            if reaches(mid) { high = mid; } else { low = mid; }
        }
        high
    }

    /// `n` of one tool used in its Material Realm.
    pub(crate) fn swing(&mut self, tool: i64, n: f64) {
        let m = model();
        if n <= 0.0 { return; }
        let mult = self.mult();
        let Some((_, pays)) = m.mop_up.iter().find(|x| x.0 == tool) else { return };
        self.give(tool, -n);
        for (i, scaled, flat) in pays {
            let rate = match *i { ROLLA => "SilverCoinMopUpOutputAddRate", ORE | REFINED => "RoughRefineStoneOutputAddRate", BE => "SkillMaterialOutputAddRate", x if SANDS.contains(&x) => "SandsOfTimeMopUpOutputAddRate", _ => "" };
            self.give(*i, (scaled * mult + flat) * n * (1.0 + self.pact(rate)));
        }
    }

    /// Partner adventures open with the first adventure stage (its rank, and the Power to clear it).
    pub(crate) fn travel_open(&self) -> bool {
        let m = model();
        m.ranks.iter().position(|r| r.sub == m.travel.rank).is_some_and(|i| self.idx >= i) && self.power() >= m.travel.rating
    }

    /// A day of partner adventures: the items every trip pays on average, with `base` more base reward and `extra`
    /// more chance of the extra reward than the relics held give. The order of items does not change with these.
    pub(crate) fn travel_items(&self, base: f64, extra: f64) -> Vec<(i64, f64)> {
        let t = &model().travel;
        let base = base + self.income_bonus("TravelTreasureBaseRewardAddPercent");
        let extra = extra + self.income_bonus("TravelTreasureExtraRewardAddProbability");
        let mut treats = 0.0;
        let mut out: Vec<(i64, f64)> = vec![];
        for q in &t.qualities {
            let trips = t.trips * q.share;
            treats += trips * t.base_count * (1.0 + base) * (1.0 + q.base_add);
            for &(item, n) in &q.items {
                let v = trips * (q.chance + extra).min(1.0) * n;
                match out.iter_mut().find(|x| x.0 == item) { Some(x) => x.1 += v, None => out.push((item, v)) }
            }
        }
        out.push((t.base_item, treats));
        out
    }

    fn travel_day(&mut self) {
        if !self.travel_open() { return; }
        self.trips += model().travel.trips;
        for (i, v) in self.travel_items(0.0, 0.0) {
            if !self.grant(i, v) { self.give(i, v); }
        }
    }

    /// Stamina per hour, with the stamina relic.
    pub(crate) fn regen(&self) -> f64 { stamina_regen() * (1.0 + self.income_bonus("HangUpTiliAddPercent")) }

    /// The daily tasks that are open (T: rewards, level and region gates; A: all done).
    fn daily_tasks(&mut self) {
        let m = model();
        let lv = self.level();
        for (need, at, items) in &m.daily_tasks {
            if lv < *need || at.is_some_and(|k| !m.region_index.get(&k).is_some_and(|i| self.entered[*i])) { continue; }
            for (i, v) in items {
                // the gem relic raises task and dungeon gems (TbGameSettings GemDropAwardEffectCanUseSourceOperates)
                let v = if (5000..6000).contains(i) || (51000..51100).contains(i) { *v * (1.0 + self.income_bonus("GemAwardProp")) } else { *v };
                if !self.grant(*i, v) { self.give(*i, v); }
            }
        }
    }

    /// Expected value of the day's four orders over the islands entered (T: rewards and weights; A: all finished).
    fn commissions(&mut self) {
        let m = model();
        let maps: HashSet<i64> = m.regions.iter().enumerate().filter(|(i, _)| self.entered[*i]).map(|(_, r)| r.map).collect();
        let open: Vec<_> = m.commissions.iter().filter(|c| maps.contains(&c.map)).collect();
        let total: f64 = open.iter().map(|c| c.weight).sum();
        if total <= 0.0 { return; }
        for c in open {
            let orders = 4.0 * c.weight / total;
            self.affinity_fp += c.affinity * orders;
            for (i, v) in &c.items {
                self.give(*i, v * orders);
            }
        }
    }

    /// Capped map nodes (T: daily cap, reward rule, spawning maps): every touch taken on any map entered.
    fn daily_nodes(&mut self) {
        let m = model();
        for (cap, items, maps) in &m.daily_nodes {
            if !m.regions.iter().enumerate().any(|(i, r)| self.entered[i] && maps.contains(&r.map)) { continue; }
            // the gem relic also raises gems picked up on the map
            for (i, v) in items { let more = if (51000..51100).contains(i) { 1.0 + self.income_bonus("GemAwardProp") } else { 1.0 }; self.give(*i, v * cap * more); }
        }
    }

    /// A day of Cart output, then upgrades that pay for themselves quickly. Wood and Stone beyond that stay stocked.
    fn cart_day(&mut self) {
        let m = model();
        let lv = self.level();
        let carts = &consts().carts;
        let ids: Vec<i64> = carts.iter().map(|c| c.0).collect();
        let pass = if self.monthly_pass { 1.05 } else { 1.0 };
        let mut bonus = self.cart_bonus;
        for (c, prop) in CART_RELIC.iter().enumerate() { bonus[c] += self.income_bonus(prop); }
        for (c, cart) in carts.iter().enumerate() {
            if lv >= cart.1 { let v = self.cart_hourly(c, self.cart_lv[c]) * 24.0 * pass * (1.0 + bonus[c]); self.give(ids[c], v); }
        }
        let keep = self.hold(ROLLA);
        loop {
            // an upgrade is taken when its extra output adds more Power than its cost. Cart levels never reset, so the
            // output counts over the same lookahead as every other permanent purchase
            let left = self.horizon().0;
            let mut base = self.clone();
            base.use_item(ROLLA, 0.0);
            let before = base.power();
            let mut best: Option<(f64, usize, f64, f64, f64)> = None;
            for (c, cart) in carts.iter().enumerate() {
                if lv < cart.1 { continue; }
                let next = self.cart_lv[c].max(1) + 1;
                let Some(r) = m.carts[c].iter().find(|r| r.0 == next) else { continue };
                if self.have(ids[0]) < r.1 || self.have(ids[1]) < r.2 || self.have(ROLLA) < keep + r.3 { continue; }
                let gain = (self.cart_hourly(c, next) - self.cart_hourly(c, next - 1)) * 24.0 * left * (1.0 + bonus[c]);
                let mut with = self.clone();
                with.give(ids[0], -r.1);
                with.give(ids[1], -r.2);
                with.give(ROLLA, -r.3);
                with.use_item(ids[c], gain);
                let score = (with.power() - before) / r.3.max(1.0);
                if score > 0.0 && best.is_none_or(|b| score > b.0) { best = Some((score, c, r.1, r.2, r.3)); }
            }
            let Some((_, c, wood, stone, rolla)) = best else { break };
            self.give(ids[0], -wood);
            self.give(ids[1], -stone);
            self.give(ROLLA, -rolla);
            self.cart_lv[c] = self.cart_lv[c].max(1) + 1;
        }
    }

    /// Island kingdom shops: lifetime stock, later shop levels open by coins already spent there. The line adding the
    /// most Power per coin is bought first; when none adds any and a locked line would, the cheapest open line is
    /// bought to raise the shop level.
    fn island_shops(&mut self) {
        let m = model();
        loop {
            let scale = self.goal_scale();
            let mut spent: HashMap<i64, f64> = HashMap::new();
            for (k, n) in self.island_bought.iter() { let o = &m.island[*k]; *spent.entry(o.map).or_insert(0.0) += o.price * *n as f64; }
            let (mut best, mut open, mut wanted) = (None::<(f64, usize)>, vec![], HashSet::new());
            for (k, o) in m.island.iter().enumerate() {
                if self.island_bought.get(&k).copied().unwrap_or(0) >= o.stock || o.price <= 0.0 { continue; }
                let locked = spent.get(&o.map).copied().unwrap_or(0.0) < o.unlock_spent;
                if !self.has_entered(o.map) { continue; }
                let score = self.worth(o.item).power * o.count / o.price;
                if locked { if score > 1e-9 { wanted.insert(o.map); } continue; }
                if self.have(o.coin) < o.price { continue; }
                open.push((k, o));
                if score > 1e-9 && best.is_none_or(|b| score > b.0) { best = Some((score, k)); }
            }
            // a dish whose ingredients this island coin buys competes on the same Power per coin
            if let Some((_, dish, coin, total, buys)) = self.island_dish(&spent).filter(|d| best.is_none_or(|b| d.0 * scale > b.0)) {
                self.explain(format!("island dish {dish}"), format!("ingredients for {} ({total:.0} {}): a dish's stats are permanent", item_name(m.dishes[dish].id), item_name(coin)));
                self.give(coin, -total);
                for (k, n) in buys {
                    *self.island_bought.entry(k).or_insert(0) += n;
                    self.give(m.island[k].item, m.island[k].count * n as f64);
                }
                self.eat(dish);
                continue;
            }
            let pick = best.map(|b| b.1).or_else(|| open.iter().filter(|x| wanted.contains(&x.1.map))
                .min_by(|a, b| a.1.price.total_cmp(&b.1.price)).map(|x| x.0));
            let Some(k) = pick else { break };
            let o = &m.island[k];
            let worth = self.worth(o.item);
            let text = if best.is_some_and(|b| b.1 == k) {
                format!("island shop: {} for {:.0} {}: +{:.0} Power at the goal, the most per coin on sale", item_name(o.item), o.price, item_name(o.coin), worth.power * o.count)
            } else {
                format!("island shop: {} for {:.0} {}: cheapest line, to open the shop level with something better", item_name(o.item), o.price, item_name(o.coin))
            };
            self.explain(format!("island {}", o.item), text);
            self.give(o.coin, -o.price);
            *self.island_bought.entry(k).or_insert(0) += 1;
            self.count_buy(o.item, o.count, 2);
            self.use_item(o.item, o.count);        }
    }

    /// The dish worth buying ingredients for with one island coin: what is short must be fetchable for free or sold
    /// by open island-shop lines of that coin with stock left. Returns (Power per coin, dish, coin, coins, lines).
    #[allow(clippy::type_complexity)]
    fn island_dish(&self, spent: &HashMap<i64, f64>) -> Option<(f64, usize, i64, f64, Vec<(usize, u32)>)> {
        let m = model();
        let base = self.power();
        let open = |k: usize, o: &crate::planner::model::Offer| self.has_entered(o.map)
            && spent.get(&o.map).copied().unwrap_or(0.0) >= o.unlock_spent && o.price > 0.0
            && self.island_bought.get(&k).copied().unwrap_or(0) < o.stock;
        let coins: std::collections::BTreeSet<i64> = m.island.iter().map(|o| o.coin).filter(|c| self.have(*c) > 0.0).collect();
        let mut best: Option<(f64, usize, i64, f64, Vec<(usize, u32)>)> = None;
        for (d_k, d) in m.dishes.iter().enumerate() {
            if !self.knows(d) { continue; }
            let rolla: f64 = d.mats.iter().filter_map(|(i, n)| m.seasonings.get(i).map(|p| p * n)).sum();
            if rolla > 0.0 && self.have(ROLLA) - rolla < self.hold(ROLLA) { continue; }
            let short: Vec<(i64, f64)> = d.mats.iter().filter(|(i, n)| !m.seasonings.contains_key(i) && self.have(*i) < *n && !self.fetchable(*i))
                .map(|(i, n)| (*i, n - self.have(*i))).collect();
            if short.is_empty() { continue; }
            let mut gain = None;
            'coin: for &coin in &coins {
                let (mut total, mut buys) = (0.0, vec![]);
                for &(item, need) in &short {
                    let Some((k, o)) = m.island.iter().enumerate().filter(|(k, o)| o.coin == coin && o.item == item && open(*k, o))
                        .min_by(|a, b| (a.1.price / a.1.count).total_cmp(&(b.1.price / b.1.count))) else { continue 'coin };
                    let n = (need / o.count).ceil() as u32;
                    if n > o.stock - self.island_bought.get(&k).copied().unwrap_or(0) { continue 'coin; }
                    total += o.price * n as f64;
                    buys.push((k, n));
                }
                if total > self.have(coin) { continue; }
                let g = *gain.get_or_insert_with(|| { let mut t = self.clone_light(); t.cooked[d_k] += 1; t.power() - base });
                let score = g / total;
                if score > 1e-9 && best.as_ref().is_none_or(|b| score > b.0) { best = Some((score, d_k, coin, total, buys)); }
            }
        }
        best
    }

    /// Cook `dish` from what is held (fetching what a free source covers) and eat it.
    fn eat(&mut self, k: usize) {
        let m = model();
        for (i, n) in &m.dishes[k].mats {
            if let Some(p) = m.seasonings.get(i) { self.give(ROLLA, -p * n); continue; }
            let short = n - self.have(*i);
            if short > 0.0 { self.give(*i, short); }
            self.give(*i, -n);
        }
        self.cooked[k] += 1;
    }

    /// A weekly token shop: the line adding the most Power per token, within the week's stock.
    fn weekly_shop(&mut self, currency: i64, goods: &[(i64, f64, f64, u32)]) {
        if self.day % 7 != 0 { return; }
        let mut bought = vec![0u32; goods.len()];
        // paid guild donations taken this week, per step of the day's ladder (seven days)
        let mut given = vec![0u32; model().donations.len()];
        loop {
            let mut best: Option<(f64, usize)> = None;
            for (k, &(item, n, price, stock)) in goods.iter().enumerate() {
                if bought[k] >= stock || self.have(currency) < price { continue; }
                let score = self.worth(item).power * n / price;
                if score > 1e-9 && best.is_none_or(|b| score > b.0) { best = Some((score, k)); }
            }
            let Some((_, k)) = best else {
                if currency == GUILD_TOKEN && self.donate(goods, &bought, &mut given) { continue; }
                break;
            };
            let (item, n, price, _) = goods[k];
            let w = self.worth(item);
            self.explain(format!("shop {currency} {item}"), format!("{} for {price:.0} {}: +{:.0} Power at the goal", item_name(item), item_name(currency), w.power * n));
            self.give(currency, -price);
            bought[k] += 1;
            self.count_buy(item, n, 3);
            self.use_item(item, n);        }
    }

    /// A paid donation, when the tokens left do not cover a shop line whose Power beats what its Dawnium buys
    /// elsewhere. Each step of the ladder can be taken once a day.
    fn donate(&mut self, goods: &[(i64, f64, f64, u32)], bought: &[u32], given: &mut [u32]) -> bool {
        let Some(k) = (0..given.len()).find(|&k| given[k] < 7) else { return false };
        let (price, tokens) = model().donations[k];
        let best = goods.iter().enumerate().filter(|(j, g)| bought[*j] < g.3)
            .map(|(_, g)| self.worth(g.0).power * g.1 / g.2).fold(0.0, f64::max);
        let value = best * tokens / price;
        // not below what Dawnium brings elsewhere, and not from what is being kept for a better offer
        if value <= self.dawn_rate + 1e-12 || self.have(DAWN) - price < self.dawn_reserve(value, |s, i| s.worth(i)).0 { return false; }
        self.explain(format!("donate {k}"), format!("paid {price:.0} Dawnium for {tokens:.0} Guild Token"));
        given[k] += 1;
        self.give(DAWN, -price);
        self.give(GUILD_TOKEN, tokens);
        true
    }

    /// Chrono Sand goes into relics; spending it completes achievements that pay Refined Ore.
    fn sand_achievements(&mut self) {
        let m = model();
        let spent = self.sand_used;
        while let Some((need, rewards)) = m.sand_ach.get(self.sand_claimed) {
            if spent < *need { break; }
            self.sand_claimed += 1;
            for (i, v) in rewards { self.give(*i, *v); }
        }
    }

    /// Reaching a Power pays Dawnium once (T: MaxCombatRating achievements).
    /// Achievements on counted things (T: rewards and thresholds): prayers, class levels, materials spent, dungeon
    /// days, islands fully cleared, dungeon grades.
    fn counter_achievements(&mut self) {
        let m = model();
        if self.counter_claimed.len() != m.counter_ach.len() { self.counter_claimed.resize(m.counter_ach.len(), 0.0); }
        for (k, (counter, start, step, cycles, rewards)) in m.counter_ach.iter().enumerate() {
            let mut parts = counter.split(':');
            let kind = parts.next().unwrap_or("");
            let id = parts.next().and_then(|v| v.parse::<i64>().ok()).unwrap_or(0);
            let rating = parts.next().and_then(|v| v.parse::<f64>().ok()).unwrap_or(0.0);
            let v = match kind {
                "prayers" => self.pulled as f64,
                "class_levels" => self.class_total() as f64,
                "spent" => self.flow.get(&id).map_or(0.0, |f| f.1),
                "dungeon_days" => self.dungeon_days,
                "map" => {
                    let mut of = m.regions.iter().enumerate().filter(|(_, r)| r.map == id).peekable();
                    if of.peek().is_some() && of.all(|(i, _)| self.cleared[i]) { 10000.0 } else { 0.0 }
                }
                "grade" => if self.level() >= 10 && self.has_entered(id) && self.power() >= rating { 1.0 } else { 0.0 },
                "demon" => m.demon_layers.iter().take(self.demon_done).filter(|x| x.0 == id as usize).count().saturating_sub(1) as f64,
                "pet_rolls" => self.pet_rolls,
                "pet_xp" => self.pet_xp,
                "trips" => self.trips,
                _ => 0.0,
            };
            if v < *start { continue; }
            let due = if *step <= 0.0 { 1.0 } else { (((v - start) / step).floor() + 1.0).min(*cycles) };
            let new = due - self.counter_claimed[k];
            if new <= 0.0 { continue; }
            self.counter_claimed[k] = due;
            for (i, n) in rewards { self.give(*i, n * new); }
        }
    }

    fn power_achievements(&mut self) {
        let m = model();
        if m.power_ach.get(self.power_claimed).is_none() { return; }
        let power = self.power();
        while let Some((need, rewards)) = m.power_ach.get(self.power_claimed) {
            if power < *need { break; }
            self.power_claimed += 1;
            for (i, v) in rewards { self.give(*i, *v); }
        }
    }

    /// Take each partner reward once, as soon as the partner's affinity, the region and the player level allow it.
    /// A: every story talk and profile page is opened.
    fn partner_rewards(&mut self) {
        let m = model();
        let partners = self.partners();
        for (k, r) in m.partner_rewards.iter().enumerate() {
            if self.partner_paid.contains(&k) || self.level() < r.player { continue; }
            if !partners.iter().any(|(n, lv)| *n == r.name && *lv >= r.level) { continue; }
            if r.map != 0 && !m.region_index.get(&(r.map, r.region)).is_some_and(|i| self.cleared[*i]) { continue; }
            self.partner_paid.insert(k);
            if m.gifts.contains_key(&r.item) { self.gift(r.item, r.count); } else { self.give(r.item, r.count); }
        }
    }

    /// Claim every level award reached, the player's and each partner's.
    fn level_awards(&mut self) {
        let partners = self.partners();
        for (k, a) in model().level_awards.iter().enumerate() {
            let at = match &a.partner {
                None => self.level(),
                Some(n) => match partners.iter().find(|p| p.0 == *n) { Some(p) => p.1, None => continue },
            };
            if at < a.level { continue; }
            let due = if a.step == 0 { 1 } else { ((at - a.level) / a.step + 1).min(a.times.max(1)) };
            let done = self.awards_taken.get(&k).copied().unwrap_or(0);
            if due <= done { continue; }
            self.awards_taken.insert(k, due);
            for (i, v) in &a.items {
                let v = v * (due - done) as f64;
                if !self.grant(*i, v) { self.give(*i, v); }
            }
        }
    }

    /// Every Bond Trinket opens the chest once, from the level that opens it: the pool never changes, so there is
    /// nothing to wait for.
    fn open_pets(&mut self) {
        let r = &model().pet_roll;
        let n = self.have(r.item).floor();
        if self.level() < r.level || n < 1.0 { return; }
        self.give(r.item, -n);
        self.pet_rolls += n;
    }

    /// Fantomon expected to be owned by quality [Epic, Legendary, Mythic] after the pulls made: a whole one dropped,
    /// or enough of its shards. The story's first Fantomon is an Epic (A).
    pub fn pets_owned(&self) -> [f64; 3] {
        let r = &model().pet_roll;
        let rates = pet_rates();
        let mut own = [0.0; 3];
        for q in 0..2i32 {
            let of = |whole: bool| r.rows.iter().zip(rates).filter(move |(x, _)| x.quality == q && (x.pieces == 0.0) == whole);
            let Some(one) = r.rows.iter().find(|x| x.quality == q) else { continue };
            let (pool, merge) = (one.pool.max(1.0), one.merge);
            let dropped: f64 = of(true).map(|(_, p)| p).sum::<f64>() * self.pet_rolls / pool;
            let mut short = 1.0;
            for (x, p) in of(false) {
                let k = p * self.pet_rolls / pool;
                let need = (merge / x.pieces).ceil() as u32;
                let (mut term, mut sum) = ((-k).exp(), 0.0);
                for i in 0..need { sum += term; term *= k / (i + 1) as f64; }
                short = sum.min(1.0);
            }
            own[q as usize] = pool * (1.0 - (-dropped).exp() * short);
        }
        own[0] = own[0].max(1.0);
        // never fewer than the account already holds
        if let Some(held) = self.real.pets { for q in 0..3 { own[q] = own[q].max(held[q]); } }
        own
    }

    /// Treats go to the Fantomon until it reaches the rank's cap; then they are kept.
    fn feed_pet(&mut self) {
        for &(item, xp) in treats() {
            if self.real.team.is_some() { self.feed_slots(item, xp); }
            let mut n = self.have(item).floor();
            if self.real.team.is_some() {
                if (0..4).any(|s| self.slot_level(s) < self.pet_cap()) { continue; }
            } else if self.pet_lv() < self.pet_cap() {
                if n > 0.0 { self.give(item, -n); self.add_pet_xp(n * xp); }
                continue;
            }
            // season levels: each slot has its own, so a treat spreads over all of them
            let cap = self.season_cap(|s| &s.pet_cap) as usize;
            let Some(need) = self.season().and_then(|s| s.pet_exp.get(cap.checked_sub(1)?)).copied() else { continue };
            n = self.have(item).min((need - self.pet_season_xp).max(0.0) * pet_slots() / xp).floor();
            if n > 0.0 { self.give(item, -n); self.pet_season_xp += n * xp / pet_slots(); }
        }
    }

    /// Standard Prayers, ten at a time, only up to what the next class asks: past that they are kept for it, as
    /// Premium Prayers are (`level_classes`).
    fn pull_stellatie(&mut self) {
        self.level_classes(); // the tutor may just have been reached
        while self.have(STELL) >= 10.0 && !self.gate_met() {
            self.give(STELL, -10.0);
            self.pulls(10);
        }
    }

    pub fn add_pet_xp(&mut self, x: f64) { self.pet_xp += x; }

    fn slot_exp(&self, slot: usize) -> f64 { if slot == 0 { self.pet_xp } else { self.slot_xp[slot - 1] } }

    fn slot_level(&self, slot: usize) -> u32 {
        let e = &model().pet_exp;
        (e.partition_point(|x| *x <= self.slot_exp(slot)).saturating_sub(1).max(1) as u32).min(self.pet_cap().max(1))
    }

    /// The team as bought so far: slot levels and tree stats over the account's own.
    fn team_now(&self) -> Option<combat::Team> {
        let mut t = self.real.team.clone()?;
        t.slot_lv = [1, 2, 3].map(|s| self.slot_level(s) + self.pet_season_level());
        for (h, now) in t.pets.iter_mut().zip(&self.pet_trees) { h.tree = now.1.clone(); }
        Some(t)
    }

    fn team_key(&self) -> u32 {
        if self.real.team.is_none() { return self.pet_trees.iter().fold(0u32, |a, x| a.wrapping_mul(4099).wrapping_add(x.0 as u32)).wrapping_mul(1009); }
        let slots = [1, 2, 3].iter().fold(0u32, |a, &s| a.wrapping_mul(311).wrapping_add(self.slot_level(s)));
        self.pet_trees.iter().fold(slots, |a, x| a.wrapping_mul(4099).wrapping_add(x.0 as u32)).wrapping_mul(1009)
    }

    /// How much of the standard account's Fantomon in a place is there yet, from the Fantomons expected to be owned.
    fn standard_held(&self, place: usize) -> f64 { (self.pets_owned().iter().sum::<f64>() - place as f64).clamp(0.0, 1.0) }

    /// What one Fantomon gives where it stands, weighed as Power weighs flat stats.
    fn held_worth(&self, pet: usize, lv: u32, tree: &crate::battle::Stats) -> f64 {
        let m = model();
        let Some(h) = self.real.team.as_ref().map(|t| &t.pets[pet]) else {
            let share = m.tr.pet_slots.get(pet).copied().unwrap_or(m.tr.pet_idle) * self.standard_held(pet);
            return combat::flat_worth(m, &combat::held_stats(m, 0, lv, tree)) * share;
        };
        let share = if h.slot >= 0 { m.tr.pet_slots.get(h.slot as usize).copied().unwrap_or(m.tr.pet_idle) } else { m.tr.pet_idle };
        combat::flat_worth(m, &combat::held_stats(m, h.quality, lv, tree)) * (share + h.potential)
    }

    /// Treats go to the slot whose next level gives the most per experience (the idle ones rise with the lowest
    /// slot); no slot goes above the first (T: PetUtils).
    pub(crate) fn feed_slots(&mut self, item: i64, xp: f64) {
        let e = &model().pet_exp;
        loop {
            let n = self.have(item).floor();
            if n < 1.0 { return; }
            let lv = [0, 1, 2, 3].map(|s| self.slot_level(s));
            let low = lv.iter().copied().min().unwrap_or(1);
            let mut best: Option<(f64, usize, f64)> = None;
            for s in 0..4 {
                if lv[s] >= self.pet_cap() || (s > 0 && lv[s] >= lv[0]) { continue; }
                let Some(&next) = e.get(lv[s] as usize + 1) else { continue };
                let need = next - self.slot_exp(s);
                let alone = lv.iter().enumerate().all(|(i, x)| i == s || *x > low);
                let gain: f64 = self.real.team.as_ref().map_or(0.0, |t| t.pets.iter().enumerate().map(|(i, h)| {
                    let (from, to) = if h.slot == s as i64 { (lv[s], lv[s] + 1) } else if h.slot < 0 && alone && lv[s] == low { (low, low + 1) } else { return 0.0 };
                    let tree = &self.pet_trees[i].1;
                    self.held_worth(i, to, tree) - self.held_worth(i, from, tree)
                }).sum());
                if best.is_none_or(|b| gain / need > b.0) { best = Some((gain / need, s, need)); }
            }
            let Some((_, s, need)) = best else { return };
            let k = (need / xp).ceil().max(1.0).min(n);
            self.give(item, -k);
            if s == 0 { self.pet_xp += k * xp; } else { self.slot_xp[s - 1] += k * xp; }
        }
    }

    /// Ability nodes: per material family (essence, wool, egg), the held Fantomon whose next steps give the most per
    /// material gets its next node level; while that one cannot be paid yet, the material waits.
    pub(crate) fn feed_trees(&mut self) {
        let own = self.real.team.is_some();
        let held = self.real.trees.clone();
        let trees: &[Vec<TreeStep>] = if own { &held } else { &model().standard_trees };
        if trees.is_empty() { return; }
        for family in [1530i64, 1540, 1550] {
            loop {
                let held: f64 = (0..3).map(|t| self.have(family + t)).sum();
                if held < 1.0 { break; }
                let mut best: Option<(f64, usize)> = None;
                for (i, steps) in trees.iter().enumerate() {
                    let (at, tree) = &self.pet_trees[i];
                    let Some(first) = steps.get(*at) else { continue };
                    if first.rank > self.idx || first.cost.first().is_none_or(|c| c.0 / 10 != family / 10) { continue; }
                    if !own && self.standard_held(i) <= 0.0 { continue; }
                    let lv = match self.real.team.as_ref().map_or(i as i64, |t| t.pets[i].slot) { s @ 0..=3 => self.slot_level(s as usize), _ => (0..4).map(|s| self.slot_level(s)).min().unwrap_or(1) };
                    let was = self.held_worth(i, lv, tree);
                    // the next steps together: a weak node is worth what it opens
                    let (mut after, mut units) = (tree.clone(), 0.0);
                    for step in steps[*at..].iter().take(20).take_while(|x| x.rank <= self.idx) {
                        combat::add(&mut after, &step.add, 1.0);
                        units += step.cost.iter().map(|c| c.1 * 4f64.powi((c.0 % 10) as i32)).sum::<f64>();
                        let score = (self.held_worth(i, lv, &after) - was) / units.max(1.0);
                        if best.is_none_or(|b| score > b.0) { best = Some((score, i)); }
                    }
                }
                let Some((_, i)) = best else { break };
                let step = &trees[i][self.pet_trees[i].0];
                // four of a tier merge into one of the next; a higher tier never pays a lower one
                let mut have = [self.have(family), self.have(family + 1), self.have(family + 2)];
                let ok = step.cost.iter().all(|&(item, n)| {
                    let (mut tier, mut want) = ((item % 10) as usize, n);
                    loop {
                        let used = have[tier].floor().min(want);
                        have[tier] -= used;
                        want -= used;
                        if want <= 0.0 { return true; }
                        if tier == 0 { return false; }
                        tier -= 1;
                        want *= 4.0;
                    }
                });
                if !ok { break; }
                for t in 0..3 {
                    let spent = have[t as usize] - self.have(family + t);
                    if spent != 0.0 { self.give(family + t, spent); }
                }
                combat::add(&mut self.pet_trees[i].1, &step.add, 1.0);
                self.pet_trees[i].0 += 1;
            }
        }
    }

    /// Once a day after playing: general shop and pet food from spare Rolla.
    fn spare_rolla(&mut self) {
        let m = model();
        let keep = self.hold(ROLLA).max(self.rolla_reserve());
        if self.level() < 10 { return; }
        let Some(offers) = m.shop_offers.get(self.idx) else { return };
        const STONE: i64 = 42000;
        const WOOD: i64 = 42001;
        let (wood, stone) = (WOOD, STONE);
        let need = self.next_costs();
        // the walk says how much to buy by the end of the next season: today's share of it, in the shop's lots
        let (days, day) = (self.horizon().0.max(1.0), self.day as f64);
        let short = self.to_buy();
        let mut due: HashMap<i64, f64> = offers.iter().filter(|x| [ORE, REFINED, BE, SAND].contains(&x.0)).map(|&(item, n, _)| {
            let lots = short.get(&item).copied().unwrap_or(0.0) / days / n;
            (item, (day * lots).floor() - ((day - 1.0) * lots).floor())
        }).collect();
        // the free stock, then refreshes while something is due or worth its Rolla
        for r in std::iter::once(0.0).chain(m.shop_refresh.iter().copied()) {
            self.spend_upgrades();
            self.upgrade_relics();
            let bar = self.worth(ROLLA).power;
            let gain: f64 = offers.iter().filter(|x| !due.contains_key(&x.0)).map(|&(item, n, price)| (self.worth(item).power * n - price * bar).max(0.0)).sum();
            let asked = due.values().any(|v| *v > 0.0);
            if r > 0.0 && ((!asked && gain <= r * bar) || self.have(ROLLA) < keep + r) { break; }
            self.give(ROLLA, -r);
            for &(item, n, price) in offers {
                // wood and stone go into the carts, which the goal's prices do not cover
                let useful = if item == wood || item == stone { self.have(item) < need.get(&item).copied().unwrap_or(0.0) }
                    else if let Some(w) = due.get_mut(&item) { let yes = *w > 0.0; if yes { *w -= 1.0; } yes }
                    else { self.worth(item).power * n > price * bar + 1e-9 };
                if !useful || self.have(ROLLA) < keep + price { continue; }
                self.give(ROLLA, -price);
                self.give(item, n);
                self.count_buy(item, n, 1);
            }
            self.open_pets();
            self.feed_pet();
            self.feed_trees();
            self.pull_stellatie();
            self.spend_upgrades();
            self.upgrade_relics();
        }
    }

    /// Event rewards claimed today (the tables'), and Destiny Fruit spent at the merchant.
    fn events(&mut self) {
        let m = model();
        let d = self.day;
        let fruit = self.have(TOOL_FRUIT);
        if fruit >= 1.0 { self.give(TOOL_FRUIT, -fruit); self.merch_rolls += fruit; }
        self.statue_levels();
        for (season, day, items) in &m.events {
            let at = if *season == 0 { *day } else {
                match m.seasons.iter().filter(|s| s.num == *season).map(|s| s.start).min() {
                    Some(start) if start != u32::MAX => start + day,
                    _ => continue,
                }
            };
            if at != d { continue; }
            for &(item, n) in items { if !self.grant(item, n) { self.use_item(item, n); } }
        }
    }

    // ---------------------------------------------------------------- time
    fn tick(&mut self, active: bool) {
        if self.stamina < stamina_cap() { self.stamina = (self.stamina + self.regen()).min(stamina_cap()); }
        self.bed_tick();
        if !active { return; }
        self.claim_dailies();
        if self.vault_day != self.day && self.level() >= 18 && model().region_index.get(&(11, 6)).is_some_and(|i| self.entered[*i]) {
            self.vault_day = self.day;
            self.stamina += 30.0;
        }
        // a day is played until nothing is left to do, so only the game limits what gets done (user)
        let mut budget = u32::MAX;
        for _ in 0..4 {
            self.try_promote();
            let mut used = self.work(budget);
            if used == 0 {
                self.bed_decision(true);
                self.try_promote();
                used = self.work(budget);
            }
            budget -= used;
            self.pull_stellatie();
            self.spend_stamina(false);
            self.spend_upgrades();
            self.bed_decision(false);
            if budget == 0 || used == 0 { break; }
        }
    }

    /// Play the next server day.
    pub fn advance_day(&mut self) {
        let ending = model().seasons.iter().any(|s| s.end == self.day + 1);
        self.end_season();
        self.day += 1;
        if self.day % 30 == 1 { self.monthly_gross = 0.0; }
        self.why.clear();
        self.track_income();
        self.give(GUILD_TOKEN, m_guild_tokens() + (model().guild_work * (1.0 + self.real.token_bonus)).floor());
        if self.level() >= 15 { for &(i, v) in &model().guild_boss_daily { self.give(i, v); } } // T: TbGameSettings LegionBossDailyChallengeTimes
        let sigils = (self.have(31) / 100.0).floor();
        if sigils >= 1.0 { self.give(31, -sigils * 100.0); self.give(STELL, sigils); } // T: TbShopGoodsInfo 7013 (100 Fatum Sigil -> 1 Stellatie)
        // timed_mail (TbMailSendTimerInfo) is kept exported in planner_model.json; its only positive-day row (Id=2, day 5) is CN pioneer beta mail (MailClassId=1111) so it is not auto-paid here.
        if self.day % 7 == 0 { for &(i, v) in &model().guild_war { self.give(i, v); } }
        if self.level() >= 31 { self.give(TOOL_FRUIT, model().travel.fruit_daily); } // T: TbHangUpInfo/RewardInfo 100 (Arborisfatum)
        // the fruit relic: more of the tree's own fruit, each taken as one Destiny Fruit throw (assumed)
        let grown = model().travel.fruit_hour * 24.0 * self.income_bonus("HangUpFateFruitAddPercent");
        if grown > 0.0 { self.give(TOOL_FRUIT, grown); }
        if self.monthly_pass { self.give(DAWN, 200.0); }
        let shops = &model().guild;
        if !shops.is_empty() { self.weekly_shop(GUILD_TOKEN, &shops[self.real.shop_level.unwrap_or(GUILD_SHOP_LEVEL).min(shops.len() - 1)]); }
        // the Arena opens with Cinder Ridge (T: TbFunctionLimitInfo)
        if self.has_entered(12) { for &(i, v) in &model().arena_daily { self.give(i, v); } }
        self.weekly_shop(ARENA_TOKEN, &model().arena_goods);
        self.events();
        self.hunt_day();
        self.travel_day();
        self.gem_day();
        self.open_chests();
        self.gear_day();
        let (from, to) = active_hours(self.day);
        for h in 0..24 {
            self.hour = h;
            if ending && h < 8 { continue; } // those hours were played before the reset
            self.tick(h >= from && h < to);
            if h + 1 == to && self.bed_on && (self.level() < self.level_cap() || self.season_open()) {
                let gain = 2.0 * self.bed_rate(); // free 2 h Bed speed-up
                self.xp_bed += gain;
                self.add_xp(gain);
            }
        }
        self.dungeon_day();
        self.demon_day();
        self.daily_event_day();
        self.buy_recipes();
        self.cook(false);
        self.spare_rolla();
        self.cook(true);
        self.level_classes();
        self.open_chests();
        if self.day % 7 == 0 { self.sell_surplus(); self.sell_gems(); }
        self.pull_relics();
    }

    pub fn record(&self) -> DayRecord {
        DayRecord { day: self.day, level: self.level(), cap: self.level_cap(), rank: self.rank_name().to_string(), power: self.power(), up: self.up, slot: self.slot,
            cleared: self.cleared_count(), goddess: self.goddess, rolla: self.have(ROLLA), ore: self.have(ORE), refined: self.have(REFINED), dawnium: self.have(DAWN) }
    }

    /// (map, day entered, level then, regions cleared, regions on the map) for every island reached.
    pub fn islands(&self) -> Vec<(i64, u32, u32, usize, usize)> {
        let m = model();
        self.arrived.iter().map(|(map, (day, level))| {
            let all = m.regions.iter().filter(|r| r.map == *map).count();
            let done = m.regions.iter().enumerate().filter(|(i, r)| r.map == *map && self.cleared[*i]).count();
            (*map, *day, *level, done, all)
        }).collect()
    }

    /// Map name of the fight holding the walk back, if any.
    pub fn blocked_at(&self) -> Option<(&'static str, f64)> {
        self.last_blocked.as_ref().map(|b| { let m: &Model = model(); (m.regions[b.region].name.as_str(), b.win) })
    }
}

/// How many full effects `n` uses of a dish are worth (T: each tier's efficiency from its first use).
fn dish_uses_worth(tiers: &[(u32, f64)], n: u32) -> f64 {
    tiers.iter().enumerate().map(|(i, &(start, eff))| {
        let end = tiers.get(i + 1).map_or(u32::MAX, |t| t.0 - 1);
        n.min(end).saturating_sub(start.saturating_sub(1)) as f64 * eff
    }).sum()
}
