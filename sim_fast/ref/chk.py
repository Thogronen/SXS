import grp
C=grp.C
ids={C.NAME[i]:i for i in C.NAME}
B={"Xianzhe":(["Treantling Summon","Flame Wolf Summon","Shadow Impact","Dark Bullet"],["Elemental Mystery","Soul Impact","Shadow Erosion","Soul Spark"]),
   "Shushi":(["Flame Jet","Wind's Delight","Fiery Star Trail","Light of Dawn"],["Tough Soul","Lightning Mystery","Void Bubble","Raging Wildfire"])}
for c,(a,p) in B.items():
    for case in grp.CASE:
        A,pas=grp.pool(c,"full",case)
        act=[x for x in A.values() if C.NAME[x["id"]] in a]; ps=[i for i in pas if C.NAME[i] in p]
        print(c,case,[x["area"] for x in act],{n:round(C.kill_time(c,act,ps,s)) for n,s in grp.FIGHTS.items()})
