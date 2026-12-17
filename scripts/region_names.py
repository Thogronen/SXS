"""Region/map names from the client localisation (keys region_<map>_<region>, Mainland_<map>; LanguageUtils.GetRegionNameKey/GetMapNameKey).
Reads data\\text\\resolved_keys.json (do not open by hand, ~34 MB). Writes data\\entities\\region_names.json {map:{name_en,name_zh,regions:{id:[en,zh]}}}.
Usage: python scripts\\region_names.py data"""
import json, os, sys, csv, re
D = sys.argv[1] if len(sys.argv) > 1 else 'data'
EN, ZH = '5eaa2fd3', '6eb56b29'
K = json.load(open(os.path.join(D, 'text', 'resolved_keys.json'), encoding='utf-8'))['keys']
out = {}; miss = []
for r in csv.DictReader(open(os.path.join(D, 'entities', 'regions.csv'), encoding='utf-8-sig')):
    m, g = int(r['map']), int(r['region'])
    o = out.setdefault(m, dict(name_en=(K.get(f'Mainland_{m}') or {}).get(EN), name_zh=(K.get(f'Mainland_{m}') or {}).get(ZH), regions={}))
    v = K.get(f'region_{m}_{g}')
    if v: o['regions'][g] = [v.get(EN), v.get(ZH)]
    else: miss.append((m, g))
json.dump(out, open(os.path.join(D, 'entities', 'region_names.json'), 'w', encoding='utf-8'), ensure_ascii=False)
print({m: (o['name_en'], len(o['regions'])) for m, o in out.items()}); print('missing', len(miss), miss[:20])
