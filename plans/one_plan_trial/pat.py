import json,numpy as np,re
from led import Led
s=Led("model_o.json","c8_f.json"); D=s.done; n=[u["name"] for u in s.U]; F=s.first
print("shape",D.shape,"first",F, "levels",len(s.L) if hasattr(s,'L') else '')
B=[(316,417),(417,518),(518,619)]
a,b=316-F,min(619-F,len(D)); X=D[a:b]
act=[u for u in range(X.shape[1]) if X[:,u].sum()>.5]
# value each use by its Dawnium/stamina size
print("active uses",len(act),"of",X.shape[1])
def lagsame(M,l):
    A,B_=M[l:],M[:-l]; return 1-np.abs(A-B_).sum()/(A+B_).sum()
Y=X[:,act]; Y=Y/np.maximum(Y.max(0),1e-9)
print("overlap by lag",{l:round(float(lagsame(Y,l)),3) for l in list(range(1,16))+[28,101,202]})
days=(X>.05).sum(0)
rows=sorted(act,key=lambda u:-days[u])
print("on every day (>=95%)",sum(days[u]>=.95*len(X) for u in act)," >50%",sum(days[u]>=.5*len(X) for u in act)," <10%",sum(days[u]<.1*len(X) for u in act))
g={}
for u in act:
    k=re.sub(r"[\d@.]+","#",n[u]); q=g.setdefault(k,[0,np.zeros(len(X)),0]); q[0]+=1;q[1]+=X[:,u]
print(len(g),"groups")
for k,(c,v,_) in sorted(g.items(),key=lambda t:-(t[1][1]>.05).sum())[:70]:
    se=[v[i-316:j-316].sum() for i,j in B]; pos=[sum(v[t-316+x:t-316+x+25].sum() for t,_ in B) for x in (0,25,50,75)]
    print(f"{k[:44]:44} n{c:4} days {(v>.05).sum():4} seasons {[round(x) for x in se]} quarters {[round(x) for x in pos]} lag1 {lagsame(v[:,None],1):.2f} lag7 {lagsame(v[:,None],7):.2f}")
