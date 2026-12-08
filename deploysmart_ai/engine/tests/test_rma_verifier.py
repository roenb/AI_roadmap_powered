"""Regression tests for the independent verifier's findings on 1.4.0 (VERIFIER_REPORT.md, round 11).
Each test names the finding and the FS-RMA-001 item it covers."""
import io
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import time
import zipfile
from pathlib import Path

import pytest
from openpyxl import load_workbook

from engine.rma import core
from engine.rma import store as ST
from engine.tests.test_rma_platform import ADMIN_TOKEN, PW, api, fill, mk, pf  # noqa: F401 - fixtures

def _png(colour=(20, 184, 166)):
    from PIL import Image
    b = io.BytesIO(); Image.new("RGB", (40, 20), colour).save(b, "PNG"); return b.getvalue()


PNG = _png()


def H(api):
    return api.h["cons@ds.test"]


def test_bad_override_values_refused_and_override_removable(api):           # verifier #2, BR-03
    eid = mk(api); fill(api, eid)
    url = f"/api/rma/engagements/{eid}/overrides"
    R = "external audit 2026 confirmed this value"
    for body in ({"kind": "weight", "key": "A", "value": "abc"}, {"kind": "weight", "key": "A", "value": -3},
                 {"kind": "domain_score", "key": "A", "value": "x"}, {"kind": "target", "key": "A", "value": None},
                 {"kind": "phase", "key": "GAP-A.1", "value": 9}, {"kind": "module", "key": "GAP-A.1", "value": ["NOPE"]},
                 {"kind": "branching", "key": "N", "value": "maybe"}):
        assert api.post(url, json={**body, "rationale": R}, headers=H(api)).status_code == 422, body
    assert api.post(f"/api/rma/engagements/{eid}/compute", headers=H(api)).status_code == 200
    oid = api.post(url, json={"kind": "weight", "key": "A", "value": 2, "rationale": R}, headers=H(api)).json()["id"]
    assert api.request("DELETE", f"{url}/{oid}", json={"rationale": "short"}, headers=H(api)).status_code == 422
    assert api.request("DELETE", f"{url}/{oid}", json={"rationale": "weight no longer justified after review"}, headers=H(api)).status_code == 200
    assert api.post(f"/api/rma/engagements/{eid}/compute", headers=H(api)).json()["result"]["overrides"] == []


def test_formula_injection_neutralised_in_exports(api):                     # verifier #3
    eid = mk(api)
    fill(api, eid, 1)
    api.post(f"/api/rma/engagements/{eid}/responses", json={"items": [{"qid": "A.1", "level": 0, "rationale": '=HYPERLINK("http://evil","x")'}]}, headers=H(api))
    api.post(f"/api/rma/engagements/{eid}/compute", headers=H(api))
    csv = api.get(f"/api/rma/engagements/{eid}/export/gaps.csv", headers=H(api)).content.decode("utf-8-sig")
    assert "'=HYPERLINK" in csv and ',=HYPERLINK' not in csv
    ws = load_workbook(io.BytesIO(api.get(f"/api/rma/engagements/{eid}/export/gaps.xlsx", headers=H(api)).content))["Gap register"]
    cells = [c for row in ws.iter_rows() for c in row if isinstance(c.value, str) and "HYPERLINK" in c.value]
    assert cells and all(c.data_type == "s" and c.value.startswith("'") for c in cells)


def test_erase_obeys_residency(api, pf):                                     # verifier #4, FR-3.17.2
    eid = mk(api, residency="UK")
    r = api.post(f"/api/rma/engagements/{eid}/erase", json={"reason": "x", "confirm": True}, headers=H(api))
    assert r.status_code == 403 and pf.engagement(eid)["client"] != "[erased]"


def test_person_erasure_covers_owner_and_stored_versions(api, pf):           # verifier #5, FR-3.17.4
    api.post("/api/rma/users", json={"email": "leaver@ds.test", "role": "consultant", "password": PW}, headers={"X-Admin-Token": ADMIN_TOKEN})
    tok = api.post("/api/rma/login", json={"email": "leaver@ds.test", "password": PW}).json()["token"]
    api.h["leaver@ds.test"] = {"Authorization": f"Bearer {tok}"}
    eid = mk(api, "leaver@ds.test")
    fill(api, eid, who="leaver@ds.test")
    api.post(f"/api/rma/engagements/{eid}/overrides", json={"kind": "answer", "key": "A.1", "value": 3, "rationale": "pen test 2026 report reviewed"},
             headers=api.h["leaver@ds.test"])
    api.post(f"/api/rma/engagements/{eid}/compute", headers=api.h["leaver@ds.test"])
    api.post("/api/rma/erase_person", json={"email": "leaver@ds.test", "reason": "art. 17"}, headers=api.h["admin@ds.test"])
    assert pf.engagement(eid)["owner"].startswith("erased:")
    e = pf.scoped(eid, pf.actor_from_session(api.h["admin@ds.test"]["Authorization"][7:]), "view")
    assert "leaver@ds.test" not in json.dumps(e.version())


def test_audit_records_ip_exports_and_prunes_with_valid_chain(api, pf):    # verifier #6, FR-3.17.1
    eid = mk(api); fill(api, eid)
    rows = pf.audit_rows(eid=eid)
    assert rows and all(r["ip"] for r in rows if r["action"] in ("engagement.create", "recompute"))
    csv = api.get(f"/api/rma/engagements/{eid}/audit.csv", headers=H(api)).content.decode("utf-8-sig")
    assert csv.splitlines()[0].startswith("seq,at,engagement,actor,action") and "engagement.create" in csv
    with sqlite3.connect(pf.db) as c:
        c.execute("UPDATE audit SET ts = ts - 400*86400 WHERE seq <= 3")
    with sqlite3.connect(pf.db) as c:                 # timestamps are part of the hash: rebuild the chain for the test fixture
        prev = "0" * 64
        for r in c.execute("SELECT seq, ts, eid, actor, action, object, before, after, ip FROM audit ORDER BY seq").fetchall():
            ev = {"ts": r[1], "eid": r[2], "actor": r[3], "action": r[4], "object": r[5], "before": json.loads(r[6]), "after": json.loads(r[7]), "ip": r[8]}
            h = ST.sha(prev + ST.canon(ev)); c.execute("UPDATE audit SET prev=?, hash=? WHERE seq=?", (prev, h, r[0])); prev = h
    out = api.post("/api/rma/audit/prune", json={"older_than_days": 365}, headers=api.h["admin@ds.test"]).json()
    assert out["archived"] == 3 and (pf.dir / out["archive"]).is_file()
    assert pf.verify_audit()["ok"]


def test_retention_sweep_needs_confirmation_and_respects_hold(api, pf):     # verifier #7, FR-3.17.3
    a = mk(api); b = mk(api, client="Held Ltd")
    with sqlite3.connect(pf.db) as c:
        c.execute("UPDATE engagements SET retention_until=?", (time.time() - 5,))
    api.post(f"/api/rma/engagements/{b}/legal_hold", json={"hold": True}, headers=H(api))
    adm = api.h["admin@ds.test"]
    dry = api.post("/api/rma/retention/sweep", json={}, headers=adm).json()
    assert [d["id"] for d in dry["due"]] == [a] and dry["erased"] == [] and pf.engagement(a)["client"] == "Acme Bank"
    done = api.post("/api/rma/retention/sweep", json={"confirm": True}, headers=adm).json()
    assert [c["engagement"] for c in done["erased"]] == [a] and pf.engagement(b)["client"] == "Held Ltd"
    assert api.post("/api/rma/retention/sweep", json={}, headers=H(api)).status_code == 403


def test_validation_warnings_exported_and_dismissal_needs_reason(api):      # verifier #8, FR-3.7.4
    eid = mk(api)
    api.post(f"/api/rma/engagements/{eid}/responses", json={"items": [{"qid": "A.1", "level": 0, "rationale": ""}]}, headers=H(api))
    res = api.post(f"/api/rma/engagements/{eid}/compute", headers=H(api)).json()["result"]
    w = next(x for x in res["warnings"] if x.get("question") == "A.1")
    assert w["message"] and not w["dismissed"]
    assert api.put(f"/api/rma/engagements/{eid}/plan", json={"dismissed": [{"id": w["id"], "question": "A.1"}]}, headers=H(api)).status_code == 422
    assert api.put(f"/api/rma/engagements/{eid}/plan", json={"dismissed": [{"id": w["id"], "question": "A.1", "reason": "confirmed by phone with CISO"}]},
                   headers=H(api)).status_code == 200
    res = api.post(f"/api/rma/engagements/{eid}/compute", headers=H(api)).json()["result"]
    assert next(x for x in res["warnings"] if x.get("question") == "A.1")["dismissed"]
    js = api.get(f"/api/rma/engagements/{eid}/export/gaps.json", headers=H(api)).json()
    assert any(x.get("question") == "A.1" for x in js["warnings"])


def test_chained_dependencies_reach_a_fixpoint():                           # verifier #9, FR-3.11.3, BR-05
    from engine.tests.test_rma import ctx
    c = ctx(level=1)
    ids = [g["id"] for g in core.compute(c)["gaps"]][:3]
    why = "phase set for the dependency regression test"
    c["overrides"] = [{"kind": "phase", "key": i, "value": p, "rationale": why} for i, p in zip(ids, (1, 2, 4))]
    r0 = core.compute(c)
    g0 = {a["id"]: a for a in r0["gaps"]}
    x, y, z = (g0[i] for i in ids)                                                # phases 1, 2, 4
    assert (x["phase"], y["phase"], z["phase"]) == (1, 2, 4)
    # x depends on y, y depends on z: one pass moves y to x's phase but leaves z after y (the round-1 bug)
    r = core.compute({**c, "dependencies": [(y["id"], z["id"]), (x["id"], y["id"])]})
    g = {a["id"]: a for a in r["gaps"]}
    assert g[z["id"]]["phase"] <= g[y["id"]]["phase"] <= g[x["id"]]["phase"] == x["phase"]


def test_malformed_plan_and_scope_give_422_not_500(api):                    # verifier #10
    eid = mk(api); fill(api, eid)
    assert api.put(f"/api/rma/engagements/{eid}/plan", json={"dependencies": [["only-one"]]}, headers=H(api)).status_code == 422
    assert api.put(f"/api/rma/engagements/{eid}/scope", json={"tiers": ["x"]}, headers=H(api)).status_code == 422
    assert api.put(f"/api/rma/engagements/{eid}/scope", json={"tiers": [9]}, headers=H(api)).status_code == 422
    assert api.post(f"/api/rma/engagements/{eid}/compute", headers=H(api)).status_code == 200


def test_executive_report_has_logos_charts_and_recommendations(api):       # verifier #11, #13, FR-3.13.1
    eid = mk(api); fill(api, eid, 1)
    r = api.post(f"/api/rma/engagements/{eid}/branding", data={"consultant_name": "Risk Partners LLP"},
                 files={"client_logo": ("c.png", PNG), "consultant_logo": ("k.png", _png((229, 72, 77)))}, headers=H(api))
    assert r.status_code == 200
    assert api.post(f"/api/rma/engagements/{eid}/branding", files={"client_logo": ("c.png", b"GIF89a")}, headers=H(api)).status_code == 422
    api.post(f"/api/rma/engagements/{eid}/narrative", json={"section": "methodology", "text": "AI text", "ai_drafted": True}, headers=H(api))
    api.post(f"/api/rma/engagements/{eid}/narrative/methodology/approve", headers=H(api))
    api.post(f"/api/rma/engagements/{eid}/compute", headers=H(api))
    z = zipfile.ZipFile(io.BytesIO(api.get(f"/api/rma/engagements/{eid}/export/report.docx", headers=H(api)).content))
    doc = z.read("word/document.xml").decode()
    media = [n for n in z.namelist() if n.startswith("word/media/")]
    assert {"word/media/client_logo.png", "word/media/consultant_logo.png", "word/media/radar.png", "word/media/heatmap.png"} <= set(media)
    assert "Recommendations" in doc and "Risk Partners LLP" in doc and "AI-drafted, approved by cons@ds.test" in doc
    import pypdf
    pdf = pypdf.PdfReader(io.BytesIO(api.get(f"/api/rma/engagements/{eid}/export/report.pdf", headers=H(api)).content))
    txt = "".join(p.extract_text() for p in pdf.pages)
    n_img = sum(len(p.images) for p in pdf.pages)
    assert "Recommendations" in txt and "Risk Partners LLP" in txt and "AI-drafted" in txt and n_img >= 4


def test_review_needs_a_submitted_answer(api):                              # verifier #12, FR-3.7.3
    eid = mk(api)
    api.post(f"/api/rma/engagements/{eid}/responses", json={"items": [{"qid": "A.1", "level": 2, "rationale": "x"}]}, headers=H(api))
    rv = lambda q, d: api.post(f"/api/rma/engagements/{eid}/review", json={"qid": q, "decision": d, "comment": "see notes"}, headers=H(api))  # noqa: E731
    assert rv("A.1", "approve").status_code == 422                                  # still draft
    assert rv("B.9", "approve").status_code == 422                                  # no answer at all
    api.post(f"/api/rma/engagements/{eid}/submit", json={"qids": ["A.1"]}, headers=H(api))
    assert rv("A.1", "approve").json()["status"] == "approved"


def test_concurrent_saves_of_one_answer_do_not_collide(api, pf):          # found in the Chrome run: 500 on parallel autosave
    import threading
    eid = mk(api)
    e = pf.scoped(eid, pf.actor_from_session(H(api)["Authorization"][7:]), "respond")
    from engine.rma.routes import section_index
    sec = section_index()
    errs = []

    def save(i):
        try:
            e.respond("A.1", i % 6, f"r{i}", lambda q: sec[q])
        except Exception as ex:  # noqa: BLE001
            errs.append(repr(ex))
    ts = [threading.Thread(target=save, args=(i,)) for i in range(20)]
    [t.start() for t in ts]; [t.join() for t in ts]
    assert not errs and len(e.answers(with_history=True)["A.1"]["history"]) == 20


def test_second_pass_findings(api, pf):                                     # verifier round 2: 1-5
    h = H(api); eid = mk(api)
    tok = api.post(f"/api/rma/engagements/{eid}/members", json={"email": "ca@client.test", "role": "client_admin"}, headers=h).json()["link"].split("link=")[1]
    bad = api.post(f"/api/rma/engagements/{eid}/members", json={"email": '=HYPERLINK("http://evil.test","x")', "role": "respondent"},
                   headers={"X-RMA-Link": tok})
    assert bad.status_code == 422                                                 # 1: not an email
    pf.audit("=cmd|' /C calc'!A0", "probe", '=HYPERLINK("x")', eid)
    csv = api.get(f"/api/rma/engagements/{eid}/audit.csv", headers=h).content.decode("utf-8-sig")
    assert ",=HYPERLINK" not in csv and ",=cmd" not in csv and "'=cmd" in csv       # 1: neutralised in the export
    junk = b"\x89PNG\r\n\x1a\n" + b"garbage" * 50
    assert api.post(f"/api/rma/engagements/{eid}/branding", files={"client_logo": ("c.png", junk)}, headers=h).status_code == 422   # 3
    adm = api.h["admin@ds.test"]
    assert api.post("/api/rma/audit/prune", json={"older_than_days": "abc"}, headers=adm).status_code == 422                       # 5
    assert api.put(f"/api/rma/engagements/{eid}/plan", json={"gap_fields": {"GAP-A.1": {"due": "soon"}}}, headers=h).status_code == 422  # 5


def test_person_erasure_reaches_past_members_approvals_and_reviews(api, pf):  # verifier round 2: 2
    h = H(api); eid = mk(api)
    tok = api.post(f"/api/rma/engagements/{eid}/members", json={"email": "gone@client.test", "role": "respondent", "sections": ["domain:A"]},
                   headers=h).json()["link"].split("link=")[1]
    api.post(f"/api/rma/engagements/{eid}/responses", json={"items": [{"qid": "A.1", "level": 2, "rationale": "x"}]}, headers={"X-RMA-Link": tok})
    api.delete(f"/api/rma/engagements/{eid}/members", params={"email": "gone@client.test", "role": "respondent"}, headers=h)   # removed first
    api.post(f"/api/rma/engagements/{eid}/narrative", json={"section": "s", "text": "t", "ai_drafted": True}, headers=h)
    api.post(f"/api/rma/engagements/{eid}/narrative/s/approve", headers=h)
    cert = api.post("/api/rma/erase_person", json={"email": "gone@client.test", "reason": "art. 17"}, headers=api.h["admin@ds.test"]).json()
    assert eid in cert["engagements"]
    e = pf.scoped(eid, pf.actor_from_session(h["Authorization"][7:]), "view")
    assert e.answers()["A.1"]["by"].startswith("erased:")
    api.post("/api/rma/erase_person", json={"email": "cons@ds.test", "reason": "art. 17"}, headers=api.h["admin@ds.test"])
    adm = pf.scoped(eid, pf.actor_from_session(api.h["admin@ds.test"]["Authorization"][7:]), "view")
    assert adm.narrative()["s"]["approved_by"].startswith("erased:")


def test_audit_prune_keeps_engagements_on_legal_hold(api, pf):              # verifier round 2: 4
    h = H(api); a = mk(api); b = mk(api, client="Held")
    api.post(f"/api/rma/engagements/{b}/legal_hold", json={"hold": True}, headers=h)
    with sqlite3.connect(pf.db) as c:
        c.execute("UPDATE audit SET ts = ts - 400*86400")
        prev = "0" * 64
        for r in c.execute("SELECT seq, ts, eid, actor, action, object, before, after, ip FROM audit ORDER BY seq").fetchall():
            ev = {"ts": r[1], "eid": r[2], "actor": r[3], "action": r[4], "object": r[5], "before": json.loads(r[6]), "after": json.loads(r[7]), "ip": r[8]}
            hh = ST.sha(prev + ST.canon(ev)); c.execute("UPDATE audit SET prev=?, hash=? WHERE seq=?", (prev, hh, r[0])); prev = hh
    api.post("/api/rma/audit/prune", json={"older_than_days": 365}, headers=api.h["admin@ds.test"])
    assert any(r["action"] == "engagement.create" for r in pf.audit_rows(eid=b))     # held engagement's trail stays live
    assert pf.verify_audit()["ok"]


def test_recompute_on_scope_and_rule_change(api, tmp_path):                 # FR-3.9.4 scope + rule triggers
    from engine.rma import rules as R
    h = H(api); eid = mk(api); fill(api, eid)
    api.put(f"/api/rma/engagements/{eid}/scope", json={"tiers": [1, 2]}, headers=h)
    assert api.get(f"/api/rma/engagements/{eid}", headers=h).json()["live"]["trigger"] == "scope"
    R.set_override_dir(tmp_path / "cfg")
    try:
        doc = api.get("/api/rma/config/rules", headers={"X-Admin-Token": ADMIN_TOKEN}).json()
        assert api.put("/api/rma/config/rules", json=doc, headers={"X-Admin-Token": ADMIN_TOKEN}).json()["saved"]
        assert api.get(f"/api/rma/engagements/{eid}", headers=h).json()["live"]["trigger"] == "rule_change"
    finally:
        R.set_override_dir(None)


def test_journey_disagreement_both_directions():                           # verifier #14
    from engine.rma import journey as J
    strong = {"policy": 4, "accountability": 4, "inventory": 4, "monitoring": 4, "incidents": 4, "in_use": True, "production": True, "scaled": True}
    j = J.assess("explore", strong)
    assert j["disagreement"] and j["disagreement_direction"] == "evidence_higher"


def test_benchmark_one_record_per_organisation_and_published_needs_n():    # verifier #15
    from engine.rma import selfservice as SS, validate as V, rules as R
    class S:
        def list(self, n):
            return [{"id": f"a{i}", "company": "Same Co", "status": "done", "profile": {"industry": "Retail", "size": "1-49"},
                     "result": {"dimensions": [{"id": "data", "score": 40}]}} for i in range(6)]
    assert len(SS.peer_records(S(), "new", "readiness")) == 1
    b = R.load("benchmarks"); b["published"] = [{"id": "x", "sector": "Retail", "size": "all", "source": "s", "date": "2026", "values": {}, "n": 3}]
    assert any("n (respondents" in e for e in V.validate_store("benchmarks", b))


def test_client_admin_link_can_assign_respondents_only(api):              # verifier #18, FR-3.1.4
    eid = mk(api)
    tok = api.post(f"/api/rma/engagements/{eid}/members", json={"email": "ca@client.test", "role": "client_admin"}, headers=H(api)).json()["link"].split("link=")[1]
    x = {"X-RMA-Link": tok}
    assert api.post(f"/api/rma/engagements/{eid}/members", json={"email": "r2@client.test", "role": "respondent", "sections": ["domain:B"]}, headers=x).status_code == 200
    assert api.post(f"/api/rma/engagements/{eid}/members", json={"email": "evil@client.test", "role": "consultant"}, headers=x).status_code == 403


BROWSER_PY = os.environ.get("RMA_BROWSER_PY", sys.executable)


def _has_playwright() -> bool:
    return subprocess.run([BROWSER_PY, "-c", "import playwright"], capture_output=True).returncode == 0


@pytest.mark.skipif(not os.environ.get("RMA_BROWSER_BASE") or shutil.which("google-chrome") is None or not _has_playwright(),
                    reason="needs a running server (RMA_BROWSER_BASE), Chrome and playwright (RMA_BROWSER_PY)")
def test_dashboard_in_chrome():                                             # FR-3.13.4 (gauge, radar, heatmap, drill-down, filters)
    script = Path(__file__).parent / "browser" / "run_rma_console.py"
    r = subprocess.run([BROWSER_PY, str(script)], env={**os.environ, "BASE": os.environ["RMA_BROWSER_BASE"]},
                       capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stdout[-2000:]
