"""Fast engine, same exhaustive table as ref_full.py (same seeds, same scoring) -> results/fast_full.pkl"""
import sys,time,pickle,itertools,multiprocessing as mp
sys.path.insert(0,r"C:\Github\SXS\sim_fast\ref"); sys.path.insert(0,r"C:\Github\SXS\sim_fast")
from grid5 import *
import fastchoose
fastchoose.install()
def init(): fastchoose.install()
if __name__=="__main__":
    n=int(sys.argv[1]) if len(sys.argv)>1 else 3
    t=time.time(); out={}
    with mp.Pool(n,initializer=init) as P:
        sets=[tuple(ids[x] for x in c) for c in itertools.combinations(POOL,4)]
        for lab,stages,seeds in (("PACKS",PACKS,2),("BOSSES",BOSSES,1)):
            out[lab]=table(P,sets,CH,stages,seeds=seeds); out[lab+"_time"]=time.time()-t
            print(lab,"done %.0fs"%(time.time()-t),flush=True)
    pickle.dump(out,open(r"C:\Github\SXS\sim_fast\results\fast_full_%d.pkl"%n,"wb"))
