"""Solver claims on single stretches: what is dropped, and how good answers get with and without dishes, in one go or in rounds."""
import sys,time; sys.path.insert(0,"C:/Github/SXS/scripts"); sys.path.insert(0,".")
import op2 as O,re; from whole import *
m="m113.json"; EX="C:/Users/Thomas/AppData/Local/Temp/claude/s/503596315193/scratchpad/petfix/fast/release/year_plan.exe"; t0=time.time()
s=O.facts(EX,"chk",m,"one_best.json"); O.as_played(s,s.canon); s=O.facts(EX,"chk",m,s.canon); b=O.build(s,3,1); xl,y=O.grow(b,secs=300,threads=1,rounds=1); W=Whole(s,b,y); print("prices %.0fs"%(time.time()-t0),flush=True)
np.savez("chk/y.npz",y=y)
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
def run(tag,a,z,secs,nodish,once):
    lo,hi=W.lo.copy(),W.hi.copy(); A0=None
    if nodish: W.hi[isd]=0; W.lo[isd]=0; kind=W.kind.copy(); W.kind[isd]=9      # 9: not picked at all
    src=None
    if once:                            # all the time in one call
        import inspect,whole; src=inspect.getsource(whole.Whole.solve); q=src.replace("left=min(max(1.0,secs-(time.time()-t0)),secs/(2 if x is None else 5)); k_+=1;","left=max(1.0,secs-(time.time()-t0)); k_+=1;").replace("if x is not None:\n                if k_%3==1","if False:\n                if k_%3==1").replace("mip_heuristic_effort=.5,mip_allow_restart=False","mip_heuristic_effort=.15"); assert q!=src and "if False:" in q and "effort=.15" in q
        ns=dict(vars(whole)); import textwrap; exec(textwrap.dedent(q),ns); f=ns["solve"]
    else: f=Whole.solve
    t=time.time(); full,i=f(W,a,z,7,None,secs); W.lo,W.hi=lo,hi
    if nodish: W.kind=kind
    print("%-34s days %d-%d: value %.5f of bound %.5f (%.0f%%), Power %+.5f, %d whole, %.0fs | %s"%(tag,a+1,z,i["value"],i["bound"],100*i["value"]/max(i["bound"],1e-12),i["power"],i["whole"],time.time()-t,i["status"][:60]),flush=True)
for a in (int(x) for x in sys.argv[2].split(",")):
    for tag,nd_,once,secs in (("now, 20 s",0,0,20),("no dishes, 20 s",1,0,20),("no dishes, one call, 20 s",1,1,20),("no dishes, one call, 5 s",1,1,5)): run(tag,a,a+7,secs,nd_,once)
