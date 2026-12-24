import sys,time
sys.path.insert(0,r"C:\Github\SXS\sim_fast\ref"); sys.path.insert(0,r"C:\Github\SXS\sim_fast")
from grid4 import *
import fastchoose as F
o=tuple(ids[x] for x in ["Blazing Fire Ring","Flame Jet","Wind's Delight","Tempest Sphere"])
def run(lab):
    fight((o,CHARMS,"farm wolves",1,12))
    for st in STAGES:
        t=time.time(); r=[fight((o,CHARMS,st,100+k,12))[0] for k in range(6)]
        print(lab,"%-16s %.1f ms/fight  mean dealt %.0f"%(st,(time.time()-t)/6*1000,sum(r)/6))
run("slow"); F.install(); run("fast")
