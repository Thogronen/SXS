"""Serve out_site on this computer, compressed like a real host: python scripts\\hub_design\\serve_site.py [port] [folder]"""
import functools, gzip, hashlib, http.server, io, json, os, re, sys, urllib.parse

SITE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out_site')
CACHE, PARTS, TAGS = {}, {}, {}


def tag(path):
    """a mark of what is in the file (not its date: every new package has new dates), so a browser that has it gets a short 'not changed'"""
    key = (path, os.path.getmtime(path))
    if key not in TAGS:
        with open(path, 'rb') as f: TAGS[key] = 'W/"' + hashlib.sha1(f.read()).hexdigest()[:16] + '"'
    return TAGS[key]

PRIVATE = lambda d: os.path.normcase(os.path.join(os.path.abspath(d), 'p'))      # capitals make no difference on Windows


class H(http.server.SimpleHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'   # connections are reused: a page asks for hundreds of pictures

    def send_response(self, code, message=None): self.code = code; super().send_response(code, message)

    def part(self, path):
        """p/<family>/<key>: one part of a table (parts.py). A whole family is never handed out."""
        if path.startswith('/p/_/'):      # a few of several kinds in one question: p/_/<family>~<key>,<family>~<key>
            l = path[5:].split(',')
            return {x: self.part('/p/' + x.replace('~', '/', 1)) for x in l if '~' in x and ',' not in x} if len(l) <= 40 else None
        m = re.fullmatch(r'/p/([\w.]+)/([\w.,-]+)', path); f = m and os.path.join(self.directory, 'p', m[1] + '.json')
        if not f or not os.path.isfile(f): return None
        key = (f, os.path.getmtime(f))
        if key not in PARTS:
            for k in [k for k in PARTS if k[0] == f]: del PARTS[k]
            with open(f, encoding='utf-8') as h: PARTS[key] = json.load(h)
        k = m[2].split(',')
        if len(k) > 40: return None
        return PARTS[key].get(k[0]) if len(k) == 1 else {x: PARTS[key].get(x) for x in k}

    def send_part(self, path):
        v = self.part(path)
        if v is None: self.send_error(404); return None
        raw = json.dumps(v, ensure_ascii=False, separators=(',', ':')).encode(); zipped = 'gzip' in self.headers.get('Accept-Encoding', '') and len(raw) > 500
        if zipped: raw = gzip.compress(raw, 5)
        self.send_response(200); self.send_header('Content-Type', 'application/json; charset=utf-8')
        if zipped: self.send_header('Content-Encoding', 'gzip')
        self.send_header('Content-Length', str(len(raw))); self.end_headers(); return io.BytesIO(raw)

    def send_head(self):
        url = urllib.parse.unquote(self.path.split('?')[0])
        if '/p/' in url.replace('\\', '/').replace('//', '/'): return self.send_part(url)
        path = self.translate_path(self.path)
        if os.path.commonpath([os.path.normcase(os.path.realpath(path)), PRIVATE(self.directory)]) == PRIVATE(self.directory): self.send_error(404); return None
        if os.path.isdir(path): path = os.path.join(path, 'index.html')
        if not os.path.isfile(path): return super().send_head()
        self.mark = tag(path)
        if self.mark in self.headers.get('If-None-Match', ''): self.send_response(304); self.end_headers(); self.mark = None; return None
        if not (path.endswith(('.html', '.js', '.css', '.json'))
                and 'gzip' in self.headers.get('Accept-Encoding', '')):
            return super().send_head()
        key = (path, os.path.getmtime(path))
        if key not in CACHE:
            with open(path, 'rb') as f: CACHE[key] = gzip.compress(f.read(), 6)
        self.send_response(200)
        self.send_header('Content-Type', self.guess_type(path) + '; charset=utf-8')
        self.send_header('Content-Encoding', 'gzip')
        self.send_header('Content-Length', str(len(CACHE[key])))
        self.end_headers()
        return io.BytesIO(CACHE[key])

    def end_headers(self):
        p, _, q = self.path.partition('?')
        if getattr(self, 'mark', None): self.send_header('ETag', self.mark); self.mark = None
        # d/ has its content in the name and ?v= changes with the content: kept for good. A page is asked for twice while it opens: one minute saves the second trip. private: a part is for this visitor, never kept on the way. An error or 'too many' is never kept
        self.send_header('Cache-Control', 'no-store' if self.code not in (200, 206, 304) else 'private, max-age=86400' if p.startswith('/p/') else 'max-age=31536000, immutable' if p.startswith('/d/') or q.startswith('v=') else 'max-age=3600' if p.startswith('/img/') else 'private, max-age=60' if p.endswith(('.html', '/')) else 'no-cache')
        super().end_headers()

    def log_message(self, *a): pass


if __name__ == '__main__':
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8790
    print(f'http://127.0.0.1:{port}/')
    http.server.ThreadingHTTPServer.request_queue_size = 128      # several browsers at once: with the usual 5, files went missing
    http.server.ThreadingHTTPServer(('127.0.0.1', port), functools.partial(H, directory=sys.argv[2] if len(sys.argv) > 2 else SITE)).serve_forever()
