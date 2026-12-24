r"""Decode Fight*_partN.g files (monsters, NPCs, pets, items, others, stages) to JSONL. Usage: python scripts\entity_fight.py <work_dir> <out_dir> [fallback_dir ...]
An entity found in an earlier folder is not replaced by one from a fallback folder.
<work_dir> holds the files themselves or an ec\ folder with them. Same layout as World* (see entity_decode.py). Output <out_dir>\fight_entities.jsonl: {id, file, comps{name: decoded or null}}; null = component has no stored data (values come from tables).
A file that is not this layout (fight_scene) is named and skipped."""
import sys, os, glob, json, msgpack
sys.path.insert(0, os.path.dirname(__file__))
dirs, out = [sys.argv[1]] + sys.argv[3:], sys.argv[2]
dirs = [os.path.join(d, 'ec') if os.path.isdir(os.path.join(d, 'ec')) else d for d in dirs]
def ents(x):
    if isinstance(x, list):
        if len(x) == 3 and isinstance(x[0], int) and isinstance(x[1], int) and isinstance(x[2], list) and all(isinstance(c, list) and len(c) == 2 for c in x[2]): yield x
        else:
            for y in x: yield from ents(y)
def keyed(pairs): return {json.dumps(k) if isinstance(k, (list, dict)) else k: v for k, v in pairs}      # some maps are keyed by a list
def pl(p):
    if not p: return None
    for b in (p, p[2:]):
        try: return msgpack.unpackb(b, raw=False, strict_map_key=False, object_pairs_hook=keyed)
        except Exception: pass
    return {'_raw': p.hex()}
n, skipped, done = 0, [], set()
with open(os.path.join(out, 'fight_entities.jsonl'), 'w', encoding='utf-8') as fo:
    for k, f in ((k, f) for k, d in enumerate(dirs) for f in sorted(glob.glob(os.path.join(d, 'Fight*.g.bin')))):
        if os.path.basename(f).startswith('fight_'): continue          # scene lists, not entities (Windows matches names without case)
        u = msgpack.Unpacker(raw=False, strict_map_key=False, object_pairs_hook=keyed); u.feed(open(f, 'rb').read())
        try:
            for blk in u:
                for e in ents(blk):
                    if k and e[1] in done: continue
                    done.add(e[1])
                    fo.write(json.dumps({'id': e[1], 'file': os.path.basename(f)[:-6], 'comps': {c.split('.')[-1]: pl(p) for c, p in e[2]}}, ensure_ascii=False, default=lambda o: o.hex() if isinstance(o, bytes) else str(o)) + '\n'); n += 1
        except Exception as e:
            skipped.append('%s (%s)' % (os.path.basename(f), type(e).__name__))
print('fight entities', n, 'skipped files', skipped)
