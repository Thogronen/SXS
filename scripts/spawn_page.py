r"""Private live page for spawn_watch.py. Not part of the site: nothing here is built or published."""
import http.server, json, threading

PAGE = r"""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Spawns</title>
<style>
 body{font:16px system-ui;margin:0;padding:12px;background:#141a14;color:#e8efe4}
 h1{font-size:18px;margin:0 0 4px} #when{color:#9db09a;font-size:13px}
 #pick{display:flex;flex-wrap:wrap;gap:6px;margin:12px 0}
 #pick label{border:1px solid #3c4a3a;border-radius:16px;padding:5px 10px}
 li{padding:8px 0;border-bottom:1px solid #2b362a;list-style:none} ul{padding:0;margin:0}
 #wrap{overflow:auto;max-height:75vh;border:1px solid #2b362a;margin-bottom:8px} canvas{width:100%;display:block}
 #wrap.big canvas{width:320%} button{font:inherit;padding:6px 12px;margin:0 8px 8px 0;background:#232d22;color:inherit;border:1px solid #3c4a3a;border-radius:8px}
 #info{min-height:1.4em;color:#ffd257;font-size:14px}
 li b{display:block} li span{color:#9db09a;font-size:14px} li.new b{color:#ffd257}
</style>
<h1 id="island">Waiting for the game</h1><div id="when"></div><div id="pick"></div>
<button id="zoom">Zoom</button><button id="spots">Possible spots: on</button><div id="info">Filled dot: there now. Ring: a spot it can appear.</div>
<div id="wrap"><canvas id="map"></canvas></div><ul id="list"></ul>
<script>
let picked = JSON.parse(localStorage.getItem('spawnPick') || 'null');
const el = (t, x) => Object.assign(document.createElement(t), x);
const K = 6; let M = null, mapId = null, showSpots = true, last = [], view = null;
const colour = s => { let h = 0; for (const c of s) h = (h*47 + c.charCodeAt(0)) % 360; return `hsl(${h} 90% 62%)`; };
document.getElementById('zoom').onclick = () => document.getElementById('wrap').classList.toggle('big');
document.getElementById('spots').onclick = e => { showSpots = !showSpots; e.target.textContent = 'Possible spots: ' + (showSpots?'on':'off'); tick(); };
function draw(on){
  if(!M) return;
  const cv = document.getElementById('map'), g = cv.getContext('2d');
  const xs = M.cells.map(c => c[0]), ys = M.cells.map(c => c[1]);
  const x0 = Math.min(...xs)-2, y1 = Math.max(...ys)+2;
  cv.width = (Math.max(...xs)+3 - x0)*K; cv.height = (y1 - (Math.min(...ys)-2))*K;
  const X = x => (x - x0)*K, Y = y => (y1 - y)*K;
  for(const [x,y,r] of M.cells){ g.fillStyle = `hsl(${100 + (r*67)%60} 18% ${17 + (r*31)%14}%)`; g.fillRect(X(x), Y(y), K, K); }
  g.font = '13px system-ui'; g.textAlign = 'center'; g.fillStyle = '#c4d3c0';
  for(const a of M.areas) g.fillText(a.name, X(a.x), Y(a.y));
  if(showSpots) for(const [x,y,w] of M.spots) if(on.includes(w)){ g.strokeStyle = colour(w); g.lineWidth = 2; g.beginPath(); g.arc(X(x)+K/2, Y(y)+K/2, 5, 0, 7); g.stroke(); }
  for(const n of last) if(on.includes(n.what)){ g.fillStyle = colour(n.what); g.beginPath(); g.arc(X(n.x)+K/2, Y(n.y)+K/2, 8, 0, 7); g.fill();
    g.strokeStyle = n.since ? '#fff' : '#000'; g.lineWidth = n.since ? 4 : 2; g.stroke(); }
  view = {X, Y, on};
}
document.getElementById('map').onclick = e => {
  if(!view) return;
  const cv = e.target, r = cv.getBoundingClientRect(), k = cv.width / r.width, px = (e.clientX - r.left)*k, py = (e.clientY - r.top)*k;
  let best = null, d = 900;
  for(const n of last) if(view.on.includes(n.what)){ const q = (view.X(n.x)-px)**2 + (view.Y(n.y)-py)**2; if(q < d){ d = q; best = n; } }
  document.getElementById('info').textContent = best ? `${best.what} · ${best.area}, ${best.part}` : 'Nothing there right now.';
};
async function tick(){
  let s; try { s = await (await fetch('state.json', {cache:'no-store'})).json(); }
  catch(e){ document.getElementById('when').textContent = 'watcher not reachable'; return; }
  if(!s.nodes) return;
  document.getElementById('island').textContent = s.island;
  document.getElementById('when').textContent = 'checked ' + s.checked + (s.whole ? '' : ' · partial: restart the game for the whole map');
  const names = [...new Set(s.nodes.map(n => n.what))].sort();
  const on = picked || [...new Set(s.nodes.filter(n => n.rare).map(n => n.what))];
  last = s.nodes;
  if(s.map !== mapId){ M = await (await fetch('map.json?id=' + s.map)).json(); mapId = s.map; }
  for(const sp of M.spots) if(!names.includes(sp[2])) names.push(sp[2]);
  names.sort();
  const box = document.getElementById('pick'); box.replaceChildren();
  for(const name of names){
    const c = el('input', {type:'checkbox', checked:on.includes(name)});
    c.onchange = () => { picked = c.checked ? [...on, name] : on.filter(n => n !== name);
      localStorage.setItem('spawnPick', JSON.stringify(picked)); tick(); };
    const dot = el('span', {textContent:'● '}); dot.style.color = colour(name);
    const l = el('label', {}); l.append(c, ' ', dot, name); box.append(l);
  }
  draw(on);
  const rows = s.nodes.filter(n => on.includes(n.what))
    .sort((a,b) => (b.since||'').localeCompare(a.since||'') || a.what.localeCompare(b.what) || a.area.localeCompare(b.area));
  const list = document.getElementById('list'); list.replaceChildren();
  for(const n of rows){
    const li = el('li', {className: n.since ? 'new' : ''});
    li.append(el('b', {textContent: n.what + ' · ' + n.area}),
              el('span', {textContent: n.part + (n.since ? ' · appeared ' + n.since : '')}));
    list.append(li);
  }
  if(!rows.length) list.append(el('li', {textContent: 'Nothing you picked is up right now.'}));
}
tick(); setInterval(tick, 5000);
</script>"""

state = {}


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith("/map.json?id="):
            try:
                body = json.dumps(self.server.map_data(int(self.path.split("=")[1]))).encode("utf-8")
            except ValueError:
                self.send_error(404)
                return
            kind = "application/json"
        elif self.path == "/":
            body, kind = PAGE.encode("utf-8"), "text/html; charset=utf-8"
        elif self.path == "/state.json":
            body, kind = json.dumps(state).encode("utf-8"), "application/json"
        else:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def serve(host, port, map_data):
    server = http.server.ThreadingHTTPServer((host, port), Handler)
    server.map_data = map_data
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return "http://%s:%d/" % (host, port)
