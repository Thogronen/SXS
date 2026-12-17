from mine import *
import mine
def run(seed_drop):
    seed,drop=seed_drop
    mine.PAS[:]=[p for p in FULL if p not in drop]
    return drop,mine.climb(seed)
FULL=list(mine.PAS)
if __name__=="__main__":
    with mp.Pool(max(2,mp.cpu_count()-2)) as P:
        for drop in ((10561,10512),(10561,)):
            res=P.map(run,[(s,drop) for s in range(80)])
            uniq=sorted({k:v for _,(v,k) in res}.items(),key=lambda x:-x[1][0])
            print("without",[C.NAME[i] for i in drop])
            for k,v in uniq[:3]:
                print("  kill %.0f die %.0f  %s | farm %.0f boss %.0f"%(v[1],v[2],nm(k),ev(k,C.FARM)[1],ev(k,C.BOSS)[1]))
