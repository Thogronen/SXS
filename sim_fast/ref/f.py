import json, cls_sim as C
b=C.b
for s in (10000,10001,10003,10005,10006,10019,10020,10035,10512,10521,10522,10559,10578):
    r=C.QUAL[s]
    ec,pf,st=b.q("select EcEntityId,PassivePropFactors,PassiveStatusIdList from TbSkillInfo where ClassId=?",s)[0]
    ent=b.q("select PropFactors,RankPropId from TbEntityProp where EntityId=?",ec) if ec else []
    print(s,C.NAME[s],r,"ec",ec,ent[:1],pf,st, b.COMP.passive_stats(s,C.BASE[r],38) if s>10500 else "")
    for row in b.q("select EntityId,PropFactors,RankPropId from TbEntityProp where EntityId between ? and ?",ec or 0,(ec or 0)+9) if ec else []: print("    ",row)
print(b.q("select name from pragma_table_info('TbSummonMonsterAdditive')"))
for row in b.q("select * from TbSummonMonsterAdditive where ClassId between 3170 and 3195"): print(str(row)[:250])
