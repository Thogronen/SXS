"""Build notes\\relic_tracker.html (offline relic/set checklist) from notes\\relics_all.csv and relic_suits.csv."""
import csv, json
R = {x['id']: x for x in csv.DictReader(open('notes/relics_all.csv', encoding='utf-8'))}
S = list(csv.DictReader(open('notes/relic_suits.csv', encoding='utf-8')))
sets = [{'id': s['suit_id'], 'name': s['name'], 'q': s['quality'], 'el': s['element'],
         'b': [s['collected_bonus'], s['three_star_bonus'], s['max_star_bonus']],
         'r': [{'id': i, 'name': R[i]['name'] if i in R else i, 'stat': R[i]['level_prop'] if i in R else '',
                'pools': R[i].get('pools', '') if i in R else ''} for i in s['relics'].split()]} for s in S]
HTML = r'''<!DOCTYPE html><html><head><meta charset="utf-8"><title>Relic sets</title><style>
body{font:14px system-ui,sans-serif;margin:16px;background:#16181d;color:#e6e6e6}
#top{position:sticky;top:0;background:#16181d;padding:8px 0}
select,input,button{background:#23262e;color:#e6e6e6;border:1px solid #444;border-radius:4px;padding:4px 8px}
#list{display:grid;grid-template-columns:repeat(auto-fill,minmax(420px,1fr));gap:10px}
.set{border:1px solid #333;border-radius:6px;padding:8px 10px}.set h3{margin:0 0 4px;font-size:15px}
.row{display:flex;gap:8px;align-items:center;margin:2px 0}.row span{flex:1}
small{color:#9aa}.b{color:#9aa}.b.on{color:#7ddc8a}.Gold{color:#f3c94d}.Orange{color:#f08c3a}.Purple{color:#c08cf0}.Blue{color:#6fb4f5}
</style></head><body><div id="top">
Element <select id="el"></select> Rarity <select id="q"></select>
<select id="st"><option value="">All sets</option><option value="p">Started, not complete</option><option value="m">Not complete</option></select>
<input id="s" placeholder="Search relic or set">
<button id="ex">Back up</button> <button id="im">Restore</button> <small id="sum"></small></div><div id="list"></div>
<script>
const SETS=__DATA__, KEY='sxsRelics';
let own={},store=true;
try{own=JSON.parse(localStorage.getItem(KEY)||'{}')}catch(e){store=false}
function save(){try{localStorage.setItem(KEY,JSON.stringify(own))}catch(e){}}   // id -> "" not owned, 1 owned, 3 three star, 9 max star
const $=id=>document.getElementById(id);
const NAMES={DmgAddPercent:'DMG Boost',DmgReducePercent:'DMG RES',CritRatePercent:'Crit Rate',CritAvoidPercent:'Crit RES',CritPowerPercent:'Crit DMG',BlockPercent:'Block Rate',BlockValuePercent:'Block Efficiency',BlockAvoidPercent:'Accuracy',CureAddPercent:'Healing Boost',BaseAttackPercent:'Base ATK',BaseDefencePercent:'Base DEF',BaseMaxHpPercent:'Base HP',BaseSpeedPercent:'Base SPD',Attack:'ATK',Defence:'DEF',MaxHp:'HP',Speed:'SPD',ElementMaster:'Elemental Mastery',ElementResistance:'Elemental RES',KongFuMaster:'Physical Mastery',KongFuResistance:'Physical RES'};
const nice=t=>t.replace(/^[A-Za-z]+/,w=>NAMES[w]||w.replace(/Percent/g,'').replace(/([a-z])([A-Z])/g,'$1 $2'));
for(const [id,k,label] of [['el','el','All'],['q','q','All']])$(id).innerHTML=`<option value="">${label}</option>`+[...new Set(SETS.map(s=>s[k]))].map(v=>`<option>${v}</option>`).join('');
function tiers(s){const v=s.r.map(r=>+(own[r.id]||0));return [v.every(x=>x>=1),v.every(x=>x>=3),v.every(x=>x>=9)]}
function draw(){
 const q=$('s').value.toLowerCase(),f=$('st').value;
 $('list').innerHTML=SETS.filter(s=>{const n=s.r.filter(r=>+own[r.id]).length;
  return(!$('el').value||s.el==$('el').value)&&(!$('q').value||s.q==$('q').value)&&(!f||(f=='p'?n>0&&n<s.r.length:n<s.r.length))
  &&(!q||(s.name+s.r.map(r=>r.name).join(' ')).toLowerCase().includes(q))}).map(s=>{const t=tiers(s),n=s.r.filter(r=>+own[r.id]).length;
  return `<div class="set"><h3 class="${s.q}">${s.name} <small>${s.q} ${s.el}, ${n}/${s.r.length}</small></h3>`+s.r.map(r=>`<div class="row"><span>${r.name} <small>${nice(r.stat)}</small></span><select data-id="${r.id}">`+
  [['','Missing'],['1','Owned'],['3','3 star+'],['9','Max star']].map(o=>`<option value="${o[0]}" ${String(own[r.id]||'')==o[0]?'selected':''}>${o[1]}</option>`).join('')+'</select></div>').join('')+
  ['All owned','All 3 star','All max star'].map((l,i)=>`<div class="b ${t[i]?'on':''}">${l}: ${nice(s.b[i])}</div>`).join('')+'</div>'}).join('');
 $('sum').textContent=Object.values(own).filter(Boolean).length+' relics owned, '+SETS.filter(s=>tiers(s)[0]).length+' sets complete'+(store?'':' (this viewer cannot save, open the file in your own browser)');
}
$('list').onchange=e=>{own[e.target.dataset.id]=e.target.value;save();draw()};
for(const i of ['el','q','st','s'])$(i).oninput=draw;
$('ex').onclick=()=>prompt('Copy this and keep it:',JSON.stringify(own));
$('im').onclick=()=>{const t=prompt('Paste a backup:');if(!t)return;try{own=JSON.parse(t);save();draw()}catch(e){alert('Not a valid backup')}};
draw();
</script></body></html>'''
open('notes/relic_tracker.html', 'w', encoding='utf-8').write(HTML.replace('__DATA__', json.dumps(sets)))
print(len(sets), 'sets')
