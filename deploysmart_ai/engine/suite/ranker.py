"""Optional small-model chip ranker (CPU, ONNX). Deterministic and injection-proof by construction.

* Input: structured profile enums + catalogue names of the chips the rules already allow. No free text
  the person typed ever reaches the model, so there is nothing to jailbreak.
* One forward pass, no generation: the score of each candidate is the next-token logit of its label
  letter (A..T). Output is therefore always a permutation of the allowed chips.
* Single-threaded ONNX Runtime with fixed graph optimisation -> identical scores run to run.
* OFF unless the evaluation gate (`evaluate`) shows it beats the deterministic popularity prior on the
  labelled set in ranker_eval.json. Any failure falls back to the prior order.

Settings (environment / engine/.env):
  DS_SUITE_RANKER        off | server | browser | both   (default off)
  DS_SUITE_RANKER_MODEL  model folder name under engine/static/models/ (default: first in models/manifest.json)
  DS_SUITE_RANKER_FORCE  1 = serve the model even if it did not pass the gate (for demos/tests only)
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import threading
from functools import lru_cache
from pathlib import Path

from . import catalog, chips

ENGINE = Path(__file__).resolve().parents[1]
STATIC_MODELS = ENGINE / "static" / "models"     # one copy serves both tiers (browser fetches it same-origin)
MODELS = STATIC_MODELS
LETTERS = [chr(65 + i) for i in range(20)]
SYSTEM = "Rank software for a company profile. Answer with one letter."
_LOCK = threading.Lock()


def setting() -> str:
    v = os.environ.get("DS_SUITE_RANKER", "off").strip().lower()
    return v if v in ("off", "server", "browser", "both") else "off"


def manifest() -> dict:
    p = MODELS / "manifest.json"
    if p.is_file():
        return json.loads(p.read_text(encoding="utf-8")) | {"_base": str(MODELS)}
    return {"models": [], "_base": str(MODELS)}


def model_dir() -> Path | None:
    m = manifest()
    want = os.environ.get("DS_SUITE_RANKER_MODEL", "").strip()
    for e in m.get("models", []):
        if not want or e["id"] == want:
            d = Path(m["_base"]) / e["id"]
            if (d / "onnx").is_dir() and (d / "tokenizer.json").is_file():
                return d
    return None


def gate_report(d: Path | None = None) -> dict:
    d = d or model_dir()
    p = (d / "gate.json") if d else None
    return json.loads(p.read_text(encoding="utf-8")) if p and p.is_file() else {"passed": False, "reason": "not evaluated"}


def public_config() -> dict:
    """What the browser needs to decide whether to offer the on-device ranker."""
    mode, d = setting(), model_dir()
    gate = gate_report(d)
    allowed = mode in ("browser", "both") and d is not None and (gate.get("passed") or os.environ.get("DS_SUITE_RANKER_FORCE") == "1")
    if allowed:
        try:
            verify(d)
        except IntegrityError:
            allowed = False
    entry = next((e for e in manifest().get("models", []) if d and e["id"] == d.name), {})
    return {"mode": mode, "browser": bool(allowed),
            "model": {"id": d.name, "url": f"/static/models/{d.name}/", "bytes": entry.get("bytes"),
                      "dtype": entry.get("dtype", "fp32"), "template": entry.get("template", "chatml"),
                      "external_data": bool(entry.get("external_data"))} if allowed else None,
            "verified": bool(allowed and gate.get("passed")),
            "gate": {k: gate.get(k) for k in ("passed", "prior_ndcg", "model_ndcg", "cases")},
            "system": SYSTEM, "letters": LETTERS}


# ----------------------------------------------------------------------------------------- prompt
def prompt_messages(profile: dict, group: str, names: list[str]) -> list[dict]:
    """Identical in Python and in ranker-worker.js (tests compare them)."""
    lines = [f"Company size: {profile['size_band']}", f"Industry: {profile['industry']}", f"Region: {profile['region']}",
             f"AI role: {profile['ai_role']}", f"Data residency: {profile['residency']}",
             f"Category: {catalog()['groups'][group]}", "Options:"]
    lines += [f"{LETTERS[i]}. {n}" for i, n in enumerate(names)]
    lines.append("Which option is this company most likely to use?")
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": "\n".join(lines)}]


def render(messages: list[dict], template: str = "chatml") -> str:
    """ChatML (Qwen2.5, Qwen3, SmolLM2) or Llama 3 header format. Mirrored in ranker-worker.js."""
    if template == "llama3":
        return "<|begin_of_text|>" + "".join(f"<|start_header_id|>{m['role']}<|end_header_id|>\n\n{m['content']}<|eot_id|>"
                                             for m in messages) + "<|start_header_id|>assistant<|end_header_id|>\n\n"
    return "".join(f"<|im_start|>{m['role']}\n{m['content']}<|im_end|>\n" for m in messages) + "<|im_start|>assistant\n"


def template_for(d: Path | None) -> str:
    entry = next((e for e in manifest().get("models", []) if d and e["id"] == d.name), {})
    return entry.get("template", "chatml")


# ----------------------------------------------------------------------------------------- model
class _Model:
    def __init__(self, d: Path):
        import numpy as np
        import onnxruntime as ort
        from tokenizers import Tokenizer
        self.np = np
        self.dir = d
        self.tok = Tokenizer.from_file(str(d / "tokenizer.json"))
        cfg = json.loads((d / "config.json").read_text(encoding="utf-8"))
        so = ort.SessionOptions()
        so.intra_op_num_threads = 1
        so.inter_op_num_threads = 1
        so.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_BASIC
        so.log_severity_level = 3
        onnx = sorted((d / "onnx").glob("*.onnx"))
        pref = [p for p in onnx if p.stem in ("model_quantized", "model_q8", "model_int8")] or \
               [p for p in onnx if p.stem == "model"] or onnx
        self.path = pref[0]
        verify(d)                                   # refuse tampered weights or tokenizer (LLM03, CWE-494)
        self.sess = ort.InferenceSession(str(self.path), so, providers=["CPUExecutionProvider"])
        self.inputs = {i.name: i for i in self.sess.get_inputs()}
        self.kv_heads = cfg.get("num_key_value_heads", cfg.get("num_attention_heads", 1))
        self.head_dim = cfg.get("head_dim") or cfg["hidden_size"] // cfg["num_attention_heads"]
        self.letter_ids = []
        for L in LETTERS:
            ids = self.tok.encode(L, add_special_tokens=False).ids
            self.letter_ids.append(ids[0] if len(ids) == 1 else -1)
        self.sha = hashlib.sha256(self.path.read_bytes()).hexdigest()[:16]

    def letter_logits(self, text: str, n: int) -> list[float]:
        np = self.np
        ids = self.tok.encode(text, add_special_tokens=False).ids
        x = np.asarray([ids], dtype=np.int64)
        feeds = {"input_ids": x}
        if "attention_mask" in self.inputs:
            feeds["attention_mask"] = np.ones_like(x)
        if "position_ids" in self.inputs:
            feeds["position_ids"] = np.arange(x.shape[1], dtype=np.int64)[None, :]
        for name, inp in self.inputs.items():
            if name.startswith("past_key_values"):
                dt = np.float16 if "float16" in inp.type else np.float32
                feeds[name] = np.zeros((1, self.kv_heads, 0, self.head_dim), dtype=dt)
        logits = self.sess.run(["logits"], feeds)[0][0, -1]
        return [float(logits[i]) if i >= 0 else -math.inf for i in self.letter_ids[:n]]


class IntegrityError(RuntimeError):
    pass


def verify(d: Path) -> None:
    """Every file listed in the manifest must match its SHA-256; unlisted model files are refused too."""
    entry = next((e for e in manifest().get("models", []) if e["id"] == d.name), None)
    if not entry or not entry.get("sha256"):
        raise IntegrityError(f"{d.name}: no checksums in manifest")
    for rel, want in entry["sha256"].items():
        if rel == "gate.json":
            continue
        f = d / rel
        if not f.is_file() or hashlib.sha256(f.read_bytes()).hexdigest() != want:
            raise IntegrityError(f"{d.name}: {rel} does not match the manifest")
    for f in (d / "onnx").glob("*"):
        if f.relative_to(d).as_posix() not in entry["sha256"]:
            raise IntegrityError(f"{d.name}: unlisted file {f.name}")


@lru_cache(maxsize=2)
def _load(d: str) -> _Model:
    return _Model(Path(d))


def available() -> bool:
    try:
        import onnxruntime  # noqa: F401
        import tokenizers  # noqa: F401
    except ImportError:
        return False
    return model_dir() is not None


# ----------------------------------------------------------------------------------------- ranking
def model_order(group: str, profile: dict, d: Path | None = None) -> tuple[list[str], list[float], str]:
    """Model ranking of the allowed chips for `group` (first 20 by prior); tail keeps prior order."""
    allowed = chips(group, profile)
    head, tail = allowed[:20], allowed[20:]
    m = _load(str(d or model_dir()))
    with _LOCK:
        text = render(prompt_messages(profile, group, [c["name"] for c in head]), template_for(m.dir))
        scores = m.letter_logits(text, len(head))
    order = sorted(range(len(head)), key=lambda i: (-scores[i], i))   # ties -> prior order
    return [head[i]["id"] for i in order] + [c["id"] for c in tail], [scores[i] for i in order], m.sha


@lru_cache(maxsize=4096)
def _cached_order(group: str, key: str, d: str) -> tuple:
    """Inputs are enums + group, so the space is small: caching bounds CPU use (LLM10) and pins results."""
    from . import normalize_profile
    ids, scores, sha = model_order(group, normalize_profile(json.loads(key)), Path(d))
    return tuple(ids), sha


def rank(group: str, profile: dict) -> dict:
    allowed = chips(group, profile)
    prior_ids = [c["id"] for c in allowed]
    base = {"group": group, "order": prior_ids, "source": "prior", "allowed": len(prior_ids)}
    mode = setting()
    if mode not in ("server", "both"):
        return base | {"reason": "ranker off"}
    d = model_dir()
    gate = gate_report(d)
    if not d or not (gate.get("passed") or os.environ.get("DS_SUITE_RANKER_FORCE") == "1"):
        return base | {"reason": "model missing or did not beat the prior on the labelled set"}
    key = json.dumps({k: profile[k] for k in ("size_band", "industry", "region", "ai_role", "residency")}, sort_keys=True)
    try:
        ids, sha = _cached_order(group, key, str(d))
        ids = list(ids)
    except IntegrityError:
        return base | {"reason": "integrity: model files do not match the manifest"}
    except Exception as e:  # noqa: BLE001 - the form must never depend on the model
        return base | {"reason": f"ranker error: {type(e).__name__}"}
    assert sorted(ids) == sorted(prior_ids), "ranker must return a permutation of allowed chips"
    return {"group": group, "order": ids, "source": f"model:{d.name}@{sha}", "allowed": len(ids)}


# ----------------------------------------------------------------------------------------- evaluation gate
def _ndcg(order: list[str], relevant: list[str], k: int = 5) -> float:
    rel = set(relevant)
    dcg = sum(1 / math.log2(i + 2) for i, x in enumerate(order[:k]) if x in rel)
    ideal = sum(1 / math.log2(i + 2) for i in range(min(k, len(rel))))
    return dcg / ideal if ideal else 0.0


def evaluate(d: Path | None = None, write: bool = True) -> dict:
    """Compare model vs prior on the labelled set. The model passes only if strictly better (gate G4)."""
    from . import normalize_profile
    d = d or model_dir()
    cases = json.loads((Path(__file__).parent / "ranker_eval.json").read_text(encoding="utf-8"))["cases"]
    pri, mod, rows = [], [], []
    for c in cases:
        p = normalize_profile(c["profile"])
        prior_ids = [x["id"] for x in chips(c["group"], p)]
        rel = [r for r in c["relevant"] if r in prior_ids]
        a = _ndcg(prior_ids, rel)
        b = _ndcg(model_order(c["group"], p, d)[0], rel) if d else 0.0
        pri.append(a)
        mod.append(b)
        rows.append({"id": c["id"], "prior": round(a, 4), "model": round(b, 4)})
    out = {"model": d.name if d else None, "cases": len(cases), "prior_ndcg": round(sum(pri) / len(pri), 4),
           "model_ndcg": round(sum(mod) / len(mod), 4), "rows": rows}
    out["passed"] = bool(d) and out["model_ndcg"] > out["prior_ndcg"]
    if write and d:
        (d / "gate.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    return out


if __name__ == "__main__":
    import sys
    r = evaluate(Path(sys.argv[1]) if len(sys.argv) > 1 else None)
    print(json.dumps({k: v for k, v in r.items() if k != "rows"}, indent=1))
