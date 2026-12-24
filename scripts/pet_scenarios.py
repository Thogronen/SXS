r"""4-Scenario Fantomon (Pet) Tier List via Rust battle_cli.exe (sim_port\rust).
Scenarios:
  1. Farm / Packs (multi-enemy): farm (lv44 wolf pair), farm (lv44 pack+rider)
  2. Bosses (1v1): boss Golem lv44, boss Geocrusher (dungeon), boss Golem lv50
  3. Events (DPS race, TTK-only): boss Geocrusher (dungeon), boss Golem lv50
  4. PvP (Arena, 26004 + 26005/26025): 1v1 vs Mage, Sorcerer, Warrior, Knight, Fighter, Sage

Writes data\pet_scenarios.csv and notes\pet_scenarios.md."""
import csv
import json
import math
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import battle_sim as b
import companions as comp

EXE = os.path.join(ROOT, 'sim_port', 'rust', 'target', 'release', 'battle_cli.exe')
GAME_JSON = os.path.join(ROOT, 'engine', 'data', 'game.json')
RULES_JSON = os.path.join(ROOT, 'engine', 'data', 'rules.json')
PETS_JSON = os.path.join(ROOT, 'sim_port', 'data', 'pets.json')

CLASS_NAMES = {
    'Fashi': 'Mage',
    'Shushi': 'Sorcerer',
    'Xianzhe': 'Sage',
    'Zhanshi': 'Warrior',
    'Huwei': 'Knight',
    'Doushi': 'Duelist',
}
CLASSES = ['Fashi', 'Shushi', 'Xianzhe', 'Zhanshi', 'Huwei', 'Doushi']
LEVEL = 50
SKL = 38

SCENARIOS = {
    'Packs': {
        'fights': [{'stage': 'farm (lv44 wolf pair)'}, {'stage': 'farm (lv44 pack+rider)'}],
        'arena': False,
        'mode': 'margin',
    },
    'Bosses': {
        'fights': [{'stage': 'boss Golem lv44'}, {'stage': 'boss Geocrusher (dungeon)'}, {'stage': 'boss Golem lv50'}],
        'arena': False,
        'mode': 'margin',
    },
    'Events_DPS': {
        'fights': [{'stage': 'boss Geocrusher (dungeon)'}, {'stage': 'boss Golem lv50'}],
        'arena': False,
        'mode': 'dps',
    },
    'PvP_Arena': {
        'fights': [{'opp': c} for c in ('Fashi', 'Shushi', 'Zhanshi', 'Huwei', 'Doushi', 'Xianzhe')],
        'arena': True,
        'mode': 'margin',
    },
}

cli = subprocess.Popen(
    [EXE, GAME_JSON, RULES_JSON, PETS_JSON],
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    text=True,
    encoding='utf-8',
    cwd=ROOT,
)


def ask(req):
    cli.stdin.write(json.dumps(req) + '\n')
    cli.stdin.flush()
    r = json.loads(cli.stdout.readline())
    if isinstance(r, dict) and 'error' in r:
        raise RuntimeError(r['error'])
    return r


def score_run(base, cur, mode):
    n = len(base)
    faster = math.exp(sum(math.log(x[0] / y[0]) for x, y in zip(base, cur)) / n) - 1.0
    longer = math.exp(sum(math.log(y[1] / x[1]) for x, y in zip(base, cur)) / n) - 1.0
    if mode == 'dps':
        sc = sum(math.log(x[0] / y[0]) for x, y in zip(base, cur)) / n
    else:
        sc = sum(math.log(x[0] / y[0]) + math.log(y[1] / x[1]) for x, y in zip(base, cur)) / n
    return round(100 * faster, 1), round(100 * longer, 1), round(100 * sc, 2)


def tier_of(score, best):
    if best <= 0:
        return 'D'
    r = score / best
    return 'S' if r >= 0.75 else 'A' if r >= 0.50 else 'B' if r >= 0.25 else 'C' if r > 0 else 'D'


pets_blob = json.load(open(PETS_JSON, encoding='utf-8'))
extra_pets = ('Hexitty', 'Nyxarchon', 'Mumpkin', 'Brave Duck', 'Chomusuke', 'Aegiswing', 'Pandarial', 'Prismora', 'Luminarch Steed', 'Cabbage Dog')
pet_names = sorted(set(comp.PETS.keys()) | {p for p in extra_pets if p in pets_blob.get('pets', {})})
pet_cfgs = [None] + [
    {
        'name': name,
        'level': LEVEL,
        'rank': None,
        'skl': SKL,
        'share': 1.0,
        'gs': 1.0,
        'flat': comp.FLAT[0],
        'buff': 0,
        'subs': [],
        'mode': 'stats' if (comp.PETS.get(name) or pets_blob['pets'].get(name, {})).get('on') == 'none' else 'main',
    }
    for name in pet_names
]

csv_rows = []
summary = {}  # (cls, scen) -> list of (name, tier, score, faster, longer)

for cls in CLASSES:
    st, _ = b.character(cls)
    for sname, sc in SCENARIOS.items():
        res = ask({'op': 'petrun', 'cls': cls, 'stats': st, 'fights': sc['fights'], 'arena': sc['arena'], 'pets': pet_cfgs})
        base = res[0]
        scored = []
        for name, cur in zip(pet_names, res[1:]):
            fast, long, val = score_run(base, cur, sc['mode'])
            scored.append((name, val, fast, long))
        scored.sort(key=lambda x: -x[1])
        best = scored[0][1] if scored else 1.0
        ranked = [(n, tier_of(v, best), v, f, l) for n, v, f, l in scored]
        summary[(cls, sname)] = ranked
        for idx, (n, t, v, f, l) in enumerate(ranked, 1):
            csv_rows.append({
                'Class': CLASS_NAMES[cls],
                'Scenario': sname,
                'Rank': idx,
                'Tier': t,
                'Pet': n,
                'Quality': (comp.PETS.get(n) or {}).get('quality') or pets_blob.get('item_quality', {}).get(str(pets_blob['pets'].get(n, {}).get('id', '')), ''),
                'Score': v,
                'FasterPct': f,
                'LongerPct': l,
            })

cli.terminate()

csv_path = os.path.join(ROOT, 'data', 'pet_scenarios.csv')
with open(csv_path, 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(csv_rows[0].keys()))
    w.writeheader()
    w.writerows(csv_rows)

md_path = os.path.join(ROOT, 'notes', 'pet_scenarios.md')
with open(md_path, 'w', encoding='utf-8') as f:
    f.write('# 4-Scenario Fantomon (Pet) Tier List (Rust Engine)\n\n')
    f.write('Generated via `sim_port\\rust\\target\\release\\battle_cli.exe` (`scripts\\pet_scenarios.py`).\n')
    f.write(f'Baseline: Lv {LEVEL} pet, skill Lv {SKL}, main slot, no sub pets, no aptitude.\n')
    f.write('Full CSV: `data\\pet_scenarios.csv`.\n\n')
    f.write('Scenarios:\n')
    f.write('- **Packs:** `farm (lv44 wolf pair)` + `farm (lv44 pack+rider)` (margin: faster + longer)\n')
    f.write('- **Bosses:** `boss Golem lv44`, `boss Geocrusher (dungeon)`, `boss Golem lv50` (margin: faster + longer)\n')
    f.write('- **Events (DPS):** `boss Geocrusher (dungeon)`, `boss Golem lv50` (kill speed only)\n')
    f.write('- **PvP (Arena):** 1v1 vs all 6 classes with **Beauty of Balance I (`26004`)** & **Swift Resolution (`26005`/`26025`)**\n\n')

    for cls in CLASSES:
        f.write(f'## {CLASS_NAMES[cls]}\n\n')
        f.write('| Rank | Packs | Bosses (1v1) | Events (DPS) | PvP (Arena) |\n')
        f.write('|---|---|---|---|---|\n')
        cols = [summary[(cls, s)] for s in ('Packs', 'Bosses', 'Events_DPS', 'PvP_Arena')]
        for i in range(len(pet_names)):
            cells = []
            for col in cols:
                n, t, v, _, _ = col[i]
                cells.append(f'**[{t}]** {n} ({v})')
            f.write(f'| #{i+1} | ' + ' | '.join(cells) + ' |\n')
        f.write('\n')

print(f'Wrote {len(csv_rows)} rows to {csv_path} and {md_path}')
