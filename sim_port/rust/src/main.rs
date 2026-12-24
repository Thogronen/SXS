use std::collections::HashMap;
use std::time::Instant;
use sxs_sim::json;
use sxs_sim::search::{recommend, show, Runner};
use sxs_sim::{chooser_case, run_fight, Model, Scratch};

fn load(p: &str) -> String { std::fs::read_to_string(p).unwrap_or_else(|e| panic!("{}: {}", p, e)) }

fn main() {
    let args: Vec<String> = std::env::args().collect();
    let dir = std::env::var("SXS_DATA").unwrap_or_else(|_| "../data".to_string());
    let cmd = args.get(1).map(|s| s.as_str()).unwrap_or("help");
    let m = Model::build(&load(&format!("{}/sxs_sim.json", dir)));
    let ids = &m.ids;
    let charms: Vec<i32> = m.data.get("search").get("equipped").arr().iter().map(|n| ids[n.s()]).collect();
    match cmd {
        "chooser" => {
            let r = json::parse(&load(&format!("{}/reference.json", dir)));
            let mut sc = Scratch::new(); let (mut bad, mut n, mut moved) = (0, 0, 0);
            for c in r.get("chooser_cases").arr() {
                n += 1;
                let got = chooser_case(&m, &mut sc, c);
                let want: Option<Vec<[i32; 4]>> = if c.get("tie").is_null() { None } else { Some(c.get("tie").arr().iter().map(|t| { let a = t.arr(); [a[0].arr()[0].i(), a[0].arr()[1].i(), a[1].arr()[0].i(), a[1].arr()[1].i()] }).collect()) };
                let norm = |v: Option<Vec<[i32; 4]>>| v.map(|mut v| { v.sort(); v });
                if want.is_some() { moved += 1; }
                if norm(got) != norm(want) { bad += 1; }
            }
            println!("chooser cases {} (with a move: {}), mismatches {}", n, moved, bad);
        }
        "fights" => {
            let r = json::parse(&load(&format!("{}/reference.json", dir)));
            let mut sc = Scratch::new(); let mut worst = 0.0f64;
            for f in r.get("python_fights").arr() {
                let order: Vec<i32> = f.get("build").arr().iter().map(|n| ids[n.s()]).collect();
                let st = m.stage_ix[f.get("stage").s()];
                let v: Vec<f64> = (0..200).map(|k| run_fight(&m, &mut sc, &order, &charms, st, 100 + k, f.get("turns").i()).0).collect();
                let mu = v.iter().sum::<f64>() / v.len() as f64; let sd = (v.iter().map(|x| (x - mu).powi(2)).sum::<f64>() / (v.len() - 1) as f64).sqrt();
                let dev = mu / f.get("mean").f() - 1.0; worst = worst.max(dev.abs());
                println!("{:<66} {:<16} py {:>8.0} (sd {:>6.0})  rust {:>8.0} (sd {:>6.0})  {:+.2}%", f.get("build").arr().iter().map(|x| x.s()).collect::<Vec<_>>().join("+"), f.get("stage").s(), f.get("mean").f(), f.get("sd").f(), mu, sd, 100.0 * dev);
            }
            println!("worst |dev| % {:.2}", 100.0 * worst);
            let order: Vec<i32> = m.data.get("search").get("pool").arr()[1..5].iter().map(|n| ids[n.s()]).collect();
            for (si, st) in m.stages.iter().enumerate() {
                run_fight(&m, &mut sc, &order, &charms, si, 1, 12);
                let t = Instant::now(); let k = 200; for s in 0..k { run_fight(&m, &mut sc, &order, &charms, si, s, 12); }
                println!("{} {:.3} ms/fight", st.name, t.elapsed().as_secs_f64() * 1000.0 / k as f64);
            }
        }
        "fight" => { // fight <stage> <seed> <skill names comma sep>
            let st = m.stage_ix[args[2].as_str()]; let seed: u32 = args[3].parse().unwrap();
            let order: Vec<i32> = args[4].split(',').map(|n| ids[n]).collect();
            let mut sc = Scratch::new(); let r = run_fight(&m, &mut sc, &order, &charms, st, seed, 12);
            println!("{:.6} {:.6} {}", r.0, r.1, r.2);
        }
        "recommend" => {
            let mode = args.get(2).map(|s| s.as_str()).unwrap_or("quick"); let ns: u32 = args.get(3).map_or(3, |s| s.parse().unwrap());
            let th: usize = args.get(4).map_or(1, |s| s.parse().unwrap());
            for seed in 1..=ns { let mut rt = Runner::new(&m, th); let r = recommend(&m, &mut rt, mode, seed); show(&r, mode); }
        }
        "validate" => {
            let th: usize = args.get(2).map_or(1, |s| s.parse().unwrap());
            let r = json::parse(&load(&format!("{}/reference.json", dir)));
            let mut rt = Runner::new(&m, th); let t = Instant::now();
            let rec = recommend(&m, &mut rt, "exact", 1);
            println!("exact: {:.1} s, {} fights, {} threads", t.elapsed().as_secs_f64(), rt.fights, th);
            for (gi, (lab, key)) in [("packs", "PACKS"), ("bosses", "BOSSES")].iter().enumerate() {
                let mine: HashMap<Vec<i32>, f64> = rec.groups[gi].1.set_table.iter().cloned().collect();
                let mut myrank: Vec<&Vec<i32>> = mine.keys().collect(); myrank.sort_by(|a, b| mine[*b].partial_cmp(&mine[*a]).unwrap());
                println!("== {}: port best {}", lab, myrank[0].iter().map(|i| m.names[i].clone()).collect::<Vec<_>>().join(" + "));
                for src in ["ref_full", "fast_full_3"] {
                    let tab: HashMap<Vec<i32>, f64> = r.get("tables").get(src).get(key).arr().iter().map(|e| (e.arr()[0].arr().iter().map(|x| x.i()).collect(), e.arr()[1].f())).collect();
                    let keys: Vec<&Vec<i32>> = mine.keys().collect();
                    let a: Vec<f64> = keys.iter().map(|k| mine[*k].ln()).collect(); let b: Vec<f64> = keys.iter().map(|k| tab[*k].ln()).collect();
                    let n = a.len() as f64; let (ma, mb) = (a.iter().sum::<f64>() / n, b.iter().sum::<f64>() / n);
                    let (mut s, mut va, mut vb) = (0.0, 0.0, 0.0); for i in 0..a.len() { s += (a[i] - ma) * (b[i] - mb); va += (a[i] - ma).powi(2); vb += (b[i] - mb).powi(2); }
                    let ratio = (ma - mb).exp();
                    let mut rr: Vec<&Vec<i32>> = tab.keys().collect(); rr.sort_by(|x, y| tab[*y].partial_cmp(&tab[*x]).unwrap());
                    let top = |k: usize| rr[..k].iter().filter(|x| myrank[..k].contains(x)).count();
                    println!("  vs {}: corr(log) {:.4}  mean ratio port/py {:.4}  same best: {}  port best = {:.1}% of py best; top5 overlap {}, top20 {}", src, s / (va * vb).sqrt(), ratio, rr[0] == myrank[0], 100.0 * tab[myrank[0]] / tab[rr[0]], top(5), top(20));
                }
            }
        }
        _ => println!("usage: sxs chooser|fights|fight <stage> <seed> <skills>|recommend <mode> <nseeds> <threads>|validate <threads>"),
    }
}
