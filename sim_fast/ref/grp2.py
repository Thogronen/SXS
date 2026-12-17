import math, multiprocessing as mp
from mine import *
import mine
FULL={k:v["area"] for k,v in mine.ACT.items()}
ORIG={a["id"]:a["area"] for a in C.ACTIVE["Fashi"]+C.MAGE_EXTRA+mine.NEW+C.ACTIVE["Shushi"]}
FIX={"grouped":lambda a:a,"half":lambda a:math.ceil(a/2),"spread":lambda a:1}
PASB=[p for p in mine.PAS if p!=10561]+[10554]
ids={C.NAME[i]:i for i in C.NAME}
def setc(case):
    for k in mine.ACT: mine.ACT[k]=dict(mine.ACT[k],area=FIX[case](ORIG[k]))
    mine.PAS[:]=PASB
def run(job):
    seed,case=job; setc(case); return mine.climb(seed)
packs={k:v for k,v in C.ALLSCEN.items() if len(v)>1}
if __name__=="__main__":
    mine_=[["Water Shot","Tempest Sphere","Wind's Delight","Flame Jet"],["Lightning Mystery","Unstable Aura","Elemental Mystery","Mana Surge"]]
    key=(tuple(ids[x] for x in mine_[0]),tuple(ids[x] for x in mine_[1]))
    with mp.Pool(max(2,mp.cpu_count()-2)) as P:
        for case in FIX:
            res=P.map(run,[(s,case) for s in range(50)],chunksize=1)
            top=sorted({k:v for v,k in res}.items(),key=lambda x:-x[1][0])[0]
            setc(case)
            print(case,"yours: all %.0f packs %.0f | best: all %.0f packs %.0f  %s"%(ev(key)[1],ev(key,packs)[1],top[1][1],ev(top[0],packs)[1],nm(top[0])),flush=True)
