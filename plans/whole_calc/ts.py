import sys; from whole import *; from year_calc import search; search.EXE='../petfix/fast/release/year_plan.exe'
def chain(N,start,tag,reach,size,ahead,secs,off=0,wholes=10**9,stop=999,say=print):
    m=f"m{N}.json"; w="w_ch"+tag; os.makedirs(w,exist_ok=True); t0=time.time(); say=lambda x,p=print:p(tag,x,flush=True)
    s=O.facts(search.EXE,w,m,start); O.as_played(s,s.canon); s=O.facts(search.EXE,w,m,s.canon); O.as_played(s,s.canon); b=O.build(s,reach,1); xl,y=O.grow(b,secs=300,threads=1,rounds=1); base=s.log.mean(); nd=s.nd
    same=O.scored(search.EXE,m,s.canon,w); say("start %.4f played again %+.5f; promise in parts %+.4f %.0fs"%(base,same-base,sum(o*v for o,v in zip(b["obj"],xl))/nd,time.time()-t0))
    W=Whole(s,b,y); done=np.zeros(len(b["lo"])); prom=0
    for a in [0]*(off>0)+list(range(off,nd,size)):
        if a>=stop: break
        z=min(a+size if a or not off else off,nd); t=time.time(); done,i=W.solve(a,z,ahead,done,secs,wholes=wholes); prom+=i["power"]; say("days %3d-%3d Power %+.5f | %s, %d whole, %d moves, %.0fs"%(a+1,z,i["power"],i["status"],i["whole"],i["moved"],time.time()-t))
    np.savez(w+"/x.npz",x=done,stk=np.array([(d,i,j) for (d,i),j in b["stk"].items()]),price=W.price); O.plan(s,b,done,w+"/p.json",1.0); r=O.scored(search.EXE,m,w+"/p.json",w); say("PROMISE %+.4f PLAYED %+.4f, %.0fs"%(prom,r-base,time.time()-t0)); return r
if __name__=="__main__": a=sys.argv; chain(a[1],a[2],a[3],int(a[4]),int(a[5]),int(a[6]),float(a[7]),int(a[8]),int(float(a[9])),int(a[10]) if len(a)>10 else 999)
