import sys,json
sys.path.insert(0,"C:/Github/SXS/scripts")
import battle_sim as b
# id: level on screen (0 = no badge)
OWN={"Light":{62513:0,62516:0,61516:0,62005:2},"Dark":{61604:3,62115:0,62606:0},
 "Fire":{62901:4,62905:4,62904:3,62405:4,61907:3,62903:3,62902:3},"Water":{62810:4,62809:4,62310:4},
 "Wind":{62201:5,62705:5,62204:5,62202:5,61924:5}}
SHOWN={"Light":[62513,62516,61516,62005],"Dark":[61604,62115,62606],"Fire":[62901,62905,62904,62405],"Water":[62810,62809,62310],"Wind":[62201,62705,62204,62202]}
def stats(rid,lvl):
    lp,lt,st=b.q("select LevelPropId,LevelPropTypes,StarPropTypes from TbTreasureInfo where ClassId=?",rid)[0]
    cid=json.loads(lp).get("0",0)
    b.load_curve=None
    cur={}
    for k in (lvl,):
        for line in LINES.get((cid,k),[]): cur[line[0]]=b.scaled(line[0],line[1])
    return {p:cur[p] for p in json.loads(lt)+json.loads(st) if p in cur}
LINES={}
for line in open(b.ROOT+"/data/level_props.csv",encoding="utf-8"):
    f=line.rstrip("\n").split(",")
    if f[0].isdigit(): LINES.setdefault((int(f[0]),int(f[1])),[]).append((f[2],int(f[3])))
def total(levels,shown,rate=.2):
    t={}
    for el,d in OWN.items():
        for rid,l in d.items():
            s=stats(rid,levels(el,rid))
            for p,v in s.items(): t[p]=t.get(p,0)+v*(1+rate if rid in shown[el] else 1)
    return t
