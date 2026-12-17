import sys, os
from Crypto.Cipher import AES
k = bytes(((b-7)&0xff) for b in [40,49,83,108,112,123,112,117,110,44,84,63,63,42,133,40])
src, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
for fn in os.listdir(src):
    if not fn.endswith(".dll"): continue
    b = open(os.path.join(src,fn),"rb").read()
    if b[:2]==b"MZ": open(os.path.join(out,fn),"wb").write(b); print(fn,"plain"); continue
    try:
        p = AES.new(k, AES.MODE_CBC, k[::-1]).decrypt(b)
        pad = p[-1]; p = p[:-pad] if 1<=pad<=16 else p
        open(os.path.join(out,fn),"wb").write(p); print(fn, p[:2], len(p))
    except Exception as e: print(fn,"ERR",e)
