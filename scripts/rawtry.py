import sys, os
from Crypto.Cipher import AES
k = bytes(((b-7)&0xff) for b in [40,49,83,108,112,123,112,117,110,44,84,63,63,42,133,40])
d=sys.argv[1]
for fn in sorted(os.listdir(d)):
    b=open(os.path.join(d,fn),"rb").read()
    if fn.endswith(".rawfile") and len(b)>1_000_000 and b[:4]!=b"FBPL":
        try:
            p=AES.new(k,AES.MODE_CBC,k[::-1]).decrypt(b[:len(b)//16*16])
            print(fn[:8], p[:60])
        except Exception as e: print(fn[:8],"ERR",e)
