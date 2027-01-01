import numpy as np,re
from led import Led
s=Led("model_o.json","c8_f.json"); D=s.done; n=[u["name"] for u in s.U]
I=[str(q) for q in s.I]
T=[0,101,202]
def key(k): return re.sub(r"[\d@.]+","#",k)
for it in ("2","57","1"):
    i=I.index(it); g={}
    for d in range(303):
        for u in np.nonzero(D[d])[0]:
            v=s.net(u,d).get(i,0)*D[d,u]
            if v<0: g.setdefault(key(n[u]),np.zeros(303))[d]-=v
    ups=np.zeros((303,len(s.L)))
    for d in range(303):
        for l in np.nonzero(s.lv[d+1]!=s.lv[d])[0]:
            for st in s.L[l]["steps"][s.lv[d][l]:s.lv[d+1][l]]: ups[d,l]+=sum(v for q,v in st[0] if q==i)
    g["UPGRADES"]=ups.sum(1); tot=sum(v.sum() for v in g.values())
    print("== item",it,"spent",round(tot))
    for k,v in [t for t in sorted(g.items(),key=lambda t:-t[1].sum()) if t[1].sum()>0][:12]:
        print(f"  {k[:38]:38} {100*v.sum()/tot:5.1f}%  days {(v>0).sum():3} by day-of-season 1-7,8-25,26-50,51-75,76-101 %:",[round(100*sum(v[t+a:t+b].sum() for t in T)/v.sum()) for a,b in ((0,7),(7,25),(25,50),(50,75),(75,101))])
g={}
for l,nm in enumerate(s.names):
    x=np.diff(s.lv[:,l]); 
    if x.sum(): g.setdefault(re.sub(r"[\d_.]+","#",nm),np.zeros(303)); g[re.sub(r"[\d_.]+","#",nm)]+=x
print("== levels")
for k,v in sorted(g.items(),key=lambda t:-t[1].sum())[:40]:
    print(f"  {k[:36]:36} {v.sum():7.0f} days {(v>0).sum():3}",[round(100*sum(v[t+a:t+b].sum() for t in T)/v.sum()) for a,b in ((0,7),(7,25),(25,50),(50,75),(75,101))])
P=s.log; print("log gain by part",[[round(float(P[min(t+b,302)]-P[t+a]),3) for a,b in ((0,7),(7,25),(25,50),(50,75),(75,101))] for t in T])
print("power M",[round(float(np.exp(P[k]))/1e6) for k in (30,100,201,302)], "mean",P.mean())
