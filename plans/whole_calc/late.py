import sys; sys.path.insert(0,"C:/Github/SXS/scripts"); sys.path.insert(0,".")
import op2 as O; from year_calc import search; import numpy as np; search.EXE='../petfix/fast/release/year_plan.exe'
w,m=sys.argv[1],"m113.json"; O.ran(search.EXE,"facts",m,w+"/p.json",w+"/f.json"); q=O.load(m,w+"/f.json",search.EXE,w); s=O.load(m,w+"/one_facts.json",search.EXE,w)
g=q.log-s.log; print("daily gain",[(d+1,round(float(g[d]),3)) for d in range(28,113,4)])
seen=set()
for d in range(28,q.nd):
    out=[]
    for k,l in enumerate(q.L):
        a,b=int(s.lv[d+1][k]),int(q.lv[d+1][k])
        if b<a and k not in seen:
            seen.add(k); st=l["steps"][b]; out.append("%s was %d is %d [%s]%s"%(q.names[k],a,b," ".join("%s has %.5g of %.5g"%(q.I[i],q.have[d+1][i],c) for i,c in st[0] if q.have[d+1][i]<c),"".join(" needs %s %d"%(q.names[x],v) for x,v in st[3] if q.lv[d+1][x]<v)+(" Power %.4g of %.4g"%(np.exp(q.log[d]),st[5]) if st[5]>np.exp(q.log[d]) else "")))
    if out: print("DAY",d+1); [print("   ",x) for x in out[:7]]
    if len(seen)>int(sys.argv[2]): break
