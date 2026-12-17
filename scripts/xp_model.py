r"""Player XP: thresholds, Bed output and what is client-side vs server-side.
Usage: python scripts\xp_model.py C:\Github\SXS\data [level=41] [goddesses=] [measured_bed_per_hour=]
Verified (V) = table or code read. Unknown (U) = server side.
"""
import sys
from sxs_common import Data, data_dir

D = Data(data_dir())
level = int(sys.argv[2]) if len(sys.argv) > 2 else 41
exp = next(r for r in D.j('TbLevelExp') if r['Id'] == 1)['Exp']          # cumulative EXP at which level L is reached (V)
rule2 = {r['Level']: r['LevelNum'] for r in D.j('TbFurnitureLevelRuleInfo') if r['Id'] == 2}
rank_cap = {r['SubRank']: r['LevelLimit'] for r in D.j('TbPlayerSubRankInfo')}

print('## Level thresholds (TbLevelExp id 1 = player; GameSettings.PlayerLevelExpId = 1, item 50 = EXP) (V)')
print('EXP is one cumulative counter (item 50). level = highest L with exp[L] <= EXP. You cannot bank EXP past the rank cap.')
for L in range(level, min(level + 12, 60)):
    print(f'  L{L} -> L{L+1}: {exp[L+1]-exp[L]:>7,}   (cumulative to reach L{L+1}: {exp[L+1]:,})')
for cap_name in ('Bronze1', 'Bronze2'):
    cap = rank_cap[cap_name]
    print(f'Level {level} -> rank cap {cap} ({cap_name}): {exp[cap]-exp[level]:,} EXP (from the start of level {level}; subtract what you already hold in this level)')

print('\n## Bed (HangUp 1): EXP per hour (V formula, scale of the number U)')
print('hourly = 50 (TbHangUpRewardInfo 1) x LevelNum(rule 2, bed level) x (1 + HangUpExpAddPercent) x (1 + AddFinallyAwardExpPercent)')
print('VERIFIED against the Bed screen (blessing level 20, 38 Lost Goddess Statues: base 3663 = 2655 + 1008, +5% Monthly Pass = 3847/h, Reserve cap 138K = 36 h).')
print('blessing level = Goddesses activated + 1 (GetBlessingLevel, GoddessToBlessingLevel 1, base 1). Base yield = 50 x LevelNum(rule 2, blessing level). Lost Goddess Statues are a different count: +1% of that base each (38 statues = +38%).')
print('hourly = 50 x LevelNum[blessing] x (1 + 0.01 x statues) x (1 + 5% Monthly Pass + relic + astral). Max store 36 h.')
pass_ = 0.05
statues = int(sys.argv[3]) if len(sys.argv) > 3 and sys.argv[3] else 38
print(f'Using {statues} Lost Goddess Statues. Per blessing level (= next Goddess you activate):')
for lv in (19, 20, 21, 22, 23, 25, 30, 35, 40):
    if lv not in rule2:
        continue
    base = 50 * rule2[lv]
    tot = base * (1 + 0.01 * statues) * (1 + pass_)
    print(f'  blessing {lv:>3}: level num {rule2[lv]:>6}, base {base:>8,.0f}/h, total {tot:>9,.0f}/h = {tot*24:>10,.0f}/day, store cap {tot*36:>9,.0f}')
print('  Note the jump at blessing 18 -> 19 (16.7 -> 51.5). Each later Goddess adds only about +3% (e.g. 20 -> 21: +3%). Each extra Lost Goddess Statue adds about +1% of the base.')
if len(sys.argv) > 4 and sys.argv[4]:
    shown = float(sys.argv[4])
    need = exp[50] - exp[level]
    print(f'Measured Bed {shown:,.0f}/h -> {shown*24:,.0f}/day -> {need/(shown*24):.1f} days of Bed alone from the start of level {level} to level 50')

print('\n## Other EXP sources: what the client says')
print('- Monster kill / ore tap: reward rules 80/81 carry EXP item 50 with CountList 0, and stage reward rule 82 has count 0. The amount is filled in by the server (TbStageInfo.AwardUsePlayerLevelAndSubRank true on 2,822 stages = server scales by player level and sub-rank). U. Measure: EXP bar before/after 10 kills.')
print('- Explore entities (Explore feature, EcEntitySourceType.Explore): EXP factor forced to 0 (FormulaHandler.FilterAwardByEntitySource). V')
print('- Team/companion bonus: +1% EXP per 2 friendship levels summed over teammates, max +10% (FormulaHandler.CalcAwardsFactorByFriendshipLevel). V code, where it applies is C')
print('- Main quests that pay EXP directly: 11 rows of TbTaskInfo (10 to 100 EXP each, tiny relative units). Daily/weekly tasks pay none in the client table.')
print('- Reward rule 1 (10 EXP x TbLevelNumber 2 by sub-rank, Bronze1 x3.5 = 35): referenced by no table I found. U')
print('- Level cap: Bronze1 50, Bronze2 60 ... (TbPlayerSubRankInfo.LevelLimit). Promotion does not grant levels, it only lifts the cap; on promotion the level is floored at the previous cap.')
