"""The website with its lookup questions: python scripts\\hub_server\\serve.py [port]
Serves out_site, puts the table-free wiki pages from work\\server_bundle in place of the full ones,
and answers one view, one thing, a search or a random thing. No question returns everything."""
import collections, functools, gzip, http.server, json, os, random, sys, threading, time, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'hub_design'))
from serve_site import H, SITE

OUT = os.path.join(os.path.dirname(os.path.dirname(HERE)), 'work', 'server_bundle')
SWAP = ('wiki.html', 'wiki-night.html', 'wiki-m.html', 'wiki-m-night.html')
LIMITS = ((60, 300), (86400, 1500))   # (seconds, questions) per visitor
BEHIND_TUNNEL = os.environ.get('SXS_BEHIND_TUNNEL') == '1'   # only then is the visitor header to be believed
PACK = 5                               # small parts asked for together: this many count as one question
asked, lock = collections.defaultdict(collections.deque), threading.Lock()


def load():
    d = json.load(open(os.path.join(OUT, 'wiki.json'), encoding='utf-8'))
    T = [t['T'][str(i)] for i, t in enumerate(d['things'])]
    names = [(t['0'].lower(), t['1'] == 0, i, (t['0'], d['pub']['K'][t['2']], tuple(x for x in t['8'].get('i', []) if x < 8)[:1])) for i, t in enumerate(T)]
    lucky = [i for i, t in enumerate(T) if t['3'] is not None and len(t['7']) >= 2 and not t['8'].get('un')]
    return d['views'], d['things'], T, names, lucky


def allowed(who, n=1):
    now = time.time()
    with lock:
        q = asked[who]
        while q and q[0] < now - LIMITS[-1][0]: q.popleft()
        if any(sum(1 for t in reversed(q) if t > now - span) + n > most for span, most in LIMITS): return False
        q.extend([now] * n)
        return True


class S(H):
    def list_directory(self, path): self.send_error(404)

    def translate_path(self, path):
        p = super().translate_path(path)
        for n in SWAP:   # any spelling that reaches the full page gets the thin one
            full = os.path.join(SITE, n)
            if os.path.exists(p) and os.path.exists(full) and os.path.samefile(p, full): return os.path.join(OUT, 'pages', n)
        return p

    def who(self): return (BEHIND_TUNNEL and self.headers.get('CF-Connecting-IP')) or self.client_address[0]

    def send_part(self, path):
        if not allowed(self.who(), 1 + path.count(',') // PACK): return self.reply(429, {})
        return super().send_part(path)

    def send_head(self):
        url = urllib.parse.urlsplit(self.path)
        if url.path == '/robots.txt' and not os.path.exists(os.path.join(self.directory, 'robots.txt')): return self.plain('User-agent: *\nDisallow: /p/\nDisallow: /api/\n')
        if not url.path.startswith('/api/'): return super().send_head()
        if not allowed(self.who()): return self.reply(429, {})
        try:
            a = self.answer(url.path[5:], dict(urllib.parse.parse_qsl(url.query)))
        except (KeyError, ValueError, IndexError):
            a = None
        return self.reply(404 if a is None else 200, a or {})

    def answer(self, what, q):
        views, things, T, names, lucky = DATA
        if what == 'view': return views[f"{q['v']}.{int(q['isl'])}.{int(q['sub'])}"]
        if what == 'thing':
            i = int(q['i'])
            return things[i] if i >= 0 else None
        stub = lambda i: {k: T[i][k] for k in '012348'}
        if what == 'any':
            i = random.choice(lucky)
            return {'i': i, 'T': {i: stub(i)}}
        if what == 'search':
            f = q['q'].strip().lower()[:40]
            if len(f) < 2: return {'l': [], 'T': {}}
            hits = sorted(((n.find(f), n != f, not isle, i, key) for n, isle, i, key in names if f in n), key=lambda h: (h[1], h[0] > 0, not h[2], h[3]))
            seen, out = set(), []
            for h in hits:
                if h[4] not in seen: seen.add(h[4]); out.append(h[3])
                if len(out) == 8: break
            return {'l': out, 'T': {i: stub(i) for i in out}}

    def plain(self, text):
        raw = text.encode(); self.send_response(200); self.send_header('Content-Type', 'text/plain'); self.send_header('Content-Length', str(len(raw))); self.end_headers()
        import io
        return io.BytesIO(raw)

    def reply(self, code, body):
        raw = json.dumps(body, ensure_ascii=False, separators=(',', ':')).encode()
        zipped = 'gzip' in self.headers.get('Accept-Encoding', '') and len(raw) > 500
        if zipped: raw = gzip.compress(raw, 5)
        self.send_response(code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        if zipped: self.send_header('Content-Encoding', 'gzip')
        self.send_header('Content-Length', str(len(raw)))
        self.end_headers()
        import io
        return io.BytesIO(raw)


if __name__ == '__main__':
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8791
    DATA = load()
    print(f'http://127.0.0.1:{port}/wiki.html', flush=True)
    http.server.ThreadingHTTPServer.request_queue_size = 128
    http.server.ThreadingHTTPServer((os.environ.get('SXS_HOST', '127.0.0.1'), port), functools.partial(S, directory=SITE)).serve_forever()
