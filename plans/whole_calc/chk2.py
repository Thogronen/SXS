"""Gemini's claims about Power: one slot at a time, sums of worths, dishes, holding badges for a new pool."""
import sys,time,json,os,subprocess; sys.path.insert(0,"C:/Github/SXS/scripts"); sys.path.insert(0,".")
import op2 as O,numpy as np
EX="C:/Users/Thomas/AppData/Local/Temp/claude/s/503596315193/scratchpad/petfix/fast/release/year_plan.exe"; m,p,w,what=sys.argv[1:5]; os.makedirs(w,exist_ok=True); t0=time.time()
s=O.facts(EX,w,m,p); O.as_played(s,s.canon); s=O.facts(EX,w,m,s.canon); nd=s.nd; base=s.log.mean(); print("played %.5f, %d days, %.0fs"%(base,nd,time.time()-t0),flush=True)
def ask(q):
    json.dump(q,open(w+"/q.json","w")); subprocess.run([EX,"ask",m,s.canon,w+"/a.json",w+"/q.json","2"],check=True,capture_output=True); return np.array(json.load(open(w+"/a.json")))
N={n:i for i,n in enumerate(s.names)}
if "slots" in what:
    J=[]; 
    for n,l in enumerate(s.L):
        nm=l["name"]; sl=5 if nm.endswith("gear") else 8 if nm.endswith("skill") else 20 if nm.endswith("relic") else 0
        if not sl: continue
        for d in range(nd):
            day=s.first+d; a=int(s.lv[d+1][n])
            if a>=len(l["steps"]) or (l["s0"] and day<l["s0"]) or (l["s1"] and day>l["s1"]): continue
            st=l["steps"][a]
            if not st[0] or any(s.lv[d+1][x]<v for x,v in st[3]) or (l["within"]>=0 and s.lv[d+1][l["within"]]<a+1): continue
            e=next((x for x in range(d+1,nd) if s.lv[x+1][n]>a),nd)      # when it is bought whole
            hold=[min(min(s.low[x,i] for x in range(d+1,e)) if e>d+1 else 1e99,s.have[d+1,i]) for i,c in st[0]]
            k=min(int(h/(c/sl)+1e-9) for h,(i,c) in zip(hold,st[0]) if c>0); k=min(k,sl-1)
            if k>0: J.append((n,d,a,k,sl,sum(1 for _ in [0])))
    samp=J[::max(1,len(J)//(1500 if nd<200 else 700))]; A=ask([[d,[[n,a+1]]] for n,d,a,k,sl,_ in samp]); f=len(J)/max(len(samp),1)
    tot={}
    for (n,d,a,k,sl,_),x in zip(samp,A): key=s.names[n].split()[-1] if "season" not in s.names[n] else "season "+s.names[n].split()[-1]; tot[key]=tot.get(key,0)+(x-s.log[d])*k/sl*f/nd
    print("one slot at a time, only from stock nothing else touches until the level is bought:",{k:round(v,5) for k,v in tot.items()},"sum %.5f"%sum(tot.values()),"evenings with a slot payable",len(J),"%.0fs"%(time.time()-t0),flush=True)
if "sum" in what:
    gs=[n for n in ("gear","skill","relic","pet","affinity","prayer","badge_302","badge_303") if n in N]; lp=rp=al=0; c=0
    for d in range(20,nd,max(1,nd//12)):
        up=[(N[n],int(min(len(s.L[N[n]]["steps"]),s.lv[d+1][N[n]]+max(1,round(s.lv[d+1][N[n]]*.06))))) for n in gs]
        x=ask([[d,[list(u)]] for u in up]+[[d,[list(u) for u in up]]]); r=np.exp(x-s.log[d])-1; l=x-s.log[d]; c+=1
        print("day",d+1,"alone",[round(float(v),4) for v in l[:-1]],"| together %.4f, sum of logs %.4f, log(1+sum of raw) %.4f"%(l[-1],l[:-1].sum(),np.log1p(r[:-1].sum())),flush=True)
if "dish" in what:
    d_=[n for n in N if "dish" in n.lower()]; print("dish ladders",d_); ds=list(range(5,nd,max(1,nd//15)))
    for n in d_: x=ask([[d,[[N[n],0]]] for d in ds]); print(n,"worth of having all dishes so far:",[(d+1,round(float(s.log[d]-v),4)) for d,v in zip(ds,x)],flush=True)
if "badge" in what:
    M=json.load(open(m)); opens=sorted({x[2] for x in M["late_pools"]}|{x[1] for x in M["seasons"]}); opens=[o for o in opens if s.first+10<o<s.first+nd]; print("new pools on days",opens)
    B=[N[n] for n in N if n in("badge_301","badge_302","badge_303","badge_304","badge_311")]
    for b in B: M["ladders"][b]["alone"]=False
    mm=w+"/hold.json"; json.dump(M,open(mm,"w")); P0=json.load(open(s.canon)); print("same plan, badges may wait %+.5f"%(O.scored(EX,mm,s.canon,w)-base),flush=True)
    for k in ((3,7,14,30) if nd<200 else (3,10)):
        P=json.loads(json.dumps(P0))
        for b in B:
            L=P["levels"][b] if isinstance(P["levels"],list) else P["levels"][s.names[b]]
            for o in opens:
                i=o-s.first
                if i-k-1<0: continue
                for x in range(i-k,i): L[x]=min(L[x],L[i-k-1])
        json.dump(P,open(w+"/h.json","w")); print("held %d days before each new pool: %+.5f"%(k,O.scored(EX,mm,w+"/h.json",w)-base),"%.0fs"%(time.time()-t0),flush=True)
