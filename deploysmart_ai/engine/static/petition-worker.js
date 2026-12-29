/* On-device helper of the petition wizard (module worker). Loaded only after the visitor allows it and only when the admin
   switched it on. The text stays in this worker; the only network requests are the same-origin runtime and model files. */
import * as ort from "./vendor/ort/ort.wasm.min.mjs";
let session = null, DIM = 0;
const enc = new TextEncoder();
const fnv = s => { let h = 0x811c9dc5; for (const b of enc.encode(s)) h = Math.imul(h ^ b, 0x01000193) >>> 0; return h; };
/** Must stay identical to features() in engine/petition/model/train.py. */
export function features(text, dim) {
  const v = new Float32Array(dim);
  for (const w of text.toLowerCase().match(/[a-z0-9äöüß]+/g) || []) {
    const p = `<${w}>`, grams = [p];
    for (const n of [3, 4, 5]) for (let i = 0; i + n <= p.length; i++) grams.push(p.slice(i, i + n));
    for (const g of grams) v[fnv(g) % dim] += 1;
  }
  let n = 0; for (let i = 0; i < dim; i++) { v[i] = Math.log1p(v[i]); n += v[i] * v[i]; }
  n = Math.sqrt(n); if (n) for (let i = 0; i < dim; i++) v[i] /= n;
  return v;
}
self.onmessage = async ({ data }) => {
  try {
    if (data.type === "init") {
      ort.env.wasm.wasmPaths = new URL("./vendor/ort/", self.location.href).href; ort.env.wasm.numThreads = 1; DIM = data.dim;
      session = await ort.InferenceSession.create(new URL("./models/petition-helper/model.onnx", self.location.href).href, { executionProviders: ["wasm"] });
      self.postMessage({ type: "ready" });
    } else if (data.type === "suggest") {
      const out = await session.run({ x: new ort.Tensor("float32", features(data.text, DIM), [1, DIM]) });
      self.postMessage({ type: "scores", scores: [...out.y.data] });
    }
  } catch (e) { self.postMessage({ type: "error", error: String(e && e.message || e) }); }
};
