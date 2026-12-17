r"""Per-player periodic interaction caps of entity classes (daily/weekly limits). Usage: python scripts\entity_caps.py <data_dir>
Joins catalog entity classes' StageConPlayerPeriodicityInteractionComponent (group id) to TbMapPeriodicityInteractionInfo and counts placements. Writes data\entities\entity_caps.csv."""
import sys, os, json, csv, sqlite3, collections
D = sys.argv[1]; E = os.path.join(D, 'entities'); db = sqlite3.connect(os.path.join(D, 'sxs.db'))
per = {r[0]: r[1:] for r in db.execute('select PeriodicityGroupId,InteractionType,DateType,PeriodicityTime,PeriodicityMaxCount,IsTeamInteraction from TbMapPeriodicityInteractionInfo')}
ext = {r[0]: (r[1], r[2] or r[3]) for r in db.execute('select EntityClassId,WorldStageType,Memo_en,Memo from TbEntityExtendParameterInfo')} if False else {r[0]: (r[1], r[2] or r[3]) for r in db.execute('select EntityClassId,WorldStageType,Memo_en,Memo from TbEntityExtendParameterInfo')}
n = collections.Counter()
for l in open(os.path.join(E, 'map_instances.jsonl'), encoding='utf-8'): n[json.loads(l)['class']] += 1
rows = []
for l in open(os.path.join(E, 'entities.jsonl'), encoding='utf-8'):
    d = json.loads(l)
    if not d['in_catalog']: continue
    c = d['comps'].get('StageConPlayerPeriodicityInteractionComponent')
    if isinstance(c, list) and c and isinstance(c[0], list) and c[0]:
        for g in c[0]:
            p = per.get(g)
            if p: rows.append([d['id'], ext.get(d['id'], ('', ''))[0], ext.get(d['id'], ('', ''))[1], n[d['id']], g, p[0], f'{p[2]} per {p[1]} x{p[3]}'.replace('per Day x1', 'per day') , p[3], p[4], p[1]]) if False else rows.append([d['id'], ext.get(d['id'], ('', ''))[0], ext.get(d['id'], ('', ''))[1], n[d['id']], g, p[0], p[1], p[2], p[3]])
with open(os.path.join(E, 'entity_caps.csv'), 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f); w.writerow(['class_id', 'stage_type', 'name', 'placements', 'periodicity_group', 'interaction_type', 'date_type', 'period_len', 'max_count']); w.writerows(rows)
print(len(rows), 'rows')
