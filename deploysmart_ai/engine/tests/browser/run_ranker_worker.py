"""Browser tier of the ranker: loads the vendored transformers.js + ONNX model in a real Chrome worker.

Checks: (1) loads same-origin only, (2) deterministic, (3) output is a permutation of the given chips,
(4) prompt and letter scores match the Python CPU tier, (5) main thread has no long task > 50 ms while
the model loads and ranks (gate G5).
Run: BASE=http://127.0.0.1:8097 python3 engine/tests/browser/run_ranker_worker.py  (engine started with
DS_SUITE_RANKER=both DS_SUITE_RANKER_FORCE=1)
"""
import json
import os
import sys
import urllib.request

from playwright.sync_api import sync_playwright

BASE = os.environ.get("BASE", "http://127.0.0.1:8097")
CHROME = os.environ.get("CHROME", "/usr/bin/google-chrome")


def post(path, body):
    r = urllib.request.Request(BASE + path, json.dumps(body).encode(), {"content-type": "application/json"})
    return json.loads(urllib.request.urlopen(r).read())


def main():
    plan = post("/api/suite/security/plan", {"profile": {"employees": 4, "industry": "Professional services"}})
    grp = next(g for g in plan["tool_groups"] if g["id"] == "ai_assistants")
    profile = plan["profile"]
    server = post("/api/suite/rank", {"group": "ai_assistants", "profile": profile})
    results = {"server_order": server["order"], "server_source": server["source"]}
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
        page = b.new_page()
        external = []
        page.on("request", lambda r: external.append(r.url) if not r.url.startswith(BASE) and not r.url.startswith("data:") else None)
        page.goto(BASE + "/")
        page.evaluate("""() => { window.__long = []; new PerformanceObserver(l => l.getEntries().forEach(e => window.__long.push(e.duration)))
                          .observe({ type: 'longtask', buffered: true }); }""")
        page.wait_for_timeout(300)
        page.evaluate("() => { window.__long = []; }")
        out = page.evaluate("""async ([profile, grp]) => {
          const w = new Worker('/static/ranker-worker.js', { type: 'module' });
          const ask = (msg, want) => new Promise((res, rej) => { w.onmessage = ({data}) => { if (data.type === want) res(data); else if (data.type === 'error') rej(data.error); }; w.postMessage(msg); });
          const t0 = performance.now();
          await ask({ type: 'init', id: 'tiny-qwen2-ranker', dtype: 'fp32' }, 'ready');
          const load_ms = performance.now() - t0;
          const chips = grp.chips.map(c => ({ id: c.id, name: c.name }));
          const r1 = await ask({ type: 'rank', reqId: 1, profile, group: grp.id, groupLabelEn: grp.label_en, chips }, 'ranked');
          const r2 = await ask({ type: 'rank', reqId: 2, profile, group: grp.id, groupLabelEn: grp.label_en, chips }, 'ranked');
          const p = await ask({ type: 'prompt', profile, groupLabelEn: grp.label_en, names: chips.slice(0, 20).map(c => c.name) }, 'prompt');
          return { load_ms, r1, r2, prompt: p.text, ids: chips.map(c => c.id) };
        }""", [profile, grp])
        long_tasks = page.evaluate("() => window.__long")
        b.close()
    from engine.suite import normalize_profile, ranker
    py_prompt = ranker.render(ranker.prompt_messages(normalize_profile(profile), "ai_assistants", [c["name"] for c in grp["chips"][:20]]))
    py_order, py_scores, _ = ranker.model_order("ai_assistants", normalize_profile(profile))
    checks = {
        "same_origin_only": not external,
        "deterministic": out["r1"]["order"] == out["r2"]["order"] and out["r1"]["scores"] == out["r2"]["scores"],
        "permutation_of_allowed": sorted(out["r1"]["order"]) == sorted(out["ids"]),
        "prompt_parity_js_py": out["prompt"] == py_prompt,
        "order_parity_js_py": out["r1"]["order"] == py_order,
        "score_parity_max_abs": max(abs(a - b) for a, b in zip(out["r1"]["scores"], py_scores)),
        "server_matches_py": results["server_order"] == py_order,
        "no_main_thread_long_task_over_50ms": all(d <= 50 for d in long_tasks),
    }
    report = {"checks": checks, "load_ms": round(out["load_ms"]), "rank_ms": out["r1"]["ms"], "long_tasks_ms": long_tasks,
              "external_requests": external, "order": out["r1"]["order"]}
    print(json.dumps(report, indent=1))
    ok = all(v is True for k, v in checks.items() if k != "score_parity_max_abs") and checks["score_parity_max_abs"] < 1e-3
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
