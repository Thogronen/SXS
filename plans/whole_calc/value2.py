"""Where expected and played books differ, in the calculation's own prices (score units). Whole engine, days 1-113, first step of width 14."""
import sys,os,json,numpy as np,collections,re; sys.path.insert(0,"C:/Github/SXS/scripts"); sys.path.insert(0,".")
import op2 as O
from year_calc import search
m="m113.json"; w="w_val"; os.makedirs(w,exist_ok=True); fam=lambda n:re.sub(r"[\d.]+","#",n)
s=O.facts(search.EXE,w,m,"s113.json"); O.as_played(s,s.canon); b=O.build(s,14,1); x,y=O.grow(b,secs=300,threads=1,rounds=1); nd=s.nd
O.plan(s,b,x,w+"/p.json",1.0); O.ran(search.EXE,"facts",m,w+"/p.json",w+"/f.json"); q=O.load(m,w+"/f.json",search.EXE,w)
price=np.zeros((nd,s.nI))
for (d,i),r in b["rows"].items(): price[d,i]=-y[r]
print("prices: positive %d negative %d"%((price>1e-9).sum(),(price<-1e-6).sum()))
ex=s.done.copy()
for c,d,u in b["cols_u"]: ex[d,u]+=x[c]
auto=s.tpb|{u for v in s.cnt.values() for u in v}
pj=json.load(open(w+"/p.json")); idx={u["name"]:k for k,u in enumerate(s.U)}; wi=np.zeros_like(ex)
for n,d,k in pj["uses"]: wi[d,idx[n]]+=k
rs,rq=s.rebuild(),q.rebuild(); own=set(b["own"])
# claimed waste: the fin columns with cost -1 after the stock column. find by value: columns beyond moves not in stk
stk=set(b["stk"].values()); zn=b["zn"]; colrow={}
for r,c in zip(b["R"],b["C"]):
    if c>=zn and c not in stk: colrow[c]=r
inv={r:k for k,r in b["rows"].items()}; waste=collections.Counter(); wq=collections.Counter()
for c,r in colrow.items():
    if r in inv and x[c]<0: d,i=inv[r]; waste[s.I[i]]+=-x[c]*price[d,i]; wq[s.I[i]]+=-x[c]
T=lambda c,n=14:[(k,round(v/nd,4)) for k,v in sorted(c.items(),key=lambda e:-abs(e[1]))[:n]]
print("promise %.4f"%(sum(o*v for o,v in zip(b["obj"],x))/nd))
print("\nA waste it counts on winning back:",round(sum(waste.values())/nd,4),T(waste))
R=collections.Counter()
for d,i in zip(*np.nonzero(np.abs(rs-rq)>1e-6)): R[s.I[i]]+=(rs[d,i]-rq[d,i])*price[d,i]
print("\nB unexplained in/out differs start vs played:",round(sum(R.values())/nd,4),T(R))
F=collections.Counter(); K=collections.Counter(); G=collections.Counter()
# flows expected with partial moves: from obj rows of moves
mv=collections.defaultdict(float); mi=collections.defaultdict(list)
for r,c,v in zip(b["R"],b["C"],b["V"]):
    if b["z0"]<=c<zn and abs(x[c])>1e-7 and r in inv: mv[inv[r]]+=v*x[c]; mi[c].append((r,v))
def income(S):
    f=np.zeros((nd,s.nI)); k=np.zeros((nd,s.nI))
    for d in range(nd):
        for i,v in S.m["base"]: f[d,i]+=v*S.itemfac(i,S.lv[d+1])
        for n,c in S.cum.items():
            l=S.L[n]
            if l["s1"] and S.first+d>l["s1"]: continue
            for i,v in c[S.lv[d+1][n]].items(): f[d,i]+=v*S.factor(n,S.lv[d+1])*S.itemfac(i,S.lv[d+1])
        for n in np.nonzero(S.lv[d+1]!=S.lv[d])[0]:
            for st in S.L[n]["steps"][S.lv[d][n]:S.lv[d+1][n]]:
                for i,v in st[0]: k[d,i]-=v
                for i,v in st[1]: k[d,i]+=v
    return f,k
fs,ks=income(s); fq,kq=income(q); E=fs+ks
for (d,i),v in mv.items(): E[d,i]+=v
D=(E-fq-kq)*price
print("\nC upgrades' costs and income, expected minus played:",round(D.sum()/nd,4),T({s.I[i]:D[:,i].sum() for i in range(s.nI)}))
U=collections.Counter(); per=collections.Counter(); 
for d in range(nd):
    for u in np.nonzero(np.abs(ex[d]-q.done[d])>1e-6)[0]:
        v=sum(a*price[d,i] for i,a in s.net(u,d).items()); U[fam(s.U[u]["name"])]+=v*(ex[d,u]-q.done[d,u])
print("\nD uses expected minus done, at their profit:",round(sum(U.values())/nd,4),T(U,24))
P=collections.Counter()
for d in range(nd):
    for u in np.nonzero(np.abs(ex[d]-wi[d])>1e-6)[0]:
        if u in auto: P[fam(s.U[u]["name"])]+=(ex[d,u]-q.done[d,u])
print("\nautomatic uses expected minus done (times)",[(k,round(v)) for k,v in P.most_common(8)])
O_=collections.Counter()
for d in range(nd):
    for u in np.nonzero(q.done[d]-wi[d]>.5)[0]:
        if u not in auto: O_[fam(s.U[u]["name"])]+=q.done[d,u]-wi[d,u]
print("\nextra: done more than wished that day (times)",[(k,round(v)) for k,v in O_.most_common(14)])
np.savez(w+"/v.npz",price=price,ex=ex,wi=wi)

I={n:k for k,n in enumerate(s.I)}; fam2=lambda n:re.sub(r"\d+@.*|[\d.]+","#",n)
H=s.have[1:].copy()
for (d,i),j in b["stk"].items(): H[d,i]+=x[j]
for it in ("XP","41400"):
    i=I[it]; print("\n=====",it,"hold",s.hold.get(i,[None])[:3] if i in s.hold else None)
    tot=lambda A:(round(float((A*price[:,i]).sum()/nd),4),"%.3g"%A.sum())
    us=np.array([sum(s.net(u,d).get(i,0)*s.done[d,u] for u in np.nonzero(s.done[d])[0]) for d in range(nd)]); ue=np.array([sum(s.net(u,d).get(i,0)*ex[d,u] for u in np.nonzero(np.abs(ex[d])>1e-9)[0]) for d in range(nd)]); uq=np.array([sum(q.net(u,d).get(i,0)*q.done[d,u] for u in np.nonzero(q.done[d])[0]) for d in range(nd)])
    wst=np.zeros(nd)
    for c,r in colrow.items():
        if r in inv and inv[r][1]==i: wst[inv[r][0]]+=-x[c]
    print("uses:   start",tot(us)," expected",tot(ue)," played",tot(uq)); print("flows:  start",tot(fs[:,i])," expected(+cost)",tot(E[:,i])," played",tot(fq[:,i]),"cost start",tot(ks[:,i])," played",tot(kq[:,i])); print("unexplained: start",tot(rs[:,i])," played",tot(rq[:,i])," waste won back",tot(wst))
    print("end stock start %.3g expected %.3g played %.3g"%(s.have[-1,i],H[-1,i],q.have[-1,i])); dd=[10,20,30,40,46,50,60,70,80,90,100,112]
    print("price x1e9",[round(price[d,i]*1e9,3) for d in dd]); print("stock start   ",["%.2g"%s.have[d+1,i] for d in dd]); print("stock expected",["%.2g"%H[d,i] for d in dd]); print("stock played  ",["%.2g"%q.have[d+1,i] for d in dd]); print("unexplained   ",["%.2g"%rs[d,i] for d in dd])
    lad=[n for n,l in enumerate(s.L) if any(k==i for st in l["steps"] for k,_ in st[0])]; W=s.lv[1:].astype(float).copy()
    for n in lad:
        for k,(a0,b0,t_) in enumerate(b["ch"].get(n,[])):
            for j,tt,bb in b["by"].get((n,k),[]):
                if bb<tt: W[bb:tt,n]+=x[j]*(b0-a0)
                else: W[tt:bb,n]-=x[j]*(b0-a0)
        if (abs(W[:,n]-s.lv[1:,n])>.3).any(): print("  %-22s free %s"%(s.names[n],s.L[n]["free"]),"start",[int(s.lv[d+1][n]) for d in dd],"wants",[round(float(W[d,n]),1) for d in dd],"played",[int(q.lv[d+1][n]) for d in dd])
