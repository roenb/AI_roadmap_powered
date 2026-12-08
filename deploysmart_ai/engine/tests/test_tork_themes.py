"""TORK x DeploySmart x SmartTasks designs ta / tb / tc: switching, PDF, e-mail palette, colour contrast."""
from __future__ import annotations

import io
import json
import random

import pytest

from engine.tests.test_engine import client, env  # noqa: F401 - shared fixtures

TORK = ("ta", "tb", "tc")


def _lum(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in c]
    return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]


def ratio(a, b):
    x, y = sorted((_lum(a), _lum(b)), reverse=True)
    return (x + .05) / (y + .05)


@pytest.mark.parametrize("fg,bg", [("#FFFFFF", "#A5562A"), ("#A5562A", "#FFFFFF"), ("#9A4F25", "#F7F4EF"), ("#141A1E", "#CB7443"),
                                   ("#CB7443", "#141A1E"), ("#E39A6E", "#141A1E"), ("#E6EDF7", "#141A1E"), ("#9AA6B2", "#141A1E"),
                                   ("#6C9BFF", "#0F1417"), ("#FF7A7E", "#0F1417"), ("#1F2433", "#F7F4EF"), ("#2563EB", "#FFFFFF")])
def test_text_pairs_meet_aa(fg, bg):
    assert ratio(fg, bg) >= 4.5, (fg, bg, round(ratio(fg, bg), 2))


def test_pdf_palettes_are_readable():
    from engine import report
    for t in TORK:
        p = report.THEMES[t]
        assert ratio(p["TEAL"], "#FFFFFF") >= 4.5 and ratio(p["INK"], p["SOFT"]) >= 4.5 and ratio(p["COVER_INK"], p["COVER_BG"]) >= 4.5
        assert ratio(p["COVER_SUB"], p["COVER_BG"]) >= 4.5 and ratio(p["CHROME_INK"], p["NAVY"]) >= 4.5, t


def test_switching_each_design_and_partner_name(client):
    import engine.app as appmod
    H = {"X-Admin-Token": "test-admin-token"}
    before = appmod.s.theme, appmod.s.flow_setting, appmod.s.scale_flow, appmod.s.partner_brand
    try:
        ids = [t["id"] for t in client.get("/api/admin/design", headers=H).json()["themes"]]
        assert ids[-3:] == list(TORK)
        for t in TORK:
            r = client.put("/api/admin/design", headers=H, json={"theme": t, "flow": "auto", "scale": "follow", "partner": ""}).json()
            assert r["display_brand"] == "DeploySmart AI × TORK"
            cfg = client.get("/api/config").json()["theme"]
            assert cfg["id"] == t and cfg["partner"] == "TORK" and cfg["flow"] == "ltr"
    finally:
        appmod.s.theme, appmod.s.flow_setting, appmod.s.scale_flow, appmod.s.partner_brand = before
        (appmod.s.data_dir / "ui_settings.json").unlink(missing_ok=True)


def test_static_assets_and_stylesheet_are_served(client):
    for p in ("/static/themes-tork.css", "/static/brand/tork-icon.png", "/static/brand/tork-word-onyx.png",
              "/static/brand/tork-word-white.png", "/static/fonts/Montserrat-latin.ttf"):
        assert client.get(p).status_code == 200, p
    css = client.get("/static/themes-tork.css").text
    assert all(f'[data-theme="{t}"]' in css for t in TORK) and "http" not in css.replace("http-equiv", "")
    assert "themes-tork.css" in client.get("/").text


@pytest.mark.parametrize("theme", TORK)
@pytest.mark.parametrize("lang", ["en", "ar"])
def test_pdf_and_email_render(theme, lang, tmp_path):
    from pypdf import PdfReader
    from engine import mailer, report, suite as S
    from engine.suite import l10n
    prof = {"employees": 60, "region": "EU", "ai_role": "deployer", "tools": ["m365"], "ai_uses": ["chatbot"]}
    pl = S.plan("governance", prof)
    random.seed(3)
    r = l10n.result(lang, S.score("governance", prof, {q["id"]: random.choice([0, 1, 2, 3]) for d in pl["dimensions"] for q in d["questions"]}, {}))
    p = tmp_path / f"{theme}-{lang}.pdf"
    report.build_report(p, profile={"company": "Muster GmbH", "name": "Lena", "email": "x@example.com"}, result=r, council={}, files=[],
                        meta={"brand": "DeploySmart AI × TORK", "tagline": "t", "ref": "R1", "theme": theme, "flow": "ltr", "provenance": {}}, lang=lang)
    assert len(PdfReader(io.BytesIO(p.read_bytes())).pages) >= 3
    assert report.NAVY.hexval().lower() == "0x0b1b34" and report.TORK is False       # theme reset after the build
    assert theme in mailer.MAIL_THEMES and ratio(mailer.MAIL_THEMES[theme]["accent_ink"], mailer.MAIL_THEMES[theme]["accent"]) >= 4.5
