"""Model routing and the governed advisory council.

Every model call in this product goes through sprintcouncil (IAIso governance, hash-chained run log).
Route selection:
  * lan     - an OpenAI-compatible server on your network (LM Studio, llama.cpp/llama-server, Ollama, vLLM)
  * cloud   - OpenAI (or any OpenAI-compatible cloud) or Anthropic
  * offline - no model: the deterministic analysis stands alone and the report says so
`auto` tries LAN first, then cloud (only if the customer allowed their data to leave your network, checked
through sf-smartroute trust gating), then offline. The chosen route and the reason are recorded per report.
"""
from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field

from sprintcouncil import GovernanceConfig, run_council, verify
from sprintcouncil.backends import AnthropicBackend, LLMReply, OpenAICompatibleBackend, estimate_tokens

from .config import Settings

THINK = re.compile(r"<think>.*?</think>", re.S)
HARMONY = re.compile(r"<\|channel\|>\s*\w+\s*<\|message\|>|<\|start\|>assistant|<\|end\|>|<\|return\|>")
_NO_PROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))


# --------------------------------------------------------------------------------------- backends
class LanBackend(OpenAICompatibleBackend):
    """OpenAI-compatible backend tuned for local reasoning models (gpt-oss & co).

    * never goes through an HTTP proxy (LAN addresses must be reached directly)
    * raises max_tokens to a floor, because reasoning tokens count against it
    * sends reasoning effort, retries once with double budget when the reply is empty with finish=length
    * strips <think> blocks and harmony channel markers from the answer
    """

    name = "lan"

    def __init__(self, base_url: str, *, min_max_tokens: int = 4096, reasoning: str = "low", **kw):
        super().__init__(base_url, **kw)
        self.min_max_tokens = min_max_tokens
        self.reasoning = reasoning

    def _post(self, url: str, body: dict, headers: dict) -> tuple:
        data = json.dumps(body).encode("utf-8")
        last = ""
        for attempt in range(self.retries + 1):
            req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json", **headers},
                                         method="POST")
            t0 = time.perf_counter()
            try:
                with _NO_PROXY.open(req, timeout=self.timeout) as r:  # noqa: S310 - configured LAN URL
                    return json.loads(r.read().decode("utf-8")), (time.perf_counter() - t0) * 1000, ""
            except urllib.error.HTTPError as e:
                last = f"http_{e.code}"
                if e.code in (400, 401, 403, 404):
                    break
            except (urllib.error.URLError, TimeoutError, OSError, ValueError) as e:
                last = f"{type(e).__name__}: {str(e)[:120]}"
            time.sleep(min(8, 0.5 * (2 ** attempt)))
        return None, 0.0, last or "request_failed"

    def chat(self, system, user, *, model="", json_mode=False, temperature=0.7, max_tokens=900, call_id="") -> LLMReply:
        model = model or self.diverge_model
        budget = max(int(max_tokens or 0), self.min_max_tokens)
        sys_msg = (f"Reasoning: {self.reasoning}\n" + system) if self.reasoning else system
        headers = {"Authorization": f"Bearer {self._key()}"} if self._key() else {}
        url = self.base_url + ("/chat/completions" if self.base_url.endswith("/v1") else "/v1/chat/completions")
        total_ms = 0.0
        for attempt in range(2):
            body = {"model": model, "temperature": temperature, "max_tokens": budget,
                    "messages": [{"role": "system", "content": sys_msg}, {"role": "user", "content": user}]}
            if self.reasoning:
                body["reasoning_effort"] = self.reasoning
            if json_mode:
                body["response_format"] = {"type": "json_object"}
            payload, ms, err = self._post(url, body, headers)
            if err and (json_mode or self.reasoning):       # some servers reject response_format / reasoning_effort
                body.pop("response_format", None)
                body.pop("reasoning_effort", None)
                payload, ms, err = self._post(url, body, headers)
            total_ms += ms
            if err or not payload:
                return LLMReply(text="", model=model, error=err or "empty_payload", latency_ms=total_ms)
            try:
                choice = payload["choices"][0]
                text = choice["message"].get("content") or ""
            except (KeyError, IndexError, TypeError):
                return LLMReply(text="", model=model, error="bad_response_shape", latency_ms=total_ms)
            text = HARMONY.sub("", THINK.sub("", text)).strip()
            if text or choice.get("finish_reason") != "length" or attempt == 1:
                u = payload.get("usage") or {}
                return LLMReply(text=text, model=payload.get("model", model), latency_ms=total_ms,
                                error="" if text else "empty_reply",
                                prompt_tokens=int(u.get("prompt_tokens") or estimate_tokens(system + user)),
                                completion_tokens=int(u.get("completion_tokens") or estimate_tokens(text)),
                                raw_meta={"finish_reason": choice.get("finish_reason"), "budget": budget})
            budget *= 2
        return LLMReply(text="", model=model, error="length_no_content", latency_ms=total_ms)


def lan_backend(s: Settings) -> LanBackend:
    return LanBackend(s.lan_base_url, api_key_env=s.lan_api_key_env, diverge_model=s.lan_model,
                      converge_model=s.lan_model, timeout=s.call_timeout_s, retries=1,
                      min_max_tokens=s.lan_min_max_tokens, reasoning=s.lan_reasoning)


def cloud_backend(s: Settings):
    if s.cloud_provider == "anthropic":
        return AnthropicBackend(base_url=s.cloud_base_url or "https://api.anthropic.com",
                                api_key_env=s.cloud_api_key_env or "ANTHROPIC_API_KEY",
                                diverge_model=s.cloud_model, converge_model=s.cloud_model, timeout=s.call_timeout_s)
    return OpenAICompatibleBackend(s.cloud_base_url or "https://api.openai.com/v1", api_key_env=s.cloud_api_key_env,
                                   diverge_model=s.cloud_model, converge_model=s.cloud_model,
                                   timeout=s.call_timeout_s, retries=2)


# --------------------------------------------------------------------------------------- health + routing
def probe_lan(s: Settings, timeout: float = 4.0) -> dict:
    import os
    url = s.lan_base_url.rstrip("/") + "/models"
    headers = {}
    key = os.environ.get(s.lan_api_key_env, "")
    if key:
        headers["Authorization"] = f"Bearer {key}"
    t0 = time.perf_counter()
    try:
        with _NO_PROXY.open(urllib.request.Request(url, headers=headers), timeout=timeout) as r:  # noqa: S310
            data = json.loads(r.read().decode("utf-8") or "{}")
        ids = [m.get("id") for m in data.get("data", []) if isinstance(m, dict)]
        return {"ok": True, "url": url, "models": ids[:20], "model_listed": s.lan_model in ids,
                "latency_ms": round((time.perf_counter() - t0) * 1000)}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "url": url, "error": f"{type(e).__name__}: {str(e)[:160]}"}


def cloud_status(s: Settings) -> dict:
    import os
    return {"ok": bool(os.environ.get(s.cloud_api_key_env)), "provider": s.cloud_provider, "model": s.cloud_model,
            "detail": "API key present" if os.environ.get(s.cloud_api_key_env) else f"{s.cloud_api_key_env} not set"}


def trust_gate(residency: str) -> dict:
    """sf-smartroute: which model agents are cleared to see this customer's data."""
    from sf_smartroute.core import route
    from sf_smartroute.models import Agent
    allow = ("read", "network") if residency == "local_only" else ("read", "network", "egress")
    risk = {"read": 0.0, "network": 0.1, "egress": 0.2}
    decisions = route([Agent("lan-model", ["read", "network"]), Agent("cloud-model", ["read", "network", "egress"])],
                      allowlist=allow, risk=risk, min_score=0.5)
    return {d.agent: {"allowed": d.allowed, "reason": d.reason} for d in decisions}


def plan_route(s: Settings, residency: str) -> dict:
    gate = trust_gate(residency)
    want = s.route
    lan = probe_lan(s) if want in ("auto", "lan") else {"ok": False, "error": "not requested"}
    cloud = cloud_status(s) if want in ("auto", "cloud") else {"ok": False, "detail": "not requested"}
    cloud_allowed = gate["cloud-model"]["allowed"]
    if want == "offline":
        return {"route": "offline", "reason": "DS_MODEL_ROUTE=offline", "gate": gate, "lan": lan, "cloud": cloud}
    if want in ("auto", "lan") and lan.get("ok"):
        return {"route": "lan", "reason": f"LAN model reachable ({lan.get('latency_ms')} ms)", "gate": gate,
                "lan": lan, "cloud": cloud}
    if want in ("auto", "cloud"):
        if not cloud_allowed:
            return {"route": "offline", "gate": gate, "lan": lan, "cloud": cloud,
                    "reason": "customer requires on-premises processing and the LAN model is unreachable; cloud blocked by trust gate"}
        if cloud.get("ok"):
            why = "DS_MODEL_ROUTE=cloud" if want == "cloud" else f"LAN unreachable ({lan.get('error', '')[:60]}); cloud allowed"
            return {"route": "cloud", "reason": why, "gate": gate, "lan": lan, "cloud": cloud}
    return {"route": "offline", "gate": gate, "lan": lan, "cloud": cloud,
            "reason": "no model reachable: " + "; ".join(x for x in (lan.get("error", ""), cloud.get("detail", "")) if x)}


# --------------------------------------------------------------------------------------- the council
def readiness_domain(depth: str) -> dict:
    stake = [
        {"name": "AI Strategy Partner", "role": "strategy",
         "lens": "business objectives, sponsorship, portfolio, value at stake",
         "produces": "the 2-3 business outcomes AI should serve first and why, using the scores given"},
        {"name": "Data & Platform Architect", "role": "architecture",
         "lens": "data foundations, platforms, integration, private vs cloud model hosting",
         "produces": "the minimum technical foundation and the order to build it in"},
        {"name": "Risk & Compliance Lead", "role": "compliance",
         "lens": "AI policy, EU AI Act risk class, data protection, auditability",
         "produces": "the controls that must exist before scaling, and the top risks"},
        {"name": "Value & Finance Analyst", "role": "finance",
         "lens": "investment, cost of AI (local vs cloud), measurable KPIs",
         "produces": "how value will be measured and a sensible first-year investment shape"},
        {"name": "Change & Talent Lead", "role": "people",
         "lens": "skills, adoption, communication, operating model",
         "produces": "the people and adoption actions that make the roadmap stick"},
    ]
    steps = [
        {"id": "diagnose", "title": "Diagnose - what the scores and data really say"},
        {"id": "prioritise", "title": "Prioritise - the few moves that unlock the most"},
        {"id": "roadmap", "title": "Roadmap - first 90 days and the 18-month path"},
    ]
    if depth != "full":
        stake = [stake[0], stake[1], stake[2]]
        steps = [steps[0], steps[2]]
    return {"name": "ai_readiness", "label": "AI readiness advisory council", "stakeholders": stake,
            "steps": steps, "required_outputs": ["executive summary", "top risks", "90-day plan"]}


def build_brief(profile: dict, result: dict, files: list, lang: str = "en") -> dict:
    from . import i18n
    language = i18n.bundle(lang)["meta"]["council"]
    company = profile.get("company") or "the customer"
    dims = "\n".join(f"- {d['name']}: {d['score']}/100 ({d['level']})" for d in result["dimensions"])
    gaps = "\n".join(f"- [{f['dimension_name']}] {f['question']} (answer {f['answer']}/4)" for f in result["findings"][:12]) or "- none"
    strengths = "\n".join(f"- [{s['dimension_name']}] {s['question']}" for s in result["strengths"][:8]) or "- none recorded"
    context = (f"Company: {company}. Industry: {profile.get('industry') or 'not given'}. "
               f"Size: {profile.get('size') or 'not given'} employees. Region: {profile.get('region') or 'not given'}.\n"
               f"Data residency: {'data must stay on-premises' if profile.get('data_residency') == 'local_only' else 'cloud processing allowed'}.\n"
               f"Stated goals: {profile.get('goals') or 'not given'}\n\n"
               f"Overall readiness: {result['overall']}/100 - {result['level']['name']}.\n"
               f"Dimension scores:\n{dims}\n\nGaps (answers 0-1 of 4):\n{gaps}\n\nStrengths (3-4 of 4):\n{strengths}\n")
    attachments = {f["name"]: f.get("excerpt", "")[:1500] for f in files if f.get("parsed")}
    return {
        "title": f"AI readiness review for {company}",
        "problem": (f"Assess how ready {company} is to adopt AI and agree the few moves that unlock the most value "
                    f"safely in the next 90 days and 18 months."),
        "context": context,
        "audience": f"the leadership team of {company}",
        "constraints": ["base every claim on the scores, answers and data provided - do not invent numbers or facts",
                        "plain business language, no jargon",
                        "respect the stated data-residency requirement",
                        f"write every answer in {language}; keep the labelled field names exactly as instructed"],
        "required_outputs": ["executive summary", "top risks", "90-day plan"],
        "keywords": [d["name"] for d in sorted(result["dimensions"], key=lambda d: d["score"])[:2]],
        "attachments": attachments,
    }


@dataclass
class CouncilOutcome:
    ran: bool
    route: str
    model: str = ""
    quality: dict = field(default_factory=dict)
    governance: dict = field(default_factory=dict)
    usage: dict = field(default_factory=dict)
    sections: list = field(default_factory=list)     # [{step, title, summary, detail, next_steps, open_issues}]
    decisions: list = field(default_factory=list)
    open_questions: list = field(default_factory=list)
    run_id: str = ""
    run_dir: str = ""
    chain: dict = field(default_factory=dict)
    prompt_lint: dict = field(default_factory=dict)
    error: str = ""

    def to_dict(self) -> dict:
        return dict(self.__dict__)


def _clean(text: str, limit: int = 1400) -> str:
    t = HARMONY.sub("", THINK.sub("", text or "")).strip()
    t = re.sub(r"^#+\s*", "", t, flags=re.M)
    return t[:limit].rstrip()


def lint_brief(brief: dict) -> dict:
    try:
        from sf_smartprompt.core import lint
        text = (f"You are an AI readiness advisory council. Analyze the brief and write a markdown executive "
                f"summary, a list of risks and a 90-day plan for {brief['audience']}; concise.\n{brief['problem']}")
        sc = lint(text)
        return {"score": getattr(sc, "clarity", getattr(sc, "score", None)), "defects": [d.rule for d in sc.defects]}
    except Exception as e:  # noqa: BLE001
        return {"error": str(e)[:120]}


def run_readiness_council(s: Settings, route_plan: dict, brief: dict, on_event=None) -> CouncilOutcome:
    route = route_plan["route"]
    if route == "offline":
        return CouncilOutcome(ran=False, route="offline", error=route_plan.get("reason", ""))
    backend = lan_backend(s) if route == "lan" else cloud_backend(s)
    gov = GovernanceConfig(enabled=True, max_total_calls=s.council_max_calls)
    out = CouncilOutcome(ran=False, route=route, model=getattr(backend, "diverge_model", ""), prompt_lint=lint_brief(brief))
    try:
        res = run_council(brief, domain=readiness_domain(s.council_depth), backend=backend,
                          out_dir=str(s.data_dir / "councils"), governance=gov, parallel=max(1, s.council_parallel),
                          on_event=on_event, capture_python_logs=False)
    except Exception as e:  # noqa: BLE001 - a failed council must never block the report
        out.error = f"{type(e).__name__}: {str(e)[:300]}"
        return out
    out.run_id, out.run_dir = res.run_id, res.run_dir
    out.quality, out.governance, out.usage = res.quality, res.governance, res.usage
    try:
        out.chain = verify(res.run_dir)
    except Exception as e:  # noqa: BLE001
        out.chain = {"ok": False, "problems": [str(e)[:200]]}
    titles = {st["id"]: st["title"] for st in res.steps}
    last = {}
    for rnd in res.rounds:
        rd = rnd if isinstance(rnd, dict) else rnd.__dict__
        last[rd["step_id"]] = rd
    for sid, rd in last.items():
        j = rd.get("juror") or {}
        if j.get("synthesis_status") == "offline":
            continue
        views = [v for v in rd.get("views", []) if (v.get("source") if isinstance(v, dict) else "") == "llm"]
        out.sections.append({
            "step": sid, "title": titles.get(sid, sid),
            "summary": _clean(j.get("merge_summary", ""), 900),
            "detail": _clean(j.get("spec_delta", ""), 1600),
            "next_steps": [_clean(x, 300) for x in (j.get("next_steps") or [])][:6],
            "open_issues": [_clean(x, 300) for x in (j.get("open_issues") or [])][:5],
            "voices": [{"who": v.get("stakeholder"), "said": _clean(v.get("contribution", ""), 500)}
                       for v in views if v.get("contribution")][:5],
        })
    out.decisions = [(_clean(d.get("text") or d.get("decision") or json.dumps(d), 300) if isinstance(d, dict) else _clean(str(d), 300))
                     for d in (res.decisions or [])][:8]
    out.open_questions = [(_clean(q.get("text") or q.get("question") or "", 300) if isinstance(q, dict) else _clean(str(q), 300))
                          for q in (res.open_questions or [])][:8]
    grade = (res.quality or {}).get("grade", "")
    out.ran = bool(out.sections) and grade != "offline"
    if not out.ran:
        out.error = out.error or f"council produced no model-written synthesis (quality {grade or 'unknown'})"
    return out

