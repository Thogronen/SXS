import sys,time
sys.path.insert(0,r"C:\Github\SXS\sim_fast\ref"); sys.path.insert(0,r"C:\Github\SXS\sim_fast")
from grid4 import *
import fastchoose as F; F.install()
orig=F.choose_fast; st={}
def w(g,s,units,budget,prio,rng,**k):
    t=time.perf_counter(); r=orig(g,s,units,budget,prio,rng,**k); dt=time.perf_counter()-t
    key=("me" if g.name=="me" else "mon"); a=st.setdefault(key,[0,0.0,0,0]); a[0]+=1; a[1]+=dt; a[3]+= (r is None)
    return r
G.choose=w
o=tuple(ids[x] for x in ["Blazing Fire Ring","Flame Jet","Wind's Delight","Tempest Sphere"])
fight((o,CHARMS,"farm wolves",1,12)); st.clear()
t=time.time()
for k in range(10): fight((o,CHARMS,"farm wolves",300+k,12))
print("total %.0f ms/fight"%((time.time()-t)*100)); 
for k,v in st.items(): print(k,"calls/fight %.0f  ms/fight %.1f  none %.0f%%"%(v[0]/10,v[1]*100,100*v[3]/v[0]))
