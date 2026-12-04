"""Live chain: DeploySmart engine -> SmartTasks bridge -> SuiteCRM 8 (not collected by pytest).

  DS=http://127.0.0.1:8095 ADMIN=... CRM_BASE=http://127.0.0.1:8080 CRM_ENV=/root/crm_bridge.env REP_A=<crm user id> \
  EVIDENCE=pdf|zip OUT=/tmp/chain python engine/tests/live/run_crm_bridge_live.py

The engine runs with DS_CRM=bridge and the bridge client credentials; the bridge has a rep routing for topic "security"
in German. Every effect is read back from SuiteCRM through its V8 API.
"""
import json
import os
import sys
import time
import urllib.parse
import urllib.request
import uuid

DS, ADMIN = os.environ.get("DS", "http://127.0.0.1:8095"), os.environ["ADMIN"]
CRM, REP_A = os.environ.get("CRM_BASE", "http://127.0.0.1:8080"), os.environ["REP_A"]
EVIDENCE, OUT = os.environ.get("EVIDENCE", "pdf"), os.environ.get("OUT", "/tmp/chain")
os.makedirs(OUT, exist_ok=True)
RUN = uuid.uuid4().hex[:6]
EMAIL = f"chain.{RUN}@kunde.example"
checks = {}


def check(name, ok, detail=""):
    checks[name] = {"ok": bool(ok), "detail": str(detail)[:300]}
    print(("PASS " if ok else "FAIL ") + name + (f"  ({str(detail)[:150]})" if detail else ""), flush=True)


def ds(method, path, body=None, form=None, admin=False):
    data, h = None, {}
    if form is not None:
        data, h["Content-Type"] = urllib.parse.urlencode(form).encode(), "application/x-www-form-urlencoded"
    elif body is not None:
        data, h["Content-Type"] = json.dumps(body).encode(), "application/json"
    if admin:
        h["X-Admin-Token"] = ADMIN
    r = urllib.request.Request(DS + path, data=data, method=method, headers=h)
    try:
        with urllib.request.urlopen(r, timeout=120) as x:
            return x.status, json.loads(x.read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


env = dict(l.strip().split("=", 1) for l in open(os.environ.get("CRM_ENV", "/root/crm_bridge.env")) if "=" in l and not l.startswith("#"))


def crm(path):
    if not getattr(crm, "tok", None):
        r = urllib.request.Request(CRM + "/legacy/Api/access_token", method="POST", headers={"Content-Type": "application/json"},
                                   data=json.dumps({"grant_type": "password", "client_id": env["CRM_CLIENT_ID"], "client_secret": env["CRM_CLIENT_SECRET"],
                                                    "username": env["CRM_USERNAME"], "password": env["CRM_PASSWORD"]}).encode())
        crm.tok = json.loads(urllib.request.urlopen(r).read())["access_token"]
    r = urllib.request.Request(CRM + "/legacy/Api/V8" + path, headers={"Authorization": "Bearer " + crm.tok})
    try:
        return json.loads(urllib.request.urlopen(r, timeout=60).read() or b"{}")
    except urllib.error.HTTPError as e:
        return {"error": e.code}


def find(mod, field, value, fields):
    return crm(f"/module/{mod}?filter[{field}][eq]={urllib.parse.quote(value, safe='')}&fields[{mod}]={fields}").get("data") or []


def wait_for(fn, timeout=90):
    t = time.time()
    while time.time() - t < timeout:
        v = fn()
        if v:
            return v
        time.sleep(2)
    return fn()


def main():
    st, sl = ds("GET", "/api/slots?topic=security&lang=de")
    check("form offers rep slots from the bridge", st == 200 and sl.get("mode") == "bridge" and sl["slots"] and sl["slots"][0].get("token"),
          f"{len(sl.get('slots', []))} slots, mode {sl.get('mode')}")
    slot = sl["slots"][4]
    st, plan = ds("POST", "/api/suite/security/plan?lang=de", {"employees": 120, "industry": "Manufacturing", "region": "EU",
                                                               "ai_role": "both", "tools": ["m365"], "ai_uses": ["chatbot"]})
    answers = {q["id"]: (i % 3) for i, q in enumerate(q for d in plan["dimensions"] for q in d["questions"])}
    payload = {"assessment": "security", "consent": True, "call_start": slot["start_utc"], "call_token": slot["token"],
               "profile": {"email": EMAIL, "company": f"Kette GmbH {RUN}", "name": "Clara Kette", "lang": "de", "role": "CISO",
                           "goals": "FREETEXT-must-not-reach-crm"},
               "suite_profile": {"employees": 120, "industry": "Manufacturing", "region": "EU", "ai_role": "both", "tools": ["m365"],
                                 "ai_uses": ["chatbot"]}, "answers": answers, "followups": {}}
    st, r = ds("POST", "/api/assessments", form={"payload": json.dumps(payload)})
    check("customer submits with the slot token", st == 200 and r.get("id"), r)
    aid, tok = r["id"], r["token"]
    done = wait_for(lambda: (lambda a: a if a.get("status") in ("done", "review", "failed") else None)(ds("GET", f"/api/assessments/{aid}?t={tok}")[1]), 180)
    check("report produced", done and done.get("status") in ("done", "review"), (done or {}).get("status"))
    st, adm = ds("GET", f"/api/admin/assessments/{aid}", admin=True)
    bk = adm.get("booking") or {}
    check("booking confirmed by the bridge with a rep", bk.get("via") == "bridge" and bk.get("booking_id", "").startswith("bk_")
          and bk.get("rep", {}).get("display_name") == "Anna Berg", bk)
    job = wait_for(lambda: next((j for j in ds("GET", "/api/admin/crm", admin=True)[1]["outbox"]["jobs"]
                                 if j["ref"] == aid and j["op"] == "push" and j["status"] == "done"), None), 90)
    check("outbox pushed the assessment to the bridge", job, job)
    leads = wait_for(lambda: find("Leads", "email1", EMAIL, "status,assigned_user_id,ds_level_c,ds_score_c,ds_topics_c,description,lead_source"))
    lead = leads[0] if leads else {"attributes": {}}
    la = lead["attributes"]
    check("SuiteCRM lead with facts, owned by the booked rep", la.get("assigned_user_id") == REP_A and la.get("ds_level_c")
          and la.get("lead_source") == "DEPLOYSMART_ASSESSMENT" and la.get("ds_topics_c"), la)
    check("customer free text never reached the CRM", "FREETEXT" not in json.dumps(la))
    ass = find("ds_Assessment", "hub_key", f"deploysmart:assessment:{aid}", "evidence_mode,evidence_note_id,top_gaps,booking_start,lead_id,overall")
    aa = ass[0]["attributes"] if ass else {}
    check("ds_Assessment with evidence attached", aa.get("lead_id") == lead.get("id") and aa.get("evidence_mode") == "attach", aa)
    note = crm(f"/module/Notes/{aa.get('evidence_note_id')}?fields[Notes]=filename,file_mime_type").get("data", {}).get("attributes", {}) if aa else {}
    want = "application/zip" if EVIDENCE == "zip" else "application/pdf"
    check(f"evidence note is the {EVIDENCE} from DeploySmart", note.get("file_mime_type") == want, note)
    mtg = find("Meetings", "ds_booking_id_c", bk.get("booking_id", "-"), "assigned_user_id,date_start,parent_id,status")
    check("review call is a SuiteCRM meeting for the rep and the lead", mtg and mtg[0]["attributes"]["assigned_user_id"] == REP_A
          and mtg[0]["attributes"]["parent_id"] == lead.get("id") and mtg[0]["attributes"]["date_start"][:16] == slot["start_utc"][:16],
          mtg[0]["attributes"] if mtg else None)
    tasks = wait_for(lambda: [t for t in find("Tasks", "parent_id", lead.get("id", "-"), "name,description,assigned_user_id")
                              if t["attributes"]["name"].startswith(("Termin mit", "Prepare"))])
    check("journey: prepare-call task for the rep with the gaps", tasks and tasks[0]["attributes"]["assigned_user_id"] == REP_A
          and "/100" in tasks[0]["attributes"]["description"] and "-/100" not in tasks[0]["attributes"]["description"],
          tasks[0]["attributes"]["name"] if tasks else None)
    st, e = ds("POST", "/api/admin/erase", {"email": EMAIL}, admin=True)
    check("admin erase: local data gone, CRM erasure queued", st == 200 and e.get("assessments_deleted") == 1 and e.get("queued") == ["bridge"], e)
    gone = wait_for(lambda: not find("Leads", "email1", EMAIL, "id") and not find("ds_Assessment", "hub_key", f"deploysmart:assessment:{aid}", "id"), 90)
    check("erasure reached SuiteCRM through the bridge", gone)
    json.dump(checks, open(os.path.join(OUT, f"chain_{EVIDENCE}.json"), "w"), indent=1)
    bad = [k for k, v in checks.items() if not v["ok"]]
    print(f"\n{len(checks) - len(bad)}/{len(checks)} chain checks passed ({EVIDENCE})")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
