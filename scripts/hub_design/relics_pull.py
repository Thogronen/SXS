"""Where to pull, from the engine (op badges, notes/facts.md RF015) for the example collection -> relics_pull.json, plus the region pictures.
{island: {class: {badge: [[pool, element or -1, Power for 10 pulls, move on after n pulls or 0, to pool]]}}}, best first. All regions of the islands so far count as open; slots at the island's top relic level."""
import json, os, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); SXS = os.path.dirname(os.path.dirname(HERE)); sys.path.insert(0, HERE); sys.path.insert(1, os.path.join(SXS, 'scripts'))
from p_setup import STARS_OF
from relics_data import CLS, line
P = json.load(open(os.path.join(HERE, 'relics_cab.json'), encoding='utf-8')); OWN = {int(k): v[1] for k, v in STARS_OF.items()}; REG = {r['id']: r['r'] for r in P['relics']}
os.chdir(SXS); import region_characters; CHAR = region_characters.build(); GAME = json.load(open('engine/data/game.json', encoding='utf-8')); D = json.load(open('sim_port/data/relic_pulls.json', encoding='utf-8'))
ISM = [11, 12, 13, 14, 17, 19, 21, 23]; NAMES = [c['t'] for c in P['coll']]; IDS = [next(p['id'] for p in D['pools'] if p['name'] == n) for n in NAMES]; ELS = ('Wind', 'Water', 'Fire', 'Light', 'Dark'); HELD = {'301': 40, '302': 120, '303': 20, '304': 0, '311': 10}
# the engine reads a private copy of its program, so another session's rebuild cannot disturb this run
EXE = os.path.join(tempfile.mkdtemp(), 'battle_cli.exe'); open(EXE, 'wb').write(open('sim_port/rust/target/release/battle_cli.exe', 'rb').read())

def ask(isl):
    c = CHAR.get(isl) or CHAR[str(isl)]; pl = {**GAME['player'], 'sheet': {**GAME['player']['sheet'], **c['stats']}, 'companions': {'pet': {'name': None}, 'party': [], 'partners': {}, 'partner_level': 44}, **{k: c[k] for k in ('level', 'subrank', 'subrank_idx', 'skill_rank', 'skill_level')}}
    regions = [i for i, q in zip(IDS, P['coll']) if ISM.index(q['m']) <= isl]; rel = [dict(id=k, star=v) for k, v in OWN.items() if REG[k] <= isl]
    qs = [dict(op='badges', by='power', cls=line(isl, k), relics=rel, regions=regions, slots={e: [P['isl'][isl]['rl']] * 4 for e in ELS}, held=HELD, base_scale=c['scale_from_curve'], fights=[], stats_out=False) for k in CLS]
    r = subprocess.run([EXE, 'engine/data/game.json', 'engine/data/rules.json'], input='\n'.join(json.dumps(x) for x in [dict(op='player', player=pl)] + qs) + '\n', capture_output=True, text=True, encoding='utf-8'); assert not r.returncode, r.stderr[-600:]
    out = {}
    for k, l in enumerate(r.stdout.splitlines()[1:]):
        a = json.loads(l); assert 'error' not in a, a; out[k] = {}
        for b in a['badges']:
            seen, rows = set(), []
            for x in sorted(b['regions'], key=lambda x: -x['mean']['power']):
                if x['region'] in seen: continue
                seen.add(x['region']); m = x.get('move') or {}; rows.append([IDS.index(x['region']), ELS.index(x['element']) if 'element' in x else -1, round(10 * x['mean']['power']), m.get('after') or 0, IDS.index(m['region']) if m.get('region') else -1])
            out[k][b['badge']] = rows
    return isl, out

if __name__ == '__main__':
    todo = [int(x) for x in sys.argv[1:]] or range(8)
    with ThreadPoolExecutor(4) as ex: res = dict(ex.map(ask, todo))
    if len(res) == 8: json.dump(res, open(os.path.join(HERE, 'relics_pull.json'), 'w'), separators=(',', ':'))
    print({i: {b: r[:2] for b, r in v[0].items()} for i, v in res.items()})
    from PIL import Image      # region pictures at their own size, without the game's frame
    for n, m in enumerate(ISM): Image.open(os.path.join(os.environ['TEMP'], 'cb', f'ImgBg_CollectBook_Map_{m}.png')).convert('RGB').crop((12, 11, 745, 246)).save(os.path.join(HERE, 'sprites', f'relic_place{n}.jpg'), quality=90)
