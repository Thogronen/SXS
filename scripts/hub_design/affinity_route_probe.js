const fs=require('fs');const D=JSON.parse(fs.readFileSync('people_data.json'));const src=fs.readFileSync('people_core.js','utf8');
const N=['Verdantglade','Cinder Ridge','Aqualis','Loong Haven','Aethyris','Harpadia','Ignis','Aeperis'],DAYS=[3,8,35,67,101,101,101,101];
new Function('D','N','DAYS',src+`
const G=['Flowers','Books','Valuables','Daily'];
console.log('gift/first-percent levels:'); for(const c of [5000,5002,5008,5009,5015,5016]){const o=[];for(let l=1;l<=100;l++){const a=CUM[c][l-1],b=CUM[c][l];for(let k=4;k<14;k++)if(b[k]!==a[k])o.push(l+':'+KEYN[k]+'+'+(b[k]-a[k])/100);}console.log(c,o.join(' '));}
console.log('Base ATK people:',Object.values(C0).filter(p=>[5000,5002,5008].includes(p.cv)).map(p=>p.n+' '+N[p.m]+' '+G[p.g]).join(', '));
const V=(i,cls,s,SH)=>{const w=D.worth[cls],t=D.base[i];let v=0;for(let k=0;k<4;k++)v+=10*w[k]*Math.log(1+s[k]/t[k]+SH*s[k+4]/1e4);for(let k=8;k<14;k++)v+=20*w[k-4]*s[k]/1e4;return v;};
const tot=lv=>{const s=Array(14).fill(0);for(const i in lv){const c=CUM[C0[i].cv][lv[i]];for(let k=0;k<14;k++)s[k]+=c[k];}return s;};
function run(cls,inc,mode,SH,end){let lv={},spent={},bank=0,res=[],log=[];const last=end??7;let day=0;
 for(let i=0;i<=last;i++){for(const p of Object.values(C0))if(p.m===i&&p.sp<2)lv[p.id]=0;const st={...lv};
  for(let d=0;d<DAYS[i];d++){bank+=inc;for(let g=0;g<50;g++){
    // weights: 'now' = this island only; 'plan' = every island still to come by its days
    const W=N.map((_,j)=>mode==='now'?(j===i?1:0):mode==='end'?(j===last?1:0):j<i||j>last?0:j===i?DAYS[i]-d:DAYS[j]);const S=tot(lv);const v0=N.map((_,j)=>W[j]?V(j,cls,S,SH):0);let b=null;
    for(const id in lv){const p=C0[id];for(let m=Math.floor(lv[id]/10)*10+10;m<=D.cap[i]&&m<=lv[id]+30;m+=10){const c=need(p,m)-need(p,lv[id]);const A=CUM[p.cv][lv[id]],B=CUM[p.cv][m],T=S.map((x,k)=>x+B[k]-A[k]);let g=0;for(let j=0;j<8;j++)if(W[j])g+=W[j]*(V(j,cls,T,SH)-v0[j]);const r=g/c;if(!b||r>b.r)b={id,m,c,r};}}
    if(!b||b.c>bank)break;bank-=b.c;lv[b.id]=b.m;}}
  res.push(+V(i,cls,tot(lv),SH).toFixed(1));log.push(N[i]+': '+Object.keys(lv).filter(x=>lv[x]!==(st[x]||0)).map(x=>C0[x].n+' '+(st[x]||0)+'→'+lv[x]).join(', '));}
 const avg=res.reduce((a,v,i)=>a+v*DAYS[i],0)/DAYS.slice(0,last+1).reduce((a,b)=>a+b,0);return{res,avg:avg.toFixed(1),log};}

function rule(cls,inc,SH,stops){let lv={},bank=0,res=[],log=[];const B=[5000,5002,5008];
 for(let i=0;i<8;i++){for(const p of Object.values(C0))if(p.m===i&&p.sp<2)lv[p.id]=0;const st={...lv};bank+=inc*DAYS[i];
  outer:for(const [who,to] of stops){const T=Math.min(to,D.cap[i]);for(const id of Object.keys(lv).sort((x,y)=>B.includes(C0[y].cv)-B.includes(C0[x].cv))){const p=C0[id];if(who==='B'&&!B.includes(p.cv))continue;if(lv[id]>=T)continue;const c=need(p,T)-need(p,lv[id]);if(c>bank)break outer;bank-=c;lv[id]=T;}}
  res.push(+V(i,cls,tot(lv),SH).toFixed(1));log.push(N[i]+': '+Object.keys(lv).filter(x=>lv[x]!==(st[x]||0)).map(x=>C0[x].n+' '+(st[x]||0)+'>'+lv[x]).join(', '));}
 return{res,log,avg:(res.reduce((a,v,i)=>a+v*DAYS[i],0)/DAYS.reduce((a,b)=>a+b,0)).toFixed(1)};}
const R=[['B',10],['A',20],['B',40],['B',70],['A',40],['B',100],['A',70],['A',100]],R2=[['B',20],['B',40],['A',20],['B',70],['A',40],['B',100],['A',70]];
for(const cls of [0,1,2,3])for(const inc of [600,2000,5000]){const p=run(cls,inc,'plan',SHARE),q=run(cls,inc,'now',SHARE),r=rule(cls,inc,SHARE,R),r2=rule(cls,inc,SHARE,R2);console.log(cls,inc,'replan now',q.avg,q.res[7],'| ahead',p.avg,p.res[7],'| fixed list everyone20 first',r.avg,r.res[7],'| focus40 first',r2.avg,r2.res[7]);}
for(const SH of [.15,.45])for(const c of [0,2]){const p=run(c,2000,'plan',SH),r=rule(c,2000,SH,R),r2=rule(c,2000,SH,R2);console.log('share',SH,c,p.avg,p.res[7],r.avg,r.res[7],r2.avg,r2.res[7]);}
for(const x of rule(0,2000,SHARE,R2).log)console.log(x);
`.replace(/KEYN/g,"['','','','','BATK','BHP','BDEF','BSPD','Dmg','Red','Crit','CRes','Blk','Prc']"))(D,N,DAYS);
