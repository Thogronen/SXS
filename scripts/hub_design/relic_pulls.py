import released
import json,random,re,sys,sqlite3,statistics as st
sys.path.insert(0,'.'); from relics_data import load,Q
sys.path.insert(0,'C:/Github/SXS/scripts'); import os
js=open('cabinet.js',encoding='utf-8').read(); g=lambda n:json.loads(re.search(n+r'\s*=\s*(\[[^\]]*\])',js).group(1).replace(' .',' 0.').replace('[.','[0.').replace(',.',',0.'))
MUL,MUE=g('MUL'),g('MUE')
page=load('relics')['page']; A=load('relic_values')['relics']; C=json.load(open('relics_cab.json',encoding='utf-8')); G=json.load(open(released.path('sim_port/data/aeonic_gacha.json'),encoding='utf-8'))
here=os.getcwd(); os.chdir('../..'); import rating; os.chdir(here)
con=sqlite3.connect('file:'+released.path('data/sxs.db')+'?mode=ro',uri=True); L={x:json.loads(a)[0] for x,a in con.execute('select ClassId,LevelPropTypes from TbTreasureInfo') if json.loads(a)}
BS=['BaseAttack','BaseDefence','BaseMaxHp','BaseSpeed']
def pw(x,i,k):
    r=A[str(x)]; j=max(i,r['region']%99); s=[re.search(r'\+[\d.,]+%?',y).group(0)[1:] for y in re.split(r', (?=[A-Za-z])',page['relics'][str(x)]['s'][j])]; f=lambda y:float(y.replace(',','').rstrip('%'))
    a=L[x]; w,ref,_=rating.CFG[a][:3]; v=f(s[0])*MUL[k]
    if not ref: m=w*v
    elif len(ref)==1: m=v/100*w*rating.CFG[ref[0]][0]*C['eff'][i][0][BS.index('Base'+re.sub('^Base|Rate$|Percent$','',a))] if s[0].endswith('%') else w*v
    else: m=v/100*w*C['base'][i][0]
    return m+f(s[1])*MUE[k]
cost={q:C['cost'][n] for n,q in enumerate(Q)}
def sim(pool,i,S,N,badge,rng,dupf):
    ids=pool['relic_ids']; by={q:[x for x in ids if A[str(x)]['quality']==q] for q in Q}; T={x:[pw(x,i,k) for k in range(6)] for x in ids}
    sh=dict.fromkeys(ids,0); pr=G['badge_probs'][badge]; ev=[('T',q,p) for q,p in pr['Treasure'].items()]+[('P',q,p) for q,p in pr['TreasurePiece'].items()]
    def val(x):
        c=cost[A[str(x)]['quality']]; k=sum(sh[x]>=z for z in c)-1; return T[x][k] if k>=0 else 0
    tot=[0]; own=0
    for _ in range(N):
        t,q,_p=rng.choices(ev,[e[2] for e in ev])[0]; x=rng.choice(by[q]); b=val(x); c=cost[q]
        sh[x]+= c[0]*(1 if sh[x]<c[0] else dupf) if t=='T' else S
        tot.append(tot[-1]+val(x)-b)
    return tot
isl=['Verdantglade','Cinder Ridge','Aqualis','Loong Haven A','Loong Haven B']
for S in (1,5,10):
  for i,ps in ((1,(0,1)),(3,(0,1,2,3,4))):
    print('shards per hit',S,'| standing on',['','Cinder','','Loong'][i])
    for p in ps:
        rng=random.Random(p); t=[sim(G['pools'][p],i,S,700,'PurpleTreasure',rng,1) for _ in range(150)]
        print('  ',isl[p].ljust(14),'Power per pull after n pulls:',{n:round(st.mean(x[n+50]-x[n] for x in t)/50) for n in (0,50,100,200,300,450,650)})
