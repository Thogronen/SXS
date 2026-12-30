import sys,json,time;sys.path.insert(0,"scripts")
import year
o=json.load(open(sys.argv[1],encoding="utf-8"));cl=sys.argv[2] if len(sys.argv)>2 else None
cfg=dict(o["cfg"],days=o["last"]);cfg.update({"class_line":cl} if cl else {})
c=year.build(o["base"],cfg);year.raise_gates(c,o["asks"]);run=c.play(year.join(o,10**6,dict(days=[],levels={n:[] for n in o["levels"]},uses={})))
t=time.time();asks,lost,n=year.verify_fights(c,run,calibrate=False)
print(cl or "Sorcerer","fights",n,"lost",len(lost),"asks",len(asks),f"{time.time()-t:.0f}s",[(year.ORDER[a],s,d,round(w,2)) for a,s,d,w in lost][:10],"areas entered",sum(d in run["path"] for d in run["when"]["region"].values()))
print("checkpoints",[(r[0],r[4]) for r in year.checkpoint_combat(c,run,year._combat_gates())]);c.strength.close()
