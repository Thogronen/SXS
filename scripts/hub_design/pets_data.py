"""Data for the Pets board: every pet for every class on every island, and the real aptitude trees (game grid, costs, order). -> pets_data.json
Grid: TbPetAbilityGraphInfo. Costs: TbPetAbilityPropInfo. Page gates: UnlockCondition of each page's first node (rank), so pages belong to islands."""
import released
import json, os, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'scripts')); os.chdir(ROOT)
import pet_model as pm
b = pm.b
SHEET, _ = b.character('Shushi')
PAGES = {1: [1], 2: [2, 3], 3: [4, 5], 4: [6, 7], 5: [8], 6: [9], 7: [10]}
trees = {}
for typ, abil in (('Attacker', 4), ('Tank', 5), ('Assistance', 6)):
    rows = b.q("select NodeId,NextNodes,PageCode,json_extract(NodeShowParamsObj,'$.Prop') from TbPetAbilityInfo where ClassId=?", abil); rows = [r for r in rows if any(r[2] in p for p in PAGES.values())]      # pages of islands not listed above stay out
    grid = {}
    for pg, r, g in b.q("select PageNum,RowNum,GraphArray from TbPetAbilityGraphInfo where Id=?", abil):
        for c, n in enumerate(json.loads(g)):
            if n: grid[n] = (pg, r, c)
    cost = collections.defaultdict(list)
    for n, l, c in b.q("select NodeId,NodeLevel,CostItemList from TbPetAbilityPropInfo where ClassId=? order by NodeId,NodeLevel", abil):
        c = json.loads(c); d = {c[i] % 10: c[i + 1] for i in range(0, len(c), 2)}
        cost[n].append([d.get(k, 0) for k in range(3)])
    # order: finish the node that adds most per food first (the planner's own rule), page by page
    order = {}
    for isl, pgs in PAGES.items():
        st = pm.sheet_at(SHEET, pm.tp.ISLANDS[isl][2][2])
        ref = {k: st[k] for k in ('MaxHp', 'Attack', 'Defence', 'Speed')}
        for pg in pgs:
            seen = []
            for _, _, _, s in pm.path(pm.tree(abil, (pg,)), ref):
                if s and s[0] not in seen: seen.append(s[0])
            order[pg] = seen
    nodes = {}
    for n, nx, pg, prop in rows:
        assert grid[n][0] == pg, (n, grid[n], pg)
        nodes[n] = [grid[n][1], grid[n][2], prop, json.loads(nx) if nx else [], cost[n]]
    trees[typ] = {pg: dict(order=order[pg], nodes={n: nodes[n] for n in order[pg]}) for pg in order}
    assert sum(len(t['nodes']) for t in trees[typ].values()) == len(rows)
    print(typ, {pg: len(t['nodes']) for pg, t in trees[typ].items()}, order[1])
B = json.load(open(released.path('data/pet_bundle.json'), encoding='utf-8'))
br = B['model']['by_region']
res = {i: {c: br[str(i)][c]['res'] for c in pm.tp.lines_at(i)} for i in range(0, 8)}
base = {i: {c: {q: v['1.0'] for q, v in br[str(i)][c]['invest']['share_cap'].items()} for c in res[i]} for i in range(0, 8)}
json.dump(dict(trees=trees, res=res, base=base, pages=PAGES), open(os.path.join(HERE, 'pets_data.json'), 'w'), separators=(',', ':'))
print(os.path.getsize(os.path.join(HERE, 'pets_data.json')))
