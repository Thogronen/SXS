r"""Companion gift Affinity by source and island, split by gift kind.  Usage: python scripts\gift_income.py
Points = TbNpcGiftInfo value (preferred x1.25 not applied). Island = TbNpcInfo / adventure MapGroupId.
Reads data\sxs.db and sim_port\data\planner_model.json (events, commissions, region loot, Vault)."""
import collections, json, sqlite3

db = sqlite3.connect('data/sxs.db'); q = lambda s, *a: db.execute(s, a).fetchall()
m = json.load(open('sim_port/data/planner_model.json', encoding='utf-8'))
G = {i: f for i, f in q('select ClassId,Friendship from TbNpcGiftInfo') if 1100 <= i < 1140}
ANY = {53000: 160, 53001: 800, 53002: 2400}           # random-gift placeholders, one colour each
KINDS = ['Book', 'Valuables', 'Daily goods', 'Flower', 'any']


def add(acc, key, items, scale=1.0):
    for i, n in items:
        i = int(i)
        if i in G:
            acc[key][(i - 1100) // 10] += G[i] * n * scale
        elif i in ANY:
            acc[key][4] += ANY[i] * n * scale
        elif str(i) in m['chests']:                   # other chests: fixed gifts, plus the pick's average
            c = m['chests'][str(i)]
            add(acc, key, c['give'].items(), n * scale)
            for option in c['choose']:
                add(acc, key, option.items(), n * scale * c['picks'] / len(c['choose']))


def table(title, acc):
    print(f'\n## {title}\n{"":16}' + ''.join(f'{k:>12}' for k in KINDS) + f'{"total":>10}')
    for key, v in sorted(acc.items()):
        print(f'{str(key):16}' + ''.join(f'{x:12.0f}' for x in v) + f'{sum(v):10.0f}')
    print(f'{"all":16}' + ''.join(f'{sum(v[i] for v in acc.values()):12.0f}' for i in range(5)) + f'{sum(map(sum, acc.values())):10.0f}')


def new():
    return collections.defaultdict(lambda: [0.0] * 5)


# companion talk rewards, by the island of the companion (9 = the starting companions)
talk_of = {}
for nid, group, dlg, wait in q('select Id,MapGroupId,Dialogues,WaitMeetCondition from TbNpcInfo'):
    if not json.loads(wait or '{}').get('Ids'):              # not met on a map: summoned, alternate or crossover
        group = f'{group:02d} special'
    else:
        group = f'{group:02d} met on map'
    for d in json.loads(dlg or '[]') if (dlg or '').startswith('[') else []:
        talk_of[d] = group
acc = new(); lost = 0
for cid, rw in q('select ClassId,RewardItem from TbNpcDialogueInfo'):
    items = json.loads(rw or '{}').items() if rw else []
    if cid in talk_of:
        add(acc, talk_of[cid], items)
    else:
        lost += sum(G.get(int(i), 0) * n for i, n in items)
table('Companion talks, once, by island', acc); print('talk gifts with no companion:', lost)

flows = lambda table_: q('select row_id,item_id,amount_min from item_flows where source_table=? and role="reward"', table_)
acc = new()
adv = {s: g for s, g in q('select StageId,MapGroupId from TbNpcAdventureInfo')}
stage = {s: (t, l) for s, t, l in q('select Id,Type,Level from TbStageInfo')}
demon = new()
for sid, i, n in flows('TbStageInfo'):
    sid = int(sid)
    if sid in adv:
        add(acc, adv[sid], [(i, n)])
    else:
        add(demon, f'{stage[sid][0]} L{int(stage[sid][1] // 30 * 30):03d}+', [(i, n)])
table('Companion adventure stages, once each, by island (season 3 on)', acc)
table('Other stages, once each, by stage level (30-wide bands)', demon)

acc = new()
kind = dict(q('select Id,AchievementType from TbAchievementRawInfo'))
for aid, i, n in flows('TbAchievementRawInfo'):
    add(acc, kind[int(aid)][:16], [(i, n)])
table('Achievements, once', acc)

acc = new()
for season, day, items in m['events']:
    key = (season, '' if season else ('day 1-13' if day <= 13 else 'day 14+'))
    add(acc, str(key), items)
table('Free event claims in the planner model (season 0 = server days)', acc)

acc = new()
for r in m['regions']:
    add(acc, r['map'], [(i, n) for i, n, _ in r['loot']])
    for f in r['fights']:
        add(acc, r['map'], [(i, n) for i, n, _ in f['loot']])
table('Exploring (region loot and fights in the model)', acc)

acc = new()
for t in m['daily_tasks']:
    add(acc, 'daily tasks', t['items'])
for d, items in m['daily_login'].items():
    add(acc, 'daily login (all days)', items.items())
table('Daily tasks (per day) and daily login', acc)

print('\n## Commissions, affinity given directly (4 orders a day, weighted over entered islands), per island')
tot = collections.defaultdict(float)
for c in m['commissions']:
    tot[c['map']] += c['weight']
for mp in sorted(tot):
    rows = [c for c in m['commissions'] if c['map'] == mp]
    print(mp, 'affinity per order %.0f, per day if only this island %.0f' % (
        sum(c['affinity'] * c['weight'] for c in rows) / tot[mp], 4 * sum(c['affinity'] * c['weight'] for c in rows) / tot[mp]))

print('\n## Shops')
for sid, cur, iid, cnt, price, limit in q('''select s.Id,g.Currency,g.ItemId,g.Count,g.OriginalPrice,g.Id from TbShopInfo s,
        json_each(s.FixedGoodsList) e join TbShopGoodsInfo g on g.Id=e.value where g.ItemId between 1100 and 1135 and s.Id<500'''):
    print(f'island shop {sid}: item {iid} x{cnt} = {G[iid] * cnt:.0f} affinity for {price} of currency {cur} ({KINDS[(iid - 1100) // 10]})')
print('Vault free refresh [chance a day, affinity if offered, Dawnium]:', m['vault'].get('vault_comp_gifts'))
