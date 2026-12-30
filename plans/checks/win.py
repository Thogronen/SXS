"""A short window of plans/sorcerer_plan.json planned again, before and after. From C:\\Github\\SXS: python plans/checks/win.py start until seconds threads out.json [fresh: also plans made from nothing]"""
import sys,json,time,math,types;sys.path.insert(0,"scripts")
import year
o=json.load(open("plans/sorcerer_plan.json",encoding="utf-8"));start,until,sec,thr=map(int,sys.argv[1:5])
a=types.SimpleNamespace(threads=thr,seconds=sec,no_grid_check=False,fresh_starts=len(sys.argv)>6)
plan=year.join(o,10**6,dict(days=[],levels={n:[] for n in o["levels"]},uses={}))
cfg={k:v for k,v in o["cfg"].items()}
def full(plan,asks):
    c=year.build(o["base"],{**cfg,"days":until});year.raise_gates(c,asks);r=c.play(year.search.carry(year.as_saved(plan),c));return c,r
c,r0=full(plan,o["asks"]);c.strength.close()
t=time.time();best,asks=year.window(o["base"],cfg,a,plan,dict(o["asks"]),start,until);new=year.merged(plan,start,best,until);took=time.time()-t
c,r1=full(new,asks);_,lost,n=year.verify_fights(c,r1,calibrate=False)
av=lambda r:sum(math.log(r["path"][d]["power"]) for d in range(start,until+1))/(until-start+1)
print(f"window {start}-{until}: {took:.0f}s, mean log Power {av(r0):.4f} -> {av(r1):.4f}, fights {n}, lost {len(lost)}",lost[:5])
for d in sorted({start+15,(start+until)//2,until}):
    p,q=r0["path"][d],r1["path"][d];print(" day",d,f"{p['power']/1e6:.1f}M -> {q['power']/1e6:.1f}M","areas",p["levels"]["region"],q["levels"]["region"],"rank",p["levels"]["rank"],q["levels"]["rank"],"level",p["levels"]["level"],q["levels"]["level"])
for k in ("rank",): print(" ",k,{x:(r0["when"][k].get(x),d) for x,d in r1["when"][k].items() if d>=start})
sl=[k for k in r1["path"][until]["levels"] if k.startswith("season") and k.endswith("level")];print("  Season Levels",{k:(max(r0["path"][d]["levels"][k] for d in r0["path"]),max(r1["path"][d]["levels"][k] for d in r1["path"])) for k in sl})
json.dump(dict(plan=year.as_saved(new),asks={str(k):v for k,v in asks.items()}),open(sys.argv[5],"w"));c.strength.close()
