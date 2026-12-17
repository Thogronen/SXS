r"""Decode StageResultAwardComponent (reward rule ids) for every entity in the raw entity files.
Usage: python scripts\entity_awards.py C:\Github\SXS\data <tables_dir> [entity_id ...]
Layout: each World*.g.bin is a stream of msgpack values: counts then a list of [0, entityClassId, [[componentName, payload]...]].
Payload has a 2-byte header; the rest is msgpack. StageResultAwardComponent = [[ [ruleIds] ]] (one list of rule ids per state index)."""
import sys, glob, os, msgpack
from sxs_common import Data, data_dir

def ents(x):
    if isinstance(x, list):
        if len(x) == 3 and isinstance(x[0], int) and isinstance(x[1], int) and isinstance(x[2], list):
            yield x
        else:
            for y in x:
                yield from ents(y)

def load_all(tdir):
    out = {}
    for f in sorted(glob.glob(os.path.join(tdir, 'World*.g.bin'))):
        u = msgpack.Unpacker(raw=False, strict_map_key=False); u.feed(open(f, 'rb').read())
        for blk in u:
            for e in ents(blk):
                comps = {}
                for n, p in e[2]:
                    if p:
                        try: comps[n.split('.')[-1]] = msgpack.unpackb(p[2:], raw=False)
                        except Exception: comps[n.split('.')[-1]] = p
                out[e[1]] = (os.path.basename(f), comps)
    return out

if __name__ == '__main__':
    D = Data(data_dir()); allents = load_all(sys.argv[2])
    ids = [int(x) for x in sys.argv[3:]]
    ext = {r['EntityClassId']: r for r in D.j('TbEntityExtendParameterInfo')}
    for i in ids or sorted(allents):
        fn, c = allents[i]
        aw = c.get('StageResultAwardComponent')
        print(i, fn, ext.get(i, {}).get('WorldStageType'), ext.get(i, {}).get('Memo'), 'award', aw)
