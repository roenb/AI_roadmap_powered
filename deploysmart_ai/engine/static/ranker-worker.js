/* DeploySmart on-device chip ranker (module Web Worker).
 *
 * Runs a small ONNX language model with transformers.js entirely in this worker, so the page's main
 * thread never blocks. One forward pass per request, no text generation: the score of each candidate is
 * the next-token logit of its label letter. The worker can only ever return a permutation of the ids it
 * was given, and the prompt is built from server-normalised enums and catalogue names - never from text
 * the person typed - so there is nothing for a prompt injection to grab.
 *
 * Everything is same-origin: library and WASM from /static/vendor/transformers/, weights from
 * /static/models/<id>/. Remote model hubs are disabled.
 */
import * as T from "./vendor/transformers/transformers.min.js";

const SYSTEM = "Rank software for a company profile. Answer with one letter.";
const LETTERS = Array.from({ length: 20 }, (_, i) => String.fromCharCode(65 + i));
let tokenizer = null, model = null, letterIds = null, modelId = null, template = "chatml";

T.env.allowRemoteModels = false;
T.env.allowLocalModels = true;
T.env.localModelPath = new URL("./models/", self.location.href).href;
T.env.useBrowserCache = true;                       // weights are cached by the browser after the first load
T.env.backends.onnx.wasm.wasmPaths = new URL("./vendor/transformers/", self.location.href).href;
T.env.backends.onnx.wasm.numThreads = 1;            // deterministic and no SharedArrayBuffer requirement
T.env.backends.onnx.wasm.proxy = false;

/** Must stay identical to engine/suite/ranker.py prompt_messages()+render(). */
export function buildPrompt(p, groupLabelEn, names, tpl = "chatml") {
  const lines = [`Company size: ${p.size_band}`, `Industry: ${p.industry}`, `Region: ${p.region}`,
    `AI role: ${p.ai_role}`, `Data residency: ${p.residency}`, `Category: ${groupLabelEn}`, "Options:",
    ...names.map((n, i) => `${LETTERS[i]}. ${n}`), "Which option is this company most likely to use?"];
  const msgs = [{ role: "system", content: SYSTEM }, { role: "user", content: lines.join("\n") }];
  if (tpl === "llama3")
    return "<|begin_of_text|>" + msgs.map(m => `<|start_header_id|>${m.role}<|end_header_id|>\n\n${m.content}<|eot_id|>`).join("")
      + "<|start_header_id|>assistant<|end_header_id|>\n\n";
  return msgs.map(m => `<|im_start|>${m.role}\n${m.content}<|im_end|>\n`).join("") + "<|im_start|>assistant\n";
}

async function init({ id, dtype, tpl, externalData }) {
  template = tpl || "chatml";
  if (model && modelId === id) return;
  const progress = (e) => { if (e.status === "progress") self.postMessage({ type: "progress", file: e.file, loaded: e.loaded, total: e.total }); };
  tokenizer = await T.AutoTokenizer.from_pretrained(id, { progress_callback: progress });
  model = await T.AutoModelForCausalLM.from_pretrained(id, { dtype: dtype || "fp32", device: "wasm",
    use_external_data_format: !!externalData, progress_callback: progress });
  letterIds = LETTERS.map(L => { const ids = tokenizer.encode(L, { add_special_tokens: false }); return ids.length === 1 ? ids[0] : -1; });
  modelId = id;
}

async function rank({ reqId, profile, group, groupLabelEn, chips }) {
  const t0 = performance.now();
  const head = chips.slice(0, 20), tail = chips.slice(20);
  const text = buildPrompt(profile, groupLabelEn, head.map(c => c.name), template);
  const enc = tokenizer(text, { add_special_tokens: false });
  const out = await model({ input_ids: enc.input_ids, attention_mask: enc.attention_mask });
  const [, seq, vocab] = out.logits.dims;
  const last = out.logits.data.subarray((seq - 1) * vocab, seq * vocab);
  const scores = head.map((_, i) => (letterIds[i] >= 0 ? last[letterIds[i]] : -Infinity));
  const order = head.map((_, i) => i).sort((a, b) => (scores[b] - scores[a]) || (a - b));
  self.postMessage({ type: "ranked", reqId, group, order: [...order.map(i => head[i].id), ...tail.map(c => c.id)],
    scores: order.map(i => scores[i]), ms: Math.round(performance.now() - t0), prompt_chars: text.length });
}

self.onmessage = async ({ data }) => {
  try {
    if (data.type === "init") { await init(data); self.postMessage({ type: "ready", id: modelId }); }
    else if (data.type === "rank") await rank(data);
    else if (data.type === "prompt") self.postMessage({ type: "prompt", text: buildPrompt(data.profile, data.groupLabelEn, data.names, data.tpl || template) });
  } catch (e) {
    self.postMessage({ type: "error", reqId: data.reqId, error: String(e && e.message || e) });
  }
};
