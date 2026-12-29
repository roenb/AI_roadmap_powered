"""PDF letters and the delivery pack an administrator sends to a maker."""
from __future__ import annotations

import csv
import hashlib
import io
import json
import re
import time
import zipfile
from collections import Counter
from email.message import EmailMessage
from xml.sax.saxutils import escape

from . import core

L = {"en": {"title": "Petition to {b}", "n": "Confirmed signatures: {n}", "counted": "Share their name: {k}. Counted only: {m}.",
            "how": "Each signature was confirmed through a link sent to the signer's email address. One address counts once.",
            "points": "What signers asked for", "names": "Signers who share their name", "notes": "In their own words", "who": "Organiser", "date": "As of {d}",
            "sugg": "Solutions signers suggest", "none": "{n} signers suggest none.", "interest": "The organiser develops IAIso, one of the solutions signers can suggest, and benefits if makers adopt it.", "cols": ["Name", "Place", "Country", "Confirmed"]},
     "de": {"title": "Petition an {b}", "n": "Bestätigte Unterschriften: {n}", "counted": "Mit Namen: {k}. Nur gezählt: {m}.",
            "how": "Jede Unterschrift wurde über einen Link an die E-Mail-Adresse bestätigt. Jede Adresse zählt einmal.",
            "points": "Was die Unterzeichnenden fordern", "names": "Unterzeichnende mit Namen", "notes": "In eigenen Worten", "who": "Veranstalter", "date": "Stand {d}",
            "sugg": "Vorgeschlagene Lösungen", "none": "{n} Unterzeichnende schlagen keine vor.", "interest": "Der Veranstalter entwickelt IAIso, eine der wählbaren Lösungen, und profitiert, wenn Hersteller es übernehmen.", "cols": ["Name", "Ort", "Land", "Bestätigt"]},
     **{g: core.extra(g)["pack"] for g in core.LANGS[2:]}}
CJK = re.compile("[\u2e80-\u9fff\uac00-\ud7af\uf900-\ufaff\uff00-\uffef]")
ARABIC = re.compile("[\u0590-\u06ff\u0750-\u077f]")


def _para(markup: str, style, rtl: bool = False):
    """A paragraph in a font that has its letters. A letter can mix scripts: a Chinese name in a German petition must not turn into boxes."""
    import html

    from reportlab.platypus import Paragraph
    from reportlab.platypus.flowables import Flowable
    if CJK.search(markup):
        return Paragraph(markup.replace("•", "-"), type(style)(style.name + "-zh", parent=style, fontName="PT-ZH", wordWrap="CJK"))
    if not (rtl or ARABIC.search(markup)):
        return Paragraph(markup, style)
    import arabic_reshaper
    from bidi.algorithm import get_display
    from reportlab.pdfbase.pdfmetrics import stringWidth

    font = "PT-B" if markup.startswith("<b>") else style.fontName

    class Rtl(Flowable):
        """Right to left: broken into lines in reading order, then each line is shaped and turned."""
        def getSpaceBefore(self):
            return style.spaceBefore

        def getSpaceAfter(self):
            return style.spaceAfter

        def __init__(self, text, lines=None):
            super().__init__()
            self.text, self.lines = text, lines

        def wrap(self, aw, _ah):
            if self.lines is None or aw != self.width:
                self.lines = []
                for part in self.text.split("\n"):
                    cur = ""
                    for w in part.split():
                        t = f"{cur} {w}".strip()
                        if cur and stringWidth(arabic_reshaper.reshape(t), font, style.fontSize) > aw - style.leftIndent:
                            self.lines.append(cur)
                            t = w
                        cur = t
                    self.lines.append(cur)
            self.width, self.height = aw, len(self.lines) * style.leading
            return aw, self.height

        def split(self, aw, ah):
            self.wrap(aw, ah)
            n = int(ah // style.leading)
            if n < 1 or n >= len(self.lines):
                return [] if n < 1 else [self]
            return [Rtl("\n".join(self.lines[:n])), Rtl("\n".join(self.lines[n:]))]

        def draw(self):
            self.canv.setFont(font, style.fontSize)
            self.canv.setFillColor(style.textColor)
            for i, ln in enumerate(self.lines):
                self.canv.drawRightString(self.width, self.height - i * style.leading - style.fontSize, get_display(arabic_reshaper.reshape(ln), base_dir="R"))
    return Rtl(html.unescape(re.sub(r"<[^>]+>", "", markup.replace("<br/>", "\n"))))


def _doc(story_fn, title: str) -> bytes:
    from reportlab.lib.colors import HexColor
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import SimpleDocTemplate

    from ..config import ENGINE_DIR
    for n, f in (("PT", "DejaVuSans.ttf"), ("PT-B", "DejaVuSans-Bold.ttf")):
        if n not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont(n, str(ENGINE_DIR / "fonts" / f)))
    if "PT-ZH" not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont("PT-ZH", str(ENGINE_DIR / "fonts" / "wqy-zenhei.ttc"), subfontIndex=0))
        pdfmetrics.registerFontFamily("PT", normal="PT", bold="PT-B", italic="PT", boldItalic="PT-B")
        pdfmetrics.registerFontFamily("PT-ZH", normal="PT-ZH", bold="PT-ZH", italic="PT-ZH", boldItalic="PT-ZH")
    p = ParagraphStyle("p", fontName="PT", fontSize=10, leading=15, spaceAfter=8, textColor=HexColor("#1F2433"))
    h = ParagraphStyle("h", parent=p, fontName="PT-B", fontSize=12, leading=16, spaceBefore=8, spaceAfter=5)
    t = ParagraphStyle("t", parent=p, fontName="PT-B", fontSize=17, leading=22, spaceAfter=12)
    li = ParagraphStyle("li", parent=p, leftIndent=12, firstLineIndent=-12, spaceAfter=3)
    b = io.BytesIO()
    SimpleDocTemplate(b, pagesize=A4, leftMargin=24 * mm, rightMargin=24 * mm, topMargin=22 * mm, bottomMargin=20 * mm, title=title,
                      author="").build(story_fn(p, h, t, li))
    return b.getvalue()


def _paras(body: str, p, li):
    from reportlab.platypus import Spacer
    out, rtl = [], bool(ARABIC.search(body[:200]))                # in an Arabic letter a Latin name stands on the right as well
    for block in body.split("\n\n"):
        for ln in block.split("\n"):
            item = ln.startswith("- ") or (ln[:1].isdigit() and ln[1:3] == ". ")
            out.append(_para(escape("•" + ln[1:] if ln.startswith("- ") else ln), li if item else
                                 type(p)("tight", parent=p, spaceAfter=2), rtl))
        out.append(Spacer(1, 7))
    return out


def letter_pdf(letter: dict) -> bytes:
    return _doc(lambda p, h, t, li: [_para(escape(letter["subject"]), h), *_paras(letter["body"], p, li)], letter["subject"])


def _csv_safe(v: str) -> str:
    return "'" + v if v[:1] in "=+-@\t\r" else v


def maker_mail(settings, cfg: dict, oem: dict, z: bytes, g: str) -> EmailMessage:
    """The email the service itself sends: the cover text and the PDF. The name list goes only inside the PDF."""
    from email import message_from_bytes, policy
    draft = message_from_bytes(zipfile.ZipFile(io.BytesIO(z)).read("cover-email-draft.eml"), policy=policy.default)
    m = EmailMessage()
    m["From"], m["To"], m["Reply-To"], m["Subject"] = settings.mail_from, oem["contact"], cfg["contact_email"], draft["Subject"]
    m.set_content(draft.get_body(("plain",)).get_content())
    a = next(draft.iter_attachments())
    m.add_attachment(a.get_payload(decode=True), maintype="application", subtype="pdf", filename=a.get_filename())
    return m


def delivery_pack(oem: dict, sigs: list[dict], settings: dict, ledger: dict, g: str) -> tuple[bytes, dict]:
    from reportlab.lib.colors import HexColor
    from reportlab.platypus import Table, TableStyle
    tx, c, d = L[g], core.content(), time.strftime("%Y-%m-%d")
    share = [s for s in sigs if s["share"]]
    tally = Counter(x for s in sigs for x in s["concerns"])
    sugg = Counter(x for s in sigs for x in s["suggest"])
    none = sum(not s["suggest"] and not s["other"] for s in sigs)
    land = lambda s: core.countries()[s["country"]][g] if s["country"] else ""                    # noqa: E731
    text = core.petition_text(oem, g)
    title, counted = tx["title"].format(b=oem["brand"]), tx["counted"].format(k=len(share), m=len(sigs) - len(share))
    day = lambda s: time.strftime("%Y-%m-%d", time.gmtime(s["confirmed"]))                        # noqa: E731

    def story(p, h, t, li):
        out = [_para(escape(title), t), _para(f"<b>{escape(tx['n'].format(n=len(sigs)))}</b> · {escape(tx['date'].format(d=d))}", p),
               _para(escape(counted), p), *_paras(text["body"], p, li), _para(escape(tx["points"]), h)]
        out += [_para(f"{n} · {escape(core.wording(x, oem)[g])}", li) for x in c["concerns"] if (n := tally.get(x["id"]))]
        out.append(_para(escape(tx["sugg"]), h))
        out += [_para(f"{n} · {escape(x['name'])}", li) for x in core.solutions()["items"] if (n := sugg.get(x["id"]))]
        out.append(_para(escape(tx["none"].format(n=none)), li))
        if share:
            out.append(_para(escape(tx["names"]), h))
            rows = [[_para(f"<b>{escape(x)}</b>", li) for x in tx["cols"]]] + [[_para(escape(v or ""), li) for v in (s["name"], s["place"], land(s), day(s))] for s in share]
            w = [165, 125, 90, 75]
            if g == "ar":                                                                     # first column on the right
                rows, w = [r[::-1] for r in rows], w[::-1]
            tb = Table(rows, colWidths=w, repeatRows=1)
            tb.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, -1), .4, HexColor("#D5D9E2")), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
            out.append(tb)
        notes = [s for s in share if s["note"]]
        if notes:
            out.append(_para(escape(tx["notes"]), h))
            out += [_para(f"{escape(s['note'])}<br/><b>{escape(s['name'])}</b>".replace("\n", "<br/>"), p) for s in notes]
        out += [_para(escape(tx["who"]), h), _para(escape(f"{settings['operator']} · {settings['contact_email']}"), p),
                _para(escape(f"{tx['how']} {tx['interest']}"), p)]
        return out
    pdf = _doc(story, title)
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(tx["cols"])
    w.writerows([[_csv_safe(s["name"]), _csv_safe(s["place"]), _csv_safe(land(s)), day(s)] for s in share])
    m = EmailMessage()
    m["Subject"], m["X-Unsent"] = core.subject(oem, g), "1"
    if core.EMAIL.match(oem.get("contact", "")):
        m["To"] = oem["contact"]
    m.set_content(f"{c['letter'][g]['salutation'].replace('{brand}', oem['brand'])}\n\n{tx['n'].format(n=len(sigs))}. {counted}\n\n{text['body']}\n\n"
                  f"{tx['how']} {tx['interest']}\n\n{settings['operator']}\n{settings['contact_email']}\n")
    m.add_attachment(pdf, maintype="application", subtype="pdf", filename=f"petition-{oem['id']}.pdf")
    files = {f"petition-{oem['id']}.pdf": pdf, "signers-who-share-their-name.csv": ("\ufeff" + buf.getvalue()).encode(), "cover-email-draft.eml": bytes(m)}
    man = {"schema": "iaiso.petition.delivery/1", "maker": oem["id"], "date": d, "confirmed": len(sigs), "names_shared": len(share), "counted_only": len(sigs) - len(share),
           "suggested": dict(sugg), "suggested_none": none, "text_version": core.content()["version"], "text_sha256": text["sha256"], "signed_text_versions": dict(Counter(s["text_sha"] for s in sigs)),
           "ledger": ledger, "contact_verified": oem.get("contact_verified", ""), "files": {k: hashlib.sha256(v).hexdigest() for k, v in files.items()}}
    z = io.BytesIO()
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as f:
        for k, v in files.items():
            f.writestr(k, v)
        f.writestr("manifest.json", json.dumps(man, indent=1))
    return z.getvalue(), man
