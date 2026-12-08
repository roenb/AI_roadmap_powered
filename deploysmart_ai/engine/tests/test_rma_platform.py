"""FS-RMA-001 consultant platform: RBAC matrix, cross-engagement isolation, residency, magic links, responses,
review, evidence + malware scan, overrides, narrative guardrails, versions, exports, audit chain, retention, erasure.
Test names carry the FR/BR ids they cover."""
import io
import json
import socket
import sqlite3
import threading
import time
import zipfile
from xml.etree import ElementTree as ET

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from engine.rma import core
from engine.rma import routes as RT
from engine.rma import store as ST

ADMIN_TOKEN = "platform-admin-token"
PW = "correct horse battery"


@pytest.fixture()
def pf(tmp_path):
    return ST.Platform(tmp_path, {"EU": tmp_path / "eu", "UK": tmp_path / "uk"}, "EU")


@pytest.fixture()
def api(pf):
    app = FastAPI()
    app.include_router(RT.make_router(pf, lambda: ADMIN_TOKEN))
    c = TestClient(app)
    for email, role in (("admin@ds.test", "admin"), ("cons@ds.test", "consultant"), ("other@ds.test", "consultant")):
        assert c.post("/api/rma/users", json={"email": email, "role": role, "password": PW}, headers={"X-Admin-Token": ADMIN_TOKEN}).status_code == 200
    tok = {e: c.post("/api/rma/login", json={"email": e, "password": PW}).json()["token"] for e in ("admin@ds.test", "cons@ds.test", "other@ds.test")}
    c.h = {e: {"Authorization": f"Bearer {t}"} for e, t in tok.items()}
    return c


def mk(api, who="cons@ds.test", **kw):
    body = {"client": "Acme Bank", "sector": "financial_services_bank", "residency": "EU", "template": "bank",
            "profile": {"0.2": 300, "0.4": "financial_services_bank", "0.5": ["EU"], "0.6": "regulated_prudential", "0.8": ["PII"],
                        "0.14": "staff_genai", "0.20": "pilot", "0.21": "partly"}, **kw}
    r = api.post("/api/rma/engagements", json=body, headers=api.h[who])
    assert r.status_code == 200, r.text
    return r.json()["id"]


def fill(api, eid, level=2, who="cons@ds.test"):
    qs = api.get(f"/api/rma/engagements/{eid}/questions", headers=api.h[who]).json()
    items = [{"qid": q["id"], "level": level, "rationale": "seen in interview"} for g in qs["groups"] if g["section"] != "profile"
             for q in g["questions"]]
    assert api.post(f"/api/rma/engagements/{eid}/responses", json={"items": items}, headers=api.h[who]).status_code == 200
    return items


# ------------------------------------------------------------------ engagements, users
def test_engagement_id_owner_residency_and_audit(api, pf):                   # FR-3.1.1
    eid = mk(api)
    assert eid.startswith("ENG-") and eid.endswith("-0001")
    e = pf.engagement(eid)
    assert e["owner"] == "cons@ds.test" and e["residency"] == "EU"
    assert any(a["action"] == "engagement.create" for a in pf.audit_rows(eid=eid))
    assert mk(api).endswith("-0002")


def test_unknown_residency_is_refused(api):                                   # FR-3.17.2
    r = api.post("/api/rma/engagements", json={"client": "X", "residency": "US"}, headers=api.h["cons@ds.test"])
    assert r.status_code == 422


def test_weak_password_and_bad_login(api):
    r = api.post("/api/rma/users", json={"email": "x@ds.test", "role": "consultant", "password": "short"}, headers={"X-Admin-Token": ADMIN_TOKEN})
    assert r.status_code == 422
    assert api.post("/api/rma/login", json={"email": "cons@ds.test", "password": "nope"}).status_code == 403
    assert api.post("/api/rma/users", json={"email": "y@ds.test", "password": PW}).status_code == 401


def test_scope_tier0_mandatory_versioned_and_warns(api):                     # FR-3.1.2
    eid = mk(api)
    r = api.put(f"/api/rma/engagements/{eid}/scope", json={"tiers": [2, 4]}, headers=api.h["cons@ds.test"]).json()
    assert r["scope"]["tiers"] == [0, 2, 4] and r["scope"]["version"] == 2 and r["warning"] is None
    fill(api, eid)
    r = api.put(f"/api/rma/engagements/{eid}/scope", json={"tiers": [1]}, headers=api.h["cons@ds.test"]).json()
    assert r["warning"] and r["scope"]["version"] == 3


def test_conditional_ai_questions_and_text_limit(api):                       # FR-3.2.1
    h = api.h["cons@ds.test"]
    eid = mk(api, profile={"0.14": "none", "0.2": 20})
    secs = [g["section"] for g in api.get(f"/api/rma/engagements/{eid}/questions", headers=h).json()["groups"]]
    assert not any(s.startswith("ai:") for s in secs)
    api.put(f"/api/rma/engagements/{eid}/profile", json={"0.14": "staff_genai"}, headers=h)
    secs = [g["section"] for g in api.get(f"/api/rma/engagements/{eid}/questions", headers=h).json()["groups"]]
    assert any(s.startswith("ai:") for s in secs)
    assert api.put(f"/api/rma/engagements/{eid}/profile", json={"0.10": "x" * 2001}, headers=h).status_code == 422


def test_template_applies_scope(api):                                        # FR-3.1.3
    eid = mk(api)
    sc = api.get(f"/api/rma/engagements/{eid}", headers=api.h["cons@ds.test"]).json()["scope"]
    assert sc.get("template") == "bank" and sc["tiers"] and sc["domains"]


# ------------------------------------------------------------------ RBAC and isolation
def test_cross_engagement_isolation(api, pf):                                # R7 lock one-DAL, cross-tenant test
    a = mk(api, "cons@ds.test")
    b = mk(api, "other@ds.test", client="Other Corp")
    h = api.h["cons@ds.test"]
    for path in (f"/api/rma/engagements/{b}", f"/api/rma/engagements/{b}/questions", f"/api/rma/engagements/{b}/audit",
                 f"/api/rma/engagements/{b}/export/gaps.csv"):
        assert api.get(path, headers=h).status_code == 403, path
    assert api.post(f"/api/rma/engagements/{b}/responses", json={"items": [{"qid": "A.1", "level": 5}]}, headers=h).status_code == 403
    assert [e["id"] for e in api.get("/api/rma/engagements", headers=h).json()["items"]] == [a]
    assert any(x["action"] == "access.denied" for x in pf.audit_rows(eid=b))
    # admin sees both
    assert len(api.get("/api/rma/engagements", headers=api.h["admin@ds.test"]).json()["items"]) == 2


RBAC = {   # role -> {action: allowed}
    "respondent": {"respond": True, "review": False, "override": False, "export": False, "view": False, "compute": False},
    "reviewer": {"respond": False, "review": True, "override": False, "export": False, "view": True, "compute": False},
    "executive": {"respond": False, "review": False, "override": False, "export": False, "view": False, "view_report": True},
    "client_admin": {"respond": True, "assign": True, "override": False, "export": True, "compute": False},
}


@pytest.mark.parametrize("role", sorted(RBAC))
def test_rbac_matrix(api, pf, role):                                          # FR-3.1.4
    eid = mk(api)
    r = api.post(f"/api/rma/engagements/{eid}/members", json={"email": f"{role}@client.test", "role": role, "sections": ["domain:A"]},
                 headers=api.h["cons@ds.test"]).json()
    tok = r["link"].split("link=")[1]
    actor = pf.actor_from_link(tok)
    for action, allowed in RBAC[role].items():
        if allowed:
            assert pf.scoped(eid, actor, action)
        else:
            with pytest.raises(ST.Forbidden):
                pf.scoped(eid, actor, action)


def test_respondent_sees_and_answers_only_assigned_sections(api):            # FR-3.1.5
    eid = mk(api)
    tok = api.post(f"/api/rma/engagements/{eid}/members", json={"email": "r@client.test", "role": "respondent", "sections": ["domain:A"]},
                   headers=api.h["cons@ds.test"]).json()["link"].split("link=")[1]
    h = {"X-RMA-Link": tok}
    qs = api.get(f"/api/rma/engagements/{eid}/questions", headers=h).json()
    assert [g["section"] for g in qs["groups"]] == ["domain:A"]
    assert api.post(f"/api/rma/engagements/{eid}/responses", json={"items": [{"qid": "A.1", "level": 3, "rationale": "x"}]}, headers=h).status_code == 200
    assert api.post(f"/api/rma/engagements/{eid}/responses", json={"items": [{"qid": "B.1", "level": 3}]}, headers=h).status_code == 403
    prog = api.get(f"/api/rma/engagements/{eid}", headers=api.h["cons@ds.test"]).json()["progress"]
    assert prog == [{"email": "r@client.test", "sections": ["domain:A"], "answered": 1, "total": 3}]


def test_magic_link_expiry_and_immediate_revocation(api, pf):                # FR-3.1.4
    eid = mk(api)
    tok = api.post(f"/api/rma/engagements/{eid}/members", json={"email": "r@client.test", "role": "respondent", "sections": ["domain:A"]},
                   headers=api.h["cons@ds.test"]).json()["link"].split("link=")[1]
    assert pf.actor_from_link(tok)
    with sqlite3.connect(pf.db) as c:
        stored = [r[0] for r in c.execute("SELECT hash FROM links")]
    assert tok not in stored and ST.sha(tok) in stored                       # hashed at rest
    api.delete(f"/api/rma/engagements/{eid}/members", params={"email": "r@client.test", "role": "respondent"}, headers=api.h["cons@ds.test"])
    assert pf.actor_from_link(tok) is None
    assert api.get(f"/api/rma/engagements/{eid}/questions", headers={"X-RMA-Link": tok}).status_code == 401
    tok2 = pf.create_link(eid, "x@client.test", "executive", pf.actor_from_session(api.h["cons@ds.test"]["Authorization"][7:]))
    pf.add_member(eid, "x@client.test", "executive", [], pf.actor_from_session(api.h["cons@ds.test"]["Authorization"][7:]))
    with sqlite3.connect(pf.db) as c:
        c.execute("UPDATE links SET expires=? WHERE hash=?", (time.time() - 1, ST.sha(tok2)))
    assert pf.actor_from_link(tok2) is None


def test_residency_other_region_refused_and_logged(tmp_path, api, pf):       # FR-3.17.2
    eid = mk(api, residency="UK")
    assert (tmp_path / "uk" / eid / "engagement.db").is_file()
    r = api.get(f"/api/rma/engagements/{eid}", headers=api.h["cons@ds.test"])
    assert r.status_code == 403 and "resides in UK" in r.json()["detail"]
    assert any(a["action"] == "residency.denied" for a in pf.audit_rows(eid=eid))
    uk = ST.Platform(tmp_path, {"EU": tmp_path / "eu", "UK": tmp_path / "uk"}, "UK")
    assert uk.scoped(eid, uk.actor_from_session(api.h["cons@ds.test"]["Authorization"][7:]), "view")


# ------------------------------------------------------------------ responses, review, evidence
def test_responses_append_only_history(api, pf):                             # FR-3.7.1
    eid = mk(api); h = api.h["cons@ds.test"]
    for lv in (1, 3):
        api.post(f"/api/rma/engagements/{eid}/responses", json={"items": [{"qid": "A.1", "level": lv, "rationale": f"v{lv}"}]}, headers=h)
    e = pf.scoped(eid, pf.actor_from_session(h["Authorization"][7:]), "view")
    a = e.answers(with_history=True)["A.1"]
    assert a["level"] == 3 and [x["level"] for x in a["history"]] == [1, 3] and a["by"] == "cons@ds.test"
    assert api.post(f"/api/rma/engagements/{eid}/responses", json={"items": [{"qid": "A.1", "level": 7}]}, headers=h).status_code == 422


def test_review_workflow(api):                                               # FR-3.7.3
    eid = mk(api); h = api.h["cons@ds.test"]
    api.post(f"/api/rma/engagements/{eid}/responses", json={"items": [{"qid": "A.1", "level": 2, "rationale": "x"}]}, headers=h)
    assert api.post(f"/api/rma/engagements/{eid}/submit", json={"qids": ["A.1"]}, headers=h).json()["submitted"] == 1
    assert api.post(f"/api/rma/engagements/{eid}/review", json={"qid": "A.1", "decision": "reject"}, headers=h).status_code == 422
    assert api.post(f"/api/rma/engagements/{eid}/review", json={"qid": "A.1", "decision": "reject", "comment": "no evidence"}, headers=h).json()["status"] == "rejected"
    st = api.get(f"/api/rma/engagements/{eid}", headers=h).json()["statuses"]["A.1"]
    assert st == {"status": "rejected", "comment": "no evidence"}


PDF = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF"


class FakeClamd(threading.Thread):
    def __init__(self, infected_marker=b"EICAR"):
        super().__init__(daemon=True)
        self.s = socket.socket(); self.s.bind(("127.0.0.1", 0)); self.s.listen(5); self.port = self.s.getsockname()[1]
        self.marker = infected_marker

    def run(self):
        while True:
            conn, _ = self.s.accept()
            with conn:
                buf = b""
                while not buf.endswith(b"\0\0\0\0"):
                    chunk = conn.recv(65536)
                    if not chunk:
                        break
                    buf += chunk
                conn.sendall(b"stream: Eicar-Test-Signature FOUND\0" if self.marker in buf else b"stream: OK\0")


def test_evidence_types_scan_and_acceptance(api, pf):                        # FR-3.7.2, R7 lock clamd
    eid = mk(api); h = api.h["cons@ds.test"]
    up = lambda name, data: api.post(f"/api/rma/engagements/{eid}/evidence", data={"qid": "A.1"}, files={"file": (name, data)}, headers=h)  # noqa: E731
    assert up("x.exe", b"MZ").status_code == 422
    assert up("fake.pdf", b"MZ not a pdf").status_code == 422                # content must match type
    r = up("policy.pdf", PDF).json()
    assert r["scan"] == "not_scanned"
    rv = api.post(f"/api/rma/engagements/{eid}/evidence/{r['id']}/review", json={"state": "accepted"}, headers=h)
    assert rv.status_code == 422 and "malware scan" in rv.json()["detail"]
    clam = FakeClamd(); clam.start()
    pf.clamd = f"127.0.0.1:{clam.port}"
    r2 = up("policy.pdf", PDF).json()
    assert r2["scan"] == "clean"
    assert api.post(f"/api/rma/engagements/{eid}/evidence/{r2['id']}/review", json={"state": "accepted"}, headers=h).json()["review"] == "accepted"
    bad = up("evil.pdf", PDF + b"EICAR")
    assert bad.status_code == 422 and "malware" in bad.json()["detail"]
    got = api.get(f"/api/rma/engagements/{eid}/evidence/{r2['id']}", headers=h)
    assert got.content == PDF


# ------------------------------------------------------------------ overrides, narrative, compute, versions
def test_override_rationale_and_visible_in_versions(api):                    # BR-03, BR-14
    eid = mk(api); h = api.h["cons@ds.test"]
    fill(api, eid)
    assert api.post(f"/api/rma/engagements/{eid}/overrides", json={"kind": "answer", "key": "A.1", "value": 5, "rationale": "short"}, headers=h).status_code == 422
    assert api.post(f"/api/rma/engagements/{eid}/overrides", json={"kind": "answer", "key": "A.1", "value": 5,
                                                                    "rationale": "pen test report 2026 shows strong controls"}, headers=h).status_code == 200
    res = api.post(f"/api/rma/engagements/{eid}/compute", headers=h).json()["result"]
    assert res["overrides"][0]["key"] == "A.1" and res["overrides"][0]["by"] == "cons@ds.test"   # actor from session, not payload


def test_ai_drafted_narrative_needs_approval_and_respects_opt_out(api, pf):  # FR-3.15.4, BR-06
    eid = mk(api); h = api.h["cons@ds.test"]
    api.post(f"/api/rma/engagements/{eid}/narrative", json={"section": "executive_summary", "text": "Draft by AI", "ai_drafted": True}, headers=h)
    e = pf.scoped(eid, pf.actor_from_session(h["Authorization"][7:]), "view")
    assert "executive_summary" not in e.narrative(for_report=True)
    api.post(f"/api/rma/engagements/{eid}/narrative/executive_summary/approve", headers=h)
    assert e.narrative(for_report=True)["executive_summary"]["approved_by"] == "cons@ds.test"
    with sqlite3.connect(pf.db) as c:
        c.execute("UPDATE engagements SET ai_opt_out=1 WHERE id=?", (eid,))
    assert api.post(f"/api/rma/engagements/{eid}/narrative", json={"section": "x", "text": "t", "ai_drafted": True}, headers=h).status_code == 403


def test_versions_immutable_idempotent_and_compare(api):                    # FR-3.14.1, FR-3.9.1
    eid = mk(api); h = api.h["cons@ds.test"]
    fill(api, eid, 1)
    v1 = api.post(f"/api/rma/engagements/{eid}/compute", headers=h).json()["version"]
    assert api.post(f"/api/rma/engagements/{eid}/compute", headers=h).json()["version"] == v1      # same inputs, same version
    fill(api, eid, 3)
    v2 = api.post(f"/api/rma/engagements/{eid}/compute", headers=h).json()["version"]
    assert v2 == v1 + 1
    old = api.get(f"/api/rma/engagements/{eid}/versions/{v1}", headers=h).json()
    assert old["result"]["scores"]["domains"]["A"]["score"] == 1.0                                 # unchanged
    cmp = api.get(f"/api/rma/engagements/{eid}/compare", params={"a_": v1, "b": v2}, headers=h).json()
    assert all(d["trend"] == "improved" for d in cmp["delta"] if d["delta"] is not None)


def test_reassessment_prefills_and_trend_spans_engagements(api):            # FR-3.14.2, FR-3.14.3
    eid = mk(api); h = api.h["cons@ds.test"]
    fill(api, eid, 1)
    api.post(f"/api/rma/engagements/{eid}/compute", headers=h)
    r = api.post(f"/api/rma/engagements/{eid}/reassess", headers=h).json()
    new = r["id"]
    assert r["prefilled"] > 50
    d = api.get(f"/api/rma/engagements/{new}", headers=h).json()
    assert d["engagement"]["prior"] == eid and d["answers"]["A.1"]["rationale"].startswith(f"[prefilled from {eid}]")
    qs = api.get(f"/api/rma/engagements/{new}/questions", headers=h).json()
    assert qs["prefill"]["A.1"] == 1.0                                       # the console marks changed answers against this
    fill(api, new, 4)
    api.post(f"/api/rma/engagements/{new}/compute", headers=h)
    t = api.get(f"/api/rma/engagements/{new}/trend", headers=h).json()
    assert len(t["series"]["A"]) == 2 and t["delta"][0]["trend"] == "improved"


# ------------------------------------------------------------------ exports
def test_exports_all_formats_open(api, pf):                                  # FR-3.13.1-3
    eid = mk(api); h = api.h["cons@ds.test"]
    fill(api, eid, 1)
    assert api.get(f"/api/rma/engagements/{eid}/export/gaps.csv", headers=h).status_code == 409             # compute first
    api.post(f"/api/rma/engagements/{eid}/compute", headers=h)
    get = lambda f: api.get(f"/api/rma/engagements/{eid}/export/{f}", headers=h)  # noqa: E731
    from openpyxl import load_workbook
    wb = load_workbook(io.BytesIO(get("gaps.xlsx").content))
    ws = wb["Gap register"]
    assert ws.freeze_panes == "A2" and ws.auto_filter.ref and ws.max_row > 10
    assert get("gaps.csv").content.decode("utf-8-sig").splitlines()[0].startswith("id,question,tier")
    js = get("gaps.json").json()
    assert js["engagement"] == eid and js["gaps"] and "evidence" in js["gaps"][0]
    assert load_workbook(io.BytesIO(get("roadmap.xlsx").content))["Roadmap"].max_row > 10
    root = ET.fromstring(get("roadmap.xml").content)
    assert root.tag.endswith("Project") and len(root.find("{http://schemas.microsoft.com/project}Tasks")) > 10
    assert get("gantt.pdf").content[:4] == b"%PDF"
    z = zipfile.ZipFile(io.BytesIO(get("report.docx").content))
    doc = z.read("word/document.xml").decode()
    ET.fromstring(doc)
    assert "Top 10 gaps" in doc and "Confidential" in z.read("word/footer1.xml").decode() and "TOC" in doc
    import pypdf
    pdf = pypdf.PdfReader(io.BytesIO(get("report.pdf").content))
    txt = "".join(p.extract_text() for p in pdf.pages)
    assert len(pdf.pages) >= 2 and "Contents" in txt and "Top 10 gaps" in txt and "Confidential" in txt and "Page 2" in txt
    assert any(a["action"] == "export" for a in pf.audit_rows(eid=eid))


def test_executive_cannot_export_but_can_read_report(api):                   # FR-3.13.4 shareable expiring read-only link
    eid = mk(api); h = api.h["cons@ds.test"]
    fill(api, eid); api.post(f"/api/rma/engagements/{eid}/compute", headers=h)
    tok = api.post(f"/api/rma/engagements/{eid}/members", json={"email": "ceo@client.test", "role": "executive"}, headers=h).json()["link"].split("link=")[1]
    x = {"X-RMA-Link": tok}
    assert api.get(f"/api/rma/engagements/{eid}/versions/0", headers=x).status_code == 200
    assert api.get(f"/api/rma/engagements/{eid}/export/gaps.csv", headers=x).status_code == 401           # links cannot export
    assert api.get(f"/api/rma/engagements/{eid}/questions", headers=x).status_code == 403


# ------------------------------------------------------------------ recompute triggers, catalogue management
def test_recompute_on_every_input_change_and_stale_on_failure(api, monkeypatch):   # FR-3.9.4
    eid = mk(api); h = api.h["cons@ds.test"]
    api.post(f"/api/rma/engagements/{eid}/responses", json={"items": [{"qid": "A.1", "level": 1, "rationale": "x"}]}, headers=h)
    l1 = api.get(f"/api/rma/engagements/{eid}", headers=h).json()["live"]
    t0 = time.time()
    api.post(f"/api/rma/engagements/{eid}/responses", json={"items": [{"qid": "A.1", "level": 4, "rationale": "x"}]}, headers=h)
    l2 = api.get(f"/api/rma/engagements/{eid}", headers=h).json()["live"]
    assert l2["fingerprint"] != l1["fingerprint"] and l2["trigger"] == "response" and time.time() - t0 < 5 and not l2["stale"]
    for path, body, trig in ((f"/api/rma/engagements/{eid}/overrides", {"kind": "target", "key": "A", "value": 5, "rationale": "board wants certification next year"}, "override"),
                             (f"/api/rma/engagements/{eid}/plan", {"pins": []}, "plan")):
        (api.post if trig == "override" else api.put)(path, json=body, headers=h)
        assert api.get(f"/api/rma/engagements/{eid}", headers=h).json()["live"]["trigger"] == trig
    l2_last = api.get(f"/api/rma/engagements/{eid}", headers=h).json()["live"]

    def boom(ctx):
        raise RuntimeError("x")
    monkeypatch.setattr(core, "compute", boom)
    api.post(f"/api/rma/engagements/{eid}/responses", json={"items": [{"qid": "A.2", "level": 2, "rationale": "x"}]}, headers=h)
    l3 = api.get(f"/api/rma/engagements/{eid}", headers=h).json()["live"]
    assert l3["stale"] and l3["fingerprint"] == l2_last["fingerprint"]          # last good result kept (was tautological before)


def test_module_catalogue_crud_availability_and_versions(api, tmp_path):    # FR-3.16.5
    from engine.rma import rules as R
    R.set_override_dir(tmp_path / "cfg")
    try:
        A = {"X-Admin-Token": ADMIN_TOKEN}
        doc = api.get("/api/rma/config/modules", headers=A).json()
        doc["modules"].append({"id": "ST-NEW", "name": "New module", "description": "d", "addresses": {"questions": ["A.1"], "domains": ["A"]},
                               "phases": [1], "replaces": [], "effort": "S", "install_days": 1, "dependencies": [], "availability": "planned",
                               "price": {"amount": None, "currency": "EUR", "unit": "per_user_month", "status": "placeholder"}})
        v1 = api.put("/api/rma/config/modules", json=doc, headers=A).json()["version"]
        doc = api.get("/api/rma/config/modules", headers=A).json()
        next(m for m in doc["modules"] if m["id"] == "ST-NEW")["availability"] = "released"
        v2 = api.put("/api/rma/config/modules", json=doc, headers=A).json()["version"]
        assert v1 != v2 and "+admin.2" in v2 and (tmp_path / "cfg" / "history" / "modules.0002.json").is_file()
        doc["modules"] = [m for m in doc["modules"] if m["id"] != "ST-NEW"]
        assert api.put("/api/rma/config/modules", json=doc, headers=A).json()["saved"]
        bad = api.get("/api/rma/config/modules", headers=A).json(); bad["modules"][0]["addresses"]["domains"] = ["ZZ"]
        assert api.put("/api/rma/config/modules", json=bad, headers=A).json()["valid"] is False
    finally:
        R.set_override_dir(None)


# ------------------------------------------------------------------ round 10 locks
def test_profile_update_merges_and_null_deletes(api):                        # R10 profile-merge
    h = api.h["cons@ds.test"]
    eid = mk(api, profile={"0.2": 300, "0.14": "staff_genai"})
    api.put(f"/api/rma/engagements/{eid}/profile", json={"0.20": "pilot"}, headers=h)
    p = api.get(f"/api/rma/engagements/{eid}", headers=h).json()["profile"]
    assert p["0.2"] == 300 and p["0.20"] == "pilot"
    api.put(f"/api/rma/engagements/{eid}/profile", json={"0.20": None}, headers=h)
    assert "0.20" not in api.get(f"/api/rma/engagements/{eid}", headers=h).json()["profile"]


def test_ai_policy_cloud_switch_is_lead_only_and_audited(api, pf):          # R10 assistant-routing
    h = api.h["cons@ds.test"]
    eid = mk(api)
    assert pf.engagement(eid)["ai_cloud_ok"] == 0
    assert api.put(f"/api/rma/engagements/{eid}/ai_policy", json={"cloud_ok": True}, headers=h).json()["ai_cloud_ok"] == 1
    assert any(a["action"] == "engagement.ai_policy" for a in pf.audit_rows(eid=eid))
    tok = api.post(f"/api/rma/engagements/{eid}/members", json={"email": "rv@client.test", "role": "reviewer"}, headers=h).json()["link"].split("link=")[1]
    assert api.put(f"/api/rma/engagements/{eid}/ai_policy", json={"cloud_ok": False}, headers={"X-RMA-Link": tok}).status_code == 401


# ------------------------------------------------------------------ round 9 locks
def test_login_throttle_after_5_failures(api, pf):                           # R9 login-throttle
    for _ in range(5):
        assert api.post("/api/rma/login", json={"email": "cons@ds.test", "password": "wrong"}).status_code == 403
    r = api.post("/api/rma/login", json={"email": "cons@ds.test", "password": PW})
    assert r.status_code == 429                                              # even the right password waits
    assert any(a["action"] == "login.throttled" for a in pf.audit_rows())


def test_sign_out_everywhere_voids_old_sessions(api):                       # R9 session-revocation
    h = api.h["cons@ds.test"]
    assert api.get("/api/rma/me", headers=h).status_code == 200
    time.sleep(0.01)
    assert api.post("/api/rma/sign_out_everywhere", headers=h).status_code == 200
    assert api.get("/api/rma/me", headers=h).status_code == 401
    tok = api.post("/api/rma/login", json={"email": "cons@ds.test", "password": PW}).json()["token"]
    assert api.get("/api/rma/me", headers={"Authorization": f"Bearer {tok}"}).status_code == 200


def test_invitation_and_rejection_are_notified(api, pf):                    # R9 notifications, FR-3.1.4, FR-3.7.3
    sent = []
    pf.notify = lambda to, subj, body, ref: (sent.append((to, subj, body)), {"sent": True})[1]
    eid = mk(api); h = api.h["cons@ds.test"]
    r = api.post(f"/api/rma/engagements/{eid}/members", json={"email": "r@client.test", "role": "respondent", "sections": ["domain:A"]}, headers=h).json()
    assert r["emailed"] and sent[0][0] == "r@client.test" and "#link=" in sent[0][2] and "72 hours" in sent[0][2]
    tok = r["link"].split("link=")[1]
    api.post(f"/api/rma/engagements/{eid}/responses", json={"items": [{"qid": "A.1", "level": 1, "rationale": "x"}]}, headers={"X-RMA-Link": tok})
    api.post(f"/api/rma/engagements/{eid}/submit", json={"qids": ["A.1"]}, headers={"X-RMA-Link": tok})
    api.post(f"/api/rma/engagements/{eid}/review", json={"qid": "A.1", "decision": "reject", "comment": "please attach the policy"}, headers=h)
    assert sent[-1][0] == "r@client.test" and "please attach the policy" in sent[-1][2]


# ------------------------------------------------------------------ audit, retention, erasure
def test_audit_chain_verifies_and_detects_tampering(api, pf):                # FR-3.17.1
    eid = mk(api); fill(api, eid)
    v = api.get("/api/rma/audit/verify", headers=api.h["admin@ds.test"]).json()
    assert v["ok"] and v["checked"] >= 5
    assert api.get("/api/rma/audit/verify", headers=api.h["cons@ds.test"]).status_code == 403
    with sqlite3.connect(pf.db) as c:
        c.execute("UPDATE audit SET actor='someone-else' WHERE seq=3")
    assert pf.verify_audit()["ok"] is False and pf.verify_audit()["broken_at"] == 3


def test_legal_hold_blocks_erasure_then_certificate(api, pf, tmp_path):      # FR-3.17.3, FR-3.17.4
    eid = mk(api); h = api.h["cons@ds.test"]
    fill(api, eid)
    api.post(f"/api/rma/engagements/{eid}/legal_hold", json={"hold": True}, headers=h)
    assert api.post(f"/api/rma/engagements/{eid}/erase", json={"reason": "client request", "confirm": True}, headers=h).status_code == 403
    api.post(f"/api/rma/engagements/{eid}/legal_hold", json={"hold": False}, headers=h)
    assert api.post(f"/api/rma/engagements/{eid}/erase", json={"reason": "client request"}, headers=h).status_code == 422   # confirm
    cert = api.post(f"/api/rma/engagements/{eid}/erase", json={"reason": "client request", "confirm": True}, headers=h).json()
    assert cert["certificate"].startswith("ERASE-") and cert["files_removed"] >= 1 and cert["audit_hash"]
    assert not (tmp_path / "eu" / eid).exists()
    assert api.get(f"/api/rma/engagements/{eid}", headers=h).status_code == 404
    assert pf.verify_audit()["ok"]


def test_person_erasure_pseudonymises_everywhere(api, pf):                   # FR-3.17.4
    eid = mk(api); h = api.h["cons@ds.test"]
    tok = api.post(f"/api/rma/engagements/{eid}/members", json={"email": "r@client.test", "role": "respondent", "sections": ["domain:A"]},
                   headers=h).json()["link"].split("link=")[1]
    api.post(f"/api/rma/engagements/{eid}/responses", json={"items": [{"qid": "A.1", "level": 2, "rationale": "x"}]}, headers={"X-RMA-Link": tok})
    cert = api.post("/api/rma/erase_person", json={"email": "r@client.test", "reason": "art. 17"}, headers=api.h["admin@ds.test"]).json()
    assert cert["engagements"] == [eid]
    e = pf.scoped(eid, pf.actor_from_session(h["Authorization"][7:]), "view")
    assert e.answers()["A.1"]["by"].startswith("erased:")
    assert pf.actor_from_link(tok) is None
    assert "r@client.test" not in json.dumps(pf.members(eid))


def test_retention_due_lists_expired(api, pf):
    eid = mk(api, retention_days=1)
    with sqlite3.connect(pf.db) as c:
        c.execute("UPDATE engagements SET retention_until=? WHERE id=?", (time.time() - 5, eid))
    assert [x["id"] for x in api.get("/api/rma/retention/due", headers=api.h["admin@ds.test"]).json()["items"]] == [eid]


def test_config_editor_test_mode_and_save(api, pf, tmp_path):               # FR-3.16.x
    from engine.rma import rules as R
    R.set_override_dir(tmp_path / "rma_config")
    try:
        doc = api.get("/api/rma/config/benchmarks", headers={"X-Admin-Token": ADMIN_TOKEN}).json()
        bad = {**doc, "min_cell_size": 1}
        r = api.put("/api/rma/config/benchmarks", json=bad, headers={"X-Admin-Token": ADMIN_TOKEN}).json()
        assert r == {"valid": False, "errors": r["errors"], "saved": False} and r["errors"]
        r = api.put("/api/rma/config/benchmarks", params={"test": True}, json=doc, headers={"X-Admin-Token": ADMIN_TOKEN}).json()
        assert r["valid"] and not r["saved"]
        r = api.put("/api/rma/config/benchmarks", json=doc, headers={"X-Admin-Token": ADMIN_TOKEN}).json()
        assert r["saved"] and "+admin.1" in r["version"]
        assert any(a["action"] == "config.change" for a in pf.audit_rows())
    finally:
        R.set_override_dir(None)
