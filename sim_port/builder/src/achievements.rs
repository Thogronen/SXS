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
