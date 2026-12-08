"""1.4.0 roadmap add-on in the browser: journey questions and SaaS/spend entry on the readiness form and in a suite
assessment, then the results block (journey stage, track, solution, savings, benchmark) in 3 designs, RTL and mobile.
BASE=http://127.0.0.1:8099 OUT=/tmp/journey python3 run_journey_ui.py   (server data dir must hold a priced
rma_config/modules.json so the savings card can be shown - see engine/tests/browser/README in the release notes)"""
import json, os, sys, time
import urllib.request
from playwright.sync_api import sync_playwright

BASE = os.environ.get("BASE", "http://127.0.0.1:8099"); OUT = os.environ.get("OUT", "/tmp/journey"); os.makedirs(OUT, exist_ok=True)
checks = {}
def check(name, ok, info=""):
    checks[name] = bool(ok); print(("PASS " if ok else "FAIL ") + name + (f"  [{info}]" if info else ""))

def api(path, data=None):
    req = urllib.request.Request(BASE + path, data=data, headers={"content-type": "application/json"} if data else {})
    return json.loads(urllib.request.urlopen(req, timeout=30).read())

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get("CHROME", "/usr/bin/google-chrome"))
    # ---- 1. readiness form: fields, chips, spend rows, draft shape
    pg = b.new_page(viewport={"width": 1280, "height": 900}); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(f"{BASE}/?lang=en&theme=deploysmart#/assess"); pg.wait_for_selector("#f-jr", timeout=15000)
    check("readiness: journey stage and solution questions shown", pg.locator("#f-jr option").count() == 6 and pg.locator("#f-ks option").count() == 4)
    n_chips = pg.locator("[data-saas]").count()
    check("readiness: only SaaS that a module replaces is offered", n_chips == len(api("/api/config?lang=en")["rma_saas"]) and n_chips > 0, n_chips)
    pg.select_option("#f-jr", "integrate"); pg.select_option("#f-ks", "yes")
    check("readiness: no spend rows before a tool is picked", pg.locator("[data-spend]").count() == 0)
    pg.locator('[data-saas="m365_business_standard"]').click(); pg.locator('[data-saas="webflow_premium_site"]').click()
    check("readiness: picking tools shows one spend row each plus seats", pg.locator("[data-spend]").count() == 2 and pg.locator("[data-seats]").count() == 1)
    pg.fill('[data-spend="webflow_premium_site"]', "480"); pg.fill("[data-seats]", "40")
    pg.locator('[data-saas="m365_business_standard"]').click()
    check("readiness: unpicking removes its spend row", pg.locator("[data-spend]").count() == 1)
    pg.locator('[data-saas="m365_business_standard"]').click()
    draft = pg.evaluate("JSON.parse(localStorage.getItem('ds.draft.v1')).profile")
    check("readiness: draft keeps stage, solution, tools, spend and seats",
          draft.get("journey_stage") == "integrate" and draft.get("knows_solution") == "yes" and
          sorted(draft.get("saas", [])) == ["m365_business_standard", "webflow_premium_site"] and
          draft.get("saas_spend", {}).get("webflow_premium_site") == "480" and draft.get("seats") == "40", draft)
    pg.screenshot(path=f"{OUT}/form_readiness_en.png", full_page=True)
    check("readiness: no page errors", not errs, errs[:2]); pg.close()

    # ---- 2. suite: journey questions in the profile step, spend rows follow the tools picked
    pg = b.new_page(viewport={"width": 1280, "height": 900}); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(f"{BASE}/?lang=de&theme=st#/suite/sovereignty"); pg.wait_for_selector("#s-emp", timeout=15000)
    check("suite: journey questions in the profile step (de)", pg.locator("#f-jr").count() == 1 and "KI-Weg" in pg.locator(".jr-h").first.inner_text())
    pg.fill("#s-emp", "120"); pg.select_option("#f-jr", "pilot")
    pg.locator("[data-next]").first.click(); pg.wait_for_selector("[data-tool]", timeout=15000)
    before = pg.locator("[data-spend]").count()
    m365 = pg.locator('[data-tool][data-chip="m365"]')
    if not m365.count():
        pg.fill("#s-typed", "Microsoft 365"); pg.wait_for_timeout(600)
        m365 = pg.locator('[data-match][data-chip="m365"]')
    m365.first.click(); pg.wait_for_timeout(300)
    check("suite: choosing Microsoft 365 adds its spend row", before == 0 and pg.locator('[data-spend="m365_business_standard"]').count() == 1,
          (before, pg.locator("[data-spend]").count()))
    pg.fill('[data-spend="m365_business_standard"]', "9000")
    sp = pg.evaluate("Object.entries(localStorage).filter(([k]) => k.includes('profile')).map(([k, v]) => JSON.parse(v))[0] || {}")
    check("suite: shared profile keeps stage and spend", sp.get("journey_stage") == "pilot" and sp.get("saas_spend", {}).get("m365_business_standard") == "9000", sp.get("saas_spend"))
    pg.screenshot(path=f"{OUT}/form_suite_tools_de_st.png", full_page=True)
    check("suite: no page errors", not errs, errs[:2]); pg.close()

    # ---- 3. results block: submit through the API the way the form does, then render
    slots = api("/api/slots")["slots"]
    runs = {}
    for lang, stage, spend in (("en", "scale", {"webflow_premium_site": 480}), ("ar", "integrate", {}), ("de", "explore", {})):
        payload = {"profile": {"company": "Acme", "email": "eva@example.com", "name": "Eva", "lang": lang, "industry": "Financial services",
                               "size": "50-249"}, "answers": {"g1": 3, "s2": 3, "g2": 3, "v1": 3, "v2": 3, "d1": 1, "t4": 1},
                   "journey": {"journey_stage": stage, "knows_solution": "no", "saas_confirmed": ["m365_business_standard", "webflow_premium_site"],
                               "saas_spend": spend, "seats": "40"}, "consent": True}
        boundary = "----x"
        body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"payload\"\r\n\r\n{json.dumps(payload)}\r\n--{boundary}--\r\n").encode()
        req = urllib.request.Request(BASE + "/api/assessments", data=body, headers={"content-type": f"multipart/form-data; boundary={boundary}"})
        r = json.loads(urllib.request.urlopen(req, timeout=30).read())
        for _ in range(120):
            a = api(f"/api/assessments/{r['id']}?t={r['token']}")
            if a["status"] in ("done", "review", "failed"):
                break
            time.sleep(0.25)
        runs[lang] = (r, a)
        check(f"results {lang}: pipeline finished with a journey plan", a["status"] in ("done", "review") and a["result"].get("journey_plan"), a["status"])
    for theme, lang, w in (("deploysmart", "en", 1280), ("jv", "de", 1280), ("st", "ar", 1280), ("st", "en", 390), ("deploysmart", "ar", 390)):
        r, a = runs[lang]
        pg = b.new_page(viewport={"width": w, "height": 900}); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(f"{BASE}/?lang={lang}&theme={theme}#/results/{r['id']}?t={r['token']}"); pg.wait_for_selector("#journey", timeout=20000)
        tag = f"{theme}/{lang}/{w}"
        jp = a["result"]["journey_plan"]
        cur = pg.locator(".jr-steps li.cur")
        check(f"{tag}: current stage highlighted once", cur.count() == 1 and cur.get_attribute("aria-current") == "step")
        check(f"{tag}: track and deliverables shown", pg.locator(".jr-card h3").inner_text().strip() != "")
        check(f"{tag}: modules listed", pg.locator(".jr-mod").count() == len(jp["solution"]["modules"]) > 0, pg.locator(".jr-mod").count())
        if lang == "en":
            check(f"{tag}: savings card with yearly saving", pg.locator(".jr-save .jr-big").count() == 1, jp["savings"]["status"])
            src = pg.locator("#journey table.t a[href^='http']").count()
            check(f"{tag}: every savings line links its price source", src == len(jp["savings"]["lines"]) > 0, src)
        if lang == "de":
            j = jp["journey"]
            exp = abs((j["self_declared"] or 0) - j["evidence_stage"]) >= 2
            check(f"{tag}: disagreement shown in either direction when 2+ steps apart", j["disagreement"] == exp and
                  ((pg.locator(".jr-dis").count() == 1) == exp), (j["self_declared"], j["evidence_stage"]))
        if lang == "ar":
            d = pg.evaluate("getComputedStyle(document.querySelector('#journey')).direction")
            check(f"{tag}: block is right-to-left", d == "rtl", d)
        pg.wait_for_timeout(900)                     # entrance animations (translate) settle first
        ovf = pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        check(f"{tag}: no horizontal page overflow", ovf <= 1, ovf)
        pg.locator("#journey").scroll_into_view_if_needed(); pg.wait_for_timeout(300)
        pg.locator("#journey").screenshot(path=f"{OUT}/results_{theme}_{lang}_{w}.png")
        check(f"{tag}: no page errors", not errs, errs[:2])
        pg.close()
    b.close()
json.dump(checks, open(f"{OUT}/checks.json", "w"), indent=1)
print(f"{sum(checks.values())}/{len(checks)} passed"); sys.exit(0 if all(checks.values()) else 1)
