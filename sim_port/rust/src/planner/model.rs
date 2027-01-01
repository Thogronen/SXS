//! Table values for the planner, loaded from sim_port/data/planner_model.json (written by sim_port\builder).
//! Nothing here is typed by hand: change the tables or the exporter, not this file.
use crate::battle::Stats;
use crate::json::Json;
use std::collections::{HashMap, HashSet};
use std::sync::OnceLock;

pub struct Rank { pub sub: String, pub name: String, pub level_limit: u32, pub equip_cap: u32, pub pet_cap: u32, pub era: i64, pub rank_scale: f64, pub mult: f64, pub xpf: f64, pub promo: Vec<(i64, f64)> }


/// Gem lines (slots they fit; per tier the item and its stats), sockets (slot, gear level that opens it) and the
/// lowest character level for gems.
#[derive(Debug, Default)]
pub struct Gems { pub lines: Vec<GemLine>, pub sockets: Vec<(String, u32)>, pub level: u32, /// tier 1 gems a tier costs on average
    pub cost: Vec<f64>,
    /// Joint Strike's gems a day; team challenge boxes (rank, mode, box, count)
    pub joint: Vec<(i64, f64)>, pub team: Vec<(String, String, i64, f64)> }
#[derive(Debug, Default)]
pub struct GemLine { pub slots: Vec<String>, pub tiers: Vec<(i64, Vec<(String, f64)>)> }

/// Partner adventures, and the hourly growth of the fruit tree.
#[derive(Debug, Default)]
pub struct Travel { pub trips: f64, pub base_item: i64, pub base_count: f64, pub rank: String, pub rating: f64, pub fruit_hour: f64, pub fruit_daily: f64, pub qualities: Vec<TravelQuality> }
#[derive(Debug, Default)]
pub struct TravelQuality { pub share: f64, pub base_add: f64, pub chance: f64, pub items: Vec<(i64, f64)> }

/// One Dawnium offer (dawnium_offers in the export).
pub struct DawnOffer {
    pub kind: String,
    pub item: i64,
    pub count: f64,
    pub label: &'static str,
    pub price: f64,
    /// daily shop: chance a day; merchant: expected number per visit
    pub chance: f64,
    /// quick buy: (price, times at that price; -1 = no limit)
    pub ladder: Vec<(f64, i64)>,
    pub daily: bool,
    /// home visit: where this offer's share of one home's roll starts, and the visitor's buys a week
    pub from: f64,
    pub weekly: usize,
    pub ranked: bool,
    pub level: u32,
    pub map: i64,
}

#[derive(Clone, Debug)]
pub struct Loot { pub item: i64, pub fixed: f64, pub ranked: f64 }
pub struct FightSlot { pub sid: i64, pub n: u32, pub kind: String, pub loot: Vec<Loot> }
pub enum Cond { True, False, Unknown, Level(String, f64), Day(u32), Region(i64, i64), Map(i64), And(Vec<Cond>), Or(Vec<Cond>) }
pub struct Region { pub map: i64, pub r: i64, pub name: String, pub level: f64, pub sub: String, pub limit: u32, pub adj: Vec<i64>, pub goddess: u32, pub lost: u32, pub objs: u32, pub ent: i64, pub loot: Vec<Loot>, pub fights: Vec<FightSlot>, pub conds: Vec<Cond>,
    /// Cart income a lost goddess statue here raises, and by how much
    pub cart: (String, f64),
    /// recommended Power (T: TbMapRegionInfo), 0 when none
    pub rcmd: f64 }

#[derive(Clone, Debug)]
pub struct Equip { pub oc: i64, pub main: String, pub mc: i64, pub sc: i64, pub secs: Vec<String>, pub weights: Vec<f64>, pub pool: Vec<String>,
    /// what a season level multiplies: main, secondary and extra lines (T: Bless..PropId)
    pub bm: i64, pub bs: i64, pub bo: i64 }
pub struct KitSkill { pub id: i64, pub el: String, pub start_rank: i64, pub fac: Stats, pub rp: i64, pub n_hits: usize, pub area: f64, pub each: bool }
pub struct MonSkill { pub fac: Stats, pub rp: i64, pub el: String }
/// `elm`: damage taken per attacking element, from the monster's passives
pub struct Group { pub skills: Vec<i64>, pub pg: i64, pub factors: Stats, pub elm: Stats }
pub struct Stage { pub waves: Vec<Vec<i64>>, pub group: i64, pub rounds: f64, pub add: f64 }
pub struct Pool { pub map: i64, pub q_counts: Vec<(String, f64)>, pub s_counts: HashMap<String, f64> }
/// A chest in the bag (T: TbChestInfo): what one always gives (expected), and the lines to pick `picks` of
pub struct Chest { pub give: Vec<(i64, f64)>, pub choose: Vec<Vec<(i64, f64)>>, pub picks: u32 }
pub struct Commission { pub map: i64, pub weight: f64, pub affinity: f64, pub items: Vec<(i64, f64)>, pub partners: Vec<(String, f64)> }
pub struct PropCfg { pub score: f64, pub base: Option<Vec<String>>, pub sort: String, pub float: bool, pub battle: bool }

pub struct Refine { pub costs: Vec<f64>, pub first_season: u32, pub ranges: HashMap<String, (f64, f64)> }
pub struct Rating { pub cfg: HashMap<String, PropCfg>, pub rank_score: f64, pub level_score: f64, pub rank_factor1: f64, pub rank_nums: Vec<f64>, pub active_slots: usize, pub passive_slots: usize, pub deduct: Stats, pub quality: HashMap<String, i64> }

pub struct Offer { pub map: i64, pub coin: i64, pub unlock_spent: f64, pub item: i64, pub count: f64, pub price: f64, pub stock: u32 }

/// One season (T: TbAstrologicalSeasonConfig). `exp` and `skill_cost` are by season level (cumulative XP; Battle
/// Essence of one slot); `skill_cap` is by player season level. A: it runs until the next rank era opens.
pub struct Season { pub num: u32, pub sub: String, pub start: u32, pub end: u32, pub exp: Vec<f64>, pub skill_cost: Vec<f64>, pub skill_cap: Vec<u32>, pub player_score: f64, pub skill_score: f64,
    /// season levels of gear (per piece), relic slots (per slot) and Fantomon (cumulative XP per slot), with their
    /// caps by player season level
    pub equip_cost: Vec<Vec<(i64, f64)>>, pub relic_cost: Vec<Vec<(i64, f64)>>, pub pet_exp: Vec<f64>,
    pub equip_cap: Vec<u32>, pub relic_cap: Vec<u32>, pub pet_cap: Vec<u32>,
    pub equip_score: f64, pub relic_score: f64, pub pet_score: f64,
    /// Primostars at season end: `star_base` + score / (`star_divisor` / 1000) (the /1000 scale is A: AP001)
    pub star_base: f64, pub star_divisor: f64 }

/// A piece that can drop: fixed level (> 0) or the player's level up to `cap`.
#[derive(Clone, Debug)]
pub struct GearDrop { pub e: Equip, pub level: i64, pub cap: i64, pub quality: String,
    /// season level fixed by the table (0: none)
    pub bless: i64 }
pub struct Dungeon { pub map: i64, pub pieces: Vec<GearDrop>, pub per_day: f64,
    /// the set of each class line that wears another weapon or Off-Hand than the Sorcerer
    pub lines: HashMap<String, Vec<GearDrop>>,
    /// what one melted spare piece gives
    pub melt: Vec<(i64, f64)>, pub ore: Vec<(i64, f64)>,
    /// Power and rank the run asks for (0 and "" where the island is enough), free runs a day and runs that can be held
    pub rating: f64, pub rank: String, pub runs: f64, pub hold: f64,
    /// player level it asks for, and days since the season's rank opened
    pub level: u32, pub days: u32 }

impl Dungeon { pub fn pieces_of(&self, line: &str) -> &[GearDrop] { self.lines.get(line).unwrap_or(&self.pieces) } }

pub struct HuntGood { pub level: usize, pub item: i64, pub count: f64, pub price: f64 }
/// `tiers`: energy spent in the hunt that opens each; `daily` energy a day and `once` per hunt, from its tasks.
pub struct Hunt { pub day: u32, pub days: u32, pub item: i64, pub daily: f64, pub once: f64, pub tiers: Vec<f64>, pub goods: Vec<HuntGood> }

pub struct Dish { pub id: i64, pub recipe: i64, pub mats: Vec<(i64, f64)>, pub props: Vec<(String, f64)>, pub tiers: Vec<(u32, f64)> }

/// A companion partner and what opens it (T: TbNpcInfo.CanMeetCondition): a map and player level, or journals.
pub struct Unlock { pub name: String, pub curve: i64, pub map: i64, pub level: u32, pub item: i64, pub count: f64, pub pref: i64 }

/// The Fantomon chest (T: TbChestInfo, TbRewardRuleInfo, TbRandomRewardInfo, TbPetInfo): one `item` a pull from
/// player `level`. Every `every`th pull has its own guarantees.
pub struct PetRoll {
    /// Fantomons of each quality [Epic, Legendary] one pull is worth at the published odds, shards included
    pub worth: [f64; 2],
    pub item: i64, pub level: u32, pub every: u32, pub rows: Vec<PetRow> }
/// `pity`: pulls within which this row is guaranteed (ordinary, every-nth), 0 = not. `quality`: 0 Epic, 1 Legendary,
/// none otherwise; `pieces` 0 = the whole Fantomon; `pool` how many it may be; `merge` shards that make one.
pub struct PetRow { pub weight: f64, pub pity: [u32; 2], pub quality: i32, pub pieces: f64, pub pool: f64, pub merge: f64 }

/// A one-time reward of a partner: open at its affinity `level`, once the region (`map` 0 = none) is explored in
/// full and the player is `player` (T: TbNpcProfileInfo, the partner's story dialogues).
pub struct PartnerReward { pub name: String, pub level: u32, pub map: i64, pub region: i64, pub player: u32, pub item: i64, pub count: f64 }

/// A reward for reaching a level: `level` of the player (no `partner`) or of that partner's affinity, again every
/// `step` levels up to `times` times (T: TbAchievementRawInfo).
pub struct LevelAward { pub partner: Option<String>, pub level: u32, pub step: u32, pub times: u32, pub items: Vec<(i64, f64)> }

/// One class of a line (T: TbProfessionBaseInfo, TbProfessionLevelCostInfo, TbNpcInfo).
pub struct ClassStep {
    pub id: String,
    pub name: String,
    /// (level, badge cost)
    pub cost: Vec<(u32, f64)>,
    /// skills in the class pool
    pub pool: f64,
    /// levels in the class before and across the line that taking this one asks
    pub gate: (u32, u32),
    /// (map, region) of the tutor
    pub tutor: Option<(i64, i64)>,
}

fn class_step(x: &Json) -> ClassStep {
    let gate = x.get("gate").arr();
    let tutor = x.get("tutor").arr();
    ClassStep {
        id: x.get("id").s().to_string(),
        name: x.get("name").s().to_string(),
        cost: x.get("cost").arr().iter().map(|x| (x.arr()[0].f() as u32, x.arr()[1].f())).collect(),
        pool: x.get("pool").f(),
        gate: (gate[0].f() as u32, gate[1].f() as u32),
        tutor: (tutor.len() == 2).then(|| (tutor[0].f() as i64, tutor[1].f() as i64)),
    }
}

pub struct Model {
    pub level_awards: Vec<LevelAward>,
    pub visitors: Visitors,
    /// (level, region, items, first day) per weekly task
    pub weekly_tasks: Vec<(u32, Option<(i64, i64)>, Vec<(i64, f64)>, u32)>,
    pub partner_rewards: Vec<PartnerReward>,
    pub unlock: Vec<Unlock>,
    pub pet_roll: PetRoll,
    pub dishes: Vec<Dish>,
    pub seasonings: HashMap<i64, f64>,
    /// appearance exp a first copy of a cosmetic item adds
    pub appearance_items: HashMap<i64, f64>,
    /// AFK equipment rolls an hour, and by sub-rank (slot, piece, chance per roll)
    pub gear_per_hour: f64,
    /// by `class|rank`
    pub gear_afk: HashMap<String, Vec<(usize, GearDrop, f64)>>,
    pub gear_dungeons: Vec<Dungeon>,
    /// season level of dropped gear, by rank and the player's Season Level from 1: (lowest, highest)
    pub drop_bless: HashMap<String, Vec<(f64, f64)>>,
    /// Ore from melting one AFK gear roll, by sub-rank
    pub gear_melt: HashMap<String, Vec<(i64, f64)>>,
    pub seasons: Vec<Season>,
    /// the Astral Pact, one ladder climbed in order: (Primostar cost, bonuses)
    pub astral: Vec<(f64, Vec<(String, f64)>)>,
    /// map nodes with a daily cap: (touches a day, item -> amount per touch, maps that spawn them)
    pub daily_nodes: Vec<(f64, Vec<(i64, f64)>, Vec<i64>)>,
    /// (touches a day, [(map, [(ingredient, per touch)])]) per ingredient node group
    /// (ingredient, map; 0 = any, seconds of play per unit)
    pub quick_sources: Vec<(i64, i64, f64)>,
    /// recipe -> Luminium starting price in the Auction House (the price assumed)
    pub recipe_prices: HashMap<i64, f64>,
    pub ingredient_nodes: Vec<(f64, Vec<(i64, Vec<(i64, f64)>)>)>,
    /// daily tasks: (level needed, region needed, item -> amount)
    pub daily_tasks: Vec<(u32, Option<(i64, i64)>, Vec<(i64, f64)>)>,
    /// mop-up tool -> what one pays: (item, amount that rises with rank, flat amount)
    pub mop_up: Vec<(i64, Vec<(i64, f64, f64)>)>,
    /// general shop: per sub-rank index, (item, amount, Rolla) in an average stock; and the refresh prices
    pub shop_offers: Vec<Vec<(i64, f64, f64)>>,
    pub shop_refresh: Vec<f64>,
    /// every Dawnium offer in the tables
    pub offers: Vec<DawnOffer>,
    /// shards each skill rank needs in total; per quality (Rare, Epic, Legendary): drop rate, skills in the pool, first rank
    pub pieces: Vec<f64>,
    pub prayer_kinds: Vec<(f64, f64, usize)>,
    pub shard_drop: f64,
    /// shards one Skill Shard Voucher buys, of any skill
    pub voucher_shards: f64,
    /// guild shop lines (item, count, price, stock a week) and free Guild Tokens a day
    pub guild: Vec<Vec<(i64, f64, f64, u32)>>,
    pub guild_tokens: f64,
    /// Guild Tokens from a day of guild work, [(item, count)] a week from guild war, paid donations [(Dawnium, tokens)]
    pub guild_work: f64,
    pub guild_war: Vec<(i64, f64)>,
    pub donations: Vec<(f64, f64)>,
    pub arena_daily: Vec<(i64, f64)>,
    /// the home's animals and leaf piles in a day, expected
    pub home_rewards: Vec<(i64, f64)>,
    /// per material, the node levels of one basic Fantomon's ability tree, for an account without its own team
    pub standard_trees: Vec<Vec<super::walk::TreeStep>>,
    /// what one seed, chick or sheep of a guild plot brings, expected
    pub crops: std::collections::BTreeMap<i64, Vec<(i64, f64)>>,
    pub arena_goods: Vec<(i64, f64, f64, u32)>,
    /// event claims: (season, or 0 for server days; day; items)
    pub events: Vec<(u32, u32, Vec<(i64, f64)>)>,
    /// Grand Treasure Hunts by server day
    pub hunt: Vec<Hunt>,
    /// monsters a relic stat hits harder: monster -> the stat
    pub monster_special: std::collections::HashMap<i64, String>,
    /// relics that add to income: item -> (what, share added at stars 0..6)
    pub income_relics: std::collections::BTreeMap<i64, (String, Vec<f64>)>,
    pub travel: Travel,
    pub gems: Gems,
    /// relic fight values per (class, island, relic id), stars 0..6
    pub relic_fight: std::collections::HashMap<(String, usize, i64), Vec<f64>>,
    /// promotion item -> the (map, region) places it comes from
    pub promo_areas: HashMap<i64, Vec<(i64, i64)>>,
    pub level_exp: Vec<f64>,
    pub pet_exp: Vec<f64>,
    pub friend: Vec<(f64, String)>,
    pub bed: HashMap<u32, f64>,
    pub ranks: Vec<Rank>,
    pub era_start: HashMap<String, u32>,
    pub upg: HashMap<u32, Vec<(i64, f64)>>,
    pub slot: HashMap<u32, f64>,
    pub items: HashMap<i64, String>,
    pub daily_login: HashMap<u32, Vec<(i64, f64)>>,
    pub maps: Vec<i64>,
    pub regions: Vec<Region>,
    pub region_index: HashMap<(i64, i64), usize>,
    pub companions: HashMap<i64, Vec<(String, i64)>>,
    pub companion_curve: HashMap<String, i64>,
    /// picked event prizes: item, the relic it is (its place in badges.rs), or the Companion it brings
    pub prizes: Vec<(i64, Option<usize>, Option<String>)>,
    pub day1_partners: Vec<String>,
    pub partner_stats: HashMap<String, Vec<Stats>>,
    pub stages: HashMap<i64, Stage>,
    pub groups: HashMap<(i64, i64), Group>,
    pub skills: HashMap<i64, MonSkill>,
    pub role: HashMap<(i64, String), i64>,
    curves: HashMap<i64, Vec<Stats>>,
    pub floats: HashSet<String>,
    /// sim_port rules.json; `Rules` is not Sync, so each fight builds it from this
    pub rules: Json,
    /// Power gap bands by monster level: (lower edge of x, a, b) with s = a x + b, capped at `gap_upper`
    pub gap_bands: HashMap<i64, Vec<(f64, f64, f64)>>,
    pub gap_upper: f64,
    pub starter: Vec<Equip>,
    pub route: Vec<Equip>,
    pub tiers: HashMap<i64, Vec<Equip>>,
    /// starter, route and tiers of each class line that wears another weapon or Off-Hand than the Sorcerer
    pub line_gear: HashMap<String, (Vec<Equip>, Vec<Equip>, HashMap<i64, Vec<Equip>>)>,
    pub legacy: Vec<Equip>,
    pub prof: HashMap<String, (i64, Stats)>,
    /// suit ids a tier's drop pieces can carry, by item level
    pub suits: HashMap<u32, Vec<i64>>,
    pub island: Vec<Offer>,
    /// by chest item id, in id order
    pub chests: std::collections::BTreeMap<i64, Chest>,
    /// (cumulative Chrono Sand spent, rewards)
    pub sand_ach: Vec<(f64, Vec<(i64, f64)>)>,
    /// (own highest Power, rewards)
    pub power_ach: Vec<(f64, Vec<(i64, f64)>)>,
    /// (counter, first threshold, repeat step, repeat count, rewards): achievements on counted things
    /// Demon Battlefield: per track (map, region to clear or -1, rank), and every layer (track, Power, rewards)
    /// Crucible of Hieromon then Split Mirage: (regions any one of which opens it, per rank its phases: days open,
    /// daily rewards)
    pub daily_events: Vec<(Vec<(i64, i64)>, Vec<(String, Vec<(u32, Vec<(i64, f64)>)>)>)>,
    pub demon_gates: Vec<(i64, i64, String)>,
    pub demon_layers: Vec<(usize, f64, Vec<(i64, f64)>)>,
    pub counter_ach: Vec<(String, f64, f64, f64, Vec<(i64, f64)>)>,
    /// every class line, keyed by its second class (Shushi, Xianzhe, Huwei, Doushi)
    pub lines: Vec<(String, Vec<ClassStep>)>,
    /// (class level, total class level) to open the second and third class
    pub gate2: (u32, u32),
    pub journals: HashMap<i64, f64>,
    /// gift item -> affinity it gives
    pub gifts: HashMap<i64, f64>,
    /// vault offer -> (chance a day, count, Dawnium)
    pub vault: HashMap<String, (f64, f64, f64)>,
    pub market: Vec<Trade>,
    /// (income from, to, tax %, tax % with the badge)
    pub tax: Vec<(f64, f64, f64, f64)>,
    /// per Cart income: (level, wood, stone, rolla, output an hour)
    pub carts: Vec<Vec<(u32, f64, f64, f64, f64)>>,
    /// suit id -> (2-piece stats, 4-piece stats), fractions (sim_port/data/equip_suits.json)
    pub suit_stats: HashMap<i64, (Stats, Stats)>,
    pub resonance: Vec<(usize, u32, Stats)>,
    pub kit: Vec<KitSkill>,
    pub rating: Rating,
    pub badges_per_draw: HashMap<i64, f64>,
    pub odds: HashMap<String, Vec<(String, f64)>>,
    pub pools: Vec<Pool>,
    pub level_costs: Vec<(u32, Vec<(i64, f64)>)>,
    pub prop_share: HashMap<String, f64>,
    pub commissions: Vec<Commission>,
    pub appearance_exp: Vec<f64>,
    pub appearance_attr: Vec<Stats>,
    pub class_lv: Vec<(f64, f64)>,
    pub affinity: Vec<(f64, f64)>,
    pub tr: TableRules,
    pub quality: HashMap<String, (f64, f64, f64)>,
    pub s_rank: bool,
    pub refine: Refine,
    /// Progressive monthly tax brackets (TbTradeTaxRateInfo): (source, money_id, start, end, normal_rate, priv_rate).
    pub trade_tax: Vec<(String, i64, f64, f64, f64, f64)>,
    /// Guild boss expected rewards per day (TbGameSettings LegionBossDailyChallengeTimes x join + kill rules).
    pub guild_boss_daily: Vec<(i64, f64)>,
    /// Timed server mail: (server_day, [(item_id, amount)]).
    pub timed_mail: Vec<(u32, Vec<(i64, f64)>)>,
    /// Astral Pact ladder (TbAstrologicalLevelInfo): (level, primostar_cost, [(prop, raw_val)]).
    pub astral_ladder: Vec<(u32, f64, Vec<(String, f64)>)>,
    /// Legion Library (TbLegionMapSkillStudyLevelInfo): (skill_id, level, [(prop, raw_val)]).
    pub legion_library: Vec<(i64, u32, Vec<(String, f64)>)>,
    pub guild_map: GuildMap,
    /// season rank -> its Equipment Cabinet
    pub cabinet: HashMap<String, Cabinet>,
}

/// The Equipment Cabinet of one season (builder: extras::cabinet).
pub struct Cabinet {
    /// (score it takes, stat, amount)
    pub grades: Vec<(f64, String, f64)>,
    /// quality -> item level -> what a piece scores
    pub score: HashMap<String, std::collections::BTreeMap<i64, f64>>,
}

impl Cabinet {
    /// What a piece scores; `level` counts its season level too (C: GetEquipEvaluteScore, EquipCabinetScoreInfoParser.GetScore:
    /// the first row at that level or above, past the end the last one).
    pub fn piece(&self, quality: &str, level: i64) -> f64 {
        self.score.get(quality).and_then(|by| by.range(level..).next().or_else(|| by.last_key_value())).map_or(0.0, |x| *x.1)
    }
}

/// The guild's buildings and Library glyphs (builder: extras::guild_map).
pub struct GuildMap {
    /// seconds a gather, build or study rate is paid for
    pub period: f64,
    pub start: Vec<(i64, f64)>,
    pub built: Vec<String>,
    pub build_crew: f64,
    pub study_crew: f64,
    /// what one free donation brings the guild
    pub donation: Vec<(i64, f64)>,
    pub levels: HashMap<(String, u32), GuildLevel>,
    /// server rank the hall's next level waits for, by the level it has
    pub hall_rank: HashMap<u32, String>,
    pub glyphs: Vec<Glyph>,
}

/// One building level: its stats, and the cost, work and conditions of the next one.
pub struct GuildLevel {
    pub cost: HashMap<i64, f64>,
    pub work: f64,
    pub props: HashMap<String, f64>,
    /// (building, level, true = the levels of all other buildings together)
    pub asks: Vec<(String, u32, bool)>,
}

pub struct Glyph { pub id: i64, pub level: u32, pub cost: HashMap<i64, f64>, pub work: f64, pub props: Stats, pub unlock: u32, pub terms: Vec<i64> }

fn guild_map(d: &Json) -> GuildMap {
    let items = |v: &Json| -> Vec<(i64, f64)> { v.obj().iter().map(|(k, v)| (num(k), v.f())).collect() };
    let props = |v: &Json| -> HashMap<String, f64> { v.obj().iter().map(|(k, v)| (k.clone(), v.f())).collect() };
    GuildMap {
        period: d.get("period").f(),
        start: items(d.get("start")),
        built: d.get("built").arr().iter().map(|x| x.s().to_string()).collect(),
        build_crew: d.get("build_crew").f(),
        study_crew: d.get("study_crew").f(),
        donation: items(d.get("donation").get("LegionReward")),
        levels: d.get("levels").arr().iter().map(|x| {
            let a = x.arr();
            ((a[0].s().to_string(), a[1].f() as u32), GuildLevel {
                cost: items(&a[2]).into_iter().collect(), work: a[3].f(), props: props(&a[4]),
                asks: a[5].arr().iter().map(|c| { let c = c.arr(); (c[0].s().to_string(), c[1].f() as u32, c[2].b()) }).collect(),
            })
        }).collect(),
        hall_rank: d.get("hall_rank").arr().iter().map(|x| (x.arr()[0].f() as u32, x.arr()[1].s().to_string())).collect(),
        glyphs: d.get("glyphs").arr().iter().map(|x| {
            let a = x.arr();
            Glyph { id: a[0].f() as i64, level: a[1].f() as u32, cost: items(&a[2]).into_iter().collect(), work: a[3].f(), props: props(&a[4]).into_iter().collect(),
                unlock: a[5].f() as u32, terms: a[6].arr().iter().map(|t| t.f() as i64).collect() }
        }).collect(),
    }
}

const TEXT: &str = include_str!("../../../data/planner_model.json");

pub struct Trade { pub item: i64, pub name: String, pub kind: String, pub std: f64, pub min: f64, pub max: f64, pub opens: u32, pub rank_locked: bool, pub fixed: bool }

pub fn model() -> &'static Model {
    static M: OnceLock<Model> = OnceLock::new();
    M.get_or_init(|| load(&crate::json::parse(TEXT)))
}

/// entrance_sim.interp: straight lines between points, flat outside them.
pub fn interp(pts: &[(f64, f64)], x: f64) -> f64 {
    if x <= pts[0].0 { return pts[0].1; }
    for w in pts.windows(2) {
        let ((a, va), (b, vb)) = (w[0], w[1]);
        if x <= b { return va + (vb - va) * (x - a) / (b - a); }
    }
    pts[pts.len() - 1].1
}

fn num(k: &str) -> i64 { k.parse().unwrap_or(0) }
fn strs(j: &Json) -> Vec<String> { j.arr().iter().map(|x| x.s().to_string()).collect() }
fn nums(j: &Json) -> Vec<f64> { j.arr().iter().map(|x| x.f()).collect() }
fn points(j: &Json) -> Vec<(f64, f64)> { j.arr().iter().map(|p| (p.arr()[0].f(), p.arr()[1].f())).collect() }
fn amounts(j: &Json) -> Vec<(i64, f64)> {
    let mut v: Vec<(i64, f64)> = j.obj().iter().map(|(k, x)| (num(k), x.f())).collect();
    v.sort_by_key(|x| x.0);
    v
}
fn loot(j: &Json) -> Vec<Loot> { j.arr().iter().map(|a| { let a = a.arr(); Loot { item: a[0].f() as i64, fixed: a[1].f(), ranked: a[2].f() } }).collect() }
fn equip(j: &Json) -> Equip { Equip { oc: j.get("oc").f() as i64, main: j.get("main").s().into(), mc: j.get("mc").f() as i64, sc: j.get("sc").f() as i64, secs: strs(j.get("secs")), weights: nums(j.get("weights")), pool: strs(j.get("pool")), bm: j.get("bm").f() as i64, bs: j.get("bs").f() as i64, bo: j.get("bo").f() as i64 } }
fn pairs(j: &Json) -> Vec<(i64, f64)> { j.obj().iter().map(|(k, v)| (num(k), v.f())).collect() }
fn pairs_list(j: &Json) -> HashMap<i64, f64> { j.arr().iter().map(|x| (x.arr()[0].f() as i64, x.arr()[1].f())).collect() }
/// Rules the client applies on top of the curves (export: table_rules).
pub struct TableRules {
    /// object XP at sub-rank multiplier 1
    pub object_xp: f64,
    /// Destiny exploration's Lost Goddess Statue: chance per Destiny Fruit, and the average stats of one visit
    pub statue_per_throw: f64,
    pub statue_stats: Stats,
    /// throws that guarantee one (0 = none), the token that summons one, and character levels / skill ranks per visit
    pub statue_pity: f64,
    pub statue_token: i64,
    pub statue_level_up: f64,
    pub statue_skill_up: f64,
    /// props whose Power score is scaled by level, the curve used at each rank, and the curves
    scale_props: HashSet<String>,
    scale_by_rank: Vec<i64>,
    scale_nums: HashMap<i64, Vec<f64>>,
    /// share of a Fantomon's stats by team slot
    pub pet_slots: Vec<f64>,
    /// share of an owned Fantomon outside the team
    pub pet_idle: f64,
    /// per stat curve: (assist skill rating factor, map skill rating factor, pet level that opens the map skill)
    pub pet_skills: HashMap<i64, (f64, f64, u32)>,
    /// promotion item -> chance a monster drops it; absent = picked from map nodes
    pub promo_drop: HashMap<i64, f64>,
    /// length of the last era, for a season with no later one
    pub season_days: u32,
    pub consts: Consts,
}

/// Plain numbers from the tables (export: table_rules.consts).
pub struct Consts {
    pub stamina_cap: f64,
    pub stamina_regen: f64,
    /// stamina one paid tap or fight costs
    pub stamina_cost: f64,
    pub store_hours: f64,
    /// Cart incomes: (item, player level it opens at, Rolla value of one)
    pub carts: Vec<(i64, u32, f64)>,
    /// Fantomon treats and their EXP
    pub treats: Vec<(i64, f64)>,
    pub skill_slots: f64,
    /// item -> what one paid tap or fight gives before the rank multiplier
    pub tap: HashMap<i64, f64>,
    pub bed_level: u32,
    pub daily_level: u32,
}

fn consts(c: &Json) -> Consts {
    let f = |k: &str| c.get(k).f();
    Consts {
        stamina_cap: f("stamina_cap"), stamina_regen: f("stamina_regen"), stamina_cost: f("stamina_cost"), store_hours: f("store_hours"),
        carts: c.get("carts").arr().iter().map(|x| (x.arr()[0].f() as i64, x.arr()[1].f() as u32, x.arr()[2].f())).collect(),
        treats: c.get("treats").arr().iter().map(|x| (x.arr()[0].f() as i64, x.arr()[1].f())).collect(),
        skill_slots: f("skill_slots"),
        tap: c.get("tap").obj().iter().map(|(k, v)| (num(k), v.f())).collect(),
        bed_level: f("bed_level") as u32, daily_level: f("daily_level") as u32,
    }
}

impl TableRules {
    pub fn scaled_prop(&self, p: &str) -> bool { self.scale_props.contains(p) }
    pub fn score_scale(&self, idx: usize, level: u32) -> f64 {
        let curve = self.scale_by_rank.get(idx).and_then(|i| self.scale_nums.get(i));
        curve.and_then(|c| c.get((level as usize).min(c.len().saturating_sub(1)))).copied().unwrap_or(1.0)
    }
}

fn table_rules(t: &Json) -> TableRules {
    let s = t.get("score_scale");
    let pet = t.get("pet");
    TableRules {
        object_xp: t.get("object_xp").f(),
        statue_per_throw: t.get("statue").get("per_throw").f(),
        statue_stats: t.get("statue").get("stats").bmap(),
        statue_pity: t.get("statue").get("pity").f(),
        statue_token: t.get("statue").get("token").f() as i64,
        statue_level_up: t.get("statue").get("level_up").f(),
        statue_skill_up: t.get("statue").get("skill_up").f(),
        scale_props: strs(s.get("props")).into_iter().collect(),
        scale_by_rank: s.get("by_rank").arr().iter().map(|x| x.f() as i64).collect(),
        scale_nums: s.get("nums").obj().iter().map(|(k, v)| (num(k), nums(v))).collect(),
        pet_slots: nums(pet.get("slots")),
        pet_idle: pet.get("idle").f(),
        pet_skills: pet.get("skills").obj().iter().map(|(k, v)| (num(k), (v.arr()[0].f(), v.arr()[1].f(), v.arr()[2].f() as u32))).collect(),
        promo_drop: t.get("promo_drop").obj().iter().map(|(k, v)| (num(k), v.f())).collect(),
        season_days: t.get("season_days").f() as u32,
        consts: consts(t.get("consts")),
    }
}

fn drop_piece(j: &Json) -> GearDrop { GearDrop { e: equip(j), level: j.get("level").f() as i64, cap: j.get("cap").f() as i64, quality: j.get("quality").s().into(), bless: j.get("bless").f() as i64 } }
/// One gear piece in the export's shape (a player's own, entered through the guide).
pub(crate) fn gear_piece(j: &Json) -> GearDrop { drop_piece(j) }
fn cond(j: &Json) -> Cond {
    match j.get("k").s() {
        "true" => Cond::True,
        "false" => Cond::False,
        "level" => Cond::Level(j.get("op").s().into(), j.get("v").f()),
        "day" => Cond::Day(j.get("v").f() as u32),
        "region" => Cond::Region(j.get("m").f() as i64, j.get("r").f() as i64),
        "map" => Cond::Map(j.get("m").f() as i64),
        "and" => Cond::And(j.get("parts").arr().iter().map(cond).collect()),
        "or" => Cond::Or(j.get("parts").arr().iter().map(cond).collect()),
        _ => Cond::Unknown,
    }
}

fn load(d: &Json) -> Model {
    let floats: HashSet<String> = strs(d.get("floats")).into_iter().collect();
    // curves: {cid: {prop: [raw value by level]}} -> one raw stat map per level
    let mut curves = HashMap::new();
    for (cid, props) in d.get("curves").obj() {
        let n = props.obj().iter().map(|(_, v)| v.arr().len()).max().unwrap_or(0);
        let mut rows = vec![Stats::new(); n];
        for (p, v) in props.obj() {
            for (lv, x) in v.arr().iter().enumerate() { rows[lv].insert(p.clone(), x.f()); }
        }
        // planner.py's curve rows exist only for levels present in level_props (level 0 is empty for most curves)
        for row in rows.iter_mut() { if row.values().all(|v| *v == 0.0) { row.clear(); } }
        curves.insert(num(cid), rows);
    }
    let ranks = d.get("ranks").arr().iter().map(|r| Rank {
        sub: r.get("sub").s().into(), name: r.get("name").s().into(), level_limit: r.get("level_limit").f() as u32,
        equip_cap: r.get("equip_cap").f() as u32, pet_cap: r.get("pet_cap").f() as u32, era: r.get("era").f() as i64, xpf: if r.get("xpf").is_null() { 1.0 } else { r.get("xpf").f() },
        rank_scale: r.get("rank_scale").f(), mult: r.get("mult").f(), promo: amounts(r.get("promo")),
    }).collect();
    let regions: Vec<Region> = d.get("regions").arr().iter().map(|r| Region {
        map: r.get("map").f() as i64, r: r.get("r").f() as i64, name: r.get("name").s().into(),
        level: r.get("level").f(), sub: r.get("sub").s().into(), limit: r.get("limit").f() as u32,
        adj: r.get("adj").arr().iter().map(|x| x.f() as i64).collect(), goddess: r.get("goddess").f() as u32,
        lost: r.get("lost").f() as u32, objs: r.get("objs").f() as u32, ent: r.get("ent").f() as i64, loot: loot(r.get("loot")),
        fights: r.get("fights").arr().iter().map(|f| FightSlot { sid: f.get("sid").f() as i64, n: f.get("n").f() as u32, kind: f.get("kind").s().into(), loot: loot(f.get("loot")) }).collect(),
        conds: r.get("conds").arr().iter().map(cond).collect(),
        cart: (r.get("cart").arr()[0].s().into(), r.get("cart").arr()[1].f()),
        rcmd: r.get("rcmd").f(),
    }).collect();
    let region_index = regions.iter().enumerate().map(|(i, r)| ((r.map, r.r), i)).collect();
    let mut companions = HashMap::new();
    let mut companion_curve = HashMap::new();
    let unlock: Vec<Unlock> = d.get("unlock").arr().iter().map(|x| { let a = x.arr(); Unlock { name: a[0].s().to_string(), curve: a[1].f() as i64, map: a[2].f() as i64, level: a[3].f() as u32, item: a[4].f() as i64, count: a[5].f(), pref: a.get(6).map_or(-1, |v| v.f() as i64) } }).collect();
    for (m, list) in d.get("companions").obj() {
        let v: Vec<(String, i64)> = list.arr().iter().map(|x| (x.arr()[0].s().to_string(), x.arr()[1].f() as i64)).collect();
        for (n, c) in &v { companion_curve.insert(n.clone(), *c); }
        companions.insert(num(m), v);
    }
    for u in &unlock { if !d.get("partner_stats").obj().iter().any(|x| *x.0 == u.name) { companion_curve.insert(u.name.clone(), u.curve); } }
    let prizes: Vec<(i64, Option<usize>, Option<String>)> = d.get("prizes").arr().iter().map(|x| { let a = x.arr(); let item = a[0].f() as i64;
        if a.len() > 1 { companion_curve.insert(a[1].s().to_string(), a[2].f() as i64); (item, None, Some(a[1].s().to_string())) }
        else { (item, Some(crate::badges::tables().relic(item).expect("a prize the relic tables have")), None) } }).collect();
    assert!(prizes.len() <= 64, "more prizes than the `N:` word holds");
    let rt = d.get("rating");
    let cfg = rt.get("cfg").obj().iter().map(|(p, v)| {
        let a = v.arr();
        (p.clone(), PropCfg { score: a[0].f(), base: if a[1].arr().is_empty() { None } else { Some(strs(&a[1])) }, sort: a[2].s().into(), float: a[3].b(), battle: a[4].b() })
    }).collect();
    let factor1 = rt.get("rank_factors").get("1");
    let rating = Rating {
        cfg, rank_score: rt.get("rank_score").f(), level_score: rt.get("level_score").f(),
        rank_factor1: if factor1.is_null() { 1.0 } else { factor1.f() }, rank_nums: nums(rt.get("rank_nums")),
        active_slots: rt.get("slots").get("ActiveSkill").f() as usize, passive_slots: rt.get("slots").get("PassiveSkill").f() as usize,
        deduct: rt.get("deduct").bmap(), quality: rt.get("quality").obj().iter().map(|(k, v)| (k.clone(), v.f() as i64)).collect(),
    };
    let rl = d.get("relics");
    let ass = d.get("assumed");
    let ap = d.get("appearance");
    let era_start: HashMap<String, u32> = d.get("era_start").obj().iter().map(|(k, v)| (k.clone(), v.f() as u32)).collect();
    let rows = d.get("seasons").arr();
    let start = |i: usize| rows.get(i).and_then(|x| era_start.get(x.get("rank").s())).copied().unwrap_or(u32::MAX);
    let seasons = rows.iter().enumerate().map(|(i, x)| Season {
        num: x.get("season").f() as u32, sub: x.get("sub").s().into(), start: start(i), end: start(i + 1),
        exp: nums(x.get("exp")), skill_cost: nums(x.get("skill_cost")), skill_cap: nums(x.get("skill_cap")).into_iter().map(|v| v as u32).collect(),
        player_score: x.get("score").get("player").f(), skill_score: x.get("score").get("skill").f(),
        equip_cost: x.get("equip_cost").arr().iter().map(|c| c.obj().iter().map(|(k, v)| (num(k), v.f())).collect()).collect(),
        relic_cost: x.get("relic_cost").arr().iter().map(|c| c.obj().iter().map(|(k, v)| (num(k), v.f())).collect()).collect(),
        pet_exp: nums(x.get("pet_exp")),
        equip_cap: nums(x.get("equip_cap")).into_iter().map(|v| v as u32).collect(),
        relic_cap: nums(x.get("relic_cap")).into_iter().map(|v| v as u32).collect(),
        pet_cap: nums(x.get("pet_cap")).into_iter().map(|v| v as u32).collect(),
        equip_score: x.get("score").get("equip").f(), relic_score: x.get("score").get("relic").f(), pet_score: x.get("score").get("pet").f(),
        star_base: x.get("base").f(), star_divisor: x.get("star_divisor").f(),
    }).collect();
    let astral = d.get("astral_ladder").arr().iter().map(|x| { let a = x.arr(); (a[1].f(), a[2].obj().iter().map(|(k, v)| (k.to_string(), v.f())).collect()) }).collect();
    Model {
        astral,
        seasons,
        quick_sources: d.get("quick_sources").arr().iter().map(|x| (x.arr()[0].f() as i64, x.arr()[1].f() as i64, x.arr()[2].f())).collect(),
        recipe_prices: pairs_list(d.get("recipe_prices")),
        ingredient_nodes: d.get("ingredient_nodes").arr().iter().map(|n| (n.get("cap").f(), n.get("maps").arr().iter().map(|x| (x.get("map").f() as i64, pairs(x.get("items")))).collect())).collect(),
        daily_nodes: d.get("daily_nodes").arr().iter().map(|n| (n.get("cap").f(), n.get("items").obj().iter().map(|(k, v)| (num(k), v.f())).collect(), n.get("maps").arr().iter().map(|m| m.f() as i64).collect())).collect(),
        weekly_tasks: d.get("weekly_tasks").arr().iter().map(|t| {
            let at = t.get("region").arr();
            (t.get("level").f() as u32, (at.len() == 2).then(|| (at[0].f() as i64, at[1].f() as i64)), t.get("items").arr().iter().map(|y| (y.arr()[0].f() as i64, y.arr()[1].f())).collect(), t.get("day").f() as u32)
        }).collect(),
        daily_tasks: d.get("daily_tasks").arr().iter().map(|t| {
            let at = t.get("region").arr();
            (t.get("level").f() as u32, (at.len() == 2).then(|| (at[0].f() as i64, at[1].f() as i64)), t.get("items").arr().iter().map(|y| (y.arr()[0].f() as i64, y.arr()[1].f())).collect())
        }).collect(),
        mop_up: d.get("mop_up").arr().iter().map(|t| (t.get("tool").f() as i64, t.get("items").arr().iter().map(|y| (y.arr()[0].f() as i64, y.arr()[1].f(), y.arr()[2].f())).collect())).collect(),
        shop_offers: d.get("general_shop").get("offers").arr().iter().map(|r| r.arr().iter().map(|y| (y.arr()[0].f() as i64, y.arr()[1].f(), y.arr()[2].f())).collect()).collect(),
        shop_refresh: nums(d.get("general_shop").get("refresh")),
        monster_special: d.get("monster_special").obj().iter().map(|(k, v)| (num(k), v.s().to_string())).collect(),
        income_relics: d.get("income_relics").obj().iter().map(|(k, v)| (num(k), (v.get("prop").s().to_string(), v.get("stars").arr().iter().map(|x| x.f()).collect()))).collect(),
        gems: {
            let g = d.get("gems");
            // a merge takes the gem below and its materials; a failed one keeps the gem and loses the materials
            // (facts GSUP009), so only the materials are paid again (the game's pity is not counted)
            let mut cost = vec![1.0];
            for r in g.get("merge").arr() {
                let (need, material, rate) = (r.arr()[1].f(), r.arr()[2].i() as usize, r.arr()[3].f());
                let c = cost[cost.len() - 1] + need * cost[material - 1] / rate;
                cost.push(c);
            }
            Gems {
                lines: g.get("lines").arr().iter().map(|l| GemLine {
                    slots: l.get("slots").arr().iter().map(|x| x.s().to_string()).collect(),
                    tiers: l.get("tiers").arr().iter().map(|t| (t.arr()[0].i() as i64, t.arr()[1].obj().iter().map(|(k, v)| (k.to_string(), v.f())).collect())).collect(),
                }).collect(),
                sockets: g.get("sockets").arr().iter().map(|x| (x.arr()[0].s().to_string(), x.arr()[1].i() as u32)).collect(),
                level: g.get("level").i() as u32,
                cost,
                joint: g.get("joint").arr().iter().map(|x| (x.arr()[0].i() as i64, x.arr()[1].f())).collect(),
                team: g.get("team").arr().iter().map(|x| { let a = x.arr(); (a[0].s().to_string(), a[1].s().to_string(), a[2].i() as i64, a[3].f()) }).collect(),
            }
        },
        travel: {
            let t = d.get("travel");
            Travel {
                trips: t.get("trips").f(), base_item: t.get("base_item").i() as i64, base_count: t.get("base_count").f(), rank: t.get("rank").s().to_string(),
                rating: t.get("rating").f(), fruit_hour: t.get("fruit_hour").f(),
                fruit_daily: if d.has("destiny_fruit") { d.get("destiny_fruit").get("daily").f() } else { 4.0 },
                qualities: t.get("qualities").arr().iter().map(|q| TravelQuality {
                    share: q.get("share").f(), base_add: q.get("base_add").f(), chance: q.get("chance").f(),
                    items: q.get("items").arr().iter().map(|x| (x.arr()[0].i() as i64, x.arr()[1].f())).collect(),
                }).collect(),
            }
        },
        relic_fight: d.get("relic_fight").obj().iter().flat_map(|(class, islands)| islands.arr().iter().enumerate()
            .flat_map(move |(i, x)| x.obj().iter().map(move |(id, v)| ((class.clone(), i, num(id)), v.arr().iter().map(|y| y.f()).collect())))).collect(),
        hunt: d.get("hunt").arr().iter().map(|h| Hunt {
            day: h.get("day").f() as u32, days: h.get("days").f() as u32, item: h.get("item").f() as i64, daily: h.get("daily").f(), once: h.get("once").f(),
            tiers: nums(h.get("tiers")),
            goods: h.get("goods").arr().iter().map(|x| { let a = x.arr(); HuntGood { level: a[0].f() as usize, item: a[1].f() as i64, count: a[2].f(), price: a[3].f() } }).collect(),
        }).collect(),
        events: d.get("events").arr().iter().map(|e| { let a = e.arr(); (a[0].f() as u32, a[1].f() as u32,
            a[2].arr().iter().map(|x| (x.arr()[0].f() as i64, x.arr()[1].f())).collect()) }).collect(),
        guild: d.get("guild").get("goods").arr().iter().map(|lv| lv.arr().iter().map(|x| { let a = x.arr(); (a[0].f() as i64, a[1].f(), a[2].f(), a[3].f() as u32) }).collect()).collect(),
        guild_tokens: d.get("guild").get("tokens_a_day").f(),
        guild_work: d.get("guild").get("work_a_day").f(),
        guild_war: d.get("guild").get("war_a_week").arr().iter().map(|x| (x.arr()[0].f() as i64, x.arr()[1].f())).collect(),
        donations: d.get("guild").get("donations").arr().iter().map(|x| (x.arr()[0].f(), x.arr()[1].f())).collect(),
        pieces: d.get("prayer").get("pieces").arr().iter().map(|x| x.f()).collect(),
        prayer_kinds: d.get("prayer").get("kinds").arr().iter().map(|x| { let a = x.arr(); (a[0].f(), a[1].f(), a[2].f() as usize) }).collect(),
        shard_drop: d.get("prayer").get("shard_drop").f(),
        voucher_shards: d.get("prayer").get("voucher_shards").f(),
        arena_daily: d.get("arena").get("daily").arr().iter().map(|x| (x.arr()[0].f() as i64, x.arr()[1].f())).collect(),
        crops: d.get("crops").obj().iter().map(|(k, v)| (num(k), v.arr().iter().map(|x| (x.arr()[0].f() as i64, x.arr()[1].f())).collect())).collect(),
        standard_trees: d.get("standard_trees").arr().iter().map(|t| t.arr().iter().map(|x| {
            let x = x.arr();
            super::walk::TreeStep::parse(&x[0], &x[1], &x[2], |need| d.get("ranks").arr().iter().position(|r| r.get("sub").s() == need))
        }).collect()).collect(),
        home_rewards: d.get("home_rewards").arr().iter().map(|x| (x.arr()[0].f() as i64, x.arr()[1].f())).collect(),
        arena_goods: d.get("arena").get("goods").arr().iter().map(|x| { let a = x.arr(); (a[0].f() as i64, a[1].f(), a[2].f(), a[3].f() as u32) }).collect(),
        offers: home_rolls(d.get("dawnium_offers").arr().iter().map(|o| {
            let kind = o.get("kind").s().to_string();
            let item = o.get("item").f() as i64;
            let name = d.get("items").get(&item.to_string()).s();
            DawnOffer {
                item, count: o.get("count").f(),
                label: Box::leak(format!("{name} ({})", match kind.as_str() { "quick" => "quick buy", "merchant" => "merchant", "visit" => "home visit", _ => "daily shop" }).into_boxed_str()),
                price: if kind == "quick" { 0.0 } else { o.get("price").f() },
                chance: if kind == "quick" { 1.0 } else { o.get("chance").f() },
                ladder: if kind == "quick" { o.get("ladder").arr().iter().map(|x| (x.arr()[0].f(), x.arr()[1].f() as i64)).collect() } else { vec![] },
                daily: kind == "quick" && o.get("daily").b(),
                from: 0.0,
                weekly: if kind == "visit" { o.get("weekly").f() as usize } else { 0 },
                ranked: kind == "quick" && o.get("ranked").b(),
                level: if kind == "quick" { o.get("level").f() as u32 } else { 0 },
                map: if kind == "quick" { o.get("map").f() as i64 } else { 0 },
                kind,
            }
        }).collect()),
        promo_areas: d.get("promo_areas").obj().iter().map(|(k, v)| (num(k), v.arr().iter().map(|a| (a.arr()[0].f() as i64, a.arr()[1].f() as i64)).collect())).collect(),
        level_exp: nums(d.get("level_exp")),
        pet_exp: nums(d.get("pet_exp")),
        friend: d.get("friend").arr().iter().map(|x| (x.arr()[0].f(), x.arr()[1].s().to_string())).collect(),
        bed: d.get("bed").obj().iter().map(|(k, v)| (num(k) as u32, v.f())).collect(),
        ranks,
        era_start,
        upg: d.get("upg").obj().iter().map(|(k, v)| (num(k) as u32, amounts(v))).collect(),
        slot: d.get("slot").obj().iter().map(|(k, v)| (num(k) as u32, v.f())).collect(),
        items: d.get("items").obj().iter().map(|(k, v)| (num(k), v.s().to_string())).collect(),
        daily_login: d.get("daily_login").obj().iter().map(|(k, v)| (num(k) as u32, amounts(v))).collect(),
        maps: d.get("maps").arr().iter().map(|x| x.f() as i64).collect(),
        regions,
        region_index,
        unlock,
        visitors: {
            let v = d.get("home_visitors");
            let items = |k: &str| v.get(k).arr().iter().map(|x| (x.arr()[0].f() as i64, x.arr()[1].f())).collect::<Vec<_>>();
            Visitors { companion: items("companion"), received: items("received"), sent: items("sent"), received_cap: v.get("received_cap").f(), card: v.get("card").f() as i64 }
        },
        level_awards: {
            let items = |v: &crate::json::Json| v.arr().iter().map(|x| (x.arr()[0].f() as i64, x.arr()[1].f())).collect::<Vec<_>>();
            let own = d.get("level_achievements").arr().iter().map(|x| { let a = x.arr(); LevelAward { partner: None, level: a[0].f() as u32, step: a[1].f() as u32, times: a[2].f() as u32, items: items(&a[3]) } });
            let theirs = d.get("partner_achievements").arr().iter().map(|x| { let a = x.arr(); LevelAward { partner: Some(a[0].s().to_string()), level: a[1].f() as u32, step: 0, times: 1, items: items(&a[2]) } });
            own.chain(theirs).collect()
        },
        partner_rewards: d.get("partner_rewards").obj().iter().flat_map(|(name, v)| {
            let row = move |level: f64, map: f64, region: f64, player: f64, item: f64, count: f64| PartnerReward { name: name.to_string(), level: level as u32, map: map as i64, region: region as i64, player: player as u32, item: item as i64, count };
            let at = v.get("levels").arr().iter().map(move |x| { let a = x.arr(); row(a[0].f(), 0.0, 0.0, 0.0, a[1].f(), a[2].f()) });
            let told = v.get("story").arr().iter().map(move |x| { let a = x.arr(); row(a[0].f(), a[1].f(), a[2].f(), a[3].f(), a[4].f(), a[5].f()) });
            at.chain(told).collect::<Vec<_>>()
        }).collect(),
        pet_roll: { let p = d.get("pet_roll"); PetRoll { worth: std::array::from_fn(|q| p.get("rows").arr().iter().zip(p.get("shown").arr()).filter(|(r, _)| r.arr()[3].f() == q as f64)
            .map(|(r, x)| { let (pieces, merge) = (r.arr()[4].f(), r.arr()[6].f()); x.f() * if pieces > 0.0 { pieces / merge } else { 1.0 } }).sum()), item: p.get("item").f() as i64, level: p.get("level").f() as u32, every: (p.get("every").f() as u32).max(1),
            rows: p.get("rows").arr().iter().map(|x| { let a = x.arr(); PetRow { weight: a[0].f(), pity: [a[1].f() as u32, a[2].f() as u32], quality: a[3].f() as i32, pieces: a[4].f(), pool: a[5].f(), merge: a[6].f() } }).collect() } },
        companions,
        companion_curve,
        prizes,
        day1_partners: strs(d.get("day1_partners")),
        partner_stats: d.get("partner_stats").obj().iter().map(|(n, v)| (n.clone(), v.arr().iter().map(|x| x.bmap()).collect())).collect(),
        stages: d.get("stages").obj().iter().map(|(k, v)| (num(k), Stage {
            waves: v.get("waves").arr().iter().map(|w| w.arr().iter().map(|x| x.f() as i64).collect()).collect(),
            group: v.get("group").f() as i64, rounds: v.get("rounds").f(), add: v.get("add").f() })).collect(),
        groups: d.get("groups").obj().iter().map(|(k, v)| {
            let mut it = k.split('_');
            let key = (num(it.next().unwrap_or("")), num(it.next().unwrap_or("")));
            (key, Group { skills: v.get("skills").arr().iter().map(|x| x.f() as i64).collect(), pg: v.get("pg").f() as i64, factors: v.get("factors").bmap(), elm: v.get("elm").bmap() })
        }).collect(),
        skills: d.get("skills").obj().iter().map(|(k, v)| (num(k), MonSkill { fac: v.get("fac").bmap(), rp: v.get("rp").f() as i64, el: v.get("el").s().into() })).collect(),
        role: d.get("role").obj().iter().map(|(k, v)| {
            let (i, s) = k.split_once('|').unwrap_or(("0", ""));
            ((num(i), s.to_string()), v.f() as i64)
        }).collect(),
        curves,
        floats,
        gap_bands: d.get("gap").get("bands").obj().iter().map(|(k, v)| (num(k), v.arr().iter().map(|x| (x.arr()[0].f(), x.arr()[1].f(), x.arr()[2].f())).collect())).collect(),
        gap_upper: d.get("gap").get("upper").f(),
        dishes: d.get("dishes").get("list").arr().iter().map(|x| Dish { id: x.get("id").f() as i64, recipe: x.get("recipe").f() as i64,
            mats: x.get("mats").arr().iter().map(|a| (a.arr()[0].f() as i64, a.arr()[1].f())).collect(),
            props: x.get("props").obj().iter().map(|(k, v)| (k.clone(), v.f())).collect(),
            tiers: x.get("tiers").arr().iter().map(|a| (a.arr()[0].f() as u32, a.arr()[1].f())).collect() }).collect(),
        seasonings: d.get("dishes").get("season").arr().iter().map(|a| (a.arr()[0].f() as i64, a.arr()[1].f())).collect(),
        appearance_items: d.get("appearance_items").obj().iter().map(|(k, v)| (num(k), v.f())).collect(),
        gear_per_hour: d.get("gear_sources").get("per_hour").f(),
        gear_afk: d.get("gear_sources").get("afk").obj().iter().map(|(k, v)| (k.clone(), v.arr().iter()
            .map(|x| { let a = x.arr(); (a[0].f() as usize, drop_piece(&a[1]), a[2].f()) }).collect())).collect(),
        gear_dungeons: d.get("gear_sources").get("dungeons").arr().iter().map(|x| Dungeon { map: x.get("map").f() as i64,
            pieces: x.get("pieces").arr().iter().map(drop_piece).collect(),
            lines: x.get("lines").obj().iter().map(|(k, v)| (k.clone(), v.arr().iter().map(drop_piece).collect())).collect(), per_day: x.get("per_day").f(), ore: pairs(x.get("ore")), melt: pairs(x.get("melt")),
            rating: x.get("rating").f(), rank: x.get("rank").s().into(), runs: x.get("runs").f(), hold: x.get("hold").f(),
            level: x.get("level").f() as u32, days: x.get("days").f() as u32 }).collect(),
        drop_bless: d.get("drop_bless").obj().iter().map(|(k, v)| (k.clone(), v.arr().iter().map(|x| (x.arr()[0].f(), x.arr()[1].f())).collect())).collect(),
        gear_melt: d.get("gear_sources").get("melt").obj().iter().map(|(k, v)| (k.clone(), pairs(v))).collect(),
        rules: d.get("rules").clone(),
        starter: d.get("gear").get("starter").arr().iter().map(equip).collect(),
        route: d.get("gear").get("route").arr().iter().map(equip).collect(),
        tiers: d.get("gear").get("tiers").obj().iter().map(|(k, v)| (num(k), v.arr().iter().map(equip).collect())).collect(),
        line_gear: d.get("gear").get("lines").obj().iter().map(|(k, v)| (k.clone(), (v.get("starter").arr().iter().map(equip).collect(),
            v.get("route").arr().iter().map(equip).collect(),
            v.get("tiers").obj().iter().map(|(k, v)| (num(k), v.arr().iter().map(equip).collect())).collect()))).collect(),
        legacy: d.get("gear").get("legacy").arr().iter().map(equip).collect(),
        prof: d.get("prof").obj().iter().map(|(k, v)| (k.clone(), (v.get("level_prop").f() as i64, v.get("feature").bmap()))).collect(),
        chests: d.get("chests").obj().iter().map(|(k, v)| (num(k), Chest {
            give: v.get("give").obj().iter().map(|(i, n)| (num(i), n.f())).collect(),
            choose: v.get("choose").arr().iter().map(|o| o.obj().iter().map(|(i, n)| (num(i), n.f())).collect()).collect(),
            picks: v.get("picks").f() as u32 }))
            // a random gem is opened like a chest
            .chain(d.get("gems").get("pools").obj().iter().map(|(k, v)| (num(k), Chest { give: v.obj().iter().map(|(i, n)| (num(i), n.f())).collect(), choose: vec![], picks: 0 })))
            .collect(),
        island: d.get("island").arr().iter().map(|x| { let a = x.arr(); Offer { map: a[0].f() as i64, coin: a[1].f() as i64,
            unlock_spent: a[2].f(), item: a[3].f() as i64, count: a[4].f(), price: a[5].f(), stock: a[6].f() as u32 } }).collect(),
        lines: d.get("classes").get("lines").obj().iter().map(|(line, steps)| (line.clone(), steps.arr().iter().map(class_step).collect())).collect(),
        gate2: { let a = d.get("classes").get("gate2").arr(); (a[0].f() as u32, a[1].f() as u32) },
        gifts: d.get("gifts").arr().iter().map(|x| (x.arr()[0].f() as i64, x.arr()[1].f())).collect(),
        journals: d.get("journals").arr().iter().map(|x| (x.arr()[0].f() as i64, x.arr()[1].f())).collect(),
        vault: d.get("vault").obj().iter().map(|(k, v)| (k.to_string(), (v.arr()[0].f(), v.arr()[1].f(), v.arr()[2].f()))).collect(),
        market: d.get("market").get("items").arr().iter().map(|x| { let a = x.arr(); Trade { item: a[0].f() as i64, name: a[1].s().to_string(), kind: a[2].s().to_string(),
            std: a[3].f(), min: a[4].f(), max: a[5].f(), opens: a[6].f() as u32, rank_locked: a[7].f() > 0.0, fixed: a[8].f() > 0.0 } }).collect(),
        tax: d.get("market").get("tax").arr().iter().map(|x| { let a = x.arr(); (a[0].f(), a[1].f(), a[2].f(), a[3].f()) }).collect(),
        power_ach: d.get("power_ach").arr().iter().map(|x| (x.arr()[0].f(), x.arr()[1].arr().iter().map(|y| (y.arr()[0].f() as i64, y.arr()[1].f())).collect())).collect(),
        daily_events: d.get("daily_events").arr().iter().map(|x| (x.arr()[0].arr().iter().map(|p| (p.arr()[0].f() as i64, p.arr()[1].f() as i64)).collect(),
            x.arr()[1].arr().iter().map(|r| (r.arr()[0].s().into(), r.arr()[1].arr().iter().map(|p| (p.arr()[0].f() as u32, pairs(&p.arr()[1]))).collect())).collect())).collect(),
        demon_gates: d.get("demon").get("gates").arr().iter().map(|x| (x.arr()[0].f() as i64, x.arr()[1].f() as i64, x.arr()[2].s().into())).collect(),
        demon_layers: d.get("demon").get("layers").arr().iter().map(|x| (x.arr()[0].f() as usize, x.arr()[1].f(), pairs(&x.arr()[2]))).collect(),
        counter_ach: d.get("counter_achievements").arr().iter().map(|x| { let a = x.arr(); (a[0].s().into(), a[1].f(), a[2].f(), a[3].f(), a[4].arr().iter().map(|y| (y.arr()[0].f() as i64, y.arr()[1].f())).collect()) }).collect(),
        sand_ach: d.get("sand_ach").arr().iter().map(|x| (x.arr()[0].f(), x.arr()[1].arr().iter().map(|y| (y.arr()[0].f() as i64, y.arr()[1].f())).collect())).collect(),
        carts: { let t = crate::json::parse(include_str!("../../../data/planner_tables.json"));
            (3..10).map(|i| t.get("carts").get(&i.to_string()).arr().iter().map(|x| { let a = x.arr();
                (a[0].f() as u32, a[1].f(), a[2].f(), a[3].f(), a[4].f()) }).collect()).collect() },
        suits: d.get("suits").obj().iter().map(|(k, v)| (k.parse().unwrap_or(0), v.arr().iter().map(|x| x.f() as i64).collect())).collect(),
        suit_stats: crate::json::parse(include_str!("../../../data/equip_suits.json")).arr().iter()
            .map(|r| (r.get("suit_id").f() as i64, (r.get("stats2").bmap(), r.get("stats4").bmap()))).collect(),
        resonance: d.get("resonance").arr().iter().map(|x| (x.arr()[0].f() as usize, x.arr()[1].f() as u32, x.arr()[2].bmap())).collect(),
        kit: d.get("kit").arr().iter().map(|k| KitSkill { id: k.get("id").f() as i64, el: k.get("el").s().into(), start_rank: k.get("start_rank").f() as i64,
            fac: k.get("fac").bmap(), rp: k.get("rp").f() as i64, n_hits: k.get("n_hits").f() as usize, area: k.get("area").f(), each: k.get("each").b() }).collect(),
        rating,
        badges_per_draw: amounts(rl.get("badges_per_draw")).into_iter().collect(),
        odds: rl.get("odds").obj().iter().map(|(k, v)| (k.clone(), v.obj().iter().map(|(q, p)| (q.clone(), p.f())).collect())).collect(),
        pools: rl.get("pools").arr().iter().map(|p| Pool { map: p.get("map_id").f() as i64,
            q_counts: p.get("q_counts").obj().iter().map(|(k, v)| (k.clone(), v.f())).collect(), s_counts: p.get("s_counts").fmap() }).collect(),
        level_costs: rl.get("level_costs").arr().iter().map(|x| (x.arr()[0].f() as u32, amounts(&x.arr()[1]))).collect(),
        prop_share: rl.get("prop_share").fmap(),
        commissions: d.get("commissions").arr().iter().map(|c| Commission { map: c.get("map").f() as i64, weight: c.get("weight").f(), partners: c.get("partners").arr().iter().map(|x| { let a = x.arr(); (a[0].s().to_string(), a[1].f()) }).collect(), affinity: c.get("affinity").f(),
            items: c.get("items").arr().iter().map(|x| (x.arr()[0].f() as i64, x.arr()[1].f())).collect() }).collect(),
        appearance_exp: nums(ap.get("exp")),
        appearance_attr: ap.get("attr").arr().iter().map(|x| x.bmap()).collect(),
        class_lv: points(ass.get("class_lv")),
        affinity: points(ass.get("affinity")),
        tr: table_rules(d.get("table_rules")),
        quality: ass.get("quality").obj().iter().map(|(k, v)| (k.clone(), (v.arr()[0].f(), v.arr()[1].f(), v.arr()[2].f()))).collect(),
        s_rank: ass.get("s_rank").b(),
        refine: { let r = d.get("refine"); Refine { costs: nums(r.get("costs")), first_season: r.get("first_season").f() as u32,
            ranges: r.get("ranges").obj().iter().map(|(q, v)| (q.clone(), (v.arr()[0].f(), v.arr()[1].f()))).collect() } },
        trade_tax: d.get("trade_tax").arr().iter().map(|x| { let a = x.arr(); (a[0].s().to_string(), a[1].f() as i64, a[2].f(), a[3].f(), a[4].f() / 100.0, a[5].f() / 100.0) }).collect(),
        guild_boss_daily: {
            let gb = d.get("guild_boss");
            let fights = gb.get("daily_fights").f();
            let mut m: std::collections::BTreeMap<i64, f64> = Default::default();
            if fights > 0.0 {
                for key in ["join", "kill"] {
                    for x in gb.get(key).arr() {
                        let a = x.arr();
                        *m.entry(a[0].f() as i64).or_insert(0.0) += a[1].f() * fights;
                    }
                }
            }
            m.into_iter().collect()
        },
        timed_mail: d.get("timed_mail").arr().iter().filter_map(|x| {
            let a = x.arr();
            let raw_day = a[1].f();
            if raw_day <= 0.0 { return None; }
            let day = raw_day as u32;
            let items = pairs(&a[2]);
            if items.is_empty() { None } else { Some((day, items)) }
        }).collect(),
        astral_ladder: d.get("astral_ladder").arr().iter().map(|x| {
            let a = x.arr();
            (a[0].f() as u32, a[1].f(), a[2].obj().iter().map(|(k, v)| (k.clone(), v.f())).collect())
        }).collect(),
        legion_library: d.get("legion_library").arr().iter().map(|x| {
            let a = x.arr();
            (a[0].f() as i64, a[1].f() as u32, a[3].obj().iter().map(|(k, v)| (k.clone(), v.f())).collect())
        }).collect(),
        guild_map: guild_map(d.get("guild_map")),
        cabinet: d.get("cabinet").obj().iter().map(|(rank, c)| (rank.clone(), Cabinet {
            grades: c.get("grades").arr().iter().map(|g| { let g = g.arr(); (g[0].f(), g[1].s().to_string(), g[2].f()) }).collect(),
            score: c.get("score").arr().iter().fold(HashMap::new(), |mut out: HashMap<String, std::collections::BTreeMap<i64, f64>>, x| {
                for (q, v) in x.arr()[1].obj() { out.entry(q.clone()).or_default().insert(x.arr()[0].f() as i64, v.f()); }
                out
            }),
        })).collect(),
    }
}

impl Model {
    /// The Bed's gear for a class at a rank (TbRewardRuleInfo 11100: every class has its own chances).
    /// Starter gear, first route gear and tier gear of a class line.
    pub fn starter_of(&self, line: &str) -> &[Equip] { self.line_gear.get(line).map_or(&self.starter, |x| &x.0) }
    pub fn route_of(&self, line: &str) -> &[Equip] { self.line_gear.get(line).map_or(&self.route, |x| &x.1) }
    pub fn tier_of(&self, line: &str, curve: i64) -> &[Equip] { self.line_gear.get(line).map_or(&self.tiers, |x| &x.2).get(&curve).unwrap() }
    pub fn bed_gear(&self, class: &str, sub: &str) -> Option<&Vec<(usize, GearDrop, f64)>> { self.gear_afk.get(&format!("{class}|{sub}")) }
    /// Furthest player level present in the exported TbLevelExp table.
    pub fn max_lv(&self) -> usize { self.level_exp.len().saturating_sub(1) }
    /// End day of the furthest era whose level cap fits inside `max_lv()`.
    pub fn max_day(&self) -> u32 {
        let cap = self.max_lv() as u32;
        let next_start = self.ranks.iter().find(|r| r.level_limit > cap).and_then(|r| {
            let base = r.sub.split('_').next().unwrap_or(&r.sub);
            let key = if self.era_start.contains_key(base) { base } else { base.trim_end_matches(|c: char| c.is_ascii_digit()) };
            self.era_start.get(key).copied()
        });
        next_start.map(|d| d.saturating_sub(1)).unwrap_or_else(|| self.era_start.values().copied().max().unwrap_or(1))
    }
    /// Raw curve value (level_props value_raw).
    pub fn raw(&self, cid: i64, lv: i64, prop: &str) -> f64 {
        self.row(cid, lv).and_then(|r| r.get(prop)).copied().unwrap_or(0.0)
    }
    pub fn row(&self, cid: i64, lv: i64) -> Option<&Stats> {
        if lv < 0 { return None; }
        self.curves.get(&cid).and_then(|c| c.get(lv as usize))
    }
    pub fn scaled(&self, prop: &str, raw: f64) -> f64 { if self.floats.contains(prop) { raw / 10000.0 } else { raw } }
    /// battle_sim.curve: the row with Float props divided by 10000.
    pub fn curve(&self, cid: i64, lv: i64) -> Stats {
        self.row(cid, lv).map(|r| r.iter().map(|(p, v)| (p.clone(), self.scaled(p, *v))).collect()).unwrap_or_default()
    }
}

/// The home visit offers share one roll per home: each takes its chance's stretch of it.
fn home_rolls(mut offers: Vec<DawnOffer>) -> Vec<DawnOffer> {
    let mut from = 0.0;
    for o in offers.iter_mut().filter(|o| o.kind == "visit") {
        o.from = from;
        from += o.chance;
    }
    offers
}

/// Blessing cards: what a day's companion card, a player's card received and a card sent pay (expected), the most
/// players' cards rewarded in a day, and the card's item.
pub struct Visitors {
    pub companion: Vec<(i64, f64)>,
    pub received: Vec<(i64, f64)>,
    pub sent: Vec<(i64, f64)>,
    pub received_cap: f64,
    pub card: i64,
}
