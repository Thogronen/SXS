r"""Unlock gates: every TbFunctionLimitInfo row (what opens a game function) with its condition tree resolved to words,
and for every story key used by a gate (or by a region/entity condition) what plays it.
Run from C:\Github\SXS:  python scripts\unlock_gates.py
Needs: data\sxs.db, data\entities\composite_types.json (And/Or of TbConditionInfo rows), data\entities\entities.db (placements),
work\cfg\unlock\<map>.g.bin (region cells), work\tables\fl_types.json (And/Or of inline function-limit composites; made by
`python scripts\unlock_gates.py --fl-types <apk>` from function_limit.g in the Config bundle, see notes\unlock_gates.md).
Writes data\unlock_gates.csv, data\story_triggers.csv, notes\unlock_gates.md.
Player state used for the 'now' column: level 50, Elite I (Bronze1), no story flags known."""
import sqlite3, json, csv, os, sys, struct, collections, re
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PLAYER_LEVEL, PLAYER_RANK = 50, 'Bronze1'
db = sqlite3.connect('file:data/sxs.db?mode=ro', uri=True); db.row_factory = sqlite3.Row
def q(s, *a): return [dict(r) for r in db.execute(s, a)]

# --- optional step: recover And/Or of inline composites from the raw table ------------------------------------------
if len(sys.argv) > 2 and sys.argv[1] == '--fl-types':
    import zipfile, UnityPy
    os.makedirs('work/tables', exist_ok=True); fp = 'work/tables/function_limit.g.bin'
    z = zipfile.ZipFile(sys.argv[2])
    for i in z.infolist():
        if i.filename.startswith('assets/yoo/Config/') and i.file_size < 20_000_000 and not os.path.exists(fp):
            for o in UnityPy.load(z.read(i.filename)).objects:
                if o.type.name == 'TextAsset':
                    x = o.read()
                    if x.m_Name == 'function_limit.g':
                        s = x.m_Script; open(fp, 'wb').write(s.encode('utf-8', 'surrogateescape') if isinstance(s, str) else bytes(s))
    b = open(fp, 'rb').read()
    def enc(v):
        if v < 0x80: return bytes([v])
        if v < 0x4000: return bytes([0x80 | (v >> 8), v & 255])
        if v < 0x200000: return bytes([0xC0 | (v >> 16), (v >> 8) & 255, v & 255])
        return b'\xf0' + struct.pack('>I', v)
    T = {-2028226293: 'And', -1270231663: 'Or'}; res = {}
    for r in q('select Type,Key0,Key1,Condition from TbFunctionLimitInfo'):
        ids = json.loads(r['Condition']).get('Ids')
        if ids is None: continue
        tail = b'\x00\x01' + enc(len(ids)) + b''.join(enc(i) for i in ids)
        f = [n for t, n in T.items() if b'\xf0' + struct.pack('>i', t) + tail in b]
        if len(f) == 1: res[f"{r['Type']}|{r['Key0']}|{r['Key1']}"] = f[0]
    json.dump(res, open('work/tables/fl_types.json', 'w')); print(len(res), 'inline composites typed'); sys.exit()

FL = json.load(open('work/tables/fl_types.json')) if os.path.exists('work/tables/fl_types.json') else {}
CT = {int(k): v for k, v in json.load(open('data/entities/composite_types.json')).items()}
cond = {r['ClassId']: json.loads(r['Condition']) for r in q('select ClassId,Condition from TbConditionInfo')}
names = list(csv.DictReader(open('data/game_names.csv', encoding='utf-8-sig')))
TIERS = ['Norank','Blackiron','Bronze','Silver','Gold','Saint','Legend','Angel','Godtouched','Demigod']  # progression order (TbMapRegionInfo level order; Godtouched before Demigod by merge item ids 41403/41404)
def rk(n):
    m = re.match(r'([A-Za-z]+?)(\d)?(?:_(\d))?$', n or '')
    return (TIERS.index(m.group(1)) * 100 + int(m.group(2) or 0) * 10 + int(m.group(3) or 0)) if m and m.group(1) in TIERS else None
RANK = [r['file_name'] for r in names if r['group'] == 'rank']; RN = {r['file_name']: r['game_name'] for r in names if r['group'] == 'rank'}
regions = {(r['ClassId'], r['Region']): r for r in q('select ClassId,Region,RegionTag,SubRank,Level,LimitLevel,AccessibleConditionId from TbMapRegionInfo')}
strs = {r['zh']: r['en'] for r in q('select zh,en from strings')}
mapname = {r['ClassId']: (r['Memo'] or '').split('/')[-1] for r in q('select ClassId,Memo from TbMapInfo')}
def mname(m): z = mapname.get(m) or ''; return strs.get(z) or z or f'map {m}'
def ge(a, op, b): return {'>=': a >= b, '>': a > b, '==': a == b, '<=': a <= b, '<': a < b, '!=': a != b}.get(op)

def leaf(d):
    """(text, value) value True/False/None(unknown)"""
    k = set(d) - {'Jumpable'}
    if k == {'Level', 'Op'}: return f"player level {d['Op']} {d['Level']}", ge(PLAYER_LEVEL, d['Op'], d['Level'])
    if k == {'SubRank', 'Op'}:
        n = RN.get(d['SubRank'], d['SubRank']); v = None
        if rk(d['SubRank']) is not None: v = ge(rk(PLAYER_RANK), d['Op'], rk(d['SubRank']))
        return f"player rank {d['Op']} {n}", v
    if k == {'Op', 'Rank'}: return f"server rank {d['Op']} {d['Rank']}", None
    if k >= {'Rank', 'Days', 'Op'}: return f"server rank {d['Op']} {d['Rank']} + {d['Days']} days", None
    if k == {'StoryKey', 'Count', 'Op'}: return f"story {d['StoryKey']} played {d['Op']} {d['Count']}x", None
    if 'MapClassId' in k and 'Region' in k: return f"map {d['MapClassId']} ({mname(d['MapClassId'])}) region {d['Region']}" + (f" at {d['Progress'] / 100:g}%" if 'Progress' in k else ''), None
    if k == {'MapClassId'}: return f"map {d['MapClassId']} ({mname(d['MapClassId'])}) condition (no region)", None
    if k == {'DungeonId'}: return f"dungeon {d['DungeonId']} cleared", None
    if k == {'ClassId', 'Count', 'Op'}: return f"counter {d['ClassId']} {d['Op']} {d['Count']}", None
    if not k: return 'always (empty condition)', True
    return json.dumps({x: y for x, y in d.items() if x != 'Jumpable'}, ensure_ascii=False), None

def resolve(d, kind=None, depth=0):
    """-> (text, value, leaves). kind = 'And'/'Or' for an inline composite"""
    if 'Ids' in d:
        parts = []
        for i in d['Ids']:
            c = cond.get(i)
            if c is None: parts.append((f'#{i} missing', None, [])); continue
            t, v, lv = resolve(c, CT.get(i) if 'Ids' in c else None, depth + 1)
            parts.append((f'#{i}: {t}' if depth == 0 else t, v, lv))
        kind = kind or CT.get(0) or '?'
        vals = [p[1] for p in parts]
        if kind == 'And': v = False if False in vals else (None if None in vals else True)
        elif kind == 'Or': v = True if True in vals else (None if None in vals else False)
        else: v = None
        return '(' + f' {kind.upper()} '.join(p[0] for p in parts) + ')', v, [x for p in parts for x in p[2]]
    t, v = leaf(d); return t, v, [d]

# --- function gates ----------------------------------------------------------------------------------------------
rows = []; keys_used = set()
for r in q('select Type,Key0,Key1,Condition from TbFunctionLimitInfo'):
    d = json.loads(r['Condition']); k = f"{r['Type']}|{r['Key0']}|{r['Key1']}"
    t, v, lv = resolve(d, FL.get(k))
    if 'Ids' in d and k not in FL: t = '[And/Or not recovered] ' + t
    sk = sorted({x['StoryKey'] for x in lv if 'StoryKey' in x}); keys_used.update(sk)
    rows.append(dict(function=r['Type'], key0=r['Key0'], key1=r['Key1'], rule=t, open_now={True: 'yes', False: 'no', None: 'unknown'}[v], story_keys=' '.join(sk),
                     maps=' '.join(sorted({str(x['MapClassId']) for x in lv if 'MapClassId' in x}))))
with open('data/unlock_gates.csv', 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.DictWriter(f, list(rows[0])); w.writeheader(); w.writerows(rows)

# --- story keys used in any condition ----------------------------------------------------------------------------
for c in cond.values():
    if 'StoryKey' in c: keys_used.add(c['StoryKey'])
sinfo = {r['StoryName']: r for r in q('select StoryName,MaxCount,AutoRunOnMeetCondition,ResPath from TbStoryInfo')}
talk = collections.defaultdict(list)
for r in q('select EntityId,Scenario,Tag,TalkId,Condition from TbMapTalkInfo'): talk[r['TalkId']].append(r)
tag = {r['Tag']: r for r in q('select Tag,MapClass,LogicId,EntityClass from TbMapLogicEntityTagInfo')}
role = {r['EntityClassId']: r['RoleName_en'] or r['RoleName'] for r in q('select EntityClassId,RoleName,RoleName_en from TbDialogRoleInfo')}
ent = sqlite3.connect('file:data/entities/entities.db?mode=ro', uri=True)
try:
    import msgpack
except ImportError:
    msgpack = None
cellcache = {}
def region_of(m, x, y):
    if msgpack is None or not os.path.exists(f'work/cfg/unlock/{m}.g.bin'): return None
    if m not in cellcache:
        u = msgpack.Unpacker(raw=False, strict_map_key=False); u.feed(open(f'work/cfg/unlock/{m}.g.bin', 'rb').read()); d = next(u)[1]; cm = {}
        for reg, (inner, border) in d.items():
            for a, b in border: cm.setdefault((a, b), int(reg))
        for reg, (inner, border) in d.items():
            for a, b in inner: cm[(a, b)] = int(reg)
        cellcache[m] = cm
    return cellcache[m].get((x, y))
# other tables that mention a key as an exact text value
text_cols = {}
for (t,) in db.execute("select name from sqlite_master where type='table' and name like 'Tb%'"):
    cs = [r[1] for r in db.execute(f'pragma table_info("{t}")') if (r[2] or '').upper() == 'TEXT']
    if cs and t not in ('TbConditionInfo', 'TbMapTalkInfo', 'TbStoryInfo', 'TbStoryOptionInfo', 'TbDialogInfo'): text_cols[t] = cs
trig = []
for key in sorted(keys_used):
    s = sinfo.get(key); base = dict(story=key, in_TbStoryInfo='yes' if s else 'no', max_count=s['MaxCount'] if s else '', auto_run=s['AutoRunOnMeetCondition'] if s else '', res=s['ResPath'] if s else '')
    got = False
    for t in talk.get(key, []):
        g = tag.get(t['Tag']); where = ''
        if g:
            p = ent.execute('select x,y from placement where map=? and inst=?', (g['MapClass'], g['LogicId'])).fetchone()
            reg = region_of(g['MapClass'], p[0], p[1]) if p else None
            ri = regions.get((g['MapClass'], reg)) if reg is not None else None
            where = f"map {g['MapClass']} ({mname(g['MapClass'])})" + (f", region {reg} (level {ri['Level']}, {RN.get(ri['SubRank'], ri['SubRank'])})" if ri else '') + f", entity {g['EntityClass']} {role.get(g['EntityClass'], '')}"
        trig.append(dict(base, how=f"map talk, {t['Scenario']} on {t['EntityId']} (tag {t['Tag']})", where=where)); got = True
    for t, cs in text_cols.items():
        for c in cs:
            n = db.execute(f'select count(*) from "{t}" where "{c}"=?', (key,)).fetchone()[0]
            if n: trig.append(dict(base, how=f'{t}.{c} = key ({n} rows)', where='')); got = True
    d = db.execute('select count(*) from TbDialogInfo where StoryName=?', (key,)).fetchone()[0]
    if not got: trig.append(dict(base, how='no table sets it' + (f' (has {d} dialog lines)' if d else ''), where=''))
with open('data/story_triggers.csv', 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.DictWriter(f, ['story', 'in_TbStoryInfo', 'max_count', 'auto_run', 'res', 'how', 'where']); w.writeheader(); w.writerows(trig)

# --- note ------------------------------------------------------------------------------------------------------
cnt = collections.Counter(r['open_now'] for r in rows)
gate_keys = {k for r in rows for k in r['story_keys'].split()}
L = ['# Unlock gates (generated by scripts\\unlock_gates.py)', '',
     f"`data\\unlock_gates.csv`: all {len(rows)} TbFunctionLimitInfo rows (what opens each game function), conditions resolved to words, And/Or recovered from the raw table; 'open_now' is for level {PLAYER_LEVEL}, {RN.get(PLAYER_RANK)}, no story flags known (yes {cnt['yes']}, no {cnt['no']}, unknown {cnt['unknown']}). `data\\story_triggers.csv`: all {len(keys_used)} story keys used in any condition and what plays them (209 rows are map talks: touch/enter on an NPC entity in a map region; 141 keys have no table setter, they are set by client story scripts that are not decoded). Re-run after a re-dump.", '',
     '## Gates that fail now for the current player (open_now = no)', '', '| function | key | rule |', '|---|---|---|']
for r in rows:
    if r['open_now'] == 'no': L.append(f"| {r['function']} | {r['key0']}/{r['key1']} | {r['rule'][:200]} |")
L += ['', '## Gates with unknown state, one example per function (full list in the csv)', '', '| function | rows | example rule |', '|---|---|---|']
seen = collections.OrderedDict()
for r in rows:
    if r['open_now'] == 'unknown': seen.setdefault(r['function'], []).append(r)
for fn, rs in seen.items(): L.append(f"| {fn} | {len(rs)} | {rs[0]['rule'][:170]} |")
L += ['', '## Story keys used by gates and what plays them', '', '| story | plays | how | where |', '|---|---|---|---|']
for t in trig:
    if t['story'] in gate_keys: L.append(f"| {t['story']} | max {t['max_count']}, auto {t['auto_run']} | {t['how'][:90]} | {t['where']} |")
open('notes/unlock_gates.md', 'w', encoding='utf-8').write('\n'.join(L) + '\n')
print(len(rows), 'gates', dict(cnt), '|', len(keys_used), 'story keys,', len(trig), 'trigger rows')
