// Fight worker: runs in a Node worker_thread or a browser Web Worker (module worker). Same code in both.
import { buildModel, runFight } from "./engine.mjs";
let M = null;
function handle(msg, reply) {
  if (msg.type === "init") { M = buildModel(msg.data); reply({ type: "ready" }); }
  else if (msg.type === "run") {
    const out = new Array(msg.jobs.length);
    for (let i = 0; i < msg.jobs.length; i++) { const j = msg.jobs[i]; out[i] = runFight(M, j.o, j.c, j.st, j.seed, j.turns)[0]; }
    reply({ type: "done", id: msg.id, out });
  }
}
if (typeof process !== "undefined" && process.versions && process.versions.node) {
  const { parentPort } = await import("node:worker_threads");
  parentPort.on("message", m => handle(m, r => parentPort.postMessage(r)));
} else {
  self.onmessage = e => handle(e.data, r => self.postMessage(r));
}
