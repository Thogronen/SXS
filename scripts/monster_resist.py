"""What every monster resists and is weak to -> data\\monster_resistances.csv (table monster_resistances). python scripts\\monster_resist.py
Two sources, joined here for the first time:
  card  a passive such as "Wind Elemental" (20% less Wind DMG, 20% more Fire DMG); values from its status (FightStatusDamageElement), checked against the in-game text
  stat  per-element resistance factors on the monster's own stats (TbMonsterGroupInfo.PropCfg), turned into damage with the game's formula at its stat curve, level 70, Expert I
<element>_taken = damage taken from that element compared with the average of the five on the same monster: 1.2 = 20% more, 0.8 = 20% less, 0 = immune. The bonus cards stand on their own; the stat part is small.
Not in here: resistance that changes during a fight, and Technique effects that lower RES."""
import csv, json, os, re, sqlite3, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, os.path.join(ROOT, 'sim_port', 'rules'))
sys.dont_write_bytecode = True
import graph as g, layout as LY
E = ['Wind', 'Water', 'Fire', 'Light', 'Dark']; EID = {100: 'Wind', 101: 'Water', 102: 'Fire', 103: 'Light', 104: 'Dark'}; LEVEL, RANK = 70, 'Silver1'
con = sqlite3.connect('file:' + os.path.join(ROOT, 'data', 'sxs.db') + '?mode=ro', uri=True)
T = {r['key_or_source']: re.sub('<[^>]+>', '', r['english']) for r in csv.DictReader(open(os.path.join(ROOT, 'data', 'strings_en_zh.csv'), encoding='utf-8-sig')) if r['key_or_source'].startswith('item_')}
card = {}
def read(p):
    if p not in card:
        o = {}
        try: ents = g.walk(p, 3)[1]
        except Exception: ents = {}
        for e, cs in ents.items():
            if 'FightStatusDamageElementComponent' in cs:
                for x in LY.decode(e, 'FightStatusDamageElement')['ElementInfos']:
                    if x['ElementType'] in EID: o[EID[x['ElementType']]] = round(1 - x['Value'], 4)
        tx = T.get(f'item_{p}_func_desc', ''); said = {}
        for n, w, el in re.findall(r'(\d+)% (less|higher) (\w+) DMG', tx): said[el] = 1 + int(n) / 100 * (1 if w == 'higher' else -1)
        for el in re.findall(r'immunity of (\w+) DMG', tx): said[el] = 0
        if said or o: assert {k: round(v, 4) for k, v in said.items()} == o, (p, said, o)
        card[p] = o
    return card[p]
curves = {}
need = {r[0]: r[1] for r in con.execute('select ID, LevelPropID from TbRolePropGroupInfo where SubRank=?', (RANK,))}
for l in open(os.path.join(ROOT, 'data', 'level_props.csv'), encoding='utf-8'):
    a = l.split(',')
    if a[1] == str(LEVEL) and a[0] in {str(x) for x in need.values()}: curves.setdefault(int(a[0]), {})[a[2]] = float(a[3])
rows, ms = [], {r[0]: r[1:] for r in con.execute('select Id, coalesce(CustomTypeName_en, ""), Memo_en, MonsterType from TbMonsterInfo')}
for m, grp, cfg, pas, act in con.execute('select MonsterId, GroupNo, PropCfg, PassiveSkills, ActiveSkills from TbMonsterGroupInfo order by 1, 2'):
    if m not in ms: continue      # a group without a monster
    cfg = json.loads(cfg); F, cv = cfg['PropFactors'], curves.get(need.get(cfg['PropGroupId']), {}); P = [p for p in json.loads(pas or '[]') if read(p)]; mul = {e: 1.0 for e in E}
    for p in P:
        for e, v in card[p].items(): mul[e] *= v
    base = cv.get('BaseElementAdd') or cv.get('BaseElementReduce') or 0; bm = cv.get('BaseElementMaster') or 0
    def cut(x): return 1 / (1 + (x * cv.get('WindDamageReduce', 0) / base if base else 0) + (F.get('ElementResistance', 0) / 1e4 * cv.get('ElementResistance', 0) / bm if bm else 0))
    fac = [F.get(e + 'DamageReduce', 0) / 1e4 for e in E]; tk = [round(mul[e] * cut(f) / cut(sum(fac) / 5), 3) for e, f in zip(E, fac)]
    hits = []
    for s in json.loads(act or '[]'):
        for el in re.findall(r'(Physical|Wind|Water|Fire|Light|Dark)(?= (?:DMG|damage)|,)', T.get(f'item_{s}_func_desc', '')):
            if el not in hits: hits.append(el)
    rows.append([m, grp, ms[m][1] or ms[m][0], ms[m][2], *tk, ' '.join(e for e, t in zip(E, tk) if t >= 1.05), ' '.join(e for e, t in zip(E, tk) if 0 < t <= .95), ' '.join(e for e, t in zip(E, tk) if t == 0), ' '.join(hits), ' + '.join(T.get(f'item_{p}_name', '?') for p in P), ' '.join(map(str, P)), *fac])
f = os.path.join(ROOT, 'data', 'monster_resistances.csv')
with open(f, 'w', newline='', encoding='utf-8') as fh:
    w = csv.writer(fh); w.writerow(['monster_id', 'group_no', 'name', 'type', *(e.lower() + '_taken' for e in E), 'weak_to', 'resists', 'immune_to', 'attacks_with', 'card', 'card_ids', *(e.lower() + '_stat' for e in E)]); w.writerows(rows)
print(len(rows), 'rows;', len({r[0] for r in rows if r[13]}), 'monsters with a card;', len({r[0] for r in rows if r[9]}), 'weak;', 'biggest stat-only swing', max(abs(r[4 + i] - 1) for r in rows if not r[13] for i in range(5)), '; cards', {T[f'item_{p}_name']: v for p, v in card.items() if v})
