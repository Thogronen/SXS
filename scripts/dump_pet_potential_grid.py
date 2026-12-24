r"""Decode Pet Potential (TbPetPotentialInfo) and Pet Ability Grid (TbPetAbilityGraphInfo, TbPetAbilityPropInfo,
TbPetAbilityPropScaleFactorInfo, level_props.csv). Writes data\pet_potential.csv, data\pet_ability_summary.csv,
and notes\pet_potential_grid.md."""
import csv
import json
import os
import sqlite3

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = sqlite3.connect(os.path.join(ROOT, 'data', 'sxs.db'))
DB.row_factory = sqlite3.Row

# 1. Load level_props.csv for PropIds used in TbPetAbilityPropInfo
used_prop_ids = {r[0] for r in DB.execute('select distinct PropId from TbPetAbilityPropInfo')}
lprops = {}  # (class_id, level) -> {prop: value_raw}
with open(os.path.join(ROOT, 'data', 'level_props.csv'), encoding='utf-8') as f:
    rd = csv.DictReader(f)
    for row in rd:
        cid = int(row['class_id'])
        if cid in used_prop_ids:
            lv = int(row['level'])
            lprops.setdefault((cid, lv), {})[row['prop']] = int(row['value_raw'])

# 2. Pet Potential
pot_rows = []
cum_cost = {}
prev_val = {}
for r in DB.execute('select Quality, Level, SkillPieceCost, PropValue from TbPetPotentialInfo order by Quality, Level'):
    q = r['Quality']
    cum_cost[q] = cum_cost.get(q, 0) + r['SkillPieceCost']
    dv = r['PropValue'] - prev_val.get(q, 0)
    prev_val[q] = r['PropValue']
    pot_rows.append({
        'Quality': q,
        'Level': r['Level'],
        'SkillPieceCost': r['SkillPieceCost'],
        'CumulativeCost': cum_cost[q],
        'PropValue': r['PropValue'],
        'DeltaPropValue': dv,
        'ValPer100Pieces': round(dv / r['SkillPieceCost'] * 100, 2) if r['SkillPieceCost'] else 0,
    })

pot_csv = os.path.join(ROOT, 'data', 'pet_potential.csv')
with open(pot_csv, 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(pot_rows[0].keys()))
    w.writeheader()
    w.writerows(pot_rows)

# 3. Pet Ability Grid summary by ClassId & PropId
items = {r[0]: r[1] for r in DB.execute('select ClassId, Name_en from TbItemInfo')}
ab_rows = []
for r in DB.execute("""
    select ClassId, PropId, PropScaleFactorId,
           count(distinct NodeId) as nodes,
           max(NodeLevel) as max_lv,
           json_extract(CostItemList, '$[0]') as cost_item,
           sum(json_extract(CostItemList, '$[1]')) as total_cost
    from TbPetAbilityPropInfo
    group by ClassId, PropId, PropScaleFactorId, cost_item
    order by ClassId, PropId
"""):
    pid = r['PropId']
    lv_max = r['max_lv']
    stats_max = lprops.get((pid, lv_max), {})
    stats_str = ', '.join(f'{k}+{v}' for k, v in stats_max.items())
    ab_rows.append({
        'ClassId': r['ClassId'],
        'PropId': pid,
        'ScaleFactorId': r['PropScaleFactorId'],
        'Nodes': r['nodes'],
        'MaxNodeLevel': lv_max,
        'CostItem': f"{items.get(r['cost_item'], r['cost_item'])} ({r['cost_item']})",
        'TotalCost': r['total_cost'],
        'StatsAtMaxLv': stats_str,
    })

ab_csv = os.path.join(ROOT, 'data', 'pet_ability_summary.csv')
with open(ab_csv, 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(ab_rows[0].keys()))
    w.writeheader()
    w.writerows(ab_rows)

# 4. Write markdown summary
scale_rows = DB.execute('select ClassId, ScaleFactors from TbPetAbilityPropScaleFactorInfo order by ClassId').fetchall()
pot_summary = {}
for r in pot_rows:
    pot_summary[r['Quality']] = r

class_totals = DB.execute("""
    select ClassId, count(distinct NodeId) as nodes, sum(json_extract(CostItemList, '$[1]')) as total_wool
    from TbPetAbilityPropInfo group by ClassId order by ClassId
""").fetchall()

md_path = os.path.join(ROOT, 'notes', 'pet_potential_grid.md')
with open(md_path, 'w', encoding='utf-8') as f:
    f.write('# Pet Potential & Ability Grid\n\n')
    f.write('CSVs: `data\\pet_potential.csv`, `data\\pet_ability_summary.csv`.\n\n')

    f.write('## Pet Potential (`TbPetPotentialInfo`, 127 rows)\n')
    f.write('| Quality | Max Lv | Total Shards | Max PropValue |\n|---|---|---|---|\n')
    for q in ('Blue', 'Purple', 'Orange', 'Gold'):
        if q in pot_summary:
            r = pot_summary[q]
            f.write(f"| {q} | {r['Level']} | {r['CumulativeCost']} | {r['PropValue']} |\n")

    f.write('\n## Pet Ability Grid Scale Factors (`TbPetAbilityPropScaleFactorInfo`)\n')
    for sr in scale_rows:
        sf = json.loads(sr['ScaleFactors'])
        vals = sorted(set(sf.values()))
        f.write(f"- `PropScaleFactorId = {sr['ClassId']}`: `+{'/'.join(str(v//100)+'%' for v in vals)}` across all combat stats\n")

    f.write('\n## Pet Ability Grid Totals by Tree (`ClassId` 1–9, 10 pages each)\n')
    f.write('| Tree (`ClassId`) | Nodes | Total Magic Wool (1540) |\n|---|---|---|\n')
    for ct in class_totals:
        f.write(f"| {ct['ClassId']} | {ct['nodes']} | {ct['total_wool']} |\n")

    f.write('\n## Ability Node Stat Tiers (Sample: `ClassId = 1`)\n')
    f.write('| PropId | Nodes | Max Lv | Total Wool | Stats at Max Lv (`level_props.csv`) |\n|---|---|---|---|---|\n')
    for r in ab_rows:
        if r['ClassId'] == 1:
            f.write(f"| {r['PropId']} | {r['Nodes']} | {r['MaxNodeLevel']} | {r['TotalCost']} | {r['StatsAtMaxLv']} |\n")

print(f'Wrote {len(pot_rows)} potential rows, {len(ab_rows)} ability summary rows, and {md_path}')
