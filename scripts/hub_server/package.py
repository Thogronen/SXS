"""Everything the home server needs, in one folder: python scripts\\hub_server\\package.py   (after update_hub.py)
work\\hub_package holds the finished pages, the parts, the small server and its Docker files; no database, no scripts that read the game, nothing unreleased.
The pages in it hold no whole table: this stops when one does. Nothing is sent anywhere."""
import json, os, re, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); HUB = os.path.join(ROOT, 'scripts', 'hub_design'); OUT = os.path.join(ROOT, 'work', 'hub_package')
BUNDLE = os.path.join(ROOT, 'work', 'server_bundle')
# what a large table may still be, and how large (thousands of letters): names, pictures and short facts of everything the page lists. A table that grows past this is a new one
FINE = {'index.html:D': 170, 'profile.html:D': 170, 'gear.html:D': 135, 'ledger.html:D': 80, 'wardrobe.html:D': 200, 'gacha.js:D': 75, 'gacha-phone.html:D': 75, 'relic_data.js:window.RELIC_DATA': 280, 'me_more.js:window.ME_MORE': 110}
# large and fine: where pictures stand on a sheet, how a character's bones move, which clothes picture goes where
PICTURES = {'PETRIG', 'LIVEPACK', 'RIGJ', 'ALOOK', 'AID', 'MINE_LOOK'}
MOST = 60_000       # letters of one table a page may hold: names, pictures and rules of what it lists

DOCKER = """FROM python:3.13-slim
WORKDIR /app
COPY scripts scripts
COPY work work
ENV SXS_HOST=0.0.0.0 SXS_BEHIND_TUNNEL=1 PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
USER nobody
CMD ["python", "scripts/hub_server/serve.py", "8791"]
"""
# only reachable on the server itself: the tunnel is the one way in
COMPOSE = """services:
  swordandstats:
    build: .
    restart: unless-stopped
    read_only: true
    cap_drop: [ALL]
    security_opt: [no-new-privileges:true]
    mem_limit: 1g
    ports: ["127.0.0.1:8798:8791"]
"""


def tables(text):
    """every table written into a page: (name, letters)"""
    tok = re.compile(r'"(?:[^"\\]|\\.)*"|\'(?:[^\'\\\n]|\\.)*\'|[\[\]{}]'); end = 0
    for m in re.finditer(r'([A-Za-z_$][\w$.]*) ?(?:=|:) ?(?:PART\.mend\()?(?=[\[{]["\[{\d-])', text):
        if m.start() < end: continue
        d = 0
        for x in tok.finditer(text, m.end()):
            c = x[0]; d += (c in '[{') - (c in ']}')
            if not d: end = x.end(); yield m[1], end - m.end(); break


def main():
    site = os.path.join(HUB, 'out_site'); to = os.path.join(OUT, 'scripts', 'hub_design', 'out_site'); shutil.rmtree(OUT, ignore_errors=True)
    shutil.copytree(site, to); made = os.path.join(BUNDLE, 'pages')
    for f in os.listdir(made): shutil.copyfile(os.path.join(made, f), os.path.join(to, f))      # the wiki without its tables
    os.makedirs(os.path.join(OUT, 'work', 'server_bundle')); shutil.copytree(made, os.path.join(OUT, 'work', 'server_bundle', 'pages')); shutil.copyfile(os.path.join(BUNDLE, 'wiki.json'), os.path.join(OUT, 'work', 'server_bundle', 'wiki.json'))
    os.makedirs(os.path.join(OUT, 'scripts', 'hub_server')); shutil.copyfile(os.path.join(HERE, 'serve.py'), os.path.join(OUT, 'scripts', 'hub_server', 'serve.py')); shutil.copyfile(os.path.join(HUB, 'serve_site.py'), os.path.join(OUT, 'scripts', 'hub_design', 'serve_site.py'))
    for n, t in (('Dockerfile', DOCKER), ('compose.yaml', COMPOSE)): open(os.path.join(OUT, n), 'w', encoding='utf-8', newline='').write(t)
    bad, who = [], {}
    for f in sorted(os.listdir(to)):
        if f.endswith('.html'):
            for n, k in re.findall(r'const (\w+) = window\.(d\w{10});', open(os.path.join(to, f), encoding='utf-8').read()): who.setdefault('window.' + k, f'{f}:{n[:-2] if n.endswith("_0") else n}')
    for d, _, fs in os.walk(to):
        if os.path.basename(d) == 'p': continue
        for f in fs:
            if not f.endswith(('.html', '.js', '.json')) or f == 'support.js': continue
            text = open(os.path.join(d, f), encoding='utf-8').read()
            for n, size in tables(text):
                at = who.get(n, f'{f}:{n}').replace('-night', '').replace('_0', '')
                if size > FINE.get(at, MOST // 1000) * 1000 and at.split(':')[1] not in PICTURES: bad.append((size, at, os.path.relpath(os.path.join(d, f), to)))
    for size, n, f in sorted(bad, reverse=True): print(f'  whole table? {size // 1000}K letters, {n} in {f}')
    print(f'{OUT}: {sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(OUT) for f in fs) // 2**20} MB, {len(bad)} tables to look at'); return bool(bad)


if __name__ == '__main__': sys.exit(main())
