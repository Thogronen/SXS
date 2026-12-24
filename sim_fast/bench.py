"""Timing and accuracy of search.recommend against the slow exhaustive reference table (results/ref_full.pkl)."""
import sys,time,pickle,json
sys.path.insert(0,r"C:\Github\SXS\sim_fast")
import engine as E, search as S
if __name__=="__main__":
    ref=pickle.load(open(r"C:\Github\SXS\sim_fast\results\ref_full.pkl","rb"))
    nm=E._mods()["C"].NAME; ids={v:k for k,v in nm.items()}
    W=int(sys.argv[1]) if len(sys.argv)>1 else 14
    t=time.time(); eng=E.Engine(workers=W); startup=time.time()-t
    print("workers",W,"engine start (import + pool) %.1fs"%startup)
    rows=[]
    for mode in sys.argv[2].split(",") if len(sys.argv)>2 else ["quick","fast","thorough","exact"]:
        for seed in ([1,2,3] if mode!="exact" else [1]):
            r=S.recommend(engine=eng,mode=mode,seed=seed)
            acc={}
            for lab,key in (("packs","PACKS"),("bosses","BOSSES")):
                g=r["groups"][lab]; s=tuple(sorted(ids_ for ids_ in [E._mods()["g4"].ids[x] for x in g["best_set"]]))
                R=ref[key]; best=max(R,key=lambda k:R[k][0])
                mine=[k for k in R if set(k)==set(s)][0]
                acc[lab]=(set(best)==set(s), R[mine][0]/R[best][0])
            print("%-8s seed %d  %5.2fs  %5d fights | packs same-best=%s ref-score %.1f%% | bosses same-best=%s ref-score %.1f%% | charms gain %+.1f%% / %+.1f%%"%(
                mode,seed,r["timing"]["total"],r["fights"],acc["packs"][0],100*acc["packs"][1],acc["bosses"][0],100*acc["bosses"][1],100*r["groups"]["packs"]["charm_gain"],100*r["groups"]["bosses"]["charm_gain"]),
                "|"," ".join("%s %.1f"%(k,v) for k,v in r["timing"].items() if k!="total"),flush=True)
            rows.append((mode,seed,r))
    pickle.dump(rows,open(r"C:\Github\SXS\sim_fast\results\bench_%d.pkl"%W,"wb"))
    eng.close()
