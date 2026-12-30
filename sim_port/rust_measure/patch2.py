f="src/bin/year_plan.rs";L=open(f,encoding="utf-8").read().split("\n")
i=next(k for k,x in enumerate(L) if x.strip().startswith("powers.fetch_add(pl.powers"))
L.insert(i+1,'''        eprintln!("MEM at the end of thread {th}: live {} MB, taken from Windows {} MB", sxs_sim::meter::LIVE.load(std::sync::atomic::Ordering::Relaxed) >> 20, sxs_sim::meter::TAKEN.load(std::sync::atomic::Ordering::Relaxed) >> 20);
        sxs_sim::meter::release();''')
i=next(k for k,x in enumerate(L) if x.strip().startswith("let b = best.into_inner()"))
L.insert(i,'''    kept.release(); sxs_sim::meter::release();
    for (n, v) in sxs_sim::meter::HELD_BY.lock().unwrap().iter() { eprintln!("MEM {n}: {:.0} MB", *v as f64 / 1048576.0); }
    eprintln!("MEM after freeing the stores: live {} MB, taken from Windows {} MB", sxs_sim::meter::LIVE.load(std::sync::atomic::Ordering::Relaxed) >> 20, sxs_sim::meter::TAKEN.load(std::sync::atomic::Ordering::Relaxed) >> 20);''')
open(f,"w",encoding="utf-8").write("\n".join(L))
