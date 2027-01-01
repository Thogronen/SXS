"""First things the play could not do though the calculation (all whole) said so."""
import sys,os,json,collections; sys.path.insert(0,"C:/Github/SXS/scripts"); sys.path.insert(0,".")
import op2 as O; from year_calc import search; import numpy as np; search.EXE='../petfix/fast/release/year_plan.exe'
w,m=sys.argv[1],"m113.json"; lim=int(sys.argv[2])
O.ran(search.EXE,"facts",m,w+"/p.json",w+"/f.json"); q=O.load(m,w+"/f.json",search.EXE,w); s=O.load(m,w+"/one_facts.json",search.EXE,w)
P=json.load(open(w+"/p.json")); ix={u["name"]:k for k,u in enumerate(q.U)}; W=np.zeros((q.nd,len(q.U)))
for n,d,k in P["uses"]: W[d,ix[n]]+=k
PL=np.array(P["levels"]).T; n=0; auto=s.tpb|{u for v in s.cnt.values() for u in v}
print("gain by day 14/28/56/84/113:",[round(float((q.log-s.log)[:d].sum()/q.nd),4) for d in (14,28,56,84,113)])
for d in range(q.nd):
    out=[]
    for u in np.nonzero(np.abs(W[d]-q.done[d])>1e-6)[0]:
        if u in auto: continue
        U=q.U[u]; h=q.have[d+1]
        out.append("%s want %g did %g [%s]"%(U["name"],W[d,u],q.done[d,u]," ".join("%s left %.4g/%g"%(q.I[i],h[i],c) for i,c in U["cost"])))
    lv=[]
    for k,l in enumerate(q.L):
        a,b=int(PL[d,k]+1e-3),int(q.lv[d+1][k])
        if l["free"] or k in (q.K,q.R) or a==b: continue
        st=l["steps"][b]; 
        if a>b: lv.append("%s want %d is %d [%s]%s"%(q.names[k],a,b," ".join("%s has %.5g of %.5g"%(q.I[i],q.have[d+1][i],c) for i,c in st[0] if q.have[d+1][i]<c),"".join(" needs %s %d"%(q.names[x],v) for x,v in st[3] if q.lv[d+1][x]<v)))
    if out or lv:
        print("DAY",d+1); [print("   use",x) for x in out[:9]]; [print("   lvl",x) for x in lv[:9]]; n+=1
    if n>=lim: break
