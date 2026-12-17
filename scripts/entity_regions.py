r"""Region graph + per-region supply of entity placements for the world maps.
Usage: python scripts\entity_regions.py <data_dir> <work_cfg_dir>
Needs: sxs.db (TbMapInfo, TbMapRegionInfo, TbStageInfo, TbMonsterRewardInfo, TbRewardRuleInfo), data\entities\map_instances.jsonl, work\cfg\unlock\<map>.g.bin (region cell lists).
Outputs in data\entities\: regions.csv (one row per map region: level, rank, access condition, adjacency, cell count, centroid), region_edges.csv, region_supply.csv (per region and entity class: placements, base BE per kill, stage ids, drop items), regions.json (all of it)."""
import sys, os, json, csv, sqlite3, collections, msgpack
D, W = sys.argv[1:3]; E = os.path.join(D, 'entities')
db = sqlite3.connect(os.path.join(D, 'sxs.db')); db.row_factory = sqlite3.Row
q = lambda s, *a: [dict(r) for r in db.execute(s, a)]
J = lambda s: json.loads(s) if s else []
maps = {r['ClassId']: r for r in q("select ClassId,MapGroupId,NextMapClassId,Memo from TbMapInfo where MapType='World'")}
regs = collections.defaultdict(dict)
for r in q('select * from TbMapRegionInfo'): regs[r['ClassId']][r['Region']] = r
iname = {r['id']: r['name'] for r in q('select id,name from items')}
# BE per stage / drop items per stage
rules = collections.defaultdict(list)
for r in q('select Id,IdList,CountList,WeightList,Percent from TbRewardRuleInfo'): rules[r['Id']].append(r)
mr = collections.defaultdict(list)
for r in q('select GroupId,MonsterId,RuleIds from TbMonsterRewardInfo'): mr[(r['GroupId'], r['MonsterId'])] += J(r['RuleIds'])
stages = {r['Id']: r for r in q('select Id,Awards,MonsterAwardGroupId,WaveMonsterIds from TbStageInfo')}
def rule_items(rid):
    for r in rules.get(rid, []):
        ids, c, w = J(r['IdList']), J(r['CountList']), J(r['WeightList']); tw = sum(w) or 1
        for i, it in enumerate(ids): yield it, (c[i] if i < len(c) else 0), (r['Percent'] or 0) * w[i] / tw
def stage_value(sid):  # monster rewards counted once per distinct monster id (lower bound; the client estimator counts every spawned monster, up to 2x for duplicated waves)
    s = stages.get(sid)
    if not s: return 0, {}
    be = 0; drops = collections.Counter()
    rl = list(J(s['Awards'])) + [x for m in sorted({m for w in J(s['WaveMonsterIds']) for m in w}) for x in mr.get((s['MonsterAwardGroupId'], m), [])]
    for rid in rl:
        for it, c, p in rule_items(rid):
            if it == 42200: be += c * p
            elif 43000 <= it < 44000 and c: drops[it] += c * p
    return be, drops
# cells -> region
cond = {r['ClassId']: J(r['Condition']) for r in q('select ClassId,Condition from TbConditionInfo where ClassId in (select AccessibleConditionId from TbMapRegionInfo)')}
def cdesc(c):
    v = cond.get(c) if c else None
    if not v: return ''
    if 'MapClassId' in v: return f"clear map {v['MapClassId']} region {v['Region']} ({v['Progress'] / 100:g}%)"
    if 'StoryKey' in v: return f"story {v['StoryKey']} {v.get('Op', '')} {v.get('Count', '')}"
    return json.dumps(v)
cellmap = {}; rows = []; edges = []
for mid in maps:
    f = os.path.join(W, 'unlock', f'{mid}.g.bin')
    if mid not in regs or not os.path.exists(f): continue
    u = msgpack.Unpacker(raw=False, strict_map_key=False); u.feed(open(f, 'rb').read()); d = next(u)[1]
    cm = {}
    for reg, (inner, border) in d.items():
        for x, y in border: cm.setdefault((x, y), int(reg))
    for reg, (inner, border) in d.items():
        for x, y in inner: cm[(x, y)] = int(reg)
    cellmap[mid] = cm
    cnt = collections.Counter(cm.values())
    for reg, r in sorted(regs[mid].items()):
        pts = [k for k, v in cm.items() if v == reg]
        cx = sum(p[0] for p in pts) / len(pts) if pts else None; cy = sum(p[1] for p in pts) / len(pts) if pts else None
        rows.append(dict(map=mid, map_name=maps[mid]['Memo'], region=reg, order=r['Order'], tag=r['RegionTag'], level=r['Level'], subrank=r['SubRank'], access_cond=r['AccessibleConditionId'], access=cdesc(r['AccessibleConditionId']), limit_level=r['LimitLevel'], forbid_explore=r['ForbidExplore'], adjacent=J(r['AdjacentRegions']), cells=cnt.get(reg, 0), cx=cx, cy=cy))
        for a in J(r['AdjacentRegions']): edges.append((mid, reg, a))
# supply
KIND = {5011: 'public_mob', 5001: 'minion', 5003: 'elite', 5005: 'boss', 5012: 'chest_mob', 5013: 'chest_mob', 5014: 'chest_mob', 8601: 'camp', 8600: 'camp', 8606: 'camp', 6320: 'cave', 6321: 'cave',
        8011: 'tap_small_gold', 8021: 'tap_small_iron', 8026: 'tap_small_sand', 8012: 'tap_big_gold', 8022: 'tap_big_iron', 8027: 'tap_big_sand', 8200: 'chest_S', 8201: 'chest_M', 8202: 'chest_L', 8203: 'chest_XL'}
sup = collections.defaultdict(lambda: dict(n=0, be=0.0, stages=collections.Counter(), drops=collections.Counter(), name=''))
unassigned = collections.Counter()
for l in open(os.path.join(E, 'map_instances.jsonl'), encoding='utf-8'):
    p = json.loads(l); m = p['map']
    if m not in cellmap or p['class'] not in KIND: continue
    pos = p['pos']; reg = cellmap[m].get(tuple(pos)) if isinstance(pos, list) and len(pos) == 2 else None
    if reg is None: unassigned[(m, p['class'])] += 1; reg = -1
    k = sup[(m, reg, p['class'])]; k['n'] += 1; k['name'] = p['name'] or k['name']
    s = p['comps'].get('LoStageBehStageComponent')
    if isinstance(s, list) and s and isinstance(s[0], list) and s[0]:
        sid = s[0][0]; k['stages'][sid] += 1; be, dr = stage_value(sid); k['be'] += be
        for it, v in dr.items(): k['drops'][it] += v
out = []
for (m, reg, c), k in sorted(sup.items()):
    out.append(dict(map=m, region=reg, class_id=c, kind=KIND[c], n=k['n'], avg_base_be=round(k['be'] / k['n'], 1), stages=len(k['stages']),
                    drops='; '.join(f"{it} {iname.get(it, '')} {v / k['n']:.3f}" for it, v in sorted(k['drops'].items()))))
for fn, data, hdr in (('regions.csv', rows, list(rows[0])), ('region_supply.csv', out, list(out[0]))):
    with open(os.path.join(E, fn), 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, hdr); w.writeheader(); w.writerows(data)
with open(os.path.join(E, 'region_edges.csv'), 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['map', 'region', 'adjacent']); w.writerows(edges)
json.dump(dict(regions=rows, supply=out, edges=edges), open(os.path.join(E, 'regions.json'), 'w', encoding='utf-8'), ensure_ascii=False)
print(len(rows), 'regions', len(out), 'supply rows', 'unassigned', sum(unassigned.values()), dict(list(unassigned.items())[:6]))
