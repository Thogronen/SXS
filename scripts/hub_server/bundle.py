"""Split the built wiki in two: a page with no tables, and the answers the server hands out one at a time.
python scripts\\hub_server\\bundle.py   (after build_site.py). Output in work\\server_bundle: private, never published whole."""
import json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
HUB = os.path.join(ROOT, 'scripts', 'hub_design')
SITE = os.path.join(HUB, 'out_site')
OUT = os.path.join(ROOT, 'work', 'server_bundle')
sys.path.insert(0, HUB)
import strips

A = 'const D = '


def split(name):
    s = open(os.path.join(SITE, name), encoding='utf-8').read()
    i = s.index(A)
    D, j = json.JSONDecoder().raw_decode(s, i + len(A))
    return s[:i], D, s[j:]      # everything after the tables stays as built: the page code and what build_site.py adds to it


def main():
    os.makedirs(os.path.join(OUT, 'pages'), exist_ok=True)
    head, D, tail = split('wiki.html')
    data, js = os.path.join(OUT, 'full.json'), os.path.join(HUB, 'strips_js.tmp')
    with open(data, 'w', encoding='utf-8') as f: json.dump(D, f, ensure_ascii=False, separators=(',', ':'))
    with open(js, 'w', encoding='utf-8') as f: f.write(strips.JS)
    try:
        subprocess.run(['node', os.path.join(HERE, 'trace.mjs'), data, HUB, os.path.join(OUT, 'wiki.json')], check=True)
    finally:
        os.remove(js); os.remove(data)
    pub = json.load(open(os.path.join(OUT, 'wiki.json'), encoding='utf-8'))['pub']
    for name in ('wiki.html', 'wiki-night.html', 'wiki-m.html', 'wiki-m-night.html'):       # the phone pages hold the same tables: never sent whole either
        if not os.path.exists(os.path.join(SITE, name)): continue
        if name != 'wiki.html': head, _, tail = split(name)
        page = head + A + json.dumps(pub, ensure_ascii=False, separators=(',', ':')) + tail
        with open(os.path.join(OUT, 'pages', name), 'w', encoding='utf-8') as f: f.write(page)
        print(name, os.path.getsize(os.path.join(SITE, name)) // 1024, '->', len(page.encode()) // 1024, 'KB')


if __name__ == '__main__':
    main()
