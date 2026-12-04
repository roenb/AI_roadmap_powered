"""Download a small ONNX model for the chip ranker into engine/static/models/<key>/ (self-hosted, so
browsers never contact a model hub), write SHA-256 checksums into the manifest, then run the
evaluation gate. The ranker is only switched on if the model beats the popularity prior.

  python engine/tools/fetch_ranker_model.py smollm2-135m           # q8 (default): ~137 MB, browser default
  python engine/tools/fetch_ranker_model.py qwen2.5-0.5b           # q8: ~512 MB, server CPU default
  python engine/tools/fetch_ranker_model.py qwen3-0.6b             # q8: ~618 MB
  python engine/tools/fetch_ranker_model.py llama-3.2-1b           # q8: ~1.24 GB, the stretch option

q8 (int8 weights) is the right choice for CPU and for the browser's WASM backend; q4f16/fp16 only pay
off with WebGPU. Sizes are from the Hugging Face file listings (December 2026).
  python engine/tools/fetch_ranker_model.py --list

Needs internet access to huggingface.co (or set HF_ENDPOINT to an internal mirror) and, for gated
repositories, HF_TOKEN. Uses only the standard library for downloading.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import urllib.request
from pathlib import Path

ENGINE = Path(__file__).resolve().parents[1]
DEST = ENGINE / "static" / "models"
HUB = os.environ.get("HF_ENDPOINT", "https://huggingface.co").rstrip("/")
MODELS = {
    # key: (repository, chat template, note)
    "smollm2-135m": ("HuggingFaceTB/SmolLM2-135M-Instruct", "chatml", "smallest; fastest CPU/WASM option"),
    "smollm2-360m": ("HuggingFaceTB/SmolLM2-360M-Instruct", "chatml", "small; used by the Smart WebAssistant extension"),
    "qwen2.5-0.5b": ("onnx-community/Qwen2.5-0.5B-Instruct", "chatml", "recommended default"),
    "qwen3-0.6b": ("onnx-community/Qwen3-0.6B-ONNX", "chatml", "newer Qwen; reasoning-style chat template"),
    "llama-3.2-1b": ("onnx-community/Llama-3.2-1B-Instruct", "llama3", "stretch: best quality, ~0.8-1.2 GB at q4"),
}
TEXT_FILES = ["config.json", "generation_config.json", "tokenizer.json", "tokenizer_config.json", "special_tokens_map.json"]
DTYPE_FILES = {"fp32": "model.onnx", "fp16": "model_fp16.onnx", "q8": "model_quantized.onnx", "int8": "model_int8.onnx",
               "q4": "model_q4.onnx", "q4f16": "model_q4f16.onnx", "bnb4": "model_bnb4.onnx"}


def _get(url: str) -> urllib.request.Request:
    h = {"User-Agent": "deploysmart-fetch/1"}
    if os.environ.get("HF_TOKEN"):
        h["Authorization"] = f"Bearer {os.environ['HF_TOKEN']}"
    return urllib.request.Request(url, headers=h)


def tree(repo: str) -> list[str]:
    with urllib.request.urlopen(_get(f"{HUB}/api/models/{repo}/tree/main?recursive=true"), timeout=60) as r:
        return [x["path"] for x in json.load(r) if x.get("type") == "file"]


def download(repo: str, path: str, out: Path) -> str:
    out.parent.mkdir(parents=True, exist_ok=True)
    h = hashlib.sha256()
    tmp = out.with_suffix(out.suffix + ".part")
    with urllib.request.urlopen(_get(f"{HUB}/{repo}/resolve/main/{path}"), timeout=600) as r, open(tmp, "wb") as f:
        total = int(r.headers.get("Content-Length") or 0)
        done = 0
        while chunk := r.read(1 << 20):
            f.write(chunk)
            h.update(chunk)
            done += len(chunk)
            if total:
                print(f"\r  {path}: {done / 1e6:.1f}/{total / 1e6:.1f} MB", end="", flush=True)
    print()
    tmp.replace(out)
    return h.hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("key", nargs="?")
    ap.add_argument("--dtype", default="q8", choices=sorted(DTYPE_FILES))
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--no-gate", action="store_true")
    a = ap.parse_args()
    if a.list or not a.key:
        for k, (repo, tpl, note) in MODELS.items():
            print(f"{k:14} {repo:45} {note}")
        return 0
    repo, tpl, _ = MODELS[a.key]
    files = tree(repo)
    want = DTYPE_FILES[a.dtype]
    onnx = [p for p in files if p.startswith("onnx/") and (p == f"onnx/{want}" or p.startswith(f"onnx/{want}_data"))]
    if f"onnx/{want}" not in onnx:
        avail = sorted(p for p in files if p.startswith("onnx/") and p.endswith(".onnx"))
        print(f"{repo} has no onnx/{want}; available: {avail}")
        return 2
    d = DEST / a.key
    sums = {}
    for p in [x for x in TEXT_FILES if x in files] + onnx:
        sums[p] = download(repo, p, d / p)
    man_p = DEST / "manifest.json"
    man = json.loads(man_p.read_text(encoding="utf-8")) if man_p.is_file() else {"schema": "deploysmart.models/1", "models": []}
    man["models"] = [m for m in man["models"] if m["id"] != a.key]
    man["models"].insert(0, {"id": a.key, "repo": repo, "dtype": a.dtype, "template": tpl,
                             "external_data": any("_data" in p for p in onnx),
                             "bytes": sum((d / p).stat().st_size for p in sums), "sha256": sums})
    man_p.write_text(json.dumps(man, indent=1), encoding="utf-8")
    print(f"saved {a.key} ({a.dtype}) to {d}")
    if not a.no_gate:
        sys.path.insert(0, str(ENGINE.parent))
        os.environ["DS_SUITE_RANKER_MODEL"] = a.key
        from engine.suite import ranker
        r = ranker.evaluate(d)
        print(f"gate: model NDCG@5 {r['model_ndcg']} vs prior {r['prior_ndcg']} -> {'PASSED' if r['passed'] else 'NOT PASSED (ranker stays off)'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
