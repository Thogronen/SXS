"""Check that fastchoose picks from exactly the tie set the slow chooser's deterministic best belongs to."""
import sys, random
sys.path.insert(0,r"C:\Github\SXS\sim_fast\ref"); sys.path.insert(0,r"C:\Github\SXS\sim_fast")
from grid4 import *
import fastchoose as F
slow=G.choose; bad=0; n=0; ties=[]
class R:
    def random(self): return 0.5
def checked(g,s,units,budget,prio,rng):
    global bad,n
    best=slow(g,s,units,budget,prio,rng)
    fast=F.choose_fast(g,s,units,budget,prio,R(),_want_all=True)
    n+=1
    if (best is None)!=(fast is None) or (best and (best[1],best[3]) not in fast):
        bad+=1; print("MISMATCH",g.name,s["id"],best and best[1:],fast and fast[:3])
    elif fast: ties.append(len(fast))
    return best
G.choose=checked
o=tuple(ids[x] for x in ["Blazing Fire Ring","Flame Jet","Wind's Delight","Tempest Sphere"])
o2=tuple(ids[x] for x in ["Fiery Star Trail","Lightning Chain","Cyclone","Light of Dawn"])
for st in STAGES:
    for ordr in (o,o2):
        for seed in range(2): fight((ordr,CHARMS,st,seed,8))
print("checks",n,"mismatches",bad,"mean tie set",sum(ties)/len(ties))
