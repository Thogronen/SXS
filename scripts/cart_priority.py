r"""Home Carts (TbHangUpInfo 3-9) upgrade cost, hourly output, payback time, and priority table.
Writes data\cart_priority.csv and notes\cart_priority.md."""
import csv
import json
import os
import sqlite3

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = sqlite3.connect(os.path.join(ROOT, 'data', 'sxs.db'))
DB.row_factory = sqlite3.Row

CARTS = {
    3: ('Wood', 42001, 50.0),
    4: ('Stone', 42000, 50.0),
    5: ('Rolla', 1, 1000.0),
    6: ('Raw Ore', 41300, 100.0),
    7: ('Chrono Sand', 41400, 80.0),
    8: ('Enlightenment', 42200, 125.0),
    9: ('Basic Treats', 1500, 10.0),
}

lnum = {
    r['Level']: float(r['LevelNum'])
    for r in DB.execute('select Level, LevelNum from TbFurnitureLevelRuleInfo where Id=1')
}

rows = []
for r in DB.execute('select HangUpId, Level, LevelUpCost from TbHangUpUpgradeMaterialInfo order by HangUpId, Level'):
    hid = r['HangUpId']
    if hid not in CARTS:
        continue
    lv = r['Level']
    cname, citem, base_hr = CARTS[hid]
    cost = json.loads(r['LevelUpCost'])
    wood = int(cost.get('42001', 0))
    stone = int(cost.get('42000', 0))
    rolla = int(cost.get('1', 0))
    ln_prev = lnum.get(lv - 1, 1.0)
    ln_now = lnum.get(lv, ln_prev)
    d_ln = ln_now - ln_prev
    hr_now = round(base_hr * ln_now, 2)
    d_hr = round(base_hr * d_ln, 4)
    d_day = round(d_hr * 24.0, 2)

    # Self-payback days for Wood(3), Stone(4), Rolla(5)
    self_cost = wood if hid == 3 else stone if hid == 4 else rolla if hid == 5 else 0
    payback_days = round(self_cost / d_day, 2) if (self_cost and d_day > 0) else ''

    rows.append({
        'CartId': hid,
        'CartName': cname,
        'ItemId': citem,
        'TargetLevel': lv,
        'LevelNum': ln_now,
        'HourlyOutput': hr_now,
        'DeltaHourly': d_hr,
        'DeltaDaily': d_day,
        'WoodCost': wood,
        'StoneCost': stone,
        'RollaCost': rolla,
        'SelfPaybackDays': payback_days,
    })

csv_path = os.path.join(ROOT, 'data', 'cart_priority.csv')
with open(csv_path, 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)

# Build milestone summary in markdown
md_path = os.path.join(ROOT, 'notes', 'cart_priority.md')
milestones = [2, 10, 20, 30, 50, 75, 100, 150, 200]
with open(md_path, 'w', encoding='utf-8') as f:
    f.write('# Home Carts Priority & Payback (`TbHangUpInfo` 3–9)\n\n')
    f.write('Full level-by-level CSV: `data\\cart_priority.csv` (Levels 2–433).\n\n')
    f.write('## Key Mechanics\n')
    f.write('- **Upgrade materials (all 3,024 rows):** ONLY **Wood (`42001`)**, **Stone (`42000`)**, and **Rolla (`1`)**.\n')
    f.write('- **Scaling (`TbFurnitureLevelRuleInfo`, `Id=1`):** `LevelNum` starts at `1.0` (Lv 1) and increases by `+0.1` per level up to Lv 400+ (`53.38` at Lv 433), with `36h` max storage.\n')
    f.write('- **Hourly outputs (`TbHangUpRewardInfo`):** Wood `50`, Stone `50`, Rolla `1,000`, Raw Ore `100`, Chrono Sand `80`, Enlightenment `125`, Basic Treats `10` (all × `LevelNum`).\n\n')

    f.write('## Self-Payback for Resource-Generating Carts (Wood, Stone, Rolla)\n')
    f.write('| Target Lv | Wood/Stone Cost | Rolla Cost | +Wood/Stone per day | Self-Payback (Wood/Stone) | +Rolla per day | Self-Payback (Rolla) |\n')
    f.write('|---|---|---|---|---|---|---|\n')
    by_key = {(r['CartId'], r['TargetLevel']): r for r in rows}
    for lv in milestones:
        w = by_key[(3, lv)]
        ro = by_key[(5, lv)]
        f.write(f"| {lv} | {w['WoodCost']:,} W / {w['StoneCost']:,} S | {ro['RollaCost']:,} | +{w['DeltaDaily']} | **{w['SelfPaybackDays']}d** | +{ro['DeltaDaily']:,.0f} | **{ro['SelfPaybackDays']}d** |\n")

    f.write('\n## Output Carts Cost per +1 Daily Output (Ore, Chrono Sand, Enlightenment, Basic Treats)\n')
    f.write('| Target Lv | Wood + Stone (each) | Rolla | +Ore/day | +Sand/day | +Enlight/day | +Treats/day |\n')
    f.write('|---|---|---|---|---|---|---|\n')
    for lv in milestones:
        c6 = by_key[(6, lv)]
        c7 = by_key[(7, lv)]
        c8 = by_key[(8, lv)]
        c9 = by_key[(9, lv)]
        f.write(f"| {lv} | {c6['WoodCost']:,} | {c6['RollaCost']:,} | +{c6['DeltaDaily']} | +{c7['DeltaDaily']} | +{c8['DeltaDaily']} | +{c9['DeltaDaily']} |\n")

print(f'Wrote {len(rows)} rows to {csv_path} and {md_path}')
