"""Petition machine: letters, consent, privacy, administration, delivery."""
import io
import itertools
import json
import re
import shutil
import subprocess
import types
import zipfile
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from engine.petition import core, pack, routes
from engine.petition.store import Store

STATIC = Path(__file__).parents[1] / "static"
A = {"X-Admin-Token": "adm"}
READY = {"signing": True, "operator": "Test Operator, Street 1", "privacy_url": "https://example.org/privacy", "contact_email": "p@example.org"}
SIGN = {"oem": "fritz", "role": "parent", "concerns": ["children", "limits"], "name": "Ada Example", "place": "Berlin", "country": "DE", "note": "Please help.",
        "lang": "en", "email": "Ada@Example.org", "consent": True, "share": True}


@pytest.fixture
def px(tmp_path):
    sent = []
    st = Store(tmp_path)
    s = types.SimpleNamespace(admin_token="adm", public_url="https://p.example", mail_from="P <p@example.org>", smtp_enabled=True)

    def deliver(m, ref, red):
        sent.append((m, red))
        return {"sent": not px_fail, **({"smtp": "refused"} if px_fail else {})}
    px_fail = []
    app = FastAPI()
    app.include_router(routes.make_router(st, s, STATIC, deliver))
    c = TestClient(app)
    c.st, c.sent, c.tmp, c.fail = st, sent, tmp_path, px_fail
    return c


@pytest.fixture
def no_limits(monkeypatch):
    monkeypatch.setattr(routes.Rate, "ok", lambda *_: True)


def tok(m, kind):
    return re.search(rf"#{kind}=([\w-]+)", m.get_content()).group(1)


def signed(px, **kw):
    if not px.st.settings()["signing"]:
        assert px.put("/api/admin/petition/settings", json=READY, headers=A).status_code == 200
    assert px.post("/api/petition/sign", json={**SIGN, **kw}).status_code == 200
    assert px.post("/api/petition/confirm", json={"token": tok(px.sent[-1][0], "confirm")}).status_code == 200


# ------------------------------------------------------------------ content
def test_directory_is_clean():
    o = core.base_oems()
    assert len(o) >= 380 and len({x["id"] for x in o}) == len(o)
    assert {x["category"] for x in o} == set(core.content()["categories"])
    assert all(re.fullmatch(r"[a-z0-9.-]+\.[a-z]{2,}", x["website"]) for x in o)
    assert not any("contact" in k or "email" in k for x in o for k in x)            # no guessed contacts ship with it


def test_every_letter_is_complete():
    c = core.content()
    for o, g in itertools.product(core.base_oems(), core.LANGS):
        x = core.compose(o, core.parse_choice({"role": "home", "concerns": ["limits"], "lang": g}))
        assert o["brand"] in x["subject"] and o["brand"] in x["body"] and not re.search(r"[{}]", x["subject"] + x["body"])
    assert all(c["ui"][g].keys() == c["ui"]["en"].keys() for g in core.LANGS)


def test_letters_name_no_product_unless_the_signer_suggests_one():
    pick = {"role": "home", "concerns": ["limits"]}
    for o, g in itertools.product(core.base_oems(), core.LANGS):
        x = core.compose(o, core.parse_choice({**pick, "lang": g}))
        assert "IAIso" not in x["subject"] + x["body"] + core.petition_text(o, g)["body"]
    x = core.compose(px_oem("asus"), core.parse_choice({**pick, "suggest": ["nvidia-openshell", "made-up"], "other": "My idea"}))["body"]
    assert "NVIDIA OpenShell, My idea." in x and "IAIso" not in x and "made-up" not in x


def test_recommending_iaiso_states_its_real_status():
    for g, (preview, none) in {"en": ("open-source preview", "no router port yet"), "de": ("quelloffene Vorabversion", "Portierung für Router gibt es noch nicht")}.items():
        x = core.compose(px_oem("asus"), core.parse_choice({"role": "home", "concerns": ["limits"], "suggest": ["iaiso"], "lang": g}))["body"]
        assert preview in x and none in x
    broadcom = core.compose(px_oem("broadcom"), core.parse_choice({"role": "home", "concerns": ["limits"], "suggest": ["iaiso"]}))["body"]
    assert "no network chip port yet" in broadcom
    assert not re.search(r"certified|guarantee|endorsed by|partner(ed|ship)", json.dumps(core.content()["letter"]["en"]), re.I)


def test_every_kind_of_company_gets_fitting_words():
    c = core.content()
    cats = {o["category"] for o in core.base_oems()}
    assert {"enterprise", "server", "office", "hosting"} <= cats and all(c["categories"][k]["words"] for k in cats)
    ids = {o["id"] for o in core.base_oems()}
    assert all(set(s["quick"]) <= ids and len(s["quick"]) == 6 for s in c["segments"])
    fits = lambda x, k: k in x.get("only", [k]) and k not in x.get("not", [])                    # noqa: E731
    for k in cats:                                                                              # what is ticked in advance must be on offer
        role = next(r for r in c["roles"] if r["id"] == c["role_for"].get(k, c["role_for"]["default"]))
        start = c["start_points"].get(k, c["start_points"]["default"])
        assert fits(role, k) and all(fits(x, k) for x in c["concerns"] if x["id"] in start)
    for i in ("hetzner", "aws", "cisco", "supermicro", "canon"):
        o = px_oem(i)
        x = core.compose(o, core.parse_choice({"role": c["role_for"][o["category"]], "concerns": c["start_points"][o["category"]]}))["body"]
        assert "router" not in x.lower() and ("customer" in x and "owner" not in x if o["category"] == "hosting" else "owner" in x)


def test_comparison_is_complete_and_its_headline_is_true():
    s = core.solutions()
    cols = [c["id"] for c in s["columns"]]
    assert all(x[c] in ("yes", "part", "no") for x in s["items"] for c in cols) and all(x["source"].startswith("https://") and all(x[g] for g in core.LANGS) for x in s["items"])
    assert not [x["name"] for x in s["items"] if all(x[c] == "yes" for c in s["needs"])]         # "none of them does all five"
    names = [x["name"].lower() for x in s["items"] if x.get("suggest", True)]
    assert names == sorted(names)                                                               # alphabetical: IAIso gets no better place
    assert {m for x in s["items"] for m in x["makers"]} <= {o["id"] for o in core.base_oems()}


def px_oem(i):
    return next(o for o in core.base_oems() if o["id"] == i)


@pytest.mark.skipif(not shutil.which("node"), reason="node is needed to compare the browser composer")
def test_browser_and_server_write_the_same_letter(tmp_path):
    c = core.content()
    cases = [{"oem": o["id"], "role": c["roles"][i % len(c["roles"])]["id"], "concerns": [c["concerns"][(i + k) % 10]["id"] for k in range(1 + i % 4)], "lang": g,
              "note": "Zeile 1\nüber {brand} & <b>" if i % 3 else "", "name": "Ada", "place": "" if i % 2 else "Berlin", "country": "DE" if i % 5 else "",
              "suggest": [x["id"] for k, x in enumerate(core.solutions()["items"]) if (i >> k % 6) & 1], "other": "X & Y" if i % 7 == 0 else ""}
             for (i, o), g in itertools.product(enumerate(core.base_oems()), core.LANGS)]
    (tmp_path / "in.json").write_text(json.dumps({"D": {**c, "oems": core.base_oems(), "solutions": core.solutions(), "countries": core.countries()}, "cases": cases}))
    js = (f"const {{compose}}=require({json.dumps(str(STATIC / 'petition.js'))});const x=JSON.parse(require('fs').readFileSync({json.dumps(str(tmp_path / 'in.json'))}));"
          "console.log(JSON.stringify(x.cases.map(k=>compose(x.D,x.D.oems.find(o=>o.id===k.oem),{...k,suggest:k.suggest.filter(i=>x.D.solutions.items.find(s=>s.id===i).suggest!==false)}))))")
    got = json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)
    want = [core.compose(px_oem(k["oem"]), core.parse_choice(k)) for k in cases]
    assert got == want and len(want) == len(core.LANGS) * len(core.base_oems())


def test_clean_removes_hidden_characters():
    assert core.clean("A\u202eb\x00\r\nBcc: x", 80) == "Ab Bcc: x"
    with pytest.raises(core.Invalid):
        core.parse_choice({"role": "home", "concerns": ["children", "limits", "agents", "open", "local"]})


# ------------------------------------------------------------------ signing
def test_signing_starts_closed_and_needs_a_responsible_operator(px):
    assert px.get("/api/petition/bundle").json()["signing"] is False
    assert px.post("/api/petition/sign", json=SIGN).status_code == 403
    assert px.put("/api/admin/petition/settings", json={"signing": True}, headers=A).status_code == 422
    assert px.put("/api/admin/petition/settings", json=READY, headers=A).status_code == 200


def test_only_confirmed_signatures_count(px):
    px.put("/api/admin/petition/settings", json=READY, headers=A)
    px.post("/api/petition/sign", json=SIGN)
    assert px.st.totals() == {"pending": 1} and px.st.oem("fritz", True)["confirmed"] == 0
    t = tok(px.sent[-1][0], "confirm")
    assert px.post("/api/petition/confirm", json={"token": t}).status_code == 200
    assert px.st.oem("fritz", True)["confirmed"] == 1
    assert px.post("/api/petition/confirm", json={"token": t}).status_code == 404               # a link works once


@pytest.mark.parametrize("bad", [{"country": "Germany"}, {"consent": False}, {"consent": "yes"}, {"email": "nope"}, {"email": "a@b.org\nBcc: x@y.org"}, {"name": ""},
                                 {"role": "admin"}, {"concerns": []}])
def test_refuses_incomplete_signatures(px, bad):
    px.put("/api/admin/petition/settings", json=READY, headers=A)
    assert px.post("/api/petition/sign", json={**SIGN, **bad}).status_code == 422 and not px.sent


def test_one_address_counts_once_and_the_answer_does_not_reveal_it(px):
    signed(px)
    n = len(px.sent)
    r = px.post("/api/petition/sign", json={**SIGN, "email": "ada@example.ORG"})
    assert r.json() == {"ok": True} and len(px.sent) == n and px.st.totals() == {"confirmed": 1}


def test_email_is_deleted_on_confirmation_unless_updates_are_wanted(px):
    signed(px)
    signed(px, oem="asus", updates=True)
    assert [s["email"] for o in ("fritz", "asus") for s in px.st.confirmed(o)] == [None, "Ada@Example.org"]


def test_no_tracking_data_and_no_live_links_on_disk(px):
    px.put("/api/admin/petition/settings", json=READY, headers=A)
    px.post("/api/petition/sign", json=SIGN, headers={"User-Agent": "TrackMe/1"})
    m, red = px.sent[-1]
    t = tok(m, "confirm")
    raw = b"".join(p.read_bytes() for p in (px.tmp / "petition").iterdir())
    assert t.encode() not in raw and b"TrackMe" not in raw and b"testclient" not in raw
    assert t not in red.as_string() and "Example.org" not in red["To"]


def test_withdraw_and_erase_delete_everything(px):
    signed(px)
    w = tok(px.sent[-1][0], "withdraw")
    assert px.post("/api/petition/withdraw", json={"token": w}).status_code == 200
    assert px.st.totals() == {} and px.post("/api/petition/withdraw", json={"token": w}).status_code == 404
    signed(px)
    assert px.st.erase("ADA@example.org") == 1 and px.st.totals() == {}


def test_unconfirmed_signatures_expire(px, monkeypatch):
    px.put("/api/admin/petition/settings", json=READY, headers=A)
    px.post("/api/petition/sign", json=SIGN)
    real = routes.time.time
    monkeypatch.setattr("engine.petition.store.time.time", lambda: real() + 8 * 86400)
    assert px.post("/api/petition/confirm", json={"token": tok(px.sent[-1][0], "confirm")}).status_code == 404 and px.st.totals() == {}


def test_honeypot_and_rate_limit(px):
    px.put("/api/admin/petition/settings", json=READY, headers=A)
    assert px.post("/api/petition/sign", json={**SIGN, "website": "spam"}).json() == {"ok": True} and not px.sent
    codes = [px.post("/api/petition/sign", json={**SIGN, "email": f"a{i}@example.org"}).status_code for i in range(14)]
    assert codes[-1] == 429


# ------------------------------------------------------------------ administration
def test_admin_needs_the_token(px):
    for m, u in (("get", "/api/admin/petition"), ("put", "/api/admin/petition/settings"), ("put", "/api/admin/petition/makers/asus"),
                 ("get", "/api/admin/petition/makers/asus/pack"), ("post", "/api/admin/petition/makers/asus/delivered"), ("post", "/api/admin/petition/makers/asus/send"), ("post", "/api/admin/petition/suggestions/x")):
        assert getattr(px, m)(u).status_code == 401 and getattr(px, m)(u, headers={"X-Admin-Token": "ü".encode("latin-1")}).status_code == 401


def test_switching_off_closes_everything(px):
    px.put("/api/admin/petition/settings", json={"enabled": False}, headers=A)
    b = px.get("/api/petition/bundle").json()
    assert b["enabled"] is False and "oems" not in b and px.post("/api/petition/letter.pdf", json=SIGN).status_code == 404


def test_ai_helper_is_off_by_default_and_needs_its_gate(px, tmp_path, monkeypatch):
    assert px.get("/api/petition/bundle").json()["ai"] is None
    px.put("/api/admin/petition/settings", json={"ai_helper": True}, headers=A)
    ai = px.get("/api/petition/bundle").json()["ai"]
    assert ai["labels"] == json.loads((STATIC / "models/petition-helper/gate.json").read_text())["labels"]
    assert set(ai["labels"]) == {c["id"] for c in core.content()["concerns"]}


def test_small_counts_are_not_shown(px):
    signed(px)
    get = lambda: next(o for o in px.get("/api/petition/bundle").json()["oems"] if o["id"] == "fritz")["count"]      # noqa: E731
    assert get() == 0
    px.put("/api/admin/petition/settings", json={"show_count_from": 1}, headers=A)
    assert get() == 1


def test_pack_needs_signatures_and_a_verified_contact(px):
    u = "/api/admin/petition/makers/fritz"
    assert px.get(u + "/pack", headers=A).status_code == 409
    signed(px)
    signed(px, email="b@example.org", name="Hidden Person", note="secret note", share=False)
    assert px.get(u + "/pack", headers=A).status_code == 409
    assert px.put(u, json={"contact": "info@maker.example", "verify": True}, headers=A).status_code == 422
    assert px.put(u, json={"contact": "info@maker.example", "contact_source": "https://maker.example/contact", "verify": True}, headers=A).status_code == 200
    r = px.get(u + "/pack?lang=de", headers=A)
    z = zipfile.ZipFile(io.BytesIO(r.content))
    man = json.loads(z.read("manifest.json"))
    assert (man["confirmed"], man["names_shared"], man["counted_only"]) == (2, 1, 1) and man["ledger"]["ok"]
    from pypdf import PdfReader
    txt = "".join(p.extract_text() for p in PdfReader(io.BytesIO(z.read("petition-fritz.pdf"))).pages) + z.read("signers-who-share-their-name.csv").decode() + z.read("cover-email-draft.eml").decode()
    assert "Ada Example" in txt and "Hidden Person" not in txt and "secret note" not in txt and "ada@example" not in txt.lower()
    n = len(px.sent)
    assert px.post(u + "/delivered", json={"how": "Email"}, headers=A).json()["delivered"][0]["signatures"] == 2 and len(px.sent) == n     # recording a hand delivery sends nothing


FRITZ = "/api/admin/petition/makers/fritz"


def due(px, n=10, verify=True, **cfg):
    px.put("/api/admin/petition/settings", json={**READY, "send_from": 10, **cfg}, headers=A)
    if verify:
        assert px.put(FRITZ, json={"contact": "info@maker.example", "contact_source": "https://maker.example/contact", "verify": True}, headers=A).status_code == 200
    for i in range(n):
        signed(px, email=f"p{i}@example.org", share=i == 0, suggest=["iaiso"] if i < 3 else [])


def to_maker(px):
    return [m for m, _ in px.sent if m["To"] == "info@maker.example"]


def test_nothing_goes_to_a_maker_without_a_click_by_default(px, no_limits):
    due(px)
    assert not to_maker(px) and px.st.oem("fritz", True)["due"]
    assert px.post(FRITZ + "/send", headers=A).json() == {"sent": True, "signatures": 10}
    m = to_maker(px)[0]
    pdf = next(m.iter_attachments()).get_payload(decode=True)
    from pypdf import PdfReader
    txt = "".join(p.extract_text() for p in PdfReader(io.BytesIO(pdf)).pages)
    assert m["Reply-To"] == "p@example.org" and "Ada Example" in txt and "p1@example" not in txt and "3 · IAIso" in txt and "7 Unterzeichnende schlagen keine vor" in txt
    assert "Ada Example" not in m.get_body(("plain",)).get_content() and "Ada Example" not in px.sent[-1][1].as_string()      # the kept copy holds no names
    assert px.post(FRITZ + "/send", headers=A).status_code == 409 and len(to_maker(px)) == 1                                   # once per step


def test_automatic_sending_starts_exactly_at_the_threshold(px, no_limits):
    due(px, 9, auto_send=True)
    assert not to_maker(px)
    signed(px, email="tenth@example.org")
    assert len(to_maker(px)) == 1
    signed(px, email="eleventh@example.org")
    assert len(to_maker(px)) == 1 and px.st.oem("fritz", True)["delivered"][0]["signatures"] == 10


def test_unverified_or_failing_contacts_never_block_a_signature(px, no_limits):
    due(px, 10, verify=False, auto_send=True)
    assert not to_maker(px) and px.post(FRITZ + "/send", headers=A).status_code == 409
    px.put(FRITZ, json={"contact": "info@maker.example", "contact_source": "https://maker.example/contact", "verify": True}, headers=A)
    px.fail.append(1)
    assert px.post(FRITZ + "/send", headers=A).status_code == 502
    o = px.st.oem("fritz", True)
    assert o["due"] and not o["delivered"] and o["last_error"] == "refused"
    px.fail.clear()
    assert px.post(FRITZ + "/send", headers=A).status_code == 200


def test_csv_cells_cannot_become_formulas():
    assert pack._csv_safe("=HYPERLINK(1)").startswith("'") and pack._csv_safe("Ada") == "Ada"


def test_ledger_shows_tampering_and_holds_no_names(px):
    signed(px)
    assert px.st.verify_ledger()["ok"]
    with px.st._c() as c:
        assert "Ada" not in json.dumps([tuple(r) for r in c.execute("SELECT * FROM ledger")])
        c.execute("UPDATE ledger SET action='x' WHERE seq=1")
    assert px.st.verify_ledger()["ok"] is False


def test_suggested_maker_appears_only_after_approval(px):
    px.post("/api/petition/suggest", json={"brand": "Acme <b>Routers"})
    assert "Acme" not in px.get("/api/petition/bundle").text
    sid = px.get("/api/admin/petition", headers=A).json()["suggestions"][0]["id"]
    assert px.post(f"/api/admin/petition/suggestions/{sid}", json={"accept": True, "category": "home_router"}, headers=A).status_code == 200
    assert "Acme" in px.get("/api/petition/bundle").text


def test_letter_pdf(px):
    r = px.post("/api/petition/letter.pdf", json={**SIGN, "lang": "de"})
    assert r.content[:4] == b"%PDF" and px.st.totals() == {}


def test_engine_integration(monkeypatch):
    from engine import app as E
    c = TestClient(E.app)
    assert "petition.js" in c.get("/petition").text and "petition-site.js" in c.get("/").text
    monkeypatch.setattr(E.s, "petition_hosts", ("campaign.example",))
    r = c.get("/", headers={"Host": "campaign.example"}, follow_redirects=False)
    assert r.status_code == 307 and r.headers["location"] == "/petition"


def test_the_information_page_and_what_it_needs(px):
    r = px.get("/petition/about")
    assert r.status_code == 200 and "petition-about.js" in r.text and "petition-scene.js" in r.text and "petition-lang.js" in r.text
    assert "petition.js" in px.get("/petition").text
    b = px.get("/api/petition/bundle").json()
    assert {"solutions", "send_from", "oems", "signing", "ui", "about", "scene"} <= set(b)          # the page takes its facts from here


# ------------------------------------------------------------------ languages
def shape(x):
    return {k: shape(v) for k, v in x.items()} if isinstance(x, dict) else [shape(v) for v in x] if isinstance(x, (list, tuple)) else sorted(re.findall(r"\{\w+\}", str(x)))


def test_every_language_is_complete_and_keeps_its_placeholders():
    c = core.content()
    names = re.search(r"const NAMES = \{(.*?)\};", (STATIC / "petition-lang.js").read_text(encoding="utf-8")).group(1)
    assert tuple(re.findall(r"(\w\w): \"", names)) == core.LANGS                                 # the menu offers exactly these
    for g in core.LANGS[1:]:
        for k in ("ui", "about", "scene", "home"):
            assert shape(c[k][g]) == shape(c[k]["en"]), (g, k)
        a = {k: v for k, v in c["letter"][g].items() if k not in ("sep", "sp")}
        assert shape(a) == shape(c["letter"]["en"]), g
        assert shape(pack.L[g]) == shape(pack.L["en"]) and shape(routes.MAIL[g]) == shape(routes.MAIL["en"]) and shape(routes.DONE[g]) == shape(routes.DONE["en"])
        for t in [*c["roles"], *c["concerns"], *c["segments"], *c["categories"].values(), *core.solutions()["columns"], *core.countries().values()]:
            assert t[g], (g, t)
        assert all(w[g] and w["ask"][g] for x in c["concerns"] for w in x.get("for", {}).values())
    zh, ar = (json.dumps(core.extra(g), ensure_ascii=False) for g in ("zh", "ar"))
    assert re.search("[\u4e00-\u9fff]", zh) and re.search("[\u0600-\u06ff]", ar)


def test_a_visitor_gets_only_their_language(px):
    b = px.get("/api/petition/bundle?lang=ar").json()
    assert set(b["ui"]) == set(b["letter"]) == set(b["about"]) == {"en", "ar"} and set(b["countries"]["DE"]) == {"en", "ar"}
    assert set(px.get("/api/petition/bundle?lang=xx").json()["ui"]) == {"en"}
    h = px.get("/api/petition/bundle?part=home&lang=vi").json()
    assert set(h["home"]) == {"en", "vi"} and "oems" not in h


@pytest.mark.parametrize("g,country", [("fr", "FR"), ("es", "ES"), ("vi", "VN"), ("zh", "CN"), ("ar", "SA")])
def test_letters_mails_and_pdfs_in_every_language(px, g, country):
    from pypdf import PdfReader
    px.put("/api/admin/petition/settings", json=READY, headers=A)
    who = {"fr": "Zoé Lefèvre", "es": "Iñigo Núñez", "vi": "Nguyễn Thị Hạnh", "zh": "王小明", "ar": "ليلى حداد"}[g]
    signed(px, lang=g, name=who, country=country, note="")
    m = px.sent[-1][0]
    assert m["Subject"] == core.extra(g)["mail"]["done"][0] and f"lang={g}#withdraw=" in m.get_content()
    letter = core.compose(px_oem("fritz"), core.parse_choice({**SIGN, "lang": g, "name": who, "country": country}))
    assert who in letter["body"] and core.countries()[country][g] in letter["body"] and "{" not in letter["body"] + letter["subject"]
    r = px.post("/api/petition/letter.pdf", json={**SIGN, "lang": g, "name": who, "country": country})
    assert r.status_code == 200 and r.content[:4] == b"%PDF"
    text = "".join(p.extract_text() for p in PdfReader(io.BytesIO(r.content)).pages)
    if g != "ar":                                                                # Arabic is stored in visual order
        assert who.replace(" ", "") in re.sub(r"\s", "", text)
    z, _ = pack.delivery_pack({**px_oem("fritz"), "contact": "info@maker.example"}, px.st.confirmed("fritz"), px.st.settings(), px.st.verify_ledger(), g)
    assert zipfile.ZipFile(io.BytesIO(z)).read("petition-fritz.pdf")[:4] == b"%PDF"
    assert core.lang_for(country) == g
