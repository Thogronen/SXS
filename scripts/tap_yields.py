r"""Per-tap rewards of map entities from the raw entity files (msgpack): StageResultAwardComponent -> reward rule ids.
Usage: python scripts\tap_yields.py C:\Github\SXS\data <tables_dir>
tables_dir = folder with WorldTap.g.bin / WorldBonus_part*.g.bin (extracted from split_UnityDataAssetPack.apk)."""
import sys, glob, os, msgpack
from sxs_common import Data, data_dir
D = Data(data_dir()); T = sys.argv[2]
def flat(x):
    return [x] if isinstance(x, int) else [y for i in x for y in flat(i)] if isinstance(x, list) else []
awards = {}
for f in sorted(glob.glob(os.path.join(T, 'WorldTap.g.bin')) + glob.glob(os.path.join(T, 'WorldBonus_part*.g.bin'))):
    u = msgpack.Unpacker(raw=False, strict_map_key=False); u.feed(open(f, 'rb').read())
    def ents(x):
        if isinstance(x, list):
            if len(x) == 3 and isinstance(x[0], int) and isinstance(x[1], int) and isinstance(x[2], list):
                yield x
            else:
                for y in x:
                    yield from ents(y)
    for blk in u:
        for ent in ents(blk):
            for name, payload in ent[2]:
                if name == 'Common.StageResultAwardComponent' and payload:
                    awards[ent[1]] = flat(msgpack.unpackb(payload[2:], raw=False))
for e in (8011, 8021, 8026, 8031, 8032, 8041, 8042, 8051, 8052, 8061, 8062):
    print('entity', e, 'rules', awards.get(e))
    for rid in awards.get(e, []):
        for r in D.rules.get(rid, []):
            print('   rule', rid, 'order', r['Order'], 'pct', r['Percent'], [D.nm(i) for i in r['IdList']], r['WeightList'], r['CountList'], 'lvl', r['LevelCountId'], 'subrank', r['SubRankCountId'], 'cond', r['Condition'])
