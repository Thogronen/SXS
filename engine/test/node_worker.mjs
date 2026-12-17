// Node adapter for engine/searchpool.js serve(): used by bench_search.mjs only.
import { parentPort } from "node:worker_threads";
import { serve } from "../searchpool.js";
serve({ postMessage: (m) => parentPort.postMessage(m), set onmessage(f) { parentPort.on("message", (d) => f({ data: d })); } });
