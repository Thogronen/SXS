// Replays scripts\search_export.py recordings (engine\test\search_cases.json) on the Rust Technique search.
// usage: search_parity <search.json> <rules.json> <search_cases.json> [--quick]
use sxs_sim::json;
use sxs_sim::tsearch::*;
fn main() {
    sxs_sim::battle::RECORDED_RULES.store(true, std::sync::atomic::Ordering::Relaxed);
    let a: Vec<String> = std::env::args().collect();
    let quick = a.iter().any(|x| x == "--quick");
    let rd = |p: &str| json::parse(&std::fs::read_to_string(p).unwrap());
    let bundle = rd(&a[1]);
    let m = SearchModel::new(bundle, &rd(&a[2]));
    let cases = rd(&a[3]);
    let ids = |j: &json::Json| -> Vec<i64> { j.arr().iter().map(|x| x.f() as i64).collect() };
    let close = |x: f64, y: f64| x == y || (x - y).abs() <= 1e-12 * x.abs().max(1.0);
    let (mut bad, mut checked) = (0, 0);
    for c in cases.arr() {
        let region = m.regions.iter().find(|r| r.region == c.get("region").i() as i64).unwrap();
        let enc = &region.encounters[c.get("enc").i() as usize];
        let cfg = Cfg::from_json(c.get("cfg"));
        for run in c.get("runs").arr() {
            let mut ctx = m.setup(region, enc, &cfg, run.get("spread").b());
            let tag = format!("{}/{}/{}", region.name, enc.kind, if run.get("spread").b() { "spread" } else { "bunched" });
            let mut fail = |msg: String| { if bad < 12 { println!("MISMATCH {}", msg); } bad += 1; };
            for s in run.get("scores").arr() {
                let (w, t) = m.score(&ctx, &ids(s.get("ids")), s.get("n").i() as usize, 0, None); checked += 1;
                let r = s.get("res").arr();
                if !(w == r[0].f() && t == r[1].f()) { fail(format!("{} score {:?}: rust {} {} py {} {}", tag, ids(s.get("ids")), w, t, r[0].f(), r[1].f())); }
            }
            let ex = run.get("explain");
            let (rows, med) = m.explain(&mut ctx, &ids(ex.get("ids")), ex.get("n").i() as usize, None); checked += 1;
            let er = ex.get("rows").arr();
            if rows.len() != er.len() || !close(med, ex.get("median").f()) { fail(format!("{} explain shape/median", tag)); }
            else { for (r, e) in rows.iter().zip(er) { let e = e.arr();
                if r.0 != e[0].f() as i64 || !close(r.1, e[1].f()) || !close(r.2, e[2].f()) || !close(r.3, e[3].f()) || !close(r.4, e[4].f()) { fail(format!("{} explain row {}", tag, r.0)); } } }
            for s in run.get("cscores").arr() {
                let (w, t) = m.score(&ctx, &ids(s.get("ids")), s.get("n").i() as usize, 0, Some(&ids(s.get("charms")))); checked += 1;
                let r = s.get("res").arr();
                if !(w == r[0].f() && t == r[1].f()) { fail(format!("{} charm score {:?}", tag, ids(s.get("ids")))); }
            }
            if run.has("cexplain") {
                let ce = run.get("cexplain");
                let (rows, med) = m.explain(&mut ctx, &ids(ce.get("ids")), ce.get("n").i() as usize, Some(&ids(ce.get("charms")))); checked += 1;
                let er = ce.get("rows").arr();
                let mut ok = rows.len() == er.len() && close(med, ce.get("median").f());
                if ok { for (r, e) in rows.iter().zip(er) { let e = e.arr(); ok &= r.0 == e[0].f() as i64 && close(r.1, e[1].f()) && close(r.2, e[2].f()) && close(r.3, e[3].f()) && close(r.4, e[4].f()); } }
                if !ok { fail(format!("{} charm explain", tag)); }
            }
            if run.has("charm_rank") && !quick {
                let cr = run.get("charm_rank"); let t0 = std::time::Instant::now();
                let techs: Vec<Vec<i64>> = cr.get("techs").arr().iter().map(|x| ids(&x.arr()[0])).collect();
                let ranked = m.rank_charms(&ctx, &techs, &ids(cr.get("have")), &ids(cr.get("owned")), &m.modelled_charms, 40, 400, 6);
                checked += 1;
                let want = cr.get("techs").arr();
                let ok = ranked.len() == want.len() && ranked.iter().zip(want).all(|((t, rows), w)| {
                    let wr = w.arr()[1].arr();
                    *t == ids(&w.arr()[0]) && rows.len() == wr.len() && rows.iter().zip(wr).all(|(x, y)| x.0 == y.arr()[0].f() && x.1 == y.arr()[1].f() && x.2 == ids(&y.arr()[2])) });
                println!("{}: Charm stage {} ({} Technique sets), {:.1} s", tag, if ok { "identical" } else { "DIFFERENT" }, ranked.len(), t0.elapsed().as_secs_f64());
                if !ok { fail(format!("{} charm ranking", tag)); }
            }
            if run.has("final") && !quick {
                let t0 = std::time::Instant::now();
                let pool: Vec<i64> = if c.has("pool") { ids(c.get("pool")) } else { m.owned.clone() };
                let sets = combinations(&pool, 4);
                let fin = m.rank_sets(&ctx, &sets, 40, &ids(c.get("have")), 12, 400);
                checked += 1;
                let want = run.get("final").arr();
                let ok = fin.len() == want.len() && fin.iter().zip(want).all(|(x, y)| x.0 == y.arr()[0].f() && x.1 == y.arr()[1].f() && x.2 == ids(&y.arr()[2]));
                println!("{}: full search {} ({} sets rescored), {:.1} s", tag, if ok { "identical" } else { "DIFFERENT" }, fin.len(), t0.elapsed().as_secs_f64());
                if !ok { fail(format!("{} full ranking", tag)); }
            }
        }
    }
    println!("{}/{} checks identical", checked - bad, checked);
    if bad > 0 { std::process::exit(1); }
}
