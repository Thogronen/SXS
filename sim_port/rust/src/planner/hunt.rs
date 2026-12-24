//! The weekly Grand Treasure Hunt: each hunt sells its goods once each, on tiers that open with the energy spent in
//! that hunt. Energy is kept between hunts (A: from its item text; not seen in play), so a day's choice is between
//! buying now and saving for a later hunt's top tier: the best spend over the next hunts is worked out together.
use super::model::{model, Hunt};
use super::walk::State;

/// Hunts looked at together, and the energy step they are compared in (prices are multiples of it).
const AHEAD: usize = 4;
const STEP: f64 = 40.0;
/// Most energy worth telling apart.
const CAP: usize = 400;

/// Best basket found for `budget`: (value, spent, goods in buying order). Each tier is tried as the one to reach:
/// climb to it with the best value per energy, take its best good, then fill with what is left.
fn basket(h: &Hunt, values: &[f64], budget: f64, spent: f64, bought: u64) -> (f64, f64, Vec<usize>) {
    let mut best = (0.0, 0.0, vec![]);
    for target in 0..h.tiers.len() {
        let (mut left, mut sp, mut got, mut value, mut buys) = (budget, spent, bought, 0.0, vec![]);
        let mut took_top = false;
        loop {
            let open = |k: usize, sp: f64, got: u64| got & (1 << k) == 0 && h.tiers[h.goods[k].level] <= sp;
            let climbing = sp < h.tiers[target];
            let top = (!climbing && !took_top).then(|| (0..h.goods.len())
                .filter(|&k| open(k, sp, got) && h.goods[k].level == target && h.goods[k].price <= left && values[k] > 0.0)
                .max_by(|&a, &b| values[a].total_cmp(&values[b]))).flatten();
            if !climbing { took_top = true; }
            let pick = top.or_else(|| (0..h.goods.len())
                .filter(|&k| open(k, sp, got) && h.goods[k].price <= left && (climbing || values[k] > 0.0))
                .max_by(|&a, &b| (values[a] / h.goods[a].price).total_cmp(&(values[b] / h.goods[b].price))));
            let Some(k) = pick else { break };
            got |= 1 << k;
            left -= h.goods[k].price;
            sp += h.goods[k].price;
            value += values[k];
            buys.push(k);
        }
        let cost = budget - left;
        if value > best.0 || (value == best.0 && cost < best.1) { best = (value, cost, buys); }
    }
    best
}

impl State {
    pub(crate) fn hunt_day(&mut self) {
        let m = model();
        let Some(at) = m.hunt.iter().position(|h| h.day <= self.day && self.day < h.day + h.days) else { return };
        let h = &m.hunt[at];
        if self.hunt_on != at as u32 + 1 {
            (self.hunt_on, self.hunt_spent, self.hunt_bought) = (at as u32 + 1, 0.0, 0);
        }
        // A: every task done; the two one-off ones on the hunt's 2nd and 5th day
        let gain = |d: u32| h.daily + if d == 1 || d == 4 { h.once / 2.0 } else { 0.0 };
        let d = self.day - h.day;
        self.give(h.item, gain(d));
        let to_come: f64 = (d + 1..h.days).map(gain).sum();
        let worths = |me: &State, h: &Hunt| -> Vec<f64> { h.goods.iter().map(|g| me.worth(g.item).power * g.count).collect() };
        let now = worths(self, h);
        let total = self.have(h.item) + to_come;
        // later[e]: the most the coming hunts give when e steps of energy are carried into them
        let mut later = vec![0.0f64; CAP + 1];
        for next in m.hunt[at + 1..].iter().take(AHEAD - 1).rev() {
            let values = worths(self, next);
            let free = next.daily * next.days as f64 + next.once;
            let baskets: Vec<(f64, f64)> = (0..=CAP).map(|e| { let b = basket(next, &values, e as f64 * STEP, 0.0, 0); (b.0, b.1) }).collect();
            later = (0..=CAP).map(|carried| {
                let have = ((carried as f64 * STEP + free) / STEP) as usize;
                (0..=have.min(CAP)).map(|e| baskets[e].0 + later[(((have as f64 * STEP - baskets[e].1) / STEP) as usize).min(CAP)]).fold(0.0, f64::max)
            }).collect();
        }
        // how much to spend in this hunt: what it brings now plus what the rest brings later
        let mut best: (f64, Vec<usize>) = (f64::MIN, vec![]);
        for e in 0..=((total / STEP) as usize).min(CAP) {
            let (value, cost, buys) = basket(h, &now, e as f64 * STEP, self.hunt_spent, self.hunt_bought);
            let v = value + later[(((total - cost) / STEP) as usize).min(CAP)];
            if v > best.0 { best = (v, buys); }
        }
        for k in best.1 {
            let g = &h.goods[k];
            if g.price > self.have(h.item) { break; }
            self.give(h.item, -g.price);
            self.hunt_spent += g.price;
            self.hunt_bought |= 1 << k;
            let name = m.items.get(&g.item).cloned().unwrap_or_default();
            self.note(format!("Grand Treasure Hunt tier {}: {name} x{:.0} for {:.0} energy", g.level + 1, g.count, g.price));
            self.use_item(g.item, g.count);
        }
    }
}
