import json,msgpack,collections,sys,sqlite3
M,R=int(sys.argv[1]),int(sys.argv[2])
u=msgpack.Unpacker(raw=False,strict_map_key=False);u.feed(open(f'C:/Github/SXS/work/cfg/unlock/{M}.g.bin','rb').read());d=next(u)[1]
cells=set()
for reg,(inner,border) in d.items():
    if int(reg)==R: cells|={tuple(p) for p in inner}|{tuple(p) for p in border}
ents=[]
for l in open('C:/Github/SXS/data/entities/map_instances.jsonl',encoding='utf-8'):
    p=json.loads(l)
    if p.get('map')!=M: continue
    pos=p.get('pos')
    if isinstance(pos,list) and len(pos)==2 and tuple(pos) in cells: ents.append(p)
print(len(ents)); print({k:str(v)[:80] for k,v in ents[0].items()})
c=collections.Counter((e.get('class'),e.get('name')) for e in ents); print(c.most_common(30))
json.dump(ents,open(f'ents_{M}_{R}.json','w',encoding='utf-8'),ensure_ascii=False)
