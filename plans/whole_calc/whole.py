"""Whole upgrades and purchases, a stretch of days at a time, at the prices of the whole plan."""
import sys,os,json,time,numpy as np,scipy.sparse as sp,highspy; sys.path.insert(0,"C:/Github/SXS/scripts"); sys.path.insert(0,".")
import op2 as O
MIP=dict(mip_heuristic_effort=.05)
class Whole:
    def __init__(w,s,b,y):
        w.s,w.b,w.y=s,b,y; n,r=len(b["lo"]),len(b["rl"]); w.A=sp.csc_matrix((b["V"],(b["R"],b["C"])),shape=(r,n)); w.A.sum_duplicates()
        w.lo,w.hi,w.obj,w.rl,w.ru=(np.array(b[k],float) for k in("lo","hi","obj","rl","ru")); w.nr=b["nstock"]; w.rc=w.obj-w.A.T@y
        w.rd=np.zeros(w.nr,int);w.ri=np.zeros(w.nr,int)
        for (d,i),k in b["rows"].items(): w.rd[k]=d;w.ri[k]=i
        w.kind=np.zeros(n,int); w.day=np.zeros(n,int); w.end=np.zeros(n,int); own=set(b["own"]); w.item=np.full(n,-1)      # 1 use, 2 move, 3 stock, 0 what happens by itself
        for c,d,u in b["cols_u"]: w.day[c]=w.end[c]=d; w.kind[c]=1 if not(u in s.tpb) else 0
        for z,(m,k,t,bb) in enumerate(b["moves"]): c=b["z0"]+z; w.kind[c]=2; w.day[c]=min(t,bb); w.end[c]=max(t,bb)
        for (d,i),c in b["stk"].items(): w.kind[c]=3; w.day[c]=w.end[c]=d; w.item[c]=i
        self=np.nonzero(w.kind==0)[0]; indptr,ind=w.A.indptr,w.A.indices
        for c in self:
            if w.day[c]==0: q=ind[indptr[c]:indptr[c+1]]; q=q[q<w.nr]; w.day[c]=w.end[c]=w.rd[q].max() if len(q) else 0
        # least that is in stock from a day on
        H=np.maximum(s.have[1:],0); w.floor=np.minimum.accumulate(s.low[::-1],axis=0)[::-1]; w.H=H
        w.price=np.zeros((s.nd+1,s.nI)); 
        for (d,i),k in b["rows"].items(): w.price[d,i]=max(0,-y[k])
        # what one of a purchase, sale or run turns over, at the prices of its day
        w.unit=np.zeros(n); P=np.zeros(r); P[:w.nr]=np.maximum(0,-y[:w.nr]); w.unit=np.asarray(abs(w.A).T@P).ravel()/2
    def solve(w,a,z,ahead,done=None,secs=40,most=4000,gap=5e-3,wholes=10**9,worst=-.05):
        s=w.s; T=min(z+ahead,s.nd); k=w.kind
        use=(k==1)&(w.day>=a)&(w.day<z); 
        if use.sum()>most: th=np.sort(w.rc[use])[-most]; use&=(w.rc>=th)|(w.lo<-1e-9)
        pick=use|((k==2)&(w.rc>worst)&(w.day>=a)&(w.day<z)&(w.end<T))|((k==3)&(w.day>=a)&(w.day<T))|((k==0)&(w.day>=a)&(w.day<T))
        ci=np.nonzero(pick)[0]; S=w.A[:,ci].tocsr(); got=np.diff(S.indptr)>0; got[:w.nr]&=(w.rd<T); ri=np.nonzero(got)[0]; S=S[ri].tocsc()
        lo,hi,obj=w.lo[ci].copy(),w.hi[ci].copy(),w.obj[ci].copy()
        if T<s.nd:
            last=(w.kind[ci]==3)&(w.day[ci]==T-1); it=w.item[ci[last]]; lo[last]=-np.minimum(-lo[last],w.floor[T,it]); obj[last]=w.price[T,it]
        rl,ru=w.rl[ri].copy(),w.ru[ri].copy()
        if done is not None:            # what the stretches before this one have settled
            past=w.A@np.where((k==1)|(k==2)|(w.day<a),done,0.0); rl-=past[ri]; ru-=past[ri]
        big=np.maximum(np.abs(S).max(axis=1).toarray().ravel(),1e-9); r_=1/big; sr=ri<w.nr; pr=w.price[w.rd[ri[sr]],w.ri[ri[sr]]]*1e3; r_[sr]=np.maximum(pr,1e-3/big[sr]); S=(sp.diags(r_)@S).tocsc()
        # stock and what happens by itself in a size of their own; whole things stay as they are
        q=np.ones(len(ci)); c=(k[ci]==3)|(k[ci]==0); mx=np.maximum(np.abs(S).max(axis=0).toarray().ravel(),1e-12); q[c]=1/mx[c]; S=(S@sp.diags(q)).tocsc()
        S.data[np.abs(S.data)<1e-7]=0; S.eliminate_zeros(); t0=time.time(); un=np.where(k[ci]==1,w.unit[ci],-1); it=((un>=0)&(un>=(np.sort(un)[-wholes] if len(un)>wholes else 0)))|(k[ci]==2); lo,hi,obj=lo/q,hi/q,obj*q*1e3; rl,ru=rl*r_,ru*r_; told=[]
        def go(lo,hi,whole,secs,**o):
            h=highspy.Highs()
            for kk,v in {**dict(output_flag=False,time_limit=float(max(secs,1)),threads=1),**o}.items(): h.setOptionValue(kk,v)
            lp=highspy.HighsLp(); lp.num_col_=len(ci);lp.num_row_=len(ri);lp.sense_=highspy.ObjSense.kMaximize; lp.col_cost_=obj;lp.col_lower_=lo;lp.col_upper_=hi;lp.row_lower_=rl;lp.row_upper_=ru
            lp.a_matrix_.format_=highspy.MatrixFormat.kColwise;lp.a_matrix_.start_=S.indptr;lp.a_matrix_.index_=S.indices;lp.a_matrix_.value_=S.data
            if whole: lp.integrality_=[highspy.HighsVarType.kInteger if g else highspy.HighsVarType.kContinuous for g in it]
            h.passModel(lp)
            return h
        def out(h): h.run(); return h.modelStatusToString(h.getModelStatus()),h.getInfo().objective_function_value,np.array(h.getSolution().col_value),h.getInfo()
        ii=np.nonzero(it)[0]; i32=ii.astype(np.int32); score=lambda v:v if v is not None else -1e99
        def whole_(l,u,start,sec,rel=gap):
            h=go(l,u,True,sec,mip_rel_gap=rel,mip_heuristic_effort=.5,mip_allow_restart=False)
            if start is not None: h.setSolution(len(i32),i32,start[ii])
            st,v,xx,inf=out(h); return (v,xx,st) if inf.primal_solution_status==2 else (None,None,st)
        st,bound,xr,_=out(go(lo,hi,False,secs)); zero=np.zeros(len(ci)); l2,u2=lo.copy(),hi.copy(); l2[ii]=u2[ii]=0.0
        st0,best,x,inf0=out(go(l2,u2,False,secs)); has=st0=="Optimal"
        if not has: best,x=-1e99,None
        rnd=np.random.default_rng(a); k_=won=0; share=.5; days=w.day[ci]
        while time.time()-t0<secs and (bound-best>gap*abs(bound)):
            left=min(max(1.0,secs-(time.time()-t0)),secs/(2 if x is None else 5)); k_+=1; l2,u2=lo.copy(),hi.copy()
            if x is not None:
                if k_%3==1: keep=np.abs(xr[ii]-x[ii])<1e-6                                  # what both agree on stays
                elif k_%3==2: d0=rnd.integers(a,z); keep=np.abs(days[ii]-d0)>max(1,(z-a)*share/2)  # some days open
                else: keep=rnd.random(len(ii))>share
                f=ii[keep]; l2[f]=u2[f]=np.round(x[f])
            v,xx,s_=whole_(l2,u2,x,left)
            if v is not None and v>best+1e-6: best,x=v,xx; won+=1
            elif k_>3: share=min(.9,share*1.1)
        ok=x is not None; told.append("best %.5f, %d of %d tries better, %.0fs"%(best/bound if bound>0 else 1,won,k_,time.time()-t0))
        if not ok: x=zero.copy()
        x=x*q
        full=np.zeros(len(w.lo)) if done is None else done.copy();
        if not ok: told.append("NO ANSWER"); best=0.0; x[:]=0
        full[ci]=np.where(it,np.round(x),x) if ok else 0.0; u=it; mv=k[ci]==2
        return full,dict(status="; ".join(told),value=best/s.nd/1e3,bound=bound/s.nd/1e3,power=(w.obj[ci[mv]]*x[mv]).sum()/s.nd,cols=len(ci),whole=int(it.sum()),rows=len(ri),moved=int(mv.sum() and (np.round(x[mv])>0).sum()))
