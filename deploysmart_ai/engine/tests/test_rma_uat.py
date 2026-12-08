"""FS-RMA-001 UAT-01..15 as executable tests (spec lines 1130-1146). Each test reproduces the scenario through the
consultant API (or the engine where the scenario is engine-only) and checks the stated expected result."""
import io
import sqlite3
import time

from openpyxl import load_workbook

from engine.rma import routes as RT
from engine.tests.test_rma_platform import ADMIN_TOKEN, PDF, PW, FakeClamd, api, fill, mk, pf  # noqa: F401 - fixtures


def H(api):
    return api.h["cons@ds.test"]


CHARITY = {"0.1": "charity_nfp", "0.2": 40, "0.4": "charity_nfp", "0.5": ["UK"], "0.6": "unregulated", "0.7": ["UK_GDPR"],
           "0.8": ["PII", "special_category"], "0.14": "staff_genai", "0.16": "board_no_committee", "0.20": "document_plan", "0.21": "no"}


def test_UAT_01_charity_branching_and_weights(api):
    eid = mk(api, client="Helping Hands", sector="charity_nfp", template="charity", profile=CHARITY)
    fill(api, eid, 2)
    res = api.post(f"/api/rma/engagements/{eid}/compute", headers=H(api)).json()["result"]
    assert not {"K", "L", "M"} & set(res["scope"]["domains"])                       # financial domains excluded
    assert {"A", "B", "J"} <= set(res["scope"]["domains"])
    srcs = lambda d: {c["source"] for c in res["weights"][d]["contributions"]}     # noqa: E731
    assert "W-PII" in srcs("B") and "W-AI-PII" in srcs("J")
    assert res["weights"]["B"]["value"] == 2.0 and res["weights"]["J"]["value"] == 2.0          # spec: Data/AI weighted x2
    assert res["branching_log"] and all(x["why"] for x in res["branching_log"] if x["kind"] != "override")


def test_UAT_02_domain_score_override(api):
    eid = mk(api); fill(api, eid, 2)
    url = f"/api/rma/engagements/{eid}/overrides"
    assert api.post(url, json={"kind": "domain_score", "key": "A", "value": 4, "rationale": "too short"}, headers=H(api)).status_code == 422
    api.post(url, json={"kind": "domain_score", "key": "A", "value": 4, "rationale": "external pen test 2026 confirms strong controls"}, headers=H(api))
    res = api.post(f"/api/rma/engagements/{eid}/compute", headers=H(api)).json()["result"]
    assert res["scores"]["domains"]["A"]["score"] == 4.0 and res["explain"]["domain:A"]["overridden"] and res["explain"]["domain:A"]["computed"] == 2.0
    import zipfile
    doc = zipfile.ZipFile(io.BytesIO(api.get(f"/api/rma/engagements/{eid}/export/report.docx", headers=H(api)).content)).read("word/document.xml").decode()
    assert "Consultant overrides" in doc and "external pen test 2026" in doc


def test_UAT_03_high_risk_ai_and_shadow_ai(api):
    eid = mk(api, profile={"0.2": 300, "0.5": ["EU"], "0.6": "regulated_conduct", "0.8": ["PII"], "0.14": "staff_genai", "0.20": "pilot"})
    fill(api, eid, 1)
    api.put(f"/api/rma/engagements/{eid}/ai", json={"usecases": [{"name": "CV screening", "purpose_class": "recruitment", "data": ["PII"]}],
                                                    "t4": {"4.2": ["genai"]}}, headers=H(api))
    res = api.post(f"/api/rma/engagements/{eid}/compute", headers=H(api)).json()["result"]
    assert res["ai"]["usecases"][0]["tier"] == "high" and "shadow_ai" in res["ai"]["flags"] and res["ai"]["shadow_ai"]["phase"] == 1
    ai_gaps = [g for g in res["gaps"] if g["tier"] == "tier4"]
    assert ai_gaps and all(g["phase"] == 1 for g in ai_gaps)                       # AI controls mandatory in phase 1


def test_UAT_04_multi_stakeholder_completion(api):
    eid = mk(api)
    toks = {}
    for who, sec in (("a@client.test", "domain:A"), ("b@client.test", "domain:B")):
        toks[who] = api.post(f"/api/rma/engagements/{eid}/members", json={"email": who, "role": "respondent", "sections": [sec]},
                             headers=H(api)).json()["link"].split("link=")[1]
    api.post(f"/api/rma/engagements/{eid}/responses", json={"items": [{"qid": "A.1", "level": 2, "rationale": "x"}, {"qid": "A.2", "level": 3, "rationale": "x"}]},
             headers={"X-RMA-Link": toks["a@client.test"]})
    api.post(f"/api/rma/engagements/{eid}/responses", json={"items": [{"qid": "B.1", "level": 1, "rationale": "x"}]},
             headers={"X-RMA-Link": toks["b@client.test"]})
    d = api.get(f"/api/rma/engagements/{eid}", headers=H(api)).json()
    prog = {p["email"]: (p["answered"], p["total"]) for p in d["progress"]}
    assert prog == {"a@client.test": (2, 3), "b@client.test": (1, 3)}
    assert {"A.1", "A.2", "B.1"} <= set(d["answers"])                                 # consolidated view


def test_UAT_05_gap_register_export(api):                                    # FR-3.13.2
    eid = mk(api); fill(api, eid, 1)
    res = api.post(f"/api/rma/engagements/{eid}/compute", headers=H(api)).json()["result"]
    g0 = res["gaps"][0]["id"]
    assert api.put(f"/api/rma/engagements/{eid}/plan", json={"gap_fields": {g0: {"owner": "CISO", "effort": "M"}}}, headers=H(api)).status_code == 200
    api.post(f"/api/rma/engagements/{eid}/compute", headers=H(api))
    wb = load_workbook(io.BytesIO(api.get(f"/api/rma/engagements/{eid}/export/gaps.xlsx", headers=H(api)).content))
    ws = wb["Gap register"]
    head = [c.value for c in ws[1]]
    rows = {r[0]: dict(zip(head, r)) for r in ws.iter_rows(min_row=2, values_only=True)}
    assert rows[g0]["owner"] == "CISO" and rows[g0]["effort"] == "M"                 # FR-3.10.2 fields filled
    assert sum(1 for r in rows.values() if r["effort"]) > len(rows) / 2               # effort defaults from the catalogue
    for r in rows.values():                                                          # every FR-3.10.2 field populated
        assert r["control"] and r["current"] is not None and r["target"] and r["severity"] and r["phase"] and r["recommended_action"]
    for f in ("id", "control", "current", "target", "gap", "severity", "phase", "phase_rationale", "modules", "recommended_action",
              "risk_if_unaddressed", "owner", "effort", "dependencies", "evidence_answer"):        # FR-3.10.2 fields
        assert f in head, f
    assert ws.auto_filter.ref.startswith("A1") and ws.freeze_panes == "A2"


def test_UAT_06_roadmap_export_respects_dependencies(api):                    # FR-3.13.3
    eid = mk(api); fill(api, eid, 1)
    res = api.post(f"/api/rma/engagements/{eid}/compute", headers=H(api)).json()["result"]
    late = max(res["gaps"], key=lambda g: g["phase"]); early = min(res["gaps"], key=lambda g: g["phase"])
    api.put(f"/api/rma/engagements/{eid}/plan", json={"dependencies": [[early["id"], late["id"]]]}, headers=H(api))
    res = api.post(f"/api/rma/engagements/{eid}/compute", headers=H(api)).json()["result"]
    g = {x["id"]: x for x in res["gaps"]}
    assert g[late["id"]]["phase"] <= g[early["id"]]["phase"]                        # prerequisite not after its dependent
    ws = load_workbook(io.BytesIO(api.get(f"/api/rma/engagements/{eid}/export/roadmap.xlsx", headers=H(api)).content))["Roadmap"]
    rows = {r[2]: r for r in ws.iter_rows(min_row=2, values_only=True)}
    assert rows[early["id"]][9] == late["id"] and rows[late["id"]][0] == g[late["id"]]["phase"]
    xml = api.get(f"/api/rma/engagements/{eid}/export/roadmap.xml", headers=H(api)).text
    assert "<PredecessorLink>" in xml


def test_UAT_07_reassessment_prefill_and_trend(api):
    eid = mk(api); fill(api, eid, 1); api.post(f"/api/rma/engagements/{eid}/compute", headers=H(api))
    new = api.post(f"/api/rma/engagements/{eid}/reassess", headers=H(api)).json()["id"]
    assert api.get(f"/api/rma/engagements/{new}/questions", headers=H(api)).json()["answers"]["A.1"]["level"] == 1.0
    fill(api, new, 3); api.post(f"/api/rma/engagements/{new}/compute", headers=H(api))
    t = api.get(f"/api/rma/engagements/{new}/trend", headers=H(api)).json()
    a = next(x for x in t["delta"] if x["domain"] == "A")
    assert a["prior"] == 1.0 and a["current"] == 3.0 and a["trend"] == "improved"


def test_UAT_08_evidence_with_malware_rejected_and_logged(api, pf):
    clam = FakeClamd(); clam.start(); pf.clamd = f"127.0.0.1:{clam.port}"
    eid = mk(api)
    r = api.post(f"/api/rma/engagements/{eid}/evidence", data={"qid": "A.1"}, files={"file": ("x.pdf", PDF + b"EICAR")}, headers=H(api))
    assert r.status_code == 422 and "malware" in r.json()["detail"]                 # rejected, uploader told
    assert any(a["action"] == "evidence.rejected_malware" for a in pf.audit_rows(eid=eid))
    assert api.get(f"/api/rma/engagements/{eid}", headers=H(api)).json()["evidence"] == []


def test_UAT_09_residency(api, pf, tmp_path):
    eid = mk(api, residency="UK")
    assert (tmp_path / "uk" / eid / "engagement.db").is_file() and not (tmp_path / "eu" / eid).exists()
    assert api.get(f"/api/rma/engagements/{eid}/questions", headers=H(api)).status_code == 403


def test_UAT_10_erasure_certificate(api, tmp_path):
    eid = mk(api); fill(api, eid)
    cert = api.post(f"/api/rma/engagements/{eid}/erase", json={"reason": "client request", "confirm": True}, headers=H(api)).json()
    assert cert["certificate"].startswith(f"ERASE-{eid}") and cert["stores"] and cert["audit_hash"]
    assert not (tmp_path / "eu" / eid).exists()


def test_UAT_11_ai_draft_labelled_needs_approval_no_score_impact(pf):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    calls = []
    app = FastAPI()
    app.include_router(RT.make_router(pf, lambda: ADMIN_TOKEN, assist=lambda b, cloud=False: (calls.append((b, cloud)), {"text": "Draft summary.", "model": "test-model", "route": "lan"})[1]))
    c = TestClient(app)
    c.post("/api/rma/users", json={"email": "cons@ds.test", "role": "consultant", "password": PW}, headers={"X-Admin-Token": ADMIN_TOKEN})
    h = {"Authorization": "Bearer " + c.post("/api/rma/login", json={"email": "cons@ds.test", "password": PW}).json()["token"]}
    c.h = {"cons@ds.test": h}
    eid = mk(c); fill(c, eid, 2)
    v1 = c.post(f"/api/rma/engagements/{eid}/compute", headers=h).json()
    r = c.post(f"/api/rma/engagements/{eid}/assist/narrative", json={"section": "executive_summary"}, headers=h).json()
    assert r["ai_drafted"] and not r["approved"]
    assert "Acme Bank" in calls[0][0]["title"] and len(calls) == 1 and calls[0][1] is False      # local-only by default (R10)
    e = pf.scoped(eid, pf.actor_from_session(h["Authorization"][7:]), "view")
    assert "executive_summary" not in e.narrative(for_report=True)                    # not in any report before approval
    v2 = c.post(f"/api/rma/engagements/{eid}/compute", headers=h).json()
    assert v2["version"] == v1["version"] and v2["result"]["fingerprint"] == v1["result"]["fingerprint"]   # no score impact
    assert any(a["action"] == "ai.interaction" for a in pf.audit_rows(eid=eid))
    with sqlite3.connect(pf.db) as con:
        con.execute("UPDATE engagements SET ai_opt_out=1 WHERE id=?", (eid,))
    assert c.post(f"/api/rma/engagements/{eid}/assist/narrative", json={}, headers=h).status_code == 403 and len(calls) == 1


def test_UAT_11b_assistant_offline_gives_503_not_text(api):
    eid = mk(api); fill(api, eid); api.post(f"/api/rma/engagements/{eid}/compute", headers=H(api))
    assert api.post(f"/api/rma/engagements/{eid}/assist/narrative", json={}, headers=H(api)).status_code == 503


def test_UAT_12_provisional_below_80_percent(api):
    eid = mk(api)
    api.post(f"/api/rma/engagements/{eid}/responses", json={"items": [{"qid": "A.1", "level": 2, "rationale": "x"}]}, headers=H(api))
    res = api.post(f"/api/rma/engagements/{eid}/compute", headers=H(api)).json()["result"]
    assert res["scores"]["posture"]["provisional"] is True and res["completion"] < 0.8
    fill(api, eid)
    assert api.post(f"/api/rma/engagements/{eid}/compute", headers=H(api)).json()["result"]["scores"]["posture"]["provisional"] is False


def test_UAT_13_branching_override_logged_and_downstream(api, pf):
    eid = mk(api, template="sme", profile={"0.2": 30, "0.4": "retail", "0.5": ["EU"], "0.14": "staff_genai"})
    fill(api, eid, 1)
    before = api.post(f"/api/rma/engagements/{eid}/compute", headers=H(api)).json()["result"]
    assert "N" not in before["scope"]["domains"]
    api.post(f"/api/rma/engagements/{eid}/overrides", json={"kind": "branching", "key": "N", "value": "include",
                                                             "rationale": "client reports to investors on climate risk"}, headers=H(api))
    qs = api.get(f"/api/rma/engagements/{eid}/questions", headers=H(api)).json()
    assert "domain:N" in [g["section"] for g in qs["groups"]]                       # now asked
    fill(api, eid, 1)
    after = api.post(f"/api/rma/engagements/{eid}/compute", headers=H(api)).json()["result"]
    assert "N" in after["scope"]["domains"] and any(x["rule"] == "branching:N" for x in after["branching_log"])
    assert any(g["domain"] == "N" for g in after["gaps"])                           # downstream: gaps for the new domain
    assert any(a["action"] == "override.add" and a["object"] == "branching:N" for a in pf.audit_rows(eid=eid))


def test_UAT_14_obligation_register(api):
    eid = mk(api, profile={"0.2": 300, "0.5": ["EU"], "0.6": "regulated_prudential", "0.7": ["DORA", "NIS2"], "0.8": ["PII"],
                           "0.14": "own_ai_systems", "0.20": "pilot"})
    fill(api, eid)
    res = api.post(f"/api/rma/engagements/{eid}/compute", headers=H(api)).json()["result"]
    src = {o["source"] for o in res["obligations"]}
    assert {"DORA", "NIS2", "GDPR", "EU_AI_ACT"} <= src
    assert all(o.get("domains") for o in res["obligations"])                        # mapped to domains


def test_UAT_15_target_profile_explainable_and_overrideable(api):
    eid = mk(api); fill(api, eid)
    res = api.post(f"/api/rma/engagements/{eid}/compute", headers=H(api)).json()["result"]
    t = res["targets"]["A"]
    assert t["steps"] and t["steps"][0]["source"]                                   # explainable
    api.post(f"/api/rma/engagements/{eid}/overrides", json={"kind": "target", "key": "A", "value": 5,
                                                             "rationale": "board wants certification-grade cyber in 18 months"}, headers=H(api))
    res = api.post(f"/api/rma/engagements/{eid}/compute", headers=H(api)).json()["result"]
    assert res["targets"]["A"]["value"] == 5 and res["targets"]["A"]["overridden"] and res["targets"]["A"]["steps"][-1]["source"] == "consultant override"
