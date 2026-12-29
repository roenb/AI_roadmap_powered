"""Wizard prototype harness: real Chrome, a real engine and a local test mail server.
    python engine/tests/browser/run_petition_ui.py [output folder]
Each persona walks the whole wizard; the run fails on script errors, requests to other hosts, or horizontal scrolling."""
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.request
from email import message_from_bytes, policy
from pathlib import Path

from aiosmtpd.controller import Controller
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).parents[3]
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "petition-shots")
OUT.mkdir(parents=True, exist_ok=True)
PORT, SMTP = 8093, 8094
B = f"http://127.0.0.1:{PORT}"
mails, checks = [], []


class Sink:
    async def handle_DATA(self, server, session, env):
        mails.append((env.rcpt_tos[0], message_from_bytes(env.content, policy=policy.default)))
        return "250 OK"


def ok(name, cond, detail=""):
    checks.append({"check": name, "ok": bool(cond), "detail": str(detail)[:300]})
    print("PASS" if cond else "FAIL", name, "" if cond else detail, flush=True)


def api(path, method="GET", body=None):
    r = urllib.request.Request(B + path, json.dumps(body).encode() if body is not None else None, {"X-Admin-Token": "t" * 32, "Content-Type": "application/json"}, method=method)
    return json.load(urllib.request.urlopen(r, timeout=20))


def until(fn, secs=15):
    """Polls from outside: the page's Content-Security-Policy forbids string evaluation, so wait_for_function cannot be used."""
    end = time.time() + secs
    while time.time() < end:
        if fn():
            return
        time.sleep(.1)
    raise TimeoutError("condition not met")


def link(kind):
    return re.search(rf"\S+#{kind}=[\w-]+", mails[-1][1].get_content()).group(0)


PERSONAS = [
    {"id": "parent-phone", "size": (390, 844), "lang": "en-US", "find": "asu", "maker": "ASUS", "role": "parent", "points": ["Protect children"], "name": "Test Parent", "country": "United States", "sign": True, "share": True, "suggest": ["iaiso", "adguard-home"]},
    {"id": "home-de", "size": (1280, 900), "lang": "de-DE", "find": "fri", "maker": "FRITZ!", "name": "Test Person", "country": "Deutschland", "sign": True},
    {"id": "driver", "size": (768, 1024), "lang": "en-GB", "find": "bmw", "maker": "BMW", "points": ["Set limits"], "name": "Test Driver", "country": "United Kingdom"},
    {"id": "network-admin", "size": (1280, 900), "lang": "en-US", "find": "switch", "pick": "Cisco", "maker": "Cisco", "points": ["Include printers"], "name": "Test Admin", "country": "United States", "suggest": ["fortigate"]},
    {"id": "hosting-customer", "size": (390, 844), "lang": "de-DE", "find": "hetz", "maker": "Hetzner", "name": "Test Kundin", "country": "Deutschland", "sign": True, "says": "Crawler"},
    {"id": "developer-silicon", "size": (1280, 900), "lang": "en-US", "find": "broadc", "maker": "Broadcom", "name": "Test Dev", "country": "United States", "suggest": ["iaiso"]},
]


def main():
    data = tempfile.mkdtemp()
    smtp = Controller(Sink(), hostname="127.0.0.1", port=SMTP)
    smtp.start()
    env = {**os.environ, "DS_DATA_DIR": data, "DS_ADMIN_TOKEN": "t" * 32, "DS_PUBLIC_URL": B, "DS_SMTP_HOST": "127.0.0.1", "DS_SMTP_PORT": str(SMTP), "DS_SMTP_SECURITY": "none",
           "DS_THEME": os.environ.get("DS_THEME", "deploysmart")}
    log = open(OUT / "engine.log", "w")
    srv = subprocess.Popen([sys.executable, "-m", "uvicorn", "engine.app:app", "--port", str(PORT)], cwd=ROOT, env=env, stdout=log, stderr=log)
    try:
        for _ in range(60):
            try:
                urllib.request.urlopen(B + "/api/health", timeout=2)
                break
            except OSError:
                time.sleep(.5)
        api("/api/admin/petition/settings", "PUT", {"signing": True, "operator": "Test Operator", "privacy_url": "https://example.org/privacy", "contact_email": "p@example.org"})
        with sync_playwright() as p:
            br = p.chromium.launch(executable_path="/usr/bin/google-chrome" if Path("/usr/bin/google-chrome").exists() else None)

            def page(size, lang="en"):
                ctx = br.new_context(viewport={"width": size[0], "height": size[1]}, locale=lang, accept_downloads=True)
                pg = ctx.new_page()
                pg.errs, pg.reqs = [], []
                pg.on("pageerror", lambda e: pg.errs.append(str(e)))
                pg.on("console", lambda m: pg.errs.append(m.text) if m.type == "error" else None)
                pg.on("request", lambda r: pg.reqs.append(r.url))
                return pg
            wide = lambda pg: pg.evaluate("document.documentElement.scrollWidth-innerWidth")            # noqa: E731
            for x in PERSONAS:
                pg = page(x["size"], x["lang"])
                pg.goto(f"{B}/petition")
                pg.wait_for_selector("#p-q")
                pg.screenshot(path=OUT / f"{x['id']}-1.png")
                over = [wide(pg)]
                pg.locator("#p-q").press_sequentially(x["find"])
                if x.get("pick"):
                    ok(f"{x['id']}: a word like 'switch' lists the companies", pg.locator(".p-combo li").count() >= 20)
                    pg.screenshot(path=OUT / f"{x['id']}-1b.png")
                    pg.locator(".p-combo li", has=pg.get_by_text(x["pick"], exact=True)).click()
                else:
                    ok(f"{x['id']}: three to six letters are enough to find the company", x["maker"] in pg.locator(".p-combo li").first.inner_text())
                    pg.keyboard.press("Enter")
                ok(f"{x['id']}: Enter goes straight to the next step", pg.evaluate("document.activeElement.tagName") == "H2" and pg.locator("[name=c]").count() == (9 if x["id"] == "hosting-customer" else 10))
                ok(f"{x['id']}: driver option only for vehicles", (pg.locator("[value=driver]").count() == 1) == (x["id"] == "driver"))
                ok(f"{x['id']}: no AI offered while the admin has it off", pg.locator(".p-ai").count() == 0)
                ok(f"{x['id']}: common points are ticked, no solution is", pg.locator("[name=c]:checked").count() == 3 and pg.locator("[name=g]:checked").count() == 0)
                for t in x.get("points", []):
                    pg.locator(".p-pick", has=pg.locator("[name=c]"), has_text=t).click()
                if x.get("role"):
                    pg.select_option("#p-role", x["role"])
                if x.get("suggest"):
                    pg.click(".p-sug summary")
                    for g in x["suggest"]:
                        pg.check(f"[value={g}]")
                over.append(wide(pg))
                pg.screenshot(path=OUT / f"{x['id']}-2.png", full_page=True)
                pg.click("[data-next]")
                ok(f"{x['id']}: country is filled in from the browser", pg.input_value("#p-country") == x["country"], pg.input_value("#p-country"))
                pg.fill("#p-name", x["name"])
                pg.click(".p-sum summary >> nth=0")
                pg.click(".p-sum summary >> nth=1")
                pg.fill("#p-note", "<img src=x onerror=alert(1)> A note.")
                txt = pg.inner_text(".p-letter")
                if x.get("says"):
                    ok(f"{x['id']}: the letter fits this kind of company", x["says"] in txt)
                ok(f"{x['id']}: note is shown as text", pg.locator(".p-letter img").count() == 0 and "A note." in txt)
                ok(f"{x['id']}: IAIso is named only when chosen", ("IAIso" in txt) == ("iaiso" in x.get("suggest", [])))
                pg.screenshot(path=OUT / f"{x['id']}-4.png", full_page=True)
                over.append(wide(pg))
                with pg.expect_download() as d:
                    pg.click("[data-pdf]")
                d.value.save_as(OUT / f"{x['id']}.pdf")
                ok(f"{x['id']}: PDF downloads", (OUT / f"{x['id']}.pdf").read_bytes()[:4] == b"%PDF")
                over.append(wide(pg))
                if x.get("sign"):
                    n = len(mails)
                    pg.fill("#p-mail", f"{x['id']}@example.org")
                    pg.click("#p-name")
                    pg.keyboard.press("Enter")
                    until(lambda: pg.locator("form .p-err").text_content())
                    ok(f"{x['id']}: no signature without consent", len(mails) == n)
                    pg.errs = [e for e in pg.errs if "422" not in e]                        # the refusal above is expected
                    for c in ["consent"] + (["share"] if x.get("share") else []):
                        pg.check(f"[data-c={c}]")
                    pg.screenshot(path=OUT / f"{x['id']}-5.png", full_page=True)
                    pg.click("form .btn")
                    pg.wait_for_selector("form", state="detached")
                    before = api("/api/admin/petition")["totals"].get("confirmed", 0)
                    pg.goto(link("confirm"))
                    pg.reload()
                    pg.goto("about:blank")
                    pg.goto(link("confirm"))
                    pg.wait_for_selector(".p-body .btn")
                    ok(f"{x['id']}: opening the link alone confirms nothing", api("/api/admin/petition")["totals"].get("confirmed", 0) == before)
                    pg.click(".p-body .btn")
                    pg.wait_for_selector(".p-body .btn", state="detached")
                    ok(f"{x['id']}: signature confirmed", api("/api/admin/petition")["totals"]["confirmed"] == before + 1)
                ok(f"{x['id']}: no horizontal scrolling", max(over) <= 0, over)
                ok(f"{x['id']}: no script errors", not pg.errs, pg.errs)
                ok(f"{x['id']}: nothing requested from other hosts", all(u.startswith((B, "blob:", "data:", "about:")) for u in pg.reqs), [u for u in pg.reqs if not u.startswith(B)])
                pg.context.close()
            withdraw = link("withdraw")
            # keyboard only, from the empty page to a sent request
            pg = page((1280, 900), "en-US")
            pg.goto(B + "/petition")
            pg.click("#p-q")
            pg.keyboard.type("netg")
            pg.keyboard.press("Enter")

            def tab_to(css):
                for _ in range(60):
                    if pg.evaluate("c=>document.activeElement.matches(c)", css):
                        return True
                    pg.keyboard.press("Tab")
                return False
            tab_to("[data-next]")
            pg.keyboard.press("Enter")
            tab_to("#p-name")
            pg.keyboard.type("Key Board")
            pg.keyboard.press("Tab")
            pg.keyboard.type("key@gmial.com")
            pg.keyboard.press("Tab")
            ok("keyboard: a mistyped mail domain gets a correction", pg.locator(".p-mean button").count() == 1)
            pg.keyboard.press("Enter")
            ok("keyboard: the correction is applied", pg.input_value("#p-mail") == "key@gmail.com", pg.input_value("#p-mail"))
            tab_to("#p-country")
            pg.keyboard.type("austri")
            pg.keyboard.press("Enter")
            ok("keyboard: country completes from a few letters", pg.input_value("#p-country") == "Austria")
            pg.fill("#p-country", "Atlantis")
            tab_to("[data-c=consent]")
            pg.keyboard.press("Space")
            n = len(mails)
            pg.click(".p-main")
            ok("country: an unknown one is refused", len(mails) == n and "country" in pg.inner_text("form .p-err").lower(), pg.inner_text("form .p-err"))
            pg.fill("#p-country", "germ")                                                       # leaving the field takes the only match
            pg.click("#p-name")
            ok("country: leaving the field takes the only match", pg.input_value("#p-country") == "Germany", pg.input_value("#p-country"))
            pg.keyboard.press("Enter")
            pg.wait_for_selector("[data-restart]")
            pg.click("[data-restart]")
            pg.locator(".p-chips button").first.click()
            pg.click("[data-next]")
            ok("next maker: name, email and country are kept, consent is not", pg.input_value("#p-name") == "Key Board" and pg.input_value("#p-mail") == "key@gmail.com" and pg.input_value("#p-country") == "Germany" and not pg.is_checked("[data-c=consent]"))
            attrs = pg.evaluate("['#p-name','#p-mail','#p-country','#p-place'].map(q=>document.querySelector(q).autocomplete)")
            ok("autofill: every field tells the browser what it is", attrs == ["name", "email", "country-name", "address-level2"], attrs)
            pg.context.close()
            pg = page((390, 844), "en-US")
            pg.goto(B + "/petition?maker=nvidia")
            ok("maker link: skips the first step", pg.locator("[name=c]").first.is_visible() if not pg.wait_for_selector("[name=c]") else True)
            ok("solutions: a maker's own product isn't suggested to it", pg.locator("[value=nvidia-openshell]").count() == 0 and pg.locator("[value=iaiso]").count() == 1)
            pg.click("#p-compare summary")
            ok("comparison: fourteen rows, each with a source, and no sideways page scroll", pg.locator("#p-compare tbody tr").count() == 14 and pg.locator("#p-compare tbody a").count() == 14 and wide(pg) <= 0)
            pg.locator("#p-compare").screenshot(path=OUT / "comparison-phone.png")
            pg.context.close()
            # optional on-device AI
            api("/api/admin/petition/settings", "PUT", {"ai_helper": True})
            pg = page((1280, 900))
            pg.goto(B + "/petition?lang=en&maker=asus")
            pg.wait_for_selector(".p-ai")
            heavy = lambda: [u for u in pg.reqs if "ort" in u or "onnx" in u or "worker" in u]             # noqa: E731
            ok("AI: nothing is downloaded before permission", not heavy(), heavy())
            pg.screenshot(path=OUT / "ai-permission.png")
            t0 = time.time()
            pg.click("[data-yes]")
            pg.wait_for_selector("#p-say", timeout=60000)
            ready = time.time() - t0
            n = len(pg.reqs)
            pg.fill("#p-say", "An autonomous agent deleted files, a human should approve risky actions")
            pg.click("[data-go]")
            until(lambda: pg.locator("#p-aimsg").text_content())
            ok("AI: suggests a fitting point", pg.locator("[value=agents]").is_checked(), pg.inner_text("#p-aimsg"))
            ok("AI: the text is not sent anywhere", len(pg.reqs) == n, pg.reqs[n:])
            pg.screenshot(path=OUT / "ai-suggestion.png")
            pg.locator("[value=agents]").uncheck()
            ok("AI: a suggestion can be removed", not pg.locator("[value=agents]").is_checked())
            pg.click("[data-stop]")
            ok("AI: can be turned off again", pg.locator("[data-yes]").count() == 1)
            ok("AI: no script errors", not pg.errs, pg.errs)
            print(f"AI ready in {ready:.1f}s")
            import numpy as np
            sys.path.insert(0, str(ROOT))
            from engine.petition.model.train import features
            text = "Größe & Übermut: Meine Kinder nutzen KI!"
            js = pg.evaluate("async t=>{const m=await import('/static/petition-worker.js');return [...m.features(t,4096)]}", text)
            ok("AI: browser and training use the same features", np.allclose(js, features(text), atol=1e-6))
            pg.context.close()
            # site integration
            pg = page((1280, 900))
            pg.goto(B + "/?lang=en")
            pg.wait_for_selector("#petition-home")
            pg.locator("#petition-home").scroll_into_view_if_needed()
            pg.wait_for_timeout(700)
            pg.screenshot(path=OUT / "homepage.png")
            ok("site: homepage links to the petition", pg.locator("nav [data-petition]").count() == 1)
            ok("site: section, info link and logo", pg.locator("#petition-home a[href='/petition/about']").count() == 1 and pg.locator(".hero .p-pill").count() == 1 and pg.evaluate("document.querySelector('.logo img.mark').naturalWidth > 0"))
            dot = "document.querySelector('#petition-scene .ps-dot').getAttribute('cx')"
            x0 = pg.evaluate(dot); pg.wait_for_timeout(400)
            ok("scene: traffic moves", pg.evaluate(dot) != x0)
            ok("scene: today nothing is shown", "AI chatbot" not in pg.locator("#petition-scene").inner_text())
            pg.click("#petition-scene [data-m='1']")
            ok("scene: with controls the services have names", "AI chatbot" in pg.locator("#petition-scene").inner_text() and pg.locator("#petition-scene .ps-gate").count() == 1)
            for size in ((1280, 900), (390, 844)):                         # the information page
                for lang in ("en", "de", "fr", "es", "vi", "zh", "ar"):
                    ab = page(size)
                    ab.goto(B + f"/petition/about?lang={lang}")
                    ab.wait_for_selector("#a-scene svg")
                    for place in ("work", "host", "car", "home"):
                        ab.click(f"#a-scene [data-p={place}]")
                    ab.click("#d-see [data-v='1']")
                    ab.click("#d-log button")
                    bad = ab.locator(".a-chain .bad").count()
                    ab.click("#d-log button")
                    ab.click("#d-stop button")
                    until(lambda: ab.locator("#d-stop .a-num span").inner_text() == "20")
                    ab.wait_for_timeout(300)
                    fine = ab.locator("#d-see li.on").count() == 12 and bad == 3 and ab.locator(".a-chain .bad").count() == 0 and ab.locator("#d-stop .a-num span").inner_text() == "20"
                    ok(f"about {lang} {size[0]}: demos work, nothing spills over", fine and ab.locator(".a-mx tbody tr").count() == 14 and ab.evaluate("document.documentElement.scrollWidth <= innerWidth"))
                    ok(f"about {lang} {size[0]}: no name in the drawing is cut", ab.evaluate("""() => [...document.querySelectorAll('#a-scene .ps-node')].every(g => g.lastChild.getBBox().width <= g.firstChild.getBBox().width)"""))
                    ab.context.close()
            for lang, find, home in (("fr", "ovh", "Allemagne"), ("es", "cisco", "Alemania"), ("vi", "cisco", "Đức"), ("zh", "cisco", "德国"), ("ar", "cisco", "ألمانيا")):       # the wizard, start to letter
                ab = page((390, 844))
                ab.goto(B + f"/petition?lang={lang}")
                ab.fill("#p-q", find)
                ab.keyboard.press("Enter")
                ab.click("[data-next]")
                ab.fill("#p-country", home)
                ab.keyboard.press("Enter")
                ab.fill("#p-name", "Ada Example")
                body = ab.locator(".p-letter").text_content()
                html = ab.evaluate("[document.documentElement.lang, document.documentElement.dir, document.documentElement.scrollWidth <= innerWidth]")
                ok(f"wizard {lang}: letter, country and direction", home in body and html == ["zh-Hans" if lang == "zh" else lang, "rtl" if lang == "ar" else "ltr", True])
                with ab.expect_download() as d:
                    ab.click("[data-pdf]")
                d.value.save_as(OUT / f"letter-{lang}.pdf")
                ab.select_option("#p-lang", "en")                             # switching keeps what was entered
                until(lambda: ab.evaluate("document.documentElement.lang") == "en")
                ok(f"wizard {lang}: switching language keeps the answers", ab.input_value("#p-name") == "Ada Example" and ab.input_value("#p-country") == "Germany")
                ab.context.close()
            pg.goto(B + "/admin")
            pg.fill("#tok", "t" * 32)
            pg.click("#go")
            pg.wait_for_selector(".p-admin tr[data-id]")
            pg.locator(".p-admin").screenshot(path=OUT / "admin.png")
            pg.fill(".p-admin [data-f]", "asus")
            row = pg.locator("tr[data-id=asus]")
            row.locator("[data-c]").fill("info@maker.example")
            row.locator("[data-u]").fill("https://maker.example/contact")
            row.locator("[data-v]").click()
            until(lambda: "verified 2" in (pg.locator("tr[data-id=asus]").first.text_content() if pg.locator("tr[data-id=asus]").count() else ""))
            with pg.expect_download() as d:
                pg.locator("tr[data-id=asus] [data-p]").click()
            d.value.save_as(OUT / "pack-asus.zip")
            api("/api/admin/petition/settings", "PUT", {"send_from": 10})
            for i in range(9):                                                                 # ten in total: the real page signed once, these use the API
                import importlib
                st = importlib.import_module("engine.petition.store").Store(Path(data))
                o = st.oem("asus", True)
                from engine.petition import core
                ch = core.parse_choice({"role": "home", "concerns": ["limits"], "name": f"Test Signer {i}"})
                st.confirm(st.sign(o, ch, f"s{i}@example.org", True, False, {"at": time.time(), "version": "test", "text": "test"}))
            pg.reload()
            pg.wait_for_selector("tr[data-id=asus]")
            pg.on("dialog", lambda d: d.accept())
            n = len(mails)
            pg.locator("tr[data-id=asus] [data-send-now]").click()
            until(lambda: len(mails) > n, 30)
            to, m = mails[-1]
            ok("service: the petition reaches the maker's mail server as a PDF", to == "info@maker.example" and next(m.iter_attachments()).get_payload(decode=True)[:4] == b"%PDF" and m["Reply-To"] == "p@example.org", to)
            until(lambda: pg.locator("tr[data-id=asus] [data-send-now]").is_disabled())
            ok("service: it can't be sent twice", len(mails) == n + 1)
            pg.locator(".p-admin").screenshot(path=OUT / "admin-sent.png")
            ok("admin: delivery pack downloads after the contact is verified", (OUT / "pack-asus.zip").stat().st_size > 5000)
            known = "Cannot read properties of undefined (reading 'bg')"        # design switcher in crm_admin.js, present before the petition
            ok("site and admin: no new script errors", not [e for e in pg.errs if known not in e], pg.errs)
            pg.goto(withdraw)
            pg.wait_for_selector(".p-body .btn")
            pg.click(".p-body .btn")
            pg.wait_for_selector(".p-body .btn", state="detached")
            ok("withdrawing deletes the signature", api("/api/admin/petition")["totals"]["confirmed"] == 11)
            br.close()
    finally:
        srv.terminate()
        smtp.stop()
    (OUT / "results.json").write_text(json.dumps(checks, indent=1))
    bad = [c for c in checks if not c["ok"]]
    print(f"{len(checks) - len(bad)}/{len(checks)} checks passed")
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
