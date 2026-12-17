"""Query helper for data/sxs.db.  Short output by default.
  python scripts\\q.py sql "<query>" [--limit N] [--width W]
  python scripts\\q.py item <id|name> [--limit N]
  python scripts\\q.py find <text> [--limit N]
  python scripts\\q.py table <TbName> [--limit N]
  python scripts\\q.py tables [pattern]
"""
import argparse, os, sqlite3, sys

sys.stdout.reconfigure(encoding="utf-8")
DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "sxs.db")
SRC = ("reward", "drop", "shop_good")
SNK = ("cost", "shop_price")


def connect():
    if not os.path.exists(DB):
        sys.exit("sxs.db missing: run  python scripts\\build_db.py")
    return sqlite3.connect("file:" + os.path.abspath(DB).replace("\\", "/") + "?mode=ro", uri=True)


def clip(v, w):
    s = "" if v is None else str(v).replace("\n", " ")
    return s if len(s) <= w else s[: w - 1] + "…"


def show_rows(cols, rows, width):
    print(" | ".join(cols))
    for r in rows:
        print(" | ".join(clip(v, width) for v in r))


def cmd_sql(a, con):
    cur = con.execute(a.arg)
    cols = [d[0] for d in cur.description] if cur.description else []
    rows = cur.fetchmany(a.limit + 1)
    more = len(rows) > a.limit
    show_rows(cols, rows[: a.limit], a.width)
    if more:
        print(f"... more rows (raise --limit, now {a.limit})")


def resolve_item(con, s):
    if s.isdigit():
        r = con.execute("SELECT id,name,name_zh,type,quality FROM items WHERE id=?", (int(s),)).fetchall()
        return r
    r = con.execute("SELECT id,name,name_zh,type,quality FROM items WHERE lower(name)=lower(?) OR name_zh=?", (s, s)).fetchall()
    if not r:
        r = con.execute("SELECT id,name,name_zh,type,quality FROM items WHERE name LIKE ? OR name_zh LIKE ? ORDER BY id", (f"%{s}%", f"%{s}%")).fetchall()
    return sorted(r, key=lambda x: (x[3] == "RandomReward", x[0]))


def amt(lo, hi):
    if lo is None and hi is None: return ""
    f = lambda x: f"{x:g}"
    return f(lo) if lo == hi or hi is None else f"{f(lo)}-{f(hi)}"


def flows(con, iid, roles, limit):
    q = ",".join("?" * len(roles))
    groups = con.execute(
        f"SELECT source_table, role, count(*), min(amount_min), max(amount_max) FROM item_flows WHERE item_id=? AND role IN ({q}) "
        "GROUP BY 1,2 ORDER BY 3 DESC", (iid, *roles)).fetchall()
    for t, role, n, lo, hi in groups:
        ex = con.execute(
            "SELECT row_id, amount_min, amount_max, note FROM item_flows WHERE item_id=? AND source_table=? AND role=? LIMIT ?",
            (iid, t, role, limit)).fetchall()
        exs = ", ".join(f"{r}" + (f"x{amt(a, b)}" if amt(a, b) else "") for r, a, b, _ in ex)
        note = ex[0][3] if ex else ""
        print(f"  {t} [{role}] n={n} amt={amt(lo, hi) or '-'}  e.g. {clip(exs, 90)}  ({clip(note, 60)})")
    if not groups:
        print("  (none found)")


def cmd_item(a, con):
    rows = resolve_item(con, a.arg)
    if not rows:
        print("no item"); return
    if len(rows) > 1:
        print(f"{len(rows)} items match; details for the first only (use an id for others):")
        for r in rows[: a.limit * 2]:
            print(f"  {r[0]} {r[1]} / {r[2]} [{r[3]},{r[4]}]")
        if len(rows) > a.limit * 2: print("  ...")
    for iid, name, zh, ty, q in rows[:1]:
        print(f"{iid} {name} ({zh}) type={ty} quality={q}")
        print(" SOURCES:"); flows(con, iid, SRC, a.limit)
        print(" SINKS:"); flows(con, iid, SNK, a.limit)
        o = con.execute("SELECT source_table, count(*) FROM item_flows WHERE item_id=? AND role='other' GROUP BY 1 ORDER BY 2 DESC LIMIT 6", (iid,)).fetchall()
        if o:
            print(" OTHER refs: " + ", ".join(f"{t}({n})" for t, n in o))


def cmd_find(a, con):
    like = f"%{a.arg}%"
    print("ITEMS:")
    r = con.execute("SELECT id,name,name_zh,type FROM items WHERE name LIKE ? OR name_zh LIKE ? LIMIT ?", (like, like, a.limit)).fetchall()
    for x in r: print(f"  {x[0]} {x[1]} / {x[2]} [{x[3]}]")
    for v in ("skills", "tasks", "monsters", "shops"):
        try:
            r = con.execute(f"SELECT id,name FROM {v} WHERE name LIKE ? LIMIT ?", (like, a.limit)).fetchall()
        except sqlite3.Error:
            continue
        if r: print(f"{v.upper()}: " + "; ".join(f"{i} {clip(n, 40)}" for i, n in r))
    print("STRINGS:")
    for zh, en in con.execute("SELECT zh,en FROM strings WHERE en LIKE ? OR zh LIKE ? LIMIT ?", (like, like, a.limit)):
        print(f"  {clip(en, 70)} | {clip(zh, 40)}")
    t = con.execute("SELECT name FROM _tables WHERE name LIKE ? LIMIT ?", (like, a.limit)).fetchall()
    if t: print("TABLES: " + ", ".join(x[0] for x in t))


def cmd_table(a, con):
    name = a.arg
    r = con.execute("SELECT name,rows,key_col FROM _tables WHERE lower(name)=lower(?)", (name,)).fetchone()
    if not r:
        r = con.execute("SELECT name,rows,key_col FROM _tables WHERE name LIKE ? LIMIT 1", (f"%{name}%",)).fetchone()
        if not r: print("no such table"); return
    name = r[0]
    print(f"{name}: {r[1]} rows, key={r[2]}")
    cols = con.execute("SELECT col,type,has_en FROM _columns WHERE tbl=?", (name,)).fetchall()
    print("COLUMNS: " + ", ".join(f"{c}:{t}{'+en' if e else ''}" for c, t, e in cols[: max(a.limit * 8, 40)]) + (" ..." if len(cols) > max(a.limit * 8, 40) else ""))
    cur = con.execute(f'SELECT * FROM "{name}" LIMIT 3')
    names = [d[0] for d in cur.description]
    print("SAMPLE:")
    for row in cur.fetchall():
        print("  " + "; ".join(f"{n}={clip(v, 30)}" for n, v in zip(names, row) if v not in (None, "", "{}", "[]"))[:350])
    out = con.execute("SELECT from_col,to_table,to_col FROM links WHERE from_table=?", (name,)).fetchall()
    inn = con.execute("SELECT from_table,from_col FROM links WHERE to_table=? LIMIT ?", (name, a.limit * 2)).fetchall()
    if out: print("LINKS OUT: " + ", ".join(f"{c}->{t}.{k}" for c, t, k in out[:12]))
    if inn: print("LINKS IN: " + ", ".join(f"{t}.{c}" for t, c in inn))


def cmd_tables(a, con):
    q = f"%{a.arg}%" if a.arg else "%"
    for n, r, k in con.execute("SELECT name,rows,key_col FROM _tables WHERE name LIKE ? ORDER BY name LIMIT ?", (q, a.limit * 20)):
        print(f"{n} {r} key={k}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["sql", "item", "find", "table", "tables"])
    ap.add_argument("arg", nargs="?", default="")
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--width", type=int, default=60)
    a = ap.parse_args()
    if a.limit is None:
        a.limit = 20 if a.cmd == "sql" else 5
    con = connect()
    try:
        {"sql": cmd_sql, "item": cmd_item, "find": cmd_find, "table": cmd_table, "tables": cmd_tables}[a.cmd](a, con)
    except sqlite3.Error as e:
        sys.exit(f"SQL error: {e}")


if __name__ == "__main__":
    main()
