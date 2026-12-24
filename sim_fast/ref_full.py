"""SLOW REFERENCE: exhaustive 1,820 four-skill sets with the original grid4 fight (no fast chooser). Writes results/ref_full.pkl"""
import sys,time,pickle,itertools,multiprocessing as mp
sys.path.insert(0,r"C:\Github\SXS\sim_fast\ref")
from grid5 import *
if __name__=="__main__":
    t=time.time(); out={}
    with mp.Pool(12) as P:
        sets=[tuple(ids[x] for x in c) for c in itertools.combinations(POOL,4)]
        for lab,stages,seeds in (("PACKS",PACKS,2),("BOSSES",BOSSES,1)):
            out[lab]=table(P,sets,CH,stages,seeds=seeds); out[lab+"_time"]=time.time()-t
            print(lab,"done %.0fs"%(time.time()-t),flush=True)
            pickle.dump(out,open(r"C:\Github\SXS\sim_fast\results\ref_full.pkl","wb"))
