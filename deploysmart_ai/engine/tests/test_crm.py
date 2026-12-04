"""CRM integration of DeploySmart (engine/crm): facts (no free text), evidence zip, bridge signing, vendor request shapes
(HubSpot 2026-09, Salesforce v67.0, Pipedrive v2, Zoho v8, Dynamics v9.2, webhook), outbox retries, booking through the
bridge and through local routing, the customer form never failing on a CRM outage, admin routing/erase."""
import base64
import hashlib
import hmac
import io
import json
import os
import time
import zipfile
from datetime import datetime, timedelta, timezone

import pytest

from engine.tests.test_engine import _wait, client, env  # noqa: F401 - shared fixtures

UTC = timezone.utc


@pytest.fixture
def sett(env, tmp_path, monkeypatch):
    import dataclasses
    from engine import config
    s = dataclasses.replace(config.get_settings())       # a copy: never mutate the running app's settings
    s.data_dir = tmp_path
    s.public_url = "https://assess.example.com"
    for k, v in {"DS_BRIDGE_CLIENT_SECRET": "bridge-secret", "DS_HUBSPOT_TOKEN": "hs", "DS_SF_CLIENT_ID": "sfid", "DS_SF_CLIENT_SECRET": "sfs",
                 "DS_PIPEDRIVE_TOKEN": "pd", "DS_ZOHO_CLIENT_ID": "zi", "DS_ZOHO_CLIENT_SECRET": "zs", "DS_ZOHO_REFRESH_TOKEN": "zr",
                 "DS_DYN_CLIENT_ID": "di", "DS_DYN_CLIENT_SECRET": "ds", "DS_WEBHOOK_SECRET": "whsec"}.items():
        monkeypatch.setenv(k, v)
    s.bridge_url, s.sf_instance_url, s.pipedrive_domain = "https://bridge.example", "https://acme.my.salesforce.com", "acme"
    s.dyn_url, s.dyn_tenant, s.webhook_url = "https://acme.crm4.dynamics.com", "tenant-1", "https://hooks.example/ds"
    return s


class Rec:
    """Fake HTTP: records every call, answers from a route table (first matching prefix wins)."""
    def __init__(self, routes):
        self.calls, self.routes = [], routes

    def __call__(self, method, url, headers=None, json_body=None, data=None, content=None, files=None, timeout=20):
        self.calls.append({"method": method, "url": url, "headers": headers or {}, "json": json_body, "data": data,
                           "content": content, "files": files})
        for (m, prefix), resp in self.routes.items():
            if m == method and url.startswith(prefix):
                return resp(self.calls[-1]) if callable(resp) else resp
        return 200, {}

    def find(self, method, part):
        return [c for c in self.calls if c["method"] == method and part in c["url"]]


@pytest.fixture
def fake(monkeypatch):
    from engine.crm import http

    def install(routes):
        r = Rec(routes)
        monkeypatch.setattr(http, "request", r)
        return r
    return install


def record(env_s, **kw):
    """An assessment record as the store returns it, for the security assessment."""
    import random
    from engine import suite as S
    prof = {"employees": 120, "industry": "Manufacturing", "region": "EU", "ai_role": "both", "tools": ["m365"], "ai_uses": ["chatbot"]}
    pl = S.plan("security", prof)
    random.seed(3)
    ans = {q["id"]: random.choice([0, 1, 1, 2, 3]) for d in pl["dimensions"] for q in d["questions"]}
    res = S.score("security", prof, ans, {})
    pdf = env_s.data_dir / "r.pdf"
    pdf.write_bytes(b"%PDF-1.4\n%test\n%%EOF\n")
    a = {"id": "abc123def456", "token": "tok-xyz", "created": time.time(), "pdf": str(pdf), "answers": ans, "result": res,
         "profile": {"email": "lena@kunde.example", "name": "Lena Kunde", "company": "Kunde GmbH", "role": "CTO", "lang": "de",
                     "assessment": "security", "suite": {"employees": 120, "region": "EU"},
                     "goals": "SECRET free text the customer typed"}}
    a.update(kw)
    return a


# ───────────────────────── facts + evidence ─────────────────────────
def test_facts_are_facts_only_with_topics_and_report_link(sett):
    from engine.crm import facts
    a = record(sett)
    f = facts.build(a, sett.public_url)
    assert "SECRET" not in json.dumps(f) and "SECRET" not in facts.summary_text(f)
    assert f["person"] == {"email": "lena@kunde.example", "first_name": "Lena", "last_name": "Kunde", "company": "Kunde GmbH",
                           "role": "CTO", "country": "", "lang": "de"}
    assert f["profile"]["size_band"] == "medium" and f["result"]["level"] and f["result"]["top_gaps"]
    assert all(g["title"] and g["id"] for g in f["result"]["top_gaps"])
    assert {"owaspllm", "euaia"} & set(f["result"]["topics"]) and any(t.startswith("security.") for t in f["result"]["topics"])
    assert f["evidence"]["url"] == "https://assess.example.com/api/assessments/abc123def456/report.pdf?t=tok-xyz"


def test_evidence_zip_matches_the_bridge_format(sett):
    from engine.crm import facts
    a = record(sett)
    f = facts.build(a, sett.public_url)
    z = zipfile.ZipFile(io.BytesIO(facts.evidence_zip(a, f, b"%PDF-1.4 x", "1.3.0")))
    m = json.loads(z.read("manifest.json"))
    assert m["format"] == "evidence-zip/1" and len(m["facts"]) > 20
    assert all(all(x.get(k) not in (None, "") for k in ("id", "claim", "as_of", "source_name", "retrieved_at")) for x in m["facts"])
    for fl in m["files"]:
        assert hashlib.sha256(z.read(fl["path"])).hexdigest() == fl["sha256"]
    assert "SECRET" not in z.read("files/assessment.json").decode()
    assert any(x["id"].startswith("answer.") and "maps_to" in x for x in m["facts"])


# ───────────────────────── bridge client ─────────────────────────
def test_bridge_requests_are_signed_like_the_hub(sett, fake):
    from engine.crm.bridge import Bridge
    r = fake({("GET", "https://bridge.example/api/v1/calendar/slots"): (200, {"slots": []})})
    Bridge(sett.bridge_url, "deploysmart").slots("security", "de")
    c = r.calls[0]
    h = c["headers"]
    path = "/api/v1/calendar/slots?topic=security&lang=de"
    exp = hmac.new(b"bridge-secret", f"{h['x-ts']}.GET.{path}.{h['x-idempotency-key']}.{hashlib.sha256(b'').hexdigest()}".encode(),
                   hashlib.sha256).hexdigest()
    assert c["url"].endswith(path) and h["x-client-id"] == "deploysmart" and h["x-signature"] == exp
    assert "bridge-secret" not in json.dumps(c, default=str)


# ───────────────────────── vendor request shapes ─────────────────────────
def test_hubspot_2026_09_paths_associations_files_and_gdpr(sett, fake):
    from engine.crm import facts
    from engine.crm.vendors import HubSpot
    B = "https://api.hubapi.com"
    r = fake({("POST", f"{B}/crm/objects/2026-09/contacts/search"): (200, {"results": []}),
              ("POST", f"{B}/crm/objects/2026-09/contacts"): (201, {"id": "c1"}),
              ("POST", f"{B}/files/2026-09/files"): (201, {"id": 77}),
              ("POST", f"{B}/crm/objects/2026-09/notes"): (201, {"id": "n1"}),
              ("POST", f"{B}/crm/objects/2026-09/tasks"): (201, {"id": "t1"})})
    a = record(sett)
    out = HubSpot(sett).push(facts.build(a, sett.public_url), b"%PDF", None, owner="901")
    assert out == {"contact": "c1", "note": "n1", "task": "t1", "files": ["77"]}
    create = r.find("POST", "/contacts")[1]["json"]["properties"]
    assert create["email"] == "lena@kunde.example" and create["hubspot_owner_id"] == "901" and create["lifecyclestage"] == "lead"
    note = r.find("POST", "/notes")[0]["json"]
    assert note["associations"][0]["types"][0]["associationTypeId"] == 202 and note["properties"]["hs_attachment_ids"] == "77"
    task = r.find("POST", "/tasks")[0]["json"]
    assert task["associations"][0]["types"][0]["associationTypeId"] == 204 and task["properties"]["hs_task_priority"] == "HIGH"
    up = r.find("POST", "/files/2026-09/files")[0]
    assert json.loads(up["data"]["options"])["access"] == "PRIVATE"
    assert all(c["headers"]["Authorization"] == "Bearer hs" for c in r.calls)
    HubSpot(sett).erase("lena@kunde.example")
    assert r.find("POST", "/contacts/gdpr-delete")[0]["json"] == {"objectId": "lena@kunde.example", "idProperty": "email"}
    sett.hubspot_api_version = "v3"
    assert HubSpot(sett)._obj("contacts") == f"{B}/crm/v3/objects/contacts"


def test_salesforce_client_credentials_soql_escaping_and_files(sett, fake):
    from engine.crm import facts
    from engine.crm.vendors import Salesforce
    I = "https://acme.my.salesforce.com"
    r = fake({("POST", f"{I}/services/oauth2/token"): (200, {"access_token": "sf-tok", "instance_url": I}),
              ("GET", f"{I}/services/data/v67.0/query"): (200, {"records": []}),
              ("POST", f"{I}/services/data/v67.0/sobjects/Lead"): (201, {"id": "00Q1"}),
              ("POST", f"{I}/services/data/v67.0/sobjects/ContentVersion"): (201, {"id": "068A"}),
              ("POST", f"{I}/services/data/v67.0/sobjects/Task"): (201, {"id": "00T1"})})
    a = record(sett)
    a["profile"]["email"] = "o'brien@kunde.example"
    out = Salesforce(sett).push(facts.build(a, sett.public_url), b"%PDF-1", None, owner="005X")
    assert out == {"lead": "00Q1", "task": "00T1", "files": ["068A"]}
    tok = r.calls[0]
    assert tok["data"] == {"grant_type": "client_credentials", "client_id": "sfid", "client_secret": "sfs"}
    q = [c["url"] for c in r.find("GET", "/query")]
    assert all("o%5C%27brien" in u for u in q)                    # o\'brien: the quote cannot end the SOQL literal
    lead = r.find("POST", "/sobjects/Lead")[0]["json"]
    assert lead["LeadSource"] == "DeploySmart" and lead["OwnerId"] == "005X" and lead["Company"] == "Kunde GmbH"
    cv = r.find("POST", "/ContentVersion")[0]["json"]
    assert base64.b64decode(cv["VersionData"]) == b"%PDF-1" and cv["FirstPublishLocationId"] == "00Q1"
    assert len([c for c in r.calls if "oauth2/token" in c["url"]]) == 1   # token cached


def test_pipedrive_v2_persons_activities_and_v1_leads_notes_files(sett, fake):
    from engine.crm import facts
    from engine.crm.vendors import Pipedrive
    B = "https://acme.pipedrive.com/api"
    r = fake({("GET", f"{B}/v2/persons/search"): (200, {"data": {"items": []}}),
              ("GET", f"{B}/v2/organizations/search"): (200, {"data": {"items": []}}),
              ("POST", f"{B}/v2/organizations"): (201, {"data": {"id": 5}}),
              ("POST", f"{B}/v2/persons"): (201, {"data": {"id": 9}}),
              ("POST", f"{B}/v1/leads"): (201, {"data": {"id": "lead-uuid"}}),
              ("POST", f"{B}/v1/notes"): (201, {"data": {"id": 3}}),
              ("POST", f"{B}/v1/files"): (201, {"data": {"id": 4}}),
              ("POST", f"{B}/v2/activities"): (201, {"data": {"id": 11}})})
    out = Pipedrive(sett).push(facts.build(record(sett), sett.public_url), b"%PDF", None, owner="42")
    assert out == {"person": 9, "lead": "lead-uuid", "note": 3, "files": [4], "activity": 11}
    p = r.find("POST", "/v2/persons")[0]["json"]
    assert p["emails"][0]["value"] == "lena@kunde.example" and p["org_id"] == 5 and p["owner_id"] == 42
    act = r.find("POST", "/v2/activities")[0]["json"]
    assert act["participants"] == [{"person_id": 9, "primary": True}] and act["lead_id"] == "lead-uuid" and act["type"] == "task"
    assert all(c["headers"]["x-api-token"] == "pd" for c in r.calls) and not r.find("GET", "/v1/persons")


def test_zoho_v8_upsert_attachment_task(sett, fake):
    from engine.crm import facts
    from engine.crm.vendors import Zoho
    A, Z = "https://www.zohoapis.eu/crm/v8", "https://accounts.zoho.eu"
    r = fake({("POST", f"{Z}/oauth/v2/token"): (200, {"access_token": "z-tok", "expires_in": 3600}),
              ("POST", f"{A}/Leads/upsert"): (200, {"data": [{"status": "success", "details": {"id": "L1"}}]}),
              ("POST", f"{A}/Leads/L1/Attachments"): (200, {"data": [{"details": {"id": "AT1"}}]}),
              ("POST", f"{A}/Tasks"): (201, {"data": [{"details": {"id": "T1"}}]})})
    out = Zoho(sett).push(facts.build(record(sett), sett.public_url), b"%PDF", None)
    assert out == {"lead": "L1", "files": ["AT1"], "task": "T1"}
    up = r.find("POST", "/Leads/upsert")[0]
    assert up["json"]["duplicate_check_fields"] == ["Email"] and up["headers"]["Authorization"] == "Zoho-oauthtoken z-tok"
    t = r.find("POST", "/Tasks")[0]["json"]["data"][0]
    assert t["What_Id"] == {"id": "L1"} and t["$se_module"] == "Leads"
    r.routes[("POST", f"{A}/Leads/upsert")] = (200, {"data": [{"status": "error", "code": "MANDATORY_NOT_FOUND", "message": "x"}]})
    from engine.crm.http import CRMError
    with pytest.raises(CRMError) as e:
        Zoho(sett).push(facts.build(record(sett), sett.public_url), None, None)
    assert e.value.retry is False


def test_dynamics_odata_escaping_annotations_and_task_binding(sett, fake):
    from engine.crm import facts
    from engine.crm.vendors import Dynamics
    D = "https://acme.crm4.dynamics.com/api/data/v9.2"
    r = fake({("POST", "https://login.microsoftonline.com/tenant-1/oauth2/v2.0/token"): (200, {"access_token": "d-tok"}),
              ("GET", f"{D}/leads"): (200, {"value": []}), ("POST", f"{D}/leads"): (201, {"leadid": "LD1"}),
              ("POST", f"{D}/annotations"): (201, {"annotationid": "AN1"}), ("POST", f"{D}/tasks"): (201, {"activityid": "TK1"})})
    a = record(sett)
    a["profile"]["email"] = "o'brien@kunde.example"
    out = Dynamics(sett).push(facts.build(a, sett.public_url), b"%PDF", None, owner="su-1")
    assert out == {"lead": "LD1", "notes": ["AN1"], "task": "TK1"}
    assert "o%27%27brien" in r.find("GET", "/leads")[0]["url"]           # OData doubles the quote
    assert r.calls[0]["data"]["scope"] == "https://acme.crm4.dynamics.com/.default"
    t = r.find("POST", "/tasks")[0]["json"]
    assert t["regardingobjectid_lead_task@odata.bind"] == "/leads(LD1)" and t["ownerid@odata.bind"] == "/systemusers(su-1)"
    n = r.find("POST", "/annotations")[0]["json"]
    assert n["objectid_lead@odata.bind"] == "/leads(LD1)" and base64.b64decode(n["documentbody"]) == b"%PDF"


def test_webhook_is_signed(sett, fake):
    from engine.crm import facts
    from engine.crm.vendors import Webhook
    r = fake({})
    Webhook(sett).push(facts.build(record(sett), sett.public_url), b"%PDF", None)
    c = r.calls[0]
    t, v1 = (x.split("=", 1)[1] for x in c["headers"]["X-DeploySmart-Signature"].split(","))
    assert hmac.new(b"whsec", t.encode() + b"." + c["content"], hashlib.sha256).hexdigest() == v1
    body = json.loads(c["content"])
    assert body["event"] == "deploysmart.assessment.completed" and body["data"]["report_pdf_base64"] is None


# ───────────────────────── outbox ─────────────────────────
def test_outbox_retries_backs_off_and_parks_non_retryable(sett):
    from engine.crm.http import CRMError
    from engine.crm.outbox import Outbox
    ob = Outbox(sett.data_dir / "ob.db")
    j1 = ob.enqueue("hubspot", "push", "a1", {"aid": "a1"})
    assert ob.enqueue("hubspot", "push", "a1", {"aid": "a1"}) == j1            # one job per (connector, op, ref)
    ob.enqueue("zoho", "push", "a1", {"aid": "a1"})
    seen = []

    def handler(j):
        seen.append(j["connector"])
        if j["connector"] == "hubspot":
            raise CRMError("down", 503, True)
        raise CRMError("bad field", 400, False)
    assert ob.run_once(handler) == {"done": 0, "failed": 2}
    hs, zo = ob.get("hubspot", "push", "a1"), ob.get("zoho", "push", "a1")
    assert hs["status"] == "pending" and hs["next_at"] > time.time() + 20 and zo["status"] == "dead"
    assert ob.run_once(handler) == {"done": 0, "failed": 0}                     # backing off
    assert ob.retry(hs["id"]) and ob.run_once(lambda j: {"ok": 1})["done"] == 1


# ───────────────────────── local routing (no bridge) ─────────────────────────
def _local_routing(c, **extra):
    every = {d: [["00:00", "24:00"]] for d in ("mon", "tue", "wed", "thu", "fri", "sat", "sun")}
    doc = {"defaults": {"duration_min": 30, "step_min": 30, "buffer_min": 0, "notice_hours": 1, "horizon_days": 7, "max_per_day": 10},
           "reps": [{"id": "max", "crm_user_id": "901", "display_name": "Max", "timezone": "Europe/Berlin", "hours": every,
                     "topics": ["security"], "languages": ["de"], "sources": ["deploysmart"], **extra}]}
    return c.save_routing(doc, 0)


def test_local_routing_books_and_queues_the_crm_meeting(sett, fake):
    from engine.crm import CRM
    from engine.crm.http import CRMError
    from engine.store import Store
    sett.crm, sett.booking = "hubspot", "auto"
    st = Store(sett.data_dir / "x.db")
    c = CRM(sett, st)
    assert c.booking == "fixed"
    _local_routing(c)
    assert c.booking == "routing"
    out = c.slots("security", "de")
    visible = json.dumps([{k: v for k, v in x.items() if k != "token"} for x in out["slots"]] + [{k: v for k, v in out.items() if k != "slots"}])
    assert out["slots"] and "max" not in visible.lower() and "901" not in visible and c.slots("security", "en")["slots"] == []
    assert all("max" not in json.loads(base64.urlsafe_b64decode(x["token"].split(".")[0] + "==")).__repr__().lower() for x in out["slots"])
    tok = out["slots"][2]["token"]
    b = c.book(tok, {"email": "lena@kunde.example", "name": "Lena Kunde"}, "aid1", "security")
    assert b["rep"]["display_name"] == "Max" and b["owner"] == "901"
    assert c.outbox.get("hubspot", "meeting", "aid1")["status"] == "pending"
    with pytest.raises(CRMError) as e:
        c.book(tok, {"email": "other@x.example", "name": "O"}, "aid2", "security")
    assert e.value.status == 409
    with pytest.raises(CRMError):
        c.save_routing({"reps": [{"id": "x", "crm_user_id": "1", "display_name": "<b>", "timezone": "Europe/Berlin"}]}, 1)


# ───────────────────────── the app: form, booking, outage, admin ─────────────────────────
@pytest.fixture
def app_crm(client, sett, monkeypatch):
    """The running app with a CRM in bridge mode whose bridge is a fake."""
    import engine.app as appmod
    from engine.crm import CRM
    sett.crm, sett.booking, sett.data_dir = "bridge", "auto", appmod.s.data_dir
    c = CRM(sett, appmod.store)
    monkeypatch.setattr(appmod, "crm", c)
    monkeypatch.setattr(appmod.pipeline, "HOOKS", [c.report_ready])
    return c


def _payload(**kw):
    d = {"assessment": "innovation", "consent": True, "profile": {"email": "lena@kunde.example", "company": "Kunde GmbH", "name": "Lena Kunde", "lang": "de"},
         "suite_profile": {"employees": 8}, "answers": {"inn_l1": 2}, "followups": {}}
    d.update(kw)
    return {"payload": json.dumps(d)}


def test_form_books_through_the_bridge_and_pushes_after_the_report(client, app_crm, fake):
    start = (datetime.now(UTC) + timedelta(days=2)).strftime("%Y-%m-%dT10:00:00Z")
    r = fake({("GET", "https://bridge.example/api/v1/calendar/slots"): (200, {"slots": [{"start": start, "end": start, "token": "T1"}], "duration_min": 30}),
              ("POST", "https://bridge.example/api/v1/calendar/book"): (200, {"booking_id": "bk_1", "start": start, "end": start,
                                                                              "rep": {"display_name": "Anna Berg"}}),
              ("POST", "https://bridge.example/api/v1/evidence/"): (200, {"ok": True}),
              ("POST", "https://bridge.example/api/v1/leads/assessment"): (200, {"lead": {"id": "L1"}, "evidence": {"mode": "attach"}, "journey_runs": ["j"]})})
    sl = client.get("/api/slots", params={"topic": "innovation", "lang": "de"}).json()
    assert sl["mode"] == "bridge" and sl["slots"][0] == {"start_utc": start, "token": "T1", "date": start[:10]}
    assert "topic=innovation&lang=de" in r.find("GET", "/calendar/slots")[0]["url"]
    res = client.post("/api/assessments", data=_payload(call_start=start, call_token="T1"))
    assert res.status_code == 200, res.text
    aid = res.json()["id"]
    book = json.loads(r.find("POST", "/calendar/book")[0]["content"])
    assert book["token"] == "T1" and book["person"]["email"] == "lena@kunde.example" and book["assessment_ref"] == aid
    assert "SECRET" not in json.dumps(book)
    a = _wait(client, aid, res.json()["token"])
    import engine.app as appmod
    rec = appmod.store.get(aid)
    assert rec["booking"]["booking_id"] == "bk_1" and rec["booking"]["rep"]["display_name"] == "Anna Berg"
    job = app_crm.outbox.get("bridge", "push", aid)
    assert job and job["status"] == "pending", (a.get("status"), app_crm.outbox.list(), [e["message"] for e in appmod.store.events(aid)])
    assert app_crm.outbox.run_once(app_crm.handle)["done"] == 1
    sent = json.loads(r.find("POST", "/leads/assessment")[0]["content"])
    assert sent["booking"] == {"booking_id": "bk_1", "start_utc": start} and sent["assessment"] == "innovation"
    assert r.find("POST", "/evidence/deploysmart/" + aid)[0]["headers"]["x-filename"].endswith(".pdf")


def test_taken_slot_returns_409_and_leaves_no_assessment(client, app_crm, fake):
    fake({("POST", "https://bridge.example/api/v1/calendar/book"): (409, {"detail": "this time was just taken"})})
    import engine.app as appmod
    before = len(appmod.store.list())
    res = client.post("/api/assessments", data=_payload(call_start="2030-01-01T10:00:00Z", call_token="T9"))
    assert res.status_code == 409 and "slot" in res.json()["error"] and len(appmod.store.list()) == before


def test_bridge_outage_never_fails_the_form(client, app_crm, fake, monkeypatch):
    import httpx
    from engine.crm import http as h

    def down(*a, **k):
        raise httpx.ConnectError("no route")
    monkeypatch.setattr(h, "request", down)
    sl = client.get("/api/slots", params={"topic": "innovation", "lang": "de"}).json()
    assert sl["mode"] == "fixed" and sl["slots"]                                  # DS_BOOKING_FALLBACK=1
    res = client.post("/api/assessments", data=_payload(call_start="2030-01-01T10:00:00Z", call_token="T2"))
    assert res.status_code == 200
    import engine.app as appmod
    aid = res.json()["id"]
    assert appmod.store.get(aid)["booking"]["status"] == "pending"
    assert app_crm.outbox.get("bridge", "book", aid)["status"] == "pending"


def test_admin_routing_and_erase(client, app_crm, fake, sett):
    H = {"X-Admin-Token": "test-admin-token"}
    fake({("GET", "https://bridge.example/api/v1/calendar/routing"): (200, {"routing": {"defaults": {}, "reps": []}, "version": 4}),
          ("GET", "https://bridge.example/api/v1/calendar/crm-users"): (200, {"users": [{"id": "u1", "name": "Anna Berg"}]}),
          ("PUT", "https://bridge.example/api/v1/calendar/routing"): (409, {"detail": "routing changed meanwhile (current version 5)"})})
    g = client.get("/api/admin/routing", headers=H).json()
    assert g["source"] == "bridge" and g["version"] == 4 and g["users"][0]["name"] == "Anna Berg" and "security" in g["topics"]
    p = client.put("/api/admin/routing", headers=H, json={"routing": {"reps": []}, "base_version": 4})
    assert p.status_code == 409 and "meanwhile" in p.json()["error"]
    assert client.get("/api/admin/routing").status_code in (401, 403)
    res = client.post("/api/assessments", data=_payload())
    aid = res.json()["id"]
    _wait(client, aid, res.json()["token"])
    e = client.post("/api/admin/erase", headers=H, json={"email": "LENA@kunde.example"}).json()
    import engine.app as appmod
    assert e["assessments_deleted"] >= 1 and e["queued"] == ["bridge"] and not appmod.store.by_email("lena@kunde.example")
    assert not (appmod.s.data_dir / "reports" / f"{aid}.pdf").exists()
    job = [j for j in app_crm.outbox.list(100)[1] if j["op"] == "erase"][0]
    assert job["connector"] == "bridge" and job["status"] == "pending"
