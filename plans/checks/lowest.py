"""Lowest Power on a saved plan's path at which the way in of its areas is won (facts FG125). From C:\\Github\\SXS:
python plans/checks/lowest.py plans/sorcerer_plan.json Shushi 8 0 430 out.json     # plan, class line, every so many areas, from, to"""
import sys,json,time;sys.path.insert(0,"scripts")
from year_calc import strength
if len(sys.argv)>7: strength.EXE=sys.argv[7]
import year
o=json.load(open(sys.argv[1],encoding="utf-8"));cl,step,lo,hi=sys.argv[2],*map(int,sys.argv[3:6])
c=year.build(o["base"],dict(o["cfg"],days=o["last"],class_line=cl))
steps=c.ladders["region"].steps
for n,x in o["asks"].items():
    if ":" not in str(n): steps[int(n)].power=max(steps[int(n)].power,x)
ask0=[s.power for s in steps]
year.raise_gates(c,{k:v for k,v in o["asks"].items() if ":" in str(k)})
run=c.play(year.join(o,10**6,dict(days=[],levels={n:[] for n in o["levels"]},uses={})))
path,when=run["path"],run["when"]["region"]
for n in range(len(year.FIGHTS)):
    if not (lo<=n<hi and (n-lo)%step==0): year.FIGHTS[n]={}
t=time.time();got=year.open_areas(c,run);by=year._region_lookup();out=[]
for n in range(lo,min(hi,len(steps)),step):
    r=by[year.ORDER[n]];need=dict(steps[n].needs)
    ok=[d for d in sorted(path) if all(path[d]["levels"][k]>=v for k,v in need.items())]
    if not ok or not r.get("rcmd"): continue
    p=got.get(n,steps[n].power);way=sum(w for w,_ in year.FIGHTS[n].values())
    d=next((d for d in ok if path[d]["power"]>=p-1),None)
    out.append(dict(n=n+1,area=year.ORDER[n],sub=r["sub"],lv=r["level"],need=need,rcmd=r["rcmd"],entered=when.get(n+1),day0=ok[0],p0=path[ok[0]]["power"],way=way,fights=len(year.FIGHTS[n]),open=p if way else None,day=d if way else None))
json.dump(out,open(sys.argv[6],"w"));print(cl,len(out),f"{time.time()-t:.0f}s");c.strength.close()
