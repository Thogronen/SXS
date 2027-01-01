"""A private copy of the hub workspace in work\\hub_try, so an update can be tried without touching the real pages, pictures or data.
What scripts write is copied; what they only read (raw tables, packages, snapshots) is a folder link to the real one."""
import os, shutil, subprocess
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); TRY = os.path.join(ROOT, 'work', 'hub_try')
LINK = ['apk_pull', 'decompiled', 'engine', 'site', 'sim_port', 'plans', 'notes', 'captures', 'ref']
DATA = ['json', 'exports', 'entities', 'manifests', 'text', 'update_pull', 'wiki', 'public_root', 'fonts', 'releases', 'loose_configs']


def sync(a, b, *more):
    r = subprocess.run(['robocopy', a, b, '/MIR', '/MT:8', '/XJ', '/NFL', '/NDL', '/NJH', '/NJS', '/NP', *more], capture_output=True, text=True, errors='replace')
    if r.returncode >= 8: raise SystemExit(f'could not copy {a}: {r.stdout[-400:]}')


def link(rel):
    a, b = os.path.normpath(os.path.join(ROOT, rel)), os.path.normpath(os.path.join(TRY, rel))
    if os.path.isdir(a) and not os.path.exists(b):
        os.makedirs(os.path.dirname(b), exist_ok=True); subprocess.run(['cmd', '/c', 'mklink', '/J', b, a], check=True, capture_output=True)


def make(private=False):
    for d in ('releases', 'wiki'):          # left by a try-out: real folders with unreleased data in place of the links
        d = os.path.join(TRY, 'data', d)
        if os.path.isdir(d) and not os.path.isjunction(d): shutil.rmtree(d)
    os.makedirs(TRY, exist_ok=True); hub = os.path.join(ROOT, 'scripts', 'hub_design')
    sync(os.path.join(ROOT, 'scripts'), os.path.join(TRY, 'scripts'), '/XD', hub, '__pycache__', 'bin', 'obj')
    sync(hub, os.path.join(TRY, 'scripts', 'hub_design'), '/XD', '__pycache__', *(os.path.join(hub, d) for d in ('out_site', 'out_site_next', 'out_site_before', os.path.join('out', 'scan'), 'ref')))
    names = [d for d in os.listdir(os.path.join(ROOT, 'data')) if os.path.isdir(os.path.join(ROOT, 'data', d))]
    sync(os.path.join(ROOT, 'data'), os.path.join(TRY, 'data'), '/XD', *(os.path.join(x, 'data', d) for d in names if d != 'icons' for x in (ROOT, TRY)))
    for d in DATA: link('data/' + d)
    for d in LINK: link(d)
    os.makedirs(os.path.join(TRY, 'work'), exist_ok=True)
    for f in os.listdir(os.path.join(ROOT, 'work')):
        if f.startswith('cab_index'): shutil.copy2(os.path.join(ROOT, 'work', f), os.path.join(TRY, 'work', f))
    return TRY


if __name__ == '__main__': print(make())
