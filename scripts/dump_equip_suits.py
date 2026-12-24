r"""Map all 64 Equipment Suits (TbEquipSuitInfo) with 2-pc / 4-pc stats, passive skills, and gear ranks.
Writes data\equip_suits.csv and notes\equip_suits.md."""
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
    'FinalCharacterDamageScale': 'Char DMG Scale',
    'FinalSummonDamageScale': 'Summon DMG Scale',
    'FinalCureScale': 'Heal Scale',
    'FinalShieldScale': 'Shield Scale',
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
    arr = json.loads(props_json)
    parts = []
    for d in arr:
        if isinstance(d, dict):
            for k, v in d.items():
                parts.append(f'{PROP_NAMES.get(k, k)} {fmt_bp(v)}')
    return ', '.join(parts)


items = {
    r['ClassId']: (r['Name_en'] or '', '')
    for r in DB.execute('select ClassId, Name_en from TbItemInfo')
}
attrs = {r['Id']: r for r in DB.execute('select * from TbEquipAttributeInfo')}
prop_attrs = {r['Id']: r for r in DB.execute('select * from TbEquipAttributesPropsInfo')}
skill_attrs = {r['Id']: r for r in DB.execute('select * from TbEquipAttributesPassiveSkillInfo')}

# Map SuitId -> gear LimitRanks from TbEquipInfo + TbItemInfo
suit_ranks = {}
for r in DB.execute("""
    select e.SuitId, i.LimitRank
    from TbEquipInfo e
    join TbItemInfo i on i.ClassId = e.ClassId
    where e.SuitId is not null and e.SuitId != '' and e.SuitId != '{}'
"""):
    try:
        sd = json.loads(r['SuitId'])
    except Exception:
        continue
    if isinstance(sd, dict):
        for sid_str in sd:
            sid = int(sid_str)
            suit_ranks.setdefault(sid, set()).add(r['LimitRank'] or 'None')


def fmt_param(val):
    if isinstance(val, (int, float)) and abs(val) < 100:
        return str(int(val) if float(val).is_integer() else val)
    if isinstance(val, (int, float)):
        pct = val / 100.0
        s = f'{pct:.2f}'.rstrip('0').rstrip('.')
        return f'{s}%'
    return str(val)


def resolve_bonus(attr_id):
    if not attr_id:
        return '', '', ''
    a = attrs.get(attr_id)
    if not a:
        return f'missing attr {attr_id}', '', ''
    atype = a['Type']
    desc_tpl = (a['Desc_en'] or '').replace('\n', ' ')
    pa = prop_attrs.get(attr_id)
    sa = skill_attrs.get(attr_id)

    if pa:
        p_str = fmt_props(pa['Props'])
        bless = f" (bless #{pa['PropBlessScaleFactorId']})" if pa['PropBlessScaleFactorId'] else ''
        return f'{p_str}{bless}', atype, desc_tpl

    if sa:
        sid = sa['SkillId']
        sname, _ = items.get(sid, ('', ''))
        skill_label = f'{sname} ({sid})' if sname else f'Skill {sid}'
        pvals = []
        if sa['Props']:
            for p in json.loads(sa['Props']):
                vals = p.get('Values', [])
                pvals.append('/'.join(fmt_param(v) for v in vals))
        filled = desc_tpl.replace('{Skill}', f'**{skill_label}**')
        for idx, pv in enumerate(pvals, 1):
            filled = filled.replace(f'{{PropValue{idx}}}', pv)
        detail = filled if filled else skill_label
        if not filled or '{Skill}' not in desc_tpl:
            detail = f'{skill_label}: {filled}' if filled else skill_label
        return detail, atype, desc_tpl

    return desc_tpl or f'attr {attr_id}', atype, desc_tpl


rows = []
for s in DB.execute('select SuitId, SuitName, SuitName_en, SuitAttributes from TbEquipSuitInfo order by SuitId'):
    sa = json.loads(s['SuitAttributes']) if s['SuitAttributes'] else {}
    id2 = sa.get('2')
    id4 = sa.get('4')
    b2, t2, _ = resolve_bonus(id2)
    b4, t4, _ = resolve_bonus(id4)
    ranks = ', '.join(sorted(suit_ranks.get(s['SuitId'], set()))) or '—'
    rows.append({
        'SuitId': s['SuitId'],
        'SuitName_en': s['SuitName_en'] or s['SuitName'],
        'SuitName_zh': s['SuitName'],
        'Ranks': ranks,
        'Attr2_Id': id2 or '',
        'Type2': t2,
        'Bonus2': b2,
        'Attr4_Id': id4 or '',
        'Type4': t4,
        'Bonus4': b4,
    })

os.makedirs(os.path.join(ROOT, 'data'), exist_ok=True)
csv_path = os.path.join(ROOT, 'data', 'equip_suits.csv')
with open(csv_path, 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)

md_path = os.path.join(ROOT, 'notes', 'equip_suits.md')
with open(md_path, 'w', encoding='utf-8') as f:
    f.write('# Equipment Suits (`TbEquipSuitInfo`, 64 sets)\n\n')
    f.write('Generated from `data\\sxs.db` (`TbEquipSuitInfo`, `TbEquipAttributeInfo`, `TbEquipAttributesPropsInfo`, `TbEquipAttributesPassiveSkillInfo`, `TbItemInfo`, `TbEquipInfo`).\n')
    f.write('Full CSV: `data\\equip_suits.csv`.\n\n')
    f.write('| ID | Set Name | Gear Ranks | 2-Piece Bonus | 4-Piece Bonus |\n')
    f.write('|---|---|---|---|---|\n')
    for r in rows:
        b2 = r['Bonus2'].replace('|', '/')
        b4 = r['Bonus4'].replace('|', '/')
        f.write(f"| {r['SuitId']} | **{r['SuitName_en']}** ({r['SuitName_zh']}) | {r['Ranks']} | {b2} | {b4} |\n")

print(f'Wrote {len(rows)} suits to {csv_path} and {md_path}')
