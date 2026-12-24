import sys,time,random
sys.path.insert(0,r"C:\Github\SXS\sim_fast\ref"); sys.path.insert(0,r"C:\Github\SXS\sim_fast")
from grid4 import *
import fastchoose as F; F.install()
seen={}; st=[0,0,0,0]
orig=F.choose_fast
def w(g,s,units,budget,prio,rng,**k):
    key=(g.name=="me",s["id"],g.pos,g.face,budget,prio,tuple(sorted((o.pos,o.face) for o in units if o is not g)))
    st[0 if g.name!="me" else 2]+=1
    if key in seen: st[1 if g.name!="me" else 3]+=1
    seen[key]=1
    return orig(g,s,units,budget,prio,rng,**k)
G.choose=w
import itertools
sets=list(itertools.combinations([ids[x] for x in ["Blazing Fire Ring","Flame Jet","Wind's Delight","Tempest Sphere","Cyclone","Lightning Chain","Fireball","Flickering Stars"]],4))[:30]
for o in sets:
    for k in range(2): fight((o,CHARMS,"farm wolves",100+k,12))
print("monster calls",st[0],"repeats %.0f%%"%(100*st[1]/st[0]),"player calls",st[2],"repeats %.0f%%"%(100*st[3]/st[2]))
