import sys, os, re, struct
W=sys.argv[1]
b=open(os.path.join(W,"extract","11e11b3ef06eaece6061f07f8f399542.rawfile"),"rb").read()
print(len(b), b[:48].hex())
for m in re.finditer(rb'[A-Za-z0-9_./\-]{4,80}\.(csv|txt|json|g)\b',b): print(m.start(),m.group().decode())
