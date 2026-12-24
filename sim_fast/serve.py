"""Small local service (127.0.0.1 only) around search.recommend with a warm worker pool.

    python sim_fast\\serve.py [--port 8765] [--workers 14]
    GET  /defaults          -> default character, skill pool, charms, stage groups
    POST /recommend         -> body {"character":{...}, "pool":[...], "charms":[4], "charm_pool":[...], "groups":{...}, "mode":"quick"}
Every key is optional; missing ones use today's character.  Runs one request at a time.
"""
import sys, os, json, threading, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import engine as E, search as S

LOCK = threading.Lock(); STATE = {}


class H(BaseHTTPRequestHandler):
    def _send(self, code, obj):
        b = json.dumps(obj).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

    def do_GET(self):
        if self.path == "/defaults":
            self._send(200, dict(character=STATE["default"], pool=S.POOL, charms=S.EQUIPPED_CHARMS, charm_pool=S.ALL_CHARMS,
                                 groups=S.GROUPS, modes=list(S.MODES) + ["exact"]))
        else:
            self._send(404, {"error": "GET /defaults or POST /recommend"})

    def do_POST(self):
        if self.path != "/recommend":
            return self._send(404, {"error": "POST /recommend"})
        try:
            req = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            with LOCK:
                ch = req.get("character")
                eng = STATE["engine"]
                if ch and ch != STATE["ch"]:                       # new character: restart the pool with it
                    eng.close(); full = dict(STATE["default"], **ch)
                    eng = STATE["engine"] = E.Engine(full, STATE["workers"]); STATE["ch"] = ch
                elif not ch and STATE["ch"]:
                    eng.close(); eng = STATE["engine"] = E.Engine(STATE["default"], STATE["workers"]); STATE["ch"] = None
                r = S.recommend(engine=eng, pool=req.get("pool"), charms=req.get("charms"), charm_pool=req.get("charm_pool"),
                                groups=req.get("groups"), mode=req.get("mode", "quick"))
            self._send(200, r)
        except Exception as e:
            self._send(400, {"error": repr(e)})

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--port", type=int, default=8765); ap.add_argument("--workers", type=int, default=None)
    a = ap.parse_args()
    STATE["default"] = E.default_character(); STATE["ch"] = None; STATE["workers"] = a.workers
    STATE["engine"] = E.Engine(STATE["default"], a.workers)
    print("ready on http://127.0.0.1:%d" % a.port, flush=True)
    ThreadingHTTPServer(("127.0.0.1", a.port), H).serve_forever()
