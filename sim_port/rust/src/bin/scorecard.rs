//! Scores the planner so two versions of it can be compared fairly.
//!   scorecard [days=214] [runs=8] [jobs=4] [class=<name>] [save=<file>] [against=<file>]
//! One run swings a lot on changes too small to matter, so the account is played `runs` times, each with a
//! trifle more Rolla at the start (run 0 is untouched), and the runs are averaged. `against` compares with a file
//! written by `save`, on the same days, and says whether the difference is larger than the swing between runs.

use std::env;
use std::process::{Command, Stdio};
use sxs_sim::planner::walk::Class;
use sxs_sim::planner::{plan, State};

/// Rolla added per run number: far under one day's income.
const NUDGE: f64 = 1000.0;
const ROLLA: i64 = 1;

/// One playthrough: Power at the end of every day, and the things worth knowing at the end.
#[derive(Default, Clone)]
struct Run { power: Vec<f64>, regions: f64, last_island: f64, seasons: Vec<f64>, fights: f64 }

fn play(days: u32, k: u32, class: Class) -> Run {
    let mut start = State::new_day1();
    start.class = class;
    start.give(ROLLA, k as f64 * NUDGE);
    let mut run = Run::default();
    let end = plan(start, days, 4, |s| {
        let r = s.record();
        run.power.push(r.power);
        run.regions = r.cleared as f64;
    });
    run.last_island = end.islands().iter().map(|x| x.1 as f64).fold(0.0, f64::max);
    run.fights = end.fight_worth(&end.relic_pulls) / 100.0;
    run.seasons = end.past_seasons.iter().map(|x| x.3 as f64).collect();
    run
}

fn line(r: &Run) -> String {
    let list = |v: &[f64]| v.iter().map(|x| x.to_string()).collect::<Vec<_>>().join(",");
    format!("{};{};{};{};{}", list(&r.power), r.regions, r.last_island, list(&r.seasons), r.fights)
}

fn read(text: &str) -> Run {
    let list = |v: &str| v.split(',').filter_map(|x| x.parse().ok()).collect::<Vec<f64>>();
    let p: Vec<&str> = text.trim().split(';').collect();
    assert!(p.len() >= 4, "not a run line: {text:.80}");
    Run { power: list(p[0]), regions: p[1].parse().unwrap(), last_island: p[2].parse().unwrap(), seasons: list(p[3]), fights: p.get(4).and_then(|v| v.parse().ok()).unwrap_or(0.0) }
}

fn mean(v: impl Iterator<Item = f64>) -> f64 {
    let (n, total) = v.fold((0.0, 0.0), |a, x| (a.0 + 1.0, a.1 + x));
    total / f64::max(n, 1.0)
}

/// Every day counts the same: the average of the daily logarithms, so a large late Power does not outvote the early days.
fn growth(r: &Run) -> f64 { mean(r.power.iter().map(|p| p.max(1.0).ln())) }

fn report(name: &str, runs: &[Run]) {
    let days = runs[0].power.len();
    let seasons = (0..runs[0].seasons.len()).map(|i| format!("season {} score {:.0}", i + 1, mean(runs.iter().filter_map(|r| r.seasons.get(i).copied())))).collect::<Vec<_>>().join(", ");
    println!("{name}: {} runs of {days} days", runs.len());
    println!("  Power on an average day {:.0}, on day {days} {:.0}", mean(runs.iter().flat_map(|r| r.power.iter().copied())), mean(runs.iter().map(|r| r.power[days - 1])));
    println!("  worn relics add {:.1}% in the class's fights at the end", mean(runs.iter().map(|r| r.fights)));
    println!("  regions cleared {:.1}, last island opened day {:.1}{}{seasons}", mean(runs.iter().map(|r| r.regions)), mean(runs.iter().map(|r| r.last_island)), if seasons.is_empty() { "" } else { ", " });
}

/// The difference between two sets of runs, and how far chance alone could move it (two standard errors).
fn difference(a: &[f64], b: &[f64]) -> (f64, f64) {
    let spread = |v: &[f64]| { let m = mean(v.iter().copied()); v.iter().map(|x| (x - m).powi(2)).sum::<f64>() / (v.len().max(2) - 1) as f64 / v.len() as f64 };
    (mean(a.iter().copied()) - mean(b.iter().copied()), 2.0 * (spread(a) + spread(b)).sqrt())
}

fn compare(new: &[Run], old: &[Run]) {
    let days = new[0].power.len();
    assert!(days == old[0].power.len(), "the two were not played for the same number of days");
    let row = |label: &str, f: &dyn Fn(&Run) -> f64, percent: bool| {
        let (a, b): (Vec<f64>, Vec<f64>) = (new.iter().map(f).collect(), old.iter().map(f).collect());
        let (d, noise) = difference(&a, &b);
        // logarithms read as percentages
        let (d, noise) = if percent { ((d.exp() - 1.0) * 100.0, (noise.exp() - 1.0) * 100.0) } else { (d, noise) };
        let unit = if percent { "%" } else { "" };
        println!("  {label}: {d:+.1}{unit} (chance alone: {noise:.1}{unit}) {}", if d.abs() > noise { "REAL" } else { "not told apart" });
    };
    println!("change against the saved score");
    row("growth, every day counted the same", &growth, true);
    row("Power over the last 30% of days", &|r| mean(r.power[days * 7 / 10..].iter().map(|p| p.max(1.0).ln())), true);
    row("regions cleared", &|r| r.regions, false);
    if old.iter().all(|r| r.fights > 0.0) { row("worn relics in the class's fights (points of %)", &|r| r.fights, false); }
    row("day the last island opened", &|r| r.last_island, false);
    for i in 0..new[0].seasons.len().min(old[0].seasons.len()) {
        row(&format!("season {} score", i + 1), &|r| r.seasons.get(i).copied().unwrap_or(0.0), false);
    }
}

fn main() {
    let args: Vec<String> = env::args().skip(1).collect();
    let get = |k: &str| args.iter().find_map(|a| a.strip_prefix(k).and_then(|v| v.strip_prefix('=')));
    let num = |k: &str, or: u32| get(k).and_then(|v| v.parse().ok()).unwrap_or(or);
    let days = num("days", 214);
    let class = get("class").map_or(Class::Sorcerer, |c| Class::parse(c).expect("class=sorcerer|sage|knight|duelist|any"));
    // a child process plays one run: the planner keeps some values between questions, so runs do not share a process
    if let Some(k) = get("run") { println!("{}", line(&play(days, k.parse().expect("run=<n>"), class))); return; }
    let (runs, jobs) = (num("runs", 8).max(2), num("jobs", 4).max(1));
    let me = env::current_exe().expect("own path");
    let mut out: Vec<Run> = vec![];
    for group in (0..runs).collect::<Vec<_>>().chunks(jobs as usize) {
        let started: Vec<_> = group.iter().map(|k| Command::new(&me).arg(format!("run={k}")).arg(format!("days={days}")).arg(format!("class={class:?}")).stdout(Stdio::piped()).stderr(Stdio::null()).spawn().expect("start run")).collect();
        for child in started {
            let done = child.wait_with_output().expect("run");
            assert!(done.status.success(), "a run failed");
            out.push(read(&String::from_utf8_lossy(&done.stdout)));
        }
    }
    report("this planner", &out);
    if let Some(path) = get("save") { std::fs::write(path, out.iter().map(line).collect::<Vec<_>>().join("\n")).expect("save"); }
    if let Some(path) = get("against") {
        let old: Vec<Run> = std::fs::read_to_string(path).expect("saved score").lines().map(read).collect();
        report("saved", &old);
        compare(&out, &old);
    }
}
