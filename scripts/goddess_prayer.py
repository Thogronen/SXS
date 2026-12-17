r"""Goddess Prayer (skill gacha) decoder + Stellatie planner.  Python 3, stdlib only.

Run:  python scripts\goddess_prayer.py C:\Github\SXS\data [profession] [target_rank] [runs]
      profession   default Fashi (mage, Class I).  Any TbProfessionBaseInfo.Profession name.
      target_rank  default 9 (top of Orange).  Skill rank 1..34, see TbSkillRankInfo.
      runs         Monte Carlo runs, default 1500.

Labels in the printed text:  [V] read straight from a client table / client code,
                             [C] my reading of client code,   [I] inference (server logic is not in the client),
                             [U] unknown.
Read-only: uses data\json and decompiled facts only.
"""
import json, os, random, statistics, sys
sys.path.insert(0, os.path.dirname(__file__))
from sxs_common import Data, data_dir

D = Data(data_dir())
prof_name = sys.argv[2] if len(sys.argv) > 2 else 'Fashi'
target_rank = int(sys.argv[3]) if len(sys.argv) > 3 else 9
RUNS = int(sys.argv[4]) if len(sys.argv) > 4 else 1500

T = {n: D.j(n) for n in ['TbGachaInfo', 'TbChestInfo', 'TbRewardRuleInfo', 'TbRandomRewardInfo', 'TbItemInfo',
                         'TbProfessionBaseInfo', 'TbSkillRankInfo', 'TbGachaPityProbabilityInfo',
                         'TbProfessionLevelCostInfo', 'TbAchievementRawInfo']}
items = {r['ClassId']: r for r in T['TbItemInfo']}
prof = {r['Profession']: r for r in T['TbProfessionBaseInfo']}
rank = {r['Rank']: r for r in T['TbSkillRankInfo']}
rand = {r['Id']: r for r in T['TbRandomRewardInfo']}
chest = {r['ClassId']: r for r in T['TbChestInfo']}
QN = {'Blue': 'Rare', 'Purple': 'Epic', 'Orange': 'Legendary', 'Gold': 'Gold?', 'White': 'shard'}


def hdr(s):
    print('\n' + '=' * 8, s)


# ---------------------------------------------------------------- 1 pools
hdr('1. What a prayer is  [V tables]')
for g in T['TbGachaInfo']:
    if g['GachaType'] in ('Skill', 'SkillSenior'):
        c = chest[g['ChestId']]
        print(f"{g['GachaType']:12} chest {g['ChestId']} cost item {g['CostItemId']} ({D.nm(g['CostItemId'])}) x{c['CostItems']}"
              f"  rule {c['RewardRules']}  score item {g['RewardScoreId']} ({D.nm(g['RewardScoreId'])}) +{c['Rewards']}  open counts {c['OpenCounts']}")
base = [r for r in T['TbRewardRuleInfo'] if r['Id'] == 20000][0]
print('Rule 20000 (identical to 21000, Premium):')
for it, w, idx in zip(base['IdList'], base['WeightList'], base['IndexMininum']):
    rr = rand[it]
    print(f"  item {it} {D.nm(it) or ''}: weight {w/100:.0f}%  pity index {idx}  -> {rr['ItemTypes']} {rr['Quality']} x{rr['MinCount']}"
          f"{'  filter ' + str(rr['ItemFilters']) if rr['ItemFilters'] else ''}")
print('Published effective rates, TbGachaPityProbabilityInfo (per 10,000) [V]:',
      {r['Quality']: r['PityProbability'] for r in T['TbGachaPityProbabilityInfo'] if r['GachaType'] == 'Skill'})
print('UI text [V]: guaranteed Rare+ every 10, Epic+ every 30, Legendary every 70; pity resets when you get that quality; counters shared across classes, '
      'separate for Standard vs Premium.')
print('Dup conversion [V UI text]: Rare 10 shards, Epic 30, Legendary 90 (= TbSkillRankInfo.Piece of the first rank of that quality).')

# ---------------------------------------------------------------- 2 rule family
hdr(f'2. Class-specific rules for {prof_name}  [V table, meaning I]')
pi = prof[prof_name]
print('Rank (Class)', pi['Rank'], ' PrePro', pi['PrePro'], ' badge item', pi['BadgeClassId'], D.nm(pi['BadgeClassId']), ' GachaPityRewardInfo', pi['GachaPityRewardInfo'])
for gt, (ids, lim) in pi['GachaPityRewardInfo'].items():
    cum = 0
    for rid, l in zip(ids, lim):
        cum = None if l < 0 else (cum + l)
        r = [x for x in T['TbRewardRuleInfo'] if x['Id'] == rid][0]
        print(f"  {gt:11} rule {rid} used until cumulative count {cum}: legendary slot {r['IdList'][0]} epic {r['IdList'][1]} rare {r['IdList'][2]} shard {r['IdList'][3]}  pity idx {r['IndexMininum']}")
        for slot in r['IdList']:
            rr = rand[slot]
            print(f"       {slot}: {rr['Quality']} {rr['ItemTypes']} filter {[f.get('Profession') for f in rr['ItemFilters']]} fixed list {rr['IdList']}")
print('[I] reading: a profession has a ramp of rule sets. Early pulls of that class use a "newbie" rule (fixed good skills, tighter pity: Class I = 20002 for 10 pulls, '
      '20020 until 30), then the class-only rule. Counter semantics are server side (TryGetProfessionPityRewardId has no client caller).')
print('[V] game settings: SkillGachaNewbieTimes 20 (no client reader found).')

# ---------------------------------------------------------------- 3 skills per class
hdr('3. Skills per class (TbProfessionBaseInfo.Skills x item quality)  [V]')
def skill_table(p):
    out = {}
    for s in prof[p]['Skills']:
        it = items[s]
        out.setdefault((it['ItemType'], it['Quality']), []).append(s)
    return out
chain = []
p = prof_name
while p != 'None':
    chain.append(p)
    p = prof[p]['PrePro']
for p in chain:
    st = skill_table(p)
    summ = {f'{k[0][:3]}/{k[1]}': len(v) for k, v in sorted(st.items())}
    print(f'  {p:14} class {prof[p]["Rank"]}  {len(prof[p]["Skills"])} skills  {summ}')
print('  Loadout: 4 active + 4 passive slots (TbGameSettings.SkillTypes) [V]; 7 loadout plans.')

# ---------------------------------------------------------------- 4 ranks
hdr('4. Skill ranks: shards, badges  [V]  (Piece is CUMULATIVE: rank-up r->r+1 costs Piece[r+1]-Piece[r])')
print('rank quality   cumulative shards   badges(cum)   step shards')
for r in range(1, 35):
    q = rank[r]
    step = q['Piece'] - rank[r - 1]['Piece']
    if r in (1, 2, 3, 5, 6, 9, 10, 15, 16, 23, 24, 34):
        print(f"{r:4} {q['Quality']:8} {q['Piece']:10} {q['Badge']:12} {step:12}")
print('Badge = Piece/5 at every rank (V). First rank of Blue/Purple/Orange needs 10/30/90 shards = a skill drop.')
print('CostMoney is 0 at every rank (V): rank-ups cost shards only.  Evolution is by rank: Blue 1-2, Purple 3-5, Orange 6-9, Gold 10-15, Red 16-23, Rainbow 24-34.')
print('Class badges: ProfessionSkillBadgeRewarder pays rank[r].Badge once per rank per skill of that class into the class badge item, claimed when that class panel opens [C].')

# ---------------------------------------------------------------- 5 class levels
hdr('5. Badges -> class level  [V TbProfessionLevelCostInfo]')
lv = sorted([r for r in T['TbProfessionLevelCostInfo'] if r['Profession'] == prof_name], key=lambda r: r['Level'])
cum = 0
cums = {}
for r in lv:
    cum += sum(r['UpgradeCost'].values())
    cums[r['Level']] = cum
print(f"{prof_name}: levels 2..{lv[-1]['Level']}, total {cum} badges. Cumulative: L18 {cums[18]}, L20 {cums[20]}, L25 {cums[25]}, L30 {cums[30]}, L40 {cums[40]}, L50 {cums[50]}")
print('Per-level cost at 21..30:', [sum(r['UpgradeCost'].values()) for r in lv if 21 <= r['Level'] <= 30])
print('Promotion to Class II needs previous class level 18 and total class level 20 [V]; total = sum of all unlocked class levels [C].')
for p2 in ('Shushi', 'Xianzhe', 'Doushi', 'Huwei'):
    pc = prof[p2]['PromoteConditon']
    print(f"  {p2}: needs {pc['Profession']} level {pc['ProfessionLevel']} / total {pc['TotalProfessionLevel']}")

# ---------------------------------------------------------------- 6 pity validation and shards per pull
hdr('6. Expected shards per prayer')
pub = {r['Quality']: r['PityProbability'] / 1e4 for r in T['TbGachaPityProbabilityInfo'] if r['GachaType'] == 'Skill'}
PIECE = {'Blue': 10, 'Purple': 30, 'Orange': 90, 'White': 3}
e_pub = sum(pub[q] * PIECE[q] for q in pub)
print(f'Published rates {pub} -> {e_pub:.2f} shard-equivalents per prayer [V rates, I that each drop = its shard value]')

def sim_pity(variant, n=400000, seed=7):
    r = random.Random(seed)
    c = {'L': 0, 'E': 0, 'R': 0}
    cnt = [0, 0, 0, 0]
    for _ in range(n):
        for k in c: c[k] += 1
        x = r.random() * 100
        q = 0 if x < 1 else 1 if x < 8 else 2 if x < 30 else 3
        if c['L'] >= 70: q = 0
        elif c['E'] >= 30 and q > 1: q = 1
        elif c['R'] >= 10 and q > 2: q = 2
        if variant == 'exact':
            if q == 0: c['L'] = 0
            elif q == 1: c['E'] = 0
            elif q == 2: c['R'] = 0
        else:  # reset on that quality or better
            if q <= 0: c['L'] = 0
            if q <= 1: c['E'] = 0
            if q <= 2: c['R'] = 0
        cnt[q] += 1
    return [v / n for v in cnt]
for v in ('exact', 'better'):
    s = sim_pity(v)
    e = s[0] * 90 + s[1] * 30 + s[2] * 10 + s[3] * 3
    print(f'  my pity sim "{v}": Legendary {s[0]*100:.2f}% Epic {s[1]*100:.2f}% Rare {s[2]*100:.2f}% shard {s[3]*100:.2f}%  -> {e:.2f} shards/prayer')
print('  The table shows 2.41/7.90/24.00/65.69. My simple counters do not reproduce it exactly [U why]; I use the published rates, with the sim as the low end (about 8.5).')
E_SHARD = e_pub
print(f'  Use {E_SHARD:.2f} shards per Stellatie (range about 8.5-8.9).  Badges per Stellatie if every shard is ranked into the class: {E_SHARD/5:.2f}.')

# rebates
hdr('7. Rebates from prayer counts and score  [V achievements]')
ach = T['TbAchievementRawInfo']
for typ, label in (('SkillGachaScoreCount', 'Standard score (1 point per prayer)'), ('SkillGacha', 'Standard prayer count')):
    rows = [r for r in ach if r['AchievementType'] == typ]
    print(label, ':', [(r['CompleteParams'] or r['CycleIncrementParams'], r['Reward']) for r in rows][:8], '...')
print('Net: after 250 Standard prayers, every 50 prayers pays 5 Covenite (item 118) = 5 Premium prayers -> +10% prayers [V]. 200 points gives one Class I Skill Selection Chest (6800, pick 1 of 16 Class I skills) [V].')
print('Count rewards: each 10 Standard prayers after the first 70 pay 2 Rare/Epic/Legendary Auroral Badges (items 301-303) in a repeating pattern [V]; ~3% of the Dawnium spent at Vault prices [C].')
print('Premium: same rates, pool = exactly the class you pick, +1 point per prayer in item 253, every 50 points pays 1 Skill Shard Voucher (item 4) [V].')

# ---------------------------------------------------------------- 8 Monte Carlo
hdr(f'8. Monte Carlo: Standard prayers until the {prof_name} line of 8 Orange skills reach rank {target_rank}  [I model]')
pool = prof[prof_name]['Skills']
byq = {}
for s in pool:
    byq.setdefault(items[s]['Quality'], []).append(s)
orange = byq.get('Orange', [])
print(f'  pool {len(pool)} skills ({ {q: len(v) for q, v in byq.items()} }); loadout = the {len(orange)} Orange skills')
need = rank[target_rank]['Piece']
print(f'  each loadout skill needs {need} cumulative shards (rank {target_rank} {rank[target_rank]["Quality"]}); total {need*len(orange)}')
def run(rng):
    sh = {s: 0 for s in pool}
    pulls = 0
    tiers = [('Orange', pub['Orange']), ('Purple', pub['Purple']), ('Blue', pub['Blue']), ('White', pub['White'])]
    while True:
        pulls += 1
        x = rng.random()
        acc = 0
        for q, p in tiers:
            acc += p
            if x < acc:
                break
        if q == 'White':
            sh[rng.choice(pool)] += 3
        else:
            sh[rng.choice(byq[q])] += PIECE[q]
        if all(sh[s] >= need for s in orange):
            return pulls
rng = random.Random(11)
res = sorted(run(rng) for _ in range(RUNS))
print(f'  prayers: mean {statistics.mean(res):.0f}  median {res[len(res)//2]}  p10 {res[len(res)//10]}  p90 {res[9*len(res)//10]}')
print(f'  = Stellatie same numbers; Dawnium at 100 per Stellatie: mean {statistics.mean(res)*100:,.0f}  (income ~370/day -> {statistics.mean(res)*100/370:.0f} days if ALL Dawnium went here)')
share = (pub['Orange'] * 90 + 3 * pub['White'] * len(orange) / len(pool)) / E_SHARD
print(f'  only {share*100:.0f}% of shards land on the 8 loadout skills; the rest still convert to badges at 0.2 each if you rank them up.')
print('  Quick table, prayers to rank R for all 8 Orange (mean):')
for R in (6, 7, 9, 10, 12, 15):
    need = rank[R]['Piece']
    rr = random.Random(R)
    xs = [run(rr) for _ in range(max(200, RUNS // 5))]
    print(f'    rank {R:2} ({rank[R]["Quality"]:6}) {need:4} shards each: mean {statistics.mean(xs):6.0f} prayers')
print('\nDone. Notes: notes\\goddess_prayer.md')
