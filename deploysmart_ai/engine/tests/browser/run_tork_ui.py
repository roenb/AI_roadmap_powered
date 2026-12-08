"""The three TORK designs in real Chrome (headless): header lockup, front door, no CSP errors, phone width, RTL.
  BASE=http://127.0.0.1:8098 OUT=/tmp/tork python engine/tests/browser/run_tork_ui.py"""
import os
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = os.environ.get("BASE", "http://127.0.0.1:8098"); CHROME = os.environ.get("CHROME", "/usr/bin/google-chrome")
OUT = Path(os.environ.get("OUT", "/tmp/tork")); OUT.mkdir(parents=True, exist_ok=True)
res = []


def check(n, ok, d=""):
    res.append(bool(ok)); print(("PASS " if ok else "FAIL ") + n + (f"  ({d})" if d else ""))


def lum(rgb):
    c = [x / 255 for x in rgb]; c = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in c]
    return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]


def main():
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
        for theme in ("ta", "tb", "tc"):
            for lang, w in (("en", 1280), ("ar", 390), ("de", 1280)):
                ctx = b.new_context(viewport={"width": w, "height": 860}); pg = ctx.new_page(); errs = []
                pg.on("console", lambda m: errs.append(m.text) if m.type in ("error", "warning") else None)
                pg.on("pageerror", lambda e: errs.append(str(e)))
                pg.goto(f"{BASE}/?lang={lang}&theme={theme}#/assessments"); pg.wait_for_selector("#funnel-box [data-fn-stage]", timeout=15000)
                pg.wait_for_timeout(700)
                tag = f"{theme}/{lang}/{w}"
                check(f"{tag}: theme applied", pg.evaluate("document.documentElement.dataset.theme") == theme)
                ok_img = pg.evaluate("[...document.querySelectorAll('#brand img')].every(i => i.complete && i.naturalWidth > 0)")
                check(f"{tag}: TORK logo loads in the header", ok_img and pg.locator("#brand img.ti").count() == 1)
                check(f"{tag}: brand label says TORK", "TORK" in (pg.get_attribute("#brand", "aria-label") or ""))
                check(f"{tag}: front door shows 3 stages", pg.locator("#funnel-box [data-fn-stage]").count() == 3)
                check(f"{tag}: no horizontal scroll", pg.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"))
                bg = pg.evaluate("getComputedStyle(document.body).backgroundColor"); 
                if theme == "tc": check(f"{tag}: dark surface", lum([int(x) for x in bg[bg.index('(') + 1:-1].split(',')[:3]]) < 0.1, bg)
                if lang == "ar": check(f"{tag}: RTL", pg.evaluate("document.documentElement.dir") == "rtl")
                check(f"{tag}: no console errors or CSP violations", not errs, errs[:2])
                pg.screenshot(path=str(OUT / f"{theme}_{lang}_{w}.png"))
                ctx.close()
        b.close()
    print(f"{sum(res)}/{len(res)} passed"); raise SystemExit(0 if all(res) else 1)


main()
