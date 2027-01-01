"""Planned uses that were not done (or done late), and what stood in the way: lost.py plan facts"""
import sys,json,numpy as np
from led import Led
from collections import defaultdict
s=Led("model_o.json",sys.argv[2]); idx={u["name"]:k for k,u in enumerate(s.U)}; W=np.zeros_like(s.done)
for n,d,k in json.load(open(sys.argv[1]))["uses"]: W[d,idx[n]]+=k
late=np.maximum(np.cumsum(W,0)-np.cumsum(s.done,0),0); why=defaultdict(lambda:[0,0.0]); first={}
tot=0
for d in range(s.nd):
    new=np.nonzero((W[d]-s.done[d]>0.01*np.maximum(W[d],1e-9))&(W[d]>1e-3))[0]; lv=s.lv[d+1]
    for u in new:
        U=s.U[u]; tot+=1
        r=[]
        if U["ur"] and lv[s.R]>=U["ur"]: r.append("region passed")
        if U["uk"] and lv[s.K]>=U["uk"]: r.append("rank passed")
        r+=["needs "+s.names[a] for a,b in U["needs"] if lv[a]<b]
        if U["power"]>np.exp(s.log[d]) and not(U["outrank"] and lv[s.K]>=U["outrank"]): r.append("Power")
        sh=["short "+str(s.I[i]) for i,c in U["cost"] if s.have[d+1,i]<c*(W[d,u]-s.done[d,u])*0.99]
        if s.have.shape and any(i in s.hold for i,_ in U["cost"]): sh=[x for x in sh]
        r=r or sh or ["limit"]
        w=why[r[0]]; w[0]+=1; w[1]+=1; first.setdefault(r[0],(U["name"],d+s.first,round(float(W[d,u]),2),round(float(s.done[d,u]),2)))
print("planned use-days not fully done",tot,"of",int((W>1e-3).sum()))
for k,v in sorted(why.items(),key=lambda e:-e[1][0])[:28]: print(v[0],k,first[k])
