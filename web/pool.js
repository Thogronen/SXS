// Runs valuations in background workers and keeps the results. No page code besides Worker and Blob.
//   key = "island|class|mode";  results[key] = { g: { id: [value at 0..6 stars] }, sets: { id: [steps, value] } }

/** Body of a worker: the library (engine + compute.js, as source text) is put in front of it. */
export function workerMain(V = Valuer) {
  let valuer, ready = Promise.resolve();
  onmessage = (e) => {
    const m = e.data;
    if (m.init) { ready = Promise.resolve(V.create ? V.create(m.init) : new V(m.init.game, m.init.rules, m.init.page, m.init.sheet)).then(v => { valuer = v; }, err => postMessage({ error: String(err && err.message || err) })); return; }
    ready = ready.then(() => run(m)).catch(err => postMessage({ error: String(err && err.message || err) }));
  };
  function run(m) {
    const t = m.task, c = valuer.context(t.island, t.cls, t.mode), out = [];
    if (t.type === "gains") for (const [id, s] of t.items) out.push([id, s, valuer.relicGain(c, id, s)]);
    else for (const set of valuer.page.sets) out.push([set.id, valuer.setGain(c, set)]);
    postMessage({ task: t, out });
  }
}

export class Pool {
  /** source: library text to build a worker from (single-file page), or a function returning a new worker. */
  constructor(source, init, onResult, onError) {
    const url = typeof source === "function" ? null
      : URL.createObjectURL(new Blob([source, "\n;(", workerMain.toString(), ")();"], { type: "text/javascript" }));
    const size = Math.max(1, Math.min(8, (navigator.hardwareConcurrency || 4) - 1));
    this.queue = [];
    this.idle = [];
    this.results = {};
    this.asked = new Set();
    this.workers = Array.from({ length: size }, () => {
      const w = url ? new Worker(url) : source();
      w.postMessage({ init });
      w.onmessage = (e) => { if (e.data.error) return onError(e.data.error); this.store(e.data); this.idle.push(w); this.pump(); onResult(); };
      w.onerror = (e) => onError(e.message);
      this.idle.push(w);
      return w;
    });
    if (url) URL.revokeObjectURL(url);
  }

  entry(key) { return this.results[key] ??= { g: {}, sets: null }; }

  store({ task, out }) {
    const e = this.entry(task.key);
    if (task.type === "sets") e.sets = Object.fromEntries(out);
    else for (const [id, s, v] of out) (e.g[id] ??= [])[s] = v;
  }

  /** Ask for tasks, most wanted first; anything already asked for moves forward with them. */
  want(tasks) {
    const front = [];
    for (const t of tasks) {
      if (!this.asked.has(t.name)) { this.asked.add(t.name); front.push(t); continue; }
      const i = this.queue.findIndex(q => q.name === t.name);
      if (i >= 0) front.push(...this.queue.splice(i, 1));
    }
    this.queue.unshift(...front);
    this.pump();
  }

  pump() {
    while (this.idle.length && this.queue.length) this.idle.pop().postMessage({ task: this.queue.shift() });
  }

  stop() { this.workers.forEach(w => w.terminate()); }
}
