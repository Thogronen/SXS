r"""Daily stamina budget and spend ranking.
Usage: python scripts\stamina_model.py C:\Github\SXS\data [subrank] [boost_pct] [cap_boost_pct]
  subrank       player sub-rank for yield scaling (default Norank)
  boost_pct     regen boost in percent (HangUpTiliAddPercent + TiliSpeedAddPercent), default 0
  cap_boost_pct passive cap boost in percent (TiliMaxCountAddPercent), default 0
Verified = read straight from a table. Inferred = my reading of client code; marked in the output.
"""
import sys
from sxs_common import Data, data_dir

D = Data(data_dir())
sub_name = sys.argv[2] if len(sys.argv) > 2 else 'Norank'
boost = float(sys.argv[3]) / 100 if len(sys.argv) > 3 else 0.0
capb = float(sys.argv[4]) / 100 if len(sys.argv) > 4 else 0.0
sub = D.subrank_index(sub_name)

item57 = next(r for r in D.j('TbItemInfo') if r['ClassId'] == 57)
eff = item57['Effects'][0]
hold = next(r['MaxCount'] for r in D.j('TbItemCountLimitInfo') if r['ClassId'] == 57)
price = item57['Price']
regen = eff['IncreaseSpeed'] * (1 + boost)
cap = eff['MaxCount'] * (1 + capb)

cost = {}
for r in D.j('TbEntityExtendParameterInfo'):
    for ci in (r.get('CostItems') or []):
        for s in ci['CostItems']:
            if s['ItemId'] == 57:
                cost[r['EntityClassId']] = (r['WorldStageType'], r['Memo'], s['Amount'])

print(f'## Income (sub-rank {sub_name}, regen boost {boost:.0%}, cap boost {capb:.0%})')
print(f'- Regen: {eff["IncreaseSpeed"]}/h base (TbItemInfo 57, verified) x {1+boost:.2f} = {regen:.2f}/h = {regen*24:.0f}/day')
print(f'- Passive cap: {eff["MaxCount"]} base x {1+capb:.2f} = {cap:.0f}; time to fill from 0: {cap/regen:.1f} h')
print(f'- Hard hold limit {hold} (TbItemCountLimitInfo, overflow: {next(r["OverflowType"] for r in D.j("TbItemCountLimitInfo") if r["ClassId"]==57)}); CalcOverflow={eff["CalcOverflow"]}')
print(f'- Shop price table value: {price} (Dawnium per stamina)')
print(f'  - Spending as it arrives loses nothing; stamina only stops regenerating if you leave it sitting at the cap ({cap/regen/24:.1f} days from empty).')
print(f'  - Per-visit pool if you check in every 8 h / 12 h / 24 h: {min(regen*8,cap):.0f} / {min(regen*12,cap):.0f} / {min(regen*24,cap):.0f} stamina')

print('\n## Flat stamina grants found in tables (daily/weekly tasks)')
tasks = D.j('TbTaskInfo')
for t in tasks:
    if t['TaskType'] not in ('Daily', 'Weekly'):
        continue
    amt = 0
    if t.get('Reward') and '57' in t['Reward']:
        amt += t['Reward']['57']
    for rid in t.get('RewardRuleId') or []:
        for it, p, c in D.rule_drops(rid):
            if it == 57:
                amt += p * c
    if amt:
        print(f'- task {t["ClassId"]} ({t["TaskType"]}): +{amt:g} stamina')
for g in D.j('TbShopGoodsInfo'):
    if g['ItemId'] == 57:
        print(f'- shop goods {g["Id"]}: {g["Count"]} stamina for {g["OriginalPrice"]} item {g["Currency"]} ({D.nm(g["Currency"])}), stock {g["Inventory"]} per refresh -> {g["OriginalPrice"]/g["Count"]:.1f} each')
print('- Bed free speed-up: TbFastHangUpInfo gives', D.j('TbFastHangUpInfo')[0]['FreeFastHangUpHour'], 'free hours/day and lists hang-up 101 (stamina) in ExtraHangUpRewardList: inferred +', 2*regen, 'stamina/day')

print('\n## Spend options: stamina per action (verified) and yield')
for e, (ty, memo, a) in sorted(cost.items()):
    print(f'- entity {e} {ty} {memo}: {a} stamina')
be = None
rule6 = D.rule_drops(6, sub)
print(f'- Public monster kill yield at {sub_name}: Battle Essence {rule6[0][2]} (rule 6, 150 x {D.levelnum[6][sub]}) = {rule6[0][2]/5:.0f} per stamina, plus 35% rank-material roll (rules 911+).')

print('\n## Stamina-spending tasks (stamina consumed -> reward)')
for t in tasks:
    fc = t.get('FinishCondition') or {}
    if fc.get('ClassId') == 57 and 'Count' in fc and t['TaskType'] in ('Daily', 'Weekly', 'BattlePassWeekly'):
        rw = {D.nm(int(k)): v for k, v in (t.get('Reward') or {}).items()}
        for rid in t.get('RewardRuleId') or []:
            for it, p, c in D.rule_drops(rid):
                rw[D.nm(it)] = rw.get(D.nm(it), 0) + c * p
        print(f'- task {t["ClassId"]} {t["TaskType"]}: spend {fc["Count"]} -> {rw}')


print('\n## Ranking by value per stamina (spend in this order)')
rows = []
d7003 = 50 / 30
rows.append(('Daily task 7003 (first 30 stamina each day)', '50 Dawnium + 5 Worn Knuckles + 20 Contribution Point', 30, '1.67 Dawnium/stamina; best use, unlimited by anything else'))
rows.append(('Public monster kill (any spend)', f'{rule6[0][2]} Battle Essence + 35% rank-material roll', 5, f'{rule6[0][2]/5:.0f} BE/stamina; 0.301 or 0.35 chance of the tier item per kill'))
rows.append(('Weekly task 8002 (400 stamina)', '50 Dawnium + 30 Rare Auroral Badge', 400, '0.125 Dawnium/stamina on top of whatever the stamina buys'))
rows.append(('Battle pass weekly 30601 (500 stamina)', '120 Seasonal Pilgrimage Point', 500, 'on top of normal yield'))
m = D.levelnum[6][sub]
rows.append(('Gold ore tap 8011 (rule 115, raw WorldTap file)', f'{12*m:g} Rolla', 5, f'{12*m/5:g} Rolla/stamina'))
rows.append(('Iron ore tap 8021 (rule 183)', f'{12*m:g} Raw Ore', 5, f'{12*m/5:g} Raw Ore/stamina'))
rows.append(('Sand ore tap 8026 (rule 194)', f'{10*m:g} Chrono Sand', 5, f'{10*m/5:g} Chrono Sand/stamina'))
for r in rows:
    print('- %s: %s; cost %d; %s' % r)
print('\n## Battle Essence per kill by sub-rank (rule 6)')
for i, n in enumerate(D.subranks[:14]):
    k = D.subrank_index(n)
    print(f'- {n}: x{D.levelnum[6][k]} -> {150*D.levelnum[6][k]:.0f} BE per kill, {150*D.levelnum[6][k]/5:.0f} per stamina')
