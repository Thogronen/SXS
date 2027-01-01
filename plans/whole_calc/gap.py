"""Where a step's promise goes: from the calculation's gain to the played gain, one cause at a time."""
import sys,os,json,subprocess,numpy as np,collections; sys.path.insert(0,"C:/Github/SXS/scripts"); sys.path.insert(0,".")
import op2 as O
from year_calc import search
N,start,reach=sys.argv[1],sys.argv[2],int(sys.argv[3]); m=f"m{N}.json"; w="w_gap%s_%d"%(sys.argv[4],reach); os.makedirs(w,exist_ok=True)
s=O.facts(search.EXE,w,m,start); O.as_played(s,s.canon); b=O.build(s,reach,1); x,y=O.grow(b,secs=300,threads=1,rounds=1); nd=s.nd
pr=np.zeros(nd); obj=b["obj"]
print("promise %.4f"%(sum(o*v for o,v in zip(obj,x))/nd))
# levels the calculation wants each evening, in parts
W=s.lv[1:].astype(float).copy()
for n,c in b["ch"].items():
    for k,(a0,b0,t) in enumerate(c):
        for j,tt,bb in b["by"].get((n,k),[]):
            if bb<tt: W[bb:tt,n]+=x[j]*(b0-a0)
            else: W[tt:bb,n]-=x[j]*(b0-a0)
O.plan(s,b,x,w+"/p.json",1.0); real=O.facts(search.EXE,w,m,w+"/p.json") if False else None
O.ran(search.EXE,"facts",m,w+"/p.json",w+"/f.json"); f=json.load(open(w+"/f.json")); R=np.array(f["lv"])[1:]; rl=np.array(f["log"])
P=json.load(open(w+"/p.json")); PL=np.array(P["levels"]).T
def ask(sets):
    q=[[d,[[int(n),int(v)] for n,v in enumerate(L[d]) if v!=s.lv[d+1][n]]] for L in sets for d in range(nd)]
    json.dump(q,open(w+"/q.json","w")); subprocess.run([search.EXE,"ask",m,s.canon,w+"/a.json",w+"/q.json","2"],check=True); return np.array(json.load(open(w+"/a.json"))).reshape(len(sets),nd)
free=[n for n,l in enumerate(s.L) if l["free"] or n in(s.K,s.R)]
Wf=np.floor(W+1e-6).astype(int); Wn=np.floor(W+.5).astype(int); PLn=np.floor(PL+1e-3).astype(int)
for n in free: PLn[:,n]=Wn[:,n]
base=s.log; A=ask([s.lv[1:],Wn,PLn,R])
print("start %.4f; ask of start %.4f"%(base.mean(),A[0].mean()))
print("levels as calculated (nearest whole)   %+.4f"%(A[1]-A[0]).mean())
print("levels as written in the plan          %+.4f"%(A[2]-A[0]).mean())
print("levels really reached                  %+.4f"%(A[3]-A[0]).mean())
print("played (relics and all)                %+.4f"%(rl-base).mean())
np.savez(w+"/z.npz",W=W,R=R,PL=PLn,x=x,A=A,rl=rl)
# which ladders fall short, valued by the calculation's own worth
d_=collections.Counter()
for n in range(len(s.L)):
    g=(Wn[:,n]-R[:,n]); 
    if g.any(): d_[s.names[n]]=(int(g[g>0].sum()),int(-g[g<0].sum()))
fam=collections.defaultdict(lambda:[0,0,0])
import re
for n,(a,c) in d_.items(): q=fam[re.sub(r"[\d.]+","#",n)]; q[0]+=a;q[1]+=c;q[2]+=1
print("level-evenings short / ahead, by kind"); 
for k,v in sorted(fam.items(),key=lambda e:-e[1][0])[:18]: print("  ",k,v)
