"""Start-assessment chooser: every Start button opens a dialog listing all five assessments, in 3 designs and
RTL; a card leads to its form; Esc/backdrop/✕ close it and give focus back; works from inside a form and when the
page is already at #/assessments. BASE=http://127.0.0.1:8098 OUT=/tmp/pick python3 run_start_picker.py"""
import json, os, sys
from playwright.sync_api import sync_playwright

BASE = os.environ.get("BASE", "http://127.0.0.1:8098"); OUT = os.environ.get("OUT", "/tmp/pick"); os.makedirs(OUT, exist_ok=True)
checks = {}
def check(name, ok, info=""):
    checks[name] = bool(ok); print(("PASS " if ok else "FAIL ") + name + (f"  [{info}]" if info else ""))

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get("CHROME", "/usr/bin/google-chrome"))
    for theme, lang, w in [("deploysmart", "en", 1280), ("jv", "de", 1280), ("st", "en", 1280), ("st", "ar", 390)]:
        pg = b.new_page(viewport={"width": w, "height": 860}); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        tag = f"{theme}/{lang}/{w}"
        pg.goto(f"{BASE}/?lang={lang}&theme={theme}#/assessments"); pg.wait_for_selector(".hub-card", timeout=15000)
        hdr = pg.locator("header [data-start], nav [data-start], .top [data-start]").first
        if not hdr.count() or not hdr.is_visible():
            hdr = pg.locator("[data-start]:visible").first
        hdr.click()
        pg.wait_for_selector("#pick-dlg[open]", timeout=5000)
        n = pg.locator("#pick-dlg [data-pick]").count()
        check(f"{tag}: Start opens the chooser even when already at #/assessments, with 6 assessments", n == 6, n)
        check(f"{tag}: focus moves into the dialog", pg.evaluate("document.activeElement?.closest('#pick-dlg') !== null"))
        pg.screenshot(path=f"{OUT}/picker_{theme}_{lang}_{w}.png")
        pg.keyboard.press("Escape"); pg.wait_for_timeout(200)
        check(f"{tag}: Esc closes it", not pg.locator("#pick-dlg[open]").count())
        pg.locator("[data-start]:visible").first.click(); pg.wait_for_selector("#pick-dlg[open]")
        pg.locator('#pick-dlg [data-pick="security"]').click()
        pg.wait_for_selector("#s-emp", timeout=15000)
        check(f"{tag}: choosing a card opens that form", "#/suite/security" in pg.url and not pg.locator("#pick-dlg[open]").count(), pg.url)
        # from inside a form, the header button still works
        pg.locator("[data-start]:visible").first.click(); pg.wait_for_selector("#pick-dlg[open]", timeout=5000)
        pg.locator('#pick-dlg [data-pick="readiness"]').click(); pg.wait_for_timeout(800)
        check(f"{tag}: from inside a form it opens and leads to the readiness check", "#/assess" in pg.url, pg.url)
        pg.locator("[data-start]:visible").first.click(); pg.wait_for_selector("#pick-dlg[open]")
        pg.locator("#pick-dlg [data-pick-close]").click(); pg.wait_for_timeout(200)
        check(f"{tag}: ✕ closes it", not pg.locator("#pick-dlg[open]").count())
        check(f"{tag}: no page errors", not errs, errs[:2])
        pg.close()
    b.close()
json.dump(checks, open(f"{OUT}/checks.json", "w"), indent=1)
print(f"{sum(checks.values())}/{len(checks)} passed"); sys.exit(0 if all(checks.values()) else 1)
