import json,re,base64,zlib,gzip,sys,array
h=open('C:/Github/SXS/data/entities/world_map.html',encoding='utf-8').read()
print(re.search(r'pipeThrough\(new DecompressionStream\([^)]*\)',h).group(0))
m=h.index('const D=')+8
D,_=json.JSONDecoder().raw_decode(h[m:])
c=D[sys.argv[1]]; print({k:(v if not isinstance(v,(str,dict)) else type(v).__name__+str(len(v))) for k,v in c.items()})
k=list(c['regions'])[:2]; print(k, json.dumps(c['regions'][k[0]],ensure_ascii=False)[:400])
raw=base64.b64decode(c['grid'])
b=zlib.decompress(raw)
g=array.array('H',b); print(len(g), c['w']*c['h'], sorted(set(g))[:10])
json.dump({'w':c['w'],'h':c['h'],'grid':list(g),'regions':c['regions']},open('m'+sys.argv[1]+'.json','w',encoding='utf-8'),ensure_ascii=False)
