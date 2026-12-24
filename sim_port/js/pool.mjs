// Parallel runner: same interface as LocalRunner (run(jobs) -> Promise<number[]>, .fights), backed by a worker pool.
// A "worker" here is { post(msg), onmessage = fn, terminate() }; createNodePool / createBrowserPool build them.
export class PoolRunner {
  constructor(workers) { this.ws = workers; this.memo = new Map(); this.fights = 0; this.hits = 0; this.nextId = 1; }
  async ready() { await Promise.all(this.ws.map(w => new Promise(res => { w.onmessage = m => { if (m.type === "ready") res(); }; }))); }
  async run(jobs) {
    const keys = jobs.map(j => j.o.join(",") + "|" + j.c.join(",") + "|" + j.st + "|" + j.seed + "|" + j.turns);
    const todo = []; const seen = new Set();
    keys.forEach((k, i) => { if (this.memo.has(k) || seen.has(k)) this.hits++; else { seen.add(k); todo.push(i); } });
    if (todo.length) {
      const chunk = Math.max(1, Math.ceil(todo.length / (this.ws.length * 6)));
      const chunks = []; for (let i = 0; i < todo.length; i += chunk) chunks.push(todo.slice(i, i + chunk));
      await new Promise(resolve => {
        let next = 0, pending = chunks.length;
        const give = w => {
          if (next >= chunks.length) return;
          const ci = chunks[next++], id = this.nextId++;
          w.onmessage = m => { if (m.type !== "done") return; ci.forEach((ji, n) => this.memo.set(keys[ji], m.out[n])); if (--pending === 0) resolve(); else give(w); };
          w.post({ type: "run", id, jobs: ci.map(i => jobs[i]) });
        };
        this.ws.forEach(give);
      });
      this.fights += todo.length;
    }
    return keys.map(k => this.memo.get(k));
  }
  close() { this.ws.forEach(w => w.terminate()); }
}
export async function createNodePool(n, data) {
  const { Worker } = await import("node:worker_threads");
  const ws = [];
  for (let i = 0; i < n; i++) {
    const w = new Worker(new URL("./worker.mjs", import.meta.url));
    const wr = { post: m => w.postMessage(m), terminate: () => w.terminate(), onmessage: null };
    w.on("message", m => wr.onmessage && wr.onmessage(m));
    ws.push(wr);
  }
  const p = new PoolRunner(ws); const ready = p.ready(); ws.forEach(w => w.post({ type: "init", data })); await ready; return p;
}
export async function createBrowserPool(n, data, workerUrl, extra = {}) {
  const ws = [];
  for (let i = 0; i < n; i++) {
    const w = new Worker(workerUrl, { type: "module" });
    const wr = { post: m => w.postMessage(m), terminate: () => w.terminate(), onmessage: null };
    w.onmessage = e => wr.onmessage && wr.onmessage(e.data);
    ws.push(wr);
  }
  const p = new PoolRunner(ws); const ready = p.ready(); ws.forEach(w => w.post({ type: "init", data, ...extra })); await ready; return p;
}
