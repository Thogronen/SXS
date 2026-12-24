import fs from 'fs'; import {rig,parts,draw,tex,pose} from './r.mjs'; import {createCanvas,loadImage} from '@napi-rs/canvas';
import * as S from '@esotericsoftware/spine-core';
const W=760,H=875,FPS=30,END=7.6; const M=['home-kick_01.bytes','home-pugilism_06.bytes'];
const r=rig(M,['default','faceShape_M_01','eye_M_01','brow_M_01','hair_M_01','body_0_M_01']); const T=await tex(JSON.parse(fs.readFileSync('pages.json')));
const bg=await loadImage('raw/bg.png'),tree=await loadImage('raw/tree.png'); const O=async n=>loadImage('raw/orb/'+n+'.png'); const ic=async p=>loadImage('C:/Github/SXS/data/icons/'+p+'.png');
const C={b:{glow:'#3d7fd6',dark:'#0d61a8',ring:'#8fb4ff',core:await O('Fx_GuangYun_21'),dot:await O('Fx_GuangDian_87_C')},p:{glow:'#a35ff5',dark:'#4d0da8',ring:'#caa0ff',core:await O('Fx_GuangYun_22'),dot:await O('Fx_GuangDian_87')},o:{glow:'#ffbf4d',dark:'#a8610d',ring:'#ffdc90',core:await O('Fx_GuangYun_20_3'),dot:await O('Fx_GuangDian_87_C_2')}};
const tint=(im,c)=>{const k=createCanvas(im.width,im.height),x=k.getContext('2d');x.drawImage(im,0,0);x.globalCompositeOperation='source-in';x.fillStyle=c;x.fillRect(0,0,k.width,k.height);return k};
const glow=await O('Fx_Glow_0001'),bub=await O('Fx_GuangQuan_0002'),r1=await O('Fx_GuangQuan_139'),r2=await O('Fx_GuangQuan_51'),star=await O('Fx_GuangQuan_0006');
for(const k in C){const c=C[k];c.g=tint(glow,c.glow);c.bub=tint(bub,c.ring);c.r1=tint(r1,c.ring);c.r2=tint(r2,c.ring);c.star=tint(star,c.ring)}
const IC={rare:await ic('items/1540'),epic:await ic('items/1541'),shard:await ic('items/1700'),cry:await ic('items/25'),pet:await ic('companions/pets/1604'),pete:await ic('companions/pets/1600')};
// kick: hits at .4 (from 0.5). combo from 3.2: hits at .32 .48 .80 .96
const K0=.5,K1=3.15,hits=[K0+.38,K1+.34,K1+.5,K1+.82,K1+1.0];
const orbs=[{t:hits[0]+.04,c:'b',x:430,y:690,i:'rare'}];
const cs=['b','p','b','b','o','b','p','b','b','p'],it=['rare','epic','rare','rare','pet','rare','shard','rare','rare','pete'];
const px=[345,390,435,480,525,570,615,660,705,300],py=[655,712,655,712,655,712,655,712,655,712]; cs.forEach((c,k)=>orbs.push({t:hits[1+(k>>1>3?3:k>>1)]+.05+(k%2)*.12+(k>7?.14:0),c,x:px[k],y:py[k],i:it[k]}));
orbs.forEach((o,k)=>{o.x0=o.x*.55+190+((k*53)%60-30); o.y0=300+(k*37)%90; o.land=o.t+.55; o.open=k?5.45+(k-1)*.07+(o.c==='o'?.75:0):o.land+.55; o.off=k?1e9:2.95});
const idle=(sk,t)=>pose(r.sk,r.d,'home/pugilism_07',t%1,false);
const cv=createCanvas(W,H),x=cv.getContext('2d'); fs.rmSync('fr',{recursive:true,force:true}); fs.mkdirSync('fr');
const put=(im,cx,cy,s,a=1,rot=0,sy=1)=>{ if(a<=0||s<=0)return; x.save();x.globalAlpha=Math.min(1,a);x.translate(cx,cy);x.rotate(rot);x.scale(1,sy);x.drawImage(im,-s/2,-s/2,s,s);x.restore()};
const N=Math.round(END*FPS);
for(let f=0;f<N;f++){ const t=f/FPS; x.setTransform(1,0,0,1,0,0);x.globalAlpha=1;x.globalCompositeOperation='source-over'; x.drawImage(bg,0,0);
 // tree sways from its foot after each hit
 let sh=0; for(const h of hits){const d=t-h; if(d>=0&&d<.9)sh+=Math.sin(d*26)*Math.exp(-d*5)*(h===hits[4]?.03:.02)} const bx=300,by=628; x.save();x.transform(1,0,-sh,1,sh*by,0);x.drawImage(tree,-164,6);x.restore();
 x.fillStyle='rgba(30,50,20,.28)';x.beginPath();x.ellipse(163,664,46,9,0,0,7);x.fill();
 if(t>=K0&&t<K0+1)pose(r.sk,r.d,'home/kick_01',t-K0,false); else if(t>=K1&&t<K1+1.6)pose(r.sk,r.d,'home/pugilism_06',t-K1,false); else idle(r.sk,t);
 draw(x,parts(r.sk),T,160,664,.56);
 x.globalCompositeOperation='lighter'; for(const h of hits){const d=t-h;if(d>=0&&d<.22){put(star,262,566,70+d*500,1-d/.22,d*2);put(r2,262,566,40+d*600,1-d/.22)}} x.globalCompositeOperation='source-over';
 for(const o of [...orbs].sort((a,b)=>a.y-b.y)){ if(t<o.t||t>o.off)continue; const c=C[o.c]; const at=tt=>{const u=Math.min(1,(tt-o.t)/.55),e=u*u; let y=o.y0+(o.y-26-o.y0)*e; const d=tt-o.land; if(d>0&&d<.3)y-=Math.sin(d/.3*Math.PI)*22*(1-d); return [o.x0+(o.x-o.x0)*u,y]}; const [cx,cy]=at(t);
  if(t<o.open){ x.fillStyle='rgba(20,40,20,.22)'; const near=Math.min(1,(t-o.t)/.55);x.beginPath();x.ellipse(o.x,o.y+4,24*near,6*near,0,0,7);x.fill();
   x.globalCompositeOperation='lighter'; if(t<o.land+.1)for(let q=1;q<9;q++){const s=t-q*.02;if(s>o.t){const [a,b]=at(s);put(c.g,a,b,62-q*5,.35*(1-q/9))}}
   put(c.g,cx,cy,110,.4); x.globalCompositeOperation='source-over'; x.globalAlpha=.88;x.fillStyle=c.dark;x.beginPath();x.arc(cx,cy,21,0,7);x.fill();x.globalAlpha=1;put(c.g,cx,cy,54,.75); x.globalCompositeOperation='lighter'; put(c.bub,cx,cy,48,.9);put(c.core,cx,cy,50,.9,t*1.5);put(c.r1,cx,cy,58,.7,t*4);put(c.r2,cx,cy,52,.6,-t*3);
   const d=t-o.land;if(d>0&&d<.35)put(c.r2,o.x,o.y,50+d*300,1-d/.35,0,.35); x.globalCompositeOperation='source-over' }
  else { const d=t-o.open,p=Math.min(1,d/.22),big=o.c==='o'?1.45:o.c==='p'?1.1:1,s=(p<1?1.25*Math.sin(p*2.2)/Math.sin(2.2)*.9+.1*p:1)*48*big,fade=o.off<1e8?Math.min(1,(o.off-t)/.25):1; const y=o.y-28*big;
   x.globalCompositeOperation='lighter'; put(c.g,o.x,y,120*big,.55*fade); if(o.c!=='b')put(c.r1,o.x,y,100*big,.6*fade,t); if(d<.35){put(c.star,o.x,y,(60+d*520)*big,1-d/.35,.3);put(c.r2,o.x,y,(50+d*380)*big,1-d/.35)} x.globalCompositeOperation='source-over';
   const im=IC[o.i],k=s/Math.max(im.width,im.height)*1.05; x.save();x.globalAlpha=fade;x.drawImage(im,o.x-im.width*k/2,y-im.height*k/2,im.width*k,im.height*k);x.restore() } }
 fs.writeFileSync('fr/'+String(f).padStart(3,'0')+'.jpg',cv.toBuffer('image/jpeg',93)); }
console.log(N);
