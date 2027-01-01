import sys,json,shutil,math;sys.path.insert(0,"C:/Github/SXS/scripts")
import year
from year_calc import search
S="C:/Users/Thomas/AppData/Local/Temp/claude/s/503596315193/scratchpad"; T=S+"/tools/"; W=S+"/t4/"
o=json.load(open("C:/Github/SXS/plans/sorcerer_cheap.json",encoding="utf-8"))
c=year.build(o["base"],o["cfg"]);year.raise_gates(c,json.load(open(S+"/t3/asks4.json")));c.checking=False
b=json.load(open(T+"best_618.json"));year.go_to(c,{**b,"news":[]},316);c.checking=False
D=list(range(c.first,c.last+1)); s=search.Search(c);shutil.copy(s.model,W+"model.json")
for k in (1,2):
    try: j=json.load(open(f"{S}/t3/r_runs_4_{k}_plan.json"))
    except OSError as e: print(e); continue
    p=dict(days=D,levels=dict(zip(c.ladders,j["levels"])),uses={(n,None,q):x for n,q,x in j["uses"]})
    shutil.copy(s._write(p,"p.json"),W+f"plan{k}.json"); r=c.play(p); print(k,"python %.6f"%c.score(r),{d:round(r["path"][d]["power"]/1e6) for d in (416,517,618)},flush=True)
s.close();c.strength.close()
