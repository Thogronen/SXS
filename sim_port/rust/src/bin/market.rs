//! `market <server day> ["Item name=price" ...]`: opening days, the next era, and a signal per price seen.
use sxs_sim::planner::{market, model::model};

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let Some(day) = args.first().and_then(|a| a.parse::<u32>().ok()) else { eprintln!("market <server day> [\"Item=price\" ...]"); std::process::exit(1) };
    for (d, kinds) in market::openings() {
        if d >= day { println!("day {d}: {}", kinds.iter().map(|(k, n)| format!("{n} {k}")).collect::<Vec<_>>().join(", ")); }
    }
    for a in &args[1..] {
        let Some((name, price)) = a.split_once('=') else { continue };
        let Ok(price) = price.parse::<f64>() else { continue };
        match model().market.iter().find(|t| t.name.eq_ignore_ascii_case(name)) {
            Some(t) => println!("{}: {} (band {:.0}-{:.0} a unit, standard {:.0}){}", t.name, market::signal(t, price), t.min, t.max, t.std,
                if t.rank_locked { "; only tradeable at its own rank, so sell before you promote" } else { "" }),
            None => println!("{name}: not on the Trading Post"),
        }
    }
}
