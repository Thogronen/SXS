"""One plan: which upgrade when is decided together with all that pays for it, as changes to a plan already played, day by day.
onelp.py <model> <facts> <out plan> <canon plan> <workdir tag> [reach]"""
import sys,json,time,subprocess,math,numpy as np,highspy
from collections import defaultdict
from led import Led
DUMP=False; ALLROWS=True; EARLY=[1,2,4,8,14,30,60]; LATE=[1,4,10,25,60]
def chunks(s,most=12):
    """ladder -> [(from level, to level, day taken or nd)]"""
    out={}
    for n,l in enumerate(s.L):
        if n in (s.K,s.R) or not l["steps"]: continue
        lv=s.lv[:,n]; c=[]
        for d in range(s.nd):
            a,b=lv[d],lv[d+1]
            if b>a:
                k=max(1,math.ceil((b-a)/20)) if not l["free"] else 1; w=[a+(b-a)*q//k for q in range(k+1)]
                c+=[(int(x),int(y),d) for x,y in zip(w,w[1:]) if y>x]
        a=int(lv[-1]); w=1; top=min(len(l["steps"]),a+sum(y-x for x,y,_ in c)//2+5)
        while a<top and not l["free"]: b=min(top,a+w); c.append((a,b,s.nd)); a=b; w=min(w*2,20)
        if c: out[n]=c
    return out
def build(s,reach=89,tell=print):
    t0=time.time(); nd,nI=s.nd,s.nI; C=chunks(s); rest=s.rebuild()
    cnt=s.cnt; tpb=s.tpb
    pow_=np.exp(s.log)
    # ---- moves
    seas=s.m["seasons"]; moves=[]      # (n, chunk k, from day, to day)
    for n,c in C.items():
        l=s.L[n]
        for k,(a,b,t) in enumerate(c):
            st=l["steps"][a:b]; open_=max([x[4] for x in st])-s.first; p=max(x[5] for x in st)
            lo=max(open_,(l["s0"] or 0)-s.first,0); hi=((l["s1"] or 10**7)-s.first)
            to=[t-e for e in EARLY if e<=reach and t-e>=lo]
            if t==nd and l["s1"] and hi<nd-1 and False: pass
            if t==nd: to=[x for x in [t-1,t-3,t-7,t-14,t-25,t-40,t-60,t-90,t-120,t-160,t-200,t-250] if lo<=x<=hi] if not l["s1"] else [x for x in [hi-1,hi-5,hi-10,hi-20,hi-35,hi-50] if lo<=x<=hi]
            for b_ in to:
                if b_<=hi and (p<=0 or pow_[b_]>=p) and b_<nd: moves.append((n,k,t,b_))
            if not l["free"] and t<nd:
                for e in LATE:
                    if e<=reach and t+e<nd and t+e<=hi: moves.append((n,k,t,t+e))
                if nd-t<=reach: moves.append((n,k,t,nd))
    # ---- what a chunk is worth an evening
    samp=sorted(set(list(range(0,nd,25))+[nd-1]+[x-s.first for a,b_,c_ in seas for x in (b_,c_) if 0<=x-s.first<nd]))
    q={}
    def ask(d,n,x): return q.setdefault((d,n,int(x)),len(q))
    want={}
    rng=defaultdict(lambda:[nd,0])
    for n,k,t,b in moves: r=rng[n,k]; r[0]=min(r[0],t,b); r[1]=max(r[1],t,b)
    sea=lambda d:next(i for i,(a,x,y) in enumerate(seas) if x<=d+s.first<=y)
    seaof=np.array([sea(d) for d in range(nd)])
    for (n,k),(x,y) in rng.items():
        near=[d for d in samp if x-25<=d<=y+25]; want[n,k]=[(d,ask(d,n,C[n][k][0]),ask(d,n,C[n][k][1])) for d in near]
    json.dump([[d,[[n,x]]] for d,n,x in q],open(s.tag+"_q.json","w"))
    subprocess.run(["./op4.exe","ask",s.model,s.canon,s.tag+"_a.json",s.tag+"_q.json","4"],check=True,capture_output=True)
    A=json.load(open(s.tag+"_a.json")); worth={}
    for key,w in want.items():
        g=np.zeros(nd+1); ds=[d for d,_,_ in w]; v=[A[j]-A[i] for _,i,j in w]
        a_,z_=rng[key][0],min(rng[key][1],nd); da=np.array(ds); va=np.array(v)
        for q_ in set(seaof[a_:z_]):
            xs=np.arange(a_,z_)[seaof[a_:z_]==q_]; sel=seaof[da]==q_
            if sel.any(): g[xs]=np.interp(xs,da[sel],va[sel])
        worth[key]=np.concatenate([[0],np.cumsum(g[:nd])])       # worth[x] = sum of days < x
    tell(f"{len(moves)} moves of {sum(map(len,C.values()))} pieces, {len(q)} Power questions, {time.time()-t0:.0f}s")
    # ---- which uses matter
    useful=np.zeros(nI,bool)
    for n in C:
        for a,b,_ in C[n]:
            for st in s.L[n]["steps"][a:b]:
                for i,_v in st[0]: useful[i]=True
    ever=s.done.sum(0)>0; keep=ever.copy(); outs=[[i for i,v in u["scaled"]+u["flat"]]+[i for p in u["pact"] for i,v in p[1]+p[2]] for u in s.U]
    for i in cnt: useful[i]=True
    while True:
        n0=keep.sum()
        for u,U in enumerate(s.U):
            if keep[u] or any(useful[i] for i in outs[u]):
                keep[u]=True
                for i,c in U["cost"]: useful[i]=True
        if keep.sum()==n0: break
    cols_u=[];lo=[];hi=[];obj=[];R=[];Cc=[];V=[]
    X={}; rows={}
    def rw(d,i): return rows.setdefault((d,i),len(rows))
    def col(l,h,o): lo.append(l);hi.append(h);obj.append(o); return len(lo)-1
    lvE=s.lv[1:]; caps=defaultdict(list)
    for d in range(nd):
        day=s.first+d; lv=lvE[d]
        for u in np.nonzero(keep)[0]:
            U=s.U[u]; dn=s.done[d,u]
            auto=u in tpb
            if U["versions"] and dn==0: continue
            if dn==0:
                if not(U["d0"]<=day<=U["d1"]) or (U["ur"] and lv[s.R]>=U["ur"]) or (U["uk"] and lv[s.K]>=U["uk"]) or any(lv[a]<b for a,b in U["needs"]): continue
                if U["power"]>0 and pow_[d]<U["power"] and not(U["outrank"] and lv[s.K]>=U["outrank"]): continue
                if any(cnt.get(i) and u in cnt[i] for i,_ in U["cost"]): continue
            h=U["caps"][0]-dn if U["caps"][0]>0 else np.inf
            j=col(-dn,max(h,0),0.0); cols_u.append((j,d,u))
            for i,v in s.net(u,d).items():
                if v: R.append(rw(d,i));Cc.append(j);V.append(v)
            for w,key in ((1,(day-1)//7),(2,(day-1)//30),(3,sea(d)),(4,0)):
                if U["caps"][w]>0: caps[w,u,key].append((j,1.0,dn,U["caps"][w]))
            if U["group"]>=0 and U["glim"]>0:
                caps["g",U["group"],{0:day,1:(day-1)//7,2:(day-1)//30,3:U["sid"]}.get(U["gper"],0)].append((j,U["gw"],dn*U["gw"],U["glim"]))
        for i,us in cnt.items():       # turned over by itself every evening
            us=[u for u in us if s.U[u]["d0"]<=day<=s.U[u]["d1"] and not(s.U[u]["ur"] and lv[s.R]>=s.U[u]["ur"]) and all(lv[a]>=b for a,b in s.U[u]["needs"])]
            if us:
                j=col(-max(-rest[d,i],0),np.inf,0.0)
                for ii,v in s.net(us[-1],d).items(): R.append(rw(d,ii));Cc.append(j);V.append(v)
    nu=len(lo)
    # moves
    by=defaultdict(list)
    fl={}
    for z,(n,k,t,b) in enumerate(moves):
        a0,b0,_=C[n][k]; w=worth[n,k]; g=(w[t]-w[b]) if b<t else -(w[min(b,nd)]-w[t]); l=s.L[n]
        j=col(0,1,float(g)); by[n,k].append((j,t,b)); cost=defaultdict(float); flow=defaultdict(float)
        for st in l["steps"][a0:b0]:
            for i,v in st[0]: cost[i]-=v
            for i,v in st[1]: cost[i]+=v
            for i,v in st[2]: flow[i]+=v
        for i,v in cost.items():
            if v:
                if b<nd: R.append(rw(b,i));Cc.append(j);V.append(v)
                if t<nd: R.append(rw(t,i));Cc.append(j);V.append(-v)
        if flow:
            for x in range(min(t,b),min(max(t,b),nd)):
                if (n,x) not in fl: fl[n,x]=0.0 if l["s1"] and x+s.first>l["s1"] else s.factor(n,lvE[x])
                for i,v in flow.items():
                    y=v*fl[n,x]*s.itemfac(i,lvE[x])*(1 if b<t else -1)
                    if y: R.append(rw(x,i));Cc.append(j);V.append(y)
    # stock carried: X[d,i]
    touched=sorted({i for _,i in rows}); 
    for i in touched:
        fin=i in s.hold; rowlo=None
        if i in cnt: pass
        for d in range(nd):
            r=rw(d,i); capd=s.hold[i][lvE[d][s.K]] if fin else np.inf; H=max(s.have[d+1,i],0)
            daily=fin and s.most[i]<=0
            if not daily:
                j=col(-H,max(capd-H,0) if fin else np.inf,0.0); R.append(r);Cc.append(j);V.append(-1.0)
                if d+1<nd: R.append(rw(d+1,i));Cc.append(j);V.append(1.0)
            if fin: j=col(-max(-rest[d,i],0),np.inf,0.0); R.append(r);Cc.append(j);V.append(-1.0)
    nr=len(rows); rl=[0.0]*nr; ru=[0.0]*nr
    def add(terms,a,b):
        r=len(rl); rl.append(a);ru.append(b)
        for j,v in terms: R.append(r);Cc.append(j);V.append(v)
    ncap=0
    for key,x in caps.items():
        if all(not np.isfinite(hi[j]) or True for j,*_ in x):
            lim=x[0][3]; dn=sum(y[2] for y in x); past=0
            if key[0]=="g": past=s.pg.get((key[1],key[2]),0)
            elif s.first>1: past=s.pc.get((key[0],key[1]),0) if key[2]==s.now[key[0]] else 0
            add([(j,w) for j,w,_,_ in x],-np.inf,max(lim-dn-past,0)); ncap+=1
    # order: what stands at evening d of a piece is no more than of what it needs
    def z(n,k,d):
        t=C[n][k][2]; return (1.0 if t<=d else 0.0),[(j,1.0) for j,tt,b in by.get((n,k),[]) if b<=d<tt]+[(j,-1.0) for j,tt,b in by.get((n,k),[]) if tt<=d<b]
    npre=0; seen=set()
    def order(n,k,m,q,d):
        nonlocal npre
        if d>=nd or d<0 or (n,k,m,q,d) in seen: return
        seen.add((n,k,m,q,d)); a,x=z(n,k,d); b,y=z(m,q,d)
        if (not x and a==0) or (not y and b==1): return
        add(x+[(j,-v) for j,v in y],-np.inf,b-a); npre+=1
    at={n:[c[1] for c in C[n]] for n in C}
    for n,c in C.items():
        for k,(a0,b0,t) in enumerate(c):
            for j_,tt,b in list(by.get((n,k),[])):
                for d in {b,b-1,tt,tt-1}:
                    if k>0: order(n,k,n,k-1,d)
                    if k+1<len(c): order(n,k+1,n,k,d)
            need={}
            for st in s.L[n]["steps"][a0:b0]:
                for m,v in st[3]: need[m]=max(need.get(m,0),v)
            if s.L[n]["within"]>=0: need[s.L[n]["within"]]=max(need.get(s.L[n]["within"],0),b0)
            for m,v in need.items():
                if m==n: continue
                ds={d for _,tt,b in by.get((n,k),[]) for d in (b,)}
                if v<=s.lv[0][m]: continue
                if m in C and v<=C[m][-1][1]:
                    q_=int(np.searchsorted(at[m],v)); ds|={d for _,tt,b in by.get((m,q_),[]) for d in (tt,tt-1,b,b-1)}
                    for d in ds: order(n,k,m,q_,d)
                else:
                    for d in ds:
                        if d<nd and s.lv[d+1][m]<v:
                            for j,tt,b in by[n,k]:
                                if b==d and b<tt: hi[j]=0.0
    for key,js in by.items(): add([(j,1.0) for j,_,_ in js],-np.inf,1.0)
    tell(f"{nu} use-days, {len(lo)} columns, {len(rl)} rows, {len(V)} entries, {ncap} limits, {npre} order rows; {time.time()-t0:.0f}s")
    return dict(nu=nu,nstock=nr,ncap=ncap,nord=npre,z0=nu,zn=nu+len(moves),lo=lo,hi=hi,obj=obj,R=R,C=Cc,V=V,rl=rl,ru=ru,cols_u=cols_u,by=by,ch=C,rows=rows)
def solve(b,secs=600,method="ipm",threads=4,tell=print,cross="off"):
    import scipy.sparse as sp
    n=len(b["lo"]);r=len(b["rl"]); A=sp.csc_matrix((b["V"],(b["R"],b["C"])),shape=(r,n)); A.sum_duplicates()
    # scale rows of stocks by their size
    big=np.maximum(np.abs(A).max(axis=1).toarray().ravel(),1e-9); 
    h=highspy.Highs(); 
    for k,v in dict(output_flag=False,solver=method,run_crossover=cross,time_limit=float(secs),threads=threads,ipm_optimality_tolerance=1e-7).items(): h.setOptionValue(k,v)
    lp=highspy.HighsLp(); lp.num_col_=n;lp.num_row_=r;lp.sense_=highspy.ObjSense.kMaximize
    D=sp.diags(1/big); A=(D@A).tocsc()
    lp.col_cost_=np.array(b["obj"]);lp.col_lower_=np.array(b["lo"],float);lp.col_upper_=np.array(b["hi"],float);lp.row_lower_=np.array(b["rl"])/big;lp.row_upper_=np.array(b["ru"])/big
    lp.a_matrix_.format_=highspy.MatrixFormat.kColwise;lp.a_matrix_.start_=A.indptr;lp.a_matrix_.index_=A.indices;lp.a_matrix_.value_=A.data
    h.passModel(lp); t=time.time(); h.run(); st=h.modelStatusToString(h.getModelStatus()); x=np.array(h.getSolution().col_value); y=np.array(h.getSolution().row_dual)/big
    tell(f"{method}: {st}, gain {h.getInfo().objective_function_value:.4f} log-days, {time.time()-t:.0f}s"); return x,y
def even(A,rounds=6):
    """Rows and columns brought to one size: without it the solver overspends by half a percent and stops early."""
    import scipy.sparse as sp
    r=np.ones(A.shape[0]); q=np.ones(A.shape[1]); B=abs(A).tocsc()
    for _ in range(rounds):
        a=1/np.sqrt(np.maximum(B.tocsr().max(axis=1).toarray().ravel(),1e-12)); B=(sp.diags(a)@B).tocsc(); r*=a
        k=1/np.sqrt(np.maximum(B.max(axis=0).toarray().ravel(),1e-12)); B=(B@sp.diags(k)).tocsc(); q*=k
    return r,q,(sp.diags(r)@A@sp.diags(q)).tocsc()
def grow(b,secs=300,threads=4,tell=print,rounds=12,eps=1e-5,each=None,known=None):
    """The same answer as `solve`, reached from a small part of it: purchases and moves are let in once the prices say they pay, and
    order rows once they are broken. Prices of the last round hold for everything that is left out."""
    import scipy.sparse as sp
    n=len(b["lo"]);r=len(b["rl"]); A=sp.csc_matrix((b["V"],(b["R"],b["C"])),shape=(r,n)); A.sum_duplicates(); t0=time.time()
    lo,hi,obj,rl,ru=(np.array(b[k],float) for k in ("lo","hi","obj","rl","ru")); big=np.maximum(np.abs(A).max(axis=1).toarray().ravel(),1e-9); A=(sp.diags(1/big)@A).tocsc(); rl/=big;ru/=big; Ar=A.tocsr()
    C=np.ones(n,bool); C[:b["nu"]]=lo[:b["nu"]]<-1e-9; C[b["z0"]:b["zn"]]=obj[b["z0"]:b["zn"]]>0
    if known:
        for c,d,u in b["cols_u"]:
            if (d,u) in known: C[c]=True
    o0=b["nstock"]+b["ncap"]; Rr=np.ones(r,bool); Rr[o0:o0+b["nord"]]=ALLROWS; x=np.zeros(n); best=None
    for k in range(rounds):
        ci=np.nonzero(C)[0]; ri=np.nonzero(Rr)[0]; S=Ar[ri][:,ci].tocsc(); h=highspy.Highs()
        for kk,v in dict(output_flag=False,solver="ipm",run_crossover="off",ipm_optimality_tolerance=1e-5,time_limit=float(secs),threads=threads).items(): h.setOptionValue(kk,v)
        lp=highspy.HighsLp(); lp.num_col_=len(ci);lp.num_row_=len(ri);lp.sense_=highspy.ObjSense.kMaximize
        r_,q_,S=even(S); lp.col_cost_=obj[ci]*q_;lp.col_lower_=lo[ci]/q_;lp.col_upper_=hi[ci]/q_;lp.row_lower_=rl[ri]*r_;lp.row_upper_=ru[ri]*r_
        lp.a_matrix_.format_=highspy.MatrixFormat.kColwise;lp.a_matrix_.start_=S.indptr;lp.a_matrix_.index_=S.indices;lp.a_matrix_.value_=S.data
        if DUMP: import pickle; pickle.dump((S,obj[ci],lo[ci],hi[ci],rl[ri],ru[ri]),open('lp.pickle','wb')); sys.exit()
        h.passModel(lp); t=time.time(); h.run(); st=h.modelStatusToString(h.getModelStatus()); so=h.getSolution(); x=np.zeros(n); x[ci]=np.array(so.col_value)*q_; y=np.zeros(r); y[ri]=np.array(so.row_dual)*r_; g=h.getInfo().objective_function_value
        if each: each(x,k)
        rc=obj-A.T@y; can=(~C)&(((rc>eps)&(hi>1e-9))|((rc<-eps)&(lo<-1e-9))); ax=Ar@x; broke=(~Rr)&(ax>ru+1e-4)
        room=np.where(rc>0,np.minimum(hi,1e3),0)*rc; bound=room[can].sum()
        tell(f"  {k}: {st} gain {g:.4f}, {len(ci)} columns {len(ri)} rows, {time.time()-t:.0f}s; {can.sum()} more pay, {broke.sum()} orders broken")
        if not can.any() and not broke.any(): break
        if can.sum()>40000: th=np.partition((np.abs(rc))[can],-40000)[-40000]; can&=np.abs(rc)>=th
        C|=can; Rr|=broke
        if known is not None: known.clear(); known.update((d,u) for c,d,u in b["cols_u"] if can[c] or abs(x[c])>1e-6)
    tell(f"solved in {time.time()-t0:.0f}s"); return x,y/big
def in_order(s,uses):
    """The uses of each day in an order in which they can be done: what others of that day are paid with comes before them, so
    a purchase nothing else waits for comes last. uses: [[name, day, times]]."""
    idx={u["name"]:k for k,u in enumerate(s.U)}; day=defaultdict(list)
    for r in uses: day[r[1]].append(r)
    gives={}; out=[]
    for d in sorted(day):
        rs=day[d]; us=[idx[r[0]] for r in rs]
        for u in us:
            if u not in gives: U=s.U[u]; gives[u]=({i for i,_ in U["scaled"]+U["flat"]}|{i for p in U["pact"] for i,_ in p[1]+p[2]},{i for i,_ in U["cost"]})
        need=defaultdict(set)
        for k,u in enumerate(us):
            for i in gives[u][1]: need[i].add(k)
        # how many further uses hang on each: longest chain, a few rounds are enough (chains that close on themselves stay level)
        depth=[0]*len(us)
        for _ in range(8):
            new=[max([0]+[1+depth[q] for i in gives[u][0] for q in need.get(i,()) if q!=k]) for k,u in enumerate(us)]; new=[min(x,8) for x in new]
            if new==depth: break
            depth=new
        out+=[rs[k] for k in sorted(range(len(rs)),key=lambda k:(-depth[k],k))]
    return out
def plan(s,b,x,path,share=1.0):
    j=json.load(open(s.canon)); nd=s.nd; name=[u["name"] for u in s.U]; auto=s.tpb
    U=defaultdict(float)
    for n,d,k in j["uses"]: U[n,d]+=k
    for c,d,u in b["cols_u"]:
        if abs(x[c])>1e-7: U[name[u],d]+=x[c]*share
    L=j["levels"]; skip={name[u] for u in auto|{u for q in s.cnt.values() for u in q}}
    for n,c in b["ch"].items():
        if s.L[n]["free"]: continue
        base=s.lv[0][n]; got=np.full(nd,float(base))
        for k,(a0,b0,t) in enumerate(c):
            z=np.zeros(nd); z[t:]=1.0
            for j_,tt,bb in b["by"].get((n,k),[]):
                v=x[j_]*share
                if bb<tt: z[bb:tt]+=v
                else: z[tt:bb]-=v
            got+=np.floor(np.clip(z,0,1)*(b0-a0)+1e-3)
        L[n]=[float(v) for v in np.maximum.accumulate(got)]
    json.dump({"levels":L,"uses":in_order(s,[[n,d,k] for (n,d),k in sorted(U.items(),key=lambda e:e[0][1]) if k>1e-7 and n not in skip])},open(path,"w"))
def load(model,facts,canon,tag):
    s=Led(model,facts); s.model,s.canon,s.tag=model,canon,tag; p=s.m["past"]
    s.pg={(int(a),int(k)):v for a,k,v in p["group"]}; s.now={1:p["wk"],2:p["mo"],3:next(i for i,x in enumerate(s.m["seasons"]) if x[1]<=s.first<=x[2]),4:0}
    s.pc={(w,int(u)):v for w,key in ((1,"week"),(2,"month"),(3,"season"),(4,"once")) for u,v in p[key]}
    s.tpb={u for u,U in enumerate(s.U) if U["name"].startswith("tp tax band ")}
    s.cnt={i:[u for u,U in enumerate(s.U) if [tuple(c) for c in U["cost"]]==[(i,1.0)] and not(U["caps"][0] or U["caps"][1] or U["caps"][2] or U["caps"][4]) and not(U["group"]>=0 and U["gown"])] for i in s.m["counted"]}
    return s
if __name__=="__main__":
    s=load(*sys.argv[1:3],sys.argv[4],sys.argv[5]); T=lambda x:print(x,flush=True); tag=sys.argv[5]
    b=build(s,int(sys.argv[6]),T); R=int(sys.argv[7]) if len(sys.argv)>7 else 6
    def each(x,k):
        for sh in (1.0,0.5):
            plan(s,b,x,f"{tag}_{k}_{sh}.json",sh); T("   played share %.1f: "%sh+subprocess.run(["./op4.exe","play",sys.argv[1],f"{tag}_{k}_{sh}.json",tag+"_o.json"],capture_output=True,text=True).stderr.split(",")[0])
    x,y=grow(b,tell=T,rounds=R,each=each); plan(s,b,x,sys.argv[3])
