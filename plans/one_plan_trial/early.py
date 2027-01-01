"""first planned uses not done, day by day: early.py plan facts n"""
import sys,json,numpy as np
from led import Led
s=Led("model_o.json",sys.argv[2]); idx={u["name"]:k for k,u in enumerate(s.U)}; W=np.zeros_like(s.done)
for n,d,k in json.load(open(sys.argv[1]))["uses"]: W[d,idx[n]]+=k
c=0
for d in range(s.nd):
    x=[u for u in np.nonzero(W[d]-s.done[d]>1e-3*np.maximum(1,W[d]))[0] if not s.U[u]["name"].startswith(("count","tp tax","standard pr","covenite"))]
    if x:
        print(d+s.first,[(s.U[u]["name"],round(float(W[d,u]),2),round(float(s.done[d,u]),2),[(str(s.I[i]),round(float(s.have[d+1,i]),2),round(v,3)) for i,v in s.U[u]["cost"]]) for u in x[:6]]); c+=1
        if c>=int(sys.argv[3]): break
