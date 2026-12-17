r"""Decode per-map entity placements (map_<mapId>.g) into JSONL.
Usage: python scripts\entity_maps.py <work_dir> <out_dir>   (work_dir from entity_decode.py)
Each file = one msgpack value [[ [mapId, instanceId, [[componentName, payload]...]], ... ]]. Payload is msgpack bytes (or raw bytes when not msgpack).
Output <out_dir>\map_instances.jsonl: {map, inst, class, name, pos, comps:{LoXxx: decoded}}."""
import sys, os, glob, json, msgpack
work, out = sys.argv[1:3]
def dec(x):
    if isinstance(x, msgpack.ExtType): return {'_ext': x.code, 'hex': x.data.hex()}
    if isinstance(x, bytes):
        try: return dec(msgpack.unpackb(x, raw=False, strict_map_key=False))
        except Exception: return {'_raw': x.hex()}
    if isinstance(x, list): return [dec(i) for i in x]
    return x
n = 0
with open(os.path.join(out, 'map_instances.jsonl'), 'w', encoding='utf-8') as fo:
    for f in sorted(glob.glob(os.path.join(work, 'ec', 'map_*.g.bin'))):
        u = msgpack.Unpacker(raw=False, strict_map_key=False); u.feed(open(f, 'rb').read())
        for blk in u:
            for e in blk[0]:
                comps = {c.split('.')[-1]: dec(p) for c, p in e[2]}
                le = comps.get('LoEntityComponent') or [[None], None, None, None]
                gt = comps.get('LoGridTransformComponent')
                fo.write(json.dumps({'map': e[0], 'inst': e[1], 'class': le[0][0], 'name': le[3] if len(le) > 3 else None,
                                     'pos': gt[0] if isinstance(gt, list) else None, 'comps': comps}, ensure_ascii=False) + '\n'); n += 1
print('instances', n)
