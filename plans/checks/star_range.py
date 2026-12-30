"""How many Primostars of a season are reachable, sustainable, too many. From C:\\Github\\SXS:
python plans/checks/star_range.py plan.json season seconds threads out.json seasons_ahead at_once point [point ..]
A point is a least Season Score as a multiple of what the plan makes now, 0 = free choice, and may end in :seed (1 = as given).
Each point runs as a program of its own: the plan is made anew from the season's first day with that least score, then searched.
Judged on mean log Power from that day to the end of the last season looked at; the same point with other seeds shows the noise.
Fights are held to what the plan already knows (its asks); new losses are not looked for, so check a winner with year.py."""
import sys,json,math,time,subprocess
from concurrent.futures import ThreadPoolExecutor
f,s,sec,thr,out,ahead,at_once=sys.argv[1],int(sys.argv[2]),float(sys.argv[3]),int(sys.argv[4]),sys.argv[5],int(sys.argv[6]),int(sys.argv[7])
points=sys.argv[8:]
def one(point):
    sys.path.insert(0,"scripts")
    import year
    from year_calc import search
    from year_calc.tables import M
    times,seed=(point.split(":")+["1"])[:2];times,seed,t0=float(times),int(seed),time.time()
    o=json.load(open(f,encoding="utf-8"));B=dict(sorted(year.tables.season_bounds().items()))
    first,end=B[s];until=min(o["last"],B[min(s+ahead,max(B))][1])
    c=year.build(o["base"],{**o["cfg"],"days":until});year.raise_gates(c,o["asks"]);c.checking=False
    first=max(first,c.first);cut=first-1;name=f"season {s} score convert";use=c.uses[name];cost=[x[1] for x in M["astral_ladder"]]
    stars=lambda q,d:sum(cost[:int(q[d]["levels"]["astral"])])+q[d]["have"].get(61,0)
    def look(plan):
        r=c.play(plan);q=r["path"];lp=lambda a,b:sum(math.log(q[d]["power"]) for d in range(a,b+1))/(b-a+1)
        return dict(score=sum(r["used"].get(name,{}).values()),stars=stars(q,end)-(stars(q,cut) if cut in q else 0),total=stars(q,end),
                    mean=lp(first,until),seasons={x:lp(max(a,first),min(b,until)) for x,(a,b) in B.items() if b>=first and a<=until},end=q[end]["power"])
    kept=search.carry(o,c);r=dict(point=times,seed=seed,first=first,until=until,plan=look(kept));flat,floors=use.flat,c.season_score_items
    # the score is gone the moment it is paid out: a counter beside the Primostars holds how much it was
    if times: use.flat={**flat,"SCORE_PAID":1.0};c.season_score_items=[(s,end,"SCORE_PAID")];c.min_season_score=r["floor"]=times*r["plan"]["score"]
    try: p=search.solve_from(c,kept,cut) if cut>=c.first else search.from_run(c,c.play(c.solve(c.play(c.spree())["path"])))
    except SystemExit as e: r["impossible"]=str(e);p=None
    use.flat,c.season_score_items,c.min_season_score=flat,floors,0.0
    if p:
        r["planned"]=look(p);x=search.Search(c)
        try: r["searched"]=look(x.better(p,sec,thr,seed=seed)[0])
        finally: x.close()
    r["took"]=time.time()-t0;c.strength.close();return r
if at_once==0: print("ROW"+json.dumps(one(points[0])));sys.exit()
rows=[]
def run(p):
    g=subprocess.run([sys.executable,__file__,*sys.argv[1:7],"0",p],capture_output=True,text=True)
    got=[x[3:] for x in g.stdout.splitlines() if x.startswith("ROW")]
    if not got: print(f"point {p} broke down:",g.stderr[-600:],flush=True);return
    r=json.loads(got[0]);rows.append(r);json.dump(dict(season=s,rows=rows),open(out,"w"))
    say=lambda k:f"{k} score {r[k]['score']:.0f}, Primostars {r[k]['stars']:.0f}, mean {r[k]['mean']:.4f}"
    print(f"point {p} [{r['took']:.0f}s] floor {r.get('floor',0):.0f}: "+("not possible" if "impossible" in r else "; ".join(map(say,("plan","planned","searched")))+" "+str({k:round(v,3) for k,v in r["searched"]["seasons"].items()})),flush=True)
with ThreadPoolExecutor(at_once) as e: list(e.map(run,points))
