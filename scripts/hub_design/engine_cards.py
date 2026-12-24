"""Banner texts -> engine_cards.json: the progression engine's own plan for each day, nothing added here. Wording lives in scripts\\progression\\words.py."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from progression import run_plans

if __name__ == '__main__':
    plans = run_plans(int(sys.argv[1]) if len(sys.argv) > 1 else 29)
    json.dump(dict(source='scripts/progression run_plans, free-to-play Mage', days={p['day']: p for p in plans}),
              open(os.path.join(HERE, 'engine_cards.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    for p in plans: print(p['day'], p['today'], '|', p['today_how'], '|', [n['text'] for n in p['notices']])
