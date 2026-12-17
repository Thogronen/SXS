import itertools, math, multiprocessing as mp
import ex                      # applies today's totals and level-5 relics
C=ex.C
base=C.available
CASE={"grouped":lambda a:a,"half":lambda a:math.ceil(a/2),"spread":lambda a:1}
pack=list(C.FARM["farm (lv44 wolf pair)"])+list(C.FARM["farm (lv44 pack+rider)"])
r2=[v for v in C.REG2.values() if len(v)>1]
FIGHTS=dict(C.FARM,**{"r2 pack":r2[0],"five pack":pack})
def pool(c,stage,case):
    act,pas=base(c,stage)
    return {a["id"]:dict(a,area=CASE[case](a["area"])) for a in act},pas
def one(job):
    c,stage,case,ai,ps=job
    A,_=pool(c,stage,case)
    k,d=C.evaluate(c,[A[i] for i in ai],list(ps),FIGHTS)
    return (-math.log(k)+.35*math.log(d),k,d,ai,ps)
if __name__=="__main__":
    print("enemies per fight",[len(v) for v in FIGHTS.values()])
    with mp.Pool(max(2,mp.cpu_count()-2)) as P:
        for stage in ("cheap","full"):
            keep={}
            for case in CASE:
                for c in ("Shushi","Xianzhe"):
                    A,pas=pool(c,stage,case)
                    res=sorted(P.map(one,[(c,stage,case,a,p) for a in itertools.combinations(A,4) for p in itertools.combinations(pas,4)],chunksize=20),reverse=True)
                    keep[case,c]=res[0]
                    print(stage,case,c,"kill %.0f die %.0f"%(res[0][1],res[0][2]),"|".join(C.NAME[i] for i in res[0][3]),"||","|".join(C.NAME[i] for i in res[0][4]),flush=True)
                S,X=keep[case,"Shushi"],keep[case,"Xianzhe"]
                print(">>",stage,case,"Sorc kills %+.1f%% vs Sage"%(100*(X[1]/S[1]-1)),flush=True)
            for c in ("Shushi","Xianzhe"):
                print(">>",stage,c,"spread is %.0f%% slower than grouped, half %.0f%%"%(100*(keep["spread",c][1]/keep["grouped",c][1]-1),100*(keep["half",c][1]/keep["grouped",c][1]-1)))
