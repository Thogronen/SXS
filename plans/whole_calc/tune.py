import sys; from whole import *; from year_calc import search; import whole
from concurrent.futures import ProcessPoolExecutor
V={"lns":0}
def go(a):
    k,a,z,sec=a; import whole
    w="w_cnt"; s=O.load("m113.json",w+"/one_facts.json",search.EXE,w); s.canon=w+"/one_played.json"
    import pickle; b,y=pickle.load(open("w_cnt/by.pkl","rb")); W=Whole(s,b,y); f,i=W.solve(a,z,7,None,sec,wholes=1200); return sec,a,"value %.5f bound %.5f power %.5f %s"%(i["value"],i["bound"],i["power"],i["status"]),i["whole"]
if __name__=="__main__":
    import pickle; w="w_cnt"; s=O.facts(search.EXE,w,"m113.json","s113.json"); O.as_played(s,s.canon); b=O.build(s,3,2); x,y=O.grow(b,secs=300,threads=4,rounds=1); pickle.dump((b,y),open("w_cnt/by.pkl","wb"))
    with ProcessPoolExecutor(6) as p:
        for r in p.map(go,[(k,a,a+7,sec) for a in (7,28,56) for sec in (8,20) for k in V]): print(*r,flush=True)
