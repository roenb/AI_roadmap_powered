"""HTTP API and pages of the petition machine. Public: /petition and /api/petition. Admin: /api/admin/petition (X-Admin-Token)."""
from __future__ import annotations

import hmac
import json
import time
from email.message import EmailMessage

from fastapi import APIRouter, BackgroundTasks, HTTPException, Header, Request
from fastapi.responses import HTMLResponse, Response

from . import core, pack
from .store import Store

MAX_BODY = 16 * 1024
MAIL = {"en": ("Please confirm your signature", "Hello {name},\n\nyou asked to sign the petition to {brand}. Please confirm here:\n{link}\n\nThe link works for {days} days. "
               "If this wasn't you, ignore this message. Your details are then deleted.\n\n{op}\n"),
        "de": ("Bitte bestätigen Sie Ihre Unterschrift", "Guten Tag {name},\n\nSie möchten die Petition an {brand} unterschreiben. Bitte bestätigen Sie hier:\n{link}\n\n"
               "Der Link gilt {days} Tage. Waren Sie das nicht, ignorieren Sie diese Nachricht. Ihre Angaben werden dann gelöscht.\n\n{op}\n")}
DONE = {"en": ("Your signature is confirmed", "Thank you for signing the petition to {brand}.\n\nYou can withdraw at any time. This deletes your signature and your data:\n{link}\n\n{op}\n"),
        "de": ("Ihre Unterschrift ist bestätigt", "Danke, dass Sie die Petition an {brand} unterschrieben haben.\n\nSie können jederzeit zurücktreten. Dann löschen wir Ihre Unterschrift und Ihre Daten:\n{link}\n\n{op}\n")}

for _g in core.LANGS[2:]:
    MAIL[_g], DONE[_g] = core.extra(_g)["mail"]["confirm"], core.extra(_g)["mail"]["done"]


class Rate:
    """Token bucket per client, in memory only: addresses are never written down."""
    def __init__(self, per_hour: int):
        self.cap, self.b = per_hour, {}

    def ok(self, who: str) -> bool:
        now = time.monotonic()
        t, last = self.b.get(who, (self.cap, now))
        t = min(self.cap, t + (now - last) * self.cap / 3600)
        if len(self.b) > 20000:
            self.b.clear()
        self.b[who] = (t - 1 if t >= 1 else t, now)
        return t >= 1


def make_router(st: Store, settings, static_dir, deliver) -> APIRouter:
    """deliver(msg, ref, outbox_msg) sends through the engine's mailer (SmartGate, outbox, SMTP when configured)."""
    r = APIRouter(tags=["petition"])
    rates = {"sign": Rate(12), "pdf": Rate(60), "suggest": Rate(10), "token": Rate(60)}

    def limit(kind: str, req: Request):
        if not rates[kind].ok(req.client.host if req.client else "?"):
            raise HTTPException(429, "too many requests - please try again later")

    async def body(req: Request) -> dict:
        raw = await req.body()
        if len(raw) > MAX_BODY:
            raise HTTPException(413, "request too large")
        try:
            d = json.loads(raw or b"{}")
        except ValueError as e:
            raise HTTPException(400, "body must be JSON") from e
        if not isinstance(d, dict):
            raise HTTPException(400, "body must be a JSON object")
        return d

    def admin(tok: str | None):
        if not tok or not hmac.compare_digest(tok.encode(), settings.admin_token.encode()):
            raise HTTPException(401, "admin token required")

    def opened() -> dict:
        cfg = st.settings()
        if not cfg["enabled"]:
            raise HTTPException(404, "the petition is closed")
        return cfg

    def maker(oid) -> dict:
        try:
            return st.oem(str(oid or ""))
        except KeyError as e:
            raise HTTPException(404, "unknown maker") from e

    def guard(fn):
        try:
            return fn()
        except core.Invalid as e:
            raise HTTPException(422, str(e)) from e
        except KeyError as e:
            raise HTTPException(404, "not found") from e

    def helper() -> dict | None:
        """The on-device model is offered only if the admin switched it on, it passed its gate and its file is unchanged."""
        import hashlib
        d = static_dir / "models" / "petition-helper"
        try:
            g = json.loads((d / "gate.json").read_text())
            ok = g["passed"] and hashlib.sha256((d / "model.onnx").read_bytes()).hexdigest() == g["sha256"]
        except (OSError, ValueError, KeyError):
            return None
        return {"labels": g["labels"], "threshold": g["threshold"], "dim": g["dim"]} if ok else None

    def mail(to: str, subject: str, text: str, ref: str, secret: str) -> dict:
        m, red = EmailMessage(), EmailMessage()
        for x, t in ((m, text), (red, text.replace(secret, "[redacted]"))):
            x["From"], x["To"], x["Subject"] = settings.mail_from, to if x is m else "redacted@example.invalid", subject
            x.set_content(t)
        return deliver(m, ref, red)

    def deliver_to_maker(oid: str, how: str) -> dict | None:
        """Send the petition to a maker from this service. Only to a contact a person verified, only when enough signatures are in,
        and only once per step. None = not due or not ready."""
        d = st.claim(oid, how)
        if not d:
            return None
        try:
            o, cfg, led = st.oem(oid, True), st.settings(), st.verify_ledger()
            if not led["ok"]:
                raise RuntimeError("the ledger is broken")
            g = core.lang_for(o["country"])
            z, _ = pack.delivery_pack(o, st.confirmed(oid), cfg, led, g)
            m = pack.maker_mail(settings, cfg, o, z, g)
            red = EmailMessage()
            red["From"], red["To"], red["Subject"] = m["From"], m["To"], m["Subject"]
            red.set_content(f"Delivery {d['id']} with {d['signatures']} signatures. The attachment with names is not kept here.")
            res = deliver(m, f"petition-maker-{oid}", red)
            if not res.get("sent"):
                raise RuntimeError(str(res.get("smtp") or "not sent"))
        except Exception as e:  # noqa: BLE001 - a failed delivery must never undo or block a signature
            st.unclaim(oid, d["id"], str(e))
            return {"sent": False, "error": str(e)[:200]}
        st.log("delivered", f"{oid}:{d['id']}")
        return {"sent": True, "signatures": d["signatures"]}

    # ------------------------------------------------------------------ public
    @r.get("/petition", response_class=HTMLResponse)
    @r.get("/petition/about", response_class=HTMLResponse)
    def page(req: Request):
        name = "petition-about.html" if req.url.path.endswith("/about") else "petition.html"
        return HTMLResponse((static_dir / name).read_text(encoding="utf-8"), headers={"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"})

    @r.get("/api/petition/bundle")
    def bundle(lang: str = "", part: str = ""):
        """?lang=fr sends English and French only. ?part=home sends just what the homepage shows."""
        x = whole(part)
        return core.only(x, core.lang(lang)) if lang else x

    def whole(part: str) -> dict:
        cfg = st.settings()
        c = core.content()
        base = {"enabled": cfg["enabled"], "home_section": cfg["home_section"], "ui": {g: {k: c["ui"][g][k] for k in ("nav", "home_t", "home_p", "home_b", "closed")} for g in core.LANGS}}
        if not cfg["enabled"]:
            return base
        if part == "home":
            return {**base, "home": c["home"], "scene": c["scene"]}
        return {**base, "about": c["about"], "scene": c["scene"], "signing": cfg["signing"], "min_age": cfg["min_age"], "operator": cfg["operator"], "privacy_url": cfg["privacy_url"],
                "contact_email": cfg["contact_email"], "ai": helper() if cfg["ai_helper"] else None, "ui": c["ui"], "categories": c["categories"],
                "roles": c["roles"], "concerns": c["concerns"], "letter": c["letter"], "max_concerns": core.MAX_CONCERNS, "max_note": core.MAX_NOTE, "send_from": cfg["send_from"],
                "role_for": c["role_for"], "start_points": c["start_points"], "segments": c["segments"], "solutions": core.solutions(), "countries": core.countries(), "oems": st.oems()}

    @r.post("/api/petition/letter.pdf")
    async def pdf(req: Request):
        opened(); limit("pdf", req)
        d = await body(req)
        o = maker(d.get("oem"))
        letter = guard(lambda: core.compose(o, core.parse_choice(d)))
        return Response(pack.letter_pdf(letter), media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="request-{o["id"]}.pdf"', "Cache-Control": "no-store"})

    @r.post("/api/petition/sign")
    async def sign(req: Request):
        cfg = opened()
        if not cfg["signing"]:
            raise HTTPException(403, "signing is not open")
        limit("sign", req)
        d = await body(req)
        if d.get("website"):                                                    # honeypot: a field people never see
            return {"ok": True}
        o, ch = maker(d.get("oem")), guard(lambda: core.parse_choice(d))
        email = str(d.get("email") or "").strip()
        if not core.EMAIL.match(email):
            raise HTTPException(422, "enter a valid email address")
        if len(ch["name"]) < 2:
            raise HTTPException(422, "enter your name")
        if d.get("consent") is not True:
            raise HTTPException(422, "tick the first box to sign")
        ui = core.content()["ui"][ch["lang"]]
        consent = {"at": time.time(), "version": core.content()["version"], "text": ui["c_sign"].replace("{brand}", o["brand"]).replace("{age}", str(cfg["min_age"]))}
        tok = st.sign(o, ch, email, d.get("share") is True, d.get("updates") is True, consent)
        if tok:
            sub, txt = MAIL[ch["lang"]]
            res = mail(email, sub, txt.format(name=ch["name"], brand=o["brand"], days=cfg["pending_days"], op=cfg["operator"],
                                              link=f"{settings.public_url}/petition?lang={ch['lang']}#confirm={tok}"), f"petition-{o['id']}", tok)
            if settings.smtp_enabled and not res.get("sent"):
                raise HTTPException(503, "the confirmation email could not be sent - please try again later")
        return {"ok": True}                                                     # same answer for a repeat signature: no address probing

    @r.post("/api/petition/confirm")
    async def confirm(req: Request, tasks: BackgroundTasks):
        limit("token", req)
        x = guard(lambda t=str((await body(req)).get("token") or ""): st.confirm(t))
        o = st.oem(x["oem"], True)
        sub, txt = DONE[x["lang"]]
        mail(x["email"], sub, txt.format(brand=o["brand"], op=st.settings()["operator"], link=f"{settings.public_url}/petition?lang={x['lang']}#withdraw={x['withdraw']}"),
             f"petition-ok-{o['id']}", x["withdraw"])
        if st.settings()["auto_send"]:
            tasks.add_task(deliver_to_maker, x["oem"], "sent automatically")      # after the answer: the signer never waits for it
        return {"ok": True, "brand": o["brand"]}

    @r.post("/api/petition/withdraw")
    async def withdraw(req: Request):
        limit("token", req)
        guard(lambda t=str((await body(req)).get("token") or ""): st.withdraw(t))
        return {"ok": True}

    @r.post("/api/petition/suggest")
    async def suggest(req: Request):
        opened(); limit("suggest", req)
        d = await body(req)
        brand = core.clean(d.get("brand"), 60)
        if len(brand) < 2:
            raise HTTPException(422, "enter a brand")
        st.suggest(brand, core.clean(d.get("site"), 100))
        return {"ok": True}

    # ------------------------------------------------------------------ admin
    @r.get("/api/admin/petition")
    def overview(x_admin_token: str | None = Header(None)):
        admin(x_admin_token)
        return {"settings": st.settings(), "totals": st.totals(), "ledger": st.verify_ledger(), "suggestions": st.suggestions(), "makers": [{**o, "lang": core.lang_for(o["country"])} for o in st.oems(True)],
                "categories": core.content()["categories"], "smtp": settings.smtp_enabled, "ai_model_ready": helper() is not None}

    @r.put("/api/admin/petition/settings")
    async def put_settings(req: Request, x_admin_token: str | None = Header(None)):
        admin(x_admin_token)
        d = await body(req)
        return guard(lambda: st.save_settings(d))

    @r.put("/api/admin/petition/makers/{oid}")
    async def put_maker(oid: str, req: Request, x_admin_token: str | None = Header(None)):
        admin(x_admin_token)
        d = await body(req)
        return guard(lambda: st.update_oem(oid, {k: v for k, v in d.items() if k in ("hidden", "contact", "contact_source", "verify")}))

    @r.post("/api/admin/petition/suggestions/{sid}")
    async def decide(sid: str, req: Request, x_admin_token: str | None = Header(None)):
        admin(x_admin_token)
        d = await body(req)
        return guard(lambda: st.decide_suggestion(sid, d.get("accept") is True, str(d.get("category") or "")))

    @r.get("/api/admin/petition/makers/{oid}/pack")
    def get_pack(oid: str, lang: str = "en", x_admin_token: str | None = Header(None)):
        admin(x_admin_token)
        o = guard(lambda: st.oem(oid, True))
        sigs = st.confirmed(oid)
        if not sigs:
            raise HTTPException(409, "no confirmed signatures yet")
        if not o["contact_verified"]:
            raise HTTPException(409, "verify this maker's contact first")
        led = st.verify_ledger()
        if not led["ok"]:
            raise HTTPException(409, f"the ledger is broken at entry {led['broken_at']}")
        z, man = pack.delivery_pack(o, sigs, st.settings(), led, core.lang(lang))
        st.log("pack_created", oid)
        return Response(z, media_type="application/zip", headers={"Content-Disposition": f'attachment; filename="petition-{oid}-{man["date"]}.zip"', "Cache-Control": "no-store"})

    @r.post("/api/admin/petition/makers/{oid}/send")
    def send(oid: str, x_admin_token: str | None = Header(None)):
        admin(x_admin_token)
        guard(lambda: st.oem(oid, True))
        res = deliver_to_maker(oid, "sent from the admin panel")
        if res is None:
            raise HTTPException(409, "not ready: it needs enough signatures and a verified email address")
        if not res["sent"]:
            raise HTTPException(502, f"not sent: {res['error']}")
        return res

    @r.post("/api/admin/petition/makers/{oid}/delivered")
    async def delivered(oid: str, req: Request, x_admin_token: str | None = Header(None)):
        """For deliveries made by hand, such as a web form or a letter."""
        admin(x_admin_token)
        d = await body(req)
        n = len(st.confirmed(oid))
        return guard(lambda: st.update_oem(oid, {"delivered": {"date": time.strftime("%Y-%m-%d"), "signatures": n, "how": core.clean(d.get("how"), 120)}}))
    return r
