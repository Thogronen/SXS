import fs from 'fs'; import {rig,parts,draw,tex,pose} from './r.mjs'; import {createCanvas} from '@napi-rs/canvas';
const base=['default','faceShape_M_01','eye_M_01','brow_M_01','hair_M_01','ethnicity_M_01']; const bodies=['body_100_M_01','body_200_M_01','body_0_M_01','body_0_M_002','body_0_M_003','body_0_M_010'];
const all=[]; const R=bodies.map(b=>{const r=rig([], [...base,b]); pose(r.sk,r.d,'home/idle_01',0,false); const p=parts(r.sk); all.push(...p.map(x=>x.page)); return p});
fs.writeFileSync('pages.json',JSON.stringify([...new Set(all)])); if(process.argv[2]==='p'){console.log([...new Set(all)].join(' ')); console.log(R[0].map(p=>p.slot+'='+p.att).join('\n').slice(0,3500))}
else { const T=await tex(new Set(all)); const c=createCanvas(1500,420),x=c.getContext('2d'); x.fillStyle='#7ab';x.fillRect(0,0,1500,420); R.forEach((p,i)=>draw(x,p,T,125+i*250,390,.55)); fs.writeFileSync('o.png',c.toBuffer('image/png')) }
