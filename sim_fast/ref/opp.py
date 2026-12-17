import cls_sim as C
for n,d in (("FARM",C.FARM),("BOSS",C.BOSS),("REG2",C.REG2),("REG3",C.REG3)):
    for k,v in d.items(): print(n,k,str(v)[:400])
