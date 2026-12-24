import sys, json
sys.path.insert(0, r"C:\Github\SXS\scripts")
import battle_sim as B
import entrance_sim as es
def jsk(sk): return [dict(s, hits=[list(h) for h in s["hits"]]) for s in sk]
out = []
for lv, sid, ml, sub in ((30, 1203, 38, "Bronze1"), (30, 102, 50, "Bronze2"), (36, 1293, 51, "Bronze1")):
    acc = es.account(lv)
    waves, rounds = es.stage(sid, ml, sub)
    for mult, n in ((1.0, 20), (1.3, 20)):
        res = es.fight(acc, lv, sid, ml, sub, n, mult)
        out.append(dict(stats=acc[0], loadout=jsk(acc[1]), level=lv, rounds=rounds, mult=mult, n=n, mon_one=False,
                        waves=[[dict(stats=m["stats"], skills=jsk(m["skills"]), level=l) for m, l in w] for w in waves], res=list(res)))
    # monsters cast only one skill a turn
    keep = B.pick
    B.pick = es.one_skill_monsters
    res = es.fight(acc, lv, sid, ml, sub, 20, 1.0)
    B.pick = keep
    out[-1]["extra"] = dict(mon_one=True, res=list(res))
    out.append(dict(stats=acc[0], loadout=jsk(acc[1]), level=lv, rounds=rounds, mult=1.0, n=20, mon_one=True, waves=out[-1]["waves"], res=list(res)))
    out[-2].pop("extra")
    print("done", lv, sid, file=sys.stderr)
json.dump(out, open(sys.argv[1], "w"))
