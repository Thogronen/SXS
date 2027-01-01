import json,numpy as np,re
from led import Led
s=Led("model_o.json","c8_f.json"); D=s.done; I=[str(q) for q in s.I]; T=[0,101,202]
for it in ("301","302","303","304"):
    if it not in I: continue
    i=I.index(it); src={};snk={}
    for d in range(303):
        for u in np.nonzero(D[d])[0]:
            v=s.net(u,d).get(i,0)*D[d,u]
            if v: (src if v>0 else snk).setdefault(re.sub(r"[\d@.]+","#",s.U[u]["name"]),[]).append(abs(v))
        for l in np.nonzero(s.lv[d+1]!=s.lv[d])[0]:
            for st in s.L[l]["steps"][s.lv[d][l]:s.lv[d+1][l]]:
                for q,v in st[0]:
                    if q==i: snk.setdefault("UP "+re.sub(r"[\d.]+","#",s.names[l]),[]).append(v)
    f=lambda g:{k:round(sum(v)) for k,v in sorted(g.items(),key=lambda t:-sum(t[1]))[:6]}
    print(it,"in",f(src),"out",f(snk),"stock",[round(s.have[d,i]) for d in (0,50,101,202,303)])
# price paid per rare badge, and what the badge steps look like
p=[(sum(v for i,v in u["cost"] if I[i]=="2")/v2,D[:,k].sum()*v2,u["name"]) for k,u in enumerate(s.U) if u["name"].startswith("dawn quick") for i2,v2 in list(u["flat"])+list(u["scaled"]) if I[i2]=="301" and D[:,k].sum()]
for x in sorted(p): print("D per badge %.2f  bought %.0f  %s"%x)
B=[k for k,n in enumerate(s.names) if n.startswith("badge")]
print(len(B),"badge ladders;",[(s.names[k],int(s.lv[0][k]),int(s.lv[-1][k]),len(s.L[k]["steps"]),s.L[k]["steps"][min(s.lv[-1][k],len(s.L[k]["steps"])-1)][0]) for k in B[:6]])
# worth: take all badge levels bought after day 316 away
Q=[]
for d in (50,100,150,202,250,300):
    for g in (["badge"],["affinity"],["prayer"],["dungeon"],["statues"],["season"],["dish"],["pet#"],):
        al=[[k,int(s.lv[0][k])] for k,n in enumerate(s.names) if n.startswith(g[0]) and s.lv[d+1][k]!=s.lv[0][k]]
        Q.append([d,al])
json.dump(Q,open("bq.json","w"))
