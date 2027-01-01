"""The scores of every setup: the one place they come from, for the Skills page, the tier list and the phone home.
setup_scores.json: {"version": game version, "scores": {"<class line>|<playstyle>|<island 0-7>": [Map, Bosses, Events, Arena, 4v4]}}, each 0 to 100, e.g. "Sorcerer|Fire|2".
Island 0 (Verdantglade) has two lines only: the class line is then the one shown there. What is not in the file shows as X 0 (user, 1 Jan: no made-up scores, no note about examples).
Real scores are measured by the fight engine; put them in the file and run scripts\\update_hub.py."""
import json, os
AT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'setup_scores.json')


def scores():
    o = json.load(open(AT, encoding='utf-8'))['scores']
    for k, v in o.items(): assert k.count('|') == 2 and len(v) == 5 and all(isinstance(x, (int, float)) and 0 <= x <= 100 for x in v), (k, v)
    return o


def bare(lines):
    """the class data without the old invented scores"""
    return [{**d, 'w': [{k: v for k, v in w.items() if k != 's'} for w in d['w']]} for d in lines]


def check(lines):
    """a score for a setup that does not exist is a mistake, never silence"""
    have = {f"{d['n']}|{w['n']}|{i}" for d in lines for w in d['w'] for i in range(8)}; bad = [k for k in scores() if k not in have]
    assert not bad, f'setup_scores.json: no such setup {bad[:5]}'
