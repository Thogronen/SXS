r"""Parse a YooAsset PackageManifest (v3.0.0 'OOY') into assets and bundle hashes (empirical layout).
Usage: python scripts\yoo_manifest.py <manifest.bytes>; module: parse(path) -> (assets, bundles)
assets: dict(bundle_id, address, path, guid, tags) in file order; bundles: list of (name, hash) in file order (index = bundle_id). Layout seen: header, bundle list (name str, hash str, ...), asset list (bundle_id i32, address str, path str, guid str, tags u16+strs).
Bundle file inside the APK: assets/yoo/<package>/<hash>.bundle. Verified by checking known assets (see notes/entity_regions.md)."""
import struct, sys, re
class R:
    def __init__(s, b, i=0): s.b = b; s.i = i
    def u16(s): v = struct.unpack_from('<H', s.b, s.i)[0]; s.i += 2; return v
    def i32(s): v = struct.unpack_from('<i', s.b, s.i)[0]; s.i += 4; return v
    def s(s):
        n = s.u16(); v = s.b[s.i:s.i + n].decode('utf-8'); s.i += n; return v
    def sa(s): return [s.s() for _ in range(s.u16())]
def parse(path):
    b = open(path, 'rb').read()
    bundles = [(m.group(1).decode(), m.group(2).decode()) for m in re.finditer(rb'([\x20-\x7e]{3,300}\.bundle) \x00([0-9a-f]{32})', b)]
    first = b.find(b'Assets/'); assets = []
    for start in range(first - 6 - 300, first - 5):
        if start < 0: continue
        try:
            r = R(b, start); out = []
            while r.i < len(b) - 8:
                bid = r.i32(); addr = r.s(); p = r.s(); g = r.s(); t = r.sa()
                if bid < 0 or bid > 100000 or len(g) != 32 or not p.startswith('Assets/'): break
                out.append(dict(bundle_id=bid, address=addr, path=p, guid=g, tags=t))
        except Exception: pass
        if len(out) > len(assets): assets = out
        if len(assets) > 100: break
    return assets, bundles
if __name__ == '__main__':
    a, bu = parse(sys.argv[1]); print(len(a), 'assets', len(bu), 'bundles'); print(a[0]); print(bu[:3])
