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
    """Client for your own OpenAI-style chat endpoint on the LAN.

    Default request shape (DS_LAN_CONTENT_FORMAT=parts, DS_LAN_SYSTEM_MODE=merge):

        {"model": "gpt-oss",
         "messages": [{"role": "user", "content": [{"type": "text", "text": "<instructions>\n\n<input>"}]}],
         "max_tokens": 1024, "temperature": 0.7}

    * content as a list of text parts (or a plain string with DS_LAN_CONTENT_FORMAT=string)
    * the council's instructions merged into the single user message (or a separate system message with
      DS_LAN_SYSTEM_MODE=system)
    * response_format / reasoning_effort are sent only when configured (DS_LAN_JSON_MODE, DS_LAN_REASONING)
    * replies are read from choices[0].message.content as a string or as a list of parts
    * never goes through an HTTP proxy; <think> blocks and harmony channel markers are stripped
    """

    name = "lan"

    def __init__(self, base_url: str, *, min_max_tokens: int = 1024, reasoning: str = "", max_tokens_fixed: int = 0,
                 content_format: str = "parts", system_mode: str = "merge", json_mode: bool = False, **kw):
        super().__init__(base_url, **kw)
        self.min_max_tokens = min_max_tokens
        self.reasoning = reasoning
        self.max_tokens_fixed = max_tokens_fixed
        self.content_format = content_format
        self.system_mode = system_mode
        self.json_mode = json_mode

    # ----------------------------------------------------------------- wire format
    def chat_url(self) -> str:
        b = self.base_url.rstrip("/")
        if b.endswith("/chat/completions"):
            return b
        return b + ("/chat/completions" if b.endswith("/v1") else "/v1/chat/completions")

    def _content(self, text: str):
        return [{"type": "text", "text": text}] if self.content_format == "parts" else text

    def build_body(self, system: str, user: str, *, model: str, temperature: float, max_tokens: int,
                   json_mode: bool) -> dict:
        instr = (f"Reasoning: {self.reasoning}\n" if self.reasoning else "") + (system or "")
        if self.system_mode == "system" and instr.strip():
            messages = [{"role": "system", "content": self._content(instr)},
                        {"role": "user", "content": self._content(user)}]
        else:
            merged = f"{instr.strip()}\n\n{user}" if instr.strip() else user
            messages = [{"role": "user", "content": self._content(merged)}]
        body = {"model": model, "messages": messages, "max_tokens": int(max_tokens), "temperature": temperature}
        if self.reasoning:
            body["reasoning_effort"] = self.reasoning
        if json_mode and self.json_mode:
            body["response_format"] = {"type": "json_object"}
        return body

    @staticmethod
    def reply_text(payload: dict) -> tuple[str, str]:
        """(text, finish_reason) from an OpenAI-style reply; content may be a string or a list of parts."""
        choice = payload["choices"][0]
        msg = choice.get("message") or {}
        content = msg.get("content")
        if content is None and "text" in choice:                      # legacy completions shape
            content = choice["text"]
        if isinstance(content, list):
            content = "".join(p.get("text", "") if isinstance(p, dict) else str(p) for p in content
                              if not isinstance(p, dict) or p.get("type", "text") in ("text", "output_text"))
        return HARMONY.sub("", THINK.sub("", content or "")).strip(), choice.get("finish_reason") or ""

    # ----------------------------------------------------------------- transport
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
                try:
                    detail = e.read().decode("utf-8", "replace")[:200]
                except Exception:  # noqa: BLE001
                    detail = ""
                last = f"http_{e.code}" + (f": {detail}" if detail else "")
                if e.code in (400, 401, 403, 404, 422):
                    break
            except (urllib.error.URLError, TimeoutError, OSError, ValueError) as e:
                last = f"{type(e).__name__}: {str(e)[:120]}"
            time.sleep(min(8, 0.5 * (2 ** attempt)))
        return None, 0.0, last or "request_failed"

    def chat(self, system, user, *, model="", json_mode=False, temperature=0.7, max_tokens=900, call_id="") -> LLMReply:
        model = model or self.diverge_model
        budget = self.max_tokens_fixed or max(int(max_tokens or 0), self.min_max_tokens)
        headers = {"Authorization": f"Bearer {self._key()}"} if self._key() else {}
        url = self.chat_url()
        total_ms = 0.0
        attempts = 1 if self.max_tokens_fixed else 2
        for attempt in range(attempts):
            body = self.build_body(system, user, model=model, temperature=temperature, max_tokens=budget,
                                   json_mode=json_mode)
            payload, ms, err = self._post(url, body, headers)
            if err and ("response_format" in body or "reasoning_effort" in body):  # strict servers reject extras
                body.pop("response_format", None)
                body.pop("reasoning_effort", None)
                payload, ms, err = self._post(url, body, headers)
            total_ms += ms
            if err or not payload:
                return LLMReply(text="", model=model, error=err or "empty_payload", latency_ms=total_ms)
            try:
                text, finish = self.reply_text(payload)
            except (KeyError, IndexError, TypeError, AttributeError):
                return LLMReply(text="", model=model, error="bad_response_shape", latency_ms=total_ms)
            if text or finish != "length" or attempt == attempts - 1:
                u = payload.get("usage") or {}
                return LLMReply(text=text, model=payload.get("model", model), latency_ms=total_ms,
                                error="" if text else ("length_no_content" if finish == "length" else "empty_reply"),
                                prompt_tokens=int(u.get("prompt_tokens") or estimate_tokens(system + user)),
                                completion_tokens=int(u.get("completion_tokens") or estimate_tokens(text)),
                                raw_meta={"finish_reason": finish, "budget": budget})
            budget *= 2
        return LLMReply(text="", model=model, error="length_no_content", latency_ms=total_ms)


def lan_backend(s: Settings) -> LanBackend:
    return LanBackend(s.lan_base_url, api_key_env=s.lan_api_key_env, diverge_model=s.lan_model,
                      converge_model=s.lan_model, timeout=s.call_timeout_s, retries=1,
                      min_max_tokens=s.lan_min_max_tokens, reasoning=s.lan_reasoning, max_tokens_fixed=s.lan_max_tokens,
                      content_format=s.lan_content_format, system_mode=s.lan_system_mode, json_mode=s.lan_json_mode)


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
    """Is the LAN model reachable?  auto: GET /models, and if the server has no such route, a 1-word chat
    request in the configured wire format.  models | chat force one method."""
    import os
    headers = {}
    key = os.environ.get(s.lan_api_key_env, "")
    if key:
        headers["Authorization"] = f"Bearer {key}"
    t0 = time.perf_counter()
    first_err = ""
    if s.lan_health in ("auto", "models"):
        base = s.lan_base_url.rstrip("/")
        base = base[: -len("/chat/completions")] if base.endswith("/chat/completions") else base
        url = base + "/models"
        try:
            with _NO_PROXY.open(urllib.request.Request(url, headers=headers), timeout=timeout) as r:  # noqa: S310
                data = json.loads(r.read().decode("utf-8") or "{}")
            ids = [m.get("id") for m in data.get("data", []) if isinstance(m, dict)]
            return {"ok": True, "url": url, "method": "models", "models": ids[:20], "model_listed": s.lan_model in ids,
                    "latency_ms": round((time.perf_counter() - t0) * 1000)}
        except Exception as e:  # noqa: BLE001
            first_err = f"{type(e).__name__}: {str(e)[:160]}"
            if s.lan_health == "models":
                return {"ok": False, "url": url, "method": "models", "error": first_err}
    b = lan_backend(s)
    b.timeout, b.retries = max(timeout, 20.0), 0
    reply = b.chat("", "Reply with the single word: ok", max_tokens=16, temperature=0)
    ok = not reply.error or reply.error in ("empty_reply", "length_no_content")   # it answered HTTP 200
    out = {"ok": ok, "url": b.chat_url(), "method": "chat", "models": [s.lan_model],
           "latency_ms": round((time.perf_counter() - t0) * 1000), "reply": reply.text[:40]}
    if not ok:
        out["error"] = reply.error + (f" (GET /models: {first_err})" if first_err else "")
    return out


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
    i5 = result.get("iaiso5") or {}
    if i5.get("layers"):
        from .suite import iaiso5 as _i5
        en = _i5.localise("en", i5)
        rows = "\n".join(f"- {x['id']} {x['name']}: {x['status'].replace('_', ' ')}"
                         + (f" ({x['score']:.0f}/100)" if x["score"] is not None else "") for x in en["layers"] + en["invariants"])
        context += (f"\nIAIso Framework v5.0 mapping (deterministic, from the answers; a preview framework, not a certification):\n"
                    f"{rows}\n")
    attachments = {f["name"]: f.get("excerpt", "")[:1500] for f in files if f.get("parsed")}
    if result.get("assessment"):
        return _suite_brief(profile, result, attachments, company, language, context)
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


def _suite_brief(profile: dict, result: dict, attachments: dict, company: str, language: str, context: str) -> dict:
    sp = result.get("profile") or {}
    title = result.get("assessment_title", "AI assessment")
    # Only catalogue names reach the model. Names the person typed are withheld (indirect prompt injection, LLM01).
    known = [x["name"] for x in result.get("tools", []) if not x.get("custom")][:20]
    typed = sum(1 for x in result.get("tools", []) if x.get("custom"))
    tools = (", ".join(known) or "none from the catalogue") + (f" (+{typed} typed entries withheld)" if typed else "")
    std = "\n".join(f"- {s['name']}: {s['gaps']} gap(s), {s['partial']} partial, {s['in_place']} in place"
                    for s in result.get("standards", []) if s["controls"])
    risks = "\n".join(f"- {r['title']} ({r['severity']})" for r in result.get("risks", [])) or "- none triggered"
    context = (context.replace(f"Overall readiness: {result['overall']}", f"Overall {title}: {result['overall']}")
               + f"\nSize band: {sp.get('size_band')}; AI role: {sp.get('ai_role')}; residency: {sp.get('residency')}.\n"
               f"Tools in use: {tools}\nStandards coverage:\n{std}\nRule-based risks:\n{risks}\n")
    return {
        "title": f"{title} review for {company}",
        "problem": (f"Interpret the {title} results for {company} and agree the few moves that close the most "
                    f"important gaps in the next 90 days and 18 months, proportionate to a company of this size."),
        "context": context,
        "audience": f"the leadership team of {company}",
        "constraints": ["base every claim on the scores, answers, tools and data provided - do not invent numbers or facts",
                        "recommend only tools and measures proportionate to the company's size band and budget",
                        "this is not legal advice; refer to standards by name and clause only as given",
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

