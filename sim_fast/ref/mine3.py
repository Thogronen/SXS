from mine import *
import mine
BASE=list(mine.PAS)
def run(job):
    seed,extra,noaura=job
    mine.PAS[:]=[p for p in BASE if p!=10561 and not (noaura and p==10512)]+list(extra)
    return mine.climb(seed)
if __name__=="__main__":
    print("surge gives",b.COMP.passive_stats(10554,6,38))
    with mp.Pool(max(2,mp.cpu_count()-2)) as P:
        for noaura in (True,False):
            base=None
            for extra,name in (((),"neither"),((10560,),"Water to Ice"),((10554,),"Mana Surge")):
                res=P.map(run,[(s,extra,noaura) for s in range(80)])
                uniq=sorted({k:v for v,k in res}.items(),key=lambda x:-x[1][0])
                if base is None: base=uniq[0][1]
                with_new=[x for x in uniq if extra and extra[0] in x[0][1]]
                print("aura",not noaura,name)
                for k,v in uniq[:2]+with_new[:1]:
                    print("   kill %.0f (%+.1f%%) die %.0f farm %.0f boss %.0f  %s"%(v[1],100*(base[1]/v[1]-1),v[2],ev(k,C.FARM)[1],ev(k,C.BOSS)[1],nm(k)),flush=True)
