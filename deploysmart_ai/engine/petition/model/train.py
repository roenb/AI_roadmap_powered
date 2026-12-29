"""Train and gate the petition helper: python engine/petition/model/train.py
Text -> hashed character 3-5-grams and words (the same hashing is in static/petition-worker.js) -> one linear layer -> a score per
wizard point. It cannot write text. gate.json is written with passed=false unless it beats keyword matching on heldout.json,
and the server offers the model only when passed is true and the checksum matches."""
import hashlib
import itertools
import json
import math
import random
import re
from pathlib import Path

import numpy as np
import onnx
import onnxruntime
from onnx import TensorProto, helper

HERE = Path(__file__).parent
OUT = HERE.parents[1] / "static" / "models" / "petition-helper"
DIM, SEED = 4096, 7


def fnv(s: str) -> int:
    h = 0x811C9DC5
    for b in s.encode():
        h = ((h ^ b) * 0x01000193) & 0xFFFFFFFF
    return h


def features(text: str) -> np.ndarray:
    v = np.zeros(DIM, np.float32)
    for w in re.findall(r"[a-z0-9äöüß]+", text.lower()):
        p = f"<{w}>"
        for g in [p] + [p[i:i + n] for n in (3, 4, 5) for i in range(len(p) - n + 1)]:
            v[fnv(g) % DIM] += 1
    v = np.log1p(v)
    n = math.sqrt(float((v * v).sum()))
    return v / n if n else v


def f1(pred, gold):
    tp = sum(len(set(p) & set(g)) for p, g in zip(pred, gold))
    a, b = sum(map(len, pred)), sum(map(len, gold))
    return 2 * tp / (a + b) if a + b else 0.0


def main():
    rnd, nr = random.Random(SEED), np.random.default_rng(SEED)
    data = json.loads((HERE / "train_data.json").read_text())
    labels = list(data)
    rows = [(t, [i]) for i, l in enumerate(labels) for t in itertools.chain(*data[l].values())]
    singles = list(rows)
    for _ in range(1500):                                                            # two wishes in one sentence
        (a, x), (b, y) = rnd.sample(singles, 2)
        if x != y:
            rows.append((f"{a} {rnd.choice(['and', 'und', ',', '.'])} {b}", x + y))
    noise = ["hello there", "what a nice day", "i like football", "guten morgen", "das wetter ist schön", "ich esse gern nudeln", "the train was late",
             "wir fahren in den urlaub", "my dog is brown", "good coffee", "ein neues fahrrad", "the film was long"]
    rows += [(t, []) for t in noise * 12]
    X = np.stack([features(t) for t, _ in rows])
    Y = np.zeros((len(rows), len(labels)), np.float32)
    for i, (_, y) in enumerate(rows):
        Y[i, y] = 1
    W, b = np.zeros((DIM, len(labels))), np.full(len(labels), -1.5)
    mW, vW, mb, vb = np.zeros_like(W), np.zeros_like(W), np.zeros_like(b), np.zeros_like(b)
    for t in range(1, 1501):
        ix = nr.integers(0, len(rows), 128)
        P = 1 / (1 + np.exp(-(X[ix] @ W + b)))
        g = (P - Y[ix]) * np.where(Y[ix] > 0, 3.0, 1.0) / 128
        gW, gb = X[ix].T @ g + 2e-5 * W, g.sum(0)
        for p, gr, m, v in ((W, gW, mW, vW), (b, gb, mb, vb)):
            m[:] = .9 * m + .1 * gr
            v[:] = .999 * v + .001 * gr * gr
            p -= .05 * (m / (1 - .9 ** t)) / (np.sqrt(v / (1 - .999 ** t)) + 1e-8)
    # threshold from the training phrases left out one label-language block at a time would need refits; a fixed 0.5 is used instead
    thr = 0.5
    g = helper.make_graph([helper.make_node("Gemm", ["x", "W", "b"], ["z"]), helper.make_node("Sigmoid", ["z"], ["y"])], "petition_helper",
                          [helper.make_tensor_value_info("x", TensorProto.FLOAT, [1, DIM])], [helper.make_tensor_value_info("y", TensorProto.FLOAT, [1, len(labels)])],
                          [helper.make_tensor("W", TensorProto.FLOAT, W.shape, W.astype(np.float32).tobytes(), raw=True),
                           helper.make_tensor("b", TensorProto.FLOAT, b.shape, b.astype(np.float32).tobytes(), raw=True)])
    m = helper.make_model(g, opset_imports=[helper.make_opsetid("", 13)], producer_name="iaiso-petition")
    m.ir_version = 8
    onnx.checker.check_model(m)
    OUT.mkdir(parents=True, exist_ok=True)
    onnx.save(m, OUT / "model.onnx")
    ses = onnxruntime.InferenceSession(str(OUT / "model.onnx"), providers=["CPUExecutionProvider"])
    held = json.loads((HERE / "heldout.json").read_text())
    gold = [y for _, y in held]
    scores = [ses.run(None, {"x": features(t)[None]})[0][0] for t, _ in held]
    pred = [[labels[i] for i in np.argsort(-s)[:3] if s[i] >= thr] for s in scores]
    # baseline: a point matches when the sentence contains one of its distinctive training words
    count: dict = {}
    for l in labels:
        for w in {w for t in itertools.chain(*data[l].values()) for w in re.findall(r"[a-zäöüß]{4,}", t)}:
            count.setdefault(w, set()).add(l)
    kw = {w: next(iter(s)) for w, s in count.items() if len(s) == 1}
    base = [sorted({kw[w] for w in re.findall(r"[a-zäöüß]{4,}", t.lower()) if w in kw})[:3] for t, _ in held]
    top1 = lambda P: sum(bool(p and p[0] in g) for p, g in zip(P, gold) if g) / sum(map(bool, gold))   # noqa: E731
    r = {"schema": "iaiso.petition.gate/1", "labels": labels, "dim": DIM, "threshold": thr, "heldout": len(held), "model_f1": round(f1(pred, gold), 4),
         "keyword_f1": round(f1(base, gold), 4), "model_first_suggestion_right": round(top1(pred), 4), "keyword_first_suggestion_right": round(top1(base), 4),
         "sha256": hashlib.sha256((OUT / "model.onnx").read_bytes()).hexdigest(), "bytes": (OUT / "model.onnx").stat().st_size,
         "note": "training and held-out sentences were both written by Claude, so real visitors will differ"}
    r["passed"] = r["model_f1"] > r["keyword_f1"] and r["model_f1"] >= .6
    (OUT / "gate.json").write_text(json.dumps(r, indent=1))
    print(json.dumps(r, indent=1))
    for (t, y), p in zip(held, pred):
        if set(p) != set(y):
            print("  miss:", t[:70], "| want", y, "| got", p)


if __name__ == "__main__":
    main()
