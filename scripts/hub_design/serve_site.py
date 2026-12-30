"""Serve out_site on this computer, compressed like a real host: python scripts\\hub_design\\serve_site.py [port]"""
import functools, gzip, http.server, io, os, sys

SITE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out_site')
CACHE = {}


class H(http.server.SimpleHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'   # connections are reused: a page asks for hundreds of pictures

    def send_head(self):
        path = self.translate_path(self.path)
        if os.path.isdir(path): path = os.path.join(path, 'index.html')
        if not (path.endswith(('.html', '.js', '.css', '.json')) and os.path.isfile(path)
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
        p = self.path.split('?')[0]
        self.send_header('Cache-Control', 'max-age=3600' if p.startswith(('/img/', '/d/')) else 'no-cache')
        super().end_headers()

    def log_message(self, *a): pass


if __name__ == '__main__':
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8790
    print(f'http://127.0.0.1:{port}/')
    http.server.ThreadingHTTPServer(('127.0.0.1', port), functools.partial(H, directory=SITE)).serve_forever()
