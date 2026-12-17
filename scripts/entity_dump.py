r"""Decode Ec entity files (msgpack) and print award rules of components.
Usage: python scripts\entity_dump.py <tables_dir> <FileName> [entity_id ...]
Layout seen: stream of items; each item = [classId?, [ [typeName, bin(msgpack)], ... ]]. Printed raw so the layout can be checked."""
import sys, msgpack
tdir, fname, ids = sys.argv[1], sys.argv[2], {int(x) for x in sys.argv[3:]}
b = open(f'{tdir}/{fname}.g.bin', 'rb').read()
u = msgpack.Unpacker(raw=False, strict_map_key=False); u.feed(b)
def dec(x):
    if isinstance(x, bytes):
        try:
            return dec(msgpack.unpackb(x, raw=False, strict_map_key=False))
        except Exception:
            return x
    if isinstance(x, list): return [dec(i) for i in x]
    return x
items = list(u)
print('values:', len(items), 'first:', items[0])
for item in items[1:3]:
    print(str(dec(item))[:2500]); print('--')
