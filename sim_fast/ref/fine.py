import math
from mine import *
ids={C.NAME[i]:i for i in C.NAME}
def dealt(acts,pas):
    out=[]
    for spec in C.ALLSCEN.values():
        ours=C.party("Shushi",[ACT[ids[n]] for n in acts],[ids[n] for n in pas],spec and 0); theirs=C.mobs(spec)
        f=C.Fight(ours,theirs,False); f.immortal={0,1}
        f.run(lambda f:ours[0].turns>=30,60)
        out.append(ours[0].dealt)
    return C.gmean(out)
if __name__=="__main__":
    acts=["Water Shot","Tempest Sphere","Wind's Delight","Flame Jet"]
    for title,three in (("Gale Shield build",["Lightning Mystery","Gale Shield","Elemental Mystery"]),("Aura build",["Lightning Mystery","Unstable Aura","Elemental Mystery"])):
        ref=dealt(acts,three+["Water to Ice"])
        for x in ("Water to Ice","Mana Surge","Elemental Harmony","Wind's Shadow","Heart of Flame","Tough Soul"):
            print(title,x,"%+.1f%% vs Water to Ice"%(100*(dealt(acts,three+[x])/ref-1)))
