"""Third CI "st" (SmartTasks x tok ai) and switching the CI at run time from the admin console."""
import io
import json

import pytest

from engine.tests.test_engine import _wait, client, env  # noqa: F401
from engine.tests.test_suite import _contrast

ST_TEXT_PAIRS = [  # (text, background, where) - WCAG 2.2 AA 4.5:1, no exemptions
    ("#1F2433", "#F7F4EF", "ink on canvas"), ("#4B5263", "#F7F4EF", "secondary ink on canvas"), ("#5F6472", "#FFFFFF", "muted on card"),
    ("#5F6472", "#F7F4EF", "muted on canvas"), ("#FFFFFF", "#2563EB", "primary button"), ("#FFFFFF", "#4F46E5", "nav pill / small button"),
    ("#4F46E5", "#FFFFFF", "kicker on card"), ("#2563EB", "#F7F4EF", "links on canvas"), ("#8A5E1E", "#FFFFFF", "tok ai wordmark on header"),
    ("#1F2433", "#FFFFFF", "field text / option list"), ("#1F2433", "#E7EEFE", "selected option / chip"), ("#4B5263", "#F1EEE8", "disabled field"),
    ("#A3192E", "#FDE7E9", "US badge / failed"), ("#3730A3", "#E8E8FB", "EU badge / running"), ("#1D4ED8", "#E3ECFD", "self-hostable badge"),
    ("#166534", "#E3F4E8", "open-source badge / done"), ("#7A4A05", "#FDF1DC", "warning badge / notice"), ("#F7F4EF", "#1F2433", "tooltip"),
    ("#FF9AA3", "#1F2433", "PDF / e-mail header brand"), ("#1F2433", "#FBF8F3", "PDF cover title"), ("#5F6472", "#FBF8F3", "PDF cover subtitle"),
    ("#FFFFFF", "#C2334A", "PDF phase 1"), ("#FFFFFF", "#4F46E5", "PDF phase 2"), ("#FFFFFF", "#1D4ED8", "PDF phase 3"),
    ("#FFFFFF", "#15803D", "PDF phase 4"), ("#D6D0C4", "#1F2433", "e-mail header subline"), ("#1F2433", "#E7EEFE", "e-mail call box")]


@pytest.mark.parametrize("fg,bg,where", ST_TEXT_PAIRS)
def test_st_palette_meets_wcag_aa(fg, bg, where):
    assert _contrast(fg, bg) >= 4.5, (where, round(_contrast(fg, bg), 2))


def test_st_css_has_every_jv_rule_and_the_logo_colours():
    from pathlib import Path
    css = (Path(__file__).resolve().parents[1] / "static" / "theme.css").read_text()
    jv = {l.split("{")[0].replace('[data-theme="jv"]', "") for l in css.splitlines() if l.startswith('[data-theme="jv"]')}
    st = {l.split("{")[0].replace('[data-theme="st"]', "") for l in css.splitlines() if l.startswith('[data-theme="st"]')}
    assert jv - st == set(), jv - st                       # nothing of the JV CI is forgotten in the mashup
    assert "#E5484D" in css and "#2563EB" in css                      # SmartTasks logo coral + blue
    html = (Path(__file__).resolve().parents[1] / "static" / "index.html").read_text()
    static = Path(__file__).resolve().parents[1] / "static"
    for page in ("index.html", "petition.html", "petition-about.html", "rma.html"):              # one brand logo on every page and in every design
        html = (static / page).read_text()
        assert '<img class="mark" src="/static/brand/smart-logo.svg"' in html and 'rel="icon" type="image/svg+xml" href="/static/brand/smart-logo.svg"' in html, page
    assert not any("mark-ds" in f.read_text() or "mark-st" in f.read_text() for f in [*static.glob("*.css"), *static.glob("*.html")])


def test_design_switch_is_live_and_validated(client, tmp_path):
    import engine.app as appmod
    H = {"X-Admin-Token": "test-admin-token"}
    before = appmod.s.theme, appmod.s.flow_setting, appmod.s.scale_flow, appmod.s.partner_brand
    try:
        d = client.get("/api/admin/design", headers=H).json()
        assert [t["id"] for t in d["themes"]] == ["deploysmart", "jv", "st", "ta", "tb", "tc"]
        assert client.put("/api/admin/design", json={"theme": "st"}).status_code in (401, 403)
        assert client.put("/api/admin/design", headers=H, json={"theme": "<script>"}).status_code == 422
        r = client.put("/api/admin/design", headers=H, json={"theme": "st", "flow": "auto", "scale": "reading", "partner": "tok ai<b>"}).json()
        assert r["display_brand"] == "DeploySmart AI × tok aib"
        cfg = client.get("/api/config").json()["theme"]
        assert cfg["id"] == "st" and cfg["flow"] == "ltr" and cfg["scale"] == "reading" and cfg["ids"] == ["deploysmart", "jv", "st", "ta", "tb", "tc"]
        saved = json.loads((appmod.s.data_dir / "ui_settings.json").read_text())
        assert saved["theme"] == "st"
        from engine import config
        fresh = config.get_settings(reload=True)
        fresh.data_dir = appmod.s.data_dir
        config.apply_ui_settings(fresh)
        assert fresh.theme == "st"                                     # survives a restart
        client.put("/api/admin/design", headers=H, json={"theme": "deploysmart", "flow": "auto"})
        assert client.get("/api/config").json()["theme"]["flow"] == "ltr"
    finally:
        appmod.s.theme, appmod.s.flow_setting, appmod.s.scale_flow, appmod.s.partner_brand = before
        (appmod.s.data_dir / "ui_settings.json").unlink(missing_ok=True)


@pytest.mark.parametrize("lang", ["en", "de", "ar", "zh"])
def test_st_pdf_and_email_render(lang, tmp_path):
    import random
    from pypdf import PdfReader
    from engine import report, suite as S
    prof = {"employees": 60, "region": "EU", "ai_role": "deployer", "tools": ["m365"], "ai_uses": ["chatbot"]}
    pl = S.plan("governance", prof)
    random.seed(7)
    r = S.score("governance", prof, {q["id"]: random.choice([0, 1, 2, 3]) for d in pl["dimensions"] for q in d["questions"]}, {})
    from engine.suite import l10n
    r = l10n.result(lang, r)
    p = tmp_path / f"st-{lang}.pdf"
    report.build_report(p, profile={"company": "Muster GmbH", "name": "Lena", "email": "x@example.com"}, result=r, council={}, files=[],
                        meta={"brand": "DeploySmart AI × tok ai", "tagline": "t", "ref": "R1", "theme": "st", "flow": "rtl", "provenance": {}}, lang=lang)
    assert len(PdfReader(io.BytesIO(p.read_bytes())).pages) >= 3
    assert report.NAVY.hexval().lower() == "0x0b1b34"                 # theme reset after the build
    from engine import mailer
    assert mailer.MAIL_THEMES["st"]["accent"] == "#2563EB"
