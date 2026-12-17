import itertools, math
import grp
C=grp.C
c="Shushi"
def best(extraA,extraP):
    A,pas=grp.pool(c,"full","half")
    ma,mp_=C.available("Fashi","cheap")
    base_a=[10031,10072,10028,10036]; base_p=[10520,10555,10583,10550]
    res=[]
    for a in itertools.combinations(base_a+extraA,4):
        for p in itertools.combinations(base_p+extraP,4):
            k,d=C.evaluate(c,[A[i] for i in a],list(p),C.ALLSCEN)
            res.append((-math.log(k)+.35*math.log(d),k,d,a,p))
    return max(res)
if __name__=="__main__":
    z=best([],[])
    print("base kill %.0f"%z[1])
    out=[]
    for s in (10030,10004,10038,10041,10034,10075):
        r=best([s],[]); out.append((100*(z[1]/r[1]-1),100*(r[2]/z[2]-1),s,r))
    for s in (10502,10556,10569,10576,10602):
        r=best([],[s]); out.append((100*(z[1]/r[1]-1),100*(r[2]/z[2]-1),s,r))
    for k,d,s,r in sorted(out,reverse=True,key=lambda x:x[0]+.35*x[1]):
        gone=[C.NAME[i] for i in (10031,10072,10028,10036,10520,10555,10583,10550) if i not in r[3]+r[4]]
        print("%-20s kill %+.0f%% survive %+.0f%% drop %s"%(C.NAME[s],k,d,gone if s in r[3]+r[4] else "(not used)"))
