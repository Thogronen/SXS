"""Expected against played stock on a day, by what the difference is worth."""
import sys; sys.path.insert(0,"C:/Github/SXS/scripts"); sys.path.insert(0,".")
import op2 as O; from year_calc import search; import numpy as np; search.EXE='../petfix/fast/release/year_plan.exe'
w,m=sys.argv[1],"m113.json"; O.ran(search.EXE,"facts",m,w+"/p.json",w+"/f.json"); q=O.load(m,w+"/f.json",search.EXE,w); s=O.load(m,w+"/one_facts.json",search.EXE,w); z=np.load(w+"/x.npz"); H=s.have[1:].copy()
for d,i,j in z["stk"]: H[d,i]+=z["x"][j]
for d in map(int,sys.argv[2].split(",")):
    D=(q.have[d]-H[d-1]); V=D*z["price"][d-1]; o=np.argsort(-np.abs(V))[:12]; print("evening",d,"worth of all %.4f"%(V.sum()/s.nd),[(s.I[i],"exp %.5g is %.5g"%(H[d-1,i],q.have[d,i]),round(float(V[i]/s.nd),5)) for i in o])
