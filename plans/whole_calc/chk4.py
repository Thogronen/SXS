"""Solver claims on single stretches: what is dropped, and how good answers get with and without dishes, in one go or in rounds."""
import sys,time; sys.path.insert(0,"C:/Github/SXS/scripts"); sys.path.insert(0,".")
import op2g as O,re,sys as _s; _s.modules['op2']=O; from whole import *
m="m113.json"; EX="C:/Users/Thomas/AppData/Local/Temp/claude/s/503596315193/scratchpad/petfix/fast/release/year_plan.exe"; t0=time.time()
s=O.facts(EX,"chkg",m,"one_best.json"); O.as_played(s,s.canon); s=O.facts(EX,"chkg",m,s.canon); b=O.build(s,3,1); xl,y=O.grow(b,secs=300,threads=1,rounds=1); W=Whole(s,b,y); print("prices %.0fs"%(time.time()-t0),flush=True)
np.savez("chkg/y.npz",y=y)
# entries thrown away by the 1e-7 cut
S=W.A.tocsr()[:W.nr]; big=np.maximum(np.abs(S).max(axis=1).toarray().ravel(),1e-9); pr=W.price[W.rd,W.ri]*1e3; r=np.maximum(pr,1e-3/big); R=(sp.diags(r)@S).tocsc(); k=W.kind[np.repeat(np.arange(R.shape[1]),np.diff(R.indptr))]; cut=(np.abs(R.data)<1e-7)&((k==1)|(k==2)); print("entries of whole things:",int(((k==1)|(k==2)).sum()),"cut:",int(cut.sum()))
rows=R.indices[cut]; val=np.abs(W.A[:W.nr].tocsc().data[:len(cut)][cut]) if False else np.abs(R.data[cut])/r[rows]; mn={}
for q,v in zip(rows,val): i=s.I[W.ri[q]]; a=mn.setdefault(i,[0,0]); a[0]+=1; a[1]=max(a[1],v)
print("  cut by item (count, largest amount):",sorted(((i,n,round(float(v),5)) for i,(n,v) in mn.items()),key=lambda x:-x[1])[:10],flush=True)
fl=(pr<1e-3/big); print("stock rows with next to no price: %.0f%%"%(100*fl.mean()))
dish=re.compile(r"ing |dish|cook|unlock rec|myst rec|meat|food"); isd=np.zeros(len(W.lo),bool)
for c,d,u in b["cols_u"]: isd[c]=bool(dish.search(s.U[u]["name"]))
print("dish and ingredient columns %d of %d uses"%(isd.sum(),len(b["cols_u"])),flush=True)
import highspy
def one(a,z,ahead,secs,nodish,heur=.15):
    """the same problem as Whole.solve, given to HiGHS once"""
    keep=(W.lo.copy(),W.hi.copy())
    if nodish: W.hi[isd]=0; W.lo[isd]=0
    return keep
import types
def run(tag,a,z,secs,nodish,once,big=0):
    lo,hi=W.lo.copy(),W.hi.copy(); A0=None
    if nodish: W.hi[isd]=0; W.lo[isd]=0; kind=W.kind.copy(); W.kind[isd]=9      # 9: not picked at all
    src=None
    if once:                            # all the time in one call
        import inspect,whole; src=inspect.getsource(whole.Whole.solve); q=src.replace("left=min(max(1.0,secs-(time.time()-t0)),secs/(2 if x is None else 5)); k_+=1;","left=max(1.0,secs-(time.time()-t0)); k_+=1;").replace("if x is not None:\n                if k_%3==1","if False:\n                if k_%3==1").replace("mip_heuristic_effort=.5,mip_allow_restart=False","mip_heuristic_effort=.15"); assert q!=src and "if False:" in q and "effort=.15" in q
        ns=dict(vars(whole)); import textwrap; exec(textwrap.dedent(q),ns); f=ns["solve"]
    else: f=Whole.solve
    if big:
        import inspect,whole,textwrap; q=(src and q) or inspect.getsource(whole.Whole.solve); q2=q.replace('r_[sr]=np.maximum(pr,1e-3/big[sr]); ','').replace('S.data[np.abs(S.data)<1e-7]=0; ',''); assert q2!=q; ns=dict(vars(whole)); exec('if 1:\n'+q2 if q2.startswith(' ') else q2,ns); f=ns['solve']
    t=time.time(); full,i=f(W,a,z,7,None,secs); W.lo,W.hi=lo,hi
    if nodish: W.kind=kind
    print("%-34s days %d-%d: value %.5f of bound %.5f (%.0f%%), Power %+.5f, %d whole, %.0fs | %s"%(tag,a+1,z,i["value"],i["bound"],100*i["value"]/max(i["bound"],1e-12),i["power"],i["whole"],time.time()-t,i["status"][:60]),flush=True)

print("worth of pieces never bought before, in the calculation with parts: %.5f of %.5f"%(sum(b["obj"][b["z0"]+z]*xl[b["z0"]+z] for z,(n,k,t_,x) in enumerate(b["moves"]) if t_==s.nd)/s.nd,sum(b["obj"][b["z0"]+z]*xl[b["z0"]+z] for z in range(len(b["moves"])))/s.nd))
for tag,nd_,once,secs,bg in (("Gemini: all changes, one call, 4 s",1,1,4,1),("Gemini: all changes, one call, 20 s",1,1,20,1),("small pieces, our loop, its scaling",1,0,20,1)): run(tag,56,63,secs,nd_,once,bg)
