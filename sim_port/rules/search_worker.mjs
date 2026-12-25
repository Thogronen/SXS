// One worker of the search pool: owns a WASM instance of the rules engine and runs raw fight jobs. Works as a Node worker_threads worker and as a browser module Web Worker.
// messages in:  {t:"init", module, sim, rules} -> {t:"ready"};  {t:"run", id, jobs: Int32Array (11 ints per job)} -> {t:"done", id, out: Float64Array (6 per job)}
import { loadRulesWasm } from "./wasm_rules.mjs";
const nodeWT = typeof self === "undefined" || typeof self.postMessage !== "function" ? await import("node:worker_threads") : null;
const send = (m, tr) => nodeWT ? nodeWT.parentPort.postMessage(m, tr) : self.postMessage(m, tr);
const listen = f => nodeWT ? nodeWT.parentPort.on("message", f) : (self.onmessage = e => f(e.data));
let W = null;
listen(async m => {
  try {
    if (m.t === "init") { W = await loadRulesWasm(m.module); W.init(m.sim, m.rules); send({ t: "ready" }); }
    else if (m.t === "run") { const out = W.runRaw(m.jobs); send({ t: "done", id: m.id, out, kill: out.kill }, [out.buffer, out.kill.buffer]); }
  } catch (e) { send({ t: "error", id: m.id, message: String(e && e.stack || e) }); }
});
