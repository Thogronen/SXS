"""The hub on this computer: python scripts\\hub_design\\serve.py [port]. Same files as before, plus /live.json: what the user's own spawn watcher
(scripts\\spawn_watch.py --page) sees now, passed on as it is, and /me.json: where their own character is (me_live.py). This PC only; nothing here is built, uploaded or sent to the game."""
import http.server, json, os, sys, urllib.request
import me_live
HERE = os.path.dirname(os.path.abspath(__file__)); WATCH = os.environ.get('SXS_WATCH', '8788,8787').split(',')


class Hub(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k): super().__init__(*a, directory=HERE, **k)
    def do_GET(self):
        what = self.path.split('?')[0]
        if what not in ('/live.json', '/me.json'): return super().do_GET()
        out = ME.now() if what == '/me.json' else {'on': False}
        for p in WATCH if what == '/live.json' else ():
            try:
                with urllib.request.urlopen(f'http://127.0.0.1:{int(p)}/state.json', timeout=1.5) as r: out = {'on': True, **json.load(r)}
                if out.get('nodes'): break
            except (OSError, ValueError): pass
        b = json.dumps(out).encode(); self.send_response(200)
        for k, v in (('Content-Type', 'application/json'), ('Content-Length', str(len(b))), ('Cache-Control', 'no-store')): self.send_header(k, v)
        self.end_headers(); self.wfile.write(b)
    def log_message(self, *a): pass


if __name__ == '__main__':
    ME = me_live.Follow(); ME.start(); http.server.ThreadingHTTPServer(('127.0.0.1', int(sys.argv[1]) if len(sys.argv) > 1 else 8767), Hub).serve_forever()
