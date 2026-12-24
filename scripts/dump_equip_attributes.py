r"""Catalog all Equipment & Gem attributes (TbEquipAttributeInfo), Bless scaling, Inlay sockets, and Purify costs.
Writes data\equip_attributes.csv and notes\equip_attributes.md."""
import csv
import json
import os
import sqlite3

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = sqlite3.connect(os.path.join(ROOT, 'data', 'sxs.db'))
DB.row_factory = sqlite3.Row

PROP_NAMES = {
    'BaseAttackPercent': 'Base ATK%',
    'BaseDefencePercent': 'Base DEF%',
    'BaseMaxHpPercent': 'Base HP%',
    'BaseSpeedPercent': 'Base SPD%',
    'CritRatePercent': 'Crit Rate%',
    'CritPowerPercent': 'Crit DMG%',
    'BlockPercent': 'Block%',
    'BlockAvoidPercent': 'Block Pen%',
    'CritAvoidPercent': 'Crit Resist%',
    'DmgAddPercent': 'DMG+',
    'DmgReducePercent': 'DMG-',
    'EffectHitPercent': 'Effect Hit%',
    'EffectDodgePercent': 'Effect Resist%',
    'StatusDmgAddPer': 'Status DMG+',
    'StatusDmgReducePer': 'Status DMG-',
}


def fmt_bp(val):
    if isinstance(val, (int, float)):
        pct = val / 100.0
        s = f'{pct:.2f}'.rstrip('0').rstrip('.')
        return f'+{s}%' if val >= 0 else f'{s}%'
    return str(val)


def fmt_props(props_json):
    if not props_json:
        return ''
    parts = []
    for d in json.loads(props_json):
        if isinstance(d, dict):
            for k, v in d.items():
                parts.append(f'{PROP_NAMES.get(k, k)} {fmt_bp(v)}')
    return ', '.join(parts)


items = {
    r['ClassId']: (r['Name_en'] or '')
    for r in DB.execute('select ClassId, Name_en from TbItemInfo')
}
prop_attrs = {r['Id']: r for r in DB.execute('select * from TbEquipAttributesPropsInfo')}
skill_attrs = {r['Id']: r for r in DB.execute('select * from TbEquipAttributesPassiveSkillInfo')}

rows = []
for a in DB.execute("select * from TbEquipAttributeInfo where SystemType in ('Equip', 'Gem') order by SystemType, Type, Id"):
    aid = a['Id']
    pa = prop_attrs.get(aid)
    sa = skill_attrs.get(aid)
    effect = ''
    if pa:
        effect = fmt_props(pa['Props'])
        if pa['PropBlessScaleFactorId']:
            effect += f" (bless #{pa['PropBlessScaleFactorId']})"
    elif sa:
        sid = sa['SkillId']
        sname = items.get(sid, '')
        qf = json.loads(sa['QualityFactors']) if sa['QualityFactors'] else []
        qs = json.loads(sa['Qualitys']) if sa['Qualitys'] else []
        qstr = '/'.join(f'{q}:{f/10000:.2g}x' for q, f in zip(qs, qf))
        effect = f"{sname} ({sid})" + (f" [{qstr}]" if qstr else '')
        if a['Desc_en']:
            effect += ' — ' + a['Desc_en'].replace('\n', ' ')
    else:
        effect = (a['Desc_en'] or '').replace('\n', ' ')

    rows.append({
        'Id': aid,
        'SystemType': a['SystemType'],
        'Type': a['Type'],
        'EquipType': a['EquipType'] or 'All',
        'MinRank': a['MinRank'],
        'MaxRank': a['MaxRank'],
        'MinQuality': a['MinQuality'],
        'MaxQuality': a['MaxQuality'],
        'Weight': a['Weight'],
        'ExclusiveGroup': a['ExclusiveGroup'],
        'Effect': effect,
    })

csv_path = os.path.join(ROOT, 'data', 'equip_attributes.csv')
with open(csv_path, 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)

# Collect Inlay & Purify & Bless summary
inlay = DB.execute('select EquipPos, "Index" as idx, IsDefaultUnlock, Costs, CondtionId from TbEquipInlaySiteInfo order by EquipPos, idx').fetchall()
purify = DB.execute('select Count, Cost from TbEquipPurifyCostInfo order by Count').fetchall()
bless = DB.execute('select Id, Rank, min(Level) lo, max(Level) hi, min(PropFactor) f_lo, max(PropFactor) f_hi from TbEquipAttributeBlessScaleInfo group by Id, Rank order by Id, f_hi').fetchall()

md_path = os.path.join(ROOT, 'notes', 'equip_attributes.md')
with open(md_path, 'w', encoding='utf-8') as f:
    f.write('# Equipment Attributes, Bless Scaling & Gem Sockets\n\n')
    f.write('Full CSV: `data\\equip_attributes.csv` (253 rows: 133 Equip + 120 Gem).\n\n')

    f.write('## Purify Costs (`TbEquipPurifyCostInfo`)\n')
    f.write('| Locked Affixes | Cost (item 41302) |\n|---|---|\n')
    for r in purify:
        c = json.loads(r['Cost'])
        cstr = ', '.join(f"{items.get(int(k), k)} x{v}" for k, v in c.items())
        f.write(f"| {r['Count']} | {cstr} |\n")

    f.write('\n## Gem Inlay Sockets (`TbEquipInlaySiteInfo`, 25 slots)\n')
    f.write('| Slot | Socket # | Default Open | ConditionId | Unlock Cost |\n|---|---|---|---|---|\n')
    for r in inlay:
        cstr = ''
        if r['Costs']:
            c = json.loads(r['Costs'])
            cstr = ', '.join(f"{items.get(int(k), k)} x{v}" for k, v in c.items())
        f.write(f"| {r['EquipPos']} | {r['idx']} | {'Yes' if r['IsDefaultUnlock'] else 'No'} | {r['CondtionId']} | {cstr or '—'} |\n")

    f.write('\n## Bless Scaling (`TbEquipAttributeBlessScaleInfo`)\n')
    f.write('| Scale Id | Rank | Level Range | Factor Range |\n|---|---|---|---|\n')
    for r in bless:
        f.write(f"| {r['Id']} | {r['Rank']} | {r['lo']}–{r['hi']} | {r['f_lo']/10000:.2g}x – {r['f_hi']/10000:.2g}x |\n")

    f.write('\n## Equipment Stat & Passive Attributes (`TbEquipAttributeInfo`)\n')
    f.write('| Id | System | Type | Slots | Ranks | Weight | Effect |\n|---|---|---|---|---|---|---|\n')
    for r in rows:
        eff = r['Effect'].replace('|', '/')
        f.write(f"| {r['Id']} | {r['SystemType']} | {r['Type']} | {r['EquipType']} | {r['MinRank']}–{r['MaxRank']} | {r['Weight']} | {eff} |\n")

print(f'Wrote {len(rows)} attributes to {csv_path} and {md_path}')
