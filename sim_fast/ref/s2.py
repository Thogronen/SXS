from grid2 import *
for n in ("Fiery Star Trail","Light of Dawn","Energy Burst"):
    i=ids[n]
    try:
        d=shape(i); print(n,i,"range",sorted({abs(a)+abs(b) for a,b in d["range"]})[:8],"anchor",d["anchor"],"near",d["near"],"areas",[(len(a),a[:6]) for a in d["areas"]],"reset",d["reset"])
    except BaseException as e: print(n,"FAIL",type(e).__name__)
    print("   ",{k:v for k,v in ACTS[i].items() if k in("f","nhits","cd","kw","area")})
print({k:v for k,v in C.CFG.items() if k in ("newrank",)}, C.rank_of(10034), C.rank_of(10075), C.rank_of(10502), C.rank_of(10556),C.rank_of(10576))
