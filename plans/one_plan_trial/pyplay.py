"""One of these plans played by the reference, against the engine's figure; and its fights. pyplay.py plan [fights]"""
import sys,json,time;sys.path.insert(0,"C:/Github/SXS/scripts")
from year_calc import strength
S="C:/Users/Thomas/AppData/Local/Temp/claude/s/503596315193/scratchpad"; T=S+"/tools/"
import year
year.FIGHTERS=6
def ready():
    o=json.load(open("C:/Github/SXS/plans/sorcerer_cheap.json",encoding="utf-8")); c=year.build(o["base"],o["cfg"]);year.raise_gates(c,json.load(open(S+"/t3/asks4.json")));c.checking=False
    b=json.load(open(T+"best_618.json"));year.go_to(c,{**b,"news":[]},316);c.checking=False; c.exact=c.own=True; c.owed0={}; return c
if __name__=="__main__":
    c=ready(); sys.setrecursionlimit(5000); j=json.load(open(sys.argv[1])); uses={}
    for n,k,x in j["uses"]: uses[n,None,k]=uses.get((n,None,k),0)+x
    t=time.time(); r=c.play(dict(days=list(range(c.first,c.last+1)),levels=dict(zip(c.ladders,j["levels"])),uses=uses)); print("reference %.6f"%c.score(r),"%.0fs"%(time.time()-t),flush=True)
    if len(sys.argv)==3:
        t=time.time(); more,failed,n=year.dungeon_asks(c,r,every="new"); print(f"{n} dungeons fought, {len(failed)} planned runs lost, {len(more)} asks change, {time.time()-t:.0f}s",{k[12:]:(round(c.uses[k].power/1e6),round(v/1e6)) for k,v in more.items()},flush=True)
    if len(sys.argv)>3:
        t=time.time(); more,lost,n=year.verify_fights(c,r); print(f"{n} area and loot fights, {len(lost)} lost at first, {len(more)} asks change, {time.time()-t:.0f}s",str(more)[:300],flush=True)
    c.strength.close()
