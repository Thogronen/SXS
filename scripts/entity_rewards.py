r"""Join entity classes/placements to reward rules and expand them to items.
Usage: python scripts\entity_rewards.py <data_dir>   (needs data\entities\entities.jsonl, map_instances.jsonl, sxs.db)
Writes data\entities\entity_rewards.csv, one row per (entity class, award source, rule, item):
  source: class_rule (StageResultAwardComponent in the class), map_rule (placement override), stage (public monster: TbStageInfo.Awards of the placed StageIds),
  stage_monster (TbMonsterRewardInfo of that stage's monsters), class_item/map_item (direct item grant).
  prob = rule Percent * weight share; count = rule CountList; mult = 'subrank:<TbLevelNumber id>' means count is multiplied by TbLevelNumber[id][SubRank int] (Bronze1 = 5 -> 3.35 for id 6).
  Items 5xxxx are placeholders: TbRandomRewardInfo gives item_id and per-roll min/max (roll_min, roll_max)."""
import sys, json, csv, sqlite3, collections, os
D = sys.argv[1]; E = os.path.join(D, 'entities')
db = sqlite3.connect(os.path.join(D, 'sxs.db')); db.row_factory = sqlite3.Row
rows = lambda q, *a: [dict(r) for r in db.execute(q, a)]
ext = {r['EntityClassId']: r for r in rows('select EntityClassId, WorldStageType, Memo, Memo_en from TbEntityExtendParameterInfo')}
iname = {r['id']: r['name'] for r in rows('select id,name from items')}
rules = collections.defaultdict(list)
for r in rows('select * from TbRewardRuleInfo'): rules[r['Id']].append(r)
rand = {r['Id']: r for r in rows('select Id,IdList,MinCount,MaxCount from TbRandomRewardInfo')}
stages = {r['Id']: r for r in rows('select Id,Awards,MonsterAwardGroupId,WaveMonsterIds,AwardUsePlayerLevelAndSubRank,Level,SubRank from TbStageInfo')}
mrew = collections.defaultdict(list)
for r in rows('select GroupId,MonsterId,RuleIds from TbMonsterRewardInfo'): mrew[(r['GroupId'], r['MonsterId'])] += json.loads(r['RuleIds'])
J = lambda s: json.loads(s) if s else []
def flat(x):
    if isinstance(x, list):
        for y in x: yield from flat(y)
    elif isinstance(x, int) and not isinstance(x, bool): yield x
def expand(rid):
    out = []
    for r in rules.get(rid, []):
        ids, w, c = J(r['IdList']), J(r['WeightList']), J(r['CountList']); tw = sum(w) or 1
        lv, sr = J(r['LevelCountId']), J(r['SubRankCountId'])
        for i, it in enumerate(ids):
            mult = ';'.join(filter(None, [f'level:{lv[i]}' if i < len(lv) else '', f'subrank:{sr[i]}' if i < len(sr) else '']))
            rmin = rmax = None; real = it
            if it in rand:
                rr = rand[it]; il = J(rr['IdList'])
                if len(il) == 1: real = il[0]; rmin, rmax = rr['MinCount'], rr['MaxCount']
            out.append(dict(rule=rid, cond=r['Condition'] or '', item_id=real, prob=round((r['Percent'] or 0) * w[i] / tw, 4), count=c[i] if i < len(c) else '', mult=mult, roll_min=rmin, roll_max=rmax, placeholder=it if real != it else ''))
    return out
cls_rules = {}; cls_items = {}
catalog_ids = {json.loads(l)['id'] for l in open(os.path.join(E, 'entities.jsonl'), encoding='utf-8') if json.loads(l).get('in_catalog')}
for l in open(os.path.join(E, 'entities.jsonl'), encoding='utf-8'):
    d = json.loads(l); c = d['comps']
    if not d.get('in_catalog', True) and d['id'] in catalog_ids: continue
    if c.get('StageResultAwardComponent'): cls_rules[d['id']] = sorted(set(flat(c['StageResultAwardComponent'])))
    if c.get('StageResultAwardItemComponent'): cls_items[d['id']] = c['StageResultAwardItemComponent']
cnt = collections.Counter(); name = {}
for l in open(os.path.join(E, 'map_instances.jsonl'), encoding='utf-8'):
    d = json.loads(l); c = d['comps']; cl = d['class']; name.setdefault(cl, d['name'] or '')
    cnt[(cl, 'n')] += 1
    a = c.get('LoStageResultAwardComponent')
    if a and any(flat(a)): cnt[(cl, 'map_rule', tuple(sorted(set(flat(a)))))] += 1
    a = c.get('LoStageResultAwardItemComponent')
    if a: cnt[(cl, 'map_item', json.dumps(a))] += 1
    a = c.get('LoStageBehStageComponent')
    if isinstance(a, list) and a and isinstance(a[0], list) and a[0]:
        for sid in set(a[0]): cnt[(cl, 'stage', sid)] += 1
# classes that only spawn at random (TbMapEntityGroupInfo) have no fixed placement; list them too, with 0 placements
for r in rows('select Entitys from TbMapEntityGroupInfo'):
    for cl in J(r['Entitys']): cnt[(cl, 'n')] += 0
out = []
def emit(cl, src, n, ruleids, extra=''):
    e = ext.get(cl) or {}
    for rid in ruleids:
        for x in [y for y in expand(rid) if y['count'] != 0] or [dict(rule=rid, cond='', item_id='', prob='', count='', mult='', roll_min='', roll_max='', placeholder='')]:
            out.append([cl, e.get('Memo_en') or e.get('Memo') or name.get(cl, ''), e.get('WorldStageType', ''), src, extra, n, x['rule'], x['cond'], x['item_id'], iname.get(x['item_id'], ''), x['prob'], x['count'], x['mult'], x['roll_min'], x['roll_max'], x['placeholder']])
for cl in sorted({k[0] for k in cnt}):
    if cl in cls_rules: emit(cl, 'class_rule', cnt[(cl, 'n')], cls_rules[cl])
    for k, v in list(cnt.items()):
        if k[0] != cl: continue
        if k[1] == 'map_rule': emit(cl, 'map_rule', v, k[2])
        elif k[1] == 'stage':
            s = stages.get(k[2])
            if not s: continue
            emit(cl, 'stage', v, J(s['Awards']), f"stage {k[2]} lvlsubrank_from_player={s['AwardUsePlayerLevelAndSubRank']}")
            seen = set()
            for mid in {m for w in J(s['WaveMonsterIds']) for m in w}:
                for rid in mrew.get((s['MonsterAwardGroupId'], mid), []): seen.add(rid)
            emit(cl, 'stage_monster', v, sorted(seen), f"stage {k[2]} group {s['MonsterAwardGroupId']}")
        elif k[1] == 'map_item': out.append([cl, name.get(cl, ''), (ext.get(cl) or {}).get('WorldStageType', ''), 'map_item', '', v, '', '', '', '', '', '', '', '', '', k[2]])
with open(os.path.join(E, 'entity_rewards.csv'), 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f); w.writerow(['class_id', 'name', 'stage_type', 'source', 'extra', 'n_placements', 'rule', 'condition', 'item_id', 'item_name', 'prob', 'count', 'mult', 'roll_min', 'roll_max', 'placeholder']); w.writerows(out)
print(len(out), 'rows')
