"""Partner affinity: rating per level and per Dawnium. Usage: python scripts\\affinity.py [curves|partners|bands]
Weights = TbPropCfgInfo.Score; percent props x base rating X (17,800 total, a quarter per base stat; rating_equip_relic.md s9, inferred)."""
import sqlite3, csv, json, sys, collections
X = 17800; db = sqlite3.connect('data/sxs.db'); q = db.execute
cfg = {r[0]: (r[1], json.loads(r[2]) if r[2] not in (None, 'null', '') else []) for r in q('select PropType,Score,ScoreBase from TbPropCfgInfo')}
curve = collections.defaultdict(dict)
for r in csv.reader(open('data/level_props.csv')):
    if r[0].isdigit() and 5000 <= int(r[0]) <= 5018: curve[int(r[0])].setdefault(int(r[1]), {})[r[2]] = int(r[3])
def rating(c, L):
    t = 0
    for p, v in curve[c].get(L, {}).items():
        score, base = cfg[p]
        t += score * v / 10000 * X / 4 * len(base) if base else score * v
    return t
aff = {l: e for l, e in q('select Level,FriendshipExp from TbNpcFriendshipLevelInfo where Id=8402')}
BANDS = [(1, 2), (2, 10), (10, 20), (20, 30), (30, 40), (40, 50), (50, 60), (60, 70), (70, 80), (80, 100)]
# affinity per Dawnium: 160 per 30 D sticker gift; Vault discount mean 0.8 / best 0.6 (PriceOffList); preferred category x1.25
APD = {'other': 160 / 24, 'preferred': 160 * 1.25 / 24, 'preferred, 40% off': 160 * 1.25 / 18}
tr = json.load(open('data/text/resolved_keys.json', encoding='utf-8'))['keys']
CAT = {'Book': 'Book 1100-1105', 'Valuables': 'Valuables 1110-1115', 'Commodity': 'Daily goods 1120-1125', 'Flower': 'Flower 1130-1135'}
def cond(i):
    r = q('select Condition from TbConditionInfo where ClassId=?', (i,)).fetchone()
    return json.loads(r[0]) if r else {}
def partners():
    for i, key, c, gift, wait, meet, role in q('select Id,NameKey,LevelPropId,PreferenceGiftType,WaitMeetCondition,CanMeetCondition,NpcRoleType from TbNpcInfo where CanDevelop=1'):
        w = json.loads(wait) or {}; w = cond(w['Ids'][0]) if 'Ids' in w else w
        yield dict(id=i, name=tr.get(key, {}).get('5eaa2fd3', key), curve=c, kind=role, gift=CAT[gift], map=w.get('MapClassId', ''),
                   region=w.get('Region', ''), r10=round(rating(c, 10)), r30=round(rating(c, 30)), r50=round(rating(c, 50)), r100=round(rating(c, 100)))
P = list(partners()); mode = sys.argv[1] if len(sys.argv) > 1 else 'bands'
if mode == 'partners':
    w = csv.DictWriter(sys.stdout, P[0].keys(), lineterminator='\n'); w.writeheader(); w.writerows(P)
elif mode == 'curves':
    for c in sorted({p['curve'] for p in P}):
        print(c, 'partners', sum(p['curve'] == c for p in P))
        for L in (2, 10, 20, 30, 40, 50, 100):
            print(f"  L{L:<3} rating {rating(c, L):6.0f} ", ' '.join(f'{k.replace("Percent", "%")}={v / 100 if k.endswith(("Percent", "Probability")) else v:g}' for k, v in curve[c].get(L, {}).items() if not k.startswith('Travel')))
else:
    print('X =', X, '| rating per Dawnium (Vault gift, mean price) by band; cost = D per partner for the band, preferred gift')
    for label, c in (('Special (5003/4, 5015/6)', (5003, 5004, 5015, 5016)), ('Common (5000-5014)', (5000, 5001, 5002, 5005, 5006, 5007, 5008, 5009, 5010, 5011, 5012, 5014))):
        ws = [(k, sum(p['curve'] == k for p in P)) for k in c]
        print(label)
        for a, b in BANDS:
            d = [rating(k, b) - rating(k, a) for k, _ in ws]; m = sum(x * n for x, (_, n) in zip(d, ws)) / sum(n for _, n in ws)
            da = aff[b] - aff[a]
            print(f'  L{a:>2}-{b:<3} +{m:5.0f} rating (range {min(d):.0f}-{max(d):.0f}) aff {da:6} cost {da / APD["preferred"]:6.0f} D | per 100 D: ' + ', '.join(f'{n} {100 * m / (da / v):.1f}' for n, v in APD.items()))
