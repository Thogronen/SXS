//! How spending is judged: what a unit of an item is worth over time, what is held back, and why.
//! The rules are written out in notes/decision_engine.md. Everything here is derived from the tables and the
//! account's own history.
use std::collections::HashMap;
use super::model::{model, DawnOffer, Rank};
use super::walk::{State, BE, DAWN, ORE, REFINED, ROLLA, SANDS, skill_slots, stamina_cap, stamina_cost, treats, STAMINA, STELL, TOOL_FRUIT, RELIC_COUNT};
use crate::badges;

/// Granted stamina can be held up to this (T: TbItemCountLimitInfo item 57; not in the model export yet).
pub const STAMINA_HOLD: f64 = 1_200.0;
/// Days of Dawnium income the daily rate is measured over.
const INCOME_DAYS: usize = 7;
/// The relic slots all rise together (T: LM015).
const RELIC_SLOTS: f64 = 20.0;

/// What one unit of an item adds: Power at the goal.
#[derive(Clone, Copy, Debug, Default)]
pub struct Worth { pub power: f64 }

pub(crate) fn item_name(i: i64) -> String { model().items.get(&i).cloned().unwrap_or_else(|| format!("item {i}")) }

impl State {
    /// Keep a readable reason. It goes to today's list, and to the log the first time and then weekly.
    pub(crate) fn explain(&mut self, key: String, text: String) {
        if self.noted.get(&key).is_none_or(|d| self.day >= d + 7) {
            self.noted.insert(key, self.day);
            self.note(text.clone());
        }
        self.why.push((self.day, text));
    }

    // ---------------------------------------------------------------- the lookahead
    /// (days to the end of the next season, days left in this one, days in the next one), from the season dates.
    pub(crate) fn horizon(&self) -> (f64, f64, f64) {
        let m = model();
        let Some(i) = m.seasons.iter().position(|s| s.end > self.day && s.end != u32::MAX) else { let l = m.tr.season_days as f64; return (2.0 * l, l, l) };
        let s = &m.seasons[i];
        let left = (s.end - self.day) as f64;
        let next = m.seasons.get(i + 1).filter(|n| n.end != u32::MAX).map_or(s.end.saturating_sub(s.start), |n| n.end - n.start) as f64;
        (left + next, left, next)
    }

    /// The goal: the highest rank of the running (or coming) season.
    fn season_top(&self) -> usize {
        let m = model();
        m.seasons.iter().find(|s| s.end > self.day)
            .and_then(|s| m.ranks.iter().position(|r| r.sub == s.sub))
            .map_or(self.idx, |x| x.max(self.idx))
    }

    /// How many seasons past the running one the spend-ahead walk looks. Chosen by test to day 215: 2 ended
    /// stronger than 0, 1, 3 and 6.
    fn plan_seasons() -> usize { 2 }
    /// (rank the walk runs up to, days until then)
    fn plan_to(&self) -> (usize, f64) {
        let m = model();
        let Some(i) = m.seasons.iter().position(|s| s.end > self.day) else { return (self.season_top(), self.horizon().0) };
        let dated: Vec<_> = m.seasons.iter().enumerate().skip(i).filter(|x| x.1.end != u32::MAX).collect();
        let Some(&(_, far)) = dated.get(Self::plan_seasons()).or(dated.last()) else { return (self.season_top(), self.horizon().0) };
        let top = m.ranks.iter().position(|r| r.sub == far.sub).map_or(self.season_top(), |x| x.max(self.season_top()));
        (top, ((far.end - self.day) as f64).max(self.horizon().0))
    }

    /// Rolla to keep back: what gear and relic slots cost up to the next rank's caps, less what comes in before it opens.
    pub(crate) fn rolla_reserve(&self) -> f64 {
        let m = model();
        let Some(next) = m.ranks.get(self.idx + 1) else { return 0.0 };
        let mut need = 0.0;
        for up in self.up + 1..=next.equip_cap { need += m.upg.get(&up).into_iter().flatten().filter(|x| x.0 == ROLLA).map(|x| x.1).sum::<f64>() * self.pieces(); }
        let cap = badges::tables().slot_cap(&next.sub).unwrap_or(1);
        for (_, mats) in m.level_costs.iter().filter(|x| x.0 > self.relic_lv && x.0 <= cap) { need += mats.iter().filter(|x| x.0 == ROLLA).map(|x| x.1).sum::<f64>() * RELIC_SLOTS; }
        let wait = self.era_day(next.era).map_or(0.0, |d| d.saturating_sub(self.day) as f64);
        (need - self.rate(ROLLA) * wait).max(0.0)
    }

    pub(crate) fn goal_reached(&self) -> bool { self.idx >= self.season_top() }

    fn rate(&self, item: i64) -> f64 { self.flow.get(&item).map_or(0.0, |f| f.0) / self.day.max(1) as f64 }

    /// What every gear, skill, relic and promotion step up to the season's top rank still costs of a material.
    fn demand(&self, item: i64) -> f64 {
        let m = model();
        let top: &Rank = &m.ranks[self.season_top()];
        let mut need = 0.0;
        for up in self.up + 1..=top.equip_cap {
            if let Some(c) = m.upg.get(&up) { need += c.iter().filter(|x| x.0 == item).map(|x| x.1).sum::<f64>() * self.pieces(); }
        }
        if item == BE {
            for lv in self.slot..top.level_limit { need += m.slot.get(&lv).map_or(0.0, |v| v * skill_slots()); }
        }
        // season gear levels open now
        if let Some(x) = self.season() {
            for k in self.gear_season..self.season_cap(|s| &s.equip_cap) {
                if let Some(c) = x.equip_cost.get(k as usize) { need += c.iter().filter(|x| x.0 == item).map(|x| x.1).sum::<f64>() * self.pieces(); }
            }
        }
        let cap = badges::tables().slot_cap(&top.sub).unwrap_or(1);
        for (_, mats) in m.level_costs.iter().filter(|x| x.0 > self.relic_lv && x.0 <= cap) {
            for (i, v) in mats {
                if *i == ROLLA && item == ROLLA { need += v * RELIC_SLOTS; }
                if item == SANDS[0] { if let Some(k) = SANDS.iter().position(|x| x == i) { need += v * RELIC_SLOTS * 5f64.powi(k as i32); } }
            }
        }
        for r in m.ranks.iter().take(self.season_top() + 1).skip(self.idx + 1) {
            need += r.promo.iter().filter(|x| x.0 == item).map(|x| x.1).sum::<f64>();
        }
        need
    }

    /// How many units of a capped item are still missing for everything the season's top rank allows, after what is
    /// held and what income should bring before the season ends. None = nothing caps it.
    fn shortage(&self, item: i64) -> Option<f64> {
        let m = model();
        let (_, left, _) = self.horizon();
        let top = self.season_top();
        if let Some((_, pays)) = m.mop_up.iter().find(|x| x.0 == item) {
            // a tool is worth what it mostly pays
            let y = pays.iter().max_by(|a, b| a.1.total_cmp(&b.1))?;
            return self.shortage(y.0).map(|s| s / (y.1 * self.mult() + y.2).max(1e-9));
        }
        if let Some(k) = SANDS.iter().position(|x| *x == item) {
            let unit = 5f64.powi(k as i32);
            let held: f64 = SANDS.iter().enumerate().map(|(j, i)| (self.have(*i) + self.rate(*i) * left) * 5f64.powi(j as i32)).sum();
            return Some((self.demand(SANDS[0]) - held) / unit);
        }
        if [ROLLA, ORE, REFINED, BE].contains(&item) {
            // in a season, essence past the permanent levels buys season skill levels: their score becomes Primostars,
            // which buy permanent Astral Pact levels, so it is never enough
            if item == BE && self.season_skills && self.season().is_some() { return None; }
            return Some(self.demand(item) - self.have(item) - self.rate(item) * left);
        }
        if let Some(&(_, xp)) = treats().iter().find(|x| x.0 == item) {
            let need = m.pet_exp.get(m.ranks[top].pet_cap as usize).copied().unwrap_or(0.0) - self.pet_xp;
            let got: f64 = treats().iter().map(|(i, x)| (self.have(*i) + self.rate(*i) * left) * x).sum();
            return Some((need - got) / xp);
        }
        if let Some(&fp) = m.gifts.get(&item) {
            let open = |sub: &String| m.ranks.iter().position(|r| &r.sub == sub).is_some_and(|x| x <= top);
            let each = m.friend.iter().filter(|x| open(&x.1)).map(|x| x.0).fold(0.0, f64::max);
            let need = each * m.day1_partners.len().max(1) as f64 - self.affinity_fp * (1.0 + left / self.day.max(1) as f64);
            return Some(need / fp.max(1e-9));
        }
        None
    }

    // ---------------------------------------------------------------- what an item is worth at the goal
    /// This account at the goal: top rank and level there, every step it allows taken, and what income brings until
    /// then in things that have no cap (prayers, Fantomon pulls, affinity).
    fn at_goal(&self) -> State {
        let m = model();
        let (g, left) = self.plan_to();
        let top = &m.ranks[g];
        let mut t = self.clone_light();
        t.idx = g;
        t.xp = t.xp.max(m.level_exp.get(top.level_limit as usize).copied().unwrap_or(t.xp));
        t.up = t.up.max(top.equip_cap);
        t.slot = t.slot.max(top.level_limit);
        t.relic_lv = t.relic_lv.max(badges::tables().slot_cap(&top.sub).unwrap_or(1));
        t.pet_xp = t.pet_xp.max(m.pet_exp.get(top.pet_cap as usize).copied().unwrap_or(0.0));
        let coming = |i: i64| self.have(i) + self.rate(i) * left;
        t.pulls((coming(STELL) / 10.0) as u32 * 10);
        if t.level() >= m.pet_roll.level { t.pet_rolls += coming(m.pet_roll.item).floor(); }
        t.affinity_fp *= 1.0 + left / self.day.max(1) as f64;
        t.relic_stats();
        t
    }

    /// Power at the goal that one more unit of `item` adds; nothing when free income covers all the goal can use.
    /// `goal` is `at_goal()` and its Power.
    fn goal_value(&self, item: i64, goal: &(State, f64), depth: u32) -> f64 {
        let m = model();
        let (at, full) = (&goal.0, goal.1);
        let lost = |f: &dyn Fn(&mut State)| { let mut t = at.clone_light(); f(&mut t); (full - t.power()).max(0.0) };
        let won = |f: &dyn Fn(&mut State)| { let mut t = at.clone_light(); f(&mut t); (t.power() - full).max(0.0) };
        let (_, left, _) = self.horizon();
        // a material: how much further the upgrades get with more of it
        if let Some(k) = SANDS.iter().position(|x| *x == item).filter(|k| *k > 0) { return self.goal_value(SANDS[0], goal, depth) * 5f64.powi(k as i32); }
        if [ROLLA, ORE, REFINED, BE, SANDS[0]].contains(&item) {
            let ahead = self.ahead(goal);
            let have = self.reach(&ahead, None).0;
            // a block: a tenth of all of it that is held and coming
            let block = (self.supply_ahead(item) * 0.1).max(1000.0);
            return (self.reach(&ahead, Some((item, block))).0 - have).max(0.0) / block;
        }
        // a tool: its hits' payout at the goal's rank
        if let Some((_, pays)) = m.mop_up.iter().find(|x| x.0 == item) {
            return pays.iter().map(|(i, scaled, flat)| (scaled * at.mult() + flat) * self.goal_value(*i, goal, depth)).sum();
        }
        if item == STAMINA {
            return [ROLLA, ORE, BE].iter().map(|i| super::walk::tap(*i) * self.mult() / stamina_cost() * self.goal_value(*i, goal, depth)).fold(0.0, f64::max);
        }
        if item == DAWN { return self.dawn_rate; }
        if item == STELL { return self.kept(item, || won(&|t| t.pulls(10)) / 10.0); }
        if item == m.pet_roll.item { return if at.level() >= m.pet_roll.level { self.kept(item, || won(&|t| t.pet_rolls += 10.0) / 10.0) } else { 0.0 }; }
        if let Some(b) = badges::tables().badge(item) { return self.kept(item, || at.badge_gain(b, self.have(item) + self.rate(item) * left)); }
        if let Some(&(_, xp)) = treats().iter().find(|x| x.0 == item) {
            let need = m.pet_exp.get(m.ranks[at.idx].pet_cap as usize).copied().unwrap_or(0.0) - self.pet_xp;
            if self.shortage(item).is_none_or(|s| s <= 0.0) || need <= 0.0 { return 0.0; }
            return self.kept(item, || lost(&|t| t.pet_xp = self.pet_xp) * xp / need);
        }
        if let Some(&fp) = m.gifts.get(&item) { return self.kept(item, || won(&|t| t.affinity_fp += fp * 10.0) / 10.0); }
        // Destiny Fruit: each throw may meet the merchant, whose goods are worth what they beat Dawnium's own price by
        if item == TOOL_FRUIT {
            return m.offers.iter().filter(|o| o.kind == "merchant")
                .map(|o| crate::planner::MERCH_VISIT * o.chance * (self.goal_value(o.item, goal, depth) * o.count - o.price * self.dawn_rate).max(0.0)).sum();
        }
        if let Some(c) = m.chests.get(&item).filter(|_| depth < 3) {
            let line = |x: &Vec<(i64, f64)>| x.iter().map(|(i, v)| self.goal_value(*i, goal, depth + 1) * v).sum::<f64>();
            let mut lines: Vec<f64> = c.choose.iter().map(line).collect();
            lines.sort_by(|a, b| b.total_cmp(a));
            return line(&c.give) + lines.iter().take(c.picks as usize).sum::<f64>();
        }
        // an income relic: what the extra income buys
        if m.income_relics.contains_key(&item) {
            return self.kept(item, || {
                let (got, power) = self.income_yield(item).unwrap_or_default();
                power + got.iter().filter(|x| x.1 > 0.0).map(|(i, n)| self.goal_value(*i, goal, depth) * n).sum::<f64>()
            });
        }
        // whatever else shows in Power by being held (cosmetics), or by levelling a class
        self.kept(item, || won(&|t| { t.give(item, 1.0); t.level_classes(); }))
    }

    /// A price that takes a trial on the goal account is worked out once a push (day, level, rank).
    fn kept(&self, key: i64, f: impl FnOnce() -> f64) -> f64 {
        if let Some(v) = self.prices.borrow().1.get(&key) { return *v; }
        let v = f();
        self.prices.borrow_mut().1.insert(key, v);
        v
    }

    /// Every upgrade step still open, per line, in the order it is taken: (materials, Power it adds). Gear, then skill
    /// slots, then relic slots; a season's levels follow the permanent ones of their line, and add what the Astral Pact
    /// levels bought by their score add.
    fn ahead(&self, goal: &(State, f64)) -> [Vec<(Vec<(i64, f64)>, f64)>; 3] {
        let m = model();
        let (at, full) = (&goal.0, goal.1);
        let top = &m.ranks[self.plan_to().0];
        let mut out: [Vec<(Vec<(i64, f64)>, f64)>; 3] = Default::default();
        let cap = badges::tables().slot_cap(&top.sub).unwrap_or(1);
        for up in self.up + 1..=top.equip_cap {
            out[0].push((m.upg.get(&up).into_iter().flatten().map(|&(i, v)| (i, v * self.pieces())).collect(), 0.0));
        }
        for lv in self.slot..top.level_limit { out[1].push((vec![(BE, m.slot.get(&lv).copied().unwrap_or(0.0) * skill_slots())], 0.0)); }
        for (_, mats) in m.level_costs.iter().filter(|x| x.0 > self.relic_lv && x.0 <= cap) {
            out[2].push((mats.iter().map(|&(i, v)| match SANDS.iter().position(|x| *x == i) { Some(k) => (SANDS[0], v * RELIC_SLOTS * 5f64.powi(k as i32)), None => (i, v * RELIC_SLOTS) }).collect(), 0.0));
        }
        for track in 0..3 {
            let n = out[track].len();
            if n == 0 { continue; }
            let each = self.kept(-(100 + track as i64), || {
                let mut t = at.clone_light();
                match track { 0 => t.up = self.up, 1 => t.slot = self.slot, _ => { t.relic_lv = self.relic_lv; t.relic_stats(); } }
                (full - t.power()).max(0.0) / n as f64
            });
            for x in &mut out[track] { x.1 = each; }
        }
        if let Some(x) = self.season() {
            let last = |v: &Vec<u32>| v.last().copied().unwrap_or(0);
            let gear: Vec<Vec<(i64, f64)>> = (self.gear_season..last(&x.equip_cap)).filter_map(|k| x.equip_cost.get(k as usize)).map(|c| c.iter().map(|&(i, v)| (i, v * self.pieces())).collect()).collect();
            let skill: Vec<Vec<(i64, f64)>> = (self.skill_season..last(&x.skill_cap)).filter_map(|k| x.skill_cost.get(k as usize)).map(|v| vec![(BE, v * skill_slots())]).collect();
            for (track, steps) in [(0, gear), (1, skill)] {
                let n = steps.len();
                if n == 0 { continue; }
                let each = self.kept(-(110 + track as i64), || {
                    let mut t = self.clone_light();
                    if track == 0 { t.gear_season += n as u32 } else { t.skill_season += n as u32 }
                    (t.pact_gain() - self.pact_gain()).max(0.0) / n as f64
                });
                out[track].extend(steps.into_iter().map(|c| (c, each)));
            }
        }
        out
    }

    /// A material held, in held tools, and coming in until the next season ends.
    fn supply_ahead(&self, item: i64) -> f64 {
        let m = model();
        let (top, ahead) = self.plan_to();
        if item == SANDS[0] { return SANDS.iter().enumerate().map(|(k, i)| self.one(*i, ahead) * 5f64.powi(k as i32)).sum(); }
        let mult = m.ranks[top].mult;
        let tools: f64 = m.mop_up.iter().map(|(t, pays)| self.have(*t) * pays.iter().filter(|x| x.0 == item).map(|x| x.1 * mult + x.2).sum::<f64>()).sum();
        self.one(item, ahead) + tools
    }
    fn one(&self, item: i64, days: f64) -> f64 { self.have(item) + self.rate(item) * days }

    /// Spend everything held and coming on the steps ahead, the most Power for the share of the materials it takes
    /// first, buying what is short with Rolla at the general shop. Returns the Power reached and what had to be bought.
    pub(crate) fn reach(&self, lines: &[Vec<(Vec<(i64, f64)>, f64)>; 3], extra: Option<(i64, f64)>) -> (f64, HashMap<i64, f64>) {
        let m = model();
        let (_, days) = self.plan_to();
        const MATS: [i64; 5] = [ROLLA, ORE, REFINED, BE, SANDS[0]];
        let at = |i: i64| MATS.iter().position(|x| *x == i);
        let mut have = MATS.map(|i| self.supply_ahead(i) + extra.filter(|x| x.0 == i).map_or(0.0, |x| x.1));
        // the shop: Rolla a unit, and units on sale until then
        let shop: [Option<(f64, f64)>; 5] = MATS.map(|i| m.shop_offers.get(self.idx).and_then(|o| o.iter().filter(|x| x.0 == i).map(|x| (x.2 / x.1, x.1 * days)).min_by(|a, b| a.0.total_cmp(&b.0))));
        let mut stock = shop.map(|x| x.map_or(0.0, |x| x.1));
        let size = have;
        let (mut next, mut done, mut power) = ([0usize; 3], [false; 3], 0.0);
        let mut bought: HashMap<i64, f64> = HashMap::new();
        loop {
            let mut best: Option<(f64, usize)> = None;
            for l in 0..3 {
                if done[l] { continue; }
                let Some((cost, gain)) = lines[l].get(next[l]) else { continue };
                let share: f64 = cost.iter().filter_map(|&(i, v)| at(i).map(|k| v / (size[k] + stock[k]).max(1.0))).sum();
                let score = gain / share.max(1e-12);
                if score > 0.0 && best.is_none_or(|b| score > b.0) { best = Some((score, l)); }
            }
            let Some((_, l)) = best else { break };
            let (cost, gain) = &lines[l][next[l]];
            // how much of the step can still be paid: its scarcest material, with what the shop can add
            let mut part = 1.0f64;
            let mut rolla_need = 0.0;
            let mut rolla_own = 0.0;
            for &(i, v) in cost {
                let Some(k) = at(i) else { continue };
                if i == ROLLA { rolla_own += v; continue; }
                let short = (v - have[k]).max(0.0);
                if short > 0.0 {
                    let (price, _) = shop[k].unwrap_or((0.0, 0.0));
                    let can = if shop[k].is_some() { short.min(stock[k]) } else { 0.0 };
                    part = part.min((have[k] + can) / v);
                    rolla_need += can * price;
                }
            }
            let all = rolla_own + rolla_need;
            if all > 0.0 { part = part.min(have[0] / all); }
            let part = part.clamp(0.0, 1.0);
            for &(i, v) in cost {
                let Some(k) = at(i) else { continue };
                if i == ROLLA { have[0] -= v * part; continue; }
                let take = (v * part).min(have[k]);
                have[k] -= take;
                let buy = v * part - take;
                if buy > 0.0 { stock[k] -= buy; have[0] -= buy * shop[k].map_or(0.0, |x| x.0); *bought.entry(i).or_insert(0.0) += buy; }
            }
            power += gain * part;
            if part < 1.0 - 1e-9 { done[l] = true; } else { next[l] += 1; }
        }
        (power, bought)
    }

    /// What the upgrades ahead need bought from the general shop.
    pub(crate) fn to_buy(&self) -> HashMap<i64, f64> {
        let at = self.goal_state();
        self.reach(&self.ahead(&at), None).1
    }

    /// Power at the goal one unit of `item` adds (see `goal_value`).
    pub(crate) fn worth(&self, item: i64) -> Worth {
        let m = model();
        let now = (self.day, self.level(), self.idx);
        if self.prices.borrow().0 != now { *self.prices.borrow_mut() = (now, Default::default()); }
        // the price is already worked out: only whether any more is wanted can have changed
        if let Some(v) = self.prices.borrow().1.get(&item).copied() {
            let done = v > 0.0 && self.shortage(item).is_some_and(|s| s <= 0.0);
            return Worth { power: if done { 0.0 } else { v } };
        }
        let at = self.goal_state();
        // a recipe: every cook it allows this season, each a permanent stat gain
        if let Some((k, d)) = m.dishes.iter().enumerate().find(|(_, d)| d.recipe == item && item != 0) {
            let v = if self.knows(d) { 0.0 } else { self.kept(item, || {
                let cooks = self.cooks_possible(d, -1, self.horizon().1).floor() as u32;
                let mut t = at.0.clone_light();
                t.cooked[k] += cooks;
                (t.power() - at.1).max(0.0)
            }) };
            return Worth { power: v };
        }
        let v = self.goal_value(item, &at, 0);
        if item != DAWN { self.prices.borrow_mut().1.insert(item, v); }
        Worth { power: v }
    }

    fn goal_state(&self) -> std::rc::Rc<(State, f64)> {
        let now = (self.day, self.level(), self.idx);
        if let Some((k, g)) = &*self.goal.borrow() { if *k == now { return g.clone(); } }
        let t = self.at_goal();
        let p = t.power();
        let g = std::rc::Rc::new((t, p));
        *self.goal.borrow_mut() = Some((now, g.clone()));
        g
    }

    /// How much stronger the goal is than today: a permanent % gain measured today counts this much there.
    pub(crate) fn goal_scale(&self) -> f64 { self.goal_state().1 / self.power().max(1.0) }


    // ---------------------------------------------------------------- Dawnium
    /// Record today's total, for the daily income rate.
    pub(crate) fn track_income(&mut self) {
        let got = self.flow.get(&DAWN).map_or(0.0, |f| f.0);
        self.dawn_in.push(got);
        if self.dawn_in.len() > INCOME_DAYS + 1 { self.dawn_in.remove(0); }
    }

    pub(crate) fn dawn_income(&self) -> f64 {
        match self.dawn_in.len() {
            0 | 1 => self.rate(DAWN),
            n => (self.dawn_in[n - 1] - self.dawn_in[0]).max(0.0) / (n - 1) as f64,
        }
    }

    /// Destiny Fruit thrown over the next `k` days: the daily four (A) and what the events pay (T).
    fn fruit_until(&self, k: u32) -> f64 {
        let m = model();
        4.0 * k as f64 + m.events.iter().filter_map(|(season, day, items)| {
            let at = if *season == 0 { *day } else { m.seasons.iter().filter(|s| s.num == *season).map(|s| s.start).min().filter(|s| *s != u32::MAX)? + day };
            (at > self.day && at <= self.day + k).then(|| items.iter().filter(|x| x.0 == TOOL_FRUIT).map(|x| x.1).sum::<f64>())
        }).sum::<f64>()
    }

    /// The offers the tables will put on sale `k` days from now: (price, count, times).
    fn coming(&self, o: &DawnOffer, k: u32) -> Vec<(f64, f64, f64)> {
        let t = (self.day + k) as f64;
        match o.kind.as_str() {
            "daily" => if (t * o.chance).floor() > ((t - 1.0) * o.chance).floor() { vec![(o.price, o.count, 1.0)] } else { vec![] },
            "merchant" => {
                let met = |k: u32| ((self.merch_rolls + self.fruit_until(k)) * crate::planner::MERCH_VISIT * o.chance).floor();
                if met(k) > met(k - 1) { vec![(o.price, o.count, 1.0)] } else { vec![] }
            }
            _ => {
                // a daily ladder's limited rungs; an unlimited rung is on sale any day, so nothing is held for it
                if !o.daily || self.level() < o.level || (o.map > 0 && !self.has_entered(o.map)) { return vec![]; }
                let mult = if o.ranked {
                    match (model().ranks.get(self.idx + 1), self.promo_cost()) {
                        (Some(next), Some((_, level, day))) if day <= self.day + k && self.level() >= level => next.mult,
                        _ => self.mult(),
                    }
                } else { 1.0 };
                o.ladder.iter().filter(|x| x.1 > 0).map(|x| (x.0, o.count * mult, x.1 as f64)).collect()
            }
        }
    }

    /// Dawnium to keep when considering an offer worth `value` per Dawnium, and what it is kept for. `worth` gives
    /// the worth of an item (cached by the caller).
    pub(crate) fn dawn_reserve(&self, value: f64, worth: impl Fn(&State, i64) -> Worth) -> (f64, String) {
        let (_, left, _) = self.horizon();
        let income = self.dawn_income();
        let offers = &model().offers;
        let (mut cost, mut need, mut upto) = (0.0, 0.0, 0);
        let mut listed: Vec<(u32, i64, f64)> = vec![];
        let mut at_need = 0;
        let mut missing: std::collections::HashMap<i64, f64> = Default::default();
        for k in 1..=left as u32 {
            for o in offers {
                for (price, count, times) in self.coming(o, k) {
                    let v = worth(self, o.item).power * count / price;
                    if v <= value { continue; }
                    let mut times = times;
                    // nothing is held for more than the goal can still use
                    let left = missing.entry(o.item).or_insert_with(|| self.shortage(o.item).unwrap_or(f64::INFINITY));
                    times = times.min((*left / count).ceil()).max(0.0);
                    *left -= count * times;
                    if times <= 0.0 { continue; }
                    cost += price * times;
                    listed.push((self.day + k, o.item, v / value.max(1e-9)));
                }
            }
            let short = cost - income * k as f64;
            if short > need { (need, upto, at_need) = (short, self.day + k, listed.len()); }
        }
        let hold = self.hold(DAWN);
        if need <= hold { return (hold, if hold > 0.0 { format!("keeping {hold:.0} Dawnium for the next rank") } else { String::new() }); }
        let mut items: Vec<(u32, i64, f64)> = listed[..at_need].to_vec();
        items.sort_by(|a, b| b.2.total_cmp(&a.2));
        let mut seen = std::collections::HashSet::new();
        let names: Vec<String> = items.iter().filter(|x| seen.insert(x.1)).take(3)
            .map(|x| format!("{} on day {} ({:.1}x as good)", item_name(x.1), x.0, x.2.min(99.0))).collect();
        (need, format!("keeping {need:.0} Dawnium for better offers up to day {upto}: {}; about {income:.0} a day comes in meanwhile", names.join(", ")))
    }

    // ---------------------------------------------------------------- materials for next season
    /// An item to keep from season levels (they end at the reset): what the next rank's permanent steps need and
    /// income cannot earn again before they open. Essence: skills. Ore and Rolla: gear. Rolla and sand: relics.
    /// Treats: Fantomon levels.
    pub(crate) fn next_season_need(&self, item: i64) -> f64 {
        let m = model();
        let top = self.season_top();
        let (_, left, next_len) = self.horizon();
        let (Some(next), Some(season)) = (m.ranks.get(top + 1), m.seasons.iter().find(|s| s.end > self.day)) else { return 0.0 };
        let now = &m.ranks[top];
        let mut need = 0.0;
        if item == BE {
            need += (self.slot.max(now.level_limit)..next.level_limit).filter_map(|lv| m.slot.get(&lv)).map(|v| v * skill_slots()).sum::<f64>();
        }
        for up in self.up.max(now.equip_cap) + 1..=next.equip_cap {
            if let Some(c) = m.upg.get(&up) { need += c.iter().filter(|x| x.0 == item).map(|x| x.1).sum::<f64>() * self.pieces(); }
        }
        let cap = |sub: &str| badges::tables().slot_cap(sub).unwrap_or(1);
        for (_, mats) in m.level_costs.iter().filter(|x| x.0 > self.relic_lv.max(cap(&now.sub)) && x.0 <= cap(&next.sub)) {
            need += mats.iter().filter(|x| x.0 == item).map(|x| x.1).sum::<f64>() * RELIC_COUNT;
        }
        if let Some(&(_, xp)) = treats().iter().find(|x| x.0 == item) {
            let exp = m.pet_exp.get(next.pet_cap as usize).copied().unwrap_or(0.0);
            need += (exp - self.pet_xp.max(m.pet_exp.get(now.pet_cap as usize).copied().unwrap_or(0.0))).max(0.0) / xp;
        }
        if need <= 0.0 { return 0.0; }
        // the next season's ranks share its length
        let steps = m.seasons.iter().find(|s| s.start == season.end).and_then(|s| m.ranks.iter().position(|r| r.sub == s.sub))
            .map_or(1, |x| x.saturating_sub(top).max(1));
        (need - self.rate(item) * (left + next_len / steps as f64)).max(0.0)
    }

    // ---------------------------------------------------------------- stamina
    /// Stamina to leave unspent now: when only the opening day of the next rank is missing, stamina spent after the
    /// promotion farms more, if that beats the regeneration lost by holding it (regeneration stops at 300).
    pub(crate) fn stamina_bank(&self) -> (f64, String) {
        let none = (0.0, String::new());
        let Some((cost, level, day)) = self.promo_cost() else { return none };
        if day == u32::MAX || day <= self.day || self.level() < level || !cost.iter().all(|(i, v)| self.have(*i) >= *v) { return none; }
        let next = &model().ranks[self.idx + 1];
        let gain = next.mult / self.mult() - 1.0;
        if gain <= 0.0 { return none; }
        // A: the next session starts at 08:00
        let hours = ((day - self.day) as f64 * 24.0 + 8.0 - self.hour as f64).max(0.0);
        let regen = self.regen() * hours;
        let lost = |bank: f64| (bank + regen - stamina_cap()).clamp(0.0, regen);
        let free = (stamina_cap() - regen).max(0.0).min(self.stamina);
        let all = self.stamina.min(STAMINA_HOLD);
        let bank = if gain * all - lost(all) > gain * free - lost(free) { all } else { free };
        if bank < stamina_cost() { return none; }
        (bank, format!("keeping {bank:.0} stamina for {} in {hours:.0} h: farming pays {:.0}% more there, regeneration lost {:.0}", next.name, gain * 100.0, lost(bank)))
    }

    /// Whether `item` is stamina (granted stamina is banked, not spent on the spot).
    pub(crate) fn grant(&mut self, item: i64, n: f64) -> bool {
        if item != STAMINA { return false; }
        self.stamina = (self.stamina + n).min(STAMINA_HOLD);
        true
    }
}
