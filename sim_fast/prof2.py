import sys,time,cProfile,pstats
sys.path.insert(0,r"C:\Github\SXS\sim_fast\ref"); sys.path.insert(0,r"C:\Github\SXS\sim_fast")
from grid4 import *
import fastchoose as F; F.install()
o=tuple(ids[x] for x in ["Blazing Fire Ring","Flame Jet","Wind's Delight","Tempest Sphere"])
fight((o,CHARMS,"farm wolves",1,12))
cProfile.run('for st in ("farm wolves","farm rider pack","Golem"):\n  for k in range(10): fight((o,CHARMS,st,200+k,12))','p.out')
pstats.Stats('p.out').sort_stats('cumtime').print_stats(30)
