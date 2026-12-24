"""Upgrade costs per level for skills, equipment, pets and relics (read-only on data/sxs.db).

Writes data/upgrade_costs.csv (one row per level step, with cumulative cost) and
data/upgrade_cap_cumulative.csv (cumulative cost to reach each rank's cap per system) and
data/relic_star_costs.csv (star-up pieces by quality).
Convention (code-read, GetAllCostItem / GetUpgradeAllMaterials): row Level L = cost to REACH level L from L-1.
Cumulative cost to reach level L = sum of rows 2..L (everything starts at level 1).
Bless rows: cost to reach bless level n (total level = tier base cap + n). Costs are per slot (skill slot, equipment piece,
pet, relic slot); counts of slots are engine inputs (relic slots = 4, TbGameSettings.TreasureMaxSlotCount; equipment 5 pieces).
"""
import csv, json, os, sqlite3, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
con = sqlite3.connect('file:' + os.path.join(ROOT, 'data', 'sxs.db').replace('\\', '/') + '?mode=ro', uri=True)
con.row_factory = sqlite3.Row
Q = lambda s, a=(): con.execute(s, a).fetchall()
J = lambda x, d=None: (json.loads(x) if isinstance(x, str) and x else d)
names = {r['id']: r['name'] for r in Q('select id,name from items')}
rank_name = {}
with open(os.path.join(ROOT, 'data', 'game_names.csv'), encoding='utf-8-sig') as f:
    for r in csv.DictReader(f):
        if r['group'] in ('rank', 'rank_tier'):
            rank_name[r['file_name']] = r['game_name']
rn = lambda x: rank_name.get(x, x)
COLS = [('rolla', 1), ('battle_essence', 42200), ('raw_ore', 41300), ('refined_ore', 41301), ('chrono_sand', 41400), ('rare_chrono_sand', 41401), ('epic_chrono_sand', 41402), ('pet_exp', -1)]
KEYS = [c for c, _ in COLS]
ID2COL = {i: c for c, i in COLS}


def vec(d):
    v = collections.Counter()
    for k, n in (d or {}).items():
        v[ID2COL.get(int(k), 'other:%s' % names.get(int(k), k))] += n
    return v


def row_out(system, kind, tier, lvl_total, step, cost, cum):
    o = dict(system=system, kind=kind, tier=tier, target_level=lvl_total, bless_index=step if kind == 'bless' else '')
    for k in KEYS:
        o[k] = cost.get(k, 0)
    o['other_cost'] = json.dumps({k[6:]: v for k, v in cost.items() if k.startswith('other:')}, ensure_ascii=False)
    for k in KEYS:
        o['cum_' + k] = cum.get(k, 0)
    o['cum_other'] = json.dumps({k[6:]: v for k, v in cum.items() if k.startswith('other:')}, ensure_ascii=False)
    return o


caps = {}   # subrank -> top row (bless 0) and max-bless row
for r in Q('select * from TbSystemLevelLimitInfo order by rowid'):
    caps.setdefault(r['SubRank'], []).append(r)
tier_of = lambda s: s.split('_')[0].rstrip('0123456789') if not s.startswith('Godtouched') else s.split('_')[0][:-1] + s.split('_')[0][-1]
tier_of = lambda s: ('Godtouched1' if s.startswith('Godtouched1') else s.rstrip('0123456789').rstrip('_'))
TIERS = ['Silver', 'Gold', 'Saint', 'Legend', 'Angel', 'Godtouched1']
tier_top = {'Silver': 'Silver3', 'Gold': 'Gold3', 'Saint': 'Saint3', 'Legend': 'Legend3', 'Angel': 'Angel3', 'Godtouched1': 'Godtouched1_3'}

out = []
base = {}   # system -> {level: vec}
bless = {}  # system -> {tier: {n: vec}}
# skills
base['skill'] = {r['Level']: vec(J(r['LevelCostItems'])) for r in Q('select * from TbSkillSlotUpgradeMaterialInfo')}
bless['skill'] = collections.defaultdict(dict)
for r in Q('select * from TbSkillSlotUpgradeBlessInfo'):
    bless['skill'][r['Rank']][r['BlessLevel']] = vec(J(r['LevelCostItems']))
# equipment (same cost for all 5 slots: Weapon, Helmet, Clothes, Boot, Off-Hand)
base['equip'] = {r['UpgradeLevel']: vec(J(r['Items'])) for r in Q('select * from TbEquipUpgradeMatInfo')}
bless['equip'] = collections.defaultdict(dict)
for r in Q('select * from TbEquipUpgradeBlessMatInfo'):
    bless['equip'][r['Rank']][r['BlessLevel']] = vec(J(r['Items']))
# relics
base['relic'] = {r['Level']: vec(J(r['Materials'])) for r in Q('select * from TbTreasureLevelInfo')}
bless['relic'] = collections.defaultdict(dict)
for r in Q('select * from TbTreasureBlessInfo'):
    bless['relic'][r['Rank']][r['BlessLevel']] = vec(J(r['LevelCostItems']))
# pets: EXP only. base cumulative from TbLevelExp id 2 (index = level), bless cumulative from TbPetUpgradeBlessInfo.Exp
pet_cum = J(Q('select Exp from TbLevelExp where Id=2')[0]['Exp'])
base['pet'] = {l: vec({}) for l in range(2, len(pet_cum))}
for l in base['pet']:
    base['pet'][l] = collections.Counter({'pet_exp': pet_cum[l] - pet_cum[l - 1]})
bless['pet'] = collections.defaultdict(dict)
prev = collections.defaultdict(int)
for r in Q('select Rank,BlessLevel,Exp from TbPetUpgradeBlessInfo order by Rank,BlessLevel'):
    bless['pet'][r['Rank']][r['BlessLevel']] = collections.Counter({'pet_exp': r['Exp'] - prev[r['Rank']]})
    prev[r['Rank']] = r['Exp']


def add(c1, c2):
    o = collections.Counter(c1)
    o.update(c2)
    return o


def cum_base(system, upto):
    c = collections.Counter()
    for l in range(2, upto + 1):
        c = add(c, base[system].get(l, {}))
    return c


def cum_bless(system, tier, upto):
    c = collections.Counter()
    for n in range(1, upto + 1):
        c = add(c, bless[system][tier].get(n, {}))
    return c


syscol = {'skill': ('SkillLevel', 'SkillBlessLevel'), 'equip': ('EquipLevel', 'EquipBlessLevel'),
          'pet': ('PetLevel', 'PetBlessLevel'), 'relic': ('TreasureLevel', 'TreasureBlessLevel')}
for s in base:
    c = collections.Counter()
    for l in sorted(base[s]):
        if l < 2 and s != 'x':
            continue
        c = add(c, base[s][l])
        out.append(row_out(s, 'base', '', l, '', base[s][l], c))
    for t in TIERS:
        c = collections.Counter()
        bc = caps[tier_top[t]][0][syscol[s][0]]
        maxb = max(r[syscol[s][1]] for r in caps[tier_top[t]])
        for n in sorted(bless[s][t]):
            if n > maxb:
                break
            c = add(c, bless[s][t][n])
            out.append(row_out(s, 'bless', rn(t), bc + n, n, bless[s][t][n], c))
with open(os.path.join(ROOT, 'data', 'upgrade_costs.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
    w.writeheader()
    w.writerows(out)

# cumulative cost to reach each rank cap (bless 0) and each tier's max-bless cap, per slot
cc = []
for sub, rows in caps.items():
    bl0 = [r for r in rows if r['PlayerBlessLevel'] == 0]
    top = bl0[-1]
    for s in base:
        cap = top[syscol[s][0]]
        cc.append(dict(rank=rn(sub), system=s, state='base cap', cap_level=cap, **{k: v for k, v in zip(KEYS, [cum_base(s, cap).get(k, 0) for k in KEYS])}))
    t = tier_of(sub)
    if t in tier_top and tier_top[t] == sub:
        mb = max(rows, key=lambda r: r['PlayerBlessLevel'])
        for s in base:
            cap_b = mb[syscol[s][1]]
            cap = top[syscol[s][0]]
            c = add(cum_base(s, cap), cum_bless(s, t, cap_b))
            cc.append(dict(rank=rn(sub), system=s, state='max bless (player bless %d)' % mb['PlayerBlessLevel'], cap_level=cap + cap_b,
                           **{k: c.get(k, 0) for k in KEYS}))
with open(os.path.join(ROOT, 'data', 'upgrade_cap_cumulative.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=['rank', 'system', 'state', 'cap_level'] + KEYS)
    w.writeheader()
    w.writerows(cc)

# relic stars
with open(os.path.join(ROOT, 'data', 'relic_star_costs.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(['quality', 'star', 'cumulative_pieces', 'cumulative_special_pieces', 'materials'])
    for r in Q('select * from TbTreasureUpgradeInfo order by rowid'):
        w.writerow([r['Quality'], r['Star'], r['PieceCount'], r['SpecialPieceCount'], r['Materials'] or ''])
print(len(out), len(cc))
