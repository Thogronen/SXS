import layout as L, graph as g, collections, sys
ok=collections.Counter(); bad=collections.Counter(); ex={}
for e in g.G.ENT:
    for c in g.comps(e):
        try: L.decode(e,c); ok[c]+=1
        except Exception as x: bad[c]+=1; ex.setdefault(c,(e,str(x)[:100]))
print('components ok',sum(ok.values()),'bad',sum(bad.values()))
for c,n in bad.most_common(14): print(c,n,'ok',ok[c],ex[c])
