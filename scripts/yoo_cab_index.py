r"""Map CAB-names (Unity serialized file names) to YooAsset bundle hashes by reading only UnityFS headers.
Usage: python scripts\yoo_cab_index.py <apk> <out.json>   -> {cab: bundle_hash}. Read-only; ~20k small reads."""
import sys, zipfile, struct, json, io, re
import lz4.block
def cstr(b, i):
    j = b.index(b'\0', i); return b[i:j].decode(), j + 1
def cabs(head):
    assert head[:7] == b'UnityFS'
    i = 8; ver = struct.unpack_from('>I', head, i)[0]; i += 4
    _, i = cstr(head, i); _, i = cstr(head, i)
    size, cbi, ubi, flags = struct.unpack_from('>qIII', head, i); i += 20
    if ver >= 7: i = (i + 15) // 16 * 16
    if flags & 0x80: return None
    data = head[i:i + cbi]
    comp = flags & 0x3f
    if comp == 0: info = data
    elif comp in (2, 3): info = lz4.block.decompress(data, uncompressed_size=ubi)
    else: return None
    p = 16; nb = struct.unpack_from('>i', info, p)[0]; p += 4 + nb * 10
    nn = struct.unpack_from('>i', info, p)[0]; p += 4; out = []
    for _ in range(nn):
        p += 20; name, p = cstr(info, p); out.append(name)
    return out
if __name__ == '__main__':
    z = zipfile.ZipFile(sys.argv[1]); res = {}; bad = 0
    for n in z.namelist():
        m = re.match(r'assets/yoo/DefaultPackage/([0-9a-f]{32})\.bundle$', n)
        if not m: continue
        with z.open(n) as f: head = f.read(65536)
        try:
            for c in cabs(head) or []:
                if c.startswith('CAB-') and not c.endswith('.resS'): res[c] = m.group(1)
        except Exception: bad += 1
    json.dump(res, open(sys.argv[2], 'w')); print(len(res), 'cabs', bad, 'unparsed')
