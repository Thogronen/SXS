// What the 2 and the 4 pieces of each gear set are worth to each class on Aqualis, per fight, on a copy of the rules engine with one line more (Repulsion: less damage only while shielded).
// The 4-piece effects are the game's own numbers (TbEntityProp 60001, 60182, 60191, 60371, 60380). node set_worth.mjs <copy folder> <N> -> set_worth.json; stat lines for the Crucible bosses too
import fs from "node:fs"; import os from "node:os"; import {Worker,isMainThread,parentPort,workerData} from "node:worker_threads";
const W=process.argv[2]||workerData.W, {buildModel,runFight}=await import("file:///"+W+"/engine_rules.mjs"), {makeScore}=await import("file:///"+W+"/search_rules.mjs"), rd=f=>JSON.parse(fs.readFileSync(f,"utf8")), v=x=>({v:x});
const G={boss:["Golem","boss: Sylvanwolf Chieftain","boss: Spider Queen","boss: Chaos Hound","boss: Yamata no Orochi"],packs:["farm wolves","farm rider pack","slime boss pack","pack: Rockwolf pair","pack: Feywolf riders"],
 cru0:["ev: 7000"],cru1:["ev: 7001"],cru2:["ev: 7002"],starfrost:["ev: 21153"],conquest:["ev: 4101","ev: 4102","ev: 4103","ev: 4104"],tyrant:["ev: 4800"],invasion:["ev: 4801","ev: 4805","ev: 4806","ev: 4807"]}, EV=g=>g!=="boss"&&g!=="packs";
// 20% of the base stat as a share of the whole stat at this island (gear page example): ATK .17, HP .25, DEF .25, SPD .2
const bA=["Attack",1+.2*.17],bH=["MaxHp",1.05],bD=["Defence",1.05],bS=["Speed",1.04],S2={1:[bA,bD],2:[bH,bS],3:[["DmgAddPercent",.04,1],bA],4:[["CritRatePercent",.08,1],bA],5:[["CritRatePercent",.08,1],["CritPowerPercent",.12,1]]};
const hit=(f,el)=>({factor:v(f),fixed:v(f),rank_curve:0,el:v(el),by_def:v(false)});
const K4={1:{kit:[{op:"red",sh:1,add:v(.18),flat:v(0)}]},2:{kit:[{op:"start_shield",id:60191,hp:v(.095),fixed:v(.01)}]},3:{modifiers:[{op:"mult_per_status",per:v(.22),rank_curve:0,max:v(1),statuses:["control"]}]},
 4:{kit:[{op:"counter",when:"hurt",chance:v(.15),near:v(0),every:0,area:"me",r:2,hit:hit(.198,"Fire")}]},5:{kit:[{op:"on",ev:"enter",moving:true,r:3,p:v(.34),do:[{k:"hit",hit:hit(.5077,"Wind")}]}]}};
const L={ATK:[["Attack",1.0287]],HP:[["MaxHp",1.0287]],bDEF:[["Defence",1.029]],bSPD:[["Speed",1.029]],crit:[["CritRatePercent",.041,1]],critPow:[["CritPowerPercent",.0615,1]],block:[["BlockPercent",.041,1]],EM:[["ElementMaster",163,1]],ER:[["ElementResistance",163,1]],KR:[["KongFuResistance",163,1]]};
if(!isMainThread){const DS=workerData.DS;parentPort.on("message",j=>{const {sim,rules}=DS[EV(j.g)?1:0];
 let x=j.seed*7919+13;const r=()=>(x=(x*48271)%2147483647)/2147483647,res={},cn=[0,0];
 for(let c=0;c<j.N;c++){const jit=[r(),r(),r(),r()].map(q=>.88+.24*q),hard=.8+1.4*r(),set=j.sets[c%j.sets.length];
  const run=(mods,four)=>{const d=structuredClone(sim),P=d.player.stats,el=["Wind","Water","Fire","Light","Dark"];for(const k of["DamageAdd","DamageReduce"]){const m=el.reduce((a,e)=>a+P[e+k],0)/5;for(const e of el)P[e+k]=m}P.KongFuMaster=P.ElementMaster;
   for(const[k,q]of Object.entries(j.mul))P[k]*=q;for(const[k,q]of Object.entries(j.add))P[k]=(P[k]||0)+q;["Attack","MaxHp","Defence","Speed"].forEach((k,i)=>P[k]*=jit[i]);
   for(const[k,q,a]of mods||[])P[k]=a?(P[k]||0)+q:P[k]*q;
   for(const s of G[j.g])for(const k of d.stages[s].kinds){for(const[a,q]of Object.entries(j.mon))k.stats[a]*=q;k.stats.Attack*=hard;k.stats.MaxHp*=hard}
   const M=buildModel(d,rules,{arena:false}),sc=makeScore(M,EV(j.g)?{kind:"damage"}:{kind:"survival",death_penalty:.5});let s=0;for(const st of G[j.g])for(let k=0;k<3;k++){const f=runFight(M,set[0],four?[...set[1],"9900"+four]:set[1],st,200+k,12);s+=Math.log(Math.max(sc(f),1e-9))}return s/G[j.g].length/3};
  const b=run(),put=(k,q)=>(res[k]??=[]).push(q-b);for(const s in S2){put("2|"+s,run(S2[s]));put("4|"+s,run(S2[s],s))}if(j.lines)for(const t in L)put(t,run(L[t]))}
 parentPort.postMessage({key:j.key,g:j.g,res})})}
else{const N=+process.argv[3]||2,seeds=+process.argv[4]||6,J=rd(W+"/../cru/jobs.json"),sets=rd("C:/Github/SXS/scripts/hub_design/sets.json").sets,DS=[["C:/Github/SXS/sim_port/data/sxs_sim_scen.json",W+"/main/rules_surv.json"],[W+"/ev/sxs_sim_scen.json",W+"/ev/rules_surv.json"]].map(([a,b])=>({sim:rd(a),rules:rd(b)}));
 for(const {rules} of DS)for(const k in K4)rules.charms["9900"+k]={id:+("9900"+k),name:"set "+k,kind:"passive",rank:v(1),order:v(90),stat:null,stat_mods:rules.charms["10512"].stat_mods?[]:rules.charms["10512"].stat_mods,triggers:[],modifiers:[],kit:[],...K4[k]};
 const jobs=[];for(let s=1;s<=seeds;s++)for(const j of J.jobs.filter(x=>x.key.startsWith("2|")))for(const g in G)jobs.push({...j,g,seed:s,N,lines:j.key==="2|Shushi"&&g.startsWith("cru"),sets:["boss","packs"].map(q=>sets[`${j.key}|${q}`].map(a=>a.map(String)))});
 const out=[],t0=Date.now();await Promise.all([...Array(11)].map(()=>new Promise((ok,no)=>{const w=new Worker(new URL(import.meta.url),{workerData:{W,DS}});const nx=()=>{const j=jobs.shift();if(!j){w.terminate();return ok()}w.postMessage(j)};w.on("message",r=>{out.push(r);nx()});w.on("error",no);nx()})));
 const A={};for(const o of out){const a=A[o.key+"|"+o.g]??={};for(const t in o.res)(a[t]??=[]).push(...o.res[t])}
 const m=a=>a.reduce((x,y)=>x+y,0)/a.length,R={};for(const k of Object.keys(A).sort()){R[k]={};for(const t in A[k]){const a=A[k][t],q=m(a);R[k][t]=[+(100*(Math.exp(q)-1)).toFixed(1),+(100*Math.sqrt(m(a.map(z=>(z-q)**2))/a.length)).toFixed(1)]}console.log(k.padEnd(20),Object.keys(R[k]).map(t=>t+" "+R[k][t].join("±")).join("  "))}
 fs.writeFileSync(W+"/set_worth.json",JSON.stringify(R));console.log((Date.now()-t0)/1000,"s")}
