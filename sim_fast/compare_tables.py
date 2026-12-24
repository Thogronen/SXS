import pickle,numpy as np,sys
sys.path.insert(0,r"C:\Github\SXS\sim_fast"); sys.path.insert(0,r"C:\Github\SXS\sim_fast\ref")
import engine as E; E._mods(); NAME=E._mods()["C"].NAME
r=pickle.load(open("results/ref_full.pkl","rb")); f=pickle.load(open("results/fast_full_3.pkl","rb"))
nm=lambda s:" + ".join(NAME[i] for i in s)
for lab in ("PACKS","BOSSES"):
    R,F=r[lab],f[lab]; ks=list(R)
    a=np.log([R[k][0] for k in ks]); b=np.log([F[k][0] for k in ks])
    rr=sorted(ks,key=lambda k:-R[k][0]); ff=sorted(ks,key=lambda k:-F[k][0])
    print("==",lab,"sets",len(ks),"corr(log) %.4f"%np.corrcoef(a,b)[0,1],"mean ratio fast/ref %.4f"%np.exp((b-a).mean()),"sd of log ratio %.4f"%(b-a).std(),"max |dev| %.3f"%abs(b-a).max())
    print(" ref best  %.0f %s"%(R[rr[0]][0],nm(rr[0]))); print(" fast best %.0f %s"%(F[ff[0]][0],nm(ff[0])))
    print(" fast's best is ref rank",rr.index(ff[0])+1,"(ref score %.1f%% of ref best); ref's best is fast rank"%(100*R[ff[0]][0]/R[rr[0]][0]),ff.index(rr[0])+1)
    top20=set(rr[:20]); print(" ref top20 inside fast top20:",len(top20&set(ff[:20])),"top50 in top50:",len(set(rr[:50])&set(ff[:50])))
    print(" ref top 5:",[round(R[k][0]/R[rr[0]][0],3) for k in rr[:5]]," fast top5:",[round(F[k][0]/F[ff[0]][0],3) for k in ff[:5]])
    print(" times ref %.0fs fast(3 workers) %.0fs"%(r[lab+"_time"],f[lab+"_time"]))
