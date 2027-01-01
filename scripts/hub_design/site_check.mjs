// Opens every page of the built site once: node site_check.mjs <address> <page> …  -> one JSON line per page with what is wrong
import { spawn } from 'node:child_process'; import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path';
const [at, ...pages] = process.argv.slice(2), dir = fs.mkdtempSync(path.join(os.tmpdir(), 'sxshub-')), port = 9300 + Math.floor(Math.random() * 600), W = ms => new Promise(r => setTimeout(r, ms));
const exe = ['C:/Program Files/Google/Chrome/Application/chrome.exe', 'C:/Program Files (x86)/Google/Chrome/Application/chrome.exe', 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].find(p => fs.existsSync(p));
if (!exe) { console.log(JSON.stringify({ page: '*', bad: ['no Chrome or Edge to check the pages with'] })); process.exit(1); }
const p = spawn(exe, ['--headless=new', '--remote-debugging-port=' + port, '--user-data-dir=' + dir, '--no-first-run', '--hide-scrollbars', 'about:blank'], { stdio: 'ignore' });
for (let i = 0; i < 80; i++) try { await fetch(`http://127.0.0.1:${port}/json/version`); break; } catch { await W(150); }
async function one(page, size) {
  const t = await (await fetch(`http://127.0.0.1:${port}/json/new?about:blank`, { method: 'PUT' })).json(), ws = new WebSocket(t.webSocketDebuggerUrl); await new Promise(r => ws.onopen = r);
  let id = 0, loaded = false; const wait = new Map(), bad = new Set(), send = (method, params = {}) => new Promise(r => { wait.set(++id, r); ws.send(JSON.stringify({ id, method, params })); });
  ws.onmessage = e => { const m = JSON.parse(e.data), q = m.params; if (m.id) { wait.get(m.id)(m.result || {}); wait.delete(m.id); }
    else if (m.method === 'Runtime.exceptionThrown') bad.add('error: ' + (q.exceptionDetails.exception?.description || q.exceptionDetails.text).slice(0, 200));
    else if (m.method === 'Network.responseReceived' && q.response.status >= 400 && !q.response.url.endsWith('/favicon.ico')) bad.add('missing: ' + q.response.url.replace(at, ''));
    else if (m.method === 'Page.loadEventFired') loaded = true; };
  for (const d of ['Page', 'Runtime', 'Network']) await send(d + '.enable');
  const ph = size === 'phone';
  await send('Emulation.setDeviceMetricsOverride', { width: ph ? 390 : 1440, height: ph ? 844 : 900, deviceScaleFactor: 1, mobile: ph }); await send('Page.navigate', { url: at + page });
  for (let i = 0; i < 100 && !loaded; i++) await W(200); if (!loaded) bad.add('did not finish loading'); await W(2500);
  const r = await send('Runtime.evaluate', { returnByValue: true, expression: `(() => { const t = document.body.innerText; return { w: innerWidth, n: t.trim().length, raw: (t.match(/\\{\\{[^}]*\\}\\}|\\bundefined\\b|\\bNaN\\b/g) || []).slice(0, 4), to: [...new Set([...document.querySelectorAll('a[href]')].map(a => a.getAttribute('href')))] } })()` });
  const v = r.result?.value || { n: 0, raw: [], to: [] }; if (v.n < 20) bad.add('the page is empty'); for (const x of v.raw) bad.add('unfinished text: ' + x); if (ph && v.w !== 390) bad.add('a phone shows this page ' + v.w + ' wide, not 390');
  for (const h of v.to) if (/^[\w-]+\.html/.test(h) && !(await fetch(at + h.split('#')[0], { method: 'HEAD' })).ok) bad.add('dead link: ' + h);
  ws.close(); await fetch(`http://127.0.0.1:${port}/json/close/${t.id}`); console.log(JSON.stringify({ page: size ? page + ' (' + size + ')' : page, bad: [...bad] }));
}
// a page that holds both arrangements is opened at both sizes
const todo = []; for (const p of pages) { if (/^gacha-phone/.test(p)) { todo.push([p, 'phone']); continue; } todo.push([p]); if ((await (await fetch(at + p)).text()).includes('/*resp*/')) todo.push([p, 'phone']); }
await Promise.all([0, 1, 2, 3].map(async () => { while (todo.length) await one(...todo.shift()); }));
p.kill(); await W(500); try { fs.rmSync(dir, { recursive: true, force: true }); } catch {} process.exit(0);
