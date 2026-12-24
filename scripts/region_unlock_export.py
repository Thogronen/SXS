r"""Export the region unlock graph for the engine / self-play planner.
Usage: python scripts\region_unlock_export.py   -> data\region_unlock_graph.csv
One row per region: level, recommended combat rating, each kind of lock (player level, prerequisite region + progress percent,
story flags, server rank, key items needed by gates in the region) and the raw requirement text.
Source: data\entities\region_requirements.json (table-verified [V]); 'branch' regions open by adjacency (rule not traced, unverified)."""
import json, re, csv, os
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data')
R = json.load(open(os.path.join(D, 'entities', 'region_requirements.json'), encoding='utf-8'))['regions']
cols = ['map', 'region', 'name', 'tag', 'level', 'rank', 'recommended_cr', 'fast_clear_cr', 'player_level_min', 'prereq_region', 'prereq_progress_pct', 'story_flags', 'server_rank', 'gate_key_items', 'opens_by_adjacency_only', 'adjacent', 'progress_points', 'open_requirement']
with open(os.path.join(D, 'region_unlock_graph.csv'), 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.writer(f); w.writerow(cols)
    for k, v in R.items():
        t = v['open_requirement']
        pl = re.search(r'player level >= (\d+)', t)
        pr = re.findall(r'map (\d+) region (\d+) progress >= (\d+)', t)
        st = re.findall(r"story '([^']+)' played >=(\d+)", t)
        rk = re.search(r'server rank >= (\w+)', t)
        w.writerow([v['map'], v['region'], v['name'], v['tag'], v['level'], v['subrank'], v['recommended_cr'], v['fast_clear_cr'],
                    pl.group(1) if pl else '', ';'.join(f'{a}:{b}' for a, b, c in pr), ';'.join(c for a, b, c in pr),
                    ';'.join(f'{a}>={b}' for a, b in st), rk.group(1) if rk else '', v['gates'], int(t.startswith('Branch') or 'no condition' in t),
                    ';'.join(map(str, v['adjacent'])), v['progress_total'], t[:300]])
print('rows', len(R))
