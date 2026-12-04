"""Chrome checks for v1.2.0: joint-venture CI, mirrored layout flow, tooltips and glossary, in several languages.

Engine must run with DS_THEME=jv (flow auto -> rtl):
  BASE=http://127.0.0.1:8097 OUT=/tmp/theme python engine/tests/browser/run_theme_ui.py
"""
import json
import os
import sys
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

BASE = os.environ.get("BASE", "http://127.0.0.1:8097")
CHROME = os.environ.get("CHROME", "/usr/bin/google-chrome")
OUT = Path(os.environ.get("OUT", "/tmp/theme_ui"))
OUT.mkdir(parents=True, exist_ok=True)
checks: dict = {}


def check(name, ok, detail=""):
    checks[name] = {"ok": bool(ok), "detail": str(detail)}
    print(("PASS " if ok else "FAIL ") + name + (f"  ({detail})" if detail else ""))


def box(page, sel):
    return page.locator(sel).first.bounding_box()


FIELD_JS = """() => {
  const rgba = c => { const m = c.match(/rgba?\\(([^)]+)\\)/); if (!m) return [0, 0, 0, 0];
    const v = m[1].split(/[ ,\\/]+/).filter(Boolean).map(Number); return [v[0], v[1], v[2], v.length > 3 ? v[3] : 1]; };
  const over = (f, b) => [0, 1, 2].map(i => f[i] * f[3] + b[i] * (1 - f[3])).concat(1);
  const lum = c => { const t = c.slice(0, 3).map(x => { x /= 255; return x <= 0.03928 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4; });
    return 0.2126 * t[0] + 0.7152 * t[1] + 0.0722 * t[2]; };
  const ratio = (a, b) => { const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };
  const bgOf = el => { const layers = []; for (let n = el; n && n.nodeType === 1; n = n.parentElement) {
      const c = rgba(getComputedStyle(n).backgroundColor); if (c[3] > 0) layers.push(c); if (c[3] >= 1) break; }
    let b = [255, 255, 255, 1]; for (let i = layers.length - 1; i >= 0; i--) b = over(layers[i], b); return b; };
  const out = [];
  const visible = el => { const r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
  document.querySelectorAll("input:not([type=checkbox]):not([type=radio]):not([type=hidden]),select,textarea").forEach(el => {
    if (!visible(el)) return;
    const id = el.id || el.name || el.tagName.toLowerCase(), bg = bgOf(el);
    out.push({what: id + " text", r: ratio(over(rgba(getComputedStyle(el).color), bg), bg)});
    if (el.placeholder) out.push({what: id + " placeholder", r: ratio(over(rgba(getComputedStyle(el, "::placeholder").color), bg), bg)});
    if (el.tagName === "SELECT") [...el.options].forEach(o => {
      const cs = getComputedStyle(o); let ob = rgba(cs.backgroundColor); ob = ob[3] > 0 ? over(ob, bg) : bg;
      out.push({what: id + " option " + (o.value || "(empty)"), r: ratio(over(rgba(cs.color), ob), ob)}); });
  });
  return out.map(x => ({what: x.what, r: Math.round(x.r * 100) / 100}));
}"""


def field_contrast(page, label, hashes):
    """Every visible input, select, textarea, placeholder and <option> must be >= 4.5:1 against its own surface."""
    rows = []
    for h in hashes:
        page.goto(BASE + h)
        page.wait_for_timeout(600)
        rows += [dict(x, page=h) for x in page.evaluate(FIELD_JS)]
    bad = [x for x in rows if x["r"] < 4.5]
    check(f"{label}: field text, placeholders and option lists >= 4.5:1 ({len(rows)} pairs)", rows and not bad,
          bad[:6] or f"min {min(x['r'] for x in rows)}")
    (OUT / f"field_contrast_{label.replace(' ', '_')}.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False))


def main():
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
        ctx = b.new_context(viewport={"width": 1360, "height": 900})
        page = ctx.new_page()
        errors, external = [], []
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("request", lambda r: external.append(r.url) if not r.url.startswith((BASE, "data:", "blob:")) else None)

        # ---- English, JV theme, mirrored flow
        page.goto(BASE + "/?lang=en#/")
        page.wait_for_selector(".hub-card")
        attrs = page.evaluate("() => [document.documentElement.dataset.theme, document.documentElement.dataset.flow, document.documentElement.dir]")
        check("JV theme and mirrored flow active, text stays LTR", attrs == ["jv", "rtl", "ltr"], attrs)
        check("co-brand lockup shows both names", "tok ai" in page.locator("#brand").inner_text(), page.locator("#brand").inner_text())
        bg = page.evaluate("() => getComputedStyle(document.body).backgroundColor")
        check("beige page background", bg in ("rgb(244, 236, 223)",), bg)
        logo, nav = box(page, ".logo"), box(page, "header.top nav")
        check("logo sits on the right, navigation on the left", logo["x"] > nav["x"], (logo["x"], nav["x"]))
        page.wait_for_timeout(1200)
        page.screenshot(path=str(OUT / "11-jv-home-en.png"))
        page.locator("#hub").scroll_into_view_if_needed()
        page.wait_for_timeout(800)
        page.screenshot(path=str(OUT / "12-jv-hub-en.png"))
        cards = page.locator(".hub-card")
        check("first hub card is on the right", cards.nth(0).bounding_box()["x"] > cards.nth(1).bounding_box()["x"])

        page.goto(BASE + "/?lang=en#/suite/governance")
        page.wait_for_selector("#s-emp")
        page.fill("#s-emp", "60")
        page.locator('[data-use="hr"]').click()
        rail, pane = box(page, ".rail"), box(page, "#pane")
        check("progress rail on the right of the form", rail["x"] > pane["x"], (rail["x"], pane["x"]))
        tip = page.locator(".tip").first
        tip.focus()
        page.wait_for_timeout(250)
        vis = page.evaluate("() => getComputedStyle(document.activeElement.nextElementSibling).display")
        check("info tooltip opens on keyboard focus", vis == "block", vis)
        page.keyboard.press("Escape")
        page.wait_for_timeout(250)
        check("Escape closes the tooltip", page.evaluate("() => !document.activeElement.classList.contains('tip')"))
        page.screenshot(path=str(OUT / "13-jv-profile-en.png"), full_page=True)
        page.locator("[data-next]").click()
        page.wait_for_selector("[data-group]")
        legend = page.locator(".legend-bd dd").count()
        check("badge legend explains all badge types", legend == 5, legend)
        page.locator("[data-next]").click()
        page.wait_for_selector(".q[data-q]")
        q = page.locator(".q[data-q]").first
        b0, b4 = q.locator('[data-v="0"]').bounding_box(), q.locator('[data-v="4"]').bounding_box()
        check("answer scale reads from the right (0 at the right edge)", b0["x"] > b4["x"], (b0["x"], b4["x"]))
        q.locator('[data-v="2"]').click()
        q.locator('[data-v="2"]').focus()
        page.keyboard.press("ArrowRight")
        now = q.locator('[aria-checked="true"]').get_attribute("data-v")
        check("ArrowRight moves to the option visually on the right (lower value)", now == "1", now)
        gl = page.locator(".gl")
        check("glossary terms are marked in questions", gl.count() >= 1, gl.count())
        gl.first.focus()
        page.wait_for_timeout(250)
        check("glossary tooltip opens on focus",
              page.evaluate("() => getComputedStyle(document.activeElement.nextElementSibling).display") == "block")
        page.locator(".whybtn").first.focus()
        page.wait_for_timeout(250)
        txt = page.locator(".whybtn").first.locator("xpath=following-sibling::*[1]").inner_text()
        check("why-we-ask lists standards and clauses", "AI" in txt or "ISO" in txt, txt[:80])
        page.screenshot(path=str(OUT / "14-jv-questions-en.png"))
        page.locator("details.levels summary").first.click()
        check("levels explainer lists 5 levels + N/A", page.locator("details.levels[open] dl > div").count() == 6)

        # ---- German and Arabic in JV
        for lang, want_dir in (("de", "ltr"), ("ar", "rtl"), ("zh", "ltr")):
            page.evaluate("() => localStorage.removeItem('ds.suite.security.v1')")   # start each language fresh
            page.goto(BASE + f"/?lang={lang}#/suite/security")
            page.wait_for_selector("#s-emp")
            page.fill("#s-emp", "20")
            page.locator("[data-next]").click()
            page.wait_for_selector("[data-group]")
            page.locator("[data-next]").click()
            page.wait_for_selector(".q[data-q]")
            d = page.evaluate("() => document.documentElement.dir")
            q = page.locator(".q[data-q]").first
            b0, b4 = q.locator('[data-v="0"]').bounding_box(), q.locator('[data-v="4"]').bounding_box()
            check(f"{lang}: direction {want_dir}, scale starts at the right", d == want_dir and b0["x"] > b4["x"], (d, b0["x"], b4["x"]))
            en_words = page.locator(".q .qt").first.inner_text()
            check(f"{lang}: question shown in the selected language", "We keep" not in en_words, en_words[:60])
            page.screenshot(path=str(OUT / f"15-jv-questions-{lang}.png"))

        # ---- preview override back to the DeploySmart CI on this device
        page.goto(BASE + "/?lang=en&theme=deploysmart&flow=ltr#/")
        page.wait_for_selector(".hub-card")
        attrs = page.evaluate("() => [document.documentElement.dataset.theme, document.documentElement.dataset.flow]")
        check("?theme=deploysmart&flow=ltr previews the original CI", attrs == ["deploysmart", "ltr"], attrs)
        page.goto(BASE + "/?theme=server&flow=server#/")
        page.wait_for_selector(".hub-card")
        check("?theme=server returns to the server setting",
              page.evaluate("() => document.documentElement.dataset.theme") == "jv")
        # ---- R4: hostile preview values are ignored; reading-order scales inside a mirrored frame
        page.goto(BASE + "/?theme=%3Cscript%3Ealert(1)%3C/script%3E&flow=evil#/")
        page.wait_for_selector(".hub-card")
        attrs = page.evaluate("() => [document.documentElement.dataset.theme, document.documentElement.dataset.flow]")
        check("hostile ?theme/?flow values are ignored", attrs == ["jv", "rtl"], attrs)
        page.evaluate("() => localStorage.removeItem('ds.suite.governance.v1')")
        page.goto(BASE + "/?lang=en&scale=reading#/suite/governance")
        page.wait_for_selector("#s-emp")
        page.fill("#s-emp", "60")
        page.locator("[data-next]").click()
        page.wait_for_selector("[data-group]")
        page.locator("[data-next]").click()
        page.wait_for_selector(".q[data-q]")
        q = page.locator(".q[data-q]").first
        b0, b4 = q.locator('[data-v="0"]').bounding_box(), q.locator('[data-v="4"]').bounding_box()
        rail, pane = box(page, ".rail"), box(page, "#pane")
        check("scale=reading keeps 0 at the left while the frame stays mirrored", b0["x"] < b4["x"] and rail["x"] > pane["x"])
        q.locator('[data-v="2"]').click()
        q.locator('[data-v="2"]').focus()
        page.keyboard.press("ArrowRight")
        check("ArrowRight follows reading order there", q.locator('[aria-checked="true"]').get_attribute("data-v") == "3")
        page.screenshot(path=str(OUT / "16-jv-scale-reading-en.png"))
        page.goto(BASE + "/?scale=server#/")
        page.wait_for_selector(".hub-card")
        contrast_color = page.evaluate("() => getComputedStyle(document.querySelector('#brand .partner')).color")
        check("partner wordmark uses the AA-compliant bronze", contrast_color == "rgb(138, 94, 30)", contrast_color)
        # ---- previewing another design takes that design's partner and flow, not the saved one's
        for t, want in (("deploysmart", ["deploysmart", "ltr", "DeploySmart AI"]), ("st", ["st", "ltr", "DeploySmart AI×tok ai"])):
            page.goto(BASE + f"/?theme={t}#/")
            page.wait_for_selector(".hub-card")
            got = page.evaluate("() => [document.documentElement.dataset.theme, document.documentElement.dataset.flow, document.querySelector('#brand').textContent]")
            check(f"preview ?theme={t}: own partner and flow", got == want, got)
        page.goto(BASE + "/?theme=st#/")
        page.wait_for_selector(".hub-card")
        mark = page.evaluate("() => [getComputedStyle(document.querySelector('.logo .mark-st')).display, getComputedStyle(document.querySelector('.logo .mark-ds')).display]")
        check("st shows the SmartTasks logo mark", mark == ["block", "none"], mark)
        page.screenshot(path=str(OUT / "17-st-home-en.png"))
        page.goto(BASE + "/?theme=server#/")
        # ---- fields against their own background: JV and the original CI, several languages
        pages = ["/?lang={l}#/", "/?lang={l}#/assess", "/?lang={l}#/suite/sovereignty"]
        for theme in ("jv", "deploysmart", "st"):
            for lang in ("en", "ar", "zh"):
                page.goto(BASE + f"/?theme={theme}#/")
                page.evaluate("() => { for (const k of Object.keys(localStorage)) if (k.startsWith('ds.suite.') || k.startsWith('ds.draft')) localStorage.removeItem(k) }")
                field_contrast(page, f"{theme} {lang}", [p.format(l=lang) for p in pages])
        page.goto(BASE + "/?theme=server#/")
        page.wait_for_selector(".hub-card")
        check("no console errors", not errors, "; ".join(errors)[:300])
        check("no requests leave the origin", not external, ", ".join(external)[:200])
        b.close()
    (OUT / "theme_checks.json").write_text(json.dumps(checks, indent=1))
    sys.exit(0 if all(c["ok"] for c in checks.values()) else 1)


if __name__ == "__main__":
    main()
