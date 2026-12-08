"""Front door (funnel) and Business Risk Starter tests."""
from __future__ import annotations

import json

import pytest

from engine import funnel as F
from engine import suite as S
from engine.tests.test_engine import _wait, client, env  # noqa: F401 - shared fixtures

LANGS = ["en", "de", "fr", "es", "vi", "zh", "ar"]


def _qids():
    return [q["id"] for dim in S.assessment("risk")["dimensions"] for q in dim["questions"]]


# ------------------------------------------------------------------ routing
def test_not_started_goes_to_the_starter():
    r = F.route("not_started")
    assert r["assessment"] == "risk" and r["href"] == "#/suite/risk"


@pytest.mark.parametrize("stage", ["started", "running"])
def test_started_without_concern_asks_which(stage):
    r = F.route(stage)
    assert r["path"] == "choose" and [o["concern"] for o in r["options"]] == list(F.CONCERNS)


def test_started_with_concern_goes_to_the_focused_assessment():
    assert F.route("running", "security")["href"] == "#/suite/security"
    assert F.route("started", "readiness")["href"] == "#/assess"


def test_unknown_values_fall_back_safely():
    assert F.route("banana")["assessment"] == "risk"
    assert F.route(None)["assessment"] == "risk"
    assert F.route("started", "nope")["path"] == "choose"


def test_clean_entry_keeps_enums_only():
    assert F.clean_entry({"stage": "started", "concern": "security", "x": "<b>"}) == {"stage": "started", "concern": "security"}
    assert F.clean_entry({"stage": "evil"}) is None and F.clean_entry("x") is None


def test_route_api(client):
    assert client.post("/api/funnel/route", json={"stage": "not_started"}).json()["href"] == "#/suite/risk"
    assert client.post("/api/funnel/route", json={"stage": "running", "concern": "governance"}).json()["href"] == "#/suite/governance"
    assert client.post("/api/funnel/route", content=b"x" * 3000).status_code == 413
    assert client.post("/api/funnel/route", content=b"[1]").status_code == 400
    assert client.get("/api/funnel").json()["starter"] == "risk"


# ------------------------------------------------------------------ definition
def test_risk_definition_is_valid_and_light():
    assert S.validate() == []
    assert len(_qids()) == 15
    pl = S.plan("risk", {"size_band": "micro"})
    assert pl["light"] is True and pl["tool_groups"] == []


@pytest.mark.parametrize("lang", LANGS)
def test_risk_translated_everywhere(client, lang):
    en = client.post("/api/suite/risk/plan", params={"lang": "en"}, json={"profile": {"size_band": "small"}}).json()
    pl = client.post("/api/suite/risk/plan", params={"lang": lang}, json={"profile": {"size_band": "small"}}).json()
    assert pl["light"] is True and len(pl["scale"]) == 5 and pl["content_coverage"] == 1.0
    assert len(pl["dimensions"]) == 5
    if lang != "en":
        assert pl["scale"][0]["label"] != en["scale"][0]["label"] if isinstance(pl["scale"][0], dict) else pl["scale"] != en["scale"]


# ------------------------------------------------------------------ scoring and next steps
def test_all_zero_is_unowned_with_high_risks():
    r = S.score("risk", {"size_band": "small"}, {})
    assert r["overall"] == 0
    assert {"rk_leavers", "rk_incident", "rk_backups"} <= {x["id"] for x in r["risks"]}
    ns = F.next_steps(r)
    assert ns["level"] == 0 and ns["fix_first"] and not ns["ready_for_ai"]


def test_all_four_is_covered_and_ready():
    r = S.score("risk", {"size_band": "small"}, {q: 4 for q in _qids()})
    assert r["overall"] == 100 and not r["risks"]
    ns = F.next_steps(r)
    assert ns["level"] == 2 and ns["ready_for_ai"] and ns["assessments"][0]["assessment"] == "readiness"


def test_weak_dimension_points_to_a_focused_assessment():
    ans = {q: 4 for q in _qids()}
    ans.update({q: 0 for q in _qids() if q.startswith("rsk_d")})
    ns = F.next_steps(S.score("risk", {"size_band": "small"}, ans))
    assert "sovereignty" in [x["assessment"] for x in ns["assessments"]] and len(ns["assessments"]) <= 3


def test_who_map_and_flags():
    ans = {q: 0 for q in _qids()}; ans["rsk_a1"] = 4; ans["rsk_a2"] = 1
    ex = F.risk_extras(S.score("risk", {"size_band": "small"}, ans), ans)
    assert len(ex["who_map"]) == 15 and ex["owner_flags"]["with_deputy"] == 1 and ex["owner_flags"]["single_person"] == 1


def test_forged_answers_are_dropped():
    r = S.score("risk", {"size_band": "small"}, {"rsk_a1": 4, "sec_g1": 4, "zzz": 4})
    assert {"sec_g1", "zzz"} <= set(r["dropped"]) or r["answered"] == 1


# ------------------------------------------------------------------ end to end
def test_submission_keeps_entry_and_exposes_risk_profile(client):
    payload = {"assessment": "risk", "consent": True, "call_start": None,
               "profile": {"email": "rk@example.com", "company": "Rk Ltd", "lang": "de"},
               "suite_profile": {"size_band": "small"}, "entry": {"stage": "not_started", "evil": 1},
               "answers": {q: 3 for q in _qids()}, "followups": {"fu_rk_ai": "yes"}}
    r = client.post("/api/assessments", data={"payload": json.dumps(payload)})
    assert r.status_code == 200, r.text
    a = _wait(client, r.json()["id"], r.json()["token"])
    assert a["status"] == "done" and a["assessment"] == "risk"
    assert a["result"]["who_map"] and a["result"]["next_steps"]["ready_for_ai"] is True
    pdf = client.get(f"/api/assessments/{a['id']}/report.pdf", params={"t": r.json()["token"]})
    assert pdf.status_code == 200 and pdf.content[:4] == b"%PDF"
    prof = F.risk_profile({"profile": {"assessment": "risk", "entry": {"stage": "not_started"}, "followups": {"fu_rk_ai": "yes"}},
                           "result": a["result"], "answers": payload["answers"]})
    assert prof["schema"] == "deploysmart.risk-profile/1" and prof["level"] == 2 and prof["ai_started"] is True
    assert F.risk_profile({"profile": {"assessment": "security"}}) is None
