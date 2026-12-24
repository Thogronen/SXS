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
