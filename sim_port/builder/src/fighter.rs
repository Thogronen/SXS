//! Account to fighter (notes\ue_account.md): the game's stat sources, one at a time, from a profile written by
//! scripts\capture_account.py. Each source gives its props and its Power, both computed the way the game's prop chunks
//! do (decompiled PlayerPropContext, *PropChunck.cs, BattleFormulaHandler). Nothing here is typed in by hand: a source
//! that is not built yet is listed as missing, never estimated.
use crate::val::Val;
use crate::world::{subranks, World};
use std::collections::BTreeMap;

/// Raw table units: a Float prop counts in 1/10000.
pub type Props = BTreeMap<String, i64>;

fn add(dest: &mut Props, other: &Props) {
    for (k, v) in other {
        *dest.entry(k.clone()).or_insert(0) += v;
    }
}

struct Cfg {
    score: f64,
    float: bool,
    sort: String,
    score_base: Vec<String>,
    level_group: i64,
}

/// What the BaseRate / BasePercent / Advanced / NonBasePercent props multiply (CommonCombatRatingRefData).
struct Ref {
    pure: Props,
    raised: Props,
    non_base: Props,
}

struct Rating<'a> {
    w: &'a World,
    cfg: std::rc::Rc<BTreeMap<String, Cfg>>,
    level: i64,
    sub: String,
}

impl Rating<'_> {
    fn new(w: &World, level: i64, sub: String) -> Rating<'_> {
        let cfg: BTreeMap<String, Cfg> = w.d.t("TbPropCfgInfo").rows.iter().map(|r| {
            (r.get("PropType").s().to_string(), Cfg {
                score: r.get("Score").f(),
                float: r.get("Float").truthy(),
                sort: r.get("CombatRatingSort").s().to_string(),
                score_base: r.get("ScoreBase").arr().iter().map(|v| v.s().to_string()).collect(),
                level_group: r.get("ScoreLevelGroupId").i(),
            })
        }).collect();
        Rating { w, cfg: std::rc::Rc::new(cfg), level, sub }
    }

    fn of_sort(&self, props: &Props, sort: &str) -> Props {
        props.iter().filter(|(k, _)| self.cfg.get(*k).is_some_and(|c| c.sort == sort)).map(|(k, v)| (k.clone(), *v)).collect()
    }

    /// CalcCombatRatingByProps.
    fn by_props(&self, props: &Props, base: &Props, only: Option<&[String]>) -> i64 {
        let mut total = 0;
        for (p, raw) in props {
            if only.is_some_and(|o| !o.contains(p)) {
                continue;
            }
            let Some(c) = self.cfg.get(p) else { continue };
            let v = if c.float { *raw as f64 / 10000.0 } else { *raw as f64 };
            let mut one = if c.score_base.is_empty() {
                (c.score * v) as i64
            } else {
                (c.score * v * self.by_props(base, &Props::new(), Some(&c.score_base)) as f64) as i64
            };
            if c.level_group > 0 {
                let t = self.w.d.t("TbScoreLevelGroupInfo");
                let row = t.rows.iter().find(|r| r.get("ID").i() == c.level_group && r.get("SubRank").s() == self.sub);
                if let Some(row) = row {
                    let nums = self.w.level_numbers(row.get("LevelNumberID").i());
                    let n = nums.arr()[(self.level.max(0) as usize).min(nums.arr().len() - 1)].f();
                    one = (one as f32 * n as f32) as i64;
                }
            }
            total += one;
        }
        total
    }

    /// CalcCombatRatingCommon.
    fn common(&self, props: &Props, r: &Ref) -> i64 {
        let none = Props::new();
        [("Base", &none), ("NonBase", &none), ("BaseRate", &r.pure), ("BasePercent", &r.raised), ("Advanced", &r.raised), ("NonBasePercent", &r.non_base)]
            .iter()
            .map(|(sort, base)| self.by_props(&self.of_sort(props, sort), base, None))
            .sum()
    }

    /// HandlePropRate: Base*Rate raises its Base stat.
    fn raise(&self, props: &mut Props) {
        for stat in ["BaseMaxHp", "BaseAttack", "BaseDefence", "BaseSpeed"] {
            let rate = props.get(&format!("{stat}Rate")).copied().unwrap_or(0);
            if rate != 0 {
                let v = props.get(stat).copied().unwrap_or(0);
                props.insert(stat.to_string(), v + (v as f64 * (rate as f64 / 10000.0)) as i64);
            }
        }
    }
}

/// Ability trees for an account that holds no Fantomon of its own yet (the plan from day 1).
/// A: it keeps one basic Fantomon per material (Fresh Essence, Magic Wool, Brown Egg); the order within a tree is
/// taken at level 100 without the percent stats' reference values.
pub fn standard_trees(w: &World) -> Val {
    let t = Tables { w };
    let rating = Rating::new(w, 100, "Silver3".to_string());
    let r = Ref { pure: Props::new(), raised: Props::new(), non_base: Props::new() };
    Val::Arr([1602i64, 1600, 1601].iter().map(|class| {
        let pet = crate::val::parse(&format!("{{\"ClassId\":{class},\"Level\":100,\"PotentialLevel\":0,\"Ability\":[]}}"));
        crate::val::parse(&format!("{{{}}}", t.pet_tree(&pet, "0", &rating, &r))).get("steps").clone()
    }).collect())
}

struct Tables<'a> {
    w: &'a World,
}

impl Tables<'_> {
    fn curve(&self, id: i64, level: i64) -> Props {
        self.w.curves.row(id, level).iter().map(|(p, v)| (p.to_string(), *v)).collect()
    }

    fn setting(&self, name: &str) -> Val {
        self.w.d.t("TbGameSettings").rows[0].get(name).clone()
    }

    /// RolePropGroupInfo.GetProps.
    fn role_group(&self, id: i64, sub: &str, level: i64) -> Props {
        let t = self.w.d.t("TbRolePropGroupInfo");
        let Some(row) = t.rows.iter().find(|r| r.get("ID").i() == id && r.get("SubRank").s() == sub) else { return Props::new() };
        let mut out = self.curve(row.get("LevelPropID").i(), level);
        add(&mut out, &self.curve(row.get("ExtraLevelPropID").i(), level));
        out
    }
}

fn pairs(v: &Val) -> Props {
    v.obj().iter().map(|(k, v)| (k.clone(), v.i())).collect()
}

impl Tables<'_> {
    /// TbEquipResonanceInfo: each row adds its Effect; the activated level holds them all.
    fn resonance(&self, account: &Val) -> Props {
        let level = account.get("resonance").i();
        let mut out = Props::new();
        for r in self.w.d.t("TbEquipResonanceInfo").rows.iter().filter(|r| r.get("Level").i() <= level) {
            add(&mut out, &pairs(r.get("Effect")));
        }
        out
    }

    /// CalcCookingPropValue: each use counts at the efficiency of its step.
    fn dishes(&self, account: &Val) -> Props {
        let mut out = Props::new();
        let steps = self.w.d.t("TbCookingPropEffectFullInfo");
        for d in account.get("dishes").arr() {
            let id = d.get("Id").i();
            let info = self.w.d.t("TbCookingInfo").one("Id", id).get("EffectInfos").get("Prop").clone();
            if info.is_null() {
                continue;
            }
            let rank = self.w.d.t("TbItemInfo").one("ClassId", id).get("Rank").i();
            let curve = self.curve(info.get("PropId").i(), rank);
            let used = d.get("UseTimes").i();
            for prop in info.get("PropTypes").arr() {
                let base = curve.get(prop.s()).copied().unwrap_or(0);
                let mut sum = 0;
                for step in steps.rows.iter().filter(|r| r.get("CookingId").i() == id) {
                    let (start, end) = (step.get("StartCount").i(), step.get("EndCount").i());
                    let count = if end > 0 && used > end { end - start + 1 } else if used < start { 0 } else { used - start + 1 };
                    if count <= 0 {
                        break;
                    }
                    sum += (base as f32 * (step.get("Efficiency").i() as f32 / 10000.0)) as i64 * count;
                }
                *out.entry(prop.s().to_string()).or_insert(0) += sum;
            }
        }
        out
    }

    /// GetPlayerAppearanceProp: every TbAppearancePropInfo row up to the level. (Honor titles: no row has a stat.)
    fn visage(&self, account: &Val) -> Props {
        let level = account.get("visage_level").i();
        let mut out = Props::new();
        for r in self.w.d.t("TbAppearancePropInfo").rows.iter().filter(|r| (1..=level).contains(&r.get("Level").i())) {
            add(&mut out, &pairs(r.get("Attribuate")));
        }
        out
    }

    /// CalcExtraPropValue: curve value x count.
    fn extra(&self, account: &Val) -> Props {
        let mut out = Props::new();
        for e in account.get("extra_stats").arr() {
            let prop = e.get("PropType").s();
            let v = self.curve(e.get("PropId").i(), e.get("Level").i()).get(prop).copied().unwrap_or(0);
            *out.entry(prop.to_string()).or_insert(0) += v * e.get("Count").i();
        }
        out
    }

    /// CalcNpcFriendshipProps. The relic bonus on top (NpcFriendshipAdditionPropDict) comes with the relic source.
    fn friendship(&self, account: &Val) -> Props {
        let npcs = self.w.d.t("TbNpcInfo");
        let mut out = Props::new();
        for n in account.get("companions").arr() {
            let row = npcs.one("Id", n.get("NpcClassId").i());
            if !row.is_null() {
                add(&mut out, &self.curve(row.get("LevelPropId").i(), n.get("FriendShipLevel").i()));
            }
        }
        out
    }
}

impl Tables<'_> {
    fn value(&self, curve: i64, level: i64, prop: &str) -> i64 {
        self.curve(curve, level).get(prop).copied().unwrap_or(0)
    }

    /// CalcEquipProps for one worn piece: main stat, side stat and the extra lines. The second value names what on the
    /// piece is not built (blessing, gems, set, special lines), so a piece that has them is never silently short.
    fn equip(&self, g: &Val, player_level: i64) -> (Props, Vec<&'static str>) {
        let info = self.w.d.t("TbEquipInfo").one("ClassId", g.get("item").i()).clone();
        let p = g.get("params");
        let upgrade = g.get("UpgradeLevel").i();
        let lv = p.get("Level").i();
        let level = player_level.clamp(lv, lv + info.get("LevelExtension").i());
        let mut out = Props::new();
        for (prop, base, up, rank) in [
            (info.get("MainPropType").s(), "MainPropId", "MainUpgradePropId", "MainRankPropId"),
            (p.get("SecPropType").s(), "SecPropId", "SecUpgradePropId", "SecRankPropId"),
        ] {
            let v = self.value(info.get(base).i(), level, prop) as f64;
            let up = self.value(info.get(up).i(), upgrade, prop) as f64 / 10000.0;
            let rank = self.value(info.get(rank).i(), level, prop) as f64 / 10000.0;
            *out.entry(prop.to_string()).or_insert(0) += (v * (1.0 + up) * (1.0 + rank)) as i64;
        }
        let mut missing = Vec::new();
        for line in p.get("OtherProps").arr() {
            let entry = line.at(1);
            // GetEquipTermProps: a special line that gives stats adds its table group as it stands (a blessing would
            // scale it; flagged below). k2 is the line's PropId in the decoded record. Skill lines are not built.
            if entry.at(0).s() == "EquipSpecialPropValue" {
                let t = self.w.d.t("TbEquipAttributesPropsInfo");
                let group = t.one("Id", entry.at(1).get("k2").i()).get("Props").at(entry.at(1).get("PropGroupIndex").i() as usize);
                if !group.is_null() {
                    add(&mut out, &pairs(group));
                    continue;
                }
            }
            if entry.at(0).s() != "EquipNormalPropValue" {
                missing.push("special gear lines");
                continue;
            }
            let prop = entry.at(1).get("PropType").s();
            let v = self.value(info.get("OtherPropId").i(), level, prop) as f64 * entry.at(1).get("PropFactor").f();
            *out.entry(prop.to_string()).or_insert(0) += v as i64;
        }
        if p.get("BlessLevel").i() > 0 {
            missing.push("gear blessing");
        }
        if p.get("EquipSuitId").i() != 0 {
            missing.push("gear sets");
        }
        if !g.get("InlayGems").arr().is_empty() {
            missing.push("gems");
        }
        (out, missing)
    }
}

impl Tables<'_> {
    /// CalcTreasureProps over every active relic. A slotted relic has its slot's level and gets the slot bonus; the
    /// others take their element's share level. The second value names what is not built (slot blessing).
    fn relics(&self, account: &Val) -> (Props, Option<&'static str>) {
        let settings = &self.w.d.t("TbGameSettings").rows[0];
        let rate = settings.get("TreasureSlotPropAddRate").f() as f32;
        let season = account.get("relic_slots").get("SeasonId").i().max(0).to_string();
        let mut shares = BTreeMap::new();
        let mut slots = BTreeMap::new();
        let mut missing = None;
        for element in account.get("relic_slots").get("TreasureSlotDataDict").arr() {
            let e = element.at(1);
            shares.insert(element.at(0).i(), e.get("BaseShareLevel").i());
            for slot in e.get("TreasureSlots").arr() {
                let slot = slot.at(1);
                if slot.get("BlessLevel").i() > 0 {
                    missing = Some("relic blessing");
                }
                slots.insert(slot.get("TreasureClassId").i(), slot.get("BaseLevel").i());
            }
        }
        let mut out = Props::new();
        let infos = self.w.d.t("TbTreasureInfo");
        for (id, relic) in account.get("relics").obj() {
            if !relic.get("Active").truthy() {
                continue;
            }
            let id: i64 = id.parse().expect("relic id");
            let info = infos.one("ClassId", id);
            let slotted = slots.get(&id).copied();
            let level = slotted.unwrap_or_else(|| {
                let element = self.w.d.t("TbItemInfo").one("ClassId", id).get("ElementType").clone();
                shares.get(&element_index(element.s())).copied().unwrap_or(0)
            });
            let steps = info.get("RawEffect").get("LevelHitCount").arr();
            let max_hits = match steps.len() {
                0 => info.get("RawEffect").get("MaxHitCount").i().max(1),
                n if (level as usize) < n => steps[(level - 1).max(0) as usize].i(),
                n => steps[n - 1].i(),
            };
            let hits = relic.get("HitCount").i().min(max_hits);
            let star = self.curve(info.get("StarScalePropId").i(), relic.get("Star").i());
            let curve = self.curve(info.get("LevelPropId").get(&season).i(), level);
            let effect: Vec<&str> = info.get("EffectPropTypes").arr().iter().map(|v| v.s()).collect();
            for list in ["StarPropTypes", "LevelPropTypes"] {
                for prop in info.get(list).arr() {
                    let prop = prop.s();
                    let mut v = curve.get(prop).copied().unwrap_or(0);
                    if let Some(scale) = star.get(prop) {
                        v = (v as f64 * (*scale as f64 / 10000.0)) as i64;
                    }
                    if effect.contains(&prop) {
                        v = (v / max_hits).max(1) * hits;
                    }
                    if slotted.is_some() {
                        v += (v as f32 * rate) as i64;
                    }
                    *out.entry(prop.to_string()).or_insert(0) += v;
                }
            }
        }
        (out, missing)
    }
}

impl Tables<'_> {
    /// Owned relic sets: a tier pays once every relic of the set is active (and at three stars, or fully starred).
    fn relic_sets(&self, account: &Val) -> Props {
        let owned: Vec<i64> = account.get("relic_suits").arr().iter().map(|v| v.i()).collect();
        let infos = self.w.d.t("TbTreasureInfo");
        let relics = account.get("relics").obj();
        let mut out = Props::new();
        for set in self.w.d.t("TbTreasureSuitInfo").rows.iter().filter(|r| owned.contains(&r.get("ClassId").i())) {
            let members = set.get("Treasures").arr();
            let stars: Vec<(i64, i64)> = members.iter().filter_map(|m| {
                let id = m.i().to_string();
                let (_, relic) = relics.iter().find(|(k, _)| *k == id)?;
                relic.get("Active").truthy().then(|| (relic.get("Star").i(), infos.one("ClassId", m.i()).get("StarMax").i()))
            }).collect();
            if stars.len() != members.len() {
                continue;
            }
            // Props and PropTypes are read in step (TreasureSuitInfoParser.processInfo)
            for (n, (tier, curve)) in set.get("Props").obj().iter().enumerate() {
                let on = match tier.as_str() {
                    "FullCollected" => true,
                    "FullThreeStar" => stars.iter().all(|s| s.0 >= 3),
                    _ => stars.iter().all(|s| s.0 >= s.1),
                };
                if on {
                    let row = self.curve(curve.i(), 0);
                    for prop in set.get("PropTypes").at(n).arr() {
                        *out.entry(prop.s().to_string()).or_insert(0) += row.get(prop.s()).copied().unwrap_or(0);
                    }
                }
            }
        }
        out
    }
}

/// HandleSystemPercentProps, then TurnBaseProps.
fn percents(out: &mut Props) {
    for stat in ["Attack", "Defence", "MaxHp", "Speed"] {
        if let Some(rate) = out.get(&format!("System{stat}Percent")).copied().filter(|r| *r != 0) {
            let v = out.get(stat).copied().unwrap_or(0);
            out.insert(stat.to_string(), (v as f64 * (1.0 + rate as f64 / 10000.0)) as i64);
            out.remove(&format!("System{stat}Percent"));
        }
    }
    for stat in ["MaxHp", "Attack", "Defence", "Speed"] {
        if let Some(v) = out.remove(&format!("Base{stat}")) {
            *out.entry(stat.to_string()).or_insert(0) += v;
        }
    }
}

impl Tables<'_> {
    /// What the planner needs to level one held Fantomon's ability tree: the stats its activated nodes give now (before
    /// the percent lines and the slot factor), the share its potential adds, and every node level still to buy, in an
    /// order that opens the tree (a node opens when every node leading to it is full; page N+1 when the node that
    /// names it is full). Among open nodes the best Power per material comes first.
    fn pet_tree(&self, pet: &Val, season: &str, rating: &Rating, r: &Ref) -> String {
        let class = pet.get("ClassId").i();
        let pet_table = self.w.d.t("TbPetInfo");
        let info = pet_table.one("ClassId", class);
        let (ability, level) = (info.get("AbilityId").i(), pet.get("Level").i());
        let curve = info.get("LevelPropId").get(season).i();
        let factors = self.w.d.t("TbPetAbilityPropScaleFactorInfo");
        // (node, level) -> (stats at that level, materials to reach it)
        let mut rows: BTreeMap<(i64, i64), (Props, Vec<(i64, i64)>)> = BTreeMap::new();
        for row in self.w.d.t("TbPetAbilityPropInfo").rows.iter().filter(|x| x.get("ClassId").i() == ability) {
            let lv = row.get("NodeLevel").i();
            let scale = factors.one("ClassId", row.get("PropScaleFactorId").i()).get("ScaleFactors");
            let stats: Props = self.curve(row.get("PropId").i(), lv).into_iter()
                .map(|(p, v)| { let v = ((1.0 + scale.get(&p).i() as f64 / 10000.0) * v as f64) as i64; (p, v) }).collect();
            let cost = row.get("CostItemList").arr().chunks(2).map(|c| (c[0].i(), c[1].i())).collect();
            rows.insert((row.get("NodeId").i(), lv), (stats, cost));
        }
        let (mut next, mut prev, mut page, mut gate, mut opens) = (BTreeMap::new(), BTreeMap::new(), BTreeMap::new(), BTreeMap::new(), BTreeMap::new());
        for n in self.w.d.t("TbPetAbilityInfo").rows.iter().filter(|x| x.get("ClassId").i() == ability) {
            let id = n.get("NodeId").i();
            let to: Vec<i64> = n.get("NextNodes").arr().iter().map(|v| v.i()).collect();
            for t in &to { prev.entry(*t).or_insert_with(Vec::new).push(id); }
            next.insert(id, to);
            page.insert(id, n.get("PageCode").i());
            if n.get("UnlockPage").i() > 0 { opens.insert(n.get("UnlockPage").i(), id); }
            let cond = n.get("UnlockCondition");
            if cond.has("SubRank") { gate.insert(n.get("PageCode").i(), cond.get("SubRank").s().to_string()); }
        }
        let mut have: BTreeMap<i64, i64> = pet.get("Ability").arr().iter().map(|x| (x.at(0).i(), x.at(1).i())).collect();
        let top = |id: i64| rows.range((id, 0)..(id + 1, 0)).map(|(k, _)| k.1).max().unwrap_or(0);
        let tops: BTreeMap<i64, i64> = next.keys().map(|id| (*id, top(*id))).collect();
        let at = |id: i64, lv: i64| rows.get(&(id, lv)).map(|x| x.0.clone()).unwrap_or_default();
        let mut tree = Props::new();
        for (id, lv) in &have { add(&mut tree, &at(*id, *lv)); }
        let base = self.curve(curve, level);
        let worth = |tree: &Props| {
            let mut x = base.clone();
            add(&mut x, tree);
            percents(&mut x);
            rating.common(&x, r)
        };
        // materials in first-tier units (four of one tier merge into one of the next)
        let units = |cost: &[(i64, i64)]| cost.iter().map(|(i, n)| n * 4i64.pow((i % 10) as u32)).sum::<i64>().max(1);
        // the gain of completing a node, and the tree after it
        let complete = |tree: &Props, id: i64, from: i64| {
            let mut after = tree.clone();
            for (p, v) in at(id, from) { *after.entry(p).or_insert(0) -= v; }
            add(&mut after, &at(id, tops[&id]));
            let cost: i64 = (from + 1..=tops[&id]).filter_map(|l| rows.get(&(id, l))).map(|x| units(&x.1)).sum();
            (after, cost.max(1))
        };
        let mut steps = Vec::new();
        loop {
            let full = |id: &i64, have: &BTreeMap<i64, i64>| have.get(id).copied().unwrap_or(0) >= tops[id];
            let open = next.keys().filter(|id| !full(id, &have) && tops[*id] > 0).filter(|id| {
                prev.get(*id).is_none_or(|v| v.iter().all(|p| full(p, &have))) && (page[*id] == 1 || opens.get(&page[*id]).is_some_and(|u| full(u, &have)))
            });
            let mut best: Option<(f64, i64)> = None;
            for &id in open {
                let from = have.get(&id).copied().unwrap_or(0);
                let was = worth(&tree);
                let (after, cost) = complete(&tree, id, from);
                let mut score = (worth(&after) - was) as f64 / cost as f64;
                // a poor node that leads to a strong one counts with it
                for &child in &next[&id] {
                    if tops.get(&child).copied().unwrap_or(0) == 0 { continue; }
                    let (then, more) = complete(&after, child, 0);
                    score = score.max((worth(&then) - was) as f64 / (cost + more) as f64);
                }
                if best.is_none_or(|b| score > b.0) { best = Some((score, id)); }
            }
            let Some((_, id)) = best else { break };
            let need = gate.range(..=page[&id]).next_back().map_or(String::new(), |g| g.1.clone());
            for lv in have.get(&id).copied().unwrap_or(0) + 1..=tops[&id] {
                let Some((stats, cost)) = rows.get(&(id, lv)) else { continue };
                let mut delta = stats.clone();
                for (p, v) in at(id, lv - 1) { *delta.entry(p).or_insert(0) -= v; }
                delta.retain(|_, v| *v != 0);
                let d: Vec<String> = delta.iter().map(|(k, v)| format!("\"{k}\":{v}")).collect();
                let c: Vec<String> = cost.iter().map(|(i, n)| format!("{i},{n}")).collect();
                steps.push(format!("[\"{need}\",[{}],{{{}}}]", c.join(","), d.join(",")));
            }
            have.insert(id, tops[&id]);
            add(&mut tree, &at(id, tops[&id]));
            // the levels it already had were counted in the tree before
            if let Some(&was) = pet.get("Ability").arr().iter().find(|x| x.at(0).i() == id).map(|x| x.at(1).i()).as_ref() {
                for (p, v) in at(id, was) { *tree.entry(p).or_insert(0) -= v; }
            }
        }
        let mut now = Props::new();
        for x in pet.get("Ability").arr() { add(&mut now, &at(x.at(0).i(), x.at(1).i())); }
        let quality = self.w.d.t("TbItemInfo").one("ClassId", class).get("Quality").s().to_string();
        let potential = self.w.d.t("TbPetPotentialInfo").rows.iter()
            .find(|x| x.get("Quality").s() == quality && x.get("Level").i() == pet.get("PotentialLevel").i())
            .map_or(0.0, |x| x.get("PropValue").i() as f64 / 10000.0);
        let t: Vec<String> = now.iter().map(|(k, v)| format!("\"{k}\":{v}")).collect();
        format!("\"potential\":{potential},\"tree\":{{{}}},\"steps\":[{}]", t.join(","), steps.join(","))
    }

    /// CalculatePetPropsAsOrnament: what one Fantomon gives its owner. Level above the rank's base limit would add the
    /// bless factor; none of this is reached before level 100.
    fn pet(&self, pet: &Val, season: &str) -> Props {
        let class = pet.get("ClassId").i();
        let pet_table = self.w.d.t("TbPetInfo");
        let info = pet_table.one("ClassId", class);
        let mut out = self.curve(info.get("LevelPropId").get(season).i(), pet.get("Level").i());
        let ability = info.get("AbilityId").i();
        let nodes = self.w.d.t("TbPetAbilityPropInfo");
        for node in pet.get("Ability").arr() {
            let Some(row) = nodes.rows.iter().find(|r| r.get("ClassId").i() == ability && r.get("NodeId").i() == node.at(0).i() && r.get("NodeLevel").i() == node.at(1).i()) else { continue };
            let factors = self.w.d.t("TbPetAbilityPropScaleFactorInfo");
            let scale = factors.one("ClassId", row.get("PropScaleFactorId").i()).get("ScaleFactors");
            for (prop, v) in self.curve(row.get("PropId").i(), row.get("NodeLevel").i()) {
                let v = ((1.0 + scale.get(&prop).i() as f64 / 10000.0) * v as f64) as i64;
                *out.entry(prop).or_insert(0) += v;
            }
        }
        percents(&mut out);
        // ConvertPropsByPetSlot
        let settings = self.setting("PetSetting");
        let slot = pet.get("SlotIndex").i();
        let formation = settings.get("PetFormationPropChangeFactor").arr();
        let mut factor = if slot >= 0 && (slot as usize) < formation.len() { formation[slot as usize].f() } else { settings.get("PetIdlePropChangeFactor").f() } as f32 as f64;
        let quality = self.w.d.t("TbItemInfo").one("ClassId", class).get("Quality").s().to_string();
        let potential = pet.get("PotentialLevel").i();
        if let Some(row) = self.w.d.t("TbPetPotentialInfo").rows.iter().find(|r| r.get("Quality").s() == quality && r.get("Level").i() == potential) {
            factor += row.get("PropValue").i() as f64 / 10000.0;
        }
        for v in out.values_mut() {
            *v = (*v as f64 * factor) as i64;
        }
        out
    }

    /// GetPetSkillRank: the upgraded rank, else the first rank of the skill's own quality.
    fn pet_skill_rank(&self, pet: &Val, skill: i64) -> i64 {
        if let Some(e) = pet.get("SkillRank").arr().iter().find(|e| e.at(0).i() == skill) {
            return e.at(1).i();
        }
        let quality = self.w.d.t("TbItemInfo").one("ClassId", skill).get("Quality").s().to_string();
        self.w.d.t("TbSkillRankInfo").rows.iter().filter(|r| r.get("Quality").s() == quality).map(|r| r.get("Rank").i()).min().unwrap_or(0)
    }

    /// LevelNumberParser.GetNumberLerp at a whole rank.
    fn level_number(&self, id: i64, level: i64) -> f32 {
        let nums = self.w.level_numbers(id);
        nums.arr()[(level.max(0) as usize).min(nums.arr().len() - 1)].f() as f32
    }
}

impl Tables<'_> {
    /// CalcCharacterBattleProps: level curve, sub rank, role group, every class's levels, the current class's feature.
    fn character(&self, account: &Val, level: i64, sub: &str, sub_index: i64) -> Props {
        let professions = self.w.d.t("TbProfessionBaseInfo");
        let mut out = self.curve(self.setting("PlayerLevelBattlePropId").i(), level);
        add(&mut out, &self.curve(self.setting("PlayerSubRankBattlePropId").i(), sub_index));
        add(&mut out, &self.role_group(self.setting("PlayerFightRolePropGroupId").i(), sub, level));
        for c in account.get("classes").arr() {
            let row = professions.one("Profession", c.at(0).s());
            add(&mut out, &self.curve(row.get("LevelPropId").i(), c.at(1).i()));
        }
        add(&mut out, &pairs(professions.one("Profession", account.get("class").s()).get("FeatureProps")));
        out
    }

    /// CalcCombatRatingSkill: every owned skill the class can use, not only the equipped ones.
    fn skills(&self, account: &Val, rating: &Rating, r: &Ref, level: i64, sub: &str, sub_index: i64) -> i64 {
        // the class and the classes before it, and each skill's class rank (ProfessionBaseInfoParser.PostParse)
        let professions = self.w.d.t("TbProfessionBaseInfo");
        let mut ranks: BTreeMap<i64, i64> = BTreeMap::new();
        for row in professions.rows.iter() {
            if row.get("Skills").arr().is_empty() {
                continue;
            }
            for list in ["Skills", "FightUsedSkills"] {
                for skill in row.get(list).arr() {
                    ranks.insert(skill.i(), row.get("Rank").i());
                }
            }
        }
        let mut usable = Vec::new();
        let mut class = account.get("class").s().to_string();
        while class != "None" && !class.is_empty() {
            let row = professions.one("Profession", class.as_str());
            for list in ["Skills", "FightUsedSkills"] {
                usable.extend(row.get(list).arr().iter().map(|v| v.i()));
            }
            class = row.get("PrePro").s().to_string();
        }

        let rank_curve = self.setting("SkillRankAttack").i();
        let factors = self.setting("SkillProfessionRankFactors");
        let score_base: Vec<String> = self.setting("SkillScoreBase").arr().iter().map(|v| v.s().to_string()).collect();
        let level_factor = self.setting("SkillScoreLevelFactor").i();
        let slots = self.setting("SkillTypes");
        let total_slots = (slots.get("ActiveSkill").i() + slots.get("PassiveSkill").i()) as f32;
        let quality_base = rating.by_props(&r.raised, &Props::new(), Some(&score_base));

        let (mut quality, mut levels) = (0f32, 0f32);
        for (kind, group) in [("ActiveSkill", 100), ("PassiveSkill", 101)] {
            // (rank, base score) of each owned skill of this kind
            let mut owned: Vec<(i64, f32)> = Vec::new();
            for (id, skill) in account.get("skills").obj() {
                let id: i64 = id.parse().expect("skill id");
                if !usable.contains(&id) || self.w.d.t("TbItemInfo").one("ClassId", id).get("ItemType").s() != kind {
                    continue;
                }
                let rank = skill.get("Rank").i();
                let factor = factors.get(&ranks.get(&id).copied().unwrap_or(0).to_string());
                let factor = if factor.is_null() { 1.0 } else { factor.f() as f32 };
                owned.push((rank, factor * self.level_number(rank_curve, rank)));
            }
            // the slot levels go to the highest ranked skills, the lowest slot level to everything after
            let mut slot_levels: Vec<i64> = account.get("skill_slots").get("SkillSlotLevelData").arr().iter()
                .filter(|e| e.at(0).i() == group).flat_map(|e| e.at(1).arr().iter().map(|s| s.at(1).i())).collect();
            slot_levels.sort_by(|a, b| b.cmp(a));
            if slot_levels.is_empty() {
                slot_levels.push(1);
            }
            let mut skill_levels: Vec<i64> = (0..owned.len()).map(|n| slot_levels[n.min(slot_levels.len() - 1)]).collect();
            skill_levels.sort_by(|a, b| b.cmp(a));
            let mut scores: Vec<f32> = owned.iter().map(|o| o.1).collect();
            scores.sort_by(|a, b| b.total_cmp(a));
            let count = slots.get(kind).i() as usize;
            let (mut kind_quality, mut kind_level) = (0f32, 0f32);
            for (n, (&score, &skill_level)) in scores.iter().zip(&skill_levels).enumerate() {
                let equipped = if n < count { 1.0 } else { 0.1f32 };
                kind_quality += score * equipped / total_slots;
                // CalcPlayerRefBaseProp at the skill's level (battle props, rates applied, then applied again)
                let mut base: Props = self.character(account, skill_level, sub, sub_index).into_iter()
                    .filter(|(k, _)| self.w.d.t("TbPropCfgInfo").one("PropType", k.as_str()).get("IsBattleProp").truthy()).collect();
                rating.raise(&mut base);
                rating.raise(&mut base);
                let at = Rating { w: rating.w, cfg: rating.cfg.clone(), level: skill_level, sub: rating.sub.clone() };
                let one = self.setting("SkillLevelScore").f() as f32 * score * at.by_props(&base, &Props::new(), Some(&score_base)) as f32;
                kind_level += one * equipped / total_slots;
            }
            quality += kind_quality;
            levels += kind_level;
        }
        let mut by_quality = (self.setting("SkillRankScore").f() as f32 * quality * quality_base as f32) as i64;
        if level_factor > 0 {
            let n = self.level_number(level_factor, level);
            by_quality = (by_quality as f32 * n) as i64;
            levels = (levels * n) as i64 as f32;
        }
        by_quality + levels as i64
    }
}

impl Tables<'_> {
    /// CalcSkillPassiveProps for one equipped Charm: level curve x rank curve x the skill's factors x rank factor.
    fn passive(&self, skill: i64, rank: i64, level: i64, sub: &str) -> Props {
        let info = self.w.d.t("TbSkillInfo").one("ClassId", skill).clone();
        let group = info.get("PassiveGroupLevelPropId").i();
        let table = self.w.d.t("TbEntityPropGroupLevelInfo");
        let at = |g: i64| {
            let id = table.rows.iter().find(|r| r.get("GroupId").i() == g && r.get("SubRank").s() == sub).map_or(0, |r| r.get("LevelPropId").i());
            (id, if id > 0 { self.curve(id, level) } else { Props::new() })
        };
        let (curve, mut out) = at(group);
        // Percent stats have no curve row: TbLevelPropDefaultValue gives them. A later class's flat points are not on its own
        // curve either; they are read on the first group's (assumed, as extract_rules.py stat_full does).
        let first = at(if group < 30 { 1 } else { 31 }).1;
        for name in pairs(info.get("PassivePropFactors")).keys() {
            if out.contains_key(name) { continue; }
            let default = self.w.d.t("TbLevelPropDefaultValue").rows.iter()
                .find(|r| r.get("ClassId").i() == curve && r.get("PropTypes").arr().iter().any(|n| n.s() == name.as_str()))
                .map(|r| r.get("DefaultValue").i());
            if let Some(v) = default.or_else(|| first.get(name).copied()) { out.insert(name.clone(), v); }
        }
        let scale = |v: i64, by: i64| (v as f64 * (by as f64 / 10000.0)) as i64;
        let rank_prop = info.get("PassiveRankPropId").i();
        if rank_prop > 0 {
            let by = self.curve(rank_prop, rank);
            for (k, v) in out.iter_mut() {
                if let Some(f) = by.get(k) {
                    *v = scale(*v, *f);
                }
            }
        }
        let factors = pairs(info.get("PassivePropFactors"));
        out.retain(|k, v| factors.get(k).map(|f| *v = scale(*v, *f)).is_some());
        let rank_factor = info.get("PassiveRankFactorId").i();
        if rank_factor > 0 {
            let by = self.curve(rank_factor, rank);
            for (k, v) in out.iter_mut() {
                if let Some(f) = by.get(k) {
                    *v = scale(*v, *f);
                }
            }
        }
        out
    }
}

/// ProcessBattleProp: Base*Rate, Base*Percent, the mastery and effect percents, Base* into the flat stat, then the
/// percents on the total, then the *Scale props.
fn process(rating: &Rating, props: &mut Props) {
    let get = |p: &Props, k: &str| p.get(k).copied().unwrap_or(0);
    let ratio = |p: &Props, k: &str| p.get(k).copied().unwrap_or(0) as f64 / 10000.0;
    const MAIN: [&str; 4] = ["MaxHp", "Attack", "Defence", "Speed"];
    rating.raise(props);
    for stat in MAIN {
        let rate = ratio(props, &format!("Base{stat}Percent"));
        if rate != 0.0 {
            let v = get(props, stat) + (get(props, &format!("Base{stat}")) as f64 * rate) as i64;
            props.insert(stat.to_string(), v);
        }
    }
    for stat in ["ElementMaster", "ElementResistance", "KongFuMaster", "KongFuResistance", "EffectRate", "EffectDodge"] {
        let rate = ratio(props, &format!("{stat}Percent"));
        if rate != 0.0 {
            let v = get(props, stat) + (get(props, stat) as f64 * rate) as i64;
            props.insert(stat.to_string(), v);
        }
    }
    for stat in MAIN {
        if let Some(v) = props.remove(&format!("Base{stat}")) {
            *props.entry(stat.to_string()).or_insert(0) += v;
        }
    }
    for stat in MAIN {
        let rate = ratio(props, &format!("{stat}Percent"));
        if rate != 0.0 {
            let v = get(props, stat);
            props.insert(stat.to_string(), (v + (v as f64 * rate) as i64).max(1));
        }
    }
    for stat in ["MaxHp", "Attack", "Defence", "Speed", "EffectDodge", "EffectRate"] {
        if let Some(rate) = props.remove(&format!("{stat}Scale")).filter(|r| *r != 0) {
            let (base, v) = (get(props, &format!("Base{stat}")), get(props, stat));
            props.insert(stat.to_string(), (v + ((v + base) as f64 * (rate as f64 / 10000.0)) as i64).max(1));
        }
    }
}

/// The unit as it enters a fight: every source's battle stats, the current plan's Charms, the game's assembly.
pub fn unit(w: &World, account: &Val, sources: &[Source]) -> String {
    let t = Tables { w };
    let sub = match account.get("sub_rank").s() {
        "None" => "Norank",
        s => s,
    };
    let rating = Rating::new(w, account.get("level").i(), sub.to_string());
    let battle: Vec<String> = w.d.t("TbPropCfgInfo").rows.iter().filter(|r| r.get("IsBattleProp").truthy()).map(|r| r.get("PropType").s().to_string()).collect();
    let mut props = Props::new();
    for s in sources {
        add(&mut props, &s.props);
    }
    let plan = account.get("plans").arr().iter().find(|p| p.get("index").i() == 0);
    let (mut techniques, mut charms) = (Vec::new(), Vec::new());
    for group in plan.map_or(&[][..], |p| p.get("skills").arr()) {
        for slot in group.at(1).arr() {
            let id = slot.at(1).i();
            let skill = account.get("skills").get(&id.to_string());
            // the game gives an equipped skill its slot's level (facts SL001), not the level stored on the skill
            let rank = skill.get("Rank").i();
            let level = account.get("skill_slots").get("SkillSlotLevelData").arr().iter()
                .filter(|e| e.at(0).i() == group.at(0).i()).flat_map(|e| e.at(1).arr().iter())
                .find(|s| s.at(0).i() == slot.at(0).i()).map_or_else(|| skill.get("Level").i(), |s| s.at(1).i());
            let entry = format!("{{\"id\":{id},\"rank\":{rank},\"level\":{level}}}");
            if group.at(0).i() == 101 {
                add(&mut props, &t.passive(id, rank, level, sub));
                charms.push(entry);
            } else {
                techniques.push(entry);
            }
        }
    }
    // the Fantomon that fights: formation slot 0; its skill's rank when the account lists one (0: the skill item's own)
    let pet = account.get("pet_formation").arr().iter().find(|p| p.get("SlotIndex").i() == 0).map_or_else(|| "null".to_string(), |f| {
        let id = f.get("pet").i();
        let rank = account.get("pets").arr().iter().find(|p| p.get("ClassId").i() == id).and_then(|p| p.get("SkillRank").arr().first().map(|r| r.at(1).i())).unwrap_or(0);
        format!("{{\"id\":{id},\"level\":{},\"rank\":{rank}}}", f.get("Level").i())
    });
    props.retain(|k, _| battle.contains(k));
    process(&rating, &mut props);
    let stats: Vec<String> = props.iter().map(|(k, v)| {
        let v = if rating.cfg.get(k).is_some_and(|c| c.float) { *v as f64 / 10000.0 } else { *v as f64 };
        format!("\"{k}\":{v}")
    }).collect();
    format!("{{\"level\":{},\"power\":{},\"sub_rank\":\"{sub}\",\"class\":\"{}\",\"pet\":{pet},\"techniques\":[{}],\"charms\":[{}],\"stats\":{{{}}}}}\n",
            account.get("level").i(), account.get("power").i(), account.get("class").s(), techniques.join(","), charms.join(","), stats.join(","))
}

/// Common.ElementType
fn element_index(name: &str) -> i64 {
    match name {
        "Wind" => 100,
        "Water" => 101,
        "Fire" => 102,
        "Light" => 103,
        "Dark" => 104,
        "Abyss" => 200,
        _ => 0,
    }
}

pub struct Source {
    pub name: &'static str,
    pub props: Props,
    pub power: i64,
    /// Fantomons only: each one's own entry as JSON
    pub detail: String,
}

pub fn build(w: &World, account: &Val) -> (Vec<Source>, Vec<&'static str>) {
    let t = Tables { w };
    let level = account.get("level").i();
    let sub = account.get("sub_rank").s().to_string();
    let sub = if sub == "None" { "Norank".to_string() } else { sub };
    let sub_index = subranks().iter().position(|s| *s == sub).unwrap_or_else(|| panic!("unknown sub rank {sub}")) as i64;
    let rating = Rating::new(w, level, sub.clone());

    let professions = w.d.t("TbProfessionBaseInfo");
    let by_level = t.curve(t.setting("PlayerLevelBattlePropId").i(), level);
    let by_sub = t.curve(t.setting("PlayerSubRankBattlePropId").i(), sub_index);
    let by_role = t.role_group(t.setting("PlayerFightRolePropGroupId").i(), &sub, level);
    let mut by_class_level = Props::new();
    for c in account.get("classes").arr() {
        let row = professions.one("Profession", c.at(0).s());
        add(&mut by_class_level, &t.curve(row.get("LevelPropId").i(), c.at(1).i()));
    }
    let feature: Props = professions.one("Profession", account.get("class").s()).get("FeatureProps").obj().iter()
        .map(|(k, v)| (k.clone(), v.i())).collect();

    // the character's basic props also set what every percentage is scored against
    let mut basic = Props::new();
    for p in [&by_level, &by_sub, &by_role, &by_class_level, &feature] {
        add(&mut basic, p);
    }
    let pure = rating.of_sort(&basic, "Base");
    let mut raised = basic.clone();
    rating.raise(&mut raised);
    let non_base = rating.of_sort(&t.role_group(t.setting("CalcCombatPropGroupId").i(), &sub, level), "NonBase");
    let r = Ref { pure, raised, non_base };

    // the game deducts its baseline once, from the basic chunk (CombatRatingDeductProps)
    let mut counted = basic.clone();
    for (k, v) in t.setting("CombatRatingDeductProps").obj() {
        *counted.entry(k.clone()).or_insert(0) -= v.i();
    }
    let mut out = vec![Source { name: "level, sub rank and classes", power: rating.common(&counted, &r), props: basic, detail: String::new() }];
    // gear is scored piece by piece (CalcCombatRatingEquips)
    let mut gear = Source { name: "gear", props: Props::new(), power: 0, detail: String::new() };
    let mut missing = Vec::new();
    for g in account.get("gear").arr() {
        let (props, gaps) = t.equip(g, level);
        gear.power += rating.common(&props, &r);
        add(&mut gear.props, &props);
        missing.extend(gaps);
    }
    out.push(gear);
    // every other chunk is scored as it stands (PropChunckBase.CustomUpdateCombatRating)
    for (name, props) in [("resonance", t.resonance(account)), ("dishes", t.dishes(account)), ("Visage", t.visage(account)),
                          ("extra stats", t.extra(account)), ("companion affinity", t.friendship(account))] {
        out.push(Source { name, power: rating.common(&props, &r), props, detail: String::new() });
    }
    let (props, gap) = t.relics(account);
    out.push(Source { name: "relics", power: rating.common(&props, &r), props, detail: String::new() });
    missing.extend(gap);
    let props = t.relic_sets(account);
    out.push(Source { name: "relic sets", power: rating.common(&props, &r), props, detail: String::new() });
    // CalcPetsSupportCombatRatingToPlayer: every Fantomon's stats; the best support skill and best entity skill count in
    // full, the others at a tenth.
    let season = account.get("relic_slots").get("SeasonId").i().max(0).to_string();
    let score_base: Vec<String> = t.setting("SkillScoreBase").arr().iter().map(|v| v.s().to_string()).collect();
    let skill_base = rating.by_props(&r.raised, &Props::new(), Some(&score_base));
    let mut pets = Source { name: "Fantomons", props: Props::new(), power: 0, detail: String::new() };
    let (mut support, mut entity) = (Vec::new(), Vec::new());
    let mut each = Vec::new();
    let phases = ["None", "Childhood", "Adulthood", "CompleteForm"];
    for pet in account.get("pets").arr() {
        let props = t.pet(pet, &season);
        pets.power += rating.common(&props, &r);
        add(&mut pets.props, &props);
        let class = pet.get("ClassId").i();
        let pet_table = w.d.t("TbPetInfo");
        let info = pet_table.one("ClassId", class);
        let phase = phases[pet.get("PetEvolutionPhase").i() as usize];
        let table = w.d.t("TbPetEvolutionInfo");
        let form = table.rows.iter().find(|r| r.get("ClassId").i() == class && r.get("EvolutionPhase").s() == phase).expect("evolution row");
        // for the planner: where it stands, its stats, and its two skills as factors of the skill score base
        let quality = match w.d.t("TbItemInfo").one("ClassId", class).get("Quality").s() { "Purple" => 0, "Orange" => 1, _ => 2 };
        let json: Vec<String> = props.iter().map(|(k, v)| format!("\"{k}\":{v}")).collect();
        let factor = |skill: i64, curve: &str| t.level_number(info.get(curve).i(), t.pet_skill_rank(pet, skill));
        let main = form.get("SupportSkills").arr().first().map_or(0.0, |f| factor(f.i(), "SupportSkillLevelId"));
        let own = form.get("EntitySkill").i();
        each.push(format!("{{\"quality\":{quality},\"level\":{},\"slot\":{},\"props\":{{{}}},\"support\":{main},\"entity\":{},{}}}",
            pet.get("Level").i(), pet.get("SlotIndex").i(), json.join(","), if own > 0 { factor(own, "EntitySkillLevelId") } else { 0.0 }, t.pet_tree(pet, &season, &rating, &r)));
        let Some(first) = form.get("SupportSkills").arr().first() else { continue };
        let worth = |skill: i64, curve: &str| (t.level_number(info.get(curve).i(), t.pet_skill_rank(pet, skill)) * skill_base as f32) as i64;
        support.push(worth(first.i(), "SupportSkillLevelId"));
        let own = form.get("EntitySkill").i();
        entity.push(if own > 0 { worth(own, "EntitySkillLevelId") } else { 0 });
    }
    for list in [support, entity] {
        let best = list.iter().enumerate().max_by_key(|(_, v)| **v).map(|(n, _)| n);
        for (n, v) in list.iter().enumerate() {
            pets.power += if Some(n) == best { *v } else { (*v as f64 * 0.1) as i64 };
        }
    }
    pets.detail = format!("[{}]", each.join(","));
    out.push(pets);
    out.push(Source { name: "skills", props: Props::new(), power: t.skills(account, &rating, &r, level, &sub, sub_index), detail: String::new() });
    missing.sort();
    missing.dedup();
    (out, missing)
}

/// Each source's Power and raw props as JSON, for the planner to start from the real account.
pub fn sources_json(w: &World, account: &Val) -> String {
    let rows: Vec<String> = build(w, account).0.iter().map(|s| {
        let props: Vec<String> = s.props.iter().map(|(k, v)| format!("\"{k}\":{v}")).collect();
        let each = if s.detail.is_empty() { String::new() } else { format!(",\"each\":{}", s.detail) };
        format!("\"{}\":{{\"power\":{},\"props\":{{{}}}{each}}}", s.name, s.power, props.join(","))
    }).collect();
    format!("{{{}}}", rows.join(","))
}

pub fn report(w: &World, account: &Val) -> String {
    let (sources, gaps) = build(w, account);
    let total: i64 = sources.iter().map(|s| s.power).sum();
    let mut out = String::new();
    for s in &sources {
        out.push_str(&format!("{:>9}  {}\n", s.power, s.name));
    }
    let empty = |v: &Val| v.arr().is_empty();
    let mut missing = gaps;
    missing.extend(["Legion library (nothing to add on the 23 Dec account: Power matches without it)"]);
    if account.get("astral_cost").i() > 0 { missing.push("Astral Pact"); }
    if !empty(account.get("armory").get("EquipDatas")) { missing.push("Armory"); }
    if !empty(account.get("companion_talents").get("NpcId2SingleNpcData")) { missing.push("companion talents"); }
    out.push_str(&format!("not built: {}\n", missing.join(", ")));
    out.push_str(&format!("{total:>9}  built so far\n{:>9}  the game's own Power in the capture\n", account.get("power").i()));
    out
}
