// What +10% of a stat (or +5 points of a rate) is worth to each class, on the fight engine. Averages many slightly different characters and foe strengths, so turn-count steps do not decide it.
import fs from "node:fs"; import os from "node:os"; import {Worker,isMainThread,parentPort,workerData} from "node:worker_threads";
import {buildModel,runFight} from "file:///C:/Github/SXS/sim_port/rules/engine_rules.mjs"; import {makeScore} from "file:///C:/Github/SXS/sim_port/rules/search_rules.mjs";
const rd=f=>JSON.parse(fs.readFileSync(f,"utf8")), S="C:/Users/Thomas/AppData/Local/Temp/claude/s/716218162786/scratchpad/";
const G={crucible:["ev: 7002"],starfrost:["ev: 21153"],conquest:["ev: 4101","ev: 4102","ev: 4103","ev: 4104"],tyrant:["ev: 4800"],invasion:["ev: 4801","ev: 4805","ev: 4806","ev: 4807"]};
const T={ATK:["Attack",159*1.025,1],bATK:["Attack",1+.1025*1880/6630],HP:["MaxHp",797*1.025,1],bHP:["MaxHp",1+.1025*1880/6630],DEF:["Defence",159*1.025,1],bDEF:["Defence",1+.1025*1880/6630],SPD:["Speed",127*1.025,1],bSPD:["Speed",1+.1025*1880/6630],crit:["CritRatePercent",.041,1],critPow:["CritPowerPercent",.0615,1],block:["BlockPercent",.041,1],EM:["ElementMaster",159*1.025,1],ER:["ElementResistance",159*1.025,1],KM:["KongFuMaster",159*1.025,1],KR:["KongFuResistance",159*1.025,1],heal:["CureAddPercent",.082,1]};
if(!isMainThread){const {sim,rules}=workerData,sc0={};parentPort.on("message",j=>{
 let x=j.seed*7919+13;const r=()=>(x=(x*48271)%2147483647)/2147483647; const res={};for(const t in T)res[t]=[];let died=0,n=0;
 for(let c=0;c<j.N;c++){const jit=[r(),r(),r(),r()].map(v=>.88+.24*v),hard=.8+1.4*r(),set=j.sets[c%j.sets.length];
  const run=(t)=>{const d=structuredClone(sim),P=d.player.stats,el=["Wind","Water","Fire","Light","Dark"];for(const k of["DamageAdd","DamageReduce"]){const m=el.reduce((a,e)=>a+P[e+k],0)/5;for(const e of el)P[e+k]=m}P.KongFuMaster=P.ElementMaster;
   for(const[k,v]of Object.entries(j.mul))P[k]*=v;for(const[k,v]of Object.entries(j.add))P[k]=(P[k]||0)+v;["Attack","MaxHp","Defence","Speed"].forEach((k,i)=>P[k]*=jit[i]);
   if(t){const[k,v,a]=T[t];P[k]=a?(P[k]||0)+v:P[k]*v}
   for(const s of G[j.g])for(const k of d.stages[s].kinds){for(const[a,v]of Object.entries(j.mon))k.stats[a]*=v;k.stats.Attack*=hard;k.stats.MaxHp*=hard}
   const M=buildModel(d,rules,{arena:false}),sc=makeScore(M,{kind:"damage"});let s=0;for(const st of G[j.g])for(let k=0;k<3;k++){const f=runFight(M,set[0],set[1],st,200+k,12);if(!t){n++;died+=f[3]<=0}s+=Math.log(Math.max(sc(f),1e-9))}return s/G[j.g].length/3};
  const b=run();if(c===0&&j.seed===1&&j.g==="boss"){const P=sim.player.stats;console.log("BASE",j.key,P.ElementMaster*(j.mul.ElementMaster||1),P.ElementResistance*(j.mul.ElementResistance||1),P.Attack*(j.mul.Attack||1),P.CureAddPercent,JSON.stringify(Object.keys(j.mul)))}for(const t in T)res[t].push(run(t)-b)}
 parentPort.postMessage({key:j.key,g:j.g,res,died:died/n})})}
else{const J=rd(S+"cru/jobs.json"),sets=rd("C:/Github/SXS/scripts/hub_design/sets.json").sets,sim=rd(S+"ev/sxs_sim_scen.json"),rules=rd(S+"ev/rules_surv.json");const N=+process.argv[2]||4,jobs=[];
 for(const i of (process.argv[3]||"1").split(","))for(const j of J.jobs.filter(x=>x.key===i+"|Shushi"))for(const g in G)for(let s=1;s<=6;s++)jobs.push({...j,g,seed:s,N,sets:["boss","packs"].map(q=>sets[`${j.key}|${q}`].map(a=>a.map(String)))});
 const out=[],t0=Date.now();await Promise.all([...Array(Math.min(jobs.length,os.cpus().length-4))].map(()=>new Promise((ok,no)=>{const w=new Worker(new URL(import.meta.url),{workerData:{sim,rules}});const nx=()=>{const j=jobs.shift();if(!j){w.terminate();return ok()}w.postMessage(j)};w.on("message",r=>{out.push(r);nx()});w.on("error",no);nx()})));
 const A={};for(const o of out){const k=o.key+"|"+o.g,a=A[k]??={died:[],res:{}};a.died.push(o.died);for(const t in o.res)(a.res[t]??=[]).push(...o.res[t])}
 const m=a=>a.reduce((x,y)=>x+y,0)/a.length,R={};for(const k of Object.keys(A).sort()){R[k]={died:+m(A[k].died).toFixed(2)};for(const t in T){const a=A[k].res[t],q=m(a);R[k][t]=[+(100*(Math.exp(q)-1)).toFixed(1),+(100*Math.sqrt(m(a.map(v=>(v-q)**2))/a.length)).toFixed(1)]}console.log(k.padEnd(18),"dies",R[k].died,Object.keys(T).map(t=>t+" "+R[k][t].join("±")).join("  "))}
 fs.writeFileSync(S+"ev/ev_line.json",JSON.stringify(R));console.log((Date.now()-t0)/1000,"s")}
