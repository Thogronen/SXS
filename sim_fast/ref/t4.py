from grid4 import *
if __name__=="__main__":
    for sk in (["Blazing Fire Ring","Fireball","Lightning Chain","Wind's Delight"],["Energy Burst","Fiery Star Trail","Light of Dawn","Lightning Chain"]):
        o=tuple(ids[x] for x in sk)
        for ch in (CHARMS,["Lightning Mystery","Unstable Aura","Raging Wildfire","Mana Surge"]):
            r=[fight((o,ch,st,100,12)) for st in ("farm wolves","Golem")]
            print(sk[0],ch[2],[round(x[0]) for x in r],r[0][2])
