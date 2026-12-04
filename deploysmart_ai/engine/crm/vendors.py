"""Direct connectors for CRMs without the SmartTasks bridge. Each one:
  push(facts, pdf, zip_, owner)  person (dedupe by e-mail) -> facts note -> report attached -> task for the owner
  meeting(facts, start, end, owner) / cancel_meeting(id)    when DeploySmart itself runs the calendar (DS_BOOKING=routing)
  erase(email)                                              remove what DeploySmart created
  health()                                                  authenticate + one read
API versions (checked 2026-12): HubSpot date-based 2026-09 (DS_HUBSPOT_API_VERSION; "v3" for legacy paths),
Salesforce REST v67.0 (Summer '26), Pipedrive v2 for persons/activities/organizations (v1 for leads, notes, files),
Zoho CRM v8, Dynamics 365 Web API v9.2. Secrets are read from the environment variables named in the settings.
"""
from __future__ import annotations

import base64
import html
import json
import os
import time
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional
from urllib.parse import quote

from . import http
from .facts import summary_text
from .http import CRMError


def _env(name: str) -> str:
    v = os.environ.get(name, "")
    if not v:
        raise CRMError(f"{name} not set", 0, False)
    return v


def _iso(d: datetime) -> str:
    return d.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _due(hours: float = 24) -> datetime:
    return datetime.now(timezone.utc) + timedelta(hours=hours)


def _task_text(f: dict) -> tuple[str, str]:
    r = f["result"]
    gaps = "; ".join(g["title"] for g in r["top_gaps"][:3] if g["title"]) or "-"
    booked = (f.get("booking") or {}).get("start_utc")
    subj = (f"Prepare the review call with {f['person']['company']} ({booked[:16].replace('T', ' ')} UTC)" if booked else
            f"Review {f['title']} with {f['person']['company']} ({r['level']}, {r['overall']:.0f}/100)")
    return subj[:250], f"Talk about: {gaps}.\n\n" + summary_text(f)


class _Token:
    def __init__(self):
        self.v, self.exp = "", 0.0

    def get(self, fetch) -> str:
        if not self.v or self.exp < time.time():
            self.v, ttl = fetch()
            self.exp = time.time() + max(60, int(ttl or 3600) - 120)
        return self.v


# ───────────────────────────── HubSpot ─────────────────────────────
class HubSpot:
    name = "hubspot"
    BASE = "https://api.hubapi.com"
    ASSOC = {"notes": 202, "tasks": 204, "meetings": 200}       # HUBSPOT_DEFINED <object> -> contact

    def __init__(self, s):
        self.s, self.v = s, s.hubspot_api_version

    def _obj(self, t: str) -> str:
        return f"{self.BASE}/crm/{self.v}/objects/{t}" if self.v.startswith("v") else f"{self.BASE}/crm/objects/{self.v}/{t}"

    def _h(self) -> dict:
        return {"Authorization": f"Bearer {_env(self.s.hubspot_token_env)}"}

    def health(self) -> dict:
        http.call("GET", self._obj("contacts") + "?limit=1", headers=self._h())
        return {"ok": True}

    def _contact(self, f: dict, owner: Optional[str]) -> str:
        p = f["person"]
        found = http.call("POST", self._obj("contacts") + "/search", headers=self._h(), json_body={
            "filterGroups": [{"filters": [{"propertyName": "email", "operator": "EQ", "value": p["email"]}]}],
            "properties": ["email", "hubspot_owner_id", "lifecyclestage"], "limit": 1})
        props = {"firstname": p["first_name"], "lastname": p["last_name"], "company": p["company"], "jobtitle": p["role"],
                 "country": p["country"]}
        props = {k: v for k, v in props.items() if v}
        if found.get("results"):
            c = found["results"][0]
            if owner and not (c.get("properties") or {}).get("hubspot_owner_id"):
                props["hubspot_owner_id"] = owner
            http.call("PATCH", f"{self._obj('contacts')}/{c['id']}", headers=self._h(), json_body={"properties": props})
            return c["id"]
        props.update({"email": p["email"], "lifecyclestage": "lead", "hs_lead_status": "NEW", **({"hubspot_owner_id": owner} if owner else {})})
        return http.call("POST", self._obj("contacts"), headers=self._h(), json_body={"properties": props})["id"]

    def _assoc(self, t: str, cid: str) -> list:
        return [{"to": {"id": cid}, "types": [{"associationCategory": "HUBSPOT_DEFINED", "associationTypeId": self.ASSOC[t]}]}]

    def push(self, f: dict, pdf: Optional[bytes], zip_: Optional[bytes], owner: Optional[str] = None) -> dict:
        cid = self._contact(f, owner)
        att = []
        for name, blob, mime in (("report.pdf", pdf, "application/pdf"), ("evidence.zip", zip_, "application/zip")):
            if blob:
                up = http.call("POST", f"{self.BASE}/files/{self.v}/files", headers=self._h(), timeout=60,
                               files={"file": (f"{f['report_ref']}-{name}", blob, mime)},
                               data={"folderPath": "/deploysmart", "options": json.dumps({"access": "PRIVATE"})})
                att.append(str(up["id"]))
        note = http.call("POST", self._obj("notes"), headers=self._h(), json_body={
            "properties": {"hs_timestamp": _iso(datetime.now(timezone.utc)), "hs_note_body": html.escape(summary_text(f)).replace("\n", "<br>"),
                           **({"hs_attachment_ids": ";".join(att)} if att else {})}, "associations": self._assoc("notes", cid)})
        subj, body = _task_text(f)
        task = http.call("POST", self._obj("tasks"), headers=self._h(), json_body={
            "properties": {"hs_timestamp": _iso(_due()), "hs_task_subject": subj, "hs_task_body": body, "hs_task_status": "NOT_STARTED",
                           "hs_task_priority": "HIGH", **({"hubspot_owner_id": owner} if owner else {})},
            "associations": self._assoc("tasks", cid)})
        return {"contact": cid, "note": note.get("id"), "task": task.get("id"), "files": att}

    def meeting(self, f: dict, start: datetime, end: datetime, owner: Optional[str]) -> str:
        cid = self._contact(f, owner)
        return http.call("POST", self._obj("meetings"), headers=self._h(), json_body={
            "properties": {"hs_timestamp": _iso(start), "hs_meeting_title": f"DeploySmart review call: {f['person']['company']}",
                           "hs_meeting_start_time": _iso(start), "hs_meeting_end_time": _iso(end), "hs_meeting_outcome": "SCHEDULED",
                           **({"hubspot_owner_id": owner} if owner else {})}, "associations": self._assoc("meetings", cid)})["id"]

    def cancel_meeting(self, mid: str) -> None:
        http.call("PATCH", f"{self._obj('meetings')}/{mid}", headers=self._h(), json_body={"properties": {"hs_meeting_outcome": "CANCELED"}})

    def erase(self, email: str) -> dict:
        http.call("POST", self._obj("contacts") + "/gdpr-delete", headers=self._h(), json_body={"objectId": email, "idProperty": "email"})
        return {"gdpr_delete": True}


# ───────────────────────────── Salesforce ─────────────────────────────
class Salesforce:
    name = "salesforce"

    def __init__(self, s):
        self.s, self.tok, self.inst = s, _Token(), s.sf_instance_url.rstrip("/")

    def _h(self) -> dict:
        def fetch():
            d = http.call("POST", f"{self.inst}/services/oauth2/token", data={
                "grant_type": "client_credentials", "client_id": _env(self.s.sf_client_id_env), "client_secret": _env(self.s.sf_client_secret_env)})
            self.inst = (d.get("instance_url") or self.inst).rstrip("/")
            return d["access_token"], 3600
        return {"Authorization": f"Bearer {self.tok.get(fetch)}"}

    def _b(self) -> str:
        return f"{self.inst}/services/data/{self.s.sf_api_version}"

    def health(self) -> dict:
        h = self._h()
        http.call("GET", self._b() + "/sobjects/Lead/describe", headers=h)
        return {"ok": True}

    def _q(self, soql: str) -> list:
        return http.call("GET", self._b() + "/query?q=" + quote(soql, safe=""), headers=self._h()).get("records") or []

    @staticmethod
    def _lit(v: str) -> str:
        return "'" + v.replace("\\", "\\\\").replace("'", "\\'") + "'"

    def _who(self, f: dict, owner: Optional[str]) -> tuple[str, str]:
        p = f["person"]
        c = self._q(f"SELECT Id FROM Contact WHERE Email = {self._lit(p['email'])} LIMIT 1")
        if c:
            return "Contact", c[0]["Id"]
        ld = self._q(f"SELECT Id, OwnerId FROM Lead WHERE Email = {self._lit(p['email'])} AND IsConverted = false "
                     f"ORDER BY CreatedDate DESC LIMIT 1")
        if ld:
            return "Lead", ld[0]["Id"]
        body = {"FirstName": p["first_name"] or None, "LastName": p["last_name"] or p["company"] or p["email"], "Email": p["email"],
                "Company": p["company"] or "Unknown", "Title": p["role"] or None, "Country": p["country"] or None,
                "LeadSource": "DeploySmart", "Description": summary_text(f)[:32000], **({"OwnerId": owner} if owner else {})}
        return "Lead", http.call("POST", self._b() + "/sobjects/Lead", headers=self._h(), json_body={k: v for k, v in body.items() if v})["id"]

    def push(self, f: dict, pdf: Optional[bytes], zip_: Optional[bytes], owner: Optional[str] = None) -> dict:
        kind, wid = self._who(f, owner)
        files = []
        for name, blob in (("report.pdf", pdf), ("evidence.zip", zip_)):
            if blob:
                files.append(http.call("POST", self._b() + "/sobjects/ContentVersion", headers=self._h(), timeout=60, json_body={
                    "Title": f"DeploySmart {f['report_ref']} {name}", "PathOnClient": name, "VersionData": base64.b64encode(blob).decode(),
                    "FirstPublishLocationId": wid})["id"])
        subj, body = _task_text(f)
        task = http.call("POST", self._b() + "/sobjects/Task", headers=self._h(), json_body={
            "Subject": subj, "Description": body[:32000], "ActivityDate": _due().strftime("%Y-%m-%d"), "Priority": "High",
            "Status": "Not Started", "WhoId": wid, **({"OwnerId": owner} if owner else {})})
        return {kind.lower(): wid, "task": task["id"], "files": files}

    def meeting(self, f: dict, start: datetime, end: datetime, owner: Optional[str]) -> str:
        _, wid = self._who(f, owner)
        return http.call("POST", self._b() + "/sobjects/Event", headers=self._h(), json_body={
            "Subject": f"DeploySmart review call: {f['person']['company']}", "StartDateTime": _iso(start), "EndDateTime": _iso(end),
            "WhoId": wid, **({"OwnerId": owner} if owner else {})})["id"]

    def cancel_meeting(self, mid: str) -> None:
        http.call("DELETE", self._b() + f"/sobjects/Event/{mid}", headers=self._h(), ok=(200, 204, 404))

    def erase(self, email: str) -> dict:
        n = 0
        for r in self._q(f"SELECT Id FROM Lead WHERE Email = {self._lit(email)} AND LeadSource = 'DeploySmart'"):
            http.call("DELETE", self._b() + f"/sobjects/Lead/{r['Id']}", headers=self._h(), ok=(200, 204, 404))
            n += 1
        return {"leads_deleted": n}


# ───────────────────────────── Pipedrive ─────────────────────────────
class Pipedrive:
    name = "pipedrive"

    def __init__(self, s):
        self.s, self.base = s, f"https://{s.pipedrive_domain}.pipedrive.com/api"

    def _h(self) -> dict:
        return {"x-api-token": _env(self.s.pipedrive_token_env)}

    def health(self) -> dict:
        http.call("GET", self.base + "/v1/users/me", headers=self._h())
        return {"ok": True}

    def _person(self, f: dict, owner: Optional[str]) -> tuple[int, Optional[int]]:
        p = f["person"]
        s = http.call("GET", self.base + "/v2/persons/search?term=" + quote(p["email"]) + "&fields=email&exact_match=true", headers=self._h())
        items = ((s.get("data") or {}).get("items") or [])
        org = None
        if p["company"]:
            o = http.call("GET", self.base + "/v2/organizations/search?term=" + quote(p["company"]) + "&exact_match=true", headers=self._h())
            oi = (o.get("data") or {}).get("items") or []
            org = oi[0]["item"]["id"] if oi else http.call("POST", self.base + "/v2/organizations", headers=self._h(),
                                                            json_body={"name": p["company"][:255]})["data"]["id"]
        if items:
            return items[0]["item"]["id"], org
        body = {"name": f"{p['first_name']} {p['last_name']}".strip() or p["email"], "emails": [{"value": p["email"], "primary": True, "label": "work"}],
                **({"org_id": org} if org else {}), **({"owner_id": int(owner)} if owner else {})}
        return http.call("POST", self.base + "/v2/persons", headers=self._h(), json_body=body)["data"]["id"], org

    def push(self, f: dict, pdf: Optional[bytes], zip_: Optional[bytes], owner: Optional[str] = None) -> dict:
        pid, org = self._person(f, owner)
        lead = http.call("POST", self.base + "/v1/leads", headers=self._h(), json_body={
            "title": f"DeploySmart {f['title']}: {f['person']['company'] or f['person']['email']}"[:255], "person_id": pid,
            **({"organization_id": org} if org else {}), **({"owner_id": int(owner)} if owner else {})})["data"]["id"]
        note = http.call("POST", self.base + "/v1/notes", headers=self._h(), json_body={
            "content": html.escape(summary_text(f)).replace("\n", "<br>"), "lead_id": lead, "person_id": pid})["data"]["id"]
        files = []
        for name, blob, mime in (("report.pdf", pdf, "application/pdf"), ("evidence.zip", zip_, "application/zip")):
            if blob:
                files.append(http.call("POST", self.base + "/v1/files", headers=self._h(), timeout=60,
                                       files={"file": (f"{f['report_ref']}-{name}", blob, mime)}, data={"person_id": str(pid)})["data"]["id"])
        subj, body = _task_text(f)
        due = _due()
        act = http.call("POST", self.base + "/v2/activities", headers=self._h(), json_body={
            "subject": subj, "type": "task", "due_date": due.strftime("%Y-%m-%d"), "note": html.escape(body).replace("\n", "<br>"),
            "lead_id": lead, "participants": [{"person_id": pid, "primary": True}], **({"owner_id": int(owner)} if owner else {})})["data"]["id"]
        return {"person": pid, "lead": lead, "note": note, "files": files, "activity": act}

    def meeting(self, f: dict, start: datetime, end: datetime, owner: Optional[str]) -> str:
        pid, _ = self._person(f, owner)
        mins = int((end - start).total_seconds() // 60)
        return str(http.call("POST", self.base + "/v2/activities", headers=self._h(), json_body={
            "subject": f"DeploySmart review call: {f['person']['company']}", "type": "meeting", "due_date": start.strftime("%Y-%m-%d"),
            "due_time": start.strftime("%H:%M"), "duration": f"{mins // 60:02d}:{mins % 60:02d}",
            "participants": [{"person_id": pid, "primary": True}], **({"owner_id": int(owner)} if owner else {})})["data"]["id"])

    def cancel_meeting(self, mid: str) -> None:
        http.call("DELETE", self.base + f"/v2/activities/{mid}", headers=self._h(), ok=(200, 204, 404))

    def erase(self, email: str) -> dict:
        s = http.call("GET", self.base + "/v2/persons/search?term=" + quote(email) + "&fields=email&exact_match=true", headers=self._h())
        n = 0
        for it in (s.get("data") or {}).get("items") or []:
            http.call("DELETE", self.base + f"/v2/persons/{it['item']['id']}", headers=self._h(), ok=(200, 204, 404))
            n += 1
        return {"persons_deleted": n}


# ───────────────────────────── Zoho CRM ─────────────────────────────
class Zoho:
    name = "zoho"

    def __init__(self, s):
        self.s, self.tok = s, _Token()
        self.api, self.acc = s.zoho_api_domain.rstrip("/"), s.zoho_accounts_url.rstrip("/")

    def _h(self) -> dict:
        def fetch():
            d = http.call("POST", f"{self.acc}/oauth/v2/token", data={
                "grant_type": "refresh_token", "client_id": _env(self.s.zoho_client_id_env),
                "client_secret": _env(self.s.zoho_client_secret_env), "refresh_token": _env(self.s.zoho_refresh_token_env)})
            if not d.get("access_token"):
                raise CRMError(f"zoho token: {d.get('error', 'no token')}", 401, False)
            return d["access_token"], d.get("expires_in", 3600)
        return {"Authorization": f"Zoho-oauthtoken {self.tok.get(fetch)}"}

    def _b(self) -> str:
        return f"{self.api}/crm/v8"

    def health(self) -> dict:
        http.call("GET", self._b() + "/users?type=CurrentUser", headers=self._h())
        return {"ok": True}

    def _lead(self, f: dict, owner: Optional[str]) -> str:
        p = f["person"]
        rec = {"Last_Name": p["last_name"] or p["company"] or p["email"], "First_Name": p["first_name"] or None, "Email": p["email"],
               "Company": p["company"] or None, "Designation": p["role"] or None, "Country": p["country"] or None,
               "Lead_Source": "DeploySmart", "Description": summary_text(f)[:32000], **({"Owner": {"id": owner}} if owner else {})}
        d = http.call("POST", self._b() + "/Leads/upsert", headers=self._h(), json_body={
            "data": [{k: v for k, v in rec.items() if v is not None}], "duplicate_check_fields": ["Email"]})
        row = (d.get("data") or [{}])[0]
        if row.get("status") != "success":
            raise CRMError(f"zoho upsert: {row.get('code')} {row.get('message')}", 422, False)
        return row["details"]["id"]

    def push(self, f: dict, pdf: Optional[bytes], zip_: Optional[bytes], owner: Optional[str] = None) -> dict:
        lid = self._lead(f, owner)
        files = []
        for name, blob, mime in (("report.pdf", pdf, "application/pdf"), ("evidence.zip", zip_, "application/zip")):
            if blob:
                d = http.call("POST", self._b() + f"/Leads/{lid}/Attachments", headers=self._h(), timeout=60,
                              files={"file": (f"{f['report_ref']}-{name}", blob, mime)})
                files.append(((d.get("data") or [{}])[0].get("details") or {}).get("id"))
        subj, body = _task_text(f)
        t = http.call("POST", self._b() + "/Tasks", headers=self._h(), json_body={"data": [{
            "Subject": subj, "Description": body[:32000], "Due_Date": _due().strftime("%Y-%m-%d"), "Priority": "High",
            "Status": "Not Started", "What_Id": {"id": lid}, "$se_module": "Leads", **({"Owner": {"id": owner}} if owner else {})}]})
        return {"lead": lid, "files": files, "task": ((t.get("data") or [{}])[0].get("details") or {}).get("id")}

    def meeting(self, f: dict, start: datetime, end: datetime, owner: Optional[str]) -> str:
        lid = self._lead(f, owner)
        d = http.call("POST", self._b() + "/Events", headers=self._h(), json_body={"data": [{
            "Event_Title": f"DeploySmart review call: {f['person']['company']}", "Start_DateTime": _iso(start).replace("Z", "+00:00"),
            "End_DateTime": _iso(end).replace("Z", "+00:00"), "What_Id": {"id": lid}, "$se_module": "Leads",
            **({"Owner": {"id": owner}} if owner else {})}]})
        return ((d.get("data") or [{}])[0].get("details") or {}).get("id")

    def cancel_meeting(self, mid: str) -> None:
        http.call("DELETE", self._b() + f"/Events?ids={quote(mid)}", headers=self._h(), ok=(200, 204))

    def erase(self, email: str) -> dict:
        d = http.call("GET", self._b() + "/Leads/search?email=" + quote(email), headers=self._h(), ok=(200, 204))
        ids = [r["id"] for r in (d or {}).get("data") or [] if r.get("Lead_Source") in (None, "DeploySmart")]
        if ids:
            http.call("DELETE", self._b() + "/Leads?ids=" + ",".join(ids), headers=self._h())
        return {"leads_deleted": len(ids)}


# ───────────────────────────── Dynamics 365 Sales ─────────────────────────────
class Dynamics:
    name = "dynamics"

    def __init__(self, s):
        self.s, self.tok, self.url = s, _Token(), s.dyn_url.rstrip("/")

    def _h(self) -> dict:
        def fetch():
            d = http.call("POST", f"https://login.microsoftonline.com/{quote(self.s.dyn_tenant, safe='')}/oauth2/v2.0/token", data={
                "grant_type": "client_credentials", "client_id": _env(self.s.dyn_client_id_env),
                "client_secret": _env(self.s.dyn_client_secret_env), "scope": f"{self.url}/.default"})
            return d["access_token"], d.get("expires_in", 3600)
        return {"Authorization": f"Bearer {self.tok.get(fetch)}", "OData-MaxVersion": "4.0", "OData-Version": "4.0",
                "Accept": "application/json", "Prefer": "return=representation"}

    def _b(self) -> str:
        return f"{self.url}/api/data/v9.2"

    def health(self) -> dict:
        http.call("GET", self._b() + "/WhoAmI", headers=self._h())
        return {"ok": True}

    def _lead(self, f: dict, owner: Optional[str]) -> str:
        p = f["person"]
        q = http.call("GET", self._b() + "/leads?$select=leadid&$top=1&$filter=" + quote(f"emailaddress1 eq '{p['email'].replace(chr(39), chr(39) * 2)}'"),
                      headers=self._h())
        if q.get("value"):
            return q["value"][0]["leadid"]
        body = {"firstname": p["first_name"] or None, "lastname": p["last_name"] or p["company"] or p["email"], "emailaddress1": p["email"],
                "companyname": p["company"] or None, "jobtitle": p["role"] or None, "address1_country": p["country"] or None,
                "subject": f"DeploySmart {f['title']}", "description": summary_text(f),
                **({"ownerid@odata.bind": f"/systemusers({owner})"} if owner else {})}
        return http.call("POST", self._b() + "/leads", headers=self._h(), json_body={k: v for k, v in body.items() if v})["leadid"]

    def push(self, f: dict, pdf: Optional[bytes], zip_: Optional[bytes], owner: Optional[str] = None) -> dict:
        lid = self._lead(f, owner)
        notes = []
        for name, blob, mime in (("report.pdf", pdf, "application/pdf"), ("evidence.zip", zip_, "application/zip")):
            if blob:
                notes.append(http.call("POST", self._b() + "/annotations", headers=self._h(), timeout=60, json_body={
                    "subject": f"DeploySmart {f['report_ref']} {name}", "filename": f"{f['report_ref']}-{name}", "mimetype": mime,
                    "documentbody": base64.b64encode(blob).decode(), "objectid_lead@odata.bind": f"/leads({lid})"}).get("annotationid"))
        subj, body = _task_text(f)
        t = http.call("POST", self._b() + "/tasks", headers=self._h(), json_body={
            "subject": subj, "description": body, "scheduledend": _iso(_due()), "prioritycode": 2,
            "regardingobjectid_lead_task@odata.bind": f"/leads({lid})", **({"ownerid@odata.bind": f"/systemusers({owner})"} if owner else {})})
        return {"lead": lid, "notes": notes, "task": t.get("activityid")}

    def meeting(self, f: dict, start: datetime, end: datetime, owner: Optional[str]) -> str:
        lid = self._lead(f, owner)
        return http.call("POST", self._b() + "/appointments", headers=self._h(), json_body={
            "subject": f"DeploySmart review call: {f['person']['company']}", "scheduledstart": _iso(start), "scheduledend": _iso(end),
            "regardingobjectid_lead_appointment@odata.bind": f"/leads({lid})",
            **({"ownerid@odata.bind": f"/systemusers({owner})"} if owner else {})}).get("activityid")

    def cancel_meeting(self, mid: str) -> None:
        http.call("DELETE", self._b() + f"/appointments({mid})", headers=self._h(), ok=(200, 204, 404))

    def erase(self, email: str) -> dict:
        q = http.call("GET", self._b() + "/leads?$select=leadid&$filter=" + quote(f"emailaddress1 eq '{email.replace(chr(39), chr(39) * 2)}'"),
                      headers=self._h())
        for r in q.get("value") or []:
            http.call("DELETE", self._b() + f"/leads({r['leadid']})", headers=self._h(), ok=(200, 204, 404))
        return {"leads_deleted": len(q.get("value") or [])}


# ───────────────────────────── generic webhook ─────────────────────────────
class Webhook:
    """Signed JSON POST for anything else (n8n, Make, Zapier, an in-house CRM). Header X-DeploySmart-Signature:
    t=<unix seconds>,v1=<hex HMAC-SHA256(secret, "<t>.<raw body>")>; reject if t is older than 5 minutes."""
    name = "webhook"

    def __init__(self, s):
        self.s = s

    def _post(self, event: str, data: dict) -> dict:
        import hashlib
        import hmac
        body = json.dumps({"event": event, "sent_at": _iso(datetime.now(timezone.utc)), "data": data}, ensure_ascii=False, default=str).encode()
        t = str(int(time.time()))
        sig = hmac.new(_env(self.s.webhook_secret_env).encode(), t.encode() + b"." + body, hashlib.sha256).hexdigest()
        http.call("POST", self.s.webhook_url, content=body, headers={"Content-Type": "application/json",
                                                                     "X-DeploySmart-Signature": f"t={t},v1={sig}"})
        return {"event": event}

    def health(self) -> dict:
        return {"ok": bool(self.s.webhook_url and os.environ.get(self.s.webhook_secret_env)), "detail": "not called (no read endpoint)"}

    def push(self, f: dict, pdf: Optional[bytes], zip_: Optional[bytes], owner: Optional[str] = None) -> dict:
        return self._post("deploysmart.assessment.completed", {**f, "owner": owner,
                                                               "report_pdf_base64": base64.b64encode(pdf).decode() if pdf and self.s.webhook_include_files else None})

    def meeting(self, f: dict, start: datetime, end: datetime, owner: Optional[str]) -> str:
        self._post("deploysmart.booking.created", {"assessment_id": f["assessment_id"], "person": f["person"], "start": _iso(start),
                                                   "end": _iso(end), "owner": owner})
        return f"webhook:{f['assessment_id']}"

    def cancel_meeting(self, mid: str) -> None:
        self._post("deploysmart.booking.cancelled", {"meeting": mid})

    def erase(self, email: str) -> dict:
        return self._post("deploysmart.person.erase", {"email": email})


VENDORS: Dict[str, Any] = {c.name: c for c in (HubSpot, Salesforce, Pipedrive, Zoho, Dynamics, Webhook)}
