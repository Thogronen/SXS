// The site in parts must show what the full site shows: the same clicks on both, compared after each.
// node parts_check.mjs <full address> <parts address> <clicks> <page[:phone][:mine]> …      mine = with a collection of your own
import { spawn } from 'node:child_process'; import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path';
const [A, B, N, ...pages] = process.argv.slice(2), dir = fs.mkdtempSync(path.join(os.tmpdir(), 'sxsparts-')), port = 9300 + Math.floor(Math.random() * 600), W = ms => new Promise(r => setTimeout(r, ms));
const p = spawn('C:/Program Files/Google/Chrome/Application/chrome.exe', ['--headless=new', '--remote-debugging-port=' + port, '--user-data-dir=' + dir, '--no-first-run', '--disable-background-timer-throttling', '--disable-renderer-backgrounding', 'about:blank'], { stdio: 'ignore' });
for (let i = 0; i < 80; i++) try { await fetch(`http://127.0.0.1:${port}/json/version`); break; } catch { await W(150); }
const MINE = `localStorage.setItem('sxs.start','{"v":3,"lv":70,"xp":0}');localStorage.setItem('sxs.view','{"isl":2,"cls":1,"f":0,"ev":1,"cru":[1,0]}');localStorage.setItem('sxs.setup',JSON.stringify({sk:{r61202:6,r61713:0,r61714:1,r62201:4,r62202:0,r61203:1,r61705:3,r61301:3,r61801:6,r62309:1,r61304:2,r61805:1,r61403:1,r61905:3,r62405:0,r62406:1,s1600:3,s1603:4,s1605:2},has:{r61202:1,r61713:1,r61714:1,r62201:1,r62202:1,r61203:1,r61705:1,r61301:1,r61801:1,r62309:1,r61304:1,r61805:1,r61403:1,r61905:1,r62405:1,r62406:1}}));`;
// the hidden profile (iframe merest) works out your stats: wait for it
const STEP = `(async seed => { const W = ms => new Promise(r => setTimeout(r, ms)), idle = async () => { for (let i = 0; i < 100; i++) { await W(40); if (document.querySelector('iframe[name=merest]')) continue; if (!(typeof PART === 'function' && PART.busy())) { await W(60); if (!(typeof PART === 'function' && PART.busy())) return; } } };
  const shot = () => { const o = []; document.querySelectorAll('body *').forEach(e => { if (e.closest('script,style,head,canvas,svg')) return; const t = [...e.childNodes].filter(n => n.nodeType === 3).map(n => n.data.trim()).join(''); if (t || (typeof e.className === 'string' && /\\b(im|rs|tv|lt)/.test(e.className))) o.push((typeof e.className === 'string' ? e.className : '') + '|' + t.replace(/\\d+ h\\b|\\d+:\\d\\d(:\\d\\d)?/g, '#')); }); return o; };
  if (seed < 0) { await idle(); return shot(); }
  const seen = e => { const r = e.getBoundingClientRect(), s = getComputedStyle(e); return r.width > 2 && r.height > 2 && s.visibility !== 'hidden' && s.display !== 'none' && !e.disabled; };
  const l = [...document.querySelectorAll('button,[role=button],summary,input[type=range]')].filter(e => seen(e) && !/reset|share/i.test(e.getAttribute('aria-label') || e.textContent)); if (!l.length) return ['nothing to click']; const e = l[seed % l.length]; window.__last = (e.getAttribute('aria-label') || e.title || e.textContent).trim().slice(0, 40) + ' .' + e.className; e.click(); await idle(); await W(120); return shot(); })`;
// every tab is a visitor of its own: tabs that share what they keep disturb each other
const main = new WebSocket((await (await fetch(`http://127.0.0.1:${port}/json/version`)).json()).webSocketDebuggerUrl); await new Promise(r => main.onopen = r); let mid = 0; const asked = new Map(); main.onmessage = e => { const m = JSON.parse(e.data); if (m.id) { asked.get(m.id)(m.result); asked.delete(m.id); } };
const ctl = (method, params = {}) => new Promise(r => { asked.set(++mid, r); main.send(JSON.stringify({ id: mid, method, params })); });
async function tab(url, ph, first) {
  const { browserContextId } = await ctl('Target.createBrowserContext'), { targetId } = await ctl('Target.createTarget', { url: 'about:blank', browserContextId, width: 1440, height: 900 }), ws = new WebSocket(`ws://127.0.0.1:${port}/devtools/page/${targetId}`); await new Promise(r => ws.onopen = r); let id = 0; const wait = new Map(), errs = [], parts = [];
  ws.onmessage = e => { const m = JSON.parse(e.data), q = m.params; if (m.id) { wait.get(m.id)(m.result || {}); wait.delete(m.id); } else if (m.method === 'Runtime.exceptionThrown') errs.push((q.exceptionDetails.exception?.description || q.exceptionDetails.text).slice(0, 300)); else if (m.method === 'Network.responseReceived' && q.response.url.includes('/p/')) parts.push(q.response.url.split('/p/')[1].split('?')[0]); };
  const send = (method, params = {}) => new Promise(r => { wait.set(++id, r); ws.send(JSON.stringify({ id, method, params })); }); for (const d of ['Page', 'Runtime', 'Network']) await send(d + '.enable');
  await send('Emulation.setDeviceMetricsOverride', { width: ph ? 390 : 1440, height: ph ? 844 : 900, deviceScaleFactor: 1, mobile: ph }); await send('Page.addScriptToEvaluateOnNewDocument', { source: `if(!sessionStorage.t_){sessionStorage.t_=1;${first}};Math.random=(s=>()=>(s=(s*16807)%2147483647)/2147483647)(42);` });
  await send('Page.navigate', { url }); await W(2500);
  return { errs, parts, run: async x => (await send('Runtime.evaluate', { returnByValue: true, awaitPromise: true, expression: x })).result?.value, close: () => { ws.close(); ctl('Target.disposeBrowserContext', { browserContextId }); } };
}
let differ = 0;
async function one(spec) {
  const [page, ...o] = spec.split(':'), ph = o.includes('phone'), first = o.includes('mine') ? MINE : '', keep = `localStorage.clear();${first}`; let bad = 0, done = 0, seed = 7; const t0 = Date.now();
  // each its own origin (port), so the two never share what they keep
  const [a, b] = await Promise.all([tab(A + page + '.html', ph, keep), tab(B + page + '.html', ph, keep)]);
  for (let i = -1; i < +N && Date.now() - t0 < 70000; i++) { seed = (seed * 48271) % 2147483647; const [x, y] = await Promise.all([a, b].map(t => t.run(STEP + `(${i < 0 ? -1 : seed})`))); if (!x || !y) { const at = await Promise.all([a, b].map(t => t.run('location.pathname+" after "+window.__last'))); if (at[0] !== at[1]) { bad++; console.log('  left the page differently', at); } break; } done++;
    if (JSON.stringify(x) !== JSON.stringify(y)) { bad++; const j = x.findIndex((v, k) => v !== y[k]); console.log(`  ${spec} click ${i} "${await a.run('window.__last')}": full ${x.length} [${x[j]}] parts ${y.length} [${y[j]}]`); if (bad > 2) break; } }
  if (b.errs.length > a.errs.length) { bad++; console.log('  errors', b.errs.slice(0, 2)); }
  differ += bad; console.log(`${spec}: ${done} screens compared, ${bad} different, ${new Set(b.parts).size} parts asked`); a.close(); b.close();
}
const todo = [...pages]; await Promise.all([0, 1, 2].map(async () => { while (todo.length) await one(todo.shift()); }));
p.kill(); await W(300); try { fs.rmSync(dir, { recursive: true, force: true }); } catch {} console.log(differ + ' differences'); process.exit(0);
