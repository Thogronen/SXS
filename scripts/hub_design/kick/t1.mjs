import fs from 'fs'; import * as S from '@esotericsoftware/spine-core';
export function so(){ // string table: find the array whose count matches
  const b=fs.readFileSync('raw/split_so.bin'); let best=null;
  for(let o=0;o<400;o+=4){ let i=o; const n=b.readInt32LE(i); if(n<100||n>200000)continue; i+=4; const a=[]; let ok=true; for(let k=0;k<n;k++){ if(i+4>b.length){ok=false;break} const L=b.readInt32LE(i); i+=4; if(L<0||L>300||i+L>b.length){ok=false;break} a.push(b.toString('utf8',i,i+L)); i+=(L+3)&~3 } if(ok&&(!best||a.length>best.length)) best=a }
  return best }
export function load(anims){
  const atlas=new S.TextureAtlas(fs.readFileSync('raw/character_Male_1.atlas.txt','utf8').replace(/^\ufeff/,''));
  const bin=new S.SkeletonBinary(new S.AtlasAttachmentLoader(atlas)); const d=bin.readSkeletonData(new Uint8Array(fs.readFileSync('raw/character_Male_1.skel.bytes')));
  const st=so(); 
  for(const f of anims){ const u=new Uint8Array(fs.readFileSync('raw/'+f)); const inp=new S.BinaryInput(u,st); const n=inp.readString(); d.animations.push(bin.readAnimation(inp,n,d)); }
  return {atlas,d,st} }
if(process.argv[1].endsWith('t1.mjs')){ const st=so(); console.log(st&&st.length,st&&st.slice(0,5));
 const {atlas,d}=load(['home-kick_01.bytes']); console.log(d.version,d.bones.length,d.slots.length,d.skins.length,atlas.pages.length,d.animations.map(a=>[a.name,a.duration,a.timelines.length]),d.ikConstraints.length,d.physicsConstraints.length,d.events.map(e=>e.name).slice(0,20));
 console.log(d.skins.map(s=>s.name).filter(n=>!/^body_0/.test(n)).join(' ')) }
