r"""One command for a game patch: pull from the phone, decrypt, decode, check, switch, rebuild the planner, test.

  python scripts\update_game.py              do everything; does nothing if the phone's data version is unchanged
  python scripts\update_game.py --force      run even if the version is unchanged
  python scripts\update_game.py --no-promote stop after decoding and checking (data\sxs.db is left alone)
  python scripts\update_game.py --offline DIR   use an earlier pull (DIR holds Config\ and HybridCLR\) instead of the phone

Read-only on the phone (adb pull). Each version is kept in data\update_pull\<version>\. Before switching, the
current data is backed up to data\backup\pre<version>; if any later step fails, the backup is restored.
Needs: adb, ilspycmd (dotnet tool), dotnet, cargo, npm, Python packages UnityPy and cryptography.
"""
import argparse, collections, datetime, glob, json, os, re, shutil, sqlite3, subprocess, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import yoo_manifest

PHONE = "/sdcard/Android/data/com.zjcs.android.us/files/yoo"
PULLS = os.path.join(ROOT, "data", "update_pull")
STATE = os.path.join(PULLS, "current_version.txt")
ENV = dict(os.environ, PYTHONUTF8="1", MSYS_NO_PATHCONV="1")
p = lambda *a: os.path.join(ROOT, *a)


def run(cmd, cwd=ROOT, check=True):
    print(">", " ".join(cmd), flush=True)
    exe = shutil.which(cmd[0]) or cmd[0]
    r = subprocess.run([exe] + cmd[1:], cwd=cwd, env=ENV, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if check and r.returncode:
        raise RuntimeError("failed: %s\n%s" % (" ".join(cmd), (r.stdout + r.stderr)[-3000:]))
    return r.stdout


def phone_version():
    return run(["adb", "shell", "cat", PHONE + "/Config/ManifestFiles/PackageManifest_Config.version"]).strip()


def extract(pkg_dir, package, out):
    """TextAssets of every bundle named by the package's current manifest (older cached bundles are ignored)."""
    import UnityPy
    mdir = os.path.join(pkg_dir, "ManifestFiles")
    ver = open(os.path.join(mdir, "PackageManifest_%s.version" % package)).read().strip()
    bundles = yoo_manifest.parse(os.path.join(mdir, "PackageManifest_%s_%s.v3.bytes" % (package, ver)))[1]
    os.makedirs(out, exist_ok=True)
    n = absent = 0
    for _, h in bundles:
        f = os.path.join(pkg_dir, "CacheFiles", h[:2], h, "__data")
        if not os.path.exists(f):
            absent += 1          # never downloaded: the copy inside the installed app (apk_pull) covers it
            continue
        for o in UnityPy.load(f).objects:
            if o.type.name == "TextAsset":
                d = o.read()
                name = d.m_Name if d.m_Name.endswith((".bytes", ".dll", ".mv")) else d.m_Name + ".bin"
                name = name[:-6] if name.endswith(".bytes") else name
                with open(os.path.join(out, name), "wb") as fh:
                    fh.write(d.m_Script.encode("utf-8", "surrogateescape"))
                n += 1
    print("%s: %d files from %d bundles (%d not downloaded)" % (package, n, len(bundles) - absent, absent))
    return n


def build_code(work):
    """Encrypted game DLLs -> decrypted -> decompiled table list -> a dumper built against this version."""
    enc, dec, src = (os.path.join(work, x) for x in ("dlls", "dlls_dec", "src"))
    if not extract(os.path.join(work, "HybridCLR"), "HybridCLR", enc):
        raise RuntimeError("no game DLLs in the HybridCLR package")
    run([sys.executable, p("apk_pull", "dumper_deps", "decrypt_dlls.py"), enc, dec])
    run(["ilspycmd", "-p", "-o", os.path.join(src, "Console"), os.path.join(dec, "Console.dll")])
    dump = os.path.join(work, "dumper_bin")
    run(["dotnet", "build", p("scripts", "dumper", "dumper.csproj"), "-c", "Release", "-o", dump, "-p:DllDir=" + dec])
    stub = os.path.join(work, "stub_bin")
    run(["dotnet", "build", p("scripts", "dumper", "stub_unity", "stub_unity.csproj"), "-c", "Release", "-o", stub])
    # dependencies: helper stubs first, then this version's DLLs, then the Unity stub
    for f in glob.glob(p("apk_pull", "dumper_deps", "*.dll")) + glob.glob(os.path.join(dec, "*.dll")):
        dst = os.path.join(dump, os.path.basename(f))
        if os.path.basename(f) != "dumper.dll" and (not os.path.exists(dst) or f.startswith(dec)):
            shutil.copy(f, dst)
    shutil.copy(os.path.join(stub, "UnityEngine.CoreModule.dll"), dump)
    tables = glob.glob(os.path.join(src, "Console", "**", "Tables.cs"), recursive=True)
    return os.path.join(dump, "dumper.dll"), tables[0]


def shapes(v, path, out):
    if isinstance(v, dict):
        for k, x in v.items():
            shapes(x, path + "." + ("*" if k.lstrip("-").isdigit() else k), out)
    elif isinstance(v, list):
        out[path].add("list")
        if v and all(x == {} for x in v):
            out[path].add("EMPTY")
        for x in v:
            shapes(x, path + "[]", out)
        return
    out[path].add(type(v).__name__)


def broken_tables(old_dir, new_dir):
    """Tables where a map turned into a list, or entries came out empty: a dumper that no longer fits the game."""
    bad = []
    for new in glob.glob(os.path.join(new_dir, "Tb*.json")):
        old = os.path.join(old_dir, os.path.basename(new))
        if not os.path.exists(old):
            continue
        a, b = collections.defaultdict(set), collections.defaultdict(set)
        shapes(json.load(open(old, encoding="utf-8")), "$", a)
        shapes(json.load(open(new, encoding="utf-8")), "$", b)
        for k, s in b.items():
            o = a.get(k, set())
            if ("EMPTY" in s and "EMPTY" not in o) or ("dict" in o and "dict" not in s and "list" in s):
                bad.append("%s %s" % (os.path.basename(new)[:-5], k))
    return bad


def decode(work, previous_bins):
    dumper, tables_cs = build_code(work)
    bins = os.path.join(work, "bins")
    shutil.rmtree(bins, ignore_errors=True)
    shutil.copytree(p("apk_pull", "tables_apk"), bins)               # tables shipped with the app
    for d in previous_bins:                                          # then earlier downloads
        shutil.copytree(d, bins, dirs_exist_ok=True)
    extract(os.path.join(work, "Config"), "Config", bins)            # then this version
    stage = os.path.join(work, "staging")
    shutil.rmtree(stage, ignore_errors=True)
    shutil.copytree(p("data", "json"), os.path.join(stage, "json"))  # unreadable tables keep their old rows
    for f in ("items.csv", "strings_en_zh.csv"):
        shutil.copy(p("data", f), stage)
    fresh = os.path.join(work, "json_fresh")
    shutil.rmtree(fresh, ignore_errors=True)
    out = run(["dotnet", dumper, bins, tables_cs, fresh])
    print(out.strip()[-1500:])
    m = re.search(r"ok=(\d+) fail=(\d+) missing=(\d+)", out)
    ok, fail = int(m[1]), int(m[2])
    had = len(glob.glob(p("data", "json", "Tb*.json")))
    if ok < 0.95 * had or fail > 10:
        raise RuntimeError("decode looks wrong: %d read, %d failed, %d tables before" % (ok, fail, had))
    shutil.copytree(fresh, os.path.join(stage, "json"), dirs_exist_ok=True)
    bad = broken_tables(p("data", "json"), os.path.join(stage, "json"))
    if bad:
        raise RuntimeError("tables decoded with a broken shape (fix scripts\\dumper\\Program.cs):\n  " + "\n  ".join(bad[:20]))
    run([sys.executable, p("scripts", "build_db.py"), stage])
    return stage


def table_names(db):
    con = sqlite3.connect(db)
    names = {r[0] for r in con.execute("select name from sqlite_master where type in ('table','view')")}
    con.close()
    return names


def rebuild():
    """Database, planner data, native and WASM planner, tests."""
    py = sys.executable
    run([py, p("scripts", "build_db.py")])
    run([py, p("scripts", "game_names.py")])
    run([py, p("scripts", "export_planner_tables.py")])
    run([py, p("scripts", "export_equip_suits_json.py")])
    # planner_model.json comes from the Rust builder. Python still writes the parity reference, and its region cache
    run([py, p("scripts", "export_planner_model.py"), "--ref-only"])
    builder = p("sim_port", "builder")
    run(["cargo", "build", "--release", "--offline"], cwd=builder)
    run([os.path.join(builder, "target", "release", "sxs-builder.exe"), "build", ROOT,
         p("sim_port", "data", "planner_model.json")])
    rust = p("sim_port", "rust")
    run(["cargo", "build", "--release", "--offline"], cwd=rust)
    out = run(["cargo", "run", "--release", "--offline", "--bin", "planner_parity"], cwd=rust)
    m = re.search(r"planner parity: (\d+)/(\d+)", out)
    if not m or m[1] != m[2]:
        raise RuntimeError("planner parity failed:\n" + out[-2000:])
    print(m[0])
    run([py, p("scripts", "public_build.py")])          # site WASM and wiki from the RELEASED data only
    run(["npm", "run", "typecheck"], cwd=p("site"))
    run(["npm", "test"], cwd=p("site"))


BACKUP = ["data/sxs.db", "data/items.csv", "data/strings_en_zh.csv", "data/game_names.csv",
          "sim_port/data/planner_model.json", "sim_port/data/planner_ref.json", "sim_port/data/planner_tables.json",
          "sim_port/data/equip_suits.json", "site/public/wasm/sxs_sim.wasm"]


def promote(stage, version):
    back = p("data", "backup", "pre%s_%s" % (version, datetime.datetime.now().strftime("%Y-%m-%d_%H%M")))
    os.makedirs(back)
    for f in BACKUP:
        if os.path.exists(p(f)):
            os.makedirs(os.path.join(back, os.path.dirname(f)), exist_ok=True)
            shutil.copy(p(f), os.path.join(back, f))
    shutil.copytree(p("data", "json"), os.path.join(back, "json"))
    print("backup:", back)
    old = table_names(p("data", "sxs.db"))
    run([sys.executable, p("scripts", "diff_db.py"), p("data", "sxs.db"), os.path.join(stage, "sxs.db"),
         p("notes", "patch_%s.md" % version)])
    try:
        shutil.copytree(os.path.join(stage, "json"), p("data", "json"), dirs_exist_ok=True)
        rebuild()
        lost = sorted(old - table_names(p("data", "sxs.db")))
        if lost:
            raise RuntimeError("tables disappeared from data\\sxs.db: %s" % lost)
    except BaseException:
        print("FAILED - restoring", back)
        for f in BACKUP:
            if os.path.exists(os.path.join(back, f)):
                shutil.copy(os.path.join(back, f), p(f))
        shutil.rmtree(p("data", "json"))
        shutil.copytree(os.path.join(back, "json"), p("data", "json"))
        raise


def monsters(work):
    """Every monster's skills and passives for the fight engine, from this version's files. A failure here is
    reported and leaves the earlier data in place; it does not undo the table update."""
    py = sys.executable
    tmp = os.path.join(work, "entities")
    os.makedirs(tmp, exist_ok=True)
    try:
        cur = os.path.join(work, "fight_config")          # this version's own files; older pulls only fill gaps
        shutil.rmtree(cur, ignore_errors=True)
        extract(os.path.join(work, "Config"), "Config", cur)
        run([py, p("scripts", "entity_fight.py"), cur, tmp, os.path.join(work, "bins")])
        new, old = os.path.join(tmp, "fight_entities.jsonl"), p("data", "entities", "fight_entities_current.jsonl")
        if os.path.exists(old) and os.path.getsize(new) < 0.95 * os.path.getsize(old):
            raise RuntimeError("the new entity file is much smaller than the old one: kept the old one")
        shutil.copy(new, old)
        print(run([py, p("sim_port", "export_royale_pve.py")]).strip()[-300:])
        print(run([py, p("sim_port", "monster_stats.py")]).strip()[-500:])
        run([py, p("sim_port", "export_stage.py"), "--rules"])
        run([py, p("scripts", "wave_positions.py"), os.path.join(work, "Config")])
    except Exception as e:
        print("\nMONSTER DATA NOT UPDATED: %s" % e)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--no-promote", action="store_true")
    ap.add_argument("--offline", metavar="DIR")
    a = ap.parse_args()
    if a.offline:
        src = os.path.abspath(a.offline)
        version = open(os.path.join(src, "Config", "ManifestFiles", "PackageManifest_Config.version")).read().strip()
    else:
        version = phone_version()
    have = open(STATE).read().strip() if os.path.exists(STATE) else ""
    if version == have and not a.force:
        print("already on", version)
        return
    work = os.path.join(PULLS, version)
    os.makedirs(work, exist_ok=True)
    for pkg in ("Config", "HybridCLR"):
        dst = os.path.join(work, pkg)
        if a.offline:
            shutil.copytree(os.path.join(src, pkg), dst, dirs_exist_ok=True)
        else:
            shutil.rmtree(dst, ignore_errors=True)
            run(["adb", "pull", PHONE + "/" + pkg, dst])
    if not a.offline:          # monster level curves; without it the copy inside the installed app is used
        run(["adb", "pull", PHONE + "/ConfigRawFile", os.path.join(work, "ConfigRawFile")], check=False)
    earlier = sorted(d for d in glob.glob(os.path.join(PULLS, "*", "bins*")) + glob.glob(os.path.join(PULLS, "bins_*"))
                     if os.path.isdir(d) and os.path.dirname(d) != work)
    stage = decode(work, earlier)
    if a.no_promote:
        print("decoded and checked; not switched:", stage)
        return
    promote(stage, version)
    monsters(work)
    with open(STATE, "w") as f:
        f.write(version)
    print("\nDone: now on %s. Report: notes\\patch_%s.md" % (version, version))
    print("Not automatic yet: English text for NEW strings and items (data\\items.csv, data\\strings_en_zh.csv are carried over).")


if __name__ == "__main__":
    main()
