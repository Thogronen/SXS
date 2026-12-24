"""Build data/sxs.db from data/json/*.json (+ English strings).  Usage: python scripts\\build_db.py [data_dir]

Creates: one table per Luban table (Tb names kept), `<col>_en` columns where Chinese text resolves,
_tables/_columns/links metadata, strings, views (items, skills, tasks...), and the item_flows ledger.
Nested lists/objects stay as JSON text columns.  Rebuilds from scratch every run.
"""
import csv, glob, json, os, re, sqlite3, sys, time, collections

sys.stdout.reconfigure(encoding="utf-8")
ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
ROOT = os.path.abspath(ROOT)
DB = os.path.join(ROOT, "sxs.db")
SKIPPED = []  # the four former gaps decode with scripts/dumper/stub_unity (UnityEngine.Vector3 stub)
CJK = re.compile(r"[㐀-鿿]")


def jl(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def isnum(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


# ------------------------------------------------------------------ load
t0 = time.time()
zh2en = {}
with open(os.path.join(ROOT, "strings_en_zh.csv"), encoding="utf-8-sig") as f:
    for r in csv.DictReader(f):
        if r["english"] and r["chinese"] and r["chinese"] not in zh2en:
            zh2en[r["chinese"]] = r["english"]
item_en = {}
with open(os.path.join(ROOT, "items.csv"), encoding="utf-8-sig") as f:
    for r in csv.DictReader(f):
        if r["name_en"]:
            item_en[int(r["id"])] = r["name_en"]

tables = {}
for p in sorted(glob.glob(os.path.join(ROOT, "json", "Tb*.json"))):
    tables[os.path.basename(p)[:-5]] = jl(p)

if os.path.exists(DB):
    os.remove(DB)
con = sqlite3.connect(DB)
con.execute("PRAGMA journal_mode=OFF")
con.execute("PRAGMA synchronous=OFF")
cur = con.cursor()
cur.execute("CREATE TABLE strings(zh TEXT PRIMARY KEY, en TEXT)")
cur.executemany("INSERT INTO strings VALUES(?,?)", zh2en.items())
cur.execute("CREATE TABLE _tables(name TEXT PRIMARY KEY, rows INTEGER, key_col TEXT, n_cols INTEGER, purpose TEXT)")
cur.execute("CREATE TABLE _columns(tbl TEXT, col TEXT, type TEXT, nested INTEGER, has_en INTEGER, sample TEXT)")
cur.execute("CREATE TABLE _skipped(name TEXT, reason TEXT)")
for s in SKIPPED:
    cur.execute("INSERT INTO _skipped VALUES(?,?)", (s, "undecoded (no json)" if s not in tables else "skipped"))

# ------------------------------------------------------------------ tables
keycols = {}   # table -> key column name or None
colinfo = {}   # table -> {col: set of kinds}


def pick_key(rows, cols):
    for cand in ["Id", "ClassId", "ID", "id"] + [c for c in cols if c.endswith("Id") or c.endswith("ClassId")]:
        if cand in cols:
            vals = [r.get(cand) for r in rows]
            if all(isinstance(v, (int, str)) and not isinstance(v, bool) for v in vals) and len(set(vals)) == len(vals):
                return cand
    for c in cols[:3]:
        vals = [r.get(c) for r in rows]
        if all(isinstance(v, (int, str)) and not isinstance(v, bool) for v in vals) and len(set(vals)) == len(vals):
            return c
    return None


for tname, rows in tables.items():
    cols = []
    seen = set()
    for r in rows:
        for k in r:
            if k not in seen:
                seen.add(k); cols.append(k)
    if not cols:
        cols = ["_empty"]
    kinds = {}
    for c in cols:
        ks = set()
        for r in rows:
            v = r.get(c)
            if v is None: continue
            ks.add("nested" if isinstance(v, (dict, list)) else "bool" if isinstance(v, bool) else "int" if isinstance(v, int) else "real" if isinstance(v, float) else "text")
        kinds[c] = ks
    colinfo[tname] = kinds
    keycols[tname] = pick_key(rows, cols) if rows else None
    # English columns
    en_cols = []
    for c in cols:
        if "text" in kinds[c] and "nested" not in kinds[c]:
            hit = 0
            for r in rows:
                v = r.get(c)
                if isinstance(v, str) and CJK.search(v) and (v in zh2en):
                    hit += 1
            if hit:
                en_cols.append(c)
    defs, names, used = [], [], set()
    for c in cols:
        k = kinds[c]
        if "nested" in k: ty = "TEXT"
        elif k <= {"bool", "int"}: ty = "INTEGER"
        elif k <= {"bool", "int", "real"}: ty = "REAL"
        else: ty = "TEXT"
        nm = c
        while nm.lower() in used: nm += "_"
        used.add(nm.lower()); names.append(nm)
        defs.append(f'"{nm}" {ty}')
    en_names = []
    for c in en_cols:
        nm = c + "_en"
        while nm.lower() in used: nm += "_"
        used.add(nm.lower()); en_names.append(nm); defs.append(f'"{nm}" TEXT')
    cur.execute(f'CREATE TABLE "{tname}"({",".join(defs)})')
    out = []
    for r in rows:
        line = []
        for c in cols:
            v = r.get(c)
            if isinstance(v, (dict, list)) or ("nested" in kinds[c] and v is not None):
                v = json.dumps(v, ensure_ascii=False, separators=(",", ":"))
            elif isinstance(v, bool): v = int(v)
            line.append(v)
        for c in en_cols:
            v = r.get(c)
            e = zh2en.get(v) if isinstance(v, str) else None
            if tname == "TbItemInfo" and c == "Name":
                e = item_en.get(r.get("ClassId"), e)
            line.append(e)
        out.append(line)
    if out:
        cur.executemany(f'INSERT INTO "{tname}" VALUES({",".join("?" * (len(cols) + len(en_cols)))})', out)
    kc = keycols[tname]
    if kc:
        nm = names[cols.index(kc)]
        cur.execute(f'CREATE INDEX "ix_{tname}_{nm}" ON "{tname}"("{nm}")')
    cur.execute("INSERT INTO _tables(name,rows,key_col,n_cols) VALUES(?,?,?,?)", (tname, len(rows), kc, len(cols)))
    for c in cols:
        ex = None
        for r in rows[:50]:
            if r.get(c) is not None:
                ex = json.dumps(r[c], ensure_ascii=False)[:60]; break
        cur.execute("INSERT INTO _columns VALUES(?,?,?,?,?,?)",
                    (tname, c, "/".join(sorted(kinds[c])) or "null", int("nested" in kinds[c]), int(c in en_cols), ex))
con.commit()
print(f"tables loaded: {len(tables)} in {time.time()-t0:.1f}s")

# ------------------------------------------------------------------ views
def mkview(name, table, idcol, namecol, extra=""):
    if table in tables and idcol in colinfo[table]:
        en = f'"{namecol}_en"' if "text" in colinfo[table].get(namecol, ()) else None
        cols = [f'"{idcol}" AS id']
        if namecol in colinfo[table]:
            cols.append(f'COALESCE({en},"{namecol}") AS name' if en and cur.execute(
                "SELECT 1 FROM _columns WHERE tbl=? AND col=? AND has_en=1", (table, namecol)).fetchone() else f'"{namecol}" AS name')
        cur.execute(f'CREATE VIEW {name} AS SELECT {",".join(cols)}{extra} FROM "{table}"')

cur.execute('''CREATE VIEW items AS SELECT ClassId AS id, COALESCE(Name_en,Name) AS name, Name AS name_zh,
  ItemType AS type, Quality AS quality FROM TbItemInfo''')
mkview("skills", "TbSkillInfo", "ClassId", "Name")
mkview("tasks", "TbTaskInfo", "Id", "Name")
mkview("monsters", "TbMonsterInfo", "ClassId", "Name")
mkview("shops", "TbShopInfo", "Id", "Name")
con.commit()

# ------------------------------------------------------------------ links (inferred FKs)
def int_values(v, out):
    if isinstance(v, bool): return
    if isinstance(v, int): out.add(v)
    elif isinstance(v, list):
        for x in v:
            if isinstance(x, int) and not isinstance(x, bool): out.add(x)
            elif isinstance(x, list): int_values(x, out)

keysets = {}
for t, kc in keycols.items():
    if kc and tables[t] and all(isinstance(r.get(kc), int) for r in tables[t]) and len(tables[t]) >= 3:
        keysets[t] = {r[kc] for r in tables[t]}
cur.execute("CREATE TABLE links(from_table TEXT, from_col TEXT, to_table TEXT, to_col TEXT, coverage REAL, distinct_vals INTEGER, basis TEXT)")
STEM = re.compile(r"(ClassId|Ids|IdList|Id|IDs|ID)$")
link_rows = []
for t, rows in tables.items():
    if not rows: continue
    for c, ks in colinfo[t].items():
        if not c.lower().endswith(("id", "ids", "idlist", "classid")) and "Id" not in c: continue
        if ks - {"int", "nested"} or not ks: continue
        vals = set()
        for r in rows:
            v = r.get(c)
            if v is not None: int_values(v, vals)
        vals.discard(0); vals.discard(-1)
        if not vals: continue
        stem = STEM.sub("", c).lower()
        best = []
        for tt, ksx in keysets.items():
            if tt == t and c == keycols[t]: continue
            cov = len(vals & ksx) / len(vals)
            if cov < 0.9: continue
            tl = tt.lower()
            name_hit = (len(stem) >= 3 and stem in tl) or ("item" in stem and tt == "TbItemInfo") or (stem.endswith("item") and tt == "TbItemInfo")
            if name_hit:
                best.append((tt, cov, "name+value"))
            elif cov >= 0.999 and len(vals) >= 12 and len(ksx) < 20 * len(vals) and not (tt == t):
                best.append((tt, cov, "value-only"))
        nv = [b for b in best if b[2] == "name+value"]
        use = nv if nv else (best if len(best) <= 2 else [])
        for tt, cov, basis in use:
            link_rows.append((t, c, tt, keycols[tt], round(cov, 3), len(vals), basis))
cur.executemany("INSERT INTO links VALUES(?,?,?,?,?,?,?)", link_rows)
con.commit()
print(f"links: {len(link_rows)}")

# ------------------------------------------------------------------ item flow ledger
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ledger.py"), encoding="utf-8").read())
build_ledger(con, tables, keycols, item_en, zh2en)

# views on the ledger
cur.execute("""CREATE VIEW item_sources AS SELECT * FROM item_flows WHERE role IN ('reward','drop','shop_good')""")
cur.execute("""CREATE VIEW item_sinks AS SELECT * FROM item_flows WHERE role IN ('cost','shop_price')""")
con.commit()

# strategy tables (commissions, kingdom shops, player_state inputs): scripts\strategy_tables.py
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import strategy_tables; strategy_tables.build(con)

# every other export (decoded_* systems, level caps, gear, trade, hunt, regions): scripts\extra_tables.py (registry; notes\db_build.md)
import extra_tables; EXTRA_LOADED, EXTRA_WARN = extra_tables.build(con)

# purpose is filled by schema generation (notes/schema.md script); keep column
con.execute("VACUUM")
con.close()

import subprocess
subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "gen_schema.py")], check=True)
subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "ledger_report.py")], check=True, stdout=subprocess.DEVNULL)

# build report
c2 = sqlite3.connect(DB)
n = c2.execute("SELECT count(*) FROM _tables").fetchone()[0]
rows = c2.execute("SELECT sum(rows) FROM _tables").fetchone()[0]
fl = c2.execute("SELECT role,count(*) FROM item_flows GROUP BY role ORDER BY 2 DESC").fetchall()
print(f"BUILD REPORT: {n} tables, {rows} rows, {len(SKIPPED)} skipped: {', '.join(SKIPPED)}")
print("item_flows:", ", ".join(f"{r}={k}" for r, k in fl))
print(f"extra tables: {len(EXTRA_LOADED)} loaded, {len(EXTRA_WARN)} warnings" + ("".join("\n  WARN " + w for w in EXTRA_WARN)))
print(f"db {os.path.getsize(DB)/1e6:.1f} MB in {time.time()-t0:.1f}s -> {DB}")
