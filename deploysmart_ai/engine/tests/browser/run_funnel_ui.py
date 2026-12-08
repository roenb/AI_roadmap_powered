"""Front door and Business Risk Starter in real Chrome (headless): funnel choices, light wizard, scale labels,
Arabic RTL, phone width, no console / CSP errors.
  BASE=http://127.0.0.1:8098 OUT=/tmp/funnel python engine/tests/browser/run_funnel_ui.py"""
import os
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = os.environ.get("BASE", "http://127.0.0.1:8098"); CHROME = os.environ.get("CHROME", "/usr/bin/google-chrome")
OUT = Path(os.environ.get("OUT", "/tmp/funnel")); OUT.mkdir(parents=True, exist_ok=True)
res = []


def check(n, ok, d=""):
    res.append(bool(ok)); print(("PASS " if ok else "FAIL ") + n + (f"  ({d})" if d else ""))


def main():
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
        for lang, w in (("en", 1280), ("ar", 390), ("de", 1280)):
            ctx = b.new_context(viewport={"width": w, "height": 900}); pg = ctx.new_page(); errs = []
            pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(f"{BASE}/?lang={lang}#/assessments"); pg.wait_for_selector("#funnel-box [data-fn-stage]", timeout=15000)
            tag = f"{lang}/{w}"
            check(f"{tag}: front door shows 3 stages", pg.locator("#funnel-box [data-fn-stage]").count() == 3)
            check(f"{tag}: hub lists 6 assessments", pg.locator(".hub-card").count() == 6, pg.locator(".hub-card").count())
            pg.screenshot(path=str(OUT / f"hub_{lang}_{w}.png"))
            pg.locator("#funnel-box [data-fn-stage=started]").click(); pg.wait_for_selector("#funnel-box [data-fn-concern]", timeout=8000)
            check(f"{tag}: started asks for the concern", pg.locator("#funnel-box [data-fn-concern]").count() == 5)
            pg.locator("#funnel-box [data-fn-concern=security]").click(); pg.wait_for_timeout(600)
            check(f"{tag}: concern leads to the focused form", "#/suite/security" in pg.url, pg.url)
            pg.goto(f"{BASE}/?lang={lang}#/assessments"); pg.wait_for_selector("#funnel-box [data-fn-stage]")
            pg.locator("#funnel-box [data-fn-stage=not_started]").click(); pg.wait_for_timeout(800)
            check(f"{tag}: not started leads to the risk starter", "#/suite/risk" in pg.url, pg.url)
            pg.wait_for_timeout(1500)
            pg.screenshot(path=str(OUT / f"wizard_{lang}_{w}.png"), full_page=True)
            if lang == "ar":
                check(f"{tag}: RTL", pg.evaluate("document.documentElement.dir") == "rtl")
            check(f"{tag}: no horizontal scroll", pg.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"))
            check(f"{tag}: no console errors", not errs, errs[:2])
            ctx.close()
        b.close()
    print(f"{sum(res)}/{len(res)} passed"); raise SystemExit(0 if all(res) else 1)


main()
