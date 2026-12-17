import itertools, time, pickle, multiprocessing as mp
from rel import *
import cls_sim as C
ELS=("Wind","Water","Fire","Light","Dark")
for e,(a,r) in dict(Wind=(540,144),Water=(66,198),Fire=(474,100),Light=(204,144),Dark=(180,144)).items():
    C.b.ASSUMED[e+"DamageAdd"]=a; C.b.ASSUMED[e+"DamageReduce"]=r
OLD={"Attack":556,"Defence":263,"MaxHp":1040,"Speed":280,"DmgReducePercent":.018,"KongFuMaster":76}
t=total(lambda e,r:5,SHOWN)
D={el+s:t.get(el+s,0)-C.b.ASSUMED[el+s] for el in ELS for s in ("DamageAdd","DamageReduce")}
t["MaxHp"]=t.get("MaxHp",0)+t.get("BaseMaxHpPercent",0)*C.b.character("Fashi")[1]["BaseMaxHp"]
for k,v in OLD.items(): D[k]=t.get(k,0)-v
_base=C.stats_for
def stats2(cls,pas,act):
    s=_base(cls,pas,act); C.b.add(s,D); return s
C.stats_for=stats2
HARD=dict(**C.BOSS, **{"r2 "+k:v for k,v in C.REG2.items()}, **{"r3 "+k:v for k,v in C.REG3.items()})
def pool(c,stage):
    act,pas=C.available(c,stage)
    return {a["id"]:a for a in act},pas
def one(job):
    c,stage,ai,ps=job
    A,_=pool(c,stage)
    k,d=C.evaluate(c,[A[i] for i in ai],list(ps),C.ALLSCEN)
    return (-math.log(k)+.35*math.log(d),k,d,ai,ps)
import math
def hard(job):
    c,stage,ai,ps=job
    A,_=pool(c,stage)
    return (C.gmean([C.clear_level(c,[A[i] for i in ai],list(ps),s,n=40) for s in HARD.values()]),ai,ps)
if __name__=="__main__":
    out={}
    with mp.Pool(max(2,mp.cpu_count()-2)) as P:
        for stage in ("cheap","full"):
            for c in ("Shushi","Xianzhe"):
                t0=time.time()
                A,pas=pool(c,stage)
                jobs=[(c,stage,a,p) for a in itertools.combinations(A,4) for p in itertools.combinations(pas,4)]
                res=sorted(P.map(one,jobs,chunksize=20),reverse=True)
                g=C.best(c,stage); gk=(tuple(sorted(a["id"] for a in g[0])),tuple(sorted(g[1])))
                grank=next(i for i,r in enumerate(res) if (tuple(sorted(r[3])),tuple(sorted(r[4])))==gk)
                top=[(c,stage,r[3],r[4]) for r in res[:60]]+[(c,stage,res[grank][3],res[grank][4])]
                hs=P.map(hard,top)
                bh=max(hs[:-1]); 
                out[stage,c]=(len(jobs),res[:10],grank,res[grank],bh,hs[-1])
                print("%s %s: %d combos, earlier pick ranked #%d; best kills %+.1f%% vs earlier pick; hardest best %.3f earlier %.3f  (%.0fs)"%(stage,c,len(jobs),grank+1,100*(res[grank][1]/res[0][1]-1),bh[0],hs[-1][0],time.time()-t0),flush=True)
                for tag,ai,ps in (("top score",res[0][3],res[0][4]),("top hardest",bh[1],bh[2])):
                    print("   ",tag,":"," | ".join(C.NAME[i] for i in ai),"||"," | ".join(C.NAME[p] for p in ps),flush=True)
                for r in res[1:5]:
                    print("    next: kills %+.1f%%"%(100*(res[0][1]/r[1]-1))," | ".join(C.NAME[i] for i in r[3]),"||"," | ".join(C.NAME[p] for p in r[4]))
        for stage in ("cheap","full"):
            S,X=out[stage,"Shushi"],out[stage,"Xianzhe"]
            print(stage,"Sorc vs Sage, each at its best: kills %+.1f%% survives %+.1f%% hardest %+.1f%%"%(100*(X[1][0][1]/S[1][0][1]-1),100*(S[1][0][2]/X[1][0][2]-1),100*(S[4][0]/X[4][0]-1)))
    pickle.dump(out,open("ex.pkl","wb"))
