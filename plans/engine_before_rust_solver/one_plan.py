"""One plan: which upgrade when is worked out together with everything that pays for it, day by day.

The plan as it was really played is a ledger: every stock on every day, and what each upgrade and use put in or took out.
One linear problem decides changes to it all at once: a piece of an upgrade some days earlier or later (worth: the playback's own
Power gain an evening) and every purchase, sale and run. The playback (year_plan.exe) then says what really comes of it, and what
was really played is what the next step begins with, for as long as it gets better (facts.md FG153). No rules of play in here."""
import json, math, os, shutil, subprocess, time
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor

import highspy
import numpy as np
import scipy.sparse as sp

EARLY, LATE = [1, 2, 4, 8, 14, 30, 60], [1, 4, 10, 25, 60]     # days a piece may move in one step; steps repeat
WIDTHS = (14, 7, 3)                             # most days a piece moves in a step: tried side by side
SHARES = (1.0, 0.8, 0.6, 0.4)                   # how much of a step is done: each is played
EVERY = 5                                       # days between two Power questions about a piece; what lies between is a straight line
PART = 14                                       # days in a stretch of a step that is also played by itself
SMALL = 5e-4                                    # 0.05% average Power: a step that gains less is the last
QUIET = lambda _text: None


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


def season(bounds, day):
    """Which season a day is in; days between two seasons have a number of their own."""
    return next((i for i, (_n, a, b) in enumerate(bounds) if a <= day <= b), -1 - sum(b < day for _n, _a, b in bounds))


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

def luck(name):
    """Where a use with a part of a chance begins to count: the same number as the playback's (yplay.rs `luck`)."""
    h = 0xcbf29ce484222325
    for b in name.encode():
        h = (h ^ b) * 0x100000001b3 & 0xffffffffffffffff
    return h / 2.0 ** 64


def offered(cap, at, period):
    """How many are there in this period: one of 0.5 a day is there whole on one day in two, not half on each."""
    return cap if cap == math.floor(cap) else math.floor(cap * (period + 1) + at) - math.floor(cap * period + at)


def best_open(s, u, d, power):
    """Of an offer that is there once a rank (the same thing at the same price), the best that is open on day d; None if none is."""
    day, lv, best = s.first + d, s.lv[d + 1], None
    done = [v for v in s.U[u]["versions"] if s.done[d, v] > 0]
    if done:
        return done[-1]              # the playback took the best one that was open: what that one gave may have opened the next
    for v in s.U[u]["versions"]:
        U = s.U[v]
        past = (U["ur"] and lv[s.R] >= U["ur"]) or (U["uk"] and lv[s.K] >= U["uk"]) or any(lv[a] < b for a, b in U["needs"])
        weak = U["power"] > 0 and power < U["power"] and not (U["outrank"] and lv[s.K] >= U["outrank"])
        if U["d0"] <= day <= U["d1"] and not past and not weak:
            best = v
    return best


def build(s,reach,threads=4,tell=QUIET):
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
            if t==nd: to=[x for x in [min(hi+1,nd)-e for e in EARLY if e<=reach] if lo<=x<=hi]      # not bought yet: from the last day on which it can be
            for b_ in to:
                if b_<=hi and (p<=0 or pow_[b_]>=p) and b_<nd: moves.append((n,k,t,b_))
            if not l["free"] and t<nd:
                for e in LATE:
                    if e<=reach and t+e<nd and t+e<=hi: moves.append((n,k,t,t+e))
                if nd-t<=reach: moves.append((n,k,t,nd))
    # ---- what a chunk is worth an evening
    samp=sorted(set(list(range(0,nd,EVERY))+[nd-1]+[x-s.first for a,b_,c_ in seas for x in (b_,c_) if 0<=x-s.first<nd]))
    q={}
    def ask(d,n,x): return q.setdefault((d,n,int(x)),len(q))
    want={}
    rng=defaultdict(lambda:[nd,0])
    for n,k,t,b in moves: r=rng[n,k]; r[0]=min(r[0],t,b); r[1]=max(r[1],t,b)
    sea=lambda d:season(seas,d+s.first)
    seaof=np.array([sea(d) for d in range(nd)])
    for (n,k),(x,y) in rng.items():
        near=[d for d in samp if x-25<=d<=y+25]; want[n,k]=[(d,ask(d,n,C[n][k][0]),ask(d,n,C[n][k][1])) for d in near]
    json.dump([[d,[[n,x]]] for d,n,x in q],open(s.q,"w"))
    subprocess.run([s.exe,"ask",s.model,s.canon,s.a,s.q,str(threads)],check=True,capture_output=True)
    A=json.load(open(s.a)); worth={}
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
    cols_u=[];own=[];lo=[];hi=[];obj=[];R=[];Cc=[];V=[]
    X={}; rows={}
    def rw(d,i): return rows.setdefault((d,i),len(rows))
    def col(l,h,o): lo.append(l);hi.append(h);obj.append(o); return len(lo)-1
    lvE=s.lv[1:]; caps=defaultdict(list)
    for d in range(nd):
        day=s.first+d; lv=lvE[d]
        for u in np.nonzero(keep)[0]:
            U=s.U[u]; dn=s.done[d,u]
            if U["versions"] and dn==0 and u!=best_open(s,u,d,pow_[d]): continue      # the same offer once a rank: the best one open
            if dn==0:
                if not(U["d0"]<=day<=U["d1"]) or (U["ur"] and lv[s.R]>=U["ur"]) or (U["uk"] and lv[s.K]>=U["uk"]) or any(lv[a]<b for a,b in U["needs"]): continue
                if U["power"]>0 and pow_[d]<U["power"] and not(U["outrank"] and lv[s.K]>=U["outrank"]): continue
                if any(cnt.get(i) and u in cnt[i] for i,_ in U["cost"]): continue
            h=offered(U["caps"][0],s.luck[u],day)-dn if U["caps"][0]>0 else np.inf
            j=col(-dn,max(h,0),0.0); cols_u.append((j,d,u))
            if u in tpb or (U["versions"] and dn==0): own.append(j)
            # opened only that day: what it gives cannot have paid for its own opening, so that counts from the next day
            own_door={i for a,lv_ in U["needs"] if s.lv[d][a]<lv_ for st in s.L[a]["steps"][:lv_] for i,_v in st[0]} if dn==0 else ()
            for i,v in s.net(u,d).items():
                at_=d+1 if v>0 and i in own_door else d
                if v and at_<nd: R.append(rw(at_,i));Cc.append(j);V.append(v)
            for w,key in ((1,(day-1)//7),(2,(day-1)//30),(3,sea(d)),(4,0)):
                if U["caps"][w]>0: caps[w,u,key].append((j,1.0,dn,offered(U["caps"][w],s.luck[u],{3:U["sid"],4:0}.get(w,key))))
            if U["group"]>=0 and U["glim"]>0:
                caps["g",U["group"],{0:day,1:(day-1)//7,2:(day-1)//30,3:U["sid"]}.get(U["gper"],0)].append((j,U["gw"],dn*U["gw"],U["glim"]))
        for i,us in cnt.items():       # turned over by itself every evening
            us=[u for u in us if s.U[u]["d0"]<=day<=s.U[u]["d1"] and not(s.U[u]["ur"] and lv[s.R]>=s.U[u]["ur"]) and all(lv[a]>=b for a,b in s.U[u]["needs"])]
            if us:
                j=col(-max(-rest[d,i],0),np.inf,0.0); own.append(j)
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
    # a tier opens with what is spent in the tiers below it: as much of a tier's offer can be had as the lower ones have paid for
    at_day=defaultdict(dict); ndoor=0
    for j,d,u in cols_u: at_day[u][d]=j
    gives=[defaultdict(float) for _ in s.U]
    for u,U in enumerate(s.U):
        for i,v in U["flat"]: gives[u][i]+=v
    for u in list(at_day):
        U=s.U[u]
        if not(U["caps"][4]>0): continue
        for a,k in U["needs"]:
            own_={i for st in s.L[a]["steps"][:k] for i,_v in st[0] if gives[u].get(i)}
            for i in own_:
                price=sum(v for st in s.L[a]["steps"][s.lv[0][a]:k] for i_,v in st[0] if i_==i)-s.have[0][i]
                if price<=0: continue
                lower=[v for v in at_day if gives[v].get(i) and all(k_<k for a_,k_ in s.U[v]["needs"] if a_==a)]
                run=[];had=0.0;days=sorted(at_day[u]);first=min([min(at_day[v]) for v in lower]+[days[0]])
                for d in range(first,days[-1]+1):
                    for v in lower:
                        had+=s.done[d,v]*gives[v][i]/price
                        if d in at_day[v]: run.append((at_day[v][d],gives[v][i]/price))
                    had-=s.done[d,u]/U["caps"][4]
                    if d in at_day[u]: run.append((at_day[u][d],-1.0/U["caps"][4])); add(list(run),-max(had,0.0),np.inf); ndoor+=1
    tell(f"{ndoor} rows for tiers opened by spending")
    for key,js in by.items(): add([(j,1.0) for j,_,_ in js],-np.inf,1.0)
    tell(f"{nu} use-days, {len(lo)} columns, {len(rl)} rows, {len(V)} entries, {ncap} limits, {npre} order rows; {time.time()-t0:.0f}s")
    return dict(own=own,nu=nu,nstock=nr,ncap=ncap,nord=npre,z0=nu,zn=nu+len(moves),lo=lo,hi=hi,obj=obj,R=R,C=Cc,V=V,rl=rl,ru=ru,cols_u=cols_u,by=by,ch=C,rows=rows)

def even(A,rounds=6):
    """Rows and columns brought to one size: without it the solver overspends by half a percent and stops early."""
    r=np.ones(A.shape[0]); q=np.ones(A.shape[1]); B=abs(A).tocsc()
    for _ in range(rounds):
        a=1/np.sqrt(np.maximum(B.tocsr().max(axis=1).toarray().ravel(),1e-12)); B=(sp.diags(a)@B).tocsc(); r*=a
        k=1/np.sqrt(np.maximum(B.max(axis=0).toarray().ravel(),1e-12)); B=(B@sp.diags(k)).tocsc(); q*=k
    return r,q,(sp.diags(r)@A@sp.diags(q)).tocsc()

def grow(b,secs=300,threads=4,tell=QUIET,rounds=12,eps=1e-5,each=None,known=None):
    """The same answer as `solve`, reached from a small part of it: purchases and moves are let in once the prices say they pay, and
    order rows once they are broken. Prices of the last round hold for everything that is left out."""
    n=len(b["lo"]);r=len(b["rl"]); A=sp.csc_matrix((b["V"],(b["R"],b["C"])),shape=(r,n)); A.sum_duplicates(); t0=time.time()
    lo,hi,obj,rl,ru=(np.array(b[k],float) for k in ("lo","hi","obj","rl","ru")); big=np.maximum(np.abs(A).max(axis=1).toarray().ravel(),1e-9); A=(sp.diags(1/big)@A).tocsc(); rl/=big;ru/=big; Ar=A.tocsr()
    C=np.ones(n,bool); C[:b["nu"]]=lo[:b["nu"]]<-1e-9; C[b["z0"]:b["zn"]]=True; C[b["own"]]=True       # later moves cost Power: no price would call them in
    if known:
        for c,d,u in b["cols_u"]:
            if (d,u) in known: C[c]=True
    o0=b["nstock"]+b["ncap"]; Rr=np.ones(r,bool); Rr[o0:o0+b["nord"]]=True; x=np.zeros(n); best=None
    for k in range(rounds):
        ci=np.nonzero(C)[0]; ri=np.nonzero(Rr)[0]; S=Ar[ri][:,ci].tocsc(); h=highspy.Highs()
        for kk,v in dict(output_flag=False,solver="ipm",run_crossover="off",ipm_optimality_tolerance=1e-5,time_limit=float(secs),threads=threads).items(): h.setOptionValue(kk,v)
        lp=highspy.HighsLp(); lp.num_col_=len(ci);lp.num_row_=len(ri);lp.sense_=highspy.ObjSense.kMaximize
        r_,q_,S=even(S); lp.col_cost_=obj[ci]*q_;lp.col_lower_=lo[ci]/q_;lp.col_upper_=hi[ci]/q_;lp.row_lower_=rl[ri]*r_;lp.row_upper_=ru[ri]*r_
        lp.a_matrix_.format_=highspy.MatrixFormat.kColwise;lp.a_matrix_.start_=S.indptr;lp.a_matrix_.index_=S.indices;lp.a_matrix_.value_=S.data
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

def as_played(s, to):
    """The levels held each evening and the uses made each day; what happens by itself is left out. The rank is wished for the evening before."""
    lv = s.lv.tolist()
    levels = [[lv[0][n]] + [lv[d + 1][n] for d in range(s.nd - 1)] if n == s.K else [lv[d + 1][n] for d in range(s.nd)] for n in range(len(s.L))]
    auto = s.tpb | {u for x in s.cnt.values() for u in x}
    uses = in_order(s, [[s.U[u]["name"], d, k] for d, us in enumerate(s.f["used"]) for u, k in us if u not in auto])
    with open(to, "w", encoding="utf-8") as f:
        json.dump({"levels": levels, "uses": uses}, f)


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
            got+=np.clip(z,0,1)*(b0-a0)
        L[n]=[float(v) for v in np.floor(np.maximum.accumulate(got)+0.5)]      # whole levels of the sum: a piece at a time loses one each
    json.dump({"levels":L,"uses":in_order(s,[[n,d,k] for (n,d),k in sorted(U.items(),key=lambda e:e[0][1]) if k>1e-7 and n not in skip])},open(path,"w"))

def load(model,facts,exe,folder):
    s=Led(model,facts); s.model,s.exe,s.q,s.a=model,exe,os.path.join(folder,"one_q.json"),os.path.join(folder,"one_a.json"); p=s.m["past"]
    s.pg={(int(a),int(k)):v for a,k,v in p["group"]}; s.now={1:p["wk"],2:p["mo"],3:season(s.m["seasons"],s.first),4:0}
    s.pc={(w,int(u)):v for w,key in ((1,"week"),(2,"month"),(3,"season"),(4,"once")) for u,v in p[key]}
    s.luck=[luck(U["name"]) for U in s.U]
    s.tpb={u for u,U in enumerate(s.U) if U["name"].startswith("tp tax band ")}
    s.cnt={i:[u for u,U in enumerate(s.U) if [tuple(c) for c in U["cost"]]==[(i,1.0)] and not(U["caps"][0] or U["caps"][1] or U["caps"][2] or U["caps"][4]) and not(U["group"]>=0 and U["gown"])] for i in s.m["counted"]}
    return s


def ran(exe, *args):
    got = subprocess.run([exe, *map(str, args)], capture_output=True, text=True)
    if got.returncode:
        raise RuntimeError(f"year_plan ended with code {got.returncode:#x}: {got.stderr[-2000:]}")
    return got.stderr


def scored(exe, model, plan, folder):
    return float(ran(exe, "play", model, plan, os.path.join(folder, "one_out.json")).split("score ")[1].split(",")[0])


def facts(exe, folder, model, plan):
    """What was really played of `plan`, as a ledger and as a plan of its own."""
    ran(exe, "facts", model, plan, os.path.join(folder, "one_facts.json"))
    s = load(model, os.path.join(folder, "one_facts.json"), exe, folder)
    s.canon = os.path.join(folder, "one_played.json")
    return s


def one_width(exe, folder, model, reach, threads, secs, known):
    """One step from the played plan in `folder`, with pieces moving up to `reach` days, in a folder of its own.
    Returns ([(score, share, file)], what the step promised, the uses it looked at, seconds)."""
    t0, own, got, told = time.time(), os.path.join(folder, f"width_{reach}"), [], []
    os.makedirs(own, exist_ok=True)
    s = facts_of(exe, folder, own, model)
    b = build(s, reach, threads)

    def each(x, _k):
        for share in SHARES:                    # the worths are for one change at a time: all of them at once may be too much
            to = os.path.join(own, f"one_try_{share}.json")
            plan(s, b, x, to, share)
            got.append((scored(exe, model, to, own), share, to))

    known = set(known)
    grow(b, secs=secs, threads=threads, rounds=1, each=each, known=known, tell=told.append)
    return got, told[0].strip() if told else "", known, time.time() - t0


def facts_of(exe, folder, own, model):
    """The ledger already written in `folder`, for a step that works in the folder `own`."""
    s = load(model, os.path.join(folder, "one_facts.json"), exe, own)
    s.canon = os.path.join(folder, "one_played.json")
    return s


def in_parts(exe, folder, model, threads, say=QUIET):
    """A step may gain in one stretch of days and lose more in another. Every stretch of every width's plan is played by itself, and
    from there to the end; those that gain are put together for as long as the whole gets stronger (year_plan.exe `parts`; facts.md
    FG165). Returns (score, file)."""
    t0, keep = time.time(), os.path.join(folder, "one_parts.json")
    told = ran(exe, "parts", model, os.path.join(folder, "one_played.json"), keep, threads, PART,
               *[os.path.join(folder, f"width_{w}", f"one_try_{SHARES[0]}.json") for w in WIDTHS])
    best = float(told.split("score ")[1].split(",")[0])
    say(f"    in parts: {told.splitlines()[0]}; together {best:.4f}, {time.time() - t0:.0f} s in all")
    return best, keep


def improve(exe, folder, model, start, threads=4, seconds=math.inf, say=QUIET, rounds=40, lp_seconds=3000, known=None):
    """The plan in file `start` made better until it no longer gets better (or the time is up). Every step is worked out in several
    widths side by side, each on a core of its own, and the best one is what the next step begins with. `known` {width: uses} is
    kept from step to step. Returns (file of the best plan, score)."""
    known = {} if known is None else known
    t0 = time.time()
    s = facts(exe, folder, model, start)
    as_played(s, s.canon)
    best, kept = s.log.mean(), os.path.join(folder, "one_best.json")
    shutil.copy(start, kept)
    say(f"  one plan: start {best:.4f}")
    each = max(1, threads // len(WIDTHS))
    with ProcessPoolExecutor(min(len(WIDTHS), max(1, threads))) as pool:
        for step in range(rounds):
            if time.time() - t0 > seconds:
                break
            del s                               # the widths read it for themselves, and the memory is needed
            jobs = {w: pool.submit(one_width, exe, folder, model, w, each, lp_seconds, known.get(w, ())) for w in WIDTHS}
            tried = []
            for w, job in jobs.items():
                got, told, known[w], took = job.result()
                tried += got
                say(f"    {w} days: " + ", ".join(f"{x:.4f} at {share}" for x, share, _to in got) + f"; {told}; {took:.0f} s in all")
            before, (top, _share, to) = best, max(tried)
            part, file = in_parts(exe, folder, model, threads, say)
            if part > top:
                top, to = part, file
            if top > best + 1e-5:
                s = facts(exe, folder, model, to)        # what was really played, without what never came true
                as_played(s, s.canon)
                real = scored(exe, model, s.canon, folder)
                best = max(real, top)
                shutil.copy(s.canon if real >= top else to, kept)
            else:
                s = None
            say(f"  one plan, step {step + 1}: {top:.4f}, best {best:.4f}, {time.time() - t0:.0f} s")
            if top - before < SMALL:
                break
    return kept, best
