r"""Region requirements: what opens each world-map region and what is needed to beat it (all from tables, each claim tagged).
Usage: python scripts\region_requirements.py <data_dir> <work_cfg_dir>      (run scripts\entity_regions.py first; needs sxs.db, data\entities\regions.json, map_instances.jsonl, entities.jsonl cache not needed)
Outputs in data\entities\: region_requirements.csv, region_requirements.json (key "map:region" -> fields, used by entity_map_html.py), condition_types.csv (every condition shape in TbConditionInfo with count and meaning).
Tags: [V] table-verified, [U] unresolved/unverified (reason in text).
"""
import sys, os, json, csv, sqlite3, collections, msgpack
D, W = sys.argv[1:3]; E = os.path.join(D, 'entities')
db = sqlite3.connect(os.path.join(D, 'sxs.db')); db.row_factory = sqlite3.Row
q = lambda s, *a: [dict(r) for r in db.execute(s, a)]
J = lambda s: json.loads(s) if s else []
MAPS = [10, 11, 12, 13, 14, 16, 17, 19, 21, 23]
iname = {r['id']: r['name'] for r in q('select id,name from items')}
mon = {r['Id']: r['Memo_en'] or r['Memo'] for r in q('select Id,Memo,Memo_en from TbMonsterInfo')}
cond = {r['ClassId']: J(r['Condition']) for r in q('select ClassId,Condition from TbConditionInfo')}
reg = {(r['ClassId'], r['Region']): r for r in q('select * from TbMapRegionInfo')}
stg = {r['Id']: r for r in q('select Id,Type,Level,SubRank,WaveMonsterIds,PreStage from TbStageInfo')}
ext = {r['EntityClassId']: r for r in q('select EntityClassId,WorldStageType,Progress,CostItems,Memo_en from TbEntityExtendParameterInfo')}
RANKNUM = {}  # TbLevelNumber[6] index meaning: SubRank int per notes (Norank 1 ... ); we keep names only
# ---- stage -> regions (TbStageMapLocationInfo.Params is a python-literal-like text)
stage_regions = {}
for r in q('select StageId,Params from TbStageMapLocationInfo'):
    try: stage_regions[r['StageId']] = json.loads(r['Params'].replace("'", '"'))['RegionInfos']
    except Exception: pass
# ---- story key sources: map talk (NPC touch), dialog rows
talk = collections.defaultdict(list)
for r in q('select EntityId,Scenario,Tag,Tag_en,Condition,TalkId,DialogId from TbMapTalkInfo'): talk[r['TalkId']].append(r)
dialog = collections.defaultdict(list)
for r in q('select * from TbDialogInfo where StoryName is not null and StoryName!=""'): dialog[r['StoryName']].append(r)
# ---- placements per map: tag->regions, per-region class counts, gates
cellmap = {}
for mid in MAPS:
    f = os.path.join(W, 'unlock', f'{mid}.g.bin')
    u = msgpack.Unpacker(raw=False, strict_map_key=False); u.feed(open(f, 'rb').read()); d = next(u)[1]; cm = {}
    for rg, (inner, border) in d.items():
        for x, y in border: cm.setdefault((x, y), int(rg))
    for rg, (inner, border) in d.items():
        for x, y in inner: cm[(x, y)] = int(rg)
    cellmap[mid] = cm
tag_reg = collections.defaultdict(set)      # (map, tag) -> regions
cls_reg = collections.defaultdict(collections.Counter)  # (map, region) -> class counts
boss_reg = collections.defaultdict(list)    # (map, region) -> [(class, stage ids)]
prog_reg = collections.Counter()            # (map, region) -> sum Progress of placements
prog_pub = collections.Counter()            # same for entity kinds that respawn (public mobs, taps)
key_grants = collections.defaultdict(list)  # item -> [(map, region, class)]
GATES = {r for r, v in ext.items() if v['CostItems'] and v['CostItems'] not in ('[]', '') and r not in (5011, 8011, 8021, 8026)}
KEYIDS = set()
for g in GATES:
    for blk in J(ext[g]['CostItems']):
        for c in blk.get('CostItems', []): KEYIDS.add(c['ItemId'])
BOSSC = {5005, 5006, 5028, 5007, 5008, 5009, 5017, 5042, 5043}
for l in open(os.path.join(E, 'map_instances.jsonl'), encoding='utf-8'):
    p = json.loads(l); m = p['map']
    if m not in cellmap: continue
    pos = p['pos']; rg = cellmap[m].get(tuple(pos)) if isinstance(pos, list) and len(pos) == 2 else None
    if rg is None: continue
    c = p['class']; cls_reg[(m, rg)][c] += 1
    le = p['comps'].get('LoEntityComponent')
    if isinstance(le, list) and len(le) > 4 and isinstance(le[-1], str) and le[-1]: tag_reg[(m, le[-1])].add(rg)
    pr = ext.get(c, {}).get('Progress') or 0
    prog_reg[(m, rg)] += pr
    if c in (5011, 8011, 8021, 8026): prog_pub[(m, rg)] += pr
    if c in BOSSC:
        s = p['comps'].get('LoStageBehStageComponent')
        boss_reg[(m, rg)].append((c, s[0] if isinstance(s, list) and s and isinstance(s[0], list) else []))
    for k in ('LoStageResultAwardItemComponent',):
        v = p['comps'].get(k)
        if v and v != [[]]:
            s = json.dumps(v)
            for it in KEYIDS:
                if f'[{it}, ' in s or f'[{it}]' in s: key_grants[it].append((m, rg, c))
# ---- condition rendering
cid_ctx = []
CP = os.path.join(E, 'composite_types.json')
COMP = {int(k): v for k, v in json.load(open(CP)).items()} if os.path.exists(CP) else {}  # from scripts\condition_raw.py
unres = collections.Counter(); used_types = collections.Counter()
def nm(i): return f"{iname.get(i, '?')}({i})"
def story_src(key, m, seen=()):
    if key in seen: return 'cycle'
    seen = seen + (key,)
    out = []
    for t in talk.get(key, []):
        regs = sorted(tag_reg.get((m, t['Tag']), [])) or sorted({r for (mm, tg), rs in tag_reg.items() if tg == t['Tag'] for r in rs})
        cd = t['Condition']; cdw = ''; cid_ctx.append(None)  # inline condition: no ClassId, composite type not recoverable
        try:
            cj = json.loads(cd) if cd else {}
            cdw = ' needs ' + ("story '%s' %s" % (cj['StoryKey'], cj.get('Op', cj.get('Status', ''))) if 'StoryKey' in cj else leaf_text(cj, m, depth=1)) if any(k for k in cj if k != 'Jumpable') else ''
        except Exception: pass
        cid_ctx.pop()
        out.append(f"{t['Scenario']} NPC '{t['Tag_en'] or t['Tag']}'{(' in region ' + '/'.join(map(str, regs))) if regs else ''}{cdw}")
    if not out: out.append(f"no TbMapTalkInfo row; trigger is a stage/script event [U] ({len(dialog.get(key, []))} dialog lines in TbDialogInfo)")
    return '; '.join(out)
def leaf_text(d, m, depth=0):
    k = set(d) - {'Jumpable'}
    def u(t): unres[t] += 1; return f'[U {t}]'
    if 'Ids' in d:
        op = COMP.get(cid_ctx[-1] if cid_ctx else None)
        if op is None: unres['composite without raw type (run condition_raw.py)'] += 1
        return '(' + f" {(op or 'ALL/ANY?').upper()} ".join(cond_text(i, m) for i in d['Ids']) + ')'
    if k >= {'StoryKey', 'Count', 'Op'}:
        used_types['story played'] += 1
        return f"story '{d['StoryKey']}' played {d['Op']}{d['Count']} [V] (set by: {story_src(d['StoryKey'], m)})"
    if k >= {'StoryKey', 'Status'}:
        used_types['story status'] += 1; return f"story '{d['StoryKey']}' status {d['Status']} [V] (set by: {story_src(d['StoryKey'], m)})"
    if k >= {'MapClassId', 'Region', 'Progress'}:
        used_types['map progress'] += 1; return f"map {d['MapClassId']} region {d['Region']} progress >= {d['Progress'] / 100:g}% [V]"
    if k == {'MapClassId', 'Region'}: used_types['region active'] += 1; return f"map {d['MapClassId']} region {d['Region']} activated [V]"
    if k >= {'Level', 'Op'} and len(k) == 2: used_types['player level'] += 1; return f"player level {d['Op']}{d['Level']} [V]"
    if k >= {'SubRank', 'Op'}: used_types['sub rank'] += 1; return f"rank {d['Op']}{d['SubRank']} [V]"
    if k >= {'ClassId', 'Count', 'Op'}: used_types['hold item'] += 1; return f"hold {d['Op']}{d['Count']} x {nm(d['ClassId'])} [V]"
    if k >= {'StageId', 'Op'}:
        used_types['stage cleared'] += 1; s = stg.get(d['StageId']); return f"stage {d['StageId']} cleared {d['Op']} ({s['Type'] if s else '?'}) [V]"
    if k == {'Tag'}:
        used_types['logic entity end by tag'] += 1
        rs = sorted({(mm, r) for (mm, tg), rr in tag_reg.items() if tg == d['Tag'] for r in rr})
        return f"map logic entity '{d['Tag']}' ended{(' (placed at map/region ' + ','.join(f'{a}/{b}' for a, b in rs[:4]) + ')') if rs else ''} [V meaning from ClientMapLogicEntityEndByTagCondition; completion route U]"
    if k == {'ActivityId'}: used_types['activity'] += 1; return f"activity {d['ActivityId']} open [U event/server schedule]"
    if k == {'ClassId'}: used_types['class'] += 1; return f"item/class {d['ClassId']} [U]"
    if not k: return 'always [V]'
    used_types['other'] += 1; return u('type ' + ','.join(sorted(k))) + ' ' + json.dumps(d, ensure_ascii=False)
def cond_text(cid, m):
    cid_ctx.append(cid)
    try: return _cond_text(cid, m)
    finally: cid_ctx.pop()
def _cond_text(cid, m):
    if cid not in cond: unres['missing condition id'] += 1; return f'condition {cid} missing [U]'
    return leaf_text(cond[cid], m)
# ---- region rows
RN = json.load(open(os.path.join(E, 'region_names.json'), encoding='utf-8')) if os.path.exists(os.path.join(E, 'region_names.json')) else {}  # from scripts\region_names.py
rows = []
rg_json = json.load(open(os.path.join(E, 'regions.json'), encoding='utf-8'))
ADJ = {(r['map'], r['region']): r['adjacent'] for r in rg_json['regions']}
CELLS = {(r['map'], r['region']): r['cells'] for r in rg_json['regions']}
for (m, rg), r in sorted(reg.items()):
    if m not in MAPS: continue
    parts = []
    if r['AccessibleConditionId']: parts.append(cond_text(r['AccessibleConditionId'], m))
    if r['LimitLevel']: parts.append(f"player level >= {r['LimitLevel']} [V]")
    if r['LimitServerRank'] not in (None, 'None'): parts.append(f"server rank >= {r['LimitServerRank']} (+{r['LimitServerRankUnlockDayOffset']} days) [V; server date U]")
    if r['ReleaseTimeId']: parts.append(f"release time group {r['ReleaseTimeId']} +{r['ReleaseTimeOffset']}d [U date not decoded]")
    if r['ForbidExplore']: parts.append('ForbidExplore flag set [V]')
    if not parts:
        if r['RegionTag'] == 'Branch': parts.append('Branch: no condition in table; reached through adjacent regions (rule [U], client code not traced)')
        else: parts.append('none in table [V]' if rg == 0 else 'Main region with no condition in table; opens by adjacency/level rule not in tables [U]')
    crl = J(r['CombatRatingLevelValues']); rec = crl[2] if len(crl) > 2 else None
    cnt = cls_reg.get((m, rg), {})
    gates = {c: n for c, n in cnt.items() if c in GATES}
    gtxt = '; '.join(f"{ext[c]['Memo_en'] or ext[c]['WorldStageType']}({c}) x{n} needs " + '+'.join(f"{nm(x['ItemId'])}" for b in J(ext[c]['CostItems']) for x in b.get('CostItems', [])) for c, n in sorted(gates.items()))
    bosses = []
    for c, sids in boss_reg.get((m, rg), []):
        for sid in sids[:1]:
            s = stg.get(sid); w = J(s['WaveMonsterIds']) if s else []
            bosses.append(f"{ext[c]['WorldStageType']}{c} stage {sid} " + '/'.join(mon.get(x, str(x)) for x in sorted({x for ww in w for x in ww})[:4]))
    explore = [f"stage {sid}" for sid, rr in stage_regions.items() if str(m) in rr and rg in rr[str(m)] and sid in {x['CheckStageId'] for x in q('select CheckStageId from TbStagePartInfoMapExploreBoss')}]
    tasks = [f"cond {t['TaskConditionId']} tag '{t['LoEntityTag'] or ''}'" for t in q('select * from TbMapRegionTaskInfo where MapClassId=? and Region=?', m, rg)]
    rows.append(dict(map=m, region=rg, name=(RN.get(str(m), {}).get('regions', {}).get(str(rg)) or ['', ''])[0], name_zh=(RN.get(str(m), {}).get('regions', {}).get(str(rg)) or ['', ''])[1], tag=r['RegionTag'], level=r['Level'], subrank=r['SubRank'], open_requirement=' AND '.join(parts), limit_level=r['LimitLevel'],
                     access_cond=r['AccessibleConditionId'], adjacent=ADJ.get((m, rg), []), recommended_cr=rec, cr_tiers=crl, fast_clear_cr=r['FastStageCombatRating'] or None,
                     progress_total=prog_reg.get((m, rg), 0), progress_respawning=prog_pub.get((m, rg), 0),
                     bosses='; '.join(bosses), explore_boss_stage='; '.join(explore), tasks='; '.join(tasks), gates=gtxt))
# ---- key item sources (once)
keysrc = []
for it in sorted(KEYIDS):
    fl = q("select source_table,role,count(*) n from item_flows where item_id=? group by 1,2", it)
    keysrc.append(dict(item=it, name=iname.get(it), gates=sorted(g for g in GATES if any(x['ItemId'] == it for b in J(ext[g]['CostItems']) for x in b.get('CostItems', []))),
                       placed_grants=[(a, b, c) for a, b, c in key_grants.get(it, [])][:6], flows='; '.join(f"{f['source_table']}:{f['role']}x{f['n']}" for f in fl)))
hdr = list(rows[0])
with open(os.path.join(E, 'region_requirements.csv'), 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.DictWriter(f, hdr); w.writeheader(); w.writerows(rows)
json.dump(dict(regions={f"{r['map']}:{r['region']}": r for r in rows}, key_items=keysrc, unresolved=dict(unres)), open(os.path.join(E, 'region_requirements.json'), 'w', encoding='utf-8'), ensure_ascii=False)
# ---- condition types (whole table)
ct = collections.Counter(); ex = {}
for cid, d in cond.items():
    k = ','.join(sorted(x for x in d if x != 'Jumpable')) or '(none)'; ct[k] += 1; ex.setdefault(k, (cid, json.dumps(d, ensure_ascii=False)[:120]))
with open(os.path.join(E, 'condition_types.csv'), 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f); w.writerow(['keys', 'count', 'example_id', 'example']); [w.writerow([k, n, *ex[k]]) for k, n in ct.most_common()]
print(len(rows), 'regions', dict(unres), dict(used_types))
# ---- frontier table (player level 42, Bronze1): Main regions of maps 11 and 12 with what is still missing
PL = 42
def short(t):
    import re
    t = re.sub(r"\[V[^\]]*\]", '', t); t = re.sub(r"\[U[^\]]*\]", '[U]', t)
    return t.replace('  ', ' ')[:230]
with open(os.path.join(E, 'frontier.md'), 'w', encoding='utf-8') as f:
    f.write(f'Frontier for player level {PL}, rank Bronze1. Main regions of maps 11 and 12 (generated by region_requirements.py).\n\n| map:region | lvl | rank | player level gap | opens when | rec. combat rating | progress pts | bosses / gates |\n|---|---|---|---|---|---|---|---|\n')
    for r in rows:
        if r['map'] in (11, 12) and r['tag'] == 'Main':
            gap = max(0, r['limit_level'] - PL)
            lv = [int(x) for x in __import__('re').findall(r'player level >= (\d+)', r['open_requirement'])]
            f.write(f"| {r['map']}:{r['region']} | {r['level']} | {r['subrank']} | {'+%d' % gap if gap else 'ok'} | {short(r['open_requirement'])} | {r['recommended_cr'] or ''} | {r['progress_total']} | {(r['bosses'] + ' ' + r['gates'])[:120]} |\n")
