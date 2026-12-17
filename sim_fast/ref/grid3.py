from grid2 import *
POOL=["Blazing Fire Ring","Flame Jet","Cyclone","Lightning Chain","Flickering Stars","Fireball","Wind's Delight","Water Assault","Iron Thorn","Water Shot","Ice Spike","Frosty Nova","Tempest Sphere"]
if __name__=="__main__":
    t=time.time()
    with mp.Pool(max(2,mp.cpu_count()-2)) as P:
        sets=[tuple(ids[x] for x in c) for c in itertools.combinations(POOL,4)]   # POOL is ordered near -> far
        for label,stages in (("PACKS",PACKS),("BOSSES",BOSSES)):
            r=table(P,sets,CHARMS,stages,seeds=2 if label=="PACKS" else 1)
            top=sorted(r,key=lambda k:-r[k][0])[:6]
            perms=[p for s in top for p in itertools.permutations(s)]
            r2=table(P,perms,CHARMS,stages,seeds=8)
            rec=tuple(ids[x] for x in (["Blazing Fire Ring","Flame Jet","Wind's Delight","Tempest Sphere"] if label=="PACKS" else ["Flame Jet","Wind's Delight","Water Shot","Tempest Sphere"]))
            ref=table(P,[rec],CHARMS,stages)[rec]
            print("==",label,"(vs my recommended: %.0f)  %.0fs"%(ref[0],time.time()-t))
            seen=set()
            for k,v in sorted(r2.items(),key=lambda kv:-kv[1][0]):
                if frozenset(k) in seen: continue
                seen.add(frozenset(k)); print("  %+5.1f%% 4-turn %+5.1f%% missed %.1f  %s"%(100*(v[0]/ref[0]-1),100*(v[1]/ref[1]-1),v[2],names(k)),flush=True)
            best=max(r2,key=lambda k:r2[k][0])
            for alt in ([x if x!="Unstable Aura" else "Gale Shield" for x in CHARMS],["Lightning Mystery","Unstable Aura","Elemental Mystery","Elemental Harmony"],["Lightning Mystery","Unstable Aura","Wind's Shadow","Mana Surge"],["Lightning Mystery","Unstable Aura","Heart of Flame","Mana Surge"]):
                v=table(P,[best],alt,stages)[best]; print("   charms",alt,"%+.1f%% vs best set with usual charms"%(100*(v[0]/r2[best][0]-1)),flush=True)
