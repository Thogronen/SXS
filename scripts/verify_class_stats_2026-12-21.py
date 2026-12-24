import sqlite3,csv,json
db=sqlite3.connect('data/sxs.db')
rows={r[0]:(r[1],r[2],r[3],r[4]) for r in db.execute("select Profession,Rank,FeatureProps,LevelPropId,PrePro from TbProfessionBaseInfo" ) } if False else None
cur=db.execute("select Profession,Rank,FeatureProps,LevelPropId,PrePro,BadgeClassId from TbProfessionBaseInfo")
src={r[0]:r for r in cur}
m={'BaseMaxHpRate':'base_hp_pct','BaseAttackRate':'base_atk_pct','BaseDefenceRate':'base_def_pct','BaseSpeedRate':'base_spd_pct','BlockPercent':'block_pct','CritRatePercent':'crit_pct','BlockAvoidPercent':'block_pierce_pct','CritAvoidPercent':'crit_res_pct','CureAddPercent':'cure_add_pct'}
bad=0;n=0
for c in csv.DictReader(open('data/class_stats.csv')):
    s=src.get(c['internal_name'])
    if not s: print('MISSING',c['internal_name']);bad+=1;continue
    fp=json.loads(s[2]) if s[2] else {}
    n+=1
    for k,v in m.items():
        if abs(fp.get(k,0)/100-float(c[v]))>1e-9: print('MISMATCH',c['class_name'],k,fp.get(k,0)/100,c[v]);bad+=1
    extra=set(fp)-set(m)
    if extra: print('UNMAPPED keys',c['class_name'],extra)
    if int(c['rank'])!=s[1] or int(c['level_prop_id'])!=s[3] or int(c['badge_id'])!=s[5]: print('META mismatch',c['class_name'],s[1],s[3],s[5]);bad+=1
    if c['pre_class'] in('None',''):
        pass
print('checked',n,'classes, mismatches',bad)
# db table
print(db.execute("select count(*) from decoded_class_stats").fetchone())

print('--- breakpoints')
import math
rows=list(csv.DictReader(open('data/stat_breakpoints.csv')))
bad=0
for r in rows:
    if r['category']=='speed_10_round':
        t=int(r['name'].split('_')[0]); v=int(float(r['value']))
        if math.floor(math.sqrt(v)/5)!=t or (v-1>0 and math.floor(math.sqrt(v-1)/5)>=t) or f"{t//2} casts" not in r['notes'].replace('4 casts','4 casts'): 
            if f"{t//2} casts" not in r['notes']: print('cast mismatch',r)
            else: print('turn mismatch',r)
            bad+=1
lp=list(csv.DictReader(open('data/level_props.csv')))
grp={'Norank/Blackiron':2,'Elite (Bronze)':3,'Silver':4,'Gold':5,'Saint':6,'Legend':7}
n=0
for r in rows:
    if r['category']=='rank_denominator':
        nm=r['name']; 
        for g,cid in grp.items():
            if nm.startswith(g+'_'):
                prop=nm[len(g)+1:]
                v=[x['value_raw'] for x in lp if x['class_id']==str(cid) and x['level']=='1' and x['prop']==prop]
                n+=1
                if not v or float(v[0])!=float(r['value']): print('denom mismatch',nm,r['value'],v); bad+=1
                break
        else: print('unknown group',nm)
print('denoms checked',n,'bad',bad)
# level dependence of crit denominator per rank
for cid in (2,3,4,5,6,7):
    s=[(int(x['level']),float(x['value_raw'])) for x in lp if x['class_id']==str(cid) and x['prop']=='BaseCritRatePercentValue']
    s.sort(); print('crit denom class',cid,'lv',s[0],s[-1])
s=[(int(x['level']),x['value_raw']) for x in lp if x['class_id']=='50' and x['prop'] in('CritPowerPercent','BlockValuePercent')]
print('class50 crit/blockvalue distinct',set(v for _,v in s))
