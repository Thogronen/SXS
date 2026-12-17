"""Per unresolved story key: map/region where the story graph starts, extra start conditions, entities it sets. Needs work\\story_assets\\story_nodes.json (story_dump.py),
data\\entities\\region_names.json. Output data\\entities\\story_key_triggers.csv + printed lines. Usage: python scripts\\story_key_triggers.py"""
import json, struct, sqlite3, csv
d = json.load(open(r'work\story_assets\story_nodes.json', encoding='utf-8'))
RN = json.load(open(r'data\entities\region_names.json', encoding='utf-8'))
c = sqlite3.connect('data/sxs.db'); c.row_factory = sqlite3.Row
K = "GriffonEndStory PhoenixFinish JiangJunLingAfterBattle AbyssalFortressFinish NarakuFinish BellTowerAfterBattle CrystalSpiralTreeAfterBattle EternalGardenAfterBattle HuiAfterBattle OrderHallAfterBattle SuoYaoTowerAfterBattle WaterShrineAfterBattle AfterSubmitSeaTears Armageddon EnterUndergroundFactory SuiMoGuideToTongTianTower SuiMoReturn".split()
BOIL = ('Entry', 'Exit', 'Input', 'Output', 'EmptyPort', 'CanStart', 'ConditionSatisfied')
def en(zh):
    r = c.execute('select en from strings where zh=?', (zh,)).fetchone(); return r[0] if r and r[0] else zh
rows = []
for key in K:
    for b, g in d.items():
        for pid, v in g.items():
            if v['cls'] != 'StoryGraph' or v['name'] != key: continue
            at, conds, sets = [], [], []
            for k in v['list']:
                n = g.get(str(k))
                if not n: continue
                s = [x for x in n['strs'] if 'Culture=' not in x and not x.startswith(BOIL)]
                if n['cls'] == 'PlayerOnMapConditionNode':
                    t = struct.unpack('<12i', bytes.fromhex(n['tail'])); m, r = t[9], t[10]
                    nm = RN.get(str(m), {}).get('regions', {}).get(str(r), ['?'])[0]
                    at.append(f"map {m} region {r}" + (f" ({nm})" if nm != '?' else '') if r != -1 else f"map {m} (any region)")
                elif n['cls'] == 'PlayerConditionNode': conds.append(' '.join(s))
                elif n['cls'] == 'IsStoryStateNode': conds.append('story state ' + ' '.join(s))
                elif n['cls'] == 'SetMapLogicEntitySetStateNode': sets += [f"{x} [{en(x)}]" for x in s]
                elif n['cls'] == 'SetStoryStateNode': sets += ['story ' + x for x in s]
            tbl = [r_['Tag'] for r_ in c.execute("select Tag,Storys from TbStoryEntityStatusInfo where Storys like ?", (f'%"{key}"%',))]
            rows.append(dict(key=key, bundle=b, starts_at=' / '.join(at), extra_conditions=' ; '.join(conds), sets=' ; '.join(sets), entity_status_rows=' ; '.join(f"{t} [{en(t)}]" for t in tbl)))
with open(r'data\entities\story_key_triggers.csv', 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.DictWriter(f, list(rows[0])); w.writeheader(); w.writerows(rows)
for r in rows: print(r['key'], '|', r['starts_at'], '|', r['extra_conditions'], '|', r['sets'][:150], '|', r['entity_status_rows'][:120])
