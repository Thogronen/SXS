r"""List a shop's daily goods (groups, picks, goods, price per unit).
Usage: python scripts\shops.py C:\Github\SXS\data <shop_id> [shop_id ...]   (1 = General, 2 = Vault)
Group semantics (TbShopInfo): each GroupId in GroupIdList offers GroupRandomCounts[i] goods picked by Weight from the group's ShopGoodsList; FixedGoodsList is always offered.
Goods: Inventory = purchases per refresh, Currency = item id used to pay, OriginalPrice = price for Count items."""
import sys, json
from sxs_common import Data, data_dir
D = Data(data_dir())
goods = {g['Id']: g for g in D.j('TbShopGoodsInfo')}
groups = {g['GroupId']: g for g in D.j('TbShopGoodsGroupInfo')}
shops = {s['Id']: s for s in D.j('TbShopInfo')}
def cond(c):
    if not c: return ''
    return ','.join(f'{k}={v}' for k, v in c.items() if k != 'Jumpable' and v not in (None, [], 0)) 
def line(g):
    gi = D.nm(g['ItemId']); cur = D.nm(g['Currency'])
    unit = g['OriginalPrice'] / max(g['Count'], 1)
    inv = g['Inventory']
    c = cond(g.get('Condition')); b = cond(g.get('BuyCondition'))
    return f"    - good {g['Id']}: {g['Count']} x {gi} ({g['ItemId']}) for {g['OriginalPrice']:g} {cur}, {unit:.4g} {cur}/unit, stock {inv}, weight {g['Weight']}" + (f", show if [{c}]" if c else '') + (f", buy if [{b}]" if b else '')
for sid in map(int, sys.argv[2:]):
    s = shops[sid]
    print(f"\n## Shop {sid} type {s['Type']} refresh {s['RefreshCycleType']} user refresh {s['UserRefresh']} limit {s['RefreshCountsLimit']} costs {s['RefreshPriceBase']} item {s['RefreshCurrency'][:1]}")
    if s['FixedGoodsList']:
        print('  fixed goods:')
        for gid in s['FixedGoodsList']: print(line(goods[gid]))
    for gid, n in zip(s['GroupIdList'], s['GroupRandomCounts']):
        g = groups[gid]
        print(f"  group {gid}: picks {n} of {len(g['ShopGoodsList'])}" + (f" [group needs {cond(g.get('Condition'))}]" if cond(g.get('Condition')) else ''))
        for x in g['ShopGoodsList']: print(line(goods[x]))
