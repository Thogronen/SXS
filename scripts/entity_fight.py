r"""Decode Fight*_partN.g files (monsters, NPCs, pets, items, others, stages) to JSONL. Usage: python scripts\entity_fight.py <work_dir> <out_dir>
Same layout as World* (see entity_decode.py). Output <out_dir>\fight_entities.jsonl: {id, file, comps{name: decoded or null}}; null = component has no stored data (values come from tables)."""
import sys, os, glob, json, msgpack
sys.path.insert(0, os.path.dirname(__file__))
work, out = sys.argv[1:3]
def ents(x):
    if isinstance(x, list):
        if len(x) == 3 and isinstance(x[0], int) and isinstance(x[1], int) and isinstance(x[2], list) and all(isinstance(c, list) and len(c) == 2 for c in x[2]): yield x
        else:
            for y in x: yield from ents(y)
def pl(p):
    if not p: return None
    for b in (p, p[2:]):
        try: return msgpack.unpackb(b, raw=False, strict_map_key=False)
        except Exception: pass
    return {'_raw': p.hex()}
n = 0
with open(os.path.join(out, 'fight_entities.jsonl'), 'w', encoding='utf-8') as fo:
    for f in sorted(glob.glob(os.path.join(work, 'ec', 'Fight*.g.bin'))):
        u = msgpack.Unpacker(raw=False, strict_map_key=False); u.feed(open(f, 'rb').read())
        for blk in u:
            for e in ents(blk):
                fo.write(json.dumps({'id': e[1], 'file': os.path.basename(f)[:-6], 'comps': {c.split('.')[-1]: pl(p) for c, p in e[2]}}, ensure_ascii=False, default=lambda o: o.hex() if isinstance(o, bytes) else str(o)) + '\n'); n += 1
print('fight entities', n)
