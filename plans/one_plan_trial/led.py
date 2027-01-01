"""The daily ledger of a played plan: model + facts -> matrices, and what of each stock the ledger does not explain."""
import json,numpy as np
from collections import defaultdict
class Led:
    def __init__(s,model,facts):
        m=s.m=json.load(open(model)); f=json.load(open(facts)); s.f=f
        s.first=m["first"]; s.off=m["first"] if max(x[0] for x in m["once"])>=len(f["log"]) else 0; s.nd=len(f["log"]); s.I=m["items"]; s.nI=len(s.I)
        s.L=m["ladders"]; s.names=[l["name"] for l in s.L]; s.U=m["uses"]; s.log=np.array(f["log"])
        s.lv=np.array(f["lv"]); s.have=np.array(f["have"]); s.K=s.names.index("rank"); s.R=s.names.index("region"); s.A=s.names.index("astral")
        s.most=np.full(s.nI,np.inf); s.hold={i:np.array(x) for i,x in m["hold"]}
        for i,x in m["hold"]: s.most[i]=max(x)
        s.cum={}
        for n,l in enumerate(s.L):
            if any(st[2] for st in l["steps"]):
                a=[{}]
                for st in l["steps"]:
                    c=dict(a[-1])
                    for i,v in st[2]: c[i]=c.get(i,0)+v
                    a.append(c)
                s.cum[n]=a
        s.done=np.zeros((s.nd,len(s.U)))
        for d,us in enumerate(f["used"]):
            for u,k in us: s.done[d,u]+=k
        s.bonus=np.array(m["pacts"])   # [pact][astral]
    def factor(s,n,lv):
        x=s.L[n]["factor"]
        return 1.0 if not x else x[0]+sum(t[lv[k]] for k,t in x[1])
    def itemfac(s,i,lv):
        m=s.m
        if i==m["xp"]:
            more=sum(x[lv[n]] for n,x in m["side"]); a=lv[s.A]
            return (1+m["pact"][min(a,len(m["pact"])-1)])*(1+more/(1+0.01*m["lost"][lv[s.R]]))
        if m["gems"] and i==m["gems"][0]: return 1+m["pacts"][m["gems"][1]][lv[s.A]]
        return 1.0
    def net(s,u,d):
        """item -> net of one use on day d"""
        U=s.U[u]; lv=s.lv[d+1]; x=s.m["mult"][lv[s.K]]; o=defaultdict(float)
        for i,c in U["cost"]: o[i]-=c
        for i,v in U["scaled"]: o[i]+=v*x
        for i,v in U["flat"]: o[i]+=v
        for p,sc,fl in U["pact"]:
            b=s.bonus[p][lv[s.A]]
            for i,v in sc: o[i]+=v*x*b
            for i,v in fl: o[i]+=v*b
        return o
    def rebuild(s):
        """what came and went each day that the ledger knows; the rest"""
        k=np.zeros((s.nd,s.nI))
        for d in range(s.nd):
            for u in np.nonzero(s.done[d])[0]:
                for i,v in s.net(u,d).items(): k[d,i]+=v*s.done[d,u]
            for i,v in s.m["base"]: k[d,i]+=v*s.itemfac(i,s.lv[d+1])
            for n,c in s.cum.items():
                l=s.L[n]; day=s.first+d
                if l["s1"] and day>l["s1"]: continue
                f=s.factor(n,s.lv[d+1])
                for i,v in c[s.lv[d+1][n]].items(): k[d,i]+=v*f*s.itemfac(i,s.lv[d+1])
            for n in np.nonzero(s.lv[d+1]!=s.lv[d])[0]:
                for st in s.L[n]["steps"][s.lv[d][n]:s.lv[d+1][n]]:
                    for i,v in st[0]: k[d,i]-=v
                    for i,v in st[1]: k[d,i]+=v
        for d,i,v in s.m["once"]:
            if 0<=d-s.off<s.nd: k[d-s.off,i]+=v
        return (s.have[1:]-s.have[:-1])-k
if __name__=="__main__":
    import sys,time
    t=time.time(); s=Led("model.json",sys.argv[1]); r=s.rebuild(); print("%.1fs"%(time.time()-t))
    scale=np.maximum(np.abs(np.diff(s.have,axis=0)).sum(0),1); bad=np.abs(r).sum(0)/scale
    o=np.argsort(-np.abs(r).sum(0)/np.maximum(scale,s.have.max(0)))
    cn={i for i,*_ in s.m["counted"]} if isinstance(s.m["counted"][0],list) else set(s.m["counted"])
    print("items off by >0.1%:",sum(bad>1e-3))
    for i in o[:45]:
        if bad[i]>1e-3: print(s.I[i],"hold" if i in s.hold else "", "counted" if i in cn else "","unexplained +%.4g -%.4g of %.4g, days %d"%(r[r[:,i]>0,i].sum(),-r[r[:,i]<0,i].sum(),scale[i],(np.abs(r[:,i])>1e-6*scale[i]).sum()))
