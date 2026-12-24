import pickle,itertools,numpy as np,random
d=pickle.load(open("results/fast_full_3.pkl","rb"))
for lab in ("PACKS","BOSSES"):
    T=d[lab]; sets=list(T); y=np.log(np.array([T[s][0] for s in sets]))
    ids=sorted({i for s in sets for i in s}); ix={i:k for k,i in enumerate(ids)}; n=len(ids)
    pairs=list(itertools.combinations(range(n),2)); pix={p:k for k,p in enumerate(pairs)}
    def feat(s,pair):
        v=np.zeros(1+n+(len(pairs) if pair else 0)); v[0]=1
        for i in s: v[1+ix[i]]=1
        if pair:
            for a,b in itertools.combinations(sorted(ix[i] for i in s),2): v[1+n+pix[(a,b)]]=1
        return v
    best=max(sets,key=lambda s:T[s][0]); order=sorted(sets,key=lambda s:-T[s][0]); rank={s:i for i,s in enumerate(order)}
    print(lab,"best %.0f, top5 scores"%T[best][0],[round(T[s][0]/T[best][0],3) for s in order[:5]])
    for pair in (False,True):
        X=np.array([feat(s,pair) for s in sets])
        for m in (60,120,240,400):
            res=[]
            for rep in range(5):
                rng=random.Random(rep); idx=rng.sample(range(len(sets)),m)
                w=np.linalg.lstsq(X[idx],y[idx],rcond=None)[0] if not pair else np.linalg.solve(X[idx].T@X[idx]+1e-2*np.eye(X.shape[1]),X[idx].T@y[idx])
                p=X@w; top=np.argsort(-p)[:20]
                res.append((min(rank[sets[i]] for i in top), max(T[sets[i]][0] for i in top)/T[best][0]))
            print("  pair" if pair else "  additive","train",m,"best-in-top20 rank",[r[0] for r in res],"value ratio",[round(r[1],3) for r in res])
