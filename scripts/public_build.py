"""Build everything public from the released game data only. notes\\release_gate.md

  python scripts\\public_build.py                 data\\sxs_public.db, site planner WASM, wiki public, paid shop
  python scripts\\public_build.py --site          also the relic page data (site_data.py; others: --run "relic_values.py build")
  python scripts\\public_build.py --no-wasm       skip the Rust build
  python scripts\\public_build.py --release 173_157356     MANUAL decision: release the current data, then build

How: the tree is copied to data\\public_root\\ with the CURRENT code and the RELEASED data (data\\releases\\<version>\\),
the ordinary exporters run there, the leak check runs, and only then are the results copied back. A data file the
released snapshot lacks is simply missing there, so new content cannot slip in.
"""
import argparse, glob, json, os, shutil, subprocess, sys

import release_gate as gate

ROOT = gate.ROOT
MIRROR = os.path.join(ROOT, "data", "public_root")
CODE = ["scripts", "engine", "web", "sim_port/builder", "sim_port/rust", "sim_port/web"]
SKIP = shutil.ignore_patterns("target", "node_modules", "__pycache__", "data", "out", "out_canvas", "test")
# game-derived inputs frozen at each release (relative globs); everything else in the data folders is not copied
DATA = ["data/json/*.json", "data/*.csv", "data/*.json", "data/text/resolved_keys.json", "data/shop_wiki.db", "data/entities/*.csv",
        "data/entities/*.json", "sim_port/data/*.json", "engine/data/*.json", "notes/pet_app.html", "notes/*.csv"]
NOT_DATA = {"data/release.json", "data/public_stamp.json", "data/wiki_visibility.csv",
            "sim_port/data/planner_model.json", "sim_port/data/planner_ref.json"}       # outputs, or not game data


def p(*parts):
    return os.path.join(*parts)


def run(args, cwd=MIRROR):
    print(">", " ".join(args))
    env = dict(os.environ, PYTHONUTF8="1")
    if subprocess.run(args, cwd=cwd, env=env).returncode:
        sys.exit("public build failed at: " + " ".join(args))


def copy(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(src, dst)


def snapshot(version, overrides=()):
    """Freeze the current inputs as data\\releases\\<version>. overrides: folders whose files win (older copies)."""
    dest = p(ROOT, "data", "releases", version)
    if os.path.exists(dest):
        sys.exit("%s exists already; remove it first if it is wrong" % dest)
    for base in [ROOT, *overrides]:
        for pat in DATA:
            for src in glob.glob(p(base, pat)):
                rel = os.path.relpath(src, base).replace("\\", "/")
                if rel not in NOT_DATA:
                    copy(src, p(dest, rel))
    return dest


def mirror(rel):
    version = rel["released"]
    snap = p(ROOT, "data", "releases", version)
    if not os.path.exists(p(snap, "data", "json")):
        sys.exit("released snapshot missing: " + snap)
    keep = p(MIRROR, "target")                              # Rust build cache
    for name in os.listdir(MIRROR) if os.path.exists(MIRROR) else []:
        path = p(MIRROR, name)
        if path != keep:
            shutil.rmtree(path) if os.path.isdir(path) else os.remove(path)
    for code in CODE:
        if os.path.exists(p(ROOT, code)):
            shutil.copytree(p(ROOT, code), p(MIRROR, code), ignore=SKIP, dirs_exist_ok=True)
    shutil.copytree(snap, MIRROR, dirs_exist_ok=True)
    copy(p(ROOT, "data", "wiki_visibility.csv"), p(MIRROR, "data", "wiki_visibility.csv"))
    shutil.copytree(p(ROOT, "site", "public", "data"), p(MIRROR, "site", "public", "data"),
                    ignore=shutil.ignore_patterns("icons"))
    os.makedirs(p(MIRROR, "notes"), exist_ok=True)
    os.makedirs(p(MIRROR, "data", "update_pull"), exist_ok=True)
    with open(p(MIRROR, "data", "update_pull", "current_version.txt"), "w", encoding="utf-8") as f:
        f.write(version)
    open(p(MIRROR, gate.MARKER), "w").close()


def released_icons():
    """data\\icons as hard links, without pictures named after a held id (no copying, no extra space)."""
    ids = gate.held()[0]
    src = p(ROOT, "data", "icons")
    for folder, _, files in os.walk(src):
        by_id = os.path.basename(folder) in ("items", "relics", "monsters", "equipment", "companions")
        dst = p(MIRROR, "data", "icons", os.path.relpath(folder, src))
        os.makedirs(dst, exist_ok=True)
        for f in files:
            stem = os.path.splitext(f)[0]
            if not (by_id and stem.isdigit() and int(stem) in ids):
                os.link(p(folder, f), p(dst, f))


def planner_model():
    """The planner's data file, from the mirror's released data only (sim_port\\builder, not export_planner_model.py)."""
    run(["cargo", "build", "--release", "--offline", "--target-dir", p(MIRROR, "target")], cwd=p(MIRROR, "sim_port", "builder"))
    run([p(MIRROR, "target", "release", "sxs-builder.exe"), "build", MIRROR, p(MIRROR, "sim_port", "data", "planner_model.json")])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--release", metavar="VERSION", help="release the current data as this game version")
    ap.add_argument("--site", action="store_true")
    ap.add_argument("--no-wasm", action="store_true")
    ap.add_argument("--run", action="append", default=[], metavar="SCRIPT", help="another site exporter, e.g. relic_values.py")
    a = ap.parse_args()
    if a.site:
        a.run.insert(0, "site_data.py")
    if a.run and a.no_wasm:
        sys.exit("site data carries the fight engine: leave out --no-wasm")
    rel = gate.release()
    if a.release:
        with open(p(ROOT, "data", "update_pull", "current_version.txt"), encoding="utf-8") as f:
            current = f.read().strip()
        if a.release != current:
            sys.exit("can only release the version data\\ holds now (%s)" % current)
        snapshot(a.release)
        rel.setdefault("history", []).append(rel["released"])
        rel["released"] = a.release
        with open(gate.RELEASE, "w", encoding="utf-8") as f:
            json.dump(rel, f, indent=2, ensure_ascii=False)
            f.write("\n")

    py = sys.executable
    mirror(rel)
    run([py, "scripts/build_db.py"])
    shutil.copy2(p(MIRROR, "data", "sxs.db"), gate.PUBLIC_DB)
    released_icons()
    out = []                                                # relative paths to copy back
    run([py, "scripts/export_paid_shop.py"])
    out.append("site/public/data/paid_shop.json")
    run([py, "scripts/wiki_export.py"])
    with open(p(MIRROR, "data", "wiki", "public", gate.NOTES), "w", encoding="utf-8", newline="\n") as f:
        json.dump(gate.public_notes(), f, ensure_ascii=False, indent=1)
    wiki = ["data/wiki/public/" + f for f in os.listdir(p(MIRROR, "data", "wiki", "public"))]
    out += wiki
    if not a.no_wasm:
        run([py, "scripts/export_planner_tables.py"])
        run([py, "scripts/export_equip_suits_json.py"])
        planner_model()
        run(["cargo", "build", "--release", "--offline", "--lib", "--target", "wasm32-unknown-unknown",
             "--target-dir", p(MIRROR, "target")], cwd=p(MIRROR, "sim_port", "rust"))
        copy(p(MIRROR, "target", "wasm32-unknown-unknown", "release", "sxs_sim.wasm"), p(MIRROR, gate.WASM))
        out.append(gate.WASM)
    if a.run:
        copy(p(MIRROR, gate.WASM), p(MIRROR, "sim_port", "web", "sxs_sim.wasm"))    # never the full-data one
    manifest = p(MIRROR, "site", "public", "data", "manifest.json")
    before = json.load(open(manifest, encoding="utf-8")) if a.run else {}
    for script in a.run:
        name, *rest = script.split()
        run([py, "scripts/" + name, *rest])
    if a.run:                                               # site_data.py drops keys other builds wrote
        made = json.load(open(manifest, encoding="utf-8"))
        if not any("site_profile_data" in s for s in a.run):
            made.pop("profile", None)                       # it picks the first old file, not the current one
        with open(manifest, "w", encoding="utf-8") as f:
            json.dump({**before, **made}, f)

    bad = gate.check(root=MIRROR, public_db=gate.PUBLIC_DB, stamp=False)
    if bad:
        for path, found in sorted(bad.items()):
            print("LEAK %s: %d, e.g. %s" % (path, len(found), "; ".join(found[:5])))
        sys.exit("public build held back: nothing was copied")

    for f in out:
        copy(p(MIRROR, f), p(ROOT, f))
        if f in wiki:
            copy(p(MIRROR, f), p(ROOT, "data", "wiki", "versions", rel["released"], "public", os.path.basename(f)))
    if a.run:                                               # site data has hashed names: make the folder match
        src, dst = p(MIRROR, "site", "public", "data"), p(ROOT, "site", "public", "data")
        made = {f for f in os.listdir(src) if os.path.isfile(p(src, f))}
        for f in os.listdir(dst):
            if os.path.isfile(p(dst, f)) and f not in made:
                os.remove(p(dst, f))
        for f in made:
            copy(p(src, f), p(dst, f))
    stamp = json.load(open(gate.STAMP, encoding="utf-8")) if os.path.exists(gate.STAMP) else {}
    if gate.WASM in out:
        stamp[gate.WASM] = gate.sha(p(ROOT, gate.WASM))
    with open(gate.STAMP, "w", encoding="utf-8") as f:
        json.dump(stamp, f, indent=2)
    print("public build done: released version", rel["released"])
    bad = gate.check()
    for path, found in sorted(bad.items()):
        print("STILL IN THE TREE %s: %d, e.g. %s" % (path, len(found), "; ".join(found[:5])))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
