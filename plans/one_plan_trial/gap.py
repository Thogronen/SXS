"""Where the played plan falls behind what was solved, and for what: gap.py plan facts [canon facts]"""
import sys,json,numpy as np
from led import Led
from collections import defaultdict
s=Led("model_z.json",sys.argv[2]); b=Led("model.json",sys.argv[3]); L=np.array(json.load(open(sys.argv[1]))["levels"]).T
print("score %.4f from %.4f"%(s.log.mean(),b.log.mean())); 
for a in range(0,s.nd,30): print(a+s.first,"%+.3f"%(s.log[a:a+30]-b.log[a:a+30]).mean(),end="  ")
print()
lag=[];why=defaultdict(float)
for n,l in enumerate(s.L):
    if l["free"] or n==s.K: continue
    g=L[:,n]-s.lv[1:,n]; g=np.maximum(g,0); k=(g>=1).sum()
    if k:
        d0=int(np.argmax(g>=1)); lag.append((int(k),s.names[n],d0+s.first,int(g.max())))
        for d in np.nonzero(g>=1)[0]:
            lv=s.lv[d+1][n]
            if lv<len(l["steps"]):
                st=l["steps"][lv]; sh=[s.I[i] for i,v in st[0] if s.have[d+1,i]<v-1e-9]
                nd=[s.names[m] for m,v in st[3] if s.lv[d+1][m]<v]; w="needs "+",".join(nd) if nd else ("Power" if st[5]>np.exp(s.log[d]) else ("day" if st[4]>d+s.first else "short of "+",".join(map(str,sh))))
                why[s.names[n].split("_")[0],w]+=1
for x in sorted(lag,reverse=True)[:14]: print(x)
print(sorted(((int(v),k) for k,v in why.items()),reverse=True)[:22])
