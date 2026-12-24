// Same protocol as worker.mjs, but fights run in the Rust WASM module. Init message: {type:"init", data, wasm: url|bytes}
import { loadWasm } from "./wasm_runtime.mjs";
let W = null;
async function handle(msg, reply) {
  if (msg.type === "init") { W = await loadWasm(msg.wasm); W.init(msg.data); reply({ type: "ready" }); }
  else if (msg.type === "run") { reply({ type: "done", id: msg.id, out: Array.from(W.runJobs(msg.jobs)) }); }
}
if (typeof process !== "undefined" && process.versions && process.versions.node) {
  const { parentPort } = await import("node:worker_threads");
  parentPort.on("message", m => handle(m, r => parentPort.postMessage(r)));
} else { self.onmessage = e => handle(e.data, r => self.postMessage(r)); }
