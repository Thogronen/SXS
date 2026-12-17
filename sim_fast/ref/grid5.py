from grid4 import *
POOL=["Energy Burst","Blazing Fire Ring","Fiery Star Trail","Light of Dawn","Flame Jet","Cyclone","Lightning Chain","Flickering Stars","Fireball","Wind's Delight","Water Assault","Iron Thorn","Water Shot","Ice Spike","Frosty Nova","Tempest Sphere"]
CAND=("Fiery Star Trail","Light of Dawn")
CH=["Lightning Mystery","Unstable Aura","Elemental Mystery","Mana Surge"]
ALLCH=["Lightning Mystery","Unstable Aura","Elemental Mystery","Mana Surge","Raging Wildfire","Void Bubble","Elemental Harmony","Wind's Shadow","Heart of Flame","Tough Soul","Elemental Body","Gale Shield","Insight","Curse Resonance"]
def label(k):
    n=[C.NAME[i] for i in k]; return "+".join(x for x in CAND if x in n) or "neither"
if __name__=="__main__":
    t=time.time(); fin={}
    with mp.Pool(max(2,mp.cpu_count()-2)) as P:
        sets=[tuple(ids[x] for x in c) for c in itertools.combinations(POOL,4)]
        for lab,stages,seeds in (("PACKS",PACKS,2),("BOSSES",BOSSES,1)):
            r=table(P,sets,CH,stages,seeds=seeds)
            print("==",lab,"%.0fs"%(time.time()-t),flush=True)
            best={}
            for k,v in sorted(r.items(),key=lambda kv:-kv[1][0]):
                best.setdefault(label(k),[]).append((k,v))
            top0=best["neither"][0][1][0]
            for L,lst in best.items():
                for k,v in lst[:2]:
                    print("  [%s] %+5.1f%% vs best without them  %s"%(L,100*(v[0]/top0-1),names(k)),flush=True)
            fin[lab]=[lst[0][0] for lst in best.values()]
        # slot order + charm swaps for the leaders
        for lab,stages in (("PACKS",PACKS),("BOSSES",BOSSES)):
            for base in fin[lab]:
                perms=list(itertools.permutations(base)); r=table(P,perms,CH,stages,seeds=4)
                o=max(r,key=lambda k:r[k][0]); cur=list(CH)
                v0=r[o][0]
                alts=[(i,c) for i in range(4) for c in ALLCH if c not in cur]
                jobs=[(o,[c if j==i else cur[j] for j in range(4)],s,100+k,12) for i,c in alts for s in stages for k in range(4)]
                res=P.map(fight,jobs,chunksize=2); sc={}
                for j,x in zip(jobs,res): sc.setdefault(tuple(j[1]),[]).append(x[0])
                import collections
                tot={k:C.gmean(v) for k,v in sc.items()}
                ref=C.gmean([sum(x[0] for x in P.map(fight,[(o,CH,s,100+k,12) for k in range(4)]))/4 for s in stages])
                top=sorted(tot.items(),key=lambda kv:-kv[1])[:3]
                print("--",lab,label(base),"best order",names(o),"| charm swaps:"," ; ".join("%+.1f%% %s"%(100*(v/ref-1),"/".join(k)) for k,v in top),flush=True)
