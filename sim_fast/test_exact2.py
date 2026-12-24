import sys,time; sys.path.insert(0,r"C:\Github\SXS\sim_fast")
import engine as E, search as S
if __name__=="__main__":
    ch=E.default_character(); ch["sheet"]["Attack"]*=1.15; ch["sheet"]["Speed"]*=.95
    pool=[p for p in S.POOL if p not in ("Fiery Star Trail","Light of Dawn","Lightning Chain")]
    cp=[c for c in S.ALL_CHARMS if c not in ("Raging Wildfire","Void Bubble")]
    eng=E.Engine(ch,workers=14)
    t=time.time(); r=S.recommend(engine=eng,pool=pool,charm_pool=cp,mode="exact"); print("exact %.0fs %d fights"%(time.time()-t,r["fights"]))
    for lab,g in r["groups"].items():
        print(lab,"exact top5:"); 
        for s,v in g["top_sets"]: print("   %.0f %s"%(v," + ".join(s)))
    eng.close()
    # in-process, single core, default character
    e0=E.Engine(workers=0); e0.run([((1,),[ ],"x",1,1)][:0])
    t=time.time(); r=S.recommend(engine=e0,mode="quick"); print("single process quick %.1fs %d fights"%(time.time()-t,r["fights"]))
