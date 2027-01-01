r"""One command that brings the website up to date.

  python scripts\update_hub.py                     phone (if connected), data, pictures, every page, checks, report
  python scripts\update_hub.py --release VERSION   release that version first (your decision), then the same
  python scripts\update_hub.py --try               the newest data, released or not, in a private copy; nothing public is touched
  python scripts\update_hub.py --dry               do it all and check it, but leave the results in the private copy
  python scripts\update_hub.py --no-phone          leave the phone alone
  python scripts\update_hub.py --all               make everything again, also when the game version is the same

The last step builds what the server will hold (work\server_bundle): wiki pages without the tables, and their answers.
Everything is made in a private copy of the workspace (hub_try.py). Only when every check passes do the results come back,
and the site that was there is kept in out_site_before. Nothing is sent to the game: files are only read from the phone.
By hand, on purpose: releasing, a page for a new kind of event, and the numbers that come from fights."""
import argparse, concurrent.futures as cf, glob, json, os, re, shutil, sqlite3, subprocess, sys, time
import hub_try
from hub_try import ROOT, TRY, sync
APP = 'com.zjcs.android.us'; YOO = f'/sdcard/Android/data/{APP}/files/yoo'; KNOWN = os.path.join(ROOT, 'scripts', 'hub_design', 'hub_known.json'); REL = os.path.join(ROOT, 'data', 'release.json')
HUB = os.path.join('scripts', 'hub_design'); ENV = dict(os.environ, PYTHONUTF8='1', MSYS_NO_PATHCONV='1', PYTHONDONTWRITEBYTECODE='1')
# what fills the pages from the tables; each row runs side by side with the others, in its own order
MAKERS = [['map_data', 'map_hunt', 'map_ore', 'map_relics'], ['pets_stats', 'setup_details', 'growth', 'growth_all', 'gear_spares', 'gear_bags'], ['pets_data', 'people_data', 'pet_export', 'plan_days']]
WARDROBE = ['cosmetics', 'wardrobe_data', 'wings', 'live_export']          # minutes, and only the game version changes it
PICTURES = ['extract_item_icons', 'extract_icons', 'extract_monster_icons', 'extract_class_icons', 'extract_minimap_icons']
FIGHTS = 'relic, Fantomon and gear ratings, tier list and best sets'
read = lambda f: open(f, encoding='utf-8').read().strip()
note, wrong = [], []


def go(args, cwd, limit=1800, log=None):
    t = time.time(); r = subprocess.run(args, cwd=cwd, env=ENV, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=limit)
    name = os.path.basename(args[-1] if args[-1].endswith('.py') else args[min(1, len(args) - 1)]); print(f'  {name}: {time.time() - t:.0f} s' + (' FAILED' if r.returncode else ''), flush=True)
    if r.returncode: raise RuntimeError(f'{name}: ' + (r.stderr or r.stdout).strip()[-700:])
    return r.stdout


def busy():
    """a planner run or an engine build: the shared data must not change under it"""
    o = subprocess.run(['powershell', '-NoProfile', '-Command', "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'year\\.py|cargo(\\.exe)? |rustc|sxs-builder|planner_parity' -and $_.Name -notmatch 'powershell|bash|cmd' } | ForEach-Object { $_.Name }"], capture_output=True, text=True).stdout.split()
    return sorted(set(o))


def adb(*a, text=True): return subprocess.run(['adb', *a], capture_output=True, text=text, env=ENV, **(dict(encoding='utf-8', errors='replace') if text else {}))


def phone():
    """New data and new pictures from the phone. Each game version is kept for good."""
    if not shutil.which('adb') or not re.search(r'\tdevice\b', adb('devices').stdout): return note.append('No phone connected: used what is on this computer.')
    at = [l.split(':', 1)[1].strip() for l in adb('shell', 'pm', 'path', APP).stdout.splitlines() if l.startswith('package:')]
    big = next((a for a in at if 'UnityDataAssetPack' in a), None)
    if big:
        v = adb('exec-out', 'unzip', '-p', big, 'assets/yoo/DefaultPackage/PackageManifest_DefaultPackage.version').stdout.strip()
        if not re.fullmatch(r'\d+_\d+', v): wrong.append('Could not read which game version is installed on the phone; its pictures were not copied.')
        else:
            sys.path.insert(0, os.path.join(ROOT, 'scripts')); import game_files, zipfile
            have = set()
            for p in game_files.packages():
                with zipfile.ZipFile(p) as z:
                    n = game_files.PRE + 'PackageManifest_DefaultPackage.version'
                    if n in z.NameToInfo: have.add(z.read(n).decode().strip())
            if v not in have:
                size = int(adb('shell', 'stat', '-c', '%s', big).stdout.strip() or 0); to = os.path.join(ROOT, 'apk_pull', v.split('_')[-1])
                if shutil.disk_usage(ROOT).free < size * 2 + 2e10: wrong.append(f'Not enough disk space for the new game package ({size / 1e9:.1f} GB).')
                else:
                    os.makedirs(to, exist_ok=True); print('copying the new game package', v, f'{size / 1e9:.1f} GB', flush=True)
                    for a in at:
                        f = os.path.join(to, os.path.basename(a))
                        if adb('pull', a, f + '.part').returncode: raise RuntimeError('copying the game package from the phone failed')
                        os.replace(f + '.part', f)
                    note.append(f'Copied the new game package ({v}).')
    v = adb('shell', 'cat', YOO + '/DefaultPackage/ManifestFiles/PackageManifest_DefaultPackage.version').stdout.strip()
    if re.fullmatch(r'\d+_\d+', v) and not os.path.isdir(os.path.join(ROOT, 'data', 'update_pull', v, 'DefaultPackage')):
        to = os.path.join(ROOT, 'data', 'update_pull', v); os.makedirs(to, exist_ok=True); part = os.path.join(to, 'DefaultPackage.part'); shutil.rmtree(part, ignore_errors=True)
        if adb('pull', YOO + '/DefaultPackage', part).returncode: wrong.append('Copying the pictures the game downloaded later failed.')
        else: os.replace(part, os.path.join(to, 'DefaultPackage')); note.append(f'Copied the downloaded pictures ({v}).')
    new = adb('shell', 'cat', YOO + '/Config/ManifestFiles/PackageManifest_Config.version').stdout.strip(); state = os.path.join(ROOT, 'data', 'update_pull', 'current_version.txt')
    if new and new != read(state):
        b = busy()
        if b: wrong.append(f'New game data {new} is waiting, but a planner run or engine build is going ({", ".join(b)}). Run this again when it is done.')
        else: print(go([sys.executable, 'scripts/update_game.py'], ROOT, 7200)[-400:]); note.append(f'New game data {new} is in.')


def release(v):
    b = busy()
    if b: raise SystemExit(f'Not released: a planner run or engine build is going ({", ".join(b)}).')
    go([sys.executable, 'scripts/public_build.py', '--site', '--release', v], ROOT, 7200); note.append(f'Released {v}.')


def pretend(v):
    """in the copy only: the newest data as if it were released"""
    import public_build
    d = os.path.join(TRY, 'data', 'releases'); os.rmdir(d) if os.path.isjunction(d) else shutil.rmtree(d, ignore_errors=True)
    for pat in public_build.DATA:
        for src in glob.glob(os.path.join(ROOT, pat)) if 'data/json/' not in pat else ():
            rel = os.path.relpath(src, ROOT).replace('\\', '/')
            if rel not in public_build.NOT_DATA: public_build.copy(src, os.path.join(d, v, rel))
    shutil.copy2(os.path.join(ROOT, 'data', 'sxs.db'), os.path.join(TRY, 'data', 'sxs_public.db'))
    # the wiki's own list of things, written as at a release; the folder is a link to the real one, so it is replaced first
    import release_gate
    w = os.path.join(TRY, 'data', 'wiki'); os.rmdir(w) if os.path.isjunction(w) else shutil.rmtree(w, ignore_errors=True); mark = os.path.join(TRY, release_gate.MARKER)
    for src in glob.glob(os.path.join(ROOT, 'data', 'wiki', 'versions', '*', 'cards.json')): public_build.copy(src, os.path.join(w, os.path.relpath(src, os.path.join(ROOT, 'data', 'wiki'))))
    open(mark, 'w').close()
    try: go([sys.executable, '-X', 'utf8', 'scripts/wiki_export.py'], TRY)
    finally: os.remove(mark)
    with open(os.path.join(TRY, 'data', 'release.json'), 'w', encoding='utf-8') as f: was = json.loads(read(REL)); json.dump({**was, 'released': v, 'history': [*was.get('history', []), was['released']]}, f)


def listing(top):
    """what the makers may write: data files and pictures, not programs"""
    out = {}
    for base in (os.path.join(HUB), os.path.join('data', 'icons')):
        for d, ds, fs in os.walk(os.path.join(top, base)):
            ds[:] = [x for x in ds if x not in ('__pycache__', 'out', 'out_canvas', 'ref') and not x.startswith('out_site')]
            for f in fs:
                if not f.endswith(('.py', '.css', '.js', '.mjs', '.md', '.part')): p = os.path.join(d, f); s = os.stat(p); out[os.path.relpath(p, top)] = (s.st_mtime_ns, s.st_size)
    p = os.path.join(top, 'data', 'cosmetics.csv'); out[os.path.join('data', 'cosmetics.csv')] = (os.stat(p).st_mtime_ns, os.stat(p).st_size); return out


def same(a, b): return os.path.exists(b) and os.path.getsize(a) == os.path.getsize(b) and open(a, 'rb').read() == open(b, 'rb').read()


def make(full):
    hub = os.path.join(TRY, HUB); py = [sys.executable, '-X', 'utf8']
    if full:
        go([*py, 'scripts/game_files.py'], TRY)          # the lists of this version, once, before the rest reads them
        with cf.ThreadPoolExecutor(3) as pool: list(pool.map(lambda s: go([*py, f'scripts/{s}.py'], TRY), PICTURES))
        # small versions of a picture are kept under its name: drop those whose picture changed
        for d, _, fs in os.walk(os.path.join(TRY, 'data', 'icons')):
            for f in fs:
                a = os.path.join(d, f); b = os.path.join(ROOT, os.path.relpath(a, TRY))
                if os.path.exists(b) and not same(a, b):
                    for t in glob.glob(os.path.join(hub, 'sprites', f'trim_*{glob.escape(os.path.splitext(f)[0])}*')): os.remove(t)
        go([*py, 'extract_profile_art.py'], hub)

    def chain(c):
        for s in c: go([*py, s + '.py'], hub)
    with cf.ThreadPoolExecutor(3) as pool: list(pool.map(chain, [*MAKERS, WARDROBE] if full else MAKERS))
    go([*py, 'gacha.py'], hub); go([*py, 'newstart.py'], hub); go([*py, 'build_site.py'], hub); go([*py, 'scripts/hub_server/bundle.py'], TRY)
    return os.path.join(hub, 'out_site')


def check(site, private):
    """every page opened once, every link followed, and nothing unreleased or private in any file"""
    pages = sorted(f for f in os.listdir(site) if f.endswith('.html'))
    code = f"import functools, sys; sys.path.insert(0, {os.path.join(ROOT, HUB)!r}); import serve_site as s; h = s.http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(s.H, directory={site!r})); print(h.server_port, flush=True); h.serve_forever()"
    srv = subprocess.Popen([sys.executable, '-c', code], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    try: out = subprocess.run(['node', os.path.join(ROOT, HUB, 'site_check.mjs'), f'http://127.0.0.1:{srv.stdout.readline().strip()}/', *pages], capture_output=True, text=True, encoding='utf-8', timeout=900)
    finally: srv.kill()
    seen = [json.loads(l) for l in out.stdout.splitlines() if l.startswith('{')]; bad = [f"{s['page']}: {b}" for s in seen for b in s['bad']]
    opened = len({s['page'].split(' ')[0] for s in seen})          # a page with both arrangements reports once per size
    if opened != len(pages): bad.append(f'only {opened} of {len(pages)} pages could be opened ' + out.stderr[-200:])
    files = [os.path.join(d, f) for d, _, fs in os.walk(site) for f in fs]
    for f in files:
        if f.endswith(('.html', '.js', '.json', '.css')):
            t = open(f, encoding='utf-8', errors='ignore').read()
            if '/*<*/' in t or '/*>*/' in t: bad.append(f'{os.path.basename(f)}: a private part was not taken out')
    if not private:
        import release_gate as gate
        ids, maps, names = gate.held(); rx = gate.pattern(names); rel = lambda f: os.path.relpath(f, site).replace('\\', '/')
        rig = lambda f: rel(f).startswith('live/') or os.path.basename(f) == 'rig.json'          # bones and coordinates: a 25 there is a length, not a map; names still count
        found = {**gate.check(site, gate.PUBLIC_DB, False, [f for f in files if not rig(f)]), **{rel(f): w for f in files if rig(f) for w in [gate.scan(f, rx, set(), set())] if w}}
        bad += [f'{f}: not released yet: ' + '; '.join(sorted(w)[:3]) for f, w in found.items()]
    # the pages without the tables must draw what the full ones draw, and hold nothing held back either
    bundle = os.path.join(TRY, 'work', 'server_bundle')
    drawn = subprocess.run(['node', os.path.join(TRY, 'scripts', 'hub_server', 'check.mjs')], capture_output=True, text=True, encoding='utf-8', timeout=900)
    if drawn.returncode or ' 0 differences' not in drawn.stdout: bad.append('the pages for the server do not match the full ones: ' + (drawn.stdout + drawn.stderr)[-300:])
    if not private: bad += [f'server bundle, {f}: not released yet: ' + '; '.join(sorted(w)[:3]) for f, w in gate.check(bundle, gate.PUBLIC_DB, False, [os.path.join(d, f) for d, _, fs in os.walk(bundle) for f in fs]).items()]
    print(f'  checked {len(pages)} pages, {len(files)} files: {len(bad)} problems'); return bad


def news(db, private):
    """what is there now and was not at the last update; kinds of event stay on the list until someone gives them a page"""
    c = sqlite3.connect(f'file:{db}?mode=ro', uri=True); q = lambda s: {str(r[0]) for r in c.execute(s) if r[0] is not None}
    now = {'kinds of event': q('select distinct ActivityType from TbActivityInfo'), 'seasons': q('select distinct Season from TbAstrologicalSeasonActivityInfo'), 'relics': q('select ClassId from TbTreasureInfo'), 'Fantomons': q('select ClassId from TbPetInfo'),
           'skills': q('select ClassId from TbItemInfo where ClassId between 10000 and 10999'), 'maps': q('select ClassId from TbMapInfo'), 'items': q('select ClassId from TbItemInfo')}
    old = json.loads(read(KNOWN)) if os.path.exists(KNOWN) else {}; out = []
    if not old: out.append('First run: this is what later updates are compared with.')
    for k, v in now.items():
        n = v - set(old.get(k, v)); show = sorted(n, key=lambda x: (len(x), x))
        if n: out.append(f'{len(n)} new {k}' + (': ' + ', '.join(show[:12]) if len(n) < 40 else ''))
    fresh = now['kinds of event'] - set(old.get('kinds of event', now['kinds of event']))
    if fresh: out.append('Needs a page design: ' + ', '.join(sorted(fresh)) + '. Add the kind to hub_known.json when it has one.'); now['kinds of event'] -= fresh
    if any(now[k] - set(old.get(k, now[k])) for k in ('relics', 'Fantomons', 'skills')): out.append(f'New relics, Fantomons or skills have no fight numbers yet ({FIGHTS}): the fight engine has to run for those.')
    if now['maps'] - set(old.get('maps', now['maps'])): out.append('New maps: a new island still has to be drawn (extract_terrain.py, mapart.py) and added to the lists of islands in map_data.py and pets_data.py.')
    if not private:
        with open(KNOWN, 'w', encoding='utf-8') as f: json.dump({k: sorted(v, key=lambda x: (len(x), x)) for k, v in now.items()}, f, separators=(',', ':'))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument('--release', metavar='VERSION'); ap.add_argument('--try', dest='private', action='store_true'); ap.add_argument('--dry', action='store_true'); ap.add_argument('--no-phone', action='store_true'); ap.add_argument('--all', action='store_true'); a = ap.parse_args()
    if a.release and (a.private or a.dry): ap.error('--try and --dry never release anything')
    sys.stdout.reconfigure(encoding='utf-8'); os.chdir(ROOT); t = time.time()
    try:
        if not a.no_phone and not a.private: phone()
        if a.release: release(a.release)
    except (RuntimeError, OSError, subprocess.TimeoutExpired) as e: sys.exit(f'\nSTOPPED before the website, which is as it was: {e}')
    newest = read(os.path.join(ROOT, 'data', 'update_pull', 'current_version.txt')); released = json.loads(read(REL))['released']; ver = newest if a.private else released
    print('private copy', flush=True); hub_try.make(a.private)
    if a.private: pretend(ver)
    stamp = os.path.join(ROOT, HUB, 'out_site', 'version.txt'); full = a.all or a.private or not os.path.exists(stamp) or read(stamp) != ver
    before = listing(TRY)
    try: site = make(full); bad = check(site, a.private)
    except (RuntimeError, subprocess.TimeoutExpired) as e: bad = [str(e)]
    if bad:
        print('\nNOTHING CHANGED: the website is as it was.\n' + '\n'.join('- ' + b for b in [*bad[:25], *wrong])); sys.exit(1)
    real = os.path.join(ROOT, HUB, 'out_site')
    if not (a.private or a.dry):
        with open(os.path.join(site, 'version.txt'), 'w') as f: f.write(ver)
        after = listing(TRY); n = 0
        for f, s in after.items():          # results only: programs and anything else changed meanwhile stay
            if before.get(f) != s and not same(os.path.join(TRY, f), os.path.join(ROOT, f)):
                os.makedirs(os.path.dirname(os.path.join(ROOT, f)), exist_ok=True); shutil.copy2(os.path.join(TRY, f), os.path.join(ROOT, f)); n += 1
        if os.path.isdir(real): sync(real, real + '_before')
        sync(site, real); sync(os.path.join(TRY, 'work', 'server_bundle'), os.path.join(ROOT, 'work', 'server_bundle')); note.append(f'The website is up to date with {ver}; {n} data files and pictures changed.')
    else: note.append(f'{"Private try-out" if a.private else "Dry run"} of {ver}, only in the copy: python scripts\\hub_design\\serve_site.py 8791 "{site}"')
    print(f'\nDone in {(time.time() - t) / 60:.1f} minutes.'); print('\n'.join('- ' + x for x in [*note, *news(os.path.join(TRY, 'data', 'sxs_public.db'), a.private or a.dry), *wrong]))
    if newest != released and not a.private: print(f'- Newer data {newest} is on this computer and not released. Look at it with --try, release it with --release {newest}.')


if __name__ == '__main__': main()
