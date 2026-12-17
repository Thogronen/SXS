import sqlite3,re
c=sqlite3.connect('file:data/sxs.db?mode=ro',uri=True)
tr=dict(c.execute("select zh,en from strings"))
cols=[r[1] for r in c.execute('pragma table_info(TbItemInfo)')]
for r in c.execute("select * from TbItemInfo where id between 10000 and 10999"):
    d=dict(zip(cols,r))
    t=" ".join(tr.get(v,v) for v in r if isinstance(v,str))
    if re.search(r"pulls?\b|拖拽",t,re.I):
        print(d["id"], c.execute("select name,quality from items where id=?",(d["id"],)).fetchone(), re.sub("<[^>]+>","",t)[:200])
print(cols)
