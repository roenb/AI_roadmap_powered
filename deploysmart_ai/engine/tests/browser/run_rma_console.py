"""FS-RMA-001 console end to end in Chrome: consultant signs in, creates an engagement, assigns a respondent (magic
link), the respondent answers only their sections in a separate browser, the consultant reviews, overrides, computes,
sees results and downloads exports; executive link sees the report only. Desktop + phone, no page errors.
Needs a server with an admin token: BASE=http://127.0.0.1:8099 ADMIN=jtest OUT=/tmp/rma python3 run_rma_console.py"""
import json, os, sys, urllib.request
from playwright.sync_api import sync_playwright

BASE = os.environ.get("BASE", "http://127.0.0.1:8099"); ADMIN = os.environ.get("ADMIN", "jtest")
OUT = os.environ.get("OUT", "/tmp/rma"); os.makedirs(OUT, exist_ok=True)
checks = {}
def check(name, ok, info=""):
    checks[name] = bool(ok); print(("PASS " if ok else "FAIL ") + name + (f"  [{info}]" if info else ""))

PW = "correct horse battery"
EMAIL = f"consultant{os.getpid()}@ds.test"
req = urllib.request.Request(BASE + "/api/rma/users", data=json.dumps({"email": EMAIL, "role": "consultant", "password": PW}).encode(),
                             headers={"content-type": "application/json", "X-Admin-Token": ADMIN})
urllib.request.urlopen(req, timeout=10)

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get("CHROME", "/usr/bin/google-chrome"))
    ctx = b.new_context(viewport={"width": 1280, "height": 900}, accept_downloads=True); pg = ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" and "401" not in m.text else None)   # CSP violations log here
    pg.on("response", lambda r: errs.append(f"HTTP {r.status} {r.url}") if r.status == 404 else None)
    pg.goto(f"{BASE}/rma"); pg.fill("#le", EMAIL); pg.fill("#lp", PW); pg.click("#lf button[type=submit]")
    pg.wait_for_selector("#nf", timeout=10000)
    check("consultant signs in and sees the engagement list", pg.locator("h1").inner_text() == "Engagements")
    pg.fill("#n-client", "Acme Bank"); pg.fill("#n-sector", "financial_services_bank"); pg.select_option("#n-tmpl", "bank"); pg.click("#nf button[type=submit]")
    pg.wait_for_selector("[data-tab]", timeout=10000)
    eid = pg.url.split("#/e/")[1].split("/")[0]
    check("engagement created with ENG id", eid.startswith("ENG-"), eid)
    pg.click('[data-tab="people"]'); pg.wait_for_selector("#mf")
    pg.fill("#m-email", "resp@client.test"); pg.select_option("#m-role", "respondent"); pg.fill("#m-sec", "domain:A, foundation:policy"); pg.click("#mf button[type=submit]")
    pg.wait_for_selector("#m-link code", timeout=10000)
    link = pg.locator("#m-link code").inner_text()
    check("magic link shown once with 72 h", "#link=" in link and "72" in pg.locator("#m-link").inner_text())
    pg.screenshot(path=f"{OUT}/people.png", full_page=True)

    # respondent in a separate browser context
    rc = b.new_context(viewport={"width": 390, "height": 860}); rp = rc.new_page(); rerrs = []
    rp.on("pageerror", lambda e: rerrs.append(str(e)))
    rp.on("console", lambda m: rerrs.append(m.text) if m.type == "error" and "Failed to fetch" not in m.text and "ERR_INTERNET_DISCONNECTED" not in m.text else None)
    rp.goto(link); rp.wait_for_selector(".q[data-q]", timeout=10000)
    # offline: an answer given without a connection is kept and sent on reconnect (R9 offline-queue)
    rc.set_offline(True)
    first = rp.locator(".q[data-q]").first
    first.locator("[data-rat]").fill("offline answer"); first.locator('.lv button[data-v="3"]').click(); rp.wait_for_timeout(500)
    queued = rp.evaluate("Object.keys(localStorage).filter(k => k.startsWith('rma.queue.')).map(k => Object.keys(JSON.parse(localStorage[k])).length)")
    rc.set_offline(False); rp.evaluate("dispatchEvent(new Event('online'))"); rp.wait_for_timeout(1200)
    left = rp.evaluate("Object.keys(localStorage).filter(k => k.startsWith('rma.queue.')).length")
    check("offline answer queued then sent on reconnect", queued == [1] and left == 0, (queued, left))
    secs = rp.locator("section.card h2").all_inner_texts()
    check("respondent sees only assigned sections", len(secs) == 2 and any("Cyber" in s for s in secs), secs)
    check("link removed from the address bar", "link=" not in rp.url, rp.url)
    for box in rp.locator(".q[data-q]").all():
        box.locator("[data-rat]").fill("checked with IT")
        box.locator('.lv button[data-v="2"]').click()
    rp.wait_for_timeout(1200)
    rp.click("#submit"); rp.wait_for_timeout(800)
    ovf = rp.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
    check("respondent page fits a phone", ovf <= 1, ovf)
    rp.screenshot(path=f"{OUT}/respondent_phone.png", full_page=True)
    check("respondent: no page errors", not rerrs, rerrs[:2])

    # consultant: review, override, compute, results, exports
    pg.click('[data-tab="review"]'); pg.wait_for_selector("[data-rv]", timeout=10000)
    n_rows = pg.locator("table.t tbody tr").count()
    check("review lists the respondent's answers", n_rows == 7, n_rows)
    check("answers show as submitted", pg.locator(".pill.submitted").count() == 7)
    pg.locator('[data-rv$="|approve"]').first.click(); pg.wait_for_timeout(600)
    check("approve changes status", pg.locator(".pill.approved").count() == 1)
    pg.click('[data-tab="overrides"]'); pg.wait_for_selector("#of")
    pg.fill("#o-key", "A.1"); pg.fill("#o-val", "4"); pg.fill("#o-rat", "pen test report 2026 shows strong controls"); pg.click("#of button[type=submit]")
    pg.wait_for_timeout(600)
    check("override listed with its author", EMAIL in pg.locator("table.t").inner_text())
    pg.click('[data-tab="overview"]'); pg.wait_for_selector("#pf")
    pg.fill("#p-0-2", "300"); pg.select_option("#p-0-4", "financial_services_bank"); pg.select_option("#p-0-20", "pilot"); pg.click("#pf button[type=submit]"); pg.wait_for_timeout(600)
    pg.click('[data-tab="results"]'); pg.wait_for_selector("#compute"); pg.click("#compute"); pg.wait_for_selector(".kpi", timeout=15000)
    pg.wait_for_selector("#dash .gauge", timeout=10000)
    check("dashboard: gauge, radar (or its fallback), heatmap, phase bars", all(pg.locator(s).count() for s in ("#dash .gauge", "#dash table.heat", "#dash .pd"))
          and (pg.locator("#dash .radar").count() or "Radar needs" in pg.locator("#dash").inner_text()))
    cell = pg.locator("#dash td.hm.h1, #dash td.hm.h2, #dash td.hm.h3, #dash td.hm.h4").first
    dd = cell.get_attribute("data-drill"); cell.click(); pg.wait_for_timeout(300)
    rows = pg.locator("#dash table.t:not(.heat) tbody tr").count()
    check("dashboard drill-down filters gaps", pg.locator("#f-dom").input_value() == dd.split("|")[0] and rows >= 1, (dd, rows))
    bw = pg.evaluate("[...document.querySelectorAll('#dash .pd .bar i')].map(i => [i.dataset.w, getComputedStyle(i).width])")
    check("bars sized through CSSOM under the CSP", all((w == "0") == (px == "0px") for w, px in bw) and any(w != "0" for w, _ in bw), bw)
    txt = pg.locator("main").inner_text()
    check("results: posture, provisional flag, top gaps and override shown", "Posture" in txt and "provisional" in txt and "Top 10 gaps" in txt and "pen test report" in txt)
    pg.screenshot(path=f"{OUT}/results.png", full_page=True)
    pg.click('[data-tab="exports"]'); pg.wait_for_selector("[data-exp]")
    sizes = {}
    for f in ("gaps.xlsx", "report.docx", "report.pdf", "gantt.pdf"):
        with pg.expect_download() as dl:
            pg.click(f'[data-exp="{f}"]')
        path = dl.value.path(); sizes[f] = os.path.getsize(path)
    check("exports download", all(v > 1000 for v in sizes.values()), sizes)
    pg.click('[data-tab="audit"]'); pg.wait_for_selector("table.t")
    acts = pg.locator("table.t").inner_text()
    check("audit shows create, link, export", all(a in acts for a in ("engagement.create", "link.create", "export")))
    check("consultant: no page errors", not errs, errs[:2])

    # executive link: report only
    req = urllib.request.Request(BASE + "/api/rma/login", data=json.dumps({"email": EMAIL, "password": PW}).encode(), headers={"content-type": "application/json"})
    tok = json.loads(urllib.request.urlopen(req).read())["token"]
    req = urllib.request.Request(BASE + f"/api/rma/engagements/{eid}/members", data=json.dumps({"email": "ceo@client.test", "role": "executive"}).encode(),
                                 headers={"content-type": "application/json", "Authorization": f"Bearer {tok}"})
    xlink = json.loads(urllib.request.urlopen(req).read())["link"]
    xc = b.new_context(viewport={"width": 1280, "height": 900}); xp = xc.new_page()
    xp.goto(BASE + xlink); xp.wait_for_selector("#dash .gauge", timeout=10000)
    check("executive link shows the dashboard and no editing", "Risk maturity report" in xp.locator("h1").inner_text() and xp.locator("#compute, [data-tab]").count() == 0)
    xp.screenshot(path=f"{OUT}/executive.png", full_page=True)
    b.close()
json.dump(checks, open(f"{OUT}/checks.json", "w"), indent=1)
print(f"{sum(checks.values())}/{len(checks)} passed"); sys.exit(0 if all(checks.values()) else 1)
