"""Summary edition (lite PDF), full-report gating, honest industry comparison and the visual helpers."""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from engine.tests.test_engine import _submit, _wait, client, env  # noqa: F401 - shared fixtures

LANGS = ["en", "de", "fr", "es", "vi", "zh", "ar"]
ADMIN = {"X-Admin-Token": "test-admin-token"}
STATIC = Path(__file__).resolve().parents[1] / "static"


def _pages(data: bytes) -> int:
    import io
    from pypdf import PdfReader
    return len(PdfReader(io.BytesIO(data)).pages)


def _text(data: bytes) -> str:
    import io
    from pypdf import PdfReader
    return "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(data)).pages)


def _make(client, lang="en"):
    r = _submit(client, lang=lang)
    assert r.status_code == 200, r.text
    aid, tok = r.json()["id"], r.json()["token"]
    assert _wait(client, aid, tok)["status"] == "done"
    return aid, tok


@pytest.fixture()
def held(env):
    import engine.app as appmod
    old = appmod.s.full_report
    appmod.s.full_report = "held"
    yield appmod
    appmod.s.full_report = old


# ------------------------------------------------------------------ the summary edition
@pytest.mark.parametrize("lang", LANGS)
def test_summary_is_shorter_than_the_full_report_in_every_language(client, lang):
    aid, tok = _make(client, lang)
    full = client.get(f"/api/assessments/{aid}/report.pdf", params={"t": tok}).content          # env default is public
    lite = client.get(f"/api/assessments/{aid}/report-lite.pdf", params={"t": tok})
    assert lite.status_code == 200 and lite.content[:4] == b"%PDF" and full[:4] == b"%PDF"
    assert 2 <= _pages(lite.content) < _pages(full)


def test_summary_text_has_the_gaps_and_none_of_the_plan(client):
    aid, tok = _make(client, "en")
    txt = _text(client.get(f"/api/assessments/{aid}/report-lite.pdf", params={"t": tok}).content)
    assert "Summary edition" in txt.replace("\n", " ") and "Your three biggest gaps" in txt.replace("\n", " ")
    from engine import i18n
    assert i18n.tr("en", "report.rm_title") not in txt           # the roadmap is a full-report section
    assert i18n.tr("en", "report.c_title") not in txt            # so is the council review


def test_summary_requires_the_owner_token(client):
    aid, tok = _make(client)
    assert client.get(f"/api/assessments/{aid}/report-lite.pdf").status_code == 404
    assert client.get(f"/api/assessments/{aid}/report-lite.pdf", params={"t": "nope"}).status_code == 404


# ------------------------------------------------------------------ gating
def test_held_policy_serves_the_summary_until_released(client, held):
    aid, tok = _make(client)
    view = client.get(f"/api/assessments/{aid}", params={"t": tok}).json()
    assert view["full_released"] is False and view["has_lite"] is True and view["policy"] == "held"
    lite = client.get(f"/api/assessments/{aid}/report-lite.pdf", params={"t": tok}).content
    got = client.get(f"/api/assessments/{aid}/report.pdf", params={"t": tok}).content
    assert got == lite                                                   # the normal button gives the summary
    assert client.post(f"/api/admin/assessments/{aid}/release-full").status_code == 401
    ok = client.post(f"/api/admin/assessments/{aid}/release-full", headers=ADMIN)
    assert ok.status_code == 200 and ok.json()["full_released"] is True
    full = client.get(f"/api/assessments/{aid}/report.pdf", params={"t": tok}).content
    assert full != lite and _pages(full) > _pages(lite)
    assert client.get(f"/api/assessments/{aid}", params={"t": tok}).json()["full_released"] is True
    client.post(f"/api/admin/assessments/{aid}/release-full", params={"release": "false"}, headers=ADMIN)
    assert client.get(f"/api/assessments/{aid}/report.pdf", params={"t": tok}).content == lite    # taken back


def test_public_policy_keeps_the_old_behaviour(client):
    aid, tok = _make(client)
    view = client.get(f"/api/assessments/{aid}", params={"t": tok}).json()
    assert view["policy"] == "public" and view["full_released"] is True
    assert _pages(client.get(f"/api/assessments/{aid}/report.pdf", params={"t": tok}).content) > \
        _pages(client.get(f"/api/assessments/{aid}/report-lite.pdf", params={"t": tok}).content)


def test_older_assessments_without_a_summary_still_get_their_report(env):
    from engine import reportgate
    full = Path(env.data_dir) / "legacy.pdf"
    full.write_bytes(b"%PDF-1.4 x")
    a = {"pdf": str(full), "pdf_lite": ""}
    s = type("S", (), {"full_report": "held"})()
    assert reportgate.customer_pdf(a, s) == (full, False)                # delivered in full before; stays reachable
    assert reportgate.customer_pdf(a, s, lite=True) == (None, False)


def test_the_integration_api_still_serves_the_full_report(client, held):
    aid, tok = _make(client)
    r = client.get(f"/api/integration/assessments/{aid}/report.pdf", headers={"X-Integration-Token": "test-admin-token"})
    lite = client.get(f"/api/assessments/{aid}/report-lite.pdf", params={"t": tok}).content
    assert r.status_code == 200 and _pages(r.content) > _pages(lite)       # the Smart Enterprise poller is unaffected


# ------------------------------------------------------------------ e-mail
def test_email_attaches_the_summary_and_says_so(env):
    from engine import mailer
    kw = dict(to_name="Eva", to_email="eva@example.com", company="Acme", score=42, level="Developing", call_display="", ics=None,
              quick_wins=["x"], report_url="https://x", lang="en")
    pdf = Path(env.data_dir) / "m.pdf"; pdf.write_bytes(b"%PDF-1.4 m")
    m = mailer.build_message(env, pdf_path=pdf, lite=True, **kw)
    body = m.get_body(preferencelist=("plain",)).get_content()
    assert "summary report is attached" in body and "full report is attached" not in body
    assert any("Summary" in (p.get_filename() or "") for p in m.iter_attachments())
    m2 = mailer.build_message(env, pdf_path=pdf, **kw)
    assert "full report is attached" in m2.get_body(preferencelist=("plain",)).get_content()


# ------------------------------------------------------------------ honesty about industry data
def test_no_benchmark_means_no_industry_numbers_on_the_results_page(client):
    aid, tok = _make(client)
    jp = client.get(f"/api/assessments/{aid}", params={"t": tok}).json()["result"].get("journey_plan") or {}
    bench = jp.get("benchmark") or {"available": False}
    assert bench.get("available") is False and not bench.get("rows")      # nothing published, nothing invented


# ------------------------------------------------------------------ strings
@pytest.mark.parametrize("lang", LANGS)
def test_new_strings_exist_with_matching_placeholders(lang):
    import re
    from engine import i18n
    en, b = i18n.bundle("en"), i18n.bundle(lang)
    for sec in ("report", "email", "ui"):
        keys = [k for k in en[sec] if k.startswith(("lite_", "viz_", "st_", "score_line_lite", "attached_lite"))]
        assert keys
        for k in keys:
            assert k in b[sec], (lang, sec, k)
            assert sorted(re.findall(r"\{\w+\}", b[sec][k])) == sorted(re.findall(r"\{\w+\}", en[sec][k])), (lang, k)


# ------------------------------------------------------------------ the visual helpers (pure functions, run under node)
NODE = shutil.which("node")


def _node(js: str):
    pre = ("global.window={};global.document={addEventListener(){},documentElement:{}};"
           "global.getComputedStyle=()=>({getPropertyValue:()=>''});require(%s);const V=window.DSViz;" % json.dumps(str(STATIC / "viz.js")))
    out = subprocess.run([NODE, "-e", pre + js], capture_output=True, text=True, timeout=30)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


@pytest.mark.skipif(not NODE, reason="node not installed")
def test_gravity_geometry_is_deterministic_and_monotonic():
    r = _node("""const d=[{id:'a',name:'A',color:'#f00',score:20},{id:'b',name:'B',color:'#0f0',score:80}];
      const a=V.layout(d,50,null), b=V.layout(d,50,null);
      console.log(JSON.stringify({same:JSON.stringify(a)===JSON.stringify(b), d0:V.distance(0), d100:V.distance(100), ring:a.ring,
        order:a.dims[0].d>a.dims[1].d, peer:a.dims.map(x=>x.peer)}))""")
    assert r["same"] and r["d0"] == 1 and r["d100"] == 0 and abs(r["ring"] - 0.25) < 1e-9 and r["order"] and r["peer"] == [None, None]


@pytest.mark.skipif(not NODE, reason="node not installed")
def test_peer_marks_only_with_a_real_benchmark():
    r = _node("""const d=[{id:'a',name:'A',color:'#f00',score:20}];
      console.log(JSON.stringify({no:V.layout(d,20,{available:false,rows:[{dimension:'A',benchmark:50}]}).dims[0].peer,
        yes:V.layout(d,20,{available:true,rows:[{dimension:'A',benchmark:50}]}).dims[0].peer}))""")
    assert r["no"] is None and r["yes"] == 50


@pytest.mark.skipif(not NODE, reason="node not installed")
def test_incident_verdicts_follow_the_weakest_owner():
    r = _node("""const q=['rsk_a1','rsk_s2','rsk_a2','rsk_r1','rsk_a3','rsk_d1','rsk_d3','rsk_s1','rsk_s3','rsk_r3'];
      const all=l=>q.map(x=>({qid:x,level:l}));
      const mixed=all(4).map(w=>w.qid==='rsk_s2'?{...w,level:2}:w.qid==='rsk_r1'?{...w,level:0}:w);
      console.log(JSON.stringify({none:V.verdicts(all(0)).map(v=>v.result), full:V.verdicts(all(4)).map(v=>v.result),
        mixed:V.verdicts(mixed).map(v=>v.result), empty:V.verdicts([]).map(v=>v.result)}))""")
    assert r["none"] == ["fail"] * 5 and r["full"] == ["hold"] * 5 and r["empty"] == ["fail"] * 5
    assert r["mixed"] == ["slow", "fail", "hold", "fail", "hold"]
