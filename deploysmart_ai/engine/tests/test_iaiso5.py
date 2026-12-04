"""IAIso 5 analysis: mapping integrity, scoring rules, localisation, PDF/web/CRM wiring."""
import io
import json
import zipfile

import pytest

from engine import report, scoring, suite
from engine.crm import facts
from engine.suite import iaiso5 as I

LANGS = ["en", "de", "fr", "es", "vi", "zh", "ar"]


def test_spec_valid():
    assert I.validate() == []
    sp = I.spec()
    assert [x["id"] for x in sp["layers"]] == ["L0", "L1", "L2", "L3", "L3.5", "L4", "L5", "L6"]
    assert [x["id"] for x in sp["invariants"]] == ["I1", "I2", "I3", "I4", "I5"]
    assert set(sp["i18n"]) == set(LANGS)


def test_readiness_all_top_answers_in_place():
    r = I.analyse("readiness", {}, {q: 4 for q in scoring.Q_BY_ID})
    assert r["overall"] == 100 and r["overall_status"] == "in_place"
    assert all(x["status"] == "in_place" and x["weakest"] is None for x in r["layers"] + r["invariants"])


def test_readiness_unanswered_is_gap_and_deterministic():
    a = I.analyse("readiness", {}, {})
    assert a == I.analyse("readiness", {}, {})
    assert a["overall"] == 0 and set(a["gaps"]) >= {"L0", "L2", "L5", "I1"}


def test_l1_needs_builders_in_readiness():
    no = I.analyse("readiness", {}, {"p2": 1, "d2": 4})
    yes = I.analyse("readiness", {}, {"p2": 3, "d2": 4})
    assert next(x for x in no["layers"] if x["id"] == "L1")["status"] == "not_applicable"
    l1 = next(x for x in yes["layers"] if x["id"] == "L1")
    assert l1["status"] == "in_place" and l1["score"] == 100


def test_thresholds():
    assert I._status(None) == "not_covered"
    assert I._status(75) == "in_place" and I._status(74.9) == "partial"
    assert I._status(40) == "partial" and I._status(39.9) == "gap"


@pytest.mark.parametrize("aid", suite.ASSESSMENT_IDS)
def test_suite_role_and_weakest(aid):
    qs = suite.assessment(aid)["_q"]
    ans = {q: 3 for q in qs}
    dep = I.analyse(aid, {"suite": {"ai_role": "deployer"}}, ans)
    l1 = next(x for x in dep["layers"] if x["id"] == "L1")
    assert l1["status"] == "not_applicable"
    for x in dep["layers"] + dep["invariants"]:
        if x["score"] is not None:
            assert x["score"] == 75.0 and x["status"] == "in_place"
            assert x["weakest"]["answer"] == 3 and x["weakest"]["id"] in x["questions"]


def test_suite_na_answers_left_out(monkeypatch):
    qs = list(suite.assessment("security")["_q"])
    real = suite.sanitize

    def fake(aid, p, a, f):
        out = real(aid, p, a, f)
        out["answers"] = {q: -1 for q in qs}          # every question answered "not applicable"
        return out
    monkeypatch.setattr(suite, "sanitize", fake)
    r = I.analyse("security", {"suite": {"ai_role": "provider"}}, {})
    assert all(x["status"] in ("not_covered", "not_applicable") for x in r["layers"])
    assert r["overall"] is None and r["overall_status"] == "not_covered"


@pytest.mark.parametrize("lang", LANGS)
def test_localise(lang):
    r = I.analyse("readiness", {}, {"t4": 1})
    loc = I.localise(lang, r)
    assert loc["labels"]["disclaimer"] and loc["overall_label"]
    for x in loc["layers"] + loc["invariants"]:
        assert x["name"] and x["desc"] and x["status_label"]
    assert I.localise(lang, None) is None


def test_pdf_has_section(tmp_path):
    ans = {q: 2 for q in scoring.Q_BY_ID}
    res = scoring.score(ans, {}).to_dict()
    res["iaiso5"] = I.analyse("readiness", {}, ans)
    out = tmp_path / "r.pdf"
    report.build_report(out, profile={"company": "Acme"}, result=res, council={}, files=[], meta={}, lang="en")
    import pypdf
    text = " ".join(p.extract_text() or "" for p in pypdf.PdfReader(str(out)).pages)
    assert "IAIso 5 analysis" in text and "Escalation bridge" in text and "not a certification" in text


def test_pdf_without_iaiso5_still_builds(tmp_path):
    res = scoring.score({}, {}).to_dict()
    report.build_report(tmp_path / "r.pdf", profile={}, result=res, council={}, files=[], meta={}, lang="de")


def test_crm_facts_and_evidence():
    ans = {q: 1 for q in scoring.Q_BY_ID}
    res = scoring.score(ans, {}).to_dict()
    res["iaiso5"] = I.analyse("readiness", {}, ans)
    a = {"id": "abc123", "profile": {"email": "x@y.z", "name": "A B"}, "answers": ans, "result": res,
         "created": "2026-12-01T10:00:00Z"}
    f = facts.build(a, "")
    assert any(s["id"] == "IAISO5" for s in f["result"]["standards"])
    tops = f["result"]["topics"]
    i5t = [x for x in tops if x.startswith("iaiso5")]
    assert i5t[0] == "iaiso5" and 1 < len(i5t) <= 4 and not any(x.startswith("iaiso5.i") for x in i5t)
    assert tops[-len(i5t):] == i5t                                   # appended after the standards/dimension topics
    assert f["result"]["iaiso5"]["layers"][0]["id"] == "L0"
    assert "IAIso 5 containment" in facts.summary_text(f)
    z = zipfile.ZipFile(io.BytesIO(facts.evidence_zip(a, f, None, "t")))
    man = json.loads(z.read("manifest.json"))
    i5 = [x for x in man["facts"] if x["id"].startswith("iaiso5.")]
    assert len(i5) == 13 and all("not a certification" in x["source_name"] for x in i5)


def test_basis_count_and_interpretation():
    r = I.analyse("readiness", {}, {q: 3 for q in scoring.Q_BY_ID})
    for x in r["layers"] + r["invariants"]:
        assert x["n"] == len(x["questions"])
    for lang in LANGS:
        lb = I.labels(lang)
        assert lb["basis"] and "IAIso" in lb["disclaimer"] and "DeploySmart" in lb["disclaimer"]


def test_no_overclaiming_words():
    bad = ["certified", "compliant", "zertifiziert", "konform", "certifié", "conforme", "certificado", "đạt chuẩn", "已认证", "معتمد"]
    for lang in LANGS:
        lb = dict(I.labels(lang))
        disc = lb.pop("disclaimer")
        text = json.dumps(lb, ensure_ascii=False).lower()
        assert not [w for w in bad if w in text], lang
        assert disc


def test_validate_catches_unknown_ids(monkeypatch):
    sp = json.loads(json.dumps(I.spec()))
    sp["layers"][0]["controls"].append("NOPE-1")
    sp["invariants"][0]["readiness"].append("zz9")
    monkeypatch.setattr(I, "spec", lambda: sp)
    errs = I.validate()
    assert any("NOPE-1" in e for e in errs) and any("zz9" in e for e in errs)


def test_unanswered_rule_matches_scoring():
    ans = {"t4": 4}
    r = I.analyse("readiness", {}, ans)
    i1 = next(x for x in r["invariants"] if x["id"] == "I1")
    assert i1["score"] == 100.0
    l0 = next(x for x in r["layers"] if x["id"] == "L0")
    assert l0["score"] == round(4 / (4 * l0["n"]) * 100, 1)       # t2, g3 unanswered count as 0
