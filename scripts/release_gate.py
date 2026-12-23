"""Release gate: content newer than the released game version stays out of everything public. notes\\release_gate.md

  python scripts\\release_gate.py            leak check of the public outputs (exit 1 on a leak)
  python scripts\\release_gate.py --git      also report held content in git-tracked files (report only)

Exporters that write public files call require_public_tree(): they only run inside the copy public_build.py makes,
which holds released data and nothing else.
"""
import argparse, glob, hashlib, json, os, re, sqlite3, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RELEASE = os.path.join(ROOT, "data", "release.json")
FULL_DB = os.path.join(ROOT, "data", "sxs.db")
PUBLIC_DB = os.path.join(ROOT, "data", "sxs_public.db")
STAMP = os.path.join(ROOT, "data", "public_stamp.json")
MARKER = ".public_root"                                   # present only in the public build's copy of the tree
PUBLIC_DIRS = ["site/public", "site/dist", "data/wiki/public", "data/wiki/versions/*/public"]
WASM = "site/public/wasm/sxs_sim.wasm"
TEXT = (".json", ".js", ".mjs", ".ts", ".html", ".css", ".csv", ".md", ".txt", ".svg", ".wasm")
# tables whose new keys are content ids worth searching for (small ids collide with ordinary numbers)
ID_TABLES = ["TbItemInfo", "TbSkillInfo", "TbMonsterInfo", "TbNpcInfo", "TbStageInfo", "TbEquipInfo"]
ID_MIN = 10000
ID_KEYS = {"id", "sid", "cid", "iid", "item", "skill", "boss", "mid", "ClassId"}
ID_DICTS = {"items", "stages", "skills", "monsters", "relics", "treasures", "loot", "names", "npcs"}          # not "entities": those are engine entity ids
MAP_KEYS = {"map", "m", "mc", "island", "MapClassId"}


NOTES = "patch_notes.json"                                # the one public file that may name held content


def public_notes():
    """Patch-note items the user has marked public: the note's own words and nothing from the tables."""
    return [{k: n[k] for k in ("id", "date", "source", "text") if k in n}
            for n in release().get("patch_notes", []) if n.get("public") is True]


def note_terms():
    return {t for n in release().get("patch_notes", []) if n.get("public") is True for t in n.get("names", [])}


def is_public_tree():
    return os.path.exists(os.path.join(ROOT, MARKER))


def require_public_tree():
    if not is_public_tree():
        sys.exit("Release gate: this script writes public files, and here it would read unreleased data.\n"
                 "Run  python scripts\\public_build.py  instead (--site rebuilds the site data). notes\\release_gate.md")


def release():
    with open(RELEASE, encoding="utf-8") as f:
        return json.load(f)


def current_version():
    with open(os.path.join(ROOT, "data", "update_pull", "current_version.txt"), encoding="utf-8") as f:
        return f.read().strip()


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def ro(path):
    return sqlite3.connect("file:%s?mode=ro" % os.path.abspath(path).replace("\\", "/"), uri=True)


def tables(con):
    return {r[0] for r in con.execute("select name from sqlite_master where type='table' and name like 'Tb%'")}


def keys(con, table):
    cols = [r[1] for r in con.execute('pragma table_info("%s")' % table)]
    col = next((c for c in ("ClassId", "Id") if c in cols), None)
    return {r[0] for r in con.execute('select "%s" from "%s"' % (col, table))} if col else set()


def names(con):
    out = set()
    for t in tables(con):
        cols = [r[1] for r in con.execute('pragma table_info("%s")' % t)]
        for c in cols:
            if re.fullmatch(r"(Name|Title|RegionName)(_en)?", c):
                out |= {r[0].strip() for r in con.execute('select "%s" from "%s"' % (c, t)) if isinstance(r[0], str)}
    return out


def held(full_db=FULL_DB, public_db=PUBLIC_DB):
    """-> (ids, maps, names) present in the full data and in no released row."""
    full, pub = ro(full_db), ro(public_db)
    ids, old_ids = set(), set()
    for t in ID_TABLES:
        if t in tables(full):
            new = keys(full, t)
            old = keys(pub, t) if t in tables(pub) else set()
            ids |= new - old
            old_ids |= old
    ids = {i for i in ids - old_ids if isinstance(i, int) and i >= ID_MIN}
    maps = keys(full, "TbMapInfo") - keys(pub, "TbMapInfo")
    allow = set(release().get("allow_terms", []))
    old_names = names(pub)
    found = set()
    for n in names(full) - old_names - allow:
        cjk = bool(re.search(r"[㐀-鿿]", n))
        if re.search(r"DNT|测试|废弃", n) or len(n) < (3 if cjk else 6) or not (cjk or re.search(r"[A-Za-z]{3}", n)):
            continue
        found.add(n)
    blob = "\n".join(old_names)
    found = {n for n in found if n not in blob}                 # part of a released name: cannot tell them apart
    return ids, maps, found | set(release().get("hold_terms", []))


def pattern(terms):
    """One regex for many terms (a trie, so thousands stay fast), whole words for latin text."""
    trie = {}
    for term in terms:
        node = trie
        for ch in term:
            node = node.setdefault(ch, {})
        node[""] = {}

    def build(node):
        alts = [re.escape(ch) + build(child) for ch, child in sorted(node.items()) if ch]
        if not alts:
            return ""
        body = alts[0] if len(alts) == 1 else "(?:%s)" % "|".join(alts)
        return "(?:%s)?" % body if "" in node else body
    return re.compile(r"(?<![A-Za-z])%s(?![A-Za-z])" % build(trie)) if terms else None


def walk_ids(x, ids, maps, out, key=None):
    if isinstance(x, dict):
        for k, v in x.items():
            if k.isdigit() and key in ID_DICTS and int(k) in ids:
                out.add("id %s under %s" % (k, key))
            walk_ids(v, ids, maps, out, k)
    elif isinstance(x, list):
        for v in x:
            if key == "loot" and isinstance(v, list) and v and v[0] in ids:
                out.add("id %s in loot" % v[0])
            walk_ids(v, ids, maps, out, key)
    elif isinstance(x, int) and not isinstance(x, bool):
        if key in ID_KEYS and x in ids:
            out.add("%s %d" % (key, x))
        if key in MAP_KEYS and x in maps:
            out.add("map %d" % x)
    elif isinstance(x, str):
        m = re.fullmatch(r"(item|map|region):(\d+)(/\d+)?", x)
        if m and int(m[2]) in (maps if m[1] != "item" else ids):
            out.add(x)


def scan(path, rx, ids, maps):
    """-> what held content the file shows."""
    out = set()
    stem = os.path.splitext(os.path.basename(path))[0]
    folder = os.path.basename(os.path.dirname(path))
    if folder in ("items", "relics", "monsters", "equipment", "companions") and stem.isdigit() and int(stem) in ids:
        out.add("picture of id " + stem)
    if not path.lower().endswith(TEXT):
        return out
    with open(path, "rb") as f:
        text = f.read().decode("utf-8", "ignore")
    if path.lower().endswith(".json"):
        try:
            data = json.loads(text.lstrip("﻿"))
            walk_ids(data, ids, maps, out)
            text = json.dumps(data, ensure_ascii=False)         # undo \uXXXX escapes
        except ValueError:
            pass
    if rx:
        out |= {"name " + m for m in rx.findall(text)}
    return out


def public_files(root=ROOT):
    for pat in PUBLIC_DIRS:
        for d in glob.glob(os.path.join(root, pat)):
            for folder, _, files in os.walk(d):
                yield from (os.path.join(folder, f) for f in files)


def check(root=ROOT, public_db=PUBLIC_DB, stamp=True, files=None):
    """-> {relative path: [what]}"""
    ids, maps, terms = held(public_db=public_db)
    if not ids and release()["released"] != current_version():     # fail closed: nothing to compare with is not clean
        sys.exit("Release gate: nothing is held although data\\ is newer than the released version. "
                 "The released snapshot or data\\sxs_public.db is wrong.")
    rx = pattern(terms)
    bad = {}
    for path in files if files is not None else public_files(root):
        found = scan(path, rx, ids, maps)
        if os.path.basename(path) == NOTES:                     # allowed names, only if the file is exactly the marked notes
            with open(path, encoding="utf-8") as f:
                if json.load(f) == public_notes():
                    found -= {"name " + t for t in note_terms()}
                else:
                    found.add("does not match the public items in data/release.json")
        if found:
            bad[os.path.relpath(path, root).replace("\\", "/")] = sorted(found)
    wasm = os.path.join(root, WASM)
    if stamp and os.path.exists(wasm):                          # data is compiled into it: only the public build's copy passes
        made = json.load(open(STAMP, encoding="utf-8")) if os.path.exists(STAMP) else {}
        if sha(wasm) != made.get(WASM):
            bad.setdefault(WASM, []).append("not the file public_build.py made")
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--git", action="store_true")
    ap.add_argument("--db", default=PUBLIC_DB, help="the released database to compare with")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    if not os.path.exists(a.db):
        sys.exit("no %s: run python scripts\\public_build.py" % a.db)
    bad = check(public_db=a.db)
    ids, maps, terms = held(public_db=a.db)
    print("held: %d ids, maps %s, %d names" % (len(ids), sorted(maps), len(terms)))
    for path, found in sorted(bad.items()):
        print("LEAK %s: %d, e.g. %s" % (path, len(found), "; ".join(found[:5])))
    print("public outputs: %s" % ("%d files with held content" % len(bad) if bad else "clean"))
    if a.git:
        tracked = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8").stdout
        paths = [os.path.join(ROOT, p) for p in tracked.splitlines()]
        hits = check(public_db=a.db, stamp=False, files=[p for p in paths if os.path.exists(p)])
        for path, found in sorted(hits.items()):
            print("git-tracked %s: %d, e.g. %s" % (path, len(found), "; ".join(found[:5])))
        print("git-tracked files with held content (working copy): %d" % len(hits))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
