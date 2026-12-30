//! How spending is judged: what a unit of an item is worth over time, what is held back, and why.
//! The rules are written out in notes/decision_engine.md. Everything here is derived from the tables and the
//! account's own history.
use std::collections::HashMap;
use super::model::{model, DawnOffer, Rank};
use super::walk::{State, BE, DAWN, ORE, REFINED, ROLLA, SANDS, skill_slots, stamina_cap, stamina_cost, treats, STAMINA, STELL, TOOL_FRUIT};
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
        (need - self.paid(ROLLA) - self.rate(ROLLA) * wait).max(0.0)
    }

    pub(crate) fn goal_reached(&self) -> bool { self.idx >= self.season_top() }

    fn rate(&self, item: i64) -> f64 { self.flow.get(&item).map_or(0.0, |f| f.0) / self.day.max(1) as f64 }

    /// How many units of a capped item are still missing for everything the season's top rank allows, after what is
    /// held and what income should bring before the season ends. None = nothing caps it.
    fn shortage(&self, item: i64) -> Option<f64> {
        let m = model();
        let (_, left, _) = self.horizon();
        let top = self.season_top();
        // materials and tools are never cut off here: the walk over the upgrades ahead (`reach`) says what more of one
        // is still worth, over a longer goal than this season's caps
        if let Some(&(_, xp)) = treats().iter().find(|x| x.0 == item) {
            let cap = m.pet_exp.get(m.ranks[top].pet_cap as usize).copied().unwrap_or(0.0);
            // a real account levels all four slots, so all four need treats
            let need = cap - self.pet_xp + if self.real.team.is_some() { self.slot_xp.iter().map(|x| (cap - x).max(0.0)).sum() } else { 0.0 };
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
        let (g, left) = self.plan_to();
        self.at_time(g, left, false)
    }

    /// This account at rank `g`, `days` from now: every upgrade the rank allows taken and what income brings until then
    /// in prayers, pulls and affinity. `treats`: Fantomons are only as far as the treats coming by then take them.
    fn at_time(&self, g: usize, days: f64, treats_only: bool) -> State {
        let m = model();
        let top = &m.ranks[g];
        let mut t = self.clone_light();
        t.idx = g;
        t.xp = t.xp.max(m.level_exp.get(top.level_limit as usize).copied().unwrap_or(t.xp));
        (t.gear_part, t.slot_part, t.relic_part) = (0, 0, 0);
        t.up = t.up.max(top.equip_cap);
        t.slot = t.slot.max(top.level_limit);
        t.relic_lv = t.relic_lv.max(badges::tables().slot_cap(&top.sub).unwrap_or(1));
        let coming = |i: i64| self.have(i) + self.rate(i) * days;
        let cap = m.pet_exp.get(top.pet_cap as usize).copied().unwrap_or(0.0);
        let fed = if treats_only { cap.min(t.pet_xp + treats().iter().map(|(i, x)| coming(*i) * x).sum::<f64>()) } else { cap };
        if treats_only && t.real.team.is_some() {
            // the treats coming by then are shared over the slots as they would be fed
            for &(i, x) in treats() {
                let more = (coming(i) - t.have(i)).floor();
                if more > 0.0 { t.give(i, more); }
                t.feed_slots(i, x);
            }
        } else {
            t.pet_xp = t.pet_xp.max(fed);
        }
        if !treats_only { t.slot_xp = t.slot_xp.map(|x| x.max(cap)); }
        t.pulls((coming(STELL) / 10.0) as u32 * 10);
        if t.level() >= m.pet_roll.level { t.pet_rolls += coming(m.pet_roll.item).floor(); }
        t.affinity_fp *= 1.0 + days / self.day.max(1) as f64;
        t.gift_fp = t.gift_fp.map(|x| x * (1.0 + days / self.day.max(1) as f64));
        t.relic_stats();
        t
    }

    /// The account today, in a few weeks and months, and at the end of the long run.
    fn timeline(&self) -> std::rc::Rc<Vec<(f64, State, f64)>> {
        let now = (self.day, self.level(), self.idx);
        if let Some((k, line)) = &*self.line.borrow() { if *k == now { return line.clone(); } }
        let m = model();
        let far = self.long_run();
        let line: Vec<(f64, State, f64)> = [0.0, 30.0, 120.0, 360.0, far].into_iter().filter(|t| *t <= far).map(|t| {
            // a rank's caps open with its era
            let day = self.day + t as u32;
            let g = m.ranks.iter().enumerate().filter(|(i, r)| *i <= self.idx || (r.equip_cap > 0 && self.era_day(r.era).is_some_and(|d| d <= day)))
                .map(|x| x.0).max().unwrap_or(self.idx);
            let a = self.at_time(g, t, true);
            let p = a.power();
            (t, a, p)
        }).collect();
        let line = std::rc::Rc::new(line);
        *self.line.borrow_mut() = Some((now, line.clone()));
        line
    }

    /// The Power held `t` days from now, along the timeline.
    fn power_at(&self, t: f64) -> f64 {
        let line = self.timeline();
        let k = line.iter().position(|x| x.0 >= t).unwrap_or(line.len() - 1);
        if k == 0 { return line[0].2; }
        let (a, b) = (&line[k - 1], &line[k]);
        a.2 + (b.2 - a.2) * ((t - a.0) / (b.0 - a.0).max(1.0)).clamp(0.0, 1.0)
    }

    /// What `gain` (the Power something adds to the account of a given day) is worth over the long run: the gain as a
    /// share of the Power held then, averaged over every day, in goal Power like every other value. What income would
    /// bring anyway stops counting when it arrives.
    fn over_run(&self, key: i64, goal_power: f64, gain: impl Fn(&State, f64) -> f64) -> f64 {
        self.kept(key, || {
            let line = self.timeline();
            let at = |x: &(f64, State, f64)| gain(&x.1, x.2) / x.2.max(1.0);
            let (mut sum, mut last) = (0.0, (line[0].0, at(&line[0])));
            for x in line.iter().skip(1) {
                let v = at(x);
                sum += (last.1 + v) / 2.0 * (x.0 - last.0);
                last = (x.0, v);
            }
            goal_power * if last.0 > 0.0 { sum / last.0 } else { last.1 }
        })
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
            return self.over_time(goal, item);
        }
        // a tool: its hits' payout at the next rank, which most held tools wait for (`tool_share`)
        if let Some((_, pays)) = m.mop_up.iter().find(|x| x.0 == item) {
            let mult = m.ranks.get(self.idx + 1).filter(|r| self.era_day(r.era).is_some()).map_or(self.mult(), |r| r.mult);
            return pays.iter().map(|(i, scaled, flat)| (scaled * mult + flat) * self.goal_value(*i, goal, depth)).sum();
        }
        if item == STAMINA {
            return [ROLLA, ORE, BE].iter().map(|i| super::walk::tap(*i) * self.mult() / stamina_cost() * self.goal_value(*i, goal, depth)).fold(0.0, f64::max);
        }
        if item == DAWN { return self.dawn_rate; }
        let more = |a: &State, was: f64, f: &dyn Fn(&mut State)| { let mut t = a.clone_light(); f(&mut t); (t.power() - was).max(0.0) };
        if item == STELL && self.gate_met() { return 0.0; }
        if item == STELL { return self.over_run(item, full, |a, p| more(a, p, &|t| t.pulls(10)) / 10.0); }
        if item == m.pet_roll.item {
            return self.over_run(item, full, |a, p| if a.level() >= m.pet_roll.level { more(a, p, &|t| t.pet_rolls += 10.0) / 10.0 } else { 0.0 });
        }
        if let Some(b) = badges::tables().badge(item) {
            return self.over_run(item, full, |a, _| a.badge_gain(b, self.have(item) + self.rate(item) * self.horizon().1));
        }
        if let Some(harvest) = m.crops.get(&item) { return harvest.iter().map(|(i, v)| self.goal_value(*i, goal, depth + 1) * v).sum(); }
        // an ability-tree material: what a pile of it buys on the held Fantomons' trees, along the way
        if [153, 154, 155].contains(&(item / 10)) && item % 10 < 3 && (at.real.team.is_none() || !at.real.trees.is_empty()) {
            return self.over_run(item, full, |a, p| more(a, p, &|t| { t.give(item, 60.0); t.feed_trees(); }) / 60.0);
        }
        if let Some(&(_, xp)) = treats().iter().find(|x| x.0 == item) {
            if at.real.team.is_some() {
                return self.over_run(item, full, |a, p| more(a, p, &|t| { t.give(item, 200.0); t.feed_slots(item, xp); }) / 200.0);
            }
            return self.over_run(item, full, |a, p| {
                let cap = m.pet_exp.get(m.ranks[a.idx].pet_cap as usize).copied().unwrap_or(0.0);
                more(a, p, &|t| t.pet_xp = t.pet_xp.max(cap.min(t.pet_xp + xp * 10.0))) / 10.0
            });
        }
        if m.gifts.contains_key(&item) { return self.over_run(item, full, |a, p| more(a, p, &|t| t.gift(item, 10.0)) / 10.0); }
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
        let more = |a: &State, was: f64| { let mut t = a.clone_light(); t.give(item, 1.0); t.level_classes(); (t.power() - was).max(0.0) };
        self.over_run(item, full, more)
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
            // season relic levels take sand too, each a level on every slot
            let relic: Vec<Vec<(i64, f64)>> = (self.relic_season..last(&x.relic_cap)).filter_map(|k| x.relic_cost.get(k as usize)).map(|c| c.iter().map(|&(i, v)| match SANDS.iter().position(|y| *y == i) { Some(k) => (SANDS[0], v * RELIC_SLOTS * 5f64.powi(k as i32)), None => (i, v * RELIC_SLOTS) }).collect()).collect();
            for (track, steps) in [(0, gear), (1, skill), (2, relic)] {
                let n = steps.len();
                if n == 0 { continue; }
                let each = self.kept(-(110 + track as i64), || {
                    let mut t = self.clone_light();
                    match track { 0 => t.gear_season += n as u32, 1 => t.skill_season += n as u32, _ => t.relic_season += n as u32 }
                    (t.pact_gain() - self.pact_gain()).max(0.0) / n as f64
                });
                out[track].extend(steps.into_iter().map(|c| (c, each)));
            }
        }
        out
    }

    /// What one more unit of a material is worth over time: the upgrades reachable on each later day with and without
    /// a week's income of it extra, as free income comes in and rank caps open, averaged over every day of the long
    /// run. More of a material that stays short counts in full; one that income would bring anyway counts for the days
    /// it is had sooner.
    fn over_time(&self, goal: &(State, f64), item: i64) -> f64 {
        let ahead = self.ahead(goal);
        let week = if item == SANDS[0] { SANDS.iter().enumerate().map(|(k, i)| self.rate(*i) * 5f64.powi(k as i32)).sum::<f64>() } else { self.rate(item) };
        let block = (week * 7.0).max(1000.0);
        let far = self.long_run();
        let (mut sum, mut last) = (0.0, (0.0, 0.0));
        for t in [0.0, 3.0, 7.0, 14.0, 30.0, 60.0, 120.0, 240.0, 480.0, f64::MAX] {
            let t = f64::min(t, far);
            let lines = self.open_by(&ahead, t);
            let base = self.reach(&lines, None, t).0;
            // as a share of the Power held then, so every day of growth counts alike; in goal Power like other values
            let more = (self.reach(&lines, Some((item, block)), t).0 - base).max(0.0) * goal.1 / self.power_at(t).max(1.0);
            if t > 0.0 { sum += (last.1 + more) / 2.0 * (t - last.0); }
            last = (t, more);
            if t >= far { break; }
        }
        sum / far / block
    }

    /// Days in the long run: to the last season the tables date.
    fn long_run(&self) -> f64 {
        let end = model().seasons.iter().filter(|s| s.end != u32::MAX).map(|s| s.end).max().unwrap_or(0);
        (end.saturating_sub(self.day) as f64).max(self.horizon().0)
    }

    /// The steps of `ahead` whose caps are open `t` days from now (a rank's caps open with its era); a season's levels
    /// stay listed after them.
    fn open_by(&self, ahead: &[Vec<(Vec<(i64, f64)>, f64)>; 3], t: f64) -> [Vec<(Vec<(i64, f64)>, f64)>; 3] {
        let m = model();
        let day = self.day + t as u32;
        let goal = self.plan_to().0;
        let mut caps = (0u32, 0u32, 0u32);
        for (i, r) in m.ranks.iter().enumerate().take(goal + 1) {
            if i > self.idx && !self.era_day(r.era).is_some_and(|d| d <= day) { continue; }
            caps = (caps.0.max(r.equip_cap), caps.1.max(r.level_limit), caps.2.max(badges::tables().slot_cap(&r.sub).unwrap_or(1)));
        }
        let top = &m.ranks[goal];
        let relics = |cap: u32| m.level_costs.iter().filter(|x| x.0 > self.relic_lv && x.0 <= cap).count();
        let permanent = [top.equip_cap.saturating_sub(self.up) as usize, top.level_limit.saturating_sub(self.slot) as usize,
            relics(badges::tables().slot_cap(&top.sub).unwrap_or(1))];
        let open = [caps.0.saturating_sub(self.up) as usize, caps.1.saturating_sub(self.slot) as usize, relics(caps.2)];
        std::array::from_fn(|l| ahead[l].iter().take(open[l].min(permanent[l])).chain(ahead[l].iter().skip(permanent[l])).cloned().collect())
    }

    /// A material held, in held tools, and coming in over `ahead` days.
    fn held_and_coming(&self, item: i64, ahead: f64) -> f64 {
        let m = model();
        let top = self.plan_to().0;
        if item == SANDS[0] { return SANDS.iter().enumerate().map(|(k, i)| self.one(*i, ahead) * 5f64.powi(k as i32)).sum(); }
        let mult = m.ranks[top].mult;
        let tools: f64 = m.mop_up.iter().map(|(t, pays)| self.have(*t) * pays.iter().filter(|x| x.0 == item).map(|x| x.1 * mult + x.2).sum::<f64>()).sum();
        self.one(item, ahead) + tools
    }
    fn one(&self, item: i64, days: f64) -> f64 { self.have(item) + self.rate(item) * days }

    /// Spend everything held and coming on the steps ahead, the most Power for the share of the materials it takes
    /// first, buying what is short with Rolla at the general shop. Returns the Power reached and what had to be bought.
    pub(crate) fn reach(&self, lines: &[Vec<(Vec<(i64, f64)>, f64)>; 3], extra: Option<(i64, f64)>, days: f64) -> (f64, HashMap<i64, f64>) {
        let m = model();
        const MATS: [i64; 5] = [ROLLA, ORE, REFINED, BE, SANDS[0]];
        let at = |i: i64| MATS.iter().position(|x| *x == i);
        let mut have = MATS.map(|i| self.held_and_coming(i, days) + extra.filter(|x| x.0 == i).map_or(0.0, |x| x.1));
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
        self.reach(&self.ahead(&at), None, self.plan_to().1).1
    }

    /// Power at the goal one unit of `item` adds (see `goal_value`).
    pub(crate) fn worth(&self, item: i64) -> Worth {
        let m = model();
        let now = (self.day, self.level(), self.idx);
        if self.prices.borrow().0 != now { *self.prices.borrow_mut() = (now, Default::default()); }
        if let Some(v) = self.prices.borrow().1.get(&item).copied() { return Worth { power: v }; }
        let at = self.goal_state();
        // a recipe: every cook it allows this season, each a permanent stat gain
        if let Some((k, d)) = m.dishes.iter().enumerate().find(|(_, d)| d.recipe == item && item != 0) {
            let v = if self.knows(d) { 0.0 } else {
                let cooks = self.cooks_possible(d, -1, self.horizon().1).floor() as u32;
                self.over_run(item, at.1, |a, p| { let mut t = a.clone_light(); t.cooked[k] += cooks; (t.power() - p).max(0.0) })
            };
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
    #[track_caller]
    pub(crate) fn grant(&mut self, item: i64, n: f64) -> bool {
        if item != STAMINA { return false; }
        self.book(item, n);
        self.stamina = (self.stamina + n).min(STAMINA_HOLD);
        true
    }
}
