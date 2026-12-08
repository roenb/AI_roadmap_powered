"""Results-page visuals in real Chrome (headless): gravity well, what-if slider, stress-test playback, summary download,
reduced motion, Arabic RTL at phone width, a dark theme, no console / CSP errors.
  BASE=http://127.0.0.1:8097 OUT=/tmp/viz python engine/tests/browser/run_viz_ui.py   (server started with the default DS_FULL_REPORT=held)"""
import json, os, urllib.request, urllib.parse, time
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE = os.environ.get("BASE", "http://127.0.0.1:8097"); CHROME = os.environ.get("CHROME", "/usr/bin/google-chrome")
OUT = Path(os.environ.get("OUT", "/tmp/viz")); OUT.mkdir(parents=True, exist_ok=True)
RISK = ["rsk_a1", "rsk_a2", "rsk_a3", "rsk_s1", "rsk_s2", "rsk_s3", "rsk_d1", "rsk_d2", "rsk_d3", "rsk_r1", "rsk_r2", "rsk_r3", "rsk_i1", "rsk_i2", "rsk_i3"]
ANS = {"s1": 2, "s2": 1, "s3": 0, "d1": 1, "d2": 0, "t1": 3, "t2": 0, "p1": 1, "g1": 0, "g2": 0, "g3": 1, "v1": 3, "v2": 1}
res = []


def check(n, ok, d=""):
    res.append(bool(ok)); print(("PASS " if ok else "FAIL ") + n + (f"  ({d})" if d else ""))


def post(payload):
    boundary = "xX"; body = (f'--{boundary}\r\nContent-Disposition: form-data; name="payload"\r\n\r\n{json.dumps(payload)}\r\n--{boundary}--\r\n').encode()
    rq = urllib.request.Request(BASE + "/api/assessments", data=body, headers={"content-type": f"multipart/form-data; boundary={boundary}"})
    r = json.load(urllib.request.urlopen(rq))
    for _ in range(120):
        a = json.load(urllib.request.urlopen(f"{BASE}/api/assessments/{r['id']}?t={r['token']}"))
        if a["status"] in ("done", "failed", "review"): return r["id"], r["token"], a
        time.sleep(0.3)
    raise SystemExit("pipeline did not finish")


def main():
    lv = {q: (0 if i % 5 == 0 else 1 if i % 5 == 1 else 2 if i % 5 == 2 else 4) for i, q in enumerate(RISK)}
    ra = post({"assessment": "risk", "consent": True, "call_start": None, "profile": {"email": "a@example.com", "company": "Rk Ltd", "lang": "en"},
               "suite_profile": {"size_band": "small"}, "entry": {"stage": "not_started"}, "answers": lv, "followups": {}})
    rb = post({"consent": True, "call_start": None, "profile": {"company": "Acme", "email": "b@example.com", "lang": "ar", "industry": "Financial services"}, "answers": ANS})
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
        for tag, (aid, tok, a), lang, w, theme, motion in (("risk-en", ra, "en", 1280, None, "no-preference"), ("ready-ar", rb, "ar", 390, None, "no-preference"),
                                                          ("risk-tc", ra, "en", 1280, "tc", "no-preference"), ("risk-still", ra, "en", 1280, None, "reduce")):
            ctx = b.new_context(viewport={"width": w, "height": 900}, reduced_motion=motion); pg = ctx.new_page(); errs = []
            pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None); pg.on("pageerror", lambda e: errs.append(str(e)))
            q = f"?lang={lang}" + (f"&theme={theme}" if theme else "")
            pg.goto(f"{BASE}/{q}#/results/{aid}?t={tok}"); pg.wait_for_selector("#viz-well canvas", timeout=20000); pg.wait_for_timeout(1200)
            check(f"{tag}: gravity well canvas drawn", pg.evaluate("(() => { const c=document.querySelector('#viz-well canvas'); return c.width>200 && c.height>150; })()"))
            check(f"{tag}: table alternative lists every area", pg.locator("#viz-well tbody tr").count() == (5 if "risk" in tag else len(a["result"]["dimensions"])), pg.locator("#viz-well tbody tr").count())
            check(f"{tag}: honest note when there is no benchmark", len(pg.locator("#viz-well .viz-note").all_inner_texts()[-1].strip()) > 20)
            check(f"{tag}: button offers the summary, not the full report", pg.locator(".cta-bar a.btn").first.get_attribute("href").endswith(f"report.pdf?t={tok}") and pg.locator(".viz-card h2").count() >= 1)
            check(f"{tag}: no horizontal scroll", pg.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"))
            if motion == "reduce":
                check(f"{tag}: no motion control, still frame", pg.locator("#viz-well .viz-toggle").is_hidden())
            else:
                t1 = pg.locator("#viz-well .viz-toggle"); before = t1.inner_text(); t1.click(); after = t1.inner_text()
                check(f"{tag}: pause toggles", before != after, f"{before} -> {after}")
            pg.locator("#viz-well input[type=range]").fill("90"); pg.wait_for_timeout(200)
            check(f"{tag}: what-if output follows the slider", "90" in pg.locator("#viz-well output").inner_text())
            pg.locator("#viz-well").scroll_into_view_if_needed(); pg.screenshot(path=str(OUT / f"well_{tag}.png"))
            if "risk" in tag:
                pg.wait_for_selector("#viz-stress canvas", timeout=15000); pg.locator("#viz-stress").scroll_into_view_if_needed()
                cells = pg.locator("#viz-stress .st-cell"); check(f"{tag}: five incidents", cells.count() == 5)
                if motion != "reduce":
                    check(f"{tag}: starts idle (visitor presses play)", cells.first.get_attribute("data-r") == "idle")
                    pg.locator("#viz-stress .st-play").click(); pg.wait_for_timeout(1500)
                    check(f"{tag}: playing marks an incident as running", cells.first.get_attribute("data-r") in ("run", "fail", "slow", "hold"), cells.first.get_attribute("data-r"))
                    pg.screenshot(path=str(OUT / f"stress_{tag}_play.png"))
                    pg.locator("#viz-stress .st-play").click()
                pg.locator("#viz-stress .st-cell").nth(3).click(); pg.wait_for_timeout(300)
                check(f"{tag}: choosing an incident shows its verdict", pg.locator("#viz-stress .viz-gap").inner_text().count(":") >= 1, pg.locator("#viz-stress .viz-gap").inner_text())
                pg.locator("#viz-stress .st-reset").click(); check(f"{tag}: reset returns to idle", cells.nth(3).get_attribute("data-r") == "idle")
                pg.locator("#viz-stress .st-cell").nth(3).click(); pg.wait_for_timeout(300)
                pg.locator("#viz-stress").screenshot(path=str(OUT / f"stress_{tag}.png"))
            if lang == "ar": check(f"{tag}: RTL", pg.evaluate("document.documentElement.dir") == "rtl")
            check(f"{tag}: no console errors", not errs, errs[:2]); ctx.close()
        b.close()
    print(f"{sum(res)}/{len(res)} passed"); raise SystemExit(0 if all(res) else 1)


main()
