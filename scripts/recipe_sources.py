"""Writes data/recipe_sources.csv: where each recipe can be obtained (shop price, commission odds). Reads data/sxs.db."""
import sqlite3, json, re, csv
c = sqlite3.connect('data/sxs.db')
rec = {r[0]: (r[1], r[2]) for r in c.execute("select id,name,quality from items where type='CookingFormula'")}
shop = {}
for it, p, cu, cond in c.execute("select ItemId,OriginalPrice,Currency,Condition from TbShopGoodsInfo"):
    if it in rec:
        m = re.search(r'"MapClassId":(\d+)', cond or '')
        shop.setdefault(it, []).append((p, cu, int(m.group(1)) if m else ''))
tg = {r[0]: r[1] for r in c.execute("select ClassId,GroupId from TbTaskInfo")}
com = {}
for it, t, n in c.execute("select item_id,row_id,note from item_flows where source_table='TbTaskInfo' and role='reward' and item_id in (%s)" % ",".join(map(str, rec))):
    m = re.search(r'rule (\d+) .*pick=(\d+)%', n)
    com.setdefault(it, {'rule': m.group(1), 'tasks': set()})['tasks'].add(int(t))
weights = {r[0]: (json.loads(r[1]), json.loads(r[2])) for r in c.execute("select Id,IdList,WeightList from TbRewardRuleInfo where Id between 3100 and 3107")}
fixed = {r[0] for r in c.execute("select item_id from item_flows where source_table='TbFixedRewardInfo' and item_id in (%s)" % ",".join(map(str, rec)))}
with open('data/recipe_sources.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(['recipe_id', 'recipe', 'quality', 'shop_price', 'shop_currency_id', 'shop_map_class_gate', 'commission_group', 'commission_rule', 'odds_per_commission_pct', 'commission_tasks_in_group', 'other_source'])
    for it, (nm, q) in sorted(rec.items(), key=lambda x: x[0]):
        s = shop.get(it, [])
        sp = '|'.join(str(x[0]) for x in s); sc = '|'.join(str(x[1]) for x in s); sg = '|'.join(str(x[2]) for x in s)
        cm = com.get(it)
        if cm:
            ids, wt = weights[int(cm['rule'])]
            odds = round(100 * wt[ids.index(it)] / sum(wt), 1)
            grp = tg[next(iter(cm['tasks']))]
            row = [grp, cm['rule'], odds, len(cm['tasks'])]
        else:
            row = ['', '', '', '']
        w.writerow([it, nm, q, sp, sc, sg] + row + ['fixed reward' if it in fixed else ''])
print(len(rec))
