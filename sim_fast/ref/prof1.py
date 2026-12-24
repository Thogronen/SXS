import time,cProfile,pstats
t=time.time()
from grid4 import *
print("import",time.time()-t)
o=tuple(ids[x] for x in ["Blazing Fire Ring","Flame Jet","Wind's Delight","Tempest Sphere"])
t=time.time(); r=fight((o,CHARMS,"farm wolves",100,12)); print(r,time.time()-t)
t=time.time()
for s in range(5): fight((o,CHARMS,"farm wolves",101+s,12))
print("5 fights",time.time()-t)
cProfile.run('for s in range(5): fight((o,CHARMS,"farm rider pack",200+s,12))','p.out')
pstats.Stats('p.out').sort_stats('cumtime').print_stats(22)
