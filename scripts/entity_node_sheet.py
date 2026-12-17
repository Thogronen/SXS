r"""Build data\entities\node_sheet.html: node sprites + reward item icons with names and ids (self-contained, base64 images).
Usage: python scripts\entity_node_sheet.py   (needs node_icons\, icons\, entities.db, entity_caps.csv)"""
import os, base64, sqlite3, csv, html
R = os.path.join(os.path.dirname(__file__), '..', 'data'); E = R + '/entities'
db = sqlite3.connect(R + '/sxs.db'); ed = sqlite3.connect(E + '/entities.db')
def b64(p): return 'data:image/png;base64,' + base64.b64encode(open(p, 'rb').read()).decode() if os.path.exists(p) else ''
ext = {r[0]: r[1:] for r in db.execute("select EntityClassId,WorldStageType,Memo,Memo_en from TbEntityExtendParameterInfo")}
cost = {r[0]: r[1] for r in db.execute("select EntityClassId,CostItems from TbEntityExtendParameterInfo where CostItems is not null and CostItems!=''")}
caps = {r['class_id']: r for r in csv.DictReader(open(E + '/entity_caps.csv', encoding='utf-8-sig'))}
iname = {r[0]: r[1] for r in db.execute("select id,name from items")}
cards = []
for f in sorted(os.listdir(E + '/node_icons')):
    cid = int(f[:-4]); t = ext.get(cid, ('', '', ''))
    rw = ed.execute("select distinct item_id,item_name from entity_rewards where class_id=? and item_id!='' limit 6", (str(cid),)).fetchall()
    ri = ''.join(f'<span class=it><img src="{b64(f"{E}/icons/{i}.png")}"><br>{html.escape(str(n or iname.get(int(i),"")))}<br><small>{i}</small></span>' for i, n in rw if str(i).isdigit())
    c = caps.get(str(cid)); cap = f"cap {c['max_count']} per {c['date_type']}" if c else 'no cap'
    cards.append(f'<div class=card><img class=n src="{b64(E+"/node_icons/"+f)}"><b>{cid}</b> {html.escape(t[2] or t[1])}<br><small>{html.escape(t[0])} | stamina cost: {html.escape(str(cost.get(cid,"none")))} | {cap}</small><div>{ri}</div></div>')
open(E + '/node_sheet.html', 'w', encoding='utf-8').write('<meta charset=utf-8><style>body{font:14px sans-serif;background:#222;color:#eee}.card{display:inline-block;vertical-align:top;width:300px;margin:6px;padding:8px;background:#333;border-radius:6px}.n{height:72px;float:left;margin-right:8px;background:#444}.it{display:inline-block;text-align:center;width:90px;font-size:11px}.it img{height:40px}</style><h2>Resource nodes (sprites from the game files)</h2>' + ''.join(cards))
print(len(cards), 'cards')
