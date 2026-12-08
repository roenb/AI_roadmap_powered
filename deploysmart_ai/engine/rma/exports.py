"""FS-RMA-001 exports (FR-3.13.x): gap register XLSX/CSV/JSON, roadmap XLSX, MS Project XML, Gantt PDF, executive
report DOCX (in-house WordprocessingML writer, no new dependency) and PDF. Every artefact shows overrides (BR-14),
the provisional flag and a confidentiality footer."""
from __future__ import annotations

import csv
import io
import json
import zipfile
from datetime import date, datetime, timedelta, timezone
from xml.sax.saxutils import escape

GAP_FIELDS = ["id", "question", "tier", "domain", "group", "control", "current", "target", "gap", "severity", "phase",
              "phase_name", "phase_rationale", "rank_score", "modules", "mapping", "maps_to", "recommended_action",
              "risk_if_unaddressed", "owner", "effort", "dependencies", "overridden", "evidence_answer", "evidence_converted",
              "evidence_rationale"]
PHASE_DAYS = {1: (0, 90), 2: (90, 180), 3: (180, 365), 4: (365, 545)}


FORMULA = ("=", "+", "-", "@", "\t", "\r")


def safe_cell(v):
    """CSV/XLSX formula injection guard (verifier defect 3): text starting with = + - @ tab CR is prefixed with '."""
    if isinstance(v, str) and v.startswith(FORMULA):
        return "'" + v
    return v


def _row(g: dict) -> list:
    ev = g.get("evidence") or {}
    vals = {**g, "modules": ", ".join(g.get("modules") or []), "maps_to": ", ".join(g.get("maps_to") or []),
            "dependencies": ", ".join(g.get("dependencies") or []), "overridden": "yes" if g.get("overridden") or g.get("phase_overridden") else "",
            "evidence_answer": ev.get("answer"), "evidence_converted": "yes" if ev.get("converted") else "",
            "evidence_rationale": ev.get("rationale", "")}
    return [safe_cell(vals.get(f, "")) if vals.get(f) is not None else "" for f in GAP_FIELDS]


def gaps_csv(result: dict) -> bytes:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(GAP_FIELDS)
    for g in result["gaps"]:
        w.writerow(_row(g))
    return ("﻿" + buf.getvalue()).encode("utf-8")


def gaps_json(result: dict, eid: str, version: int) -> bytes:
    return json.dumps({"schema": "deploysmart.rma.gap_register/1", "engagement": eid, "version": version,
                       "provisional": result["scores"]["posture"]["provisional"], "config": result["config"],
                       "overrides": result["overrides"], "warnings": result.get("warnings", []), "gaps": result["gaps"], "top10": result["top10"]},
                      indent=1, ensure_ascii=False, default=str).encode("utf-8")


def _xlsx_sheet(ws, header, rows, widths=None):
    from openpyxl.styles import Font, PatternFill
    ws.append(header)
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor="0B1B34")
    for r in rows:
        ws.append([safe_cell(x) for x in r])
        for c in ws[ws.max_row]:
            if isinstance(c.value, str):
                c.data_type = "s"                                 # never a formula, whatever the text
    ws.freeze_panes = "A2"                                    # frozen header (FR-3.13.2)
    ws.auto_filter.ref = ws.dimensions                        # filters
    for i, w in enumerate(widths or [], start=1):
        ws.column_dimensions[ws.cell(1, i).column_letter].width = w


def gaps_xlsx(result: dict, eid: str, version: int) -> bytes:
    from openpyxl import Workbook
    wb = Workbook()
    ws = wb.active; ws.title = "Gap register"
    _xlsx_sheet(ws, GAP_FIELDS, [_row(g) for g in result["gaps"]], [14, 8, 7, 7, 12, 50, 8, 8, 6, 9, 6, 12, 40, 9, 22, 12, 22, 40, 40])
    wn = wb.create_sheet("Warnings")
    _xlsx_sheet(wn, ["id", "question", "message", "dismissed"],
                [[w["id"], w.get("question", ""), w["message"], "yes" if w.get("dismissed") else ""] for w in result.get("warnings", [])])
    ov = wb.create_sheet("Overrides")
    _xlsx_sheet(ov, ["kind", "key", "value", "rationale", "by", "at"],
                [[o["kind"], o["key"], json.dumps(o["value"]), o["rationale"], o.get("by"), o.get("at")] for o in result["overrides"]])
    meta = wb.create_sheet("About")
    for r in (["engagement", eid], ["version", version], ["provisional", result["scores"]["posture"]["provisional"]],
              ["completion", result["completion"]], ["config", json.dumps(result["config"])], ["confidential", "Confidential - client and consultant only"]):
        meta.append(r)
    buf = io.BytesIO(); wb.save(buf)
    return buf.getvalue()


def _dates(phase: int, start: date) -> tuple[date, date]:
    a, b = PHASE_DAYS.get(phase, (0, 90))
    return start + timedelta(days=a), start + timedelta(days=b)


def roadmap_xlsx(result: dict, eid: str, start: date | None = None) -> bytes:
    from openpyxl import Workbook
    start = start or date.today()
    wb = Workbook(); ws = wb.active; ws.title = "Roadmap"
    rows = []
    for g in sorted(result["gaps"], key=lambda g: (g["phase"], -g["rank_score"])):
        a, b = _dates(g["phase"], start)
        rows.append([g["phase"], g["phase_name"], g["id"], g["control"], ", ".join(g["modules"]) or "bespoke", g.get("effort") or "",
                     g.get("owner") or "", g.get("due") or a.isoformat(), b.isoformat(), ", ".join(g.get("dependencies") or [])])
    _xlsx_sheet(ws, ["phase", "phase name", "gap", "control", "module", "effort", "owner", "start", "end", "depends on"], rows,
                [6, 12, 12, 50, 20, 8, 16, 11, 11, 20])
    buf = io.BytesIO(); wb.save(buf)
    return buf.getvalue()


def msp_xml(result: dict, eid: str, start: date | None = None) -> bytes:
    """Microsoft Project XML (FR-3.13.3, optional): one summary task per phase, one task per gap, predecessors."""
    start = start or date.today()
    uid = {}
    tasks = []
    n = 0
    for p in (1, 2, 3, 4):
        n += 1
        a, b = _dates(p, start)
        tasks.append((n, f"Phase {p}", 1, a, b, [], True))
        for g in [g for g in result["gaps"] if g["phase"] == p]:
            n += 1
            uid[g["id"]] = n
            tasks.append((n, f"{g['id']} {g['control']}", 2, a, b, g.get("dependencies") or [], False))
    out = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
           '<Project xmlns="http://schemas.microsoft.com/project">', f"<Name>{escape(eid)} roadmap</Name>",
           f"<StartDate>{start.isoformat()}T08:00:00</StartDate>", "<Tasks>"]
    for i, name, lvl, a, b, deps, summ in tasks:
        out.append(f"<Task><UID>{i}</UID><ID>{i}</ID><Name>{escape(name[:250])}</Name><OutlineLevel>{lvl}</OutlineLevel>"
                   f"<Summary>{int(summ)}</Summary><Start>{a.isoformat()}T08:00:00</Start><Finish>{b.isoformat()}T17:00:00</Finish>"
                   + "".join(f"<PredecessorLink><PredecessorUID>{uid[d]}</PredecessorUID><Type>1</Type></PredecessorLink>"
                             for d in deps if d in uid) + "</Task>")
    out += ["</Tasks>", "</Project>"]
    return "\n".join(out).encode("utf-8")


def gantt_pdf(result: dict, eid: str, start: date | None = None) -> bytes:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.pdfgen import canvas
    start = start or date.today()
    buf = io.BytesIO()
    W, H = landscape(A4)
    c = canvas.Canvas(buf, pagesize=(W, H))
    cols = [colors.HexColor(x) for x in ("#EF4444", "#F59E0B", "#14B8A6", "#6366F1")]
    gaps = sorted(result["gaps"], key=lambda g: (g["phase"], -g["rank_score"]))
    span = 545.0
    x0, x1 = 230, W - 30

    def page_head(pn):
        c.setFont("Helvetica-Bold", 14); c.drawString(30, H - 40, f"{eid} - phased roadmap")
        c.setFont("Helvetica", 8); c.drawString(30, H - 54, f"Start {start.isoformat()} | phases 0-90 / 90-180 / 180-365 / 365-545 days")
        for p, (a, b) in PHASE_DAYS.items():
            xa = x0 + (x1 - x0) * a / span
            c.setFillColor(cols[p - 1]); c.drawString(xa + 2, H - 70, f"Phase {p}")
        c.setFillColor(colors.grey); c.drawString(30, 20, f"Confidential - page {pn}")

    y, pn = H - 90, 1
    page_head(pn)
    for g in gaps:
        if y < 40:
            c.showPage(); pn += 1; page_head(pn); y = H - 90
        a, b = PHASE_DAYS[g["phase"]]
        c.setFillColor(colors.black); c.setFont("Helvetica", 7)
        c.drawString(30, y, f"{g['id']}  {g['control'][:45]}")
        c.setFillColor(cols[g["phase"] - 1])
        c.rect(x0 + (x1 - x0) * a / span, y - 2, (x1 - x0) * (b - a) / span, 8, stroke=0, fill=1)
        y -= 11
    c.save()
    return buf.getvalue()


# ------------------------------------------------------------------ charts as PNG (Pillow ships with reportlab)
def radar_png(result: dict, size: int = 520) -> bytes | None:
    import math
    from PIL import Image, ImageDraw
    doms = {k: v for k, v in result["scores"]["domains"].items() if v["score"] is not None}
    if len(doms) < 3:
        return None
    im = Image.new("RGB", (size, size), "white"); d = ImageDraw.Draw(im)
    c, R = size / 2, size * 0.36
    ks = list(doms)
    pt = lambda i, r: (c + r * math.cos(-math.pi / 2 + 2 * math.pi * i / len(ks)), c + r * math.sin(-math.pi / 2 + 2 * math.pi * i / len(ks)))  # noqa: E731
    for lv in range(1, 6):
        d.polygon([pt(i, R * lv / 5) for i in range(len(ks))], outline=(203, 213, 225))
    d.polygon([pt(i, R * doms[k]["target"] / 5) for i, k in enumerate(ks)], outline=(245, 158, 11), width=3)
    d.polygon([pt(i, R * doms[k]["score"] / 5) for i, k in enumerate(ks)], fill=(153, 230, 219), outline=(20, 184, 166), width=3)
    for i, k in enumerate(ks):
        x, y = pt(i, R + 22); d.text((x - 4, y - 6), k, fill=(31, 41, 55))
    b = io.BytesIO(); im.save(b, "PNG"); return b.getvalue()


def heatmap_png(result: dict) -> bytes:
    from PIL import Image, ImageDraw
    doms = list(result["scores"]["domains"])
    cw, ch, left, top = 70, 26, 50, 30
    im = Image.new("RGB", (left + cw * 4 + 10, top + ch * len(doms) + 10), "white"); d = ImageDraw.Draw(im)
    pal = [(255, 255, 255), (254, 243, 199), (253, 230, 138), (252, 165, 165), (239, 68, 68)]
    for j in range(4):
        d.text((left + cw * j + 22, 8), f"P{j + 1}", fill=(31, 41, 55))
    for i, dm in enumerate(doms):
        d.text((10, top + ch * i + 7), dm, fill=(31, 41, 55))
        for j in range(4):
            n = sum(1 for g in result["gaps"] if g["domain"] == dm and g["phase"] == j + 1)
            box = [left + cw * j, top + ch * i, left + cw * (j + 1) - 2, top + ch * (i + 1) - 2]
            d.rectangle(box, fill=pal[min(n, 4)], outline=(203, 213, 225))
            if n:
                d.text((box[0] + 30, box[1] + 7), str(n), fill=(17, 24, 39))
    b = io.BytesIO(); im.save(b, "PNG"); return b.getvalue()


def _png_size(data: bytes) -> tuple[int, int]:
    import struct as _s
    return _s.unpack(">II", data[16:24])


def recommendations(result: dict) -> list[list]:
    gid = {g["id"]: g for g in result["gaps"]}
    return [[g, gid[g]["recommended_action"], ", ".join(gid[g]["modules"]) or "bespoke", gid[g]["phase"], gid[g].get("owner") or "-"]
            for g in result["top10"]]


# ------------------------------------------------------------------ DOCX writer (WordprocessingML, no dependency)
def _p(text: str, style: str | None = None, bold: bool = False) -> str:
    ppr = f'<w:pPr><w:pStyle w:val="{style}"/></w:pPr>' if style else ""
    rpr = "<w:rPr><w:b/></w:rPr>" if bold else ""
    return f'<w:p>{ppr}<w:r>{rpr}<w:t xml:space="preserve">{escape(str(text))}</w:t></w:r></w:p>'


def _tbl(rows: list[list]) -> str:
    out = ['<w:tbl><w:tblPr><w:tblStyle w:val="TableGrid"/><w:tblW w:w="5000" w:type="pct"/>'
           '<w:tblBorders><w:top w:val="single" w:sz="4"/><w:bottom w:val="single" w:sz="4"/><w:insideH w:val="single" w:sz="2"/></w:tblBorders></w:tblPr>']
    for i, r in enumerate(rows):
        out.append("<w:tr>" + ("<w:trPr><w:tblHeader/></w:trPr>" if i == 0 else "")
                   + "".join(f"<w:tc>{_p(v, bold=(i == 0))}</w:tc>" for v in r) + "</w:tr>")
    return "".join(out) + "</w:tbl>"


def _img(rid: str, data: bytes, width_cm: float, n: int) -> str:
    w, h = _png_size(data)
    cx = int(width_cm * 360000); cy = int(cx * h / w)
    return ('<w:p><w:r><w:drawing><wp:inline xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing">'
            f'<wp:extent cx="{cx}" cy="{cy}"/><wp:docPr id="{n}" name="img{n}"/>'
            '<a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
            '<pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">'
            f'<pic:nvPicPr><pic:cNvPr id="{n}" name="img{n}.png"/><pic:cNvPicPr/></pic:nvPicPr>'
            f'<pic:blipFill><a:blip xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
            f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr>'
            '</pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>')


def report_docx(result: dict, eng: dict, version: int, narrative: dict, branding: dict | None = None) -> bytes:
    """Executive report (FR-3.13.1): summary, posture, domains, top 10, roadmap, targets, recommendations, appendix."""
    s = result["scores"]
    branding = branding or {}
    media, n_img = {}, [0]

    def pic(name, data, width):
        if not data:
            return ""
        n_img[0] += 1
        rid = f"rIdImg{n_img[0]}"
        media[rid] = (f"media/{name}.png", data)
        return _img(rid, data, width, n_img[0])
    body = [pic("client_logo", branding.get("client_logo"), 4) + pic("consultant_logo", branding.get("consultant_logo"), 4),
            _p(f"{eng['client']} - risk maturity assessment", "Title"),
            _p(f"Prepared by {branding.get('consultant_name') or 'DeploySmart'}"),
            _p(f"Engagement {eng['id']} | version {version} | {datetime.now(timezone.utc).date().isoformat()} | residency {eng['residency']}"),
            '<w:p><w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText xml:space="preserve"> TOC \\o "1-2" \\h \\z </w:instrText></w:r>'
            '<w:r><w:fldChar w:fldCharType="separate"/></w:r><w:r><w:t>Table of contents (update field to refresh)</w:t></w:r>'
            '<w:r><w:fldChar w:fldCharType="end"/></w:r></w:p>',
            _p("Executive summary", "Heading1")]
    ex = narrative.get("executive_summary")
    body.append(_p(ex["text"] if ex else "Summary to be written by the consultant."))
    if ex and ex.get("ai_drafted"):
        body.append(_p(f"AI-drafted, approved by {ex.get('approved_by')}"))
    if s["posture"]["provisional"]:
        body.append(_p(f"PROVISIONAL: only {round(result['completion'] * 100)}% of in-scope questions answered.", bold=True))
    body += [_p("Overall risk posture", "Heading1"),
             _p(f"Posture score {s['posture']['score']} / 5 (confidence {round(s['posture']['confidence'] * 100)}%)"),
             _tbl([["Component", "Score", "Weight"]] + [[k, v if v is not None else "-", s["posture"]["weights"][k]]
                                                       for k, v in s["posture"]["components"].items()]),
             _p("Domain maturity and targets", "Heading1"),
             _tbl([["Domain", "Score", "Target", "Weight"]] + [[d["name"], d["score"] if d["score"] is not None else "-", d["target"], d["weight"]]
                                                              for d in s["domains"].values()]),
             pic("radar", radar_png(result), 12), _p("Gaps by domain and phase (heatmap)"), pic("heatmap", heatmap_png(result), 10),
             _p("Top 10 gaps", "Heading1")]
    gid = {g["id"]: g for g in result["gaps"]}
    body.append(_tbl([["Gap", "Control", "Current", "Target", "Severity", "Phase"]] +
                     [[g, gid[g]["control"], gid[g]["current"], gid[g]["target"], gid[g]["severity"], gid[g]["phase"]] for g in result["top10"]]))
    body += [_p("Recommendations", "Heading1"), _tbl([["Gap", "Recommended action", "Modules", "Phase", "Owner"]] + recommendations(result)),
             _p("Roadmap", "Heading1")]
    for p in ("1", "2", "3", "4"):
        body.append(_p(f"Phase {p}: {result['phase_distribution'][p]} gaps; modules: {', '.join(result['phase_modules'][p]) or 'bespoke'}"))
    j = result.get("journey") or {}
    if j:
        body += [_p("AI journey", "Heading1"), _p(f"Stage S{j['stage']} ({j['stage_key']}); track {j['track']} - {j['track_name']}. {j['rule']}")]
    for sec, n in narrative.items():
        if sec != "executive_summary":
            body += [_p(sec.replace("_", " ").capitalize(), "Heading1"), _p(n["text"])]
            if n.get("ai_drafted"):
                body.append(_p(f"AI-drafted, approved by {n.get('approved_by')}"))
    if result["overrides"]:
        body += [_p("Consultant overrides", "Heading1"),
                 _tbl([["Kind", "Key", "Value", "Rationale", "By"]] + [[o["kind"], o["key"], json.dumps(o["value"]), o["rationale"], o.get("by") or ""]
                                                                        for o in result["overrides"]])]
    body += [_p("Appendix: obligations", "Heading1"),
             _tbl([["Source", "Obligation"]] + [[o["source"], o.get("title") or o.get("text") or o.get("id")] for o in result["obligations"]]),
             _p(f"Configuration versions: {json.dumps(result['config'])}")]
    doc = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
           'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><w:body>' + "".join(body) +
           '<w:sectPr><w:footerReference w:type="default" r:id="rIdFooter"/><w:pgSz w:w="11906" w:h="16838"/>'
           '<w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1134" w:header="567" w:footer="567"/></w:sectPr></w:body></w:document>')
    footer = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:ftr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
              f'<w:p><w:r><w:t xml:space="preserve">Confidential - {escape(eng["client"])} - page </w:t></w:r>'
              '<w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText>PAGE</w:instrText></w:r><w:r><w:fldChar w:fldCharType="end"/></w:r></w:p></w:ftr>')
    styles = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
              '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:rPr><w:sz w:val="22"/></w:rPr></w:style>'
              '<w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:rPr><w:b/><w:sz w:val="40"/></w:rPr></w:style>'
              '<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:pPr><w:outlineLvl w:val="0"/><w:spacing w:before="240"/></w:pPr><w:rPr><w:b/><w:sz w:val="30"/></w:rPr></w:style>'
              '<w:style w:type="table" w:styleId="TableGrid"><w:name w:val="Table Grid"/></w:style></w:styles>')
    files = {
        "[Content_Types].xml": '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
        '<Default Extension="png" ContentType="image/png"/>'
        '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
        '<Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/></Types>',
        "_rels/.rels": '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>',
        "word/_rels/document.xml.rels": '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rIdStyles" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
        '<Relationship Id="rIdFooter" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer1.xml"/>'
        + "".join(f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="{p}"/>'
                  for rid, (p, _) in media.items()) + '</Relationships>',
        "word/document.xml": doc, "word/styles.xml": styles, "word/footer1.xml": footer}
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for k, v in files.items():
            z.writestr(k, v)
        for _, (p, data) in media.items():
            z.writestr("word/" + p, data)
    return buf.getvalue()


def report_pdf(result: dict, eng: dict, version: int, narrative: dict, branding: dict | None = None) -> bytes:
    """Executive report as PDF (FR-3.13.1): same sections as the DOCX, contents page, page numbers, confidentiality footer."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    branding = branding or {}

    def img(data, width):
        if not data:
            return []
        w, h = _png_size(data) if data[:4] == b"\x89PNG" else (4, 3)
        return [Image(io.BytesIO(data), width=width, height=width * h / w)]
    st = getSampleStyleSheet()
    s = result["scores"]
    secs = ["Executive summary", "Overall risk posture", "Domain maturity and targets", "Top 10 gaps", "Recommendations", "Roadmap",
            "AI journey", "Consultant overrides", "Appendix: obligations"]
    P = lambda t, k="BodyText": Paragraph(escape(str(t)), st[k])          # noqa: E731

    def tbl(rows, w=None):
        from reportlab.lib.styles import ParagraphStyle
        head = ParagraphStyle("th", parent=st["BodyText"], textColor=colors.white, fontName="Helvetica-Bold")
        t = Table([[Paragraph(escape(str(c)), head) for c in rows[0]]] + [[P(c, "BodyText") for c in r] for r in rows[1:]],
                  colWidths=w, repeatRows=1)
        t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0B1B34")), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                               ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#CBD5E1")), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
        return t
    gid = {g["id"]: g for g in result["gaps"]}
    ex = narrative.get("executive_summary")
    logos = [x for x in (branding.get("client_logo"), branding.get("consultant_logo")) if x]
    story = ([Table([[img(x, 110)[0] for x in logos]])] if logos else []) + [P(f"{eng['client']} - risk maturity assessment", "Title"),
             P(f"Prepared by {branding.get('consultant_name') or 'DeploySmart'}"),
             P(f"Engagement {eng['id']} | version {version} | residency {eng['residency']}"), Spacer(1, 10),
             P("Contents", "Heading2")] + [P(f"{i + 1}. {x}") for i, x in enumerate(secs)] + [PageBreak(),
             P("1. Executive summary", "Heading1"), P(ex["text"] if ex else "Summary to be written by the consultant.")]
    if ex and ex.get("ai_drafted"):
        story.append(P(f"AI-drafted, approved by {ex.get('approved_by')}", "Italic"))
    if s["posture"]["provisional"]:
        story.append(P(f"PROVISIONAL: only {round(result['completion'] * 100)}% of in-scope questions answered."))
    story += [P("2. Overall risk posture", "Heading1"), P(f"Posture score {s['posture']['score']} / 5 (confidence {round(s['posture']['confidence'] * 100)}%)"),
              tbl([["Component", "Score", "Weight"]] + [[k, "-" if v is None else v, s["posture"]["weights"][k]] for k, v in s["posture"]["components"].items()]),
              P("3. Domain maturity and targets", "Heading1"),
              tbl([["Domain", "Score", "Target", "Weight"]] + [[d["name"], "-" if d["score"] is None else d["score"], d["target"], d["weight"]] for d in s["domains"].values()]),
              *img(radar_png(result), 300), P("Gaps by domain and phase"), *img(heatmap_png(result), 280),
              P("4. Top 10 gaps", "Heading1"),
              tbl([["Gap", "Control", "Now", "Target", "Severity", "Phase"]] + [[g, gid[g]["control"], gid[g]["current"], gid[g]["target"], gid[g]["severity"], gid[g]["phase"]]
                                                                               for g in result["top10"]], [50, 200, 35, 40, 55, 40]),
              P("5. Recommendations", "Heading1"),
              tbl([["Gap", "Recommended action", "Modules", "Phase", "Owner"]] + recommendations(result), [50, 230, 90, 40, 60]),
              P("6. Roadmap", "Heading1")]
    story += [P(f"Phase {p}: {result['phase_distribution'][p]} gaps; modules: {', '.join(result['phase_modules'][p]) or 'bespoke'}") for p in ("1", "2", "3", "4")]
    j = result.get("journey") or {}
    story += [P("7. AI journey", "Heading1"), P(f"Stage S{j.get('stage')} ({j.get('stage_key')}); track {j.get('track')} - {j.get('track_name')}. {j.get('rule', '')}")]
    story += [P("8. Consultant overrides", "Heading1")]
    story += ([tbl([["Kind", "Key", "Value", "Rationale", "By"]] + [[o["kind"], o["key"], json.dumps(o["value"]), o["rationale"], o.get("by") or ""] for o in result["overrides"]])]
              if result["overrides"] else [P("None.")])
    for sec, n in narrative.items():
        if sec != "executive_summary":
            story += [P(sec.replace("_", " ").capitalize(), "Heading2"), P(n["text"])]
            if n.get("ai_drafted"):
                story.append(P(f"AI-drafted, approved by {n.get('approved_by')}", "Italic"))
    story += [P("9. Appendix: obligations", "Heading1"),
              tbl([["Source", "Obligation"]] + [[o["source"], o.get("title") or o.get("text") or o.get("id")] for o in result["obligations"]], [80, 380])]

    def foot(c, d):
        c.saveState(); c.setFont("Helvetica", 8); c.setFillColor(colors.grey)
        c.drawString(40, 25, f"Confidential - {eng['client']} - {eng['id']} v{version}"); c.drawRightString(A4[0] - 40, 25, f"Page {d.page}")
        c.restoreState()
    buf = io.BytesIO()
    SimpleDocTemplate(buf, pagesize=A4, leftMargin=40, rightMargin=40, topMargin=40, bottomMargin=45,
                      title=f"{eng['client']} risk maturity").build(story, onFirstPage=foot, onLaterPages=foot)
    return buf.getvalue()


def trend(versions: list[dict]) -> dict:
    """FR-3.14.2: per-domain series across versions and the delta table current vs prior."""
    series: dict = {}
    for v in versions:
        for d, x in v["result"]["scores"]["domains"].items():
            series.setdefault(d, []).append({"version": v["n"], "score": x["score"]})
    delta = []
    if len(versions) >= 2:
        cur, prev = versions[-1]["result"]["scores"]["domains"], versions[-2]["result"]["scores"]["domains"]
        for d in cur:
            a, b = (prev.get(d) or {}).get("score"), cur[d]["score"]
            ch = None if a is None or b is None else round(b - a, 2)
            delta.append({"domain": d, "name": cur[d]["name"], "prior": a, "current": b, "delta": ch,
                          "trend": None if ch is None else ("improved" if ch > 0 else "regressed" if ch < 0 else "unchanged")})
    return {"series": series, "delta": delta}
