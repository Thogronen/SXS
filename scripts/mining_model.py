r"""Stamina -> overworld taps/mines -> yields, with the formula that reproduces the measured numbers, plus realm payout and upgrade needs.
Usage: python scripts\mining_model.py C:\Github\SXS\data [subrank=Bronze1] [equip_level_now=41] [equip_target=70]
V = table/code read, I = inference, U = unknown/server.
"""
import sys, math, json
from sxs_common import Data, data_dir

D = Data(data_dir())
sub = sys.argv[2] if len(sys.argv) > 2 else 'Bronze1'
eq_now = int(sys.argv[3]) if len(sys.argv) > 3 else 41
eq_to = int(sys.argv[4]) if len(sys.argv) > 4 else 70
M = D.levelnum[6][D.subrank_index(sub)]
rr = {r['Id']: r for r in D.j('TbRandomRewardInfo')}

print('## 1. Tap formula (V): payout = rule count x average of the RandomReward range x TbLevelNumber[6][your sub-rank]')
print('Tap rules: gold 8011 = rule 115 = 12 x item 50000; iron 8021 = rule 183 = 12 x item 50029; sand 8026 = rule 194 = 10 x item 50045.')
print('Items 5xxxx are RandomReward placeholders: TbRandomRewardInfo gives a Min..Max count per unit (50000: 80-120 Rolla, 50029: 8-12 Raw Ore, 50045: 8-12 Chrono Sand). This is the "100x" the earlier note could not explain.')
taps = [('gold tap 8011', 12, 50000, 'Rolla', 4050), ('iron tap 8021', 12, 50029, 'Raw Ore', 407), ('sand tap 8026', 10, 50045, 'Chrono Sand', None)]
for name, n, item, res, meas in taps:
    r = rr[item]; lo, hi = r['MinCount'], r['MaxCount']
    avg = (lo + hi) / 2; sd1 = (hi - lo) / math.sqrt(12)
    mean = n * avg * M; sd = math.sqrt(n) * sd1 * M
    print(f'- {name}: {n} x ({lo}-{hi}) x {M} ({sub}) = {mean:,.0f} {res} (1 sd +-{sd:,.0f})' + (f'; measured {meas:,} ({(meas-mean)/sd:+.1f} sd)' if meas else '; NOT measured yet, prediction'))
print('Each tap costs 5 stamina. So per stamina at ' + sub + ': ' + ', '.join(f'{n*(rr[i]["MinCount"]+rr[i]["MaxCount"])/2*M/5:,.0f} {res}' for _, n, i, res, _ in taps))
print('\nSub-rank multiplier (same factor lifts taps, realm hits and kills):')
for s in ('Blackiron3', 'Bronze1', 'Bronze2', 'Bronze3', 'Silver1', 'Silver2', 'Silver3', 'Gold1'):
    m = D.levelnum[6][D.subrank_index(s)]
    print(f'  {s}: x{m} -> gold tap {12*100*m:,.0f} Rolla, iron tap {12*10*m:,.0f} Ore, sand tap {10*10*m:,.0f} Sand ({m/M-1:+.0%} vs {sub})')

print('\n## 2. How stamina turns into Grand Mines (TbMapConsumingEventInfo 101-103, entity weights)')
print('Events 101/102/103 are tied to ONE tap each (weights: 101 -> gold 8011 only, 102 -> iron 8021 only, 103 -> sand 8026 only) (V).')
print('Probability 0.01, guarantee 75, action 22163 (spawn a Grand Ore Mine: activity entity 27/28/29 -> big tap 8012/8022/8027, lasts 600 s, shareable 1/2/3 times with weights 100:160:40).')
p = 0.01
e_stam = (1 - (1 - p) ** 75) / p
e_act = (1 - (1 - p) ** 15) / p * 5
print(f'- If p counts per STAMINA and the guarantee is 75 stamina: mean {e_stam:.0f} stamina per Grand Mine of the type you tap = {e_stam/5:.1f} taps (always within 15 taps).')
print(f'- If p counts per 5-stamina TAP and the guarantee is 15 taps: mean {e_act:.0f} stamina = {e_act/5:.1f} taps. (U which one; the server rolls it. Count taps between mines to tell.)')
sh = (1 * 100 + 2 * 160 + 3 * 40) / 300
print(f'- Share count mean {sh:.2f}. If that is the number of taps you get from the mine, one mine = {sh:.1f} big taps. A big tap costs NO stamina (cost table: only 5011/8011/8021/8026 cost stamina) and pays 2x a small tap by the earlier raw-file reading (C): gold {2*12*100*M:,.0f} Rolla.')
mean_stam = (e_stam + e_act) / 2
for name, n, item, res, _ in taps:
    avg = (rr[item]['MinCount'] + rr[item]['MaxCount']) / 2
    small = n * avg * M
    per_cycle = mean_stam / 5 * small + sh * 2 * small
    base = mean_stam / 5 * small
    print(f'- Spending only on {name}: per mine cycle (about {mean_stam:.0f} stamina) {base:,.0f} {res} from taps + {sh*2*small:,.0f} from the mine (C/I) = {per_cycle/mean_stam:,.0f} per stamina vs {small/5:,.0f} without mines (+{sh*2*small/base:.0%}).')
print('Also: every stamina spent on a tap or a kill rolls the slime/other events (100/204/205/226, weights 5 each, payout server-side U); a +100% event addition on stamina-cost entities exists only in event rows (TbOutputAdditionInfo TiliCostEntityAwardAddPercent).')

print('\n## 3. Material Realms: what scales (V) and the payout decomposition (I)')
print('- Mine durability 90; your swing damage = MopUpAttack 10 +-10% (DamageFloat 0.1), crit 20% x (1+50%), flat at every player level (level_props class 100, PlayerLevelPropId 100). Class level and class change add nothing to it. The only add-ons in tables are the Astrological output-add rows (+5% a step, starting at astrological level 204: far away).')
print('- Per swing reward (AttackRewardIds) and break reward (BreakRewardIds) are table counts x TbLevelNumber[6]. The measured hits decompose exactly into those:')
meas = [('Raw Ore', 428, 'rule 13100: 8/swing, 13200: 120/break'), ('Rolla', 2948, 'rule 13104: 80/swing, 13204: 1,200/break'), ('Chrono Sand', 211, 'rule 13116: 7/swing, 13216: 105/break'), ('Battle Essence', 368, 'rule 13108: 10/swing, 13208: 150/break')]
for res, v, txt in meas:
    print(f'  {res} {v}: {v/M:.1f} table units at x{M} ({txt})')
print('  = Rolla 880 = 11 x 80, Sand 63 = 9 x 7, Essence 110 = 11 x 10, Ore 128 = 16 x 8 (or 120 + 8). The break reward is probably not paid by one tool; each tool is about 9-16 swings (I, the swing count per tool is server-side).')
print('- So a realm payout scales only with sub-rank (x4.15 at Bronze2 = +24%), not with class. Rank promotion is the lever.')
print('- Realm hits are counted by event tasks: weekly battle pass 50 (120 points), scratch-card 40 (1 card), season activity tasks 50 each, daily 7004 needs 5. 25 free tools a day = 175 a week covers these; buying tools for events only makes sense if a season has more of these tasks than that.')

print('\n## 4. What the Rolla / Ore / Sand are needed for (V tables)')
eq = {r['UpgradeLevel']: r['Items'] for r in D.j('TbEquipUpgradeMatInfo')}
tot = {}
for L in range(eq_now, eq_to):
    for k, v in eq[L].items():
        tot[k] = tot.get(k, 0) + v
npos = len(D.j('TbEquipUpgradeMatInfo')[0]['EquipPoses'])
print(f'- Equipment: one piece {eq_now}->{eq_to}: Raw Ore {tot.get("41300",0):,}, Refined Ore {tot.get("41301",0):,}, Rolla {tot.get("1",0):,}; {npos} listed positions ({", ".join(D.j("TbEquipUpgradeMatInfo")[0]["EquipPoses"])}) -> x{npos}: Ore {tot.get("41300",0)*npos:,}, Rolla {tot.get("1",0)*npos:,}. Equipment cap at Bronze1 is level 70 (not player level, V) .')
ore_tap = 12 * 10 * M; gold_tap = 12 * 100 * M
print(f'  In taps (five positions): {tot.get("41300",0)*npos/ore_tap:,.0f} iron taps ({tot.get("41300",0)*npos/ore_tap*5:,.0f} stamina) and {tot.get("1",0)*npos/gold_tap:,.0f} gold taps. The next level alone (level {eq_now}): Ore {eq[eq_now]["41300"]*npos:,}, Rolla {eq[eq_now]["1"]*npos:,}.')
tr = {r['Level']: r['Materials'] for r in D.j('TbTreasureLevelInfo')}
cap = 5
sand = sum(tr[L].get('41400', 0) for L in range(2, cap + 1)); rare = sum(tr[L].get('41401', 0) for L in range(2, cap + 1)); g = sum(tr[L].get('1', 0) for L in range(2, cap + 1))
print(f'- Relic (treasure) level cap at Bronze1 is {cap} (Bronze2 6, +1 per rank): one relic 1->{cap} costs {sand:,} Chrono Sand + {rare:,} Rare Chrono Sand (level 5 onwards uses item 41401, shop 60 Rolla each, Moment Sand mine in the sand realm) + {g:,} Rolla ({sand/(10*10*M):,.0f} sand taps). Level 6 costs 1,100 rare sand + 9,900 Rolla, level 9 2,700 + 24,300.')
print('- So the order of need at Bronze1: equipment (Ore + Rolla, cap 70, far above your level) is the big sink; relics are capped by rank at 5 and cheap; skill slots need Essence. Iron and gold taps are the heaviest users of stamina.')
