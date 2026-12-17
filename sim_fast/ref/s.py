from grid2 import *
from grid3 import POOL
for n in POOL:
    i=ids[n]
    try:
        d=shape(i); print(n,"ok range",max(abs(a)+abs(b) for a,b in d["range"]),"anchor",d["anchor"],[len(a) for a in d["areas"]])
    except BaseException as e:
        ec=G.bs.q("select EcEntityId from TbSkillInfo where ClassId=?",i)[0][0]
        print(n,"FAIL",type(e).__name__,ec,[k for k in G.ENT.get(ec,{})])
        c=G.ENT[ec].get("FightSkillComponent")
