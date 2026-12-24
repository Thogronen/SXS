// character frames for the summon: one trimmed sheet + index. Offsets are from the character's feet, in the game's UI units * SC.
import fs from 'fs'; import {rig,parts,draw,tex,pose} from './r.mjs'; import {createCanvas} from '@napi-rs/canvas';
const SC=.9,FPS=30,P=['lianxu_01','lianxu_02','lianxu_03','lianxu_04','06'];
const r=rig(P.map(p=>`home-pugilism_${p}.bytes`),['default','faceShape_M_01','eye_M_01','brow_M_01','hair_M_01','body_0_M_01']); const T=await tex(JSON.parse(fs.readFileSync('pages.json')));
const A={idle:['home/pugilism_07',15],p1:['home/pugilism_lianxu_01',FPS],p2:['home/pugilism_lianxu_02',FPS],p3:['home/pugilism_lianxu_03',FPS],p4:['home/pugilism_lianxu_04',FPS],ten:['home/pugilism_06',FPS]};
const W=900,H=760,OX=400,OY=640,fr=[]; const c=createCanvas(W,H),x=c.getContext('2d');
for(const n in A){const [a,f]=A[n],d=r.d.findAnimation(a).duration,N=Math.round(d*f); for(let i=0;i<N;i++){x.setTransform(1,0,0,1,0,0);x.clearRect(0,0,W,H);pose(r.sk,r.d,a,Math.min(d,i/f),false);draw(x,parts(r.sk),T,OX,OY,SC);
 const q=x.getImageData(0,0,W,H).data;let a0=W,b0=H,a1=0,b1=0;for(let y=0;y<H;y++)for(let X=0;X<W;X++)if(q[(y*W+X)*4+3]>8){if(X<a0)a0=X;if(X>a1)a1=X;if(y<b0)b0=y;if(y>b1)b1=y} if(a0<=1||b0<=1||a1>=W-2||b1>=H-2)console.log('EDGE',n,i,a0,b0,a1,b1);
 const w=a1-a0+3,h=b1-b0+3,k=createCanvas(w,h);k.getContext('2d').drawImage(c,a0-1,b0-1,w,h,0,0,w,h);fr.push({n,i,k,w,h,ox:a0-1-OX,oy:b0-1-OY})}}
const MW=4096;let X=0,Y=0,R=0;for(const f of [...fr].sort((a,b)=>b.h-a.h)){if(X+f.w>MW){X=0;Y+=R;R=0}f.x=X;f.y=Y;X+=f.w;R=Math.max(R,f.h)}
const s=createCanvas(MW,Y+R),sx=s.getContext('2d');const idx={};for(const f of fr){sx.drawImage(f.k,f.x,f.y);(idx[f.n]??=[]).push([f.x,f.y,f.w,f.h,f.ox,f.oy])}
fs.writeFileSync('hero.png',s.toBuffer('image/png'));fs.writeFileSync('hero.json',JSON.stringify({sc:SC,a:Object.fromEntries(Object.entries(idx).map(([n,f])=>[n,{fps:A[n][1],f}]))}));console.log(fr.length,MW,Y+R);
