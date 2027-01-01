import os,sys,json,numpy as np
from led import Led
FULL="FULL" in os.environ
from collections import defaultdict
s=Led("model_o.json",sys.argv[2]); b=Led("model.json",sys.argv[3]); idx={u["name"]:k for k,u in enumerate(s.U)}; W=np.zeros_like(s.done)
for n,d,k in json.load(open(sys.argv[1]))["uses"]: W[d,idx[n]]+=k
def flow(it,A,led,D):
    o=defaultdict(float)
    for d in range(D):
        for u in np.nonzero(A[d])[0]:
            v=led.net(u,d).get(it,0)*A[d,u]
            if v: o[(s.U[u]["name"] if FULL else s.U[u]["name"].rstrip("0123456789@r ")[:22])]+=v
    return o
for a in sys.argv[5:]:
    it=[str(q) for q in s.I].index(a); D=int(sys.argv[4])-s.first; p=flow(it,W,b,D); r=flow(it,s.done,s,D)
    print("==",a,"planned in %.0f out %.0f; real in %.0f out %.0f; stock before %.0f real then %.0f"%(sum(v for v in p.values() if v>0),sum(v for v in p.values() if v<0),sum(v for v in r.values() if v>0),sum(v for v in r.values() if v<0),b.have[D,it],s.have[D,it]))
    for k in sorted(set(p)|set(r),key=lambda k:-abs(p.get(k,0)-r.get(k,0)))[:9]: print("   ",k,round(p.get(k,0)),round(r.get(k,0)))
