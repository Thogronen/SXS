"""split.py plan basefacts basecanon : promised by levels alone against played"""
import sys,json,subprocess,numpy as np
from led import Led
P,bf,bc=sys.argv[1:4]; M="model_o.json"; subprocess.run(["./op4.exe","facts",M,P,"sp_f.json"],check=True)
s=Led(M,"sp_f.json"); b=Led(M,bf); L=np.array(json.load(open(P))["levels"]); nd=s.nd; fr=[l["free"] for l in s.L]
D=list(range(5,nd,10)); q=[]
grp=lambda n:s.names[n].split("_")[0] if not s.names[n].startswith("season") else s.names[n].split(" ",2)[2]
G=sorted({grp(n) for n in range(len(s.L)) if not fr[n] and n!=s.K})
for d in D:
    q.append([d,[]]); al=[[n,int(L[n,d]+1e-3)] for n in range(len(s.L)) if not fr[n] and n!=s.K and int(L[n,d]+1e-3)!=b.lv[d+1][n]]; q.append([d,al])
    for g in G: q.append([d,[x for x in al if grp(x[0])==g]]); q.append([d,[[n,int(s.lv[d+1][n])] for n,_ in al if grp(n)==g]])
json.dump(q,open("sp_q.json","w")); subprocess.run(["./op4.exe","ask",M,bc,"sp_a.json","sp_q.json","4"],check=True,capture_output=True)
A=np.array(json.load(open("sp_a.json"))).reshape(len(D),-1); print("if every level were reached %+.4f, played %+.4f"%((A[:,1]-A[:,0]).mean(),s.log.mean()-b.log.mean()))
r=[((A[:,2+2*i]-A[:,0]).mean(),(A[:,3+2*i]-A[:,0]).mean(),g) for i,g in enumerate(G)]
for x in sorted(r,key=lambda x:-abs(x[0]-x[1]))[:14]: print("%-14s planned %+.4f reached %+.4f"%(x[2],x[0],x[1]))
print("sum planned %.4f reached %.4f"%(sum(x[0] for x in r),sum(x[1] for x in r)))
