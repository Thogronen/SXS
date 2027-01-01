import numpy as np
from led import Led
s=Led("model_o.json","c8_f.json"); D=s.done; I=[str(q) for q in s.I]; T=[0,101,202]
print([ (u["name"],u.get("label")) for u in s.U if u["name"].startswith("dawn quick")][:3])
g={}
for u,x in enumerate(s.U):
    if not x["name"].startswith("dawn quick") or not D[:,u].sum(): continue
    c=sum(v for i,v in x["cost"] if I[i]=="2"); o=[(I[i],v) for i,v in list(x["flat"])+list(x["scaled"])]
    q=g.setdefault(str(o[0][0]) if o else x["name"],[np.zeros(303),np.zeros(303)]); q[0]+=c*D[:,u]; q[1]+=(o[0][1] if o else 0)*D[:,u]
tot=sum(v[0].sum() for v in g.values())
for k,(v,a) in sorted(g.items(),key=lambda t:-t[1][0].sum()):
    print(k,"%.1f%% of quick; %.0f units; days %d"%(100*v.sum()/max(tot,1),a.sum(),(a>.05).sum()),"per day by part",[round(float(np.mean([a[t+p:t+q].mean() for t in T])),1) for p,q in ((0,7),(7,25),(25,50),(50,75),(75,101))])
