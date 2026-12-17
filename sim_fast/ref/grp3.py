from grp2 import *
for case in FIX:
    setc(case)
    for label,acts in (("yours",["Water Shot","Tempest Sphere","Wind's Delight","Flame Jet"]),("with Cyclone",["Cyclone","Tempest Sphere","Wind's Delight","Flame Jet"]),("with Fire Ring",["Blazing Fire Ring","Tempest Sphere","Wind's Delight","Flame Jet"])):
        out=[]; times=[]
        for spec in packs.values():
            ours=C.party("Shushi",[mine.ACT[ids[n]] for n in acts],[ids[n] for n in ["Lightning Mystery","Unstable Aura","Elemental Mystery","Mana Surge"]],0); th=C.mobs(spec)
            f=C.Fight(ours,th,False); f.immortal={0,1}; f.run(lambda f:ours[0].turns>=30,60); out.append(ours[0].dealt)
        print(case,label,"%.0f"%C.gmean(out))
