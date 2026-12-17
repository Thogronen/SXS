r"""Where each rank-promotion material drops, and the expected stamina to collect it.
Usage: python scripts\rank_sources.py C:\Github\SXS\data [--md]
Sources used (all client tables):
  TbPlayerSubRankInfo.Items       -> what each promotion costs
  TbItemEntityLocationInfo        -> which entity / monster stages drop an item
  TbStageInfo.Awards + TbMonsterRewardInfo + TbRewardRuleInfo -> per-kill chance
  TbEntityExtendParameterInfo     -> stamina cost per entity (5011 = 5, TapRank flowers = none)
"""
import sys
from sxs_common import Data, data_dir

PUBLIC_MONSTER = 5011
FLOWER_ENTITIES = {40500: (8031, 8032, 130, 131), 40501: (8041, 8042, 132, 133),
                   40502: (8051, 8052, 134, 135), 40503: (8061, 8062, 136, 137)}
D = Data(data_dir())
cost = {}
for r in D.j('TbEntityExtendParameterInfo'):
    for ci in (r.get('CostItems') or []):
        for s in ci['CostItems']:
            if s['ItemId'] == 57:
                cost[r['EntityClassId']] = s['Amount']
KILL_COST = cost[PUBLIC_MONSTER]

loc = {r['ItemId']: r for r in D.j('TbItemEntityLocationInfo')}
# weights for small/large flower: TbMapEntityGroupInfo (1000:100)
fw = {}
for g in D.j('TbMapEntityGroupInfo'):
    for e, w in zip(g['Entitys'] or [], g['Weights'] or []):
        fw[(g['Id'], e)] = w

def best_stage(item, sub=1):
    L = loc.get(item)
    rows = []
    for sid in (L['EntityStageIds'] if L else []):
        d, mm, tie = D.stage_drops(sid, sub)
        if item in d:
            rows.append((d[item][0], sid, mm, tie, D.stages[sid]['Level'], D.stages[sid]['SubRank']))
    rows.sort(reverse=True)
    return rows, L

def flower_taps(item, need):
    small, large, rs, rl = FLOWER_ENTITIES[item]
    ws, wl = 1000, 100
    cs = D.rule_drops(rs)[0][2]; cl = D.rule_drops(rl)[0][2]
    mean = (ws * cs + wl * cl) / (ws + wl)
    return need / mean, mean, cs, cl

def main():
    sub = D.subrank_index('Norank')
    ranks = D.j('TbPlayerSubRankInfo')
    print('# Rank promotion materials and where they drop\n')
    print(f'Public monster (entity {PUBLIC_MONSTER}) costs {KILL_COST} stamina per kill; flowers (TapRank) cost none.\n')
    print('| Step | Rolla | Boss-type item | Need | Best stage (chance/kill) | Expected kills | Expected stamina | Flower item | Need | Expected taps (0 stamina) |')
    print('|---|---|---|---|---|---|---|---|---|---|')
    total_stam = 0
    for i, r in enumerate(ranks):
        if not r['Items']:
            continue
        items = {int(k): v for k, v in r['Items'].items()}
        rolla = items.pop(1, 0)
        boss = [(k, v) for k, v in items.items() if 43000 <= k < 44000]
        flow = [(k, v) for k, v in items.items() if 40500 <= k <= 40503]
        bcol, stam = [], 0
        for k, v in boss:
            rows, L = best_stage(k, sub)
            if rows:
                p, sid, mm, tie, lv, sr = rows[0]
                kills = v / p
                stam += kills * KILL_COST
                bcol.append((f'{k} {D.nm(k)}', v, f'stage {sid} ({p:.3f}){" tie?" if tie else ""}, {len(rows)} stages, maps {L["MapClassIds"]}', f'{kills:.1f}', f'{kills*KILL_COST:.0f}'))
            else:
                bcol.append((f'{k} {D.nm(k)}', v, 'no stage found', '-', '-'))
        total_stam += stam
        fcol = ''
        for k, v in flow:
            t, mean, cs, cl = flower_taps(k, v)
            fcol = (f'{k} {D.nm(k)}', v, f'{t:.1f}')
        bs = '<br>'.join(b[0] for b in bcol); bn = '<br>'.join(str(b[1]) for b in bcol)
        bst = '<br>'.join(b[2] for b in bcol); bk = '<br>'.join(b[3] for b in bcol); bsm = '<br>'.join(b[4] for b in bcol)
        print(f'| {r["SubRank"]} | {rolla:,} | {bs} | {bn} | {bst} | {bk} | {bsm} | {fcol[0] if fcol else "-"} | {fcol[1] if fcol else "-"} | {fcol[2] if fcol else "-"} |')
    print(f'\nSum of expected stamina for all boss-type items, Blackiron1 to Demigod3_3: {total_stam:,.0f}')
    print('\n## Flower amounts per tap (rules 130-137)')
    for k, (s, l, rs, rl) in FLOWER_ENTITIES.items():
        t, mean, cs, cl = flower_taps(k, 1)
        print(f'- {k} {D.nm(k)}: small entity {s} (rule {rs}) gives {cs}, large {l} (rule {rl}) gives {cl}; spawn weight 1000:100, mean {mean:.2f} per tap')
    print('\n## All stages that drop each boss-type item (chance per kill)')
    seen = set()
    for r in ranks:
        for k in (r['Items'] or {}):
            k = int(k)
            if 43000 <= k < 44000 and k not in seen:
                seen.add(k)
                rows, L = best_stage(k, sub)
                print(f'- {k} {D.nm(k)}: ' + ', '.join(f'{sid}:{p:.3f}' for p, sid, *_ in rows[:12]) + (f' (+{len(rows)-12} more)' if len(rows) > 12 else ''))

main()
