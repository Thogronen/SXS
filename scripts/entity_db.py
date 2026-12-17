r"""Load entity data into data\entities\entities.db (separate from sxs.db). Usage: python scripts\entity_db.py <data_dir>
Tables: entity_class(id,file,in_catalog,components_json), placement(map,inst,class,name,x,y,stage_ids,comps_json), entity_rewards(csv columns)."""
import sys, os, json, csv, sqlite3
E = os.path.join(sys.argv[1], 'entities'); p = os.path.join(E, 'entities.db')
if os.path.exists(p): os.remove(p)
db = sqlite3.connect(p)
db.execute('create table entity_class(id int, file text, in_catalog int, comps text)')
db.execute('create table placement(map int, inst int, class int, name text, x int, y int, stage_ids text, comps text)')
for l in open(os.path.join(E, 'entities.jsonl'), encoding='utf-8'):
    d = json.loads(l); db.execute('insert into entity_class values(?,?,?,?)', (d['id'], d['file'], int(d['in_catalog']), json.dumps(d['comps'], ensure_ascii=False)))
for l in open(os.path.join(E, 'map_instances.jsonl'), encoding='utf-8'):
    d = json.loads(l); s = d['comps'].get('LoStageBehStageComponent'); pos = d['pos'] if isinstance(d['pos'], list) and len(d['pos']) == 2 else [None, None]
    db.execute('insert into placement values(?,?,?,?,?,?,?,?)', (d['map'], d['inst'], d['class'], d['name'] or '', pos[0], pos[1], json.dumps(s[0]) if isinstance(s, list) and s and isinstance(s[0], list) else None, json.dumps(d['comps'], ensure_ascii=False)))
rd = csv.reader(open(os.path.join(E, 'entity_rewards.csv'), encoding='utf-8-sig')); h = next(rd)
db.execute('create table entity_rewards(%s)' % ','.join(h)); db.executemany('insert into entity_rewards values(%s)' % ','.join('?' * len(h)), rd)
db.execute('create index i1 on placement(class)'); db.execute('create index i2 on entity_rewards(class_id)'); db.commit(); print('ok')
