import fs from 'fs'; import {rig,parts,draw,tex,pose} from './r.mjs'; import {createCanvas,loadImage} from '@napi-rs/canvas';
const M=['home-pugilism_lianxu_01.bytes','home-pugilism_lianxu_02.bytes','home-pugilism_lianxu_03.bytes','home-pugilism_lianxu_04.bytes','home-pugilism_06.bytes'];
const r=rig(M,['default','faceShape_M_01','eye_M_01','brow_M_01','hair_M_01','body_0_M_01']); const T=await tex(JSON.parse(fs.readFileSync('pages.json')));
for(const a of r.d.animations) console.log(a.name,a.duration);
const bg=await loadImage('raw/sc/ImgBg_PetsDrawCards.png'); const c=createCanvas(1016,1344),x=c.getContext('2d'); x.drawImage(bg,0,0);
const k=1/1.512, X=u=>508+u*k, Y=u=>672-u*k-0.7;
pose(r.sk,r.d,process.argv[2]||'home/pugilism_07',+(process.argv[3]||0),false);
let bb=[1e9,1e9,-1e9,-1e9]; for(const p of parts(r.sk)) for(let i=0;i<p.v.length;i+=2){bb[0]=Math.min(bb[0],p.v[i]);bb[2]=Math.max(bb[2],p.v[i]);bb[1]=Math.min(bb[1],p.v[i+1]);bb[3]=Math.max(bb[3],p.v[i+1])} console.log('bb',bb);
draw(x,parts(r.sk),T,X(-99),Y(-97.2),k*(+(process.argv[4]||1)));
const S=[[-332,-146.9],[-184.4+1.56,-28-242.8],[-50,-18-322.4],[178,-198.4],[331.4,-225.4],[390,-395.2],[-397,-380.6],[-252.8,-421.9],[217.2,-418.9],[57.9,-431.2]];
S.forEach(([a,b],i)=>{x.fillStyle='rgba(80,140,255,.7)';x.beginPath();x.arc(X(a),Y(b),35,0,7);x.fill();x.fillStyle='#fff';x.font='24px sans-serif';x.fillText(i,X(a)-6,Y(b)+8)});
for(const [a,b] of [[128,58],[104,181],[120,27]]){x.fillStyle='red';x.beginPath();x.arc(X(a),Y(b),7,0,7);x.fill()}
fs.writeFileSync('size.jpg',c.toBuffer('image/jpeg',88));
