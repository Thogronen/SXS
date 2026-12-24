import sys, json
sys.path.insert(0, r"C:\Github\SXS\scripts")
import battle_sim as b
import region_sim as rs
import battle_check as bc
def jsk(sk): return [dict(s, hits=[list(h) for h in s["hits"]]) for s in sk]
out = {"regions": [], "check": []}
regs = {r["region"]: r for r in rs.regions(12)}
for rid in sorted(regs)[:3]:
    r = regs[rid]
    if not r["recommended_cr"]: continue
    bands = sorted(rs._bands[r["level"]])
    region = dict(level=r["level"], rcmd=r["recommended_cr"], bands=[list(x) for x in bands], player_level=rs.player_level(r), upper=rs.UPPER)
    for sid in (1203, 1293):
        f = rs.fight(sid, r)
        rec = dict(region=region, mons=[dict(stats=m[0], skills=jsk(m[1])) for m in f["mons"]], rounds=f["rounds"], cases=[], lp=[])
        for cls in ("Fashi", "Shushi"):
            for scen in rs.SCENARIOS:
                for mult in (0.6, 1.0):
                    rec["cases"].append(dict(cls=cls, scen=scen, power=r["recommended_cr"] * mult, n=25, res=rs.win_rate(cls, r, f, r["recommended_cr"] * mult, scen, 25)))
        rec["lp"].append(dict(cls="Fashi", scen="base", target=.5, n=20, res=rs.lowest_power("Fashi", r, f, "base", .5, 20)))
        rec["lp"].append(dict(cls="Shushi", scen="monsters hit harder", target=.9, n=20, res=rs.lowest_power("Shushi", r, f, "monsters hit harder", .9, 20)))
        out["regions"].append(rec)
    print("region", rid, file=sys.stderr)
st, _ = b.character("Fashi")
for label, sid, lv, rank in bc.FIGHTS:
    mons, rounds = bc.spec(sid, lv, rank)
    w, share, turns = bc.fight(st, mons, rounds, b.LEVEL, 30)
    k = bc.needed(st, ("Attack", "Defence", "MaxHp"), mons, rounds, b.LEVEL)
    out["check"].append(dict(mons=[dict(stats=m["stats"], skills=jsk(m["skills"]), level=l) for m, l in mons], rounds=rounds, level=b.LEVEL, stats=st,
                             res=[w, share, turns], needed=k))
    print("check", sid, file=sys.stderr)
json.dump(out, open(sys.argv[1], "w"))
