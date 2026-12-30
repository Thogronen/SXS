//! Trading Post timing: what is open on a server day and whether a seen price is worth taking.
//! Prices and opening days are table values; whether anyone buys is up to the players.

use super::model::{model, Trade};

/// Where a price sits in the item's band: 0 = lowest, 1 = highest.
pub fn band(t: &Trade, price: f64) -> f64 { if t.max > t.min { (price - t.min) / (t.max - t.min) } else { 0.5 } }

/// Sell in the top third of the band (or at the standard price when it cannot move), buy in the bottom third.
pub fn signal(t: &Trade, price: f64) -> &'static str {
    if t.fixed { return "fixed price: sell when convenient"; }
    let b = band(t, price);
    if b >= 2.0 / 3.0 { "sell" } else if b <= 1.0 / 3.0 { "buy / hold" } else { "wait" }
}

/// Server days on which more items open for trade, with how many and of which kinds.
pub fn openings() -> Vec<(u32, Vec<(String, usize)>)> {
    let mut out: std::collections::BTreeMap<u32, std::collections::BTreeMap<String, usize>> = Default::default();
    for t in &model().market { *out.entry(t.opens).or_default().entry(t.kind.clone()).or_insert(0) += 1; }
    out.into_iter().map(|(d, k)| (d, k.into_iter().collect())).collect()
}

/// Marginal tax rate (fraction) from TbTradeTaxRateInfo for a Dawnium sale given monthly gross income so far.
pub fn tax_rate(source: &str, monthly_income: f64, privilege: bool) -> f64 {
    for (src, money, lo, hi, norm, priv_) in &model().trade_tax {
        if src == source && *money == 2 && monthly_income >= *lo && (*hi < 0.0 || monthly_income <= *hi) {
            return if privilege { *priv_ } else { *norm };
        }
    }
    if privilege { 0.05 } else { 0.10 }
}

/// Net Dawnium received for selling `gross` when `monthly_income` has already been sold this month (piecewise across brackets).
pub fn net_sale(source: &str, gross: f64, monthly_income: f64, privilege: bool) -> f64 {
    let mut left = gross.max(0.0);
    let mut at = monthly_income.max(0.0);
    let mut net = 0.0;
    let brackets: Vec<_> = model().trade_tax.iter().filter(|b| b.0 == source && b.1 == 2).collect();
    if brackets.is_empty() { return gross * (1.0 - if privilege { 0.05 } else { 0.10 }); }
    for b in brackets {
        if left <= 0.0 { break; }
        let hi = if b.3 < 0.0 { f64::INFINITY } else { b.3 + 1.0 };
        if at >= hi { continue; }
        let room = (hi - at.max(b.2)).min(left);
        let rate = if privilege { b.5 } else { b.4 };
        net += room * (1.0 - rate);
        at += room;
        left -= room;
    }
    net
}
