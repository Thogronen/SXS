// Thin loader for the Rust WASM build (rust/src/wasm.rs). Works in Node and in a browser / worker.
export async function loadWasm(wasmBytesOrUrl) {
  let bytes = wasmBytesOrUrl;
  if (typeof wasmBytesOrUrl === "string" || wasmBytesOrUrl instanceof URL) bytes = await (await fetch(wasmBytesOrUrl)).arrayBuffer();
  const { instance } = await WebAssembly.instantiate(bytes, {});
  const x = instance.exports; let stageNames = [];
  const put = (arr, Type) => { const p = x.sxs_alloc(arr.length * Type.BYTES_PER_ELEMENT); new Type(x.memory.buffer, p, arr.length).set(arr); return p; };
  return {
    init(data) {
      stageNames = Object.keys(data.stages);
      const b = new TextEncoder().encode(JSON.stringify(data)); const p = x.sxs_alloc(b.length); new Uint8Array(x.memory.buffer, p, b.length).set(b);
      x.sxs_init(p, b.length); x.sxs_free(p, b.length);
    },
    runJobs(jobs) {       // jobs: [{o:[4], c:[4], st:name, seed, turns}] -> Float64Array of damage
      const n = jobs.length, a = new Int32Array(n * 11);
      jobs.forEach((j, i) => { a.set(j.o, i * 11); a.set(j.c, i * 11 + 4); a[i * 11 + 8] = stageNames.indexOf(j.st); a[i * 11 + 9] = j.seed; a[i * 11 + 10] = j.turns; });
      const pj = put(a, Int32Array), po = x.sxs_alloc(n * 8);
      x.sxs_run_jobs(pj, n, po);
      const out = Float64Array.from(new Float64Array(x.memory.buffer, po, n));
      x.sxs_free(pj, a.byteLength); x.sxs_free(po, n * 8); return out;
    },
    recommend(mode, seed) {   // whole search inside WASM, single thread
      const len = x.sxs_recommend(["quick", "fast", "thorough", "exact"].indexOf(mode), seed);
      return JSON.parse(new TextDecoder().decode(new Uint8Array(x.memory.buffer, x.sxs_result_ptr(), len)));
    },
  };
}
