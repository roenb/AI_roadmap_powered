"""Branded, localised AI-readiness PDF (reportlab).

Everything drawn here comes from the (localised) scoring result, the council outcome and run metadata - no
number is invented at render time. Languages: see i18n.SUPPORTED. Chinese uses an embedded CJK font with
CJK line breaking; Arabic is shaped (arabic-reshaper) and reordered (python-bidi) line by line, after wrapping
in logical order, and set right-aligned with mirrored tables.
"""
from __future__ import annotations

import html
import math
import re
import threading
from datetime import datetime
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.graphics.shapes import Circle, Drawing, Line, PolyLine, Polygon, Rect, String
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, Flowable, Frame, KeepTogether, NextPageTemplate, PageBreak,
                                PageTemplate, Paragraph, Spacer, Table, TableStyle)

from . import i18n
from .suite import l10n as _sl10n

NAVY = colors.HexColor("#0B1B34")
INK = colors.HexColor("#1F2937")
MUTED = colors.HexColor("#6B7280")
LINE = colors.HexColor("#E5E7EB")
TEAL = colors.HexColor("#14B8A6")
INDIGO = colors.HexColor("#6366F1")
AMBER = colors.HexColor("#F59E0B")
RED = colors.HexColor("#EF4444")
GREEN = colors.HexColor("#22C55E")
SOFT = colors.HexColor("#F3F6FA")
PHASE_COLORS = [INDIGO, colors.HexColor("#0EA5E9"), TEAL, GREEN]
COVER_BG, COVER_INK, COVER_SUB, COVER_TRACK = NAVY, colors.white, colors.HexColor("#94A3B8"), colors.HexColor("#1E3A5F")
CHROME_ACCENT, CHROME_INK = TEAL, colors.white
MIRROR = False          # mirrored layout flow (joint-venture CI); text direction still follows the language

# Palettes. "jv" = DeploySmart x tok ai joint-venture CI: warm sand/beige base, cocoa ink, DeploySmart teal and
# a bronze/gold accent. All text colours keep >= 4.5:1 contrast on their backgrounds (checked in tests).
THEMES = {
    "deploysmart": dict(NAVY="#0B1B34", INK="#1F2937", MUTED="#6B7280", LINE="#E5E7EB", TEAL="#14B8A6", INDIGO="#6366F1",
                        AMBER="#F59E0B", RED="#EF4444", GREEN="#22C55E", SOFT="#F3F6FA",
                        PHASES=("#6366F1", "#0EA5E9", "#14B8A6", "#22C55E"), COVER_BG="#0B1B34", COVER_INK="#FFFFFF",
                        COVER_SUB="#94A3B8", COVER_TRACK="#1E3A5F", CHROME_ACCENT="#14B8A6", CHROME_INK="#FFFFFF"),
    "jv": dict(NAVY="#3B2F22", INK="#2A241C", MUTED="#6E6250", LINE="#E4D8C4", TEAL="#0F766E", INDIGO="#8A6A3B",
               AMBER="#B7791F", RED="#B42318", GREEN="#2F7D46", SOFT="#F6EFE3",
               PHASES=("#7A5C30", "#0F766E", "#9A6A12", "#2F7D46"), COVER_BG="#EFE4D2", COVER_INK="#2A241C",
               COVER_SUB="#6E6250", COVER_TRACK="#DCCCB1", CHROME_ACCENT="#E8D3A9", CHROME_INK="#F6EFE3"),
    # SmartTasks x tok ai: slate ink on tok ai's warm white, SmartTasks logo coral + blue as accents, the logo mark on the
    # cover and in the page header. Phase colours are the darker shades so white text on them stays >= 4.5:1.
    "st": dict(NAVY="#1F2433", INK="#1F2433", MUTED="#5F6472", LINE="#E8E2D8", TEAL="#2563EB", INDIGO="#4F46E5",
               AMBER="#E5484D", RED="#C2334A", GREEN="#15803D", SOFT="#F7F4EF",
               PHASES=("#C2334A", "#4F46E5", "#1D4ED8", "#15803D"), COVER_BG="#FBF8F3", COVER_INK="#1F2433",
               COVER_SUB="#5F6472", COVER_TRACK="#E8E2D8", CHROME_ACCENT="#FF9AA3", CHROME_INK="#F7F4EF", MARK=True),
    # TORK x DeploySmart designs: bronze #A5562A on light (5.3:1), bright bronze on onyx.
    "ta": dict(NAVY="#1F2433", INK="#1F2433", MUTED="#5F6472", LINE="#E8E2D8", TEAL="#A5562A", INDIGO="#4F46E5",
               AMBER="#B7791F", RED="#C2334A", GREEN="#15803D", SOFT="#F7F4EF",
               PHASES=("#A5562A", "#4F46E5", "#1D4ED8", "#15803D"), COVER_BG="#FBF8F3", COVER_INK="#1F2433",
               COVER_SUB="#5F6472", COVER_TRACK="#E8E2D8", CHROME_ACCENT="#E39A6E", CHROME_INK="#F7F4EF", MARK=True, TORK=True),
    "tb": dict(NAVY="#141A1E", INK="#1F2433", MUTED="#5F6472", LINE="#E8E2D8", TEAL="#A5562A", INDIGO="#4F46E5",
               AMBER="#B7791F", RED="#C2334A", GREEN="#15803D", SOFT="#F7F4EF",
               PHASES=("#A5562A", "#4F46E5", "#1D4ED8", "#15803D"), COVER_BG="#F7F4EF", COVER_INK="#141A1E",
               COVER_SUB="#5F6472", COVER_TRACK="#E8E2D8", CHROME_ACCENT="#CB7443", CHROME_INK="#FFFFFF", MARK=True, TORK=True),
    "tc": dict(NAVY="#141A1E", INK="#1F2433", MUTED="#5F6472", LINE="#E8E2D8", TEAL="#A5562A", INDIGO="#4F46E5",
               AMBER="#B7791F", RED="#C2334A", GREEN="#15803D", SOFT="#F7F4EF",
               PHASES=("#A5562A", "#4F46E5", "#1D4ED8", "#15803D"), COVER_BG="#141A1E", COVER_INK="#FFFFFF",
               COVER_SUB="#9AA6B2", COVER_TRACK="#2A333A", CHROME_ACCENT="#CB7443", CHROME_INK="#FFFFFF", MARK=True, TORK=True),
}
MARK = False            # draw the SmartTasks logo mark (theme "st")
TORK = False            # draw the TORK icon (themes ta, tb, tc)


def _mark(c, x: float, y: float, r: float) -> None:
    """SmartTasks logo mark: coral and blue halves of a circle with a white S; slate outline."""
    c.saveState()
    c.setFillColor(colors.HexColor("#E5484D"))
    c.wedge(x - r, y - r, x + r, y + r, 90, 180, stroke=0, fill=1)
    c.setFillColor(colors.HexColor("#2563EB"))
    c.wedge(x - r, y - r, x + r, y + r, 270, 180, stroke=0, fill=1)
    c.setStrokeColor(colors.HexColor("#1F2433"))
    c.setLineWidth(r * 0.08)
    c.circle(x, y, r, stroke=1, fill=0)
    k = r / 14.5
    c.setStrokeColor(colors.white)
    c.setLineWidth(2.6 * k)
    c.setLineCap(1)
    p = c.beginPath()
    px = lambda u: x + (u - 16) * k  # noqa: E731
    py = lambda v: y - (v - 16) * k  # noqa: E731
    p.moveTo(px(21.5), py(9.6))
    p.curveTo(px(19.8), py(7.7), px(15.1), py(7.3), px(13.9), py(10.0))
    p.curveTo(px(12.6), py(12.9), px(16.5), py(14.2), px(18.7), py(15.2))
    p.curveTo(px(21.2), py(16.3), px(22.0), py(19.3), px(19.3), py(21.1))
    p.curveTo(px(17.1), py(22.6), px(13.3), py(21.9), px(11.3), py(19.7))
    c.drawPath(p, stroke=1, fill=0)
    c.restoreState()


def _tork(c, x: float, y: float, h: float, right: bool = False) -> None:
    """TORK icon (transparent PNG); (x, y) is the left-bottom corner, or the right-bottom corner when right."""
    try:
        p = FONT_DIR.parent / "static" / "brand" / "tork-icon.png"
        w = h * 0.978
        c.drawImage(str(p), x - w if right else x, y, width=w, height=h, mask="auto", preserveAspectRatio=True)
    except Exception:  # noqa: BLE001 - a missing logo never blocks a report
        pass


def _set_theme(theme: str, flow: str) -> None:
    global NAVY, INK, MUTED, LINE, TEAL, INDIGO, AMBER, RED, GREEN, SOFT, PHASE_COLORS
    global COVER_BG, COVER_INK, COVER_SUB, COVER_TRACK, CHROME_ACCENT, CHROME_INK, MIRROR, MARK, TORK
    t = THEMES.get(theme) or THEMES["deploysmart"]
    h = colors.HexColor
    NAVY, INK, MUTED, LINE, TEAL = h(t["NAVY"]), h(t["INK"]), h(t["MUTED"]), h(t["LINE"]), h(t["TEAL"])
    INDIGO, AMBER, RED, GREEN, SOFT = h(t["INDIGO"]), h(t["AMBER"]), h(t["RED"]), h(t["GREEN"]), h(t["SOFT"])
    PHASE_COLORS = [h(x) for x in t["PHASES"]]
    COVER_BG, COVER_INK, COVER_SUB, COVER_TRACK = h(t["COVER_BG"]), h(t["COVER_INK"]), h(t["COVER_SUB"]), h(t["COVER_TRACK"])
    CHROME_ACCENT, CHROME_INK = h(t["CHROME_ACCENT"]), h(t["CHROME_INK"])
    MIRROR = flow == "rtl"
    MARK = bool(t.get("MARK"))
    TORK = bool(t.get("TORK"))
W, H = A4
FONT_DIR = Path(__file__).resolve().parent / "fonts"

# ----------------------------------------------------------------------------------------- fonts
_FONTS = {"latin": ("Helvetica", "Helvetica-Bold"), "cjk": None}
try:
    pdfmetrics.registerFont(TTFont("DS", str(FONT_DIR / "DejaVuSans.ttf")))
    pdfmetrics.registerFont(TTFont("DS-B", str(FONT_DIR / "DejaVuSans-Bold.ttf")))
    _FONTS["latin"] = ("DS", "DS-B")
except Exception:  # noqa: BLE001 - fall back to core fonts (Latin only)
    pass
try:
    pdfmetrics.registerFont(TTFont("ZH", str(FONT_DIR / "wqy-zenhei.ttc"), subfontIndex=0))
    _FONTS["cjk"] = ("ZH", "ZH")
except Exception:  # noqa: BLE001
    pass
try:
    import arabic_reshaper
    from bidi.algorithm import get_display
    _BIDI = True
except Exception:  # noqa: BLE001
    _BIDI = False

_LOCK = threading.Lock()
LANG = "en"
RTL = False
FONT, FONT_B = _FONTS["latin"]
UNICODE = FONT == "DS"
S: dict = {}
OVR: dict = {}          # per-build label overrides (assessment suite reports)


def _st(name, **kw):
    base = dict(fontName=FONT, fontSize=10, leading=14.5, textColor=INK, alignment=TA_RIGHT if RTL else TA_LEFT)
    if LANG == "zh":
        base["wordWrap"] = "CJK"
    base.update(kw)
    return ParagraphStyle(name, **base)


def _set_lang(lang: str) -> None:
    global LANG, RTL, FONT, FONT_B, UNICODE, S
    LANG = i18n.norm(lang)
    RTL = LANG in i18n.RTL and _BIDI
    FONT, FONT_B = _FONTS["cjk"] if LANG == "zh" and _FONTS["cjk"] else _FONTS["latin"]
    UNICODE = FONT != "Helvetica"
    S = {
        "h1": _st("h1", fontName=FONT_B, fontSize=21, leading=27, textColor=NAVY, spaceAfter=6),
        "h2": _st("h2", fontName=FONT_B, fontSize=13.5, leading=18, textColor=NAVY, spaceBefore=10, spaceAfter=5),
        "h3": _st("h3", fontName=FONT_B, fontSize=10.5, leading=14, textColor=INK, spaceBefore=6, spaceAfter=2),
        "body": _st("body"),
        "lead": _st("lead", fontSize=11.5, leading=17),
        "small": _st("small", fontSize=8.5, leading=11.5, textColor=MUTED),
        "cell": _st("cell", fontSize=9, leading=12.5),
        "cellb": _st("cellb", fontName=FONT_B, fontSize=9, leading=12.5),
        "th": _st("th", fontName=FONT_B, fontSize=9, leading=12, textColor=colors.white),
        "kicker": _st("kicker", fontName=FONT_B, fontSize=8.5, leading=11, textColor=TEAL),
        "bullet": _st("bullet", leftIndent=0 if RTL else 12, bulletIndent=2),
    }


def L(key: str, **kw) -> str:
    if key in OVR:
        try:
            return OVR[key].format(**kw)
        except (KeyError, IndexError):
            return OVR[key]
    return i18n.tr(LANG, f"report.{key}" if "." not in key else key, **kw)


def t(text) -> str:
    """Escape for Paragraph markup; fold characters the core font cannot draw."""
    s = "" if text is None else str(text)
    if not UNICODE:
        s = (s.replace("—", "-").replace("–", "-").replace("’", "'").replace("‘", "'")
             .replace("“", '"').replace("”", '"').replace("•", "-").replace("→", "->")
             .replace("·", "-"))
        s = s.encode("cp1252", "replace").decode("cp1252")
    return escape(s)


def vis(s) -> str:
    """Text for direct canvas drawing: shaped + visually ordered for RTL scripts."""
    s = "" if s is None else str(s)
    return get_display(arabic_reshaper.reshape(s)) if RTL else s


_TAG = re.compile(r"<[^>]+>")


class RTLPara(Flowable):
    """Right-to-left paragraph: wraps in logical order, then shapes and reorders each line."""

    def __init__(self, markup: str, style: ParagraphStyle, bullet: bool = False):
        super().__init__()
        bold = markup.strip().startswith("<b>") or style.fontName == FONT_B
        self.text = html.unescape(_TAG.sub("", markup.replace("<br/>", "\n")))
        self.style, self.bullet = style, bullet
        self.font = FONT_B if bold else style.fontName
        self.lines: list[str] = []
        self.width = 0

    def _wrap_lines(self, aw):
        size = self.style.fontSize
        out = []
        for para in self.text.split("\n"):
            cur = ""
            for w in para.split():
                trial = f"{cur} {w}".strip()
                if cur and pdfmetrics.stringWidth(arabic_reshaper.reshape(trial), self.font, size) > aw - 14:
                    out.append(cur)
                    cur = w
                else:
                    cur = trial
            out.append(cur)
        if self.bullet and out:
            out[0] = "• " + out[0]
        return out

    def wrap(self, aw, ah):
        self.width = aw
        self.lines = self._wrap_lines(aw)
        self.height = len(self.lines) * self.style.leading + self.style.spaceBefore + self.style.spaceAfter
        return aw, self.height

    def split(self, aw, ah):
        lines = self._wrap_lines(aw)
        fit = int((ah - self.style.spaceBefore) // self.style.leading)
        if fit <= 0:
            return []
        if fit >= len(lines):
            return [self]
        a, b = RTLPara("", self.style), RTLPara("", self.style)
        a.text, b.text = " ".join(lines[:fit]), " ".join(lines[fit:])
        a.font = b.font = self.font
        return [a, b]

    def draw(self):
        c = self.canv
        c.setFont(self.font, self.style.fontSize)
        c.setFillColor(self.style.textColor)
        y = self.height - self.style.spaceBefore - self.style.fontSize
        for ln in self.lines:
            c.drawRightString(self.width, y, vis(ln))
            y -= self.style.leading


def P(markup, style="body"):
    return RTLPara(markup, S[style]) if RTL else Paragraph(markup, S[style])


def bullets(items, style="bullet"):
    if RTL:
        return [RTLPara(t(i), S[style], bullet=True) for i in items if i]
    return [Paragraph(t(i), S[style], bulletText="•" if UNICODE else "-") for i in items if i]


# ----------------------------------------------------------------------------------------- graphics
def score_color(v: float):
    return RED if v < 25 else AMBER if v < 50 else TEAL if v < 75 else GREEN


def _fit(text: str, font: str, size: float, room: float) -> str:
    if pdfmetrics.stringWidth(text, font, size) <= room:
        return text
    ell = "…" if UNICODE else "."
    while text and pdfmetrics.stringWidth(text + ell, font, size) > room:
        text = text[:-1]
    return (text.rstrip() + ell) if text else ""


def _short(name: str) -> str:
    for sep in (" &", ",", "与", "和", " و", " y ", " et "):
        if sep in name:
            return name.split(sep)[0]
    return name


def gauge(score: float, level: str, size=150) -> Drawing:
    d = Drawing(size, size)
    cx = cy = size / 2
    r = size / 2 - 6
    d.add(Circle(cx, cy, r, fillColor=None, strokeColor=LINE, strokeWidth=11))
    ang = max(0.5, min(359.5, 360 * score / 100))
    steps = max(2, int(ang / 3))
    pts = []
    for i in range(steps + 1):
        a = math.radians(90 - ang * i / steps)
        pts += [cx + r * math.cos(a), cy + r * math.sin(a)]
    d.add(PolyLine(pts, strokeColor=score_color(score), strokeWidth=11, strokeLineCap=1))
    d.add(String(cx, cy + 2, f"{score:.0f}", fontName=FONT_B, fontSize=size * 0.26, fillColor=NAVY, textAnchor="middle"))
    lv, fs, room = level.upper(), size * 0.075, size * 0.7
    while fs > 6.5 and pdfmetrics.stringWidth(lv, FONT_B, fs) > room:            # shrink before cutting the level name
        fs -= 0.25
    d.add(String(cx, cy - size * 0.16, vis(_fit(lv, FONT_B, fs, room)), fontName=FONT_B,
                 fontSize=fs, fillColor=MUTED, textAnchor="middle"))
    return d


def _wrap2(text: str, font: str, size: float, width: float) -> list:
    """At most two lines that fit `width`; long single words (German compounds) are hyphenated, not cut off."""
    words, lines, cur = str(text).split(), [], ""
    for w in words:
        cand = f"{cur} {w}".strip()
        if pdfmetrics.stringWidth(cand, font, size) <= width:
            cur = cand
            continue
        if cur:
            lines.append(cur)
        cur = w
        while pdfmetrics.stringWidth(cur, font, size) > width and len(cur) > 4:
            k = len(cur) - 1
            while k > 3 and pdfmetrics.stringWidth(cur[:k] + "-", font, size) > width:
                k -= 1
            lines.append(cur[:k] + "-")
            cur = cur[k:]
    if cur:
        lines.append(cur)
    if len(lines) > 2:
        lines = [lines[0], _fit(" ".join(lines[1:]).replace("- ", ""), font, size, width)]
    return lines or [""]


def _label_fit(text: str, font: str, width: float) -> tuple:
    """Largest size (8 -> 6.5 pt) at which every word of a radar label fits the width, so words are not split;
    a word that still does not fit at 6.5 pt is hyphenated by _wrap2."""
    for size in (8, 7.5, 7, 6.5):
        if all(pdfmetrics.stringWidth(w, font, size) <= width for w in str(text).split()):
            return _wrap2(text, font, size, width), size
    return _wrap2(text, font, 6.5, width), 6.5


def radar(dims: list, width: float = 318) -> Drawing:
    """Spider chart sized to its column (width in points): labels wrap to two lines and never leave the drawing."""
    label_w = min(80.0, width * 0.22)
    r = max(50.0, min(96.0, (width - 2 * label_w - 20) / 2))
    h = 2 * r + 76
    d = Drawing(width, h)
    cx, cy = width / 2, h / 2
    n = len(dims)

    def pt(i, frac):
        a = math.radians(90 - 360 * i / n)
        return cx + r * frac * math.cos(a), cy + r * frac * math.sin(a)

    for ring in (0.25, 0.5, 0.75, 1.0):
        ps = []
        for i in range(n):
            ps += list(pt(i, ring))
        d.add(Polygon(ps, fillColor=None, strokeColor=LINE, strokeWidth=0.8))
    for i in range(n):
        x, y = pt(i, 1)
        d.add(Line(cx, cy, x, y, strokeColor=LINE, strokeWidth=0.8))
    ps = []
    for i, dm in enumerate(dims):
        ps += list(pt(i, max(0.03, dm["score"] / 100)))
    d.add(Polygon(ps, fillColor=colors.Color(TEAL.red, TEAL.green, TEAL.blue, 0.18), strokeColor=TEAL, strokeWidth=2))
    for i, dm in enumerate(dims):
        x, y = pt(i, max(0.03, dm["score"] / 100))
        d.add(Circle(x, y, 3, fillColor=colors.HexColor(dm["color"]), strokeColor=colors.white, strokeWidth=1))
        lx, ly = pt(i, 1.08)
        side = abs(lx - cx) >= 10
        anchor = "middle" if not side else ("start" if lx > cx else "end")
        lines, fs = _label_fit(_short(dm["name"]), FONT_B, label_w if side else 2 * label_w + 20)
        lh = fs * 1.19                                        # line height follows the fitted size
        n_l = len(lines) + 1                                  # label lines + the score line
        if side:
            y0 = ly + (n_l * lh) / 2 - 7                      # block centred on the spoke
        elif ly > cy:
            y0 = cy + r + 5 + lh * len(lines)                 # above the ring, score line just clear of it
        else:
            y0 = cy - r - 12                                  # below the ring
        for k, ln in enumerate(lines):
            d.add(String(lx, y0 - lh * k, vis(ln), fontName=FONT_B, fontSize=fs, fillColor=INK, textAnchor=anchor))
        d.add(String(lx, y0 - lh * len(lines), f"{dm['score']:.0f}", fontName=FONT, fontSize=8, fillColor=MUTED, textAnchor=anchor))
    return d


def bars(dims: list, width=460) -> Drawing:
    row = 26
    d = Drawing(width, row * len(dims) + 18)
    label_w, track = 170, width - 170 - 40
    for i, dm in enumerate(dims):
        y = row * (len(dims) - i - 1) + 14
        d.add(String(0, y + 4, vis(_fit(dm["name"], FONT, 9, label_w - 8)), fontName=FONT, fontSize=9, fillColor=INK))
        d.add(Rect(label_w, y, track, 12, fillColor=SOFT, strokeColor=None, rx=6, ry=6))
        d.add(Rect(label_w, y, max(8, track * dm["score"] / 100), 12, fillColor=colors.HexColor(dm["color"]),
                   strokeColor=None, rx=6, ry=6))
        d.add(String(label_w + track + 6, y + 2, f"{dm['score']:.0f}", fontName=FONT_B, fontSize=9, fillColor=NAVY))
    for f in (25, 50, 75):
        x = label_w + track * f / 100
        d.add(Line(x, 8, x, row * len(dims) + 10, strokeColor=colors.HexColor("#CBD5E1"), strokeWidth=0.4,
                   strokeDashArray=[2, 2]))
    return d


def gantt(roadmap: list, width=480) -> Drawing:
    months = 18
    label_w = 165
    track = width - label_w - 6
    rows = [(p, it) for p in roadmap for it in p["items"][:4]]
    rh, hh = 15, 34
    d = Drawing(width, hh + rh * max(1, len(rows)) + 6)
    top = d.height - hh
    for p in roadmap:
        x0 = label_w + track * p["start"] / months
        x1 = label_w + track * p["end"] / months
        c = PHASE_COLORS[(p["n"] - 1) % 4]
        room = x1 - x0 - 10
        d.add(Rect(x0, top + 8, x1 - x0 - 2, 18, fillColor=c, strokeColor=None, rx=4, ry=4))
        d.add(String(x0 + 5, top + 19, vis(_fit(f"{p['n']}. {p['name']}", FONT_B, 7.5, room)), fontName=FONT_B,
                     fontSize=7.5, fillColor=colors.white))
        d.add(String(x0 + 5, top + 11, vis(_fit(p["window"], FONT, 6.5, room)), fontName=FONT, fontSize=6.5,
                     fillColor=colors.white))
    for m in range(0, months + 1, 3):
        x = label_w + track * m / months
        d.add(Line(x, 2, x, top + 6, strokeColor=LINE, strokeWidth=0.5))
    for i, (p, it) in enumerate(rows):
        y = top - (i + 1) * rh
        c = PHASE_COLORS[(p["n"] - 1) % 4]
        d.add(String(0, y + 4, vis(_fit(it["title"], FONT, 7.5, label_w - 6)), fontName=FONT, fontSize=7.5, fillColor=INK))
        span = (p["end"] - p["start"]) * (0.5 + 0.25 * it["effort"])
        x0 = label_w + track * p["start"] / months
        d.add(Rect(x0, y + 2, max(10, track * min(span, months - p["start"]) / months), 9, fillColor=c,
                   strokeColor=None, rx=3, ry=3, fillOpacity=0.85))
    return d


def card(flowables, bg=None, border=None, width=None):
    bg = SOFT if bg is None else bg
    tb = Table([[flowables]], colWidths=[width] if width else None)
    st = [("BACKGROUND", (0, 0), (-1, -1), bg), ("LEFTPADDING", (0, 0), (-1, -1), 10),
          ("RIGHTPADDING", (0, 0), (-1, -1), 10), ("TOPPADDING", (0, 0), (-1, -1), 8),
          ("BOTTOMPADDING", (0, 0), (-1, -1), 9)]
    if border is not None:
        st.append(("LINEAFTER" if (RTL or MIRROR) else "LINEBEFORE", (0, 0), (0, -1), 3, border))
    tb.setStyle(TableStyle(st))
    return tb


def grid(rows, widths, header=True):
    if RTL:                                     # mirror column order for right-to-left reading
        rows = [list(reversed(r)) for r in rows]
        widths = list(reversed(widths))
    tb = Table(rows, colWidths=widths, repeatRows=1 if header else 0)
    st = [("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 0), (-1, -1), 0.4, LINE),
          ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5),
          ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]
    if header:
        st += [("BACKGROUND", (0, 0), (-1, 0), NAVY)]
    tb.setStyle(TableStyle(st))
    return tb


def row_of(cells, fw):
    if RTL or MIRROR:
        cells = list(reversed(cells))
    mt = Table([cells], colWidths=[fw / len(cells)] * len(cells))
    mt.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
    return mt


# ----------------------------------------------------------------------------------------- page chrome
class _Doc(BaseDocTemplate):
    def __init__(self, path, meta):
        super().__init__(str(path), pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=22 * mm,
                         bottomMargin=20 * mm, title=meta["title"], author=meta["brand"],
                         subject="AI readiness assessment", creator=meta["brand"], lang=LANG)
        self.meta = meta
        frame = Frame(self.leftMargin, self.bottomMargin, self.width, self.height, id="f")
        self.addPageTemplates([PageTemplate(id="cover", frames=[frame], onPage=self._cover),
                               PageTemplate(id="body", frames=[frame], onPage=self._chrome)])

    @staticmethod
    def _txt(c, x, y, s, right=False):
        (c.drawRightString if right else c.drawString)(x, y, vis(s))

    def _cover(self, c, doc):
        m = self.meta
        c.saveState()
        c.setFillColor(COVER_BG)
        c.rect(0, 0, W, H, fill=1, stroke=0)
        for (x, y, r, col, a) in [(W * 0.92, H * 0.88, 190, TEAL, 0.18), (W * 0.1, H * 0.12, 150, INDIGO, 0.22),
                                  (W * 0.75, H * 0.3, 90, AMBER, 0.12)]:
            c.setFillColor(col)
            c.setFillAlpha(a)
            c.circle(x, y, r, fill=1, stroke=0)
        c.setFillAlpha(1)
        x0, right = (W - 22 * mm, True) if (RTL or MIRROR) else (22 * mm, False)
        if MARK:
            _mark(c, x0 - 7 * mm if right else x0 + 7 * mm, H - 24 * mm, 6.5 * mm)
            x0 = x0 - 17 * mm if right else x0 + 17 * mm
        if TORK:
            _tork(c, 22 * mm if right else W - 22 * mm, H - 31 * mm, 14 * mm, right=not right)
        c.setFillColor(TEAL)
        c.setFont(FONT_B, 10)
        self._txt(c, x0, H - 28 * mm, m["brand"].upper(), right)
        c.setFillColor(COVER_SUB)
        c.setFont(FONT, 9)
        self._txt(c, x0, H - 33 * mm, m["tagline"], right)
        c.setFillColor(COVER_INK)
        c.setFont(FONT_B, 32)
        c1, c2 = m.get("cover") or (L("cover_1"), L("cover_2"))
        self._txt(c, x0, H * 0.62, c1, right)
        self._txt(c, x0, H * 0.62 - 40, c2, right)
        c.setFont(FONT, 15)
        c.setFillColor(COVER_SUB)
        self._txt(c, x0, H * 0.62 - 75, m["company"][:60], right)
        c.setFont(FONT, 10)
        dot = " · " if UNICODE else " - "
        self._txt(c, x0, H * 0.62 - 95, L("prepared_for", name=m["contact"][:60]) + dot + m["date"], right)
        cx, cy, r = (62 * mm if (RTL or MIRROR) else W - 62 * mm), 62 * mm, 30 * mm
        c.setLineWidth(9)
        c.setStrokeColor(COVER_TRACK)
        c.circle(cx, cy, r, fill=0, stroke=1)
        c.setStrokeColor(score_color(m["score"]))
        c.setLineCap(1)
        sweep = max(1, 360 * m["score"] / 100)
        c.arc(cx - r, cy - r, cx + r, cy + r, startAng=90, extent=sweep if MIRROR else -sweep)   # mirrored flow fills anticlockwise
        c.setFillColor(COVER_INK)
        c.setFont(FONT_B, 30)
        c.drawCentredString(cx, cy - 4, f"{m['score']:.0f}")
        c.setFont(FONT_B, 8)
        c.setFillColor(COVER_SUB)
        c.drawCentredString(cx, cy - 18, vis(L("of100") + dot + m["level"].upper()))
        c.setFont(FONT, 7.5)
        self._txt(c, x0, 16 * mm, L("cover_conf", company=m["company"][:50], ref=m["ref"]), right)
        c.restoreState()

    def _chrome(self, c, doc):
        m = self.meta
        c.saveState()
        c.setFillColor(NAVY)
        c.rect(0, H - 12 * mm, W, 12 * mm, fill=1, stroke=0)
        flip = RTL or MIRROR
        a, b = (W - 20 * mm, 20 * mm) if flip else (20 * mm, W - 20 * mm)
        if MARK:
            _mark(c, a - 3.2 * mm if flip else a + 3.2 * mm, H - 6 * mm, 3.2 * mm)
            a = a - 8 * mm if flip else a + 8 * mm
        if TORK:
            _tork(c, a, H - 10 * mm, 8 * mm, right=flip)
            a = a - 9 * mm if flip else a + 9 * mm
        c.setFillColor(CHROME_ACCENT)
        c.setFont(FONT_B, 8)
        self._txt(c, a, H - 7.5 * mm, m["brand"].upper(), flip)
        c.setFillColor(CHROME_INK)
        c.setFont(FONT, 8)
        self._txt(c, b, H - 7.5 * mm, L("header", company=m["company"][:50]), not flip)
        c.setFillColor(MUTED)
        c.setFont(FONT, 7.5)
        self._txt(c, a, 11 * mm, L("footer", ref=m["ref"], date=m["date"]), flip)
        self._txt(c, b, 11 * mm, L("page", n=doc.page), not flip)
        c.restoreState()


# ----------------------------------------------------------------------------------------- build
def build_report(path: Path, *, profile: dict, result: dict, council: dict, files: list, meta: dict,
                 lang: str = "en") -> Path:
    global OVR
    with _LOCK:
        _set_theme(meta.get("theme", "deploysmart"), meta.get("flow", "ltr"))
        _set_lang(lang)
        try:
            if result.get("assessment"):
                res = _sl10n.result(LANG, result)
                labels = _sl10n.report_labels(LANG)
                OVR = {k: v.replace("{title}", res["assessment_title"]) for k, v in labels["core"].items()}
                OVR.update({f"sx_{k}": v for k, v in labels.items() if isinstance(v, str)})
                meta = {**meta, "cover": _sl10n.cover(LANG, result["assessment"]), "suite": True}
            else:
                res = i18n.result(LANG, result)
            return _build(Path(path), profile=profile, result=res, council=council, files=files, meta=meta)
        finally:
            OVR = {}
            _set_theme("deploysmart", "ltr")


def _build(path, *, profile, result, council, files, meta):
    company = profile.get("company") or L("your_org")
    contact = profile.get("name") or profile.get("email") or L("leadership")
    cov = meta.get("cover") or (L("cover_1"), L("cover_2"))
    m = {"title": f"{cov[0]} {cov[1]} - {company}", "cover": cov, "brand": meta.get("brand", "DeploySmart AI"),
         "tagline": meta.get("tagline", ""), "company": company, "contact": contact,
         "date": meta.get("date") or i18n.fmt_dt(LANG, datetime.now(), short=True), "score": result["overall"],
         "level": result["level"]["name"], "ref": meta.get("ref", "")}
    doc = _Doc(path, m)
    fw = doc.width
    story = [NextPageTemplate("body"), PageBreak()]
    dims = result["dimensions"]
    ranked = sorted(dims, key=lambda d: d["score"])
    weakest, strongest = ranked[0], ranked[-1]
    first_moves = result["quick_wins"][:3] or result["recommendations"][:3]
    eff = ["", L("low"), L("medium"), L("high")]
    dot = " · " if UNICODE else " - "

    # ---- 1. executive summary
    story += [P(t(L("exec_kicker") + ((" \u00b7 " + L("lite_stamp")) if meta.get("lite") else "")), "kicker"),
              P(t(L("exec_title", company=company, level=result["level"]["name"])), "h1"),
              P(t(L("exec_lead", score=f"{result['overall']:.0f}", desc=result["level"]["description"],
                    strong=strongest["name"], ss=f"{strongest['score']:.0f}", weak=weakest["name"],
                    ws=f"{weakest['score']:.0f}")), "lead"), Spacer(1, 8)]
    top = row_of([gauge(result["overall"], result["level"]["name"], 150), radar(dims, fw * 0.66 - 4)], fw)
    top._argW = [fw * 0.34, fw * 0.66] if not (RTL or MIRROR) else [fw * 0.66, fw * 0.34]
    top.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("ALIGN", (0, 0), (-1, -1), "CENTER")]))
    story += [top, Spacer(1, 6)]
    n_gap = len([f for f in result["findings"] if f["dimension"] == weakest["id"]])
    msgs = [
        (L("m_where_t"), L("m_where", level=result["level"]["name"], n=sum(1 for d in dims if d["score"] >= 60),
                           total=len(dims))),
        (L("m_gap_t"), L("m_gap", dim=weakest["name"], score=f"{weakest['score']:.0f}", n=n_gap)),
        (L("m_first_t"), "; ".join(r["title"] for r in first_moves)),
    ]
    story += [row_of([card([P(t(k), "h3"), P(t(v), "cell")], width=fw / 3 - 6) for k, v in msgs], fw), Spacer(1, 8)]
    if council.get("ran") and council.get("sections") and not meta.get("lite"):
        s0 = council["sections"][0]
        story += [card([P(t(L("council_view")), "kicker"), P(t(s0["summary"] or s0["detail"][:600]), "body")],
                       border=TEAL)]
    for n in result.get("notes", []):
        story.append(P(t(n["text"] if isinstance(n, dict) else n), "small"))

    # ---- 2. scorecard
    story += [PageBreak(), P(t(L("sc_kicker")), "kicker"), P(t(L("sc_title")), "h1"),
              P(t(L("sc_lead")), "body"), Spacer(1, 8), bars(dims, fw), Spacer(1, 10)]
    rows = [[P(t(L(k)), "th") for k in ("th_dim", "th_score", "th_level", "th_inplace", "th_gaps")]]
    for dm in dims:
        rows.append([P(t(dm["name"]), "cellb"), P(f"{dm['score']:.0f}", "cell"), P(t(dm["level"]), "cell"),
                     P(str(len([s for s in result["strengths"] if s["dimension"] == dm["id"]])), "cell"),
                     P(str(len([f for f in result["findings"] if f["dimension"] == dm["id"]])), "cell")])
    story.append(grid(rows, [fw * 0.4, fw * 0.12, fw * 0.18, fw * 0.15, fw * 0.15]))

    if meta.get("lite"):                      # summary edition: summary, scorecard, top gaps, benchmark, what the full report adds
        story += _lite_tail(result, fw, meta, ranked)
        doc.build(story)
        return path

    # ---- 3. findings
    story += [PageBreak(), P(t(L("f_kicker")), "kicker"), P(t(L("f_title")), "h1")]
    for dm in dims:
        gaps = [f for f in result["findings"] if f["dimension"] == dm["id"]]
        good = [s for s in result["strengths"] if s["dimension"] == dm["id"]]
        head = (t(f"{dm['name']}{dot}{dm['score']:.0f}/100{dot}{dm['level']}") if RTL else
                f'<font color="{dm["color"]}">●</font> {t(dm["name"])} <font color="#6B7280" size="9">'
                f'{dm["score"]:.0f}/100{t(dot)}{t(dm["level"])}</font>' if UNICODE else
                f'{t(dm["name"])} <font color="#6B7280" size="9">{dm["score"]:.0f}/100 - {t(dm["level"])}</font>')
        block = [P(head, "h2")]
        if gaps:
            block += [P(f"<b>{t(L('gaps'))}</b>", "cellb")] + bullets(
                [f"{g['question']} ({L('not_started') if g['answer'] == 0 else L('ad_hoc')})" for g in gaps])
        if good:
            block += [P(f"<b>{t(L('strengths'))}</b>", "cellb")] + bullets([s["question"] for s in good])
        if not gaps and not good:
            block.append(P(t(L("partial_all")), "cell"))
        story.append(KeepTogether(block))

    # ---- 4. risks
    if result["risks"]:
        story += [Spacer(1, 6)]
        for i, r in enumerate(result["risks"]):
            col = RED if r["severity"] == "high" else AMBER
            sev = L("sev_high") if r["severity"] == "high" else L("sev_medium")
            head = [P(t(L("risks_kicker")), "kicker"), P(t(L("risks_title")), "h1")] if i == 0 else []
            line = (f"<b>{t(sev + dot + r['title'])}</b>" if RTL else
                    f'<font color="{col.hexval()}"><b>{t(sev)}</b></font>  <b>{t(r["title"])}</b>')
            story += [KeepTogether(head + [card([P(line, "body"), P(t(r["detail"]), "cell")], border=col)]), Spacer(1, 5)]

    # ---- 4b. suite: standards coverage, tool landscape, alternatives
    if meta.get("suite"):
        story += _suite_sections(result, fw)

    # ---- 4c. IAIso 5 analysis (all assessments)
    if result.get("iaiso5"):
        story += _iaiso5_section(result["iaiso5"], fw)

    # ---- 4d. 1.4.0 roadmap add-on: AI journey stage, component solution, savings, industry comparison
    if result.get("journey_plan"):
        story += _journey_section(result["journey_plan"], fw, result)

    # ---- 5. roadmap
    story += [PageBreak(), P(t(L("rm_kicker")), "kicker"), P(t(L("rm_title")), "h1"),
              P(t(L("rm_lead")), "body"), Spacer(1, 6), gantt(result["roadmap"], fw), Spacer(1, 8)]
    if result["quick_wins"]:
        story += [card([P(t(L("qw_title")), "kicker")] +
                       bullets([f"{q['title']}: {q['action']}" for q in result["quick_wins"]]), border=GREEN), Spacer(1, 6)]
    for p in result["roadmap"]:
        c = PHASE_COLORS[(p["n"] - 1) % 4]
        title = (t(L("phase", n=p["n"]) + dot + p["name"] + dot + p["window"]) if RTL else
                 f'<font color="{c.hexval()}">{t(L("phase", n=p["n"]))}</font>{t(dot)}{t(p["name"])} '
                 f'<font color="#6B7280" size="9">{t(p["window"])}</font>')
        head = [P(title, "h2"), P(t(p["goal"]), "small")]
        if p["items"]:
            rows = [[P(t(L(k)), "th") for k in ("th_action", "th_what", "th_effort", "th_impact")]]
            for it in p["items"]:
                note = it.get("note") or it.get("deferred_reason") or ""
                if RTL:
                    rows.append([P(f"<b>{t(it['title'])}</b>", "cellb"),
                                 P(t(it["action"] + (f" ({note})" if note else "")), "cell"),
                                 P(t(eff[it["effort"]]), "cell"), P(t(eff[it["impact"]]), "cell")])
                else:
                    rows.append([P(f"<b>{t(it['title'])}</b><br/><font color='#6B7280' size='8'>{t(it['dimension_name'])}</font>", "cell"),
                                 P(t(it["action"]) + (f"<br/><font color='#6B7280' size='8'>{t(note)}</font>" if note else ""), "cell"),
                                 P(t(eff[it["effort"]]), "cell"), P(t(eff[it["impact"]]), "cell")])
            if p.get("overflow"):
                rows.append([P("", "cell"), P(t(L("overflow", n=p["overflow"])), "small"), P("", "cell"), P("", "cell")])
            story += head + [grid(rows, [fw * 0.27, fw * 0.49, fw * 0.12, fw * 0.12])]
        else:
            story += head + [P(t(L("phase_empty")), "cell")]

    # ---- 6. council
    if council.get("ran"):
        where = L("via_lan") if council.get("route") == "lan" else L("via_cloud")
        story += [PageBreak(), P(t(L("c_kicker")), "kicker"), P(t(L("c_title")), "h1"),
                  P(t(L("c_lead", model=council.get("model"), where=where)), "small"), Spacer(1, 4)]
        for sec in council["sections"]:
            title = i18n.bundle(LANG)["content"].get("council_steps", {}).get(sec.get("step", ""), sec["title"])
            blk = [P(t(title), "h2")]
            if sec["summary"]:
                blk.append(P(t(sec["summary"]), "body"))
            if sec["detail"] and sec["detail"] != sec["summary"]:
                blk.append(Spacer(1, 3))
                blk += [P(t(ln), "cell") for ln in sec["detail"].split("\n") if ln.strip()][:14]
            if sec["next_steps"]:
                blk += [P(f"<b>{t(L('next_steps'))}</b>", "cellb")] + bullets(sec["next_steps"])
            story.append(KeepTogether(blk[:4]))
            story += blk[4:]
            for v in sec.get("voices", [])[:3]:
                who = i18n.council_name(LANG, v.get("who") or "")
                story += [Spacer(1, 3), card([P(f"<b>{t(who)}</b>", "cellb"), P(t(v["said"]), "cell")], border=INDIGO)]
        qs = council.get("open_questions") or [i for s in council["sections"] for i in s.get("open_issues", [])]
        if qs:
            story += [P(t(L("c_questions")), "h2")] + bullets(qs[:8])

    # ---- 7. data reviewed
    if files:
        story += [Spacer(1, 6), P(t(L("d_kicker")), "kicker"), P(t(L("d_title")), "h2")]
        rows = [[P(t(L(k)), "th") for k in ("th_file", "th_type", "th_read")]]
        for f in files:
            if "rows" in f:
                what = L("rows_cols", rows=f.get("rows"), cols=len(f.get("columns", [])))
            elif "pages" in f:
                what = L("pages", n=f.get("pages"))
            elif "words" in f:
                what = L("words", n=f.get("words"))
            else:
                what = ", ".join(f"{s['sheet']} ({L('rows_cols', rows=s['rows'], cols=len(s['columns']))})"
                                 for s in f.get("sheets", [])) or f.get("note", "")
            if f.get("redactions"):
                what += "; " + L("redacted", n=f["redactions"])
            rows.append([P(t(f["name"]), "cell"), P(t(f["type"]), "cell"), P(t(what), "cell")])
        story.append(grid(rows, [fw * 0.38, fw * 0.12, fw * 0.5]))

    # ---- 8. KPIs + next steps
    call = meta.get("call") or {}
    story += [PageBreak(), P(t(L("n_kicker")), "kicker"), P(t(L("n_title")), "h1"),
              P(f"<b>{t(L('kpis_title'))}</b>", "cellb")]
    story += bullets([f"{k['dimension']}: {k['kpi']}" for k in result["kpis"]])
    if call.get("display"):
        story += [Spacer(1, 10), card([P(t(L("call_kicker")), "kicker"), P(f"<b>{t(call['display'])}</b>", "lead"),
                                       P(t(L("call_body", minutes=call.get("minutes", 45), org=meta.get("organizer", ""))), "body")]
                                      + ([P(t(L("join", url=call["url"])), "cell")] if call.get("url") else []), border=TEAL)]

    # ---- 9. appendix / provenance
    story += [Spacer(1, 14), P(t(L("a_kicker")), "kicker"), P(t(L("a_title")), "h2"), P(t(L("a_method")), "cell"),
              Spacer(1, 4)]
    rows = [[P(t(L("th_item")), "th"), P(t(L("th_value")), "th")]]
    for k, v in (meta.get("provenance") or {}).items():
        rows.append([P(t(L(k) if k.startswith("prov_") else k), "cell"), P(t(v), "cell")])
    story.append(grid(rows, [fw * 0.3, fw * 0.7]))
    if meta.get("suite"):
        if result.get("hidden"):
            story += [P(t(L("sx_skipped_title")), "h3")] + bullets(
                [f"{h['text']} ({h.get('reason_text') or h['reason']})" for h in result["hidden"]][:12])
        if result.get("followups"):
            fo = _sl10n.bundle(LANG)["options"]["fu_options"]
            story += [P(t(L("sx_fu_title")), "h3")] + bullets(
                [f"{f['text']} {', '.join(fo.get(x, x) for x in (f['answer'] if isinstance(f['answer'], list) else [f['answer']]))}"
                 for f in result["followups"]])
        story += [Spacer(1, 8), card([P(t(L("sx_disclaimer")), "small")]
                                     + ([P(t(L("sx_recs_en")), "small")] if result.get("recs_lang", "en") != LANG else []),
                                     border=AMBER)]
    doc.build(story)
    return path


ST_COL = {"gap": "#EF4444", "partial": "#F59E0B", "in place": "#22C55E", "n/a": "#6B7280"}


def _suite_sections(result: dict, fw: float) -> list:
    out = [PageBreak(), P(t(L("sx_std_kicker").upper()), "kicker"), P(t(L("sx_std_title")), "h1"), P(t(L("sx_std_lead")), "body"),
           Spacer(1, 6)]
    rows = [[P(t(L(k)), "th") for k in ("sx_th_standard", "sx_th_gaps_n", "sx_th_partial_n", "sx_th_inplace_n")]]
    for st in result["standards"]:
        if st["controls"]:
            rows.append([P(t(st["name"]), "cellb"), P(str(st["gaps"]), "cell"), P(str(st["partial"]), "cell"),
                         P(str(st["in_place"]), "cell")])
    out.append(grid(rows, [fw * 0.55, fw * 0.15, fw * 0.15, fw * 0.15]))
    rows = [[P(t(L(k)), "th") for k in ("sx_th_control", "sx_th_standard", "sx_th_status")]]
    seen = set()
    for st in result["standards"]:
        for c in st["controls"]:
            if c["control"] in seen:
                continue
            seen.add(c["control"])
            lab = L("sx_st_" + c["status"])
            cell = t(lab) if (RTL or not UNICODE) else f'<font color="{ST_COL[c["status"]]}">●</font> {t(lab)}'
            rows.append([P(t(f"{c['clause']} - {c['title']}"), "cell"), P(t(st["standard"]), "cell"), P(cell, "cell")])
    out += [Spacer(1, 8), grid(rows, [fw * 0.62, fw * 0.16, fw * 0.22])]
    tools = result.get("tools") or []
    if tools:
        out += [PageBreak(), P(t(L("sx_tools_kicker").upper()), "kicker"), P(t(L("sx_tools_title")), "h1")]
        rows = [[P(t(L(k)), "th") for k in ("sx_th_tool", "sx_th_category", "sx_th_jurisdiction", "sx_th_note")]]
        for x in tools:
            if x.get("custom"):
                rows.append([P(t(x["name"]), "cell"), P(t(L("sx_typed")), "cell"), P("", "cell"), P("", "cell")])
                continue
            note = []
            if x.get("fit") == "above_size":
                note.append(_sl10n.ui(LANG)["above_size"])
            if not x.get("cost_ok", True):
                note.append(_sl10n.ui(LANG)["cost_flag"])
            rows.append([P(t(x["name"]), "cell"), P(t(x["category"]), "cell"), P(t(L("sx_j_" + x["jurisdiction"])), "cell"),
                         P(t("; ".join(note)), "small")])
        out.append(grid(rows, [fw * 0.34, fw * 0.22, fw * 0.2, fw * 0.24]))
    alts = result.get("alternatives") or []
    if alts:
        out += [Spacer(1, 6), P(t(L("sx_alt_title")), "h2"), P(t(L("sx_alt_lead")), "small")]
        rows = [[P(t(L("sx_th_tool")), "th"), P(t(L("sx_alt_title")), "th")]]
        for a in alts:
            opts = ", ".join(f"{o['name']} ({L('sx_j_' + o['jurisdiction'])})" for o in a["options"])
            rows.append([P(t(a["for"]), "cell"), P(t(opts), "cell")])
        out.append(grid(rows, [fw * 0.34, fw * 0.66]))
    return out


I5_COL = {"in_place": "#22C55E", "partial": "#F59E0B", "gap": "#EF4444", "not_covered": "#9CA3AF",
          "not_applicable": "#9CA3AF"}


def _meter(score, status, width=70, height=7) -> Drawing:
    d = Drawing(width, height + 4)
    d.add(Rect(0, 2, width, height, fillColor=LINE, strokeColor=None, rx=height / 2, ry=height / 2))
    if score:
        w = max(height, width * min(score, 100) / 100)
        x = width - w if RTL else 0
        d.add(Rect(x, 2, w, height, fillColor=colors.HexColor(I5_COL[status]), strokeColor=None,
                   rx=height / 2, ry=height / 2))
    return d


def _status_cell(x) -> str:
    lab = x["status_label"]
    return t(lab) if (RTL or not UNICODE) else f'<font color="{I5_COL[x["status"]]}">●</font> {t(lab)}'


def _iaiso5_section(raw: dict, fw: float) -> list:
    """IAIso Framework v5.0: seven containment layers + five core invariants, from iaiso5.localise."""
    from .suite import iaiso5 as _i5
    d = _i5.localise(LANG, raw)
    lb = d["labels"]
    out = [PageBreak(), P(t(lb["kicker"].upper()), "kicker"), P(t(lb["title"]), "h1"), P(t(lb["lead"]), "body"),
           Spacer(1, 6)]
    ov = "–" if d["overall"] is None else f"{d['overall']:.0f}/100"
    head = [P(t(lb["overall"]), "kicker"),
            P(t(f"{ov}  ·  {d['overall_label']}") if UNICODE else t(f"{ov} - {d['overall_label']}"), "h2")]
    out += [card(head, border=colors.HexColor(I5_COL[d["overall_status"]])), Spacer(1, 8)]
    mw = fw * 0.15
    rows = [[P(t(lb[k]), "th") for k in ("layer", "status", "score", "weakest")]]
    for x in d["layers"]:
        num = "" if x["score"] is None else f"{x['score']:.0f}"
        sc = ([P(num, "cell"), _meter(x["score"], x["status"], mw - 12), P(t(f"{lb['basis']}: {x['n']}"), "small")]
              if x["score"] is not None else [P("–", "cell")])
        rows.append([[P(t(f"{x['id']}  {x['name']}"), "cellb"), P(t(x["desc"]), "small")],
                     P(_status_cell(x), "cell"), sc,
                     P(t(x["weakest_text"] or x["note"]), "small")])
    out.append(grid(rows, [fw * 0.36, fw * 0.15, mw, fw - fw * 0.51 - mw]))
    out.append(Spacer(1, 10))
    rows = [[P(t(lb[k]), "th") for k in ("layer", "status", "score", "weakest")]]
    rows[0][0] = P(t(lb["inv_title"]), "th")
    for x in d["invariants"]:
        sc = ([P(f"{x['score']:.0f}", "cell"), _meter(x["score"], x["status"], mw - 12), P(t(f"{lb['basis']}: {x['n']}"), "small")]
              if x["score"] is not None else [P("–", "cell")])
        rows.append([[P(t(x["name"]), "cellb"), P(t(x["desc"]), "small")], P(_status_cell(x), "cell"), sc,
                     P(t(x["weakest_text"] or x["note"]), "small")])
    out.append(KeepTogether([grid(rows, [fw * 0.36, fw * 0.15, mw, fw - fw * 0.51 - mw])]))
    out += [Spacer(1, 8), P(t(lb["disclaimer"]), "small")]
    return out


def _journey_section(raw: dict, fw: float, result: dict | None = None) -> list:
    """AI journey stage + engagement track, component solution by phase, SaaS savings and the industry comparison."""
    from .rma import l10n as _rl
    d = _rl.localise(LANG, raw, _rl.titles_from(result))
    if not d:
        return []
    lb, j, sol, sv, bench = d["labels"], d["journey"], d["solution"], d["savings"], d["benchmark"]
    dot = "  ·  " if UNICODE else " - "
    out = [PageBreak(), P(t(lb["kicker"].upper()), "kicker"), P(t(lb["title"]), "h1")]
    head = [P(t(lb["stage"]), "kicker"), P(t(f"S{j['stage']}{dot}{j['stage_name']}"), "h2"),
            P(t(f"{lb['track']}: {j['track_label']}"), "cellb"), P(t(j["track_lead"]), "body")]
    if j.get("disagreement_text"):
        head.append(P(t(j["disagreement_text"]), "cell"))
    out += [card(head, border=AMBER if j.get("disagreement") else GREEN), Spacer(1, 6), P(t(lb["rule"]), "small"), Spacer(1, 6)]
    rows = [[P(t(lb[k]), "th") for k in ("stage", "criteria", "c_needed", "c_yours", "c_met")]]
    for c in j["criteria"]:
        need = (lb["yes"] if c["threshold"] else lb["no"]) if isinstance(c["threshold"], bool) else (f"\u2265 {c['threshold']}" if UNICODE else f">= {c['threshold']}")
        got = "–" if c["value"] is None else ((lb["yes"] if c["value"] else lb["no"]) if isinstance(c["value"], bool) else f"{c['value']:g}")
        rows.append([P(t(f"S{c['stage']}"), "cell"), P(t(c["label"]), "cell"), P(t(need), "cell"), P(t(got), "cell"),
                     P(t(lb["yes"] if c["met"] else lb["no"]), "cellb" if c["met"] else "cell")])
    out += [KeepTogether([P(t(lb["criteria"]), "h2"), grid(rows, [fw * 0.1, fw * 0.45, fw * 0.15, fw * 0.15, fw * 0.15])]), Spacer(1, 8)]
    out += [KeepTogether([P(t(lb["deliverables"]), "h2")] + bullets([t(x) for x in d["deliverable_labels"]])), Spacer(1, 8)]
    if sol.get("modules"):
        block = [P(t(lb["sol_title"]), "h2"), P(t(lb["sol_lead"]), "body"), P(t(sol["mode_text"]), "cell")]
        rows = [[P("", "th"), P(t(lb["sol_title"]), "th"), P(t(lb["addresses"]), "th")]]
        for m in sol["modules"]:
            rows.append([P(t(sol["phase_labels"][str(m["phase"])]), "cell"), [P(t(m["name"]), "cellb"), P(t(m["description"]), "small")],
                         P(t("; ".join(m["addresses"][:4])), "small")])
        block += [grid(rows, [fw * 0.16, fw * 0.5, fw * 0.34]), P(t(lb["draft_note"]), "small")]
        out += block + [Spacer(1, 8)]
    if sv:
        block = [P(t(lb["sav_title"]), "h2")]
        if sv.get("lines"):
            rows = [[P(t(lb[k]), "th") for k in ("sav_tool", "sav_basis", "sav_current", "sav_by", "sav_source")]]
            for ln in sv["lines"]:
                rows.append([P(t(f"{ln['product']} {ln['plan']}"), "cell"), P(t(f"{ln['basis_label']} ({ln['quantity']})"), "small"),
                             P(t(f"{ln['current_annual']:,.0f} {ln['currency']}"), "cell"), P(t(", ".join(ln["replaced_by"])), "small"),
                             P(t(f"{ln['checked']}"), "small")])
            block.append(grid(rows, [fw * 0.26, fw * 0.2, fw * 0.18, fw * 0.2, fw * 0.16]))
        if sv.get("status") == "ok":
            block.append(card([P(t(f"{lb['sav_total_now']}: {sv['current_total']:,.0f} {sv['currency']}{dot}{lb['sav_total_new']}: "
                                   f"{sv['new_total']:,.0f} {sv['currency']}"), "cell"),
                               P(t(f"{lb['sav_saving']}: {sv['annual_saving']:,.0f} {sv['currency']}{dot}{lb['sav_3y']}: "
                                   f"{sv['three_year_saving']:,.0f} {sv['currency']}"), "h2")], border=GREEN))
        elif sv.get("status_text"):
            block.append(P(t(sv["status_text"]), "cell"))
        block.append(P(t(sv["assumption_text"]), "small"))
        out += [KeepTogether(block), Spacer(1, 8)]
    block = [P(t(lb["bench_title"]), "h2"), P(t(bench["text"]), "cell")]
    if bench.get("available"):
        rows = [[P(t(x), "th") for x in ("", lb["bench_you"], lb["bench_peer"])]]
        rows += [[P(t(r["dimension"]), "cell"), P(t("–" if r["score"] is None else f"{r['score']:.0f}"), "cell"),
                  P(t("–" if r["benchmark"] is None else f"{r['benchmark']:.0f}"), "cell")] for r in bench["rows"]]
        block.append(grid(rows, [fw * 0.5, fw * 0.25, fw * 0.25]))
    out.append(KeepTogether(block))
    return out



def _lite_tail(result: dict, fw: float, meta: dict, ranked: list) -> list:
    """The part of the summary edition after the scorecard: three biggest gaps, the industry comparison only where a real
    benchmark exists, and what the full report adds. No roadmap, standards, tools or council text."""
    dims = {d["id"]: d for d in result["dimensions"]}
    rank = {d["id"]: i for i, d in enumerate(ranked)}
    fs = sorted(result.get("findings", []), key=lambda f: (rank.get(f["dimension"], 99), f.get("answer", 0)))[:3]
    out = []
    if fs:
        out += [Spacer(1, 12), P(t(L("lite_top_kicker")), "kicker"), P(t(L("lite_top_title")), "h1"), P(t(L("lite_top_lead")), "body")]
        for f in fs:
            nm = (dims.get(f["dimension"]) or {}).get("name", "")
            out += [card([P(f"<b>{t(f['question'])}</b>", "body"), P(t(nm), "small")], border=AMBER), Spacer(1, 5)]
    jp = result.get("journey_plan")
    if jp:
        from .rma import l10n as _rl
        d = _rl.localise(LANG, jp, _rl.titles_from(result))
        if d:
            lb, bench = d["labels"], d["benchmark"]
            block = [P(t(lb["bench_title"]), "h2"), P(t(bench["text"]), "cell")]
            if bench.get("available"):
                rows = [[P(t(x), "th") for x in ("", lb["bench_you"], lb["bench_peer"])]]
                rows += [[P(t(r["dimension"]), "cell"), P(t("-" if r["score"] is None else f"{r['score']:.0f}"), "cell"),
                          P(t("-" if r["benchmark"] is None else f"{r['benchmark']:.0f}"), "cell")] for r in bench["rows"]]
                block.append(grid(rows, [fw * 0.5, fw * 0.25, fw * 0.25]))
            out += [Spacer(1, 8), KeepTogether(block)]
    inc = [L(f"lite_inc_{i}") for i in range(1, 6)]
    call = meta.get("call") or {}
    card_items = [P(t(L("lite_unlock_kicker")), "kicker"), P(t(L("lite_unlock_title")), "h2"), P(t(L("lite_unlock_body")), "body")] + bullets(inc)
    if call.get("display"):
        card_items += [Spacer(1, 4), P(f"<b>{t(call['display'])}</b>", "cellb")]
    out += [Spacer(1, 14), KeepTogether([card(card_items, border=TEAL)])]
    return out


_set_lang("en")
