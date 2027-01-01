"""Steps the calculation cannot see: season grades, hunt tiers, offers shut because the played plan had not opened them."""
import sys,json; sys.path.insert(0,"C:/Github/SXS/scripts"); sys.path.insert(0,".")
import op2 as O,numpy as np; from collections import Counter,defaultdict
def led(m,w): return O.Led(m,w+"/one_facts.json")
m,w=sys.argv[1:3]; s=led(m,w); M=s.m; N={n:i for i,n in enumerate(s.names)}
for a in M["awards"]:
    d=int(a["day"])-s.first
    if not 0<=d<s.nd: continue
    lv=s.lv[d+1]; power=np.exp(s.log[d]); sc=a["fixed"]+a["ranks"][lv[s.K]]; op=lambda g:g>=0 and lv[int(g)]!=0; miss=0
    for r,hard,x,gate,free,y in a["dungeons"]:
        if lv[s.R]<r: continue
        if op(hard): sc+=x
        elif free or op(gate): sc+=y; miss+=x-y
        else: miss+=x
    for need,rows in a["demon"]:
        p=sum(1 for n in need if n<=power); r=next((r for r in rows if r[0]<=p<=r[1]),None)
        if r: sc+=r[2]+(r[3]-r[2])*(p-r[0])/max(r[1]-r[0],1)
    g=sorted(a["grades"]); got=[x for x in g if x[0]<=sc]; nx=[x for x in g if x[0]>sc]; f=lambda x:[x[0],[(s.I[int(i)],v) for i,v in x[1]]] if x else None
    print("day",a["day"],"score %.0f (open dungeon points left %.0f)"%(sc,miss),"| got",f(got[-1] if got else None),"| next",f(nx[0] if nx else None))
have=s.have
for n,i in N.items():
    if "hunt" in n: print(n,"steps",len(s.L[i]["steps"]),"reached",int(s.lv[-1][i]),"first day",next((d+1 for d in range(s.nd) if s.lv[d+1][i]>0),None),"costs",[x[0] for x in s.L[i]["steps"]][:6])
c=Counter(); locked=defaultdict(set)
for u,U in enumerate(s.U):
    for d in range(0,s.nd):
        day=s.first+d
        if U["d0"]<=day<=U["d1"] and not((U["ur"] and s.lv[d+1][s.R]>=U["ur"]) or (U["uk"] and s.lv[d+1][s.K]>=U["uk"])):
            for a,b in U["needs"]:
                if s.lv[d+1][a]<b: locked[s.names[a]].add(u); c[s.names[a]]+=1
print("offers shut by what the plan had not reached: ladder, offers, offer-days"); 
for n,k in c.most_common(14): print("  ",n,len(locked[n]),k,[s.U[u]["name"] for u in list(locked[n])[:3]])
