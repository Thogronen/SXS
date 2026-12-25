"""The design boards are built from released game data only (notes\\release_gate.md).

path('data/level_props.csv') -> that file in data\\releases\\<released>\\; the database is data\\sxs_public.db.
A game file the snapshot does not hold is an error, never a quiet read of the full data."""
import json, os

# written by scripts here or derived lists that name released ids only: no snapshot copy exists
UNSNAPPED = ('data/cosmetics.csv', 'data/monster_resistances.csv')
SXS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def path(*parts):
    rel = '/'.join(parts).replace('\\', '/')
    if rel in ('data/sxs.db', 'data/sxs_public.db'):
        out = os.path.join(SXS, 'data', 'sxs_public.db')
    elif rel in UNSNAPPED:
        return os.path.join(SXS, rel).replace('\\', '/')               # may not exist yet (cosmetics.py writes it)
    else:
        with open(os.path.join(SXS, 'data', 'release.json'), encoding='utf-8') as f:
            out = os.path.join(SXS, 'data', 'releases', json.load(f)['released'], rel)
    if not os.path.exists(out):
        raise FileNotFoundError('not in the released data: ' + rel)
    return out.replace('\\', '/')
