import json,sqlite3,collections,sys,ast
M,R=sys.argv[1],sys.argv[2]; MULT=3.35  # Bronze1 = Elite I (TbLevelNumber id 6)
ents=json.load(open(f'ents_{M}_{R}.json',encoding='utf-8'))
db=sqlite3.connect('C:/Github/SXS/data/entities/entities.db')
REPEAT={'5011','8011','8021','8026','8012','8022','8027'}   # public monsters and public mining spots
SKIP={'6370'}  # realm entrance
once=collections.defaultdict(float); rep=collections.defaultdict(lambda: collections.defaultdict(float)); counts=collections.Counter()
for e in ents:
    cid=str(e['class'])
    if cid in SKIP: continue
    sids=[]
    try: sids=json.loads(e.get('stage_ids') or '[]')
    except Exception: pass
    if not sids:
        c=json.loads(e['comps'].replace("'",'"')) if False else None
    rows=db.execute('select source,extra,item_name,prob,count,mult,roll_min,roll_max from entity_rewards where class_id=? and condition=\'\' and item_name!=\'\'',(cid,)).fetchall()
    if any(r[0].startswith('stage') for r in rows):
        ps=db.execute('select stage_ids from placement where map=? and inst=?',(int(M),int(e['inst']))).fetchone()
        st=json.loads(ps[0]) if ps and ps[0] else []
        rows=[r for r in rows if any(r[1].startswith(f'stage {s} ') for s in st)] if st else []
    tot=collections.defaultdict(float)
    for src,ex,it,p,c,mu,a,b in rows:
        v=float(p or 0)*float(c or 0)*(((float(a)+float(b))/2) if a not in ('',None) else 1)*(MULT if mu=='subrank:6' else 1)
        tot[it]+=v
    if not tot: continue
    counts[cid]+=1
    if cid in REPEAT:
        for k,v in tot.items(): rep[cid][k]=v
    else:
        for k,v in tot.items(): once[k]+=v
print('ONCE'); [print(f'  {k}: {v:,.1f}') for k,v in sorted(once.items(),key=lambda x:-x[1])]
print('REPEAT'); [print(' ',k,counts[k],{a:round(b,1) for a,b in v.items() if b>=0.05}) for k,v in rep.items()]
print(counts)
for cid in ('8200','8367'):
    tot=collections.defaultdict(float)
    for src,ex,it,p,c,mu,a,b in db.execute('select source,extra,item_name,prob,count,mult,roll_min,roll_max from entity_rewards where class_id=? and condition=\'\' and item_name!=\'\'',(cid,)):
        tot[it]+=float(p or 0)*float(c or 0)*(((float(a)+float(b))/2) if a not in ('',None) else 1)*(MULT if mu=='subrank:6' else 1)
    print('CHEST',cid,{k:round(v,1) for k,v in tot.items()})
