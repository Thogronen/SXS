import sys,json,subprocess,numpy as np,collections,re; sys.path.insert(0,"C:/Github/SXS/scripts"); sys.path.insert(0,".")
import op2 as O
from year_calc import search
w,m=sys.argv[1],"m113.json"; fam=lambda n:re.sub(r"[\d.]+","#",n)
s=O.load(m,w+"/one_facts.json",search.EXE,w); s.canon=w+"/one_played.json"; q=O.load(m,w+"/f.json",search.EXE,w); nd=s.nd
P=json.load(open(w+"/p.json")); PL=np.floor(np.array(P["levels"]).T+1e-3).astype(int); R=q.lv[1:]; S0=s.lv[1:]
fr=[n for n,l in enumerate(s.L) if l["free"] or n in(s.K,s.R)]; PL[:,fr]=R[:,fr]
def ask(sets):
    json.dump([[d,[[n,int(v)] for n,v in enumerate(L[d]) if v!=S0[d][n]]] for L in sets for d in range(nd)],open(w+"/q.json","w")); subprocess.run([search.EXE,"ask",m,s.canon,w+"/a.json",w+"/q.json","2"],check=True); return np.array(json.load(open(w+"/a.json"))).reshape(len(sets),nd)
F0=PL.copy(); F0[:,fr]=S0[:,fr]; only=S0.copy(); only[:,fr]=R[:,fr]
A=ask([S0,PL,R,F0,only]); print("bought levels as planned, free ones as played %+.4f | all as played %+.4f | planned, free ones as at start %+.4f | only the free ones as played %+.4f | really played %+.4f"%(*[(A[k]-A[0]).mean() for k in(1,2,3,4)],(q.log-s.log).mean()))
c=collections.Counter(); f=collections.Counter()
for d in range(nd):
    for n in range(len(s.L)):
        if n in fr:
            if R[d,n]!=S0[d,n]: f[fam(s.names[n])]+=int(R[d,n]-S0[d,n])
        elif PL[d,n]>R[d,n]:
            l=s.L[n]; st=l["steps"][R[d,n]]; r=next(("item "+s.I[i] for i,v in st[0] if q.have[d+1][i]<v),None) or next(("needs "+fam(s.names[a]) for a,b in st[3] if R[d,a]<b),None) or ("within" if l["within"]>=0 and R[d,n]>=R[d,l["within"]] else "other"); c[fam(s.names[n]),r]+=1
print("short:",c.most_common(16)); print("free ladders, level-evenings against start:",f.most_common(20))
g=collections.defaultdict(list)
for n in range(len(s.L)):
    if n not in fr and (PL[:,n]!=R[:,n]).any(): g[fam(s.names[n])].append(n)
sets=[R]; ks=list(g)
for k in ks: L=R.copy(); L[:,g[k]]=PL[:,g[k]]; sets.append(L)
B=ask(sets); v=sorted(((B[i+1]-B[0]).mean(),k) for i,k in enumerate(ks))[::-1]; print("Power lost by what was not reached:",[(k,round(float(x),4)) for x,k in v[:14]])
bd=collections.Counter()
for n in g.get("badge_#",[]):
    for d in range(nd):
        if PL[d,n]>R[d,n]:
            st=s.L[n]["steps"][R[d,n]]; bd[s.names[n],"open day" if st[4]>d+s.first else "Power" if st[5]>np.exp(q.log[d]) else "short" if any(q.have[d+1][i]<c_ for i,c_ in st[0]) else "need" if any(R[d,a]<b_ for a,b_ in st[3]) else "affordable in the evening"]+=1
print(bd.most_common(12))
