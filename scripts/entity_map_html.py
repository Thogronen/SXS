r"""Build an interactive region map (single HTML file, no network) from regions.json and the unlock cell files.
Usage: python scripts\entity_map_html.py <data_dir> <work_cfg_dir> <out_html>
Shows the world maps (continent order), regions coloured by level, lines for adjacency, hover for rank/level/access/supply."""
import sys, os, json, base64, struct, zlib, collections, msgpack
D, W, out = sys.argv[1:4]
R = json.load(open(os.path.join(D, 'entities', 'regions.json'), encoding='utf-8'))
RQ = {}
fp = os.path.join(D, 'entities', 'region_requirements.json')
if os.path.exists(fp): RQ = json.load(open(fp, encoding='utf-8'))['regions']  # from scripts\region_requirements.py
MAPS = [10, 11, 12, 13, 16, 14, 17, 19, 21, 23, 42238, 42239]
sup = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0.0, '']))
for s in R['supply']:
    sup[(s['map'], s['region'])][s['kind']] = [s['n'], s['avg_base_be'], s['drops']]
def kindof(q, tag):
    # colour class for the 'opens by' view: 0 none/branch, 1 level only, 2 clear-previous-region, 3 story flag, 4 story and other
    if not q: return 0
    t = q['open_requirement']
    st = "story '" in t; pr = 'progress >=' in t
    if st and pr: return 4
    if st: return 3
    if pr: return 2
    if 'player level' in t: return 1
    return 0
def reqtext(q):
    if not q: return ''
    t = 'OPEN: ' + q['open_requirement'][:700] + '\n'
    if q['recommended_cr']: t += f"BEAT: recommended combat rating {q['recommended_cr']:,} (tiers {q['cr_tiers']}); fast-clear {(q['fast_clear_cr'] or 0):,}\n"
    t += f"progress points in region {q['progress_total']} ({q['progress_respawning']} from respawning public mobs/taps)\n"
    for k, lab in (('bosses', 'bosses'), ('gates', 'gates'), ('tasks', 'region tasks')):
        if q[k]: t += f"{lab}: {q[k][:300]}\n"
    return t
data = {}
for m in MAPS:
    regs = [r for r in R['regions'] if r['map'] == m]
    if not regs: continue
    f = os.path.join(W, 'unlock', f'{m}.g.bin')
    u = msgpack.Unpacker(raw=False, strict_map_key=False); u.feed(open(f, 'rb').read()); d = next(u)[1]
    cm = {}
    for reg, (inner, border) in d.items():
        for x, y in border: cm.setdefault((x, y), int(reg))
    for reg, (inner, border) in d.items():
        for x, y in inner: cm[(x, y)] = int(reg)
    xs = [k[0] for k in cm]; ys = [k[1] for k in cm]; x0, y0 = min(xs), min(ys); w, h = max(xs) - x0 + 1, max(ys) - y0 + 1
    ids = sorted({r['region'] for r in regs}); idx = {r: i + 1 for i, r in enumerate(ids)}
    arr = [0] * (w * h)
    for (x, y), r in cm.items(): arr[(y - y0) * w + (x - x0)] = idx.get(r, 0)
    info = {}
    for r in regs:
        s = sup.get((m, r['region']), {})
        info[idx[r['region']]] = dict(id=r['region'], nm=(RQ.get(f"{m}:{r['region']}") or {}).get('name', ''), nz=(RQ.get(f"{m}:{r['region']}") or {}).get('name_zh', ''), tag=r['tag'], lvl=r['level'], rank=r['subrank'], cond=r['access_cond'], acc=r['access'], adj=[idx[a] for a in r['adjacent'] if a in idx],
                                    cx=(r['cx'] - x0) if r['cx'] is not None else None, cy=(r['cy'] - y0) if r['cy'] is not None else None, cells=r['cells'],
                                    sup={k: v for k, v in s.items()}, req=reqtext(RQ.get(f"{m}:{r['region']}")), kind=kindof(RQ.get(f"{m}:{r['region']}"), r['tag']))
    data[m] = dict(name=regs[0]['map_name'], en=(json.load(open(os.path.join(D, 'entities', 'region_names.json'), encoding='utf-8')).get(str(m), {}) if os.path.exists(os.path.join(D, 'entities', 'region_names.json')) else {}).get('name_en', ''), w=w, h=h, grid=base64.b64encode(zlib.compress(struct.pack('<%dH' % len(arr), *arr), 9)).decode(), regions=info)
html = '''<!doctype html><meta charset=utf-8><title>SXS region map</title>
<style>body{font:13px system-ui;margin:8px;background:#111;color:#ddd}select,button{font:inherit}#wrap{display:flex;gap:10px}canvas{background:#000;image-rendering:pixelated;border:1px solid #444}
#side{width:340px}#tip{white-space:pre-wrap;font-family:ui-monospace,monospace;font-size:12px;background:#1b1b1b;padding:8px;min-height:200px}label{margin-right:10px}</style>
<div><select id=m></select> colour: <select id=cm><option value=lvl>region level (blue low, red high)</option><option value=kind>what opens it</option></select> <span id=lg></span> <label><input type=checkbox id=ed checked> adjacency</label><label><input type=checkbox id=lb checked> region ids</label><label><input type=checkbox id=nl> names</label> <span id=st></span></div>
<div id=wrap><canvas id=c></canvas><div id=side><div id=tip>hover a region</div></div></div>
<script>
const D=%s;const S=4;let cur,grid,rc;
const sel=document.getElementById('m');for(const k in D){const o=document.createElement('option');o.value=k;o.textContent=k+' '+D[k].name+(D[k].en?' / '+D[k].en:'');sel.appendChild(o)}
const cv=document.getElementById('c'),cx=cv.getContext('2d');
const KC=['#555','#2a8','#cc3','#e82','#d33'],KN=['no condition (branch / free)','level only','clear previous region','story flag','story + clear'];
function colr(r){if(document.getElementById('cm').value=='kind')return KC[r.kind||0];return col(r.lvl)}
function col(l){const t=Math.max(0,Math.min(1,(l-1)/(Math.max(...Object.values(cur.regions).map(r=>r.lvl))||1)));return `hsl(${240-240*t},65%%,${35+20*t}%%)`}
async function draw(){cur=D[sel.value];const bs=Uint8Array.from(atob(cur.grid),c=>c.charCodeAt(0));const buf=await new Response(new Blob([bs]).stream().pipeThrough(new DecompressionStream('deflate'))).arrayBuffer();const n=cur.w*cur.h;grid=new Uint16Array(buf);
 cv.width=cur.w*S;cv.height=cur.h*S;cx.clearRect(0,0,cv.width,cv.height);const cols={};for(const k in cur.regions)cols[k]=colr(cur.regions[k]);
 for(let y=0;y<cur.h;y++)for(let x=0;x<cur.w;x++){const g=grid[y*cur.w+x];if(g){cx.fillStyle=cols[g];cx.fillRect(x*S,y*S,S,S)}}
 for(const k in cur.regions){const r=cur.regions[k];if(r.tag=='Main'){}}
 if(document.getElementById('ed').checked){cx.strokeStyle='rgba(255,255,255,.35)';cx.lineWidth=1;for(const k in cur.regions){const r=cur.regions[k];if(r.cx==null)continue;for(const a of r.adj){const q=cur.regions[a];if(!q||q.cx==null||a<k)continue;cx.beginPath();cx.moveTo(r.cx*S,r.cy*S);cx.lineTo(q.cx*S,q.cy*S);cx.stroke()}}}
 if(document.getElementById('lb').checked){cx.fillStyle='#fff';cx.font='bold 10px sans-serif';cx.textAlign='center';for(const k in cur.regions){const r=cur.regions[k];if(r.cx!=null)cx.fillText(r.id,r.cx*S,r.cy*S+3)}}
 if(document.getElementById('nl').checked){cx.fillStyle='#ffd';cx.font='9px sans-serif';cx.textAlign='center';for(const k in cur.regions){const r=cur.regions[k];if(r.cx!=null&&r.nm)cx.fillText(r.nm,r.cx*S,r.cy*S+(document.getElementById('lb').checked?13:3))}}
 document.getElementById('lg').innerHTML=document.getElementById('cm').value=='kind'?KC.map((c,i)=>`<span style="background:${c};padding:0 6px;margin-right:4px">${KN[i]}</span>`).join(''):`level 1 <span style="background:linear-gradient(90deg,hsl(240,65%%,35%%),hsl(0,65%%,55%%));padding:0 60px"></span> ${Math.max(...Object.values(cur.regions).map(r=>r.lvl))}`;
 document.getElementById('st').textContent=cur.w+'x'+cur.h+' cells, '+Object.keys(cur.regions).length+' regions'}
const NAMES={public_mob:'public mob (5 stamina)',minion:'minion',elite:'elite',boss:'boss',camp:'camp',cave:'monster cave',chest_mob:'chest mob',tap_small_gold:'gold tap (5 st)',tap_small_iron:'iron tap (5 st)',tap_small_sand:'sand tap (5 st)',tap_big_gold:'big gold tap',tap_big_iron:'big iron tap',tap_big_sand:'big sand tap',chest_S:'chest S',chest_M:'chest M',chest_L:'chest L',chest_XL:'chest XL'};
cv.onmousemove=e=>{const r=cv.getBoundingClientRect(),x=Math.floor((e.clientX-r.left)/S),y=Math.floor((e.clientY-r.top)/S);const g=grid[y*cur.w+x];if(!g){return}const q=cur.regions[g];let t=`${q.nm||''}${q.nz?' / '+q.nz:''}\nregion ${q.id} (${q.tag})\\nlevel ${q.lvl}  rank ${q.rank}\\naccess: ${q.acc||'-'}\\ncells ${q.cells}\\n${q.req||''}\\nneighbours: ${q.adj.map(a=>cur.regions[a].id).join(', ')}\\n\\n`;
 for(const k in q.sup){const v=q.sup[k];t+=`${NAMES[k]||k}: ${v[0]}`+(v[1]?`  base BE ${v[1]}`:'')+'\\n';if(k=='public_mob'&&v[2])t+='   drops/kill: '+v[2]+'\\n'}
 document.getElementById('tip').textContent=t};
sel.onchange=draw;document.getElementById('cm').onchange=draw;document.getElementById('ed').onchange=draw;document.getElementById('lb').onchange=draw;document.getElementById('nl').onchange=draw;draw();
</script>''' % json.dumps(data)
open(out, 'w', encoding='utf-8').write(html); print(len(html) // 1024, 'KB', list(data))
