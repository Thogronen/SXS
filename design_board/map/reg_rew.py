import json,sqlite3,collections,sys
M,R=sys.argv[1],sys.argv[2]
ents=json.load(open(f'ents_{M}_{R}.json',encoding='utf-8'))
db=sqlite3.connect('C:/Github/SXS/data/entities/entities.db')
cnt=collections.Counter(int(e['class']) for e in ents)
for cid,n in sorted(cnt.items()):
    rows=db.execute('select source,extra,rule,condition,item_name,prob,count,mult,roll_min,roll_max from entity_rewards where class_id=? or class_id=?',(cid,str(cid))).fetchall()
    srcs=collections.Counter(r[0] for r in rows)
    items=collections.defaultdict(float)
    for s,ex,rule,cond,it,p,c,mu,a,b in rows:
        if cond: continue
        v=(float(p or 0))*(float(c) if c not in (None,'') else (float(a or 0)+float(b or 0))/2)
        items[(it,mu or '')]+=v
    top=sorted(items.items(),key=lambda x:-x[1])[:6]
    print(cid,'x',n,dict(srcs),'|',' ; '.join(f'{k[0]} {v:g}{" ["+k[1]+"]" if k[1] else ""}' for k,v in top))
