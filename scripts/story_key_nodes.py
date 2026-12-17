"""Print node classes/strings of story graphs: python scripts\\story_key_nodes.py Key1 Key2 ... (reads work\\story_assets\\story_nodes.json from story_dump.py)"""
import json, struct, sys
d = json.load(open(r'work\story_assets\story_nodes.json', encoding='utf-8'))
SKIP = ('EmptyPort', 'Entry', 'Exit', 'Input', 'Output')
for key in sys.argv[1:]:
    for b, g in d.items():
        for pid, v in g.items():
            if v['cls'] == 'StoryGraph' and v['name'] == key:
                print('==', key, b)
                for k in v['list']:
                    n = g.get(str(k))
                    if n:
                        s = [x for x in n['strs'] if not x.startswith(SKIP) and 'Culture=' not in x]
                        print('  ', n['cls'], s[:6], '' if s else n['hex'][-80:])
