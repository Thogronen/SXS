"""The same stretch of a plan searched by one engine. From C:\\Github\\SXS: python plans/checks/ab_search.py plan.json first last seconds seed engine.exe [out.json]"""
import sys,json,copy,time;sys.path.insert(0,"scripts")
import year
from year_calc import search
f,a,z,sec,seed,exe=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),float(sys.argv[4]),int(sys.argv[5]),sys.argv[6]
o=json.load(open(f,encoding="utf-8"));t0=time.time()
c=year.build(o["base"],{**o["cfg"],"days":z});year.raise_gates(c,o["asks"]);c.checking=False
if a>c.first:
    c.snap_at,c.stop_day=frozenset([a-1]),a-1;s=c.play(search.carry(o,c))["states"][a-1];c.stop_day,c.snap_at=10**6,frozenset();c.start_from(a,copy.deepcopy(s))
search.EXE=exe;x=search.Search(c)
try: p,said=x.better(search.carry(o,c),sec,1,seed=seed)
finally: x.close();c.strength.close()
print(f"{exe} days {a}-{z} seed {seed} [{time.time()-t0:.0f}s]\n"+said)
if len(sys.argv)>7: search.save(p,sys.argv[7],**{k:v for k,v in o.items() if k not in("days","levels","uses")})
