from grid3 import *
if __name__=="__main__":
    with mp.Pool(max(2,mp.cpu_count()-2)) as P:
        sets=[tuple(ids[x] for x in c) for c in itertools.combinations(POOL,4)]
        jobs=[(o,CHARMS,s,100+k,12) for o in sets for s in PACKS for k in range(2)]
        res=P.map(fight,jobs,chunksize=2)
    bad=[j for j,r in zip(jobs,res) if r is None]
    print(len(jobs),len(bad))
    if bad:
        print(names(bad[0][0]),bad[0][2],bad[0][3]); print(fight(bad[0]))
