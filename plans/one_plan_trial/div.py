import sys,numpy as np
from led import Led
a=Led("model_o.json",sys.argv[1]); b=Led("model_o.json",sys.argv[2]); n=0
for d in range(a.nd):
    x=np.nonzero(np.abs(a.done[d]-b.done[d])>1e-4*np.maximum(1,np.abs(a.done[d])))[0]
    y=np.nonzero(a.lv[d+1]!=b.lv[d+1])[0]; z=np.nonzero(np.abs(a.have[d+1]-b.have[d+1])>1e-4*np.maximum(1,np.abs(a.have[d+1])))[0]
    if len(x) or len(y) or len(z):
        print(a.first+d,"uses",[(a.U[u]["name"],round(a.done[d,u],3),round(b.done[d,u],3)) for u in x[:9]],"levels",[(a.names[i],a.lv[d+1][i],b.lv[d+1][i]) for i in y[:6]],"stock",[(a.I[i],round(a.have[d+1,i],2),round(b.have[d+1,i],2)) for i in z[:7]]); n+=1
        if n>=int(sys.argv[3]): break
