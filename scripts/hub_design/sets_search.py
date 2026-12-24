"""Jobs for sets_search.mjs, then sets.json: per island, fight (boss, packs, arena) and class: 4 Techniques in slot order, 4 Charms. python sets_search.py <rules dir> [islands]
Crucible bosses, keys island|class|c0..c6: python crucible_fights.py <dir>, extract_rules.py on it, python sets_search.py <dir> 0,1,2,3,4,5,6,7 cru"""
import json, os, sqlite3, subprocess, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..')); D = sys.argv[1]; ISL = [int(x) for x in (sys.argv[2] if len(sys.argv) > 2 else '0,1,2,3,4,5,6,7').split(',')]
con = sqlite3.connect('file:' + os.path.join(ROOT, 'data', 'sxs.db') + '?mode=ro', uri=True); R = json.load(open(D + '/rules_surv.json', encoding='utf-8')); NM = dict(con.execute('select id,name from items'))
P = {p: (r, json.loads(s or '[]'), pre) for p, r, s, pre in con.execute('select Profession,Rank,Skills,PrePro from TbProfessionBaseInfo')}
ST = {r[0]: [float(x or 0) for x in r[1:]] for r in con.execute('select internal_name, base_hp_pct, base_atk_pct, base_def_pct, base_spd_pct, block_pct, crit_pct, block_pierce_pct, crit_res_pct, cure_add_pct from decoded_class_stats')}
def line(c):
    o = []
    while c in P and c != 'None': o.append(c); c = P[c][2]
    return o[::-1]
ENDS = {b: line(t) for t in P if P[t][0] == max(v[0] for v in P.values()) for b in line(t)[1:2]}
passive = lambda i: str(i) in R['charms'] or bool(con.execute("select 1 from items where id=? and type like '%assive%'", (i,)).fetchone()) or i >= 10500
jobs, left = [], {}
for i in ISL:
    want = {c: ENDS[c][:i + 1] for c in ('Shushi', 'Xianzhe', 'Huwei', 'Doushi')} if i else {'Fashi': ['Fashi'], 'Zhanshi': ['Zhanshi']}
    avg = [sum(1 + ST[w[-1]][k] / 100 for w in want.values()) / len(want) for k in range(4)]; own = [1 + x / 100 for x in ST['Fashi'][:4]]
    for c, w in want.items():
        ids = list(dict.fromkeys(s for x in w for s in P[x][1])); a = [str(s) for s in ids if str(s) in R['skills'] and not R['skills'][str(s)].get('noop')]; b = [str(s) for s in ids if str(s) in R['charms']]
        left[f'{i}|{c}'] = [NM.get(s) for s in ids if str(s) not in a and str(s) not in b]; st = ST[w[-1]]
        jobs.append(dict(key=f'{i}|{c}', pool=a, charms=b, start=[x for x in b if not R['charms'][x].get('noop')][:4], mul=dict(zip(('MaxHp', 'Attack', 'Defence', 'Speed'), [(1 + st[k] / 100) / own[k] for k in range(4)])),
                         add=dict(zip(('BlockPercent', 'CritRatePercent', 'BlockAvoidPercent', 'CritAvoidPercent', 'CureAddPercent'), [x / 100 for x in st[4:]])), mon=dict(zip(('MaxHp', 'Attack', 'Defence', 'Speed'), [avg[k] / own[k] for k in range(4)]))))
        print(jobs[-1]['key'], len(a), 'Techniques', len(b), 'Charms; cannot play', len(left[f'{i}|{c}']), flush=True)
CRU = len(sys.argv) > 3 and dict(sim=os.path.abspath(D + '/sxs_sim_scen.json'), groups={f'c{i}': [f'crucible: {7000 + i}'] for i in range(7)}) or {}
json.dump(dict(jobs=jobs, seeds=[1, 2], **CRU), open(D + '/jobs.json', 'w')); subprocess.run(['node', os.path.join(HERE, 'sets_search.mjs'), D, D + '/jobs.json', D + '/found.json'], check=True)
res = collections.defaultdict(list)
for r in json.load(open(D + '/found.json')): res[r['key']].append(r)
f = os.path.join(HERE, 'sets.json'); old = json.load(open(f, encoding='utf-8')) if os.path.exists(f) and (CRU or len(ISL) < 8) else dict(sets={}, left={})
for k, v in sorted(res.items()):
    v.sort(key=lambda r: -r['score']); b = v[0]; old['sets'][k] = [[int(x) for x in b['order']], [int(x) for x in b['charms']]]
    print(k, [NM[int(x)] for x in b['order']], [NM[int(x)] for x in b['charms']], '| second search', f"{v[-1]['score'] / b['score']:.3f}", len(set(v[-1]['order']) & set(b['order'])), 'same')
old['left'].update(left if not CRU else {}); json.dump(old, open(f, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
