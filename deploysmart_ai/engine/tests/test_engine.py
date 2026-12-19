"""Engine tests: scoring, i18n, routing + trust gate, security, PDF in every language, email/ICS, full pipeline.

Run:  python -m pytest engine/tests -q
No network and no model needed; a local SMTP sink and a scripted OpenAI-compatible server are started in-process.
"""
from __future__ import annotations

import json
import os
import socket
import threading
import time
from email import message_from_bytes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest


def _free_port() -> int:
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


@pytest.fixture(scope="session")
def env(tmp_path_factory):
    d = tmp_path_factory.mktemp("data")
    os.environ.update({"DS_DATA_DIR": str(d), "DS_MODEL_ROUTE": "offline", "DS_ADMIN_TOKEN": "test-admin-token",
                       "DS_MEETING_URL": "https://meet.example.com/x", "DS_SMTP_HOST": "", "DS_FULL_REPORT": "public", "DS_THEMES_ENABLED": "all"})
    os.environ.pop("OPENAI_API_KEY", None)
    from engine import config
    return config.get_settings(reload=True)


@pytest.fixture(scope="session")
def client(env):
    from fastapi.testclient import TestClient
    import importlib
    import engine.app as appmod
    importlib.reload(appmod)
    return TestClient(appmod.app)


ANS = {"s1": 2, "s2": 1, "s3": 0, "d1": 1, "d2": 0, "t1": 3, "t2": 0, "p1": 1, "g1": 0, "g2": 0, "g3": 1, "v1": 3, "v2": 1}


# --------------------------------------------------------------------------------------------- scoring
def test_scoring_bounds_and_structure():
    from engine import scoring
    zero = scoring.score({}, {})
    full = scoring.score({q["id"]: 4 for d in scoring.DIMENSIONS for q in d["questions"]}, {})
    assert zero.overall == 0 and zero.level["name"] == "Exploring" and zero.answered == 0
    assert full.overall == 100 and full.level["name"] == "Leading" and not full.findings and not full.recommendations
    r = scoring.score(ANS, {"industry": "Financial services", "data_residency": "local_only"})
    assert 0 < r.overall < 100
    assert len(r.roadmap) == 4 and all(len(p["items"]) <= 6 for p in r.roadmap)
    t2 = next(x for x in r.recommendations if x["id"] == "t2")
    assert t2["phase"] == 1 and t2.get("note_key") == "rec_note_t2"      # on-prem customers need private hosting first
    assert any(k["id"] == "nohost" for k in r.risks)
    assert any(n["key"] == "regulated" for n in r.notes)


def test_scoring_clamps_bad_input():
    from engine import scoring
    r = scoring.score({"s1": 99, "s2": -5, "s3": "x"}, {})
    s = next(d for d in r.dimensions if d["id"] == "strategy")
    assert s["score"] == round((4 + 0 + 0 + 0) / 16 * 100, 1)


# --------------------------------------------------------------------------------------------- i18n
def test_every_language_is_complete():
    from engine import i18n
    for lang, cov in i18n.coverage().items():
        assert cov["translated"] == cov["total"], f"{lang} missing {cov['missing']}"


def test_placeholders_survive_translation():
    import re
    from engine import i18n
    en = i18n.bundle("en")

    def walk(o, p=""):
        if isinstance(o, dict):
            for k, v in o.items():
                yield from walk(v, f"{p}.{k}" if p else k)
        elif isinstance(o, list):
            for i, v in enumerate(o):
                yield from walk(v, f"{p}[{i}]")
        else:
            yield p, str(o)

    en_ph = {k: set(re.findall(r"\{(\w+)\}", v)) for k, v in walk(en)}
    for lang in i18n.SUPPORTED[1:]:
        for k, v in walk(i18n.bundle(lang)):
            if k.startswith("meta."):
                continue
            assert set(re.findall(r"\{(\w+)\}", v)) == en_ph.get(k, set()), f"{lang}:{k}"


def test_result_localisation_keeps_numbers():
    from engine import i18n, scoring
    r = scoring.score(ANS, {"industry": "Financial services"}).to_dict()
    for lang in i18n.SUPPORTED:
        loc = i18n.result(lang, r)
        assert loc["overall"] == r["overall"]
        assert [d["score"] for d in loc["dimensions"]] == [d["score"] for d in r["dimensions"]]
        assert [x["id"] for x in loc["recommendations"]] == [x["id"] for x in r["recommendations"]]
    assert i18n.result("de", r)["level"]["name"] != r["level"]["name"]
    assert i18n.norm("zh-CN") == "zh" and i18n.norm("xx") == "en" and i18n.norm(None) == "en"


# --------------------------------------------------------------------------------------------- routing
class _FakeLLM(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        body = json.dumps({"data": [{"id": "gpt-oss-20b"}]}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        req = json.loads(self.rfile.read(n))
        c = req["messages"][0]["content"]
        sys_msg = c if isinstance(c, str) else "".join(x.get("text", "") for x in c)
        if req.get("response_format") or "JSON" in sys_msg:
            text = json.dumps({"merge_summary": "Start with governance and data ownership.", "resolved": ["policy first"],
                               "open_issues": ["who owns the data catalogue?"], "next_steps": ["publish an AI policy"],
                               "spec_delta": "Phase 1: policy, sponsor, data catalogue.", "loop_recommended": False})
        else:
            text = ("WHO: the leadership team\nWHAT: readiness\nWHERE: company\nWHEN: now\nWHY: value\nHOW: phased\n"
                    "DONE: scored\nMISSING: data owners\nDEVIL: too slow\nCONTRIBUTION: Fix governance before pilots.")
        body = json.dumps({"model": req.get("model"), "choices": [{"message": {"content": text}, "finish_reason": "stop"}],
                           "usage": {"prompt_tokens": 100, "completion_tokens": 60}}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body)


@pytest.fixture(scope="session")
def fake_llm():
    port = _free_port()
    srv = ThreadingHTTPServer(("127.0.0.1", port), _FakeLLM)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{port}/v1"
    srv.shutdown()


def test_route_fallbacks(env, fake_llm, monkeypatch):
    from engine import inference
    s = env
    monkeypatch.setattr(s, "route", "auto")
    monkeypatch.setattr(s, "lan_base_url", "http://127.0.0.1:9/v1")            # nothing listens there
    assert inference.plan_route(s, "cloud_ok")["route"] == "offline"             # no LAN, no key
    monkeypatch.setenv(s.cloud_api_key_env, "sk-test")
    assert inference.plan_route(s, "cloud_ok")["route"] == "cloud"               # LAN down -> cloud allowed
    p = inference.plan_route(s, "local_only")
    assert p["route"] == "offline" and "blocked" in p["reason"]                  # residency gate holds
    monkeypatch.setattr(s, "lan_base_url", fake_llm)
    assert inference.plan_route(s, "local_only")["route"] == "lan"
    assert inference.plan_route(s, "cloud_ok")["route"] == "lan"                 # LAN preferred


def test_lan_council_runs_governed(env, fake_llm, monkeypatch):
    from engine import inference, scoring
    monkeypatch.setattr(env, "route", "lan")
    monkeypatch.setattr(env, "lan_base_url", fake_llm)
    monkeypatch.setattr(env, "council_depth", "quick")
    r = scoring.score(ANS, {}).to_dict()
    out = inference.run_readiness_council(env, inference.plan_route(env, "cloud_ok"),
                                          inference.build_brief({"company": "Acme"}, r, [], lang="fr"))
    assert out.ran, out.error
    assert out.governance.get("engine", "").startswith("iaiso") and out.chain.get("ok")
    assert out.usage["calls"] > 0 and out.sections


# --------------------------------------------------------------------------------------------- PDF
@pytest.mark.parametrize("lang", ["en", "de", "fr", "es", "vi", "zh", "ar"])
def test_pdf_renders_in_every_language(tmp_path, lang):
    from pypdf import PdfReader
    from engine import report, scoring
    r = scoring.score(ANS, {"industry": "Financial services", "data_residency": "local_only"}).to_dict()
    council = {"ran": True, "route": "lan", "model": "gpt-oss-20b",
               "sections": [{"step": "diagnose", "title": "Diagnose", "summary": "Governance first.", "detail": "Phase 1.",
                             "next_steps": ["Publish a policy"], "open_issues": ["Owner?"],
                             "voices": [{"who": "AI Strategy Partner", "said": "Name a sponsor."}]}]}
    pdf = report.build_report(tmp_path / f"{lang}.pdf", profile={"company": "Acme", "name": "Eva"}, result=r,
                              council=council, files=[{"name": "a.csv", "type": "csv", "rows": 3, "columns": ["x"], "redactions": 1}],
                              meta={"ref": "T1", "brand": "DeploySmart AI", "call": {"display": "x", "minutes": 45, "url": "u"},
                                    "provenance": {"prov_route": "lan"}}, lang=lang)
    pages = PdfReader(str(pdf)).pages
    assert len(pages) >= 7
    text = "".join(p.extract_text() or "" for p in pages[:3])
    assert f"{r['overall']:.0f}" in text


# --------------------------------------------------------------------------------------------- email
def test_ics_and_message(env, tmp_path):
    from engine import mailer
    slot = mailer.available_slots(env)[0]["start_utc"]
    ics = mailer.build_ics(env, start_utc=slot, attendee_name="Eva", attendee_email="eva@example.com", company="Acme, Inc.",
                           lang="de")
    assert "METHOD:REQUEST" in ics and "ATTENDEE" in ics and "Acme\\, Inc." in ics and "KI-Readiness" in ics
    pdf = tmp_path / "r.pdf"
    pdf.write_bytes(b"%PDF-1.4\n%%EOF")
    msg = mailer.build_message(env, to_name="Eva Klein", to_email="eva@example.com", company="Acme", score=42, level="X",
                               pdf_path=pdf, call_display="d", ics=ics, quick_wins=["a"], report_url="u", lang="ar")
    raw = bytes(msg)
    parsed = message_from_bytes(raw)
    kinds = [p.get_content_type() for p in parsed.walk()]
    assert "application/pdf" in kinds and "text/calendar" in kinds and "text/html" in kinds
    html = msg.get_body(("html",)).get_content()
    assert 'dir="rtl"' in html and "مرحباً" in html


def test_smtp_delivery(env, tmp_path, monkeypatch):
    from aiosmtpd.controller import Controller
    from engine import mailer

    got = []

    class H:
        async def handle_DATA(self, server, session, envelope):
            got.append(envelope)
            return "250 OK"

    port = _free_port()
    ctl = Controller(H(), hostname="127.0.0.1", port=port)
    ctl.start()
    try:
        monkeypatch.setattr(env, "smtp_host", "127.0.0.1")
        monkeypatch.setattr(env, "smtp_port", port)
        monkeypatch.setattr(env, "smtp_security", "none")
        pdf = tmp_path / "r.pdf"
        pdf.write_bytes(b"%PDF-1.4\n%%EOF")
        msg = mailer.build_message(env, to_name="", to_email="eva@example.com", company="Acme", score=42, level="X",
                                   pdf_path=pdf, call_display="", ics=None, quick_wins=[], report_url="u", lang="es")
        out = mailer.deliver(env, msg, "T1")
        time.sleep(0.3)
        assert out["sent"] and out["gate"]["decision"] == "allow" and Path(out["outbox"]).is_file()
        assert got and got[0].rcpt_tos == ["eva@example.com"]
        assert "Hola:" in msg.get_body(("plain",)).get_content()
    finally:
        ctl.stop()


# --------------------------------------------------------------------------------------------- API + pipeline
def _submit(client, lang="en", **over):
    slots = client.get("/api/slots").json()["slots"]
    payload = {"profile": {"company": "Acme", "email": "eva@example.com", "name": "Eva", "lang": lang,
                           "industry": "Financial services"}, "answers": ANS, "call_start": slots[0]["start_utc"],
               "consent": True}
    payload.update(over)
    files = [("files", ("inv.csv", b"system,owner\nSAP,cfo@acme.com\n", "text/csv")),
             ("files", ("evil.exe", b"MZ", "application/octet-stream"))]
    return client.post("/api/assessments", data={"payload": json.dumps(payload)}, files=files)


def _wait(client, aid, tok):
    for _ in range(120):
        a = client.get(f"/api/assessments/{aid}", params={"t": tok}).json()
        if a["status"] in ("done", "failed", "review"):
            return a
        time.sleep(0.25)
    raise AssertionError("pipeline did not finish")


def test_end_to_end_offline(client):
    r = _submit(client, lang="vi")
    assert r.status_code == 200, r.text
    aid, tok = r.json()["id"], r.json()["token"]
    a = _wait(client, aid, tok)
    assert a["status"] == "done", a
    assert a["lang"] == "vi" and a["result"]["level"]["name"] in {"Khám phá", "Khởi đầu", "Đang phát triển"}
    assert a["files"][0]["redactions"] >= 1 and len(a["files"]) == 1          # .exe refused, CSV scrubbed
    pdf = client.get(f"/api/assessments/{aid}/report.pdf", params={"t": tok})
    assert pdf.status_code == 200 and pdf.content[:4] == b"%PDF"
    ev = client.get(f"/api/assessments/{aid}/events", params={"t": tok}).text
    msgs = [json.loads(line[6:])["message"] for line in ev.splitlines() if line.startswith("data: {\"id\"")]
    assert "event: end" in ev and "Đã nhận bài đánh giá" in msgs and "Hoàn tất" in msgs


def test_access_control(client):
    r = _submit(client)
    aid = r.json()["id"]
    assert client.get(f"/api/assessments/{aid}", params={"t": "nope"}).status_code == 404
    assert client.get(f"/api/assessments/{aid}/report.pdf").status_code == 404
    assert client.get("/api/admin/overview").status_code == 401
    assert client.get("/api/admin/overview", headers={"X-Admin-Token": "wrong"}).status_code == 401
    ok = client.get("/api/admin/overview", headers={"X-Admin-Token": "test-admin-token"})
    assert ok.status_code == 200 and "admin_token" not in json.dumps(ok.json()["settings"])


def test_validation(client):
    assert _submit(client, consent=False).status_code == 422
    assert _submit(client, profile={"company": "A", "email": "not-an-email"}).status_code == 422
    assert _submit(client, call_start="2020-01-01T00:00:00Z").status_code == 409


def test_slot_cannot_be_double_booked(client):
    slot = client.get("/api/slots").json()["slots"][0]["start_utc"]
    assert _submit(client, call_start=slot).status_code == 200
    assert slot not in {s["start_utc"] for s in client.get("/api/slots").json()["slots"]}
    assert _submit(client, call_start=slot).status_code == 409


def test_config_per_language(client):
    for lang in ("en", "de", "fr", "es", "vi", "zh", "ar"):
        c = client.get("/api/config", params={"lang": lang}).json()
        assert c["lang"] == lang and len(c["languages"]) == 7
        assert len(c["questionnaire"]["dimensions"]) == 6 and c["ui"]["nav_start"]
    assert client.get("/api/config", params={"lang": "ar"}).json()["dir"] == "rtl"


# --------------------------------------------------------------------------------------------- 1.4.0 roadmap add-on
def test_roadmap_addon_end_to_end(client):
    jr = {"journey_stage": "scale", "knows_solution": "no", "saas_spend": {"webflow_premium_site": 300, "evil": 1},
          "seats": "abc"}
    r = _submit(client, lang="ar", journey=jr, profile={"company": "Acme", "email": "eva@example.com", "name": "Eva",
                                                         "lang": "ar", "industry": "Financial services", "size": "50-249"})
    assert r.status_code == 200, r.text
    a = _wait(client, r.json()["id"], r.json()["token"])
    jp = a["result"]["journey_plan"]
    assert jp and jp["journey"]["self_declared"] == 5
    assert jp["journey"]["stage"] <= jp["journey"]["evidence_stage"] + 1              # self-declaration is capped
    assert jp["journey"]["disagreement"] and jp["journey"]["disagreement_text"]       # shown, in Arabic
    assert jp["labels"]["title"] == "موقعكم في رحلة الذكاء الاصطناعي"
    assert jp["solution"]["modules"] and jp["benchmark"]["available"] is False
    assert jp["savings"]["status"] == "no_selected_saas"                                # webflow not selected as a tool
    pdf = client.get(f"/api/assessments/{a['id']}/report.pdf", params={"t": r.json()["token"]})
    assert pdf.status_code == 200 and pdf.content[:4] == b"%PDF"


def test_integration_api_carries_roadmap_and_erases(client):
    r = _submit(client, journey={"journey_stage": "pilot"})
    aid, tok = r.json()["id"], r.json()["token"]
    _wait(client, aid, tok)
    assert client.get("/api/integration/assessments").status_code == 401
    assert client.get("/api/integration/assessments", headers={"X-Integration-Token": "wrong"}).status_code == 401
    h = {"X-Integration-Token": "test-admin-token"}
    ids = [x["id"] for x in client.get("/api/integration/assessments", headers=h, params={"status": "all"}).json()["items"]]
    assert aid in ids
    d = client.get(f"/api/integration/assessments/{aid}", headers=h).json()
    assert d["readiness"]["journey_plan"]["journey"]["self_declared"] == 3
    assert client.post(f"/api/integration/assessments/{aid}/ack", headers=h).json() == {"acked": aid}
    out = client.delete(f"/api/integration/assessments/{aid}", headers=h).json()
    assert out["erased"] and isinstance(out["crm"], dict) and "local_bookings" in out["crm"]   # local CRM erased too
    assert client.get(f"/api/integration/assessments/{aid}", headers=h).status_code == 404


def test_rma_invitation_outbox_copy_has_no_token(client, env):                # R10 outbox-redaction
    import engine.app as appmod
    res = appmod._rma_notify("x@client.test", "invite", "Open http://h/rma#link=SECRETtoken123 now", "rma-invite-test")
    eml = open(res["outbox"], "rb").read().decode()
    assert "SECRETtoken123" not in eml and "#link=[redacted]" in eml


def test_rma_console_has_strict_csp(client):                                # R9 rma-csp
    r = client.get("/rma")
    csp = r.headers["content-security-policy"]
    assert r.status_code == 200 and "script-src 'self'" in csp and "frame-ancestors 'none'" in csp
    assert "unsafe-inline" not in csp and "wasm-unsafe-eval" not in csp        # stricter than the app-wide policy
    assert r.headers["referrer-policy"] == "no-referrer" and "<script>" not in r.text          # no inline script


# --------------------------------------------------------------------------------------------- your own model API
class _StrictPartsLLM(BaseHTTPRequestHandler):
    """Accepts ONLY the house format: one user message, content = [{"type":"text","text":...}],
    keys model/messages/max_tokens/temperature. No /models route. Replies with content as a list of parts."""
    seen: list = []

    def log_message(self, *a):
        pass

    def _send(self, code, obj):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self._send(404, {"error": "not found"})

    def do_POST(self):
        req = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
        _StrictPartsLLM.seen.append(req)
        msgs = req.get("messages", [])
        bad = (set(req) - {"model", "messages", "max_tokens", "temperature"} or len(msgs) != 1
               or msgs[0].get("role") != "user" or not isinstance(msgs[0].get("content"), list)
               or any(set(p) != {"type", "text"} or p["type"] != "text" for p in msgs[0]["content"]))
        if bad:
            return self._send(400, {"error": "unsupported request shape"})
        text = msgs[0]["content"][0]["text"]
        if "JSON" in text:
            out = json.dumps({"merge_summary": "Governance first.", "resolved": ["policy"], "open_issues": ["owner?"],
                              "next_steps": ["publish policy"], "spec_delta": "Phase 1.", "loop_recommended": False})
        else:
            out = ("WHO: leaders\nWHAT: readiness\nWHERE: here\nWHEN: now\nWHY: value\nHOW: phased\nDONE: yes\n"
                   "MISSING: owners\nDEVIL: slow\nCONTRIBUTION: Fix governance before pilots.")
        self._send(200, {"model": req["model"], "choices": [{"index": 0, "finish_reason": "stop",
                         "message": {"role": "assistant", "content": [{"type": "text", "text": out}]}}]})


@pytest.fixture()
def strict_llm():
    port = _free_port()
    _StrictPartsLLM.seen = []
    srv = ThreadingHTTPServer(("127.0.0.1", port), _StrictPartsLLM)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{port}/v1"
    srv.shutdown()


def test_house_request_format_exact(env):
    from engine import inference
    b = inference.LanBackend("http://x/v1", diverge_model="gpt-oss", converge_model="gpt-oss")
    body = b.build_body("You are an expert.", "Input: hello", model="gpt-oss", temperature=0.7, max_tokens=1024,
                        json_mode=True)
    assert body == {"model": "gpt-oss", "max_tokens": 1024, "temperature": 0.7,
                    "messages": [{"role": "user", "content": [{"type": "text", "text": "You are an expert.\n\nInput: hello"}]}]}
    assert b.chat_url() == "http://x/v1/chat/completions"
    assert inference.LanBackend("http://x/v1/chat/completions").chat_url() == "http://x/v1/chat/completions"
    sysb = inference.LanBackend("http://x/v1", system_mode="system", content_format="string")
    m = sysb.build_body("S", "U", model="m", temperature=0, max_tokens=5, json_mode=False)["messages"]
    assert m == [{"role": "system", "content": "S"}, {"role": "user", "content": "U"}]
    assert inference.LanBackend.reply_text({"choices": [{"message": {"content": [{"type": "text", "text": "a"},
                                            {"type": "text", "text": "b"}]}, "finish_reason": "stop"}]}) == ("ab", "stop")
    assert inference.LanBackend.reply_text({"choices": [{"message": {"content": "<think>x</think> hi"}}]})[0] == "hi"


def test_house_api_health_and_council(env, strict_llm, monkeypatch):
    from engine import inference, scoring
    for k, v in {"route": "lan", "lan_base_url": strict_llm, "lan_model": "gpt-oss", "lan_content_format": "parts",
                 "lan_system_mode": "merge", "lan_json_mode": False, "lan_reasoning": "", "lan_health": "auto",
                 "lan_max_tokens": 1024, "council_depth": "quick"}.items():
        monkeypatch.setattr(env, k, v)
    h = inference.probe_lan(env)
    assert h["ok"] and h["method"] == "chat" and h["reply"]          # no /models route -> chat probe
    plan = inference.plan_route(env, "local_only")
    assert plan["route"] == "lan"
    r = scoring.score(ANS, {}).to_dict()
    out = inference.run_readiness_council(env, plan, inference.build_brief({"company": "Acme"}, r, [], lang="en"))
    assert out.ran, out.error
    assert out.chain.get("ok") and out.usage["calls"] > 0
    assert all(q["max_tokens"] == 1024 and q["model"] == "gpt-oss" for q in _StrictPartsLLM.seen)


def test_env_file_inline_comments(tmp_path, monkeypatch):
    """engine/.env.example is loaded exactly as shipped: inline comments must not leak into values."""
    from engine import config
    keys = [l.split("=", 1)[0].strip() for l in (config.ENGINE_DIR / ".env.example").read_text().splitlines()
            if l.strip() and not l.lstrip().startswith("#") and "=" in l]
    for k in keys:
        monkeypatch.delenv(k, raising=False)
    config._load_dotenv(config.ENGINE_DIR / ".env.example")
    import os
    assert os.environ["DS_SMTP_SECURITY"] == "starttls"
    assert os.environ["DS_PUBLIC_URL"] == "http://localhost:8090"
    assert os.environ["DS_LAN_CONTENT_FORMAT"] == "parts" and os.environ["DS_LAN_REASONING"] == ""
    assert os.environ["DS_MAIL_FROM"] == "DeploySmart AI <readiness@yourdomain.com>"
    assert all("#" not in os.environ[k] for k in keys), [k for k in keys if "#" in os.environ[k]]
    f = tmp_path / ".env"
    f.write_text('A1="x # not a comment"\nA2=plain   # comment\nA3=\n')
    for k in ("A1", "A2", "A3"):
        monkeypatch.delenv(k, raising=False)
    config._load_dotenv(f)
    assert (os.environ["A1"], os.environ["A2"], os.environ["A3"]) == ("x # not a comment", "plain", "")
    for k in keys + ["A1", "A2", "A3"]:
        monkeypatch.delenv(k, raising=False)
