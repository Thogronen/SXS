"""Dish and merge value tables for the engine. Reads data/sxs.db and data/level_props.csv.
Writes data/dish_values.csv, data/merge_values.csv."""
import sqlite3, json, csv
c = sqlite3.connect('data/sxs.db')
price = {}
for cid, p in c.execute("select ClassId, Price from TbItemInfo"):
    p = json.loads(p) if p else {}
    price[cid] = p
rank = dict(c.execute("select ClassId, Rank from TbItemInfo"))
qual = dict(c.execute("select ClassId, Quality from TbItemInfo"))
name = dict(c.execute("select id, name from items"))
lp = {}
for r in csv.DictReader(open('data/level_props.csv')):
    lp[(int(r['class_id']), int(r['level']), r['prop'])] = int(r['value_raw'])
def dv(i):   # Dawnium value; Rolla-priced items converted at the table Price (kept apart)
    p = price.get(i, {}); return p.get('2', 0), p.get('1', 0)
tiers = [(1, 10, 1.0), (11, 30, .5), (31, 50, .2)]
def total_pct(per, uses):
    t = 0
    for a, b, e in tiers:
        t += max(0, min(uses, b) - a + 1) * e * per
    if uses > 50: t += (uses - 50) * .05 * per
    return t
out = []
for did, mats, typ, eff in c.execute("select Id, Materials, Type, EffectInfos from TbCookingInfo where Type='Buff'"):
    e = json.loads(eff)
    if 'Prop' not in e: continue
    m = json.loads(mats)
    if not m: continue   # starter / event dishes have no recipe
    pid = e['Prop']['PropId']; types = e['Prop']['PropTypes']; rk = rank[did]
    ing_d = sum(dv(int(k))[0] * n for k, n in m.items()); ing_r = sum(dv(int(k))[1] * n for k, n in m.items())
    for pt in types:
        per = lp.get((pid, rk, pt), 0) / 10000      # fraction of base stat per full-efficiency use
        out.append(dict(dish_id=did, dish=name[did], quality=qual[did], stat=pt, pct_per_use=per*100,
            ingredient_value_dawnium=ing_d, ingredient_rolla=ing_r, dish_value_dawnium=dv(did)[0],
            pct_10_uses=total_pct(per*100, 10), pct_30_uses=total_pct(per*100, 30), pct_50_uses=total_pct(per*100, 50),
            value_per_pct_first10=round(ing_d/(per*100), 1) if per else None,
            value_per_pct_uses11_30=round(ing_d/(per*100*.5), 1) if per else None,
            ingredients=';'.join(f"{n}x{name[int(k)]}" for k, n in m.items())))
with open('data/dish_values.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
mrows = []
for pid, cnt, *_ in c.execute("select ProductId, Count from TbItemMergeInfo"):
    pass
for pid, cnt, m1, c1 in c.execute("select ProductId, Count, Material1, Count1 from TbItemMergeInfo"):
    inv = dv(m1); outv = dv(pid)
    mrows.append(dict(product_id=pid, product=name[pid], input_id=m1, input=name[m1], input_count=c1, output_count=cnt,
        input_value_dawnium=inv[0]*c1, input_value_rolla=inv[1]*c1, output_value_dawnium=outv[0]*cnt, output_value_rolla=outv[1]*cnt,
        input_price_json=json.dumps(price.get(m1)), output_price_json=json.dumps(price.get(pid))))
with open('data/merge_values.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(mrows[0])); w.writeheader(); w.writerows(mrows)
print(len(out), len(mrows))
