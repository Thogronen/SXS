"""Dump a class's skills with English name, type, quality and description text.
Usage: python scripts\class_skills_dump.py C:\Github\SXS\data Shushi Xianzhe Fashi"""
import sys, json, csv
from sxs_common import Data, data_dir
D = Data(data_dir())
keys = D.j('text/resolved_keys.json', raw=True)['keys']
items = {int(r['id']): r for r in csv.DictReader(open(data_dir() + r'\items.csv', encoding='utf-8-sig'))}
sk = {r['ClassId']: r for r in D.j('TbSkillInfo')}
EN = '5eaa2fd3'
def t(k):
    v = keys.get(k)
    return v.get(EN) if v else None
for r in D.j('TbProfessionBaseInfo'):
    if r['Profession'] not in sys.argv[2:]:
        continue
    print(f"\n=== {r['Profession']} rank {r['Rank']} ({len(r['Skills'])} skills) ===")
    for sid in r['Skills']:
        it = items.get(sid, {})
        s = sk.get(sid, {})
        print(f"{sid} {it.get('name_en')} | {it.get('type')} {it.get('quality')} | tags {s.get('Tags')} | desc: {t(f'item_{sid}_func_desc')}")
