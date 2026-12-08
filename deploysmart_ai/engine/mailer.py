"""Customer email: report PDF + calendar invite for the review call.

Every send is scored by sf-smartgate first (message_send to an external address) and recorded in its
tamper-evident audit log. Every message is also written to data/outbox/*.eml, so nothing is lost when SMTP is
not configured or fails - you can resend from the admin page.
"""
from __future__ import annotations

import smtplib
import ssl
import uuid
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from email.utils import formataddr, make_msgid, parseaddr
from html import escape
from pathlib import Path
from zoneinfo import ZoneInfo

from . import i18n
from .config import Settings

_gate = None


def gate(s: Settings):
    global _gate
    if _gate is None:
        from sf_smartgate import AuditLog, Gate
        _gate = Gate(audit=AuditLog(str(s.data_dir / "logs" / "smartgate_audit.jsonl")))
    return _gate


# ----------------------------------------------------------------------------------------- slots
def available_slots(s: Settings, taken: set[str] | None = None) -> list[dict]:
    taken = taken or set()
    try:
        tz = ZoneInfo(s.call_tz)
    except Exception:  # noqa: BLE001
        tz = timezone.utc
    now = datetime.now(tz)
    earliest = now + timedelta(hours=s.call_lead_hours)
    out = []
    day = now.date()
    while len({o["date"] for o in out}) < s.call_days_ahead and (day - now.date()).days < 30:
        day += timedelta(days=1)
        if day.weekday() >= 5:
            continue
        for hm in s.call_hours.split(","):
            try:
                hh, mm = (int(x) for x in hm.strip().split(":"))
            except ValueError:
                continue
            start = datetime(day.year, day.month, day.day, hh, mm, tzinfo=tz)
            if start < earliest:
                continue
            iso = start.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            if iso in taken:
                continue
            out.append({"start_utc": iso, "date": day.isoformat(), "label": start.strftime("%a %d %b, %H:%M"),
                        "tz": s.call_tz})
    return out


def describe_slot(s: Settings, start_utc: str, recipient_tz: str = "", lang: str = "en") -> str:
    dt = datetime.strptime(start_utc, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    out = []
    for tzname in dict.fromkeys([recipient_tz, s.call_tz]):
        if not tzname:
            continue
        try:
            local = dt.astimezone(ZoneInfo(tzname))
            out.append(i18n.fmt_dt(lang, local) + f" ({tzname})")
        except Exception:  # noqa: BLE001
            continue
    return " / ".join(out) or dt.strftime("%A %d %B %Y, %H:%M UTC")


# ----------------------------------------------------------------------------------------- ICS
def _ics_text(v: str) -> str:
    return v.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


MAIL_THEMES = {
    "deploysmart": {"page": "#F3F6FA", "head": "#0B1B34", "kicker": "#14B8A6", "headsub": "#CBD5E1", "accent": "#14B8A6",
                    "accent_ink": "#FFFFFF", "soft": "#F3F6FA", "callbg": "#F0FDFA", "ink": "#1F2937", "muted": "#6B7280"},
    "jv": {"page": "#F6EFE3", "head": "#3B2F22", "kicker": "#E8D3A9", "headsub": "#E4D8C4", "accent": "#0F766E",
           "accent_ink": "#FFFFFF", "soft": "#F6EFE3", "callbg": "#EFE4D2", "ink": "#2A241C", "muted": "#6E6250"},
    "st": {"page": "#F7F4EF", "head": "#1F2433", "kicker": "#FF9AA3", "headsub": "#D6D0C4", "accent": "#2563EB",
           "accent_ink": "#FFFFFF", "soft": "#F7F4EF", "callbg": "#E7EEFE", "ink": "#1F2433", "muted": "#5F6472"},
    "ta": {"page": "#F7F4EF", "head": "#1F2433", "kicker": "#E39A6E", "headsub": "#D6D0C4", "accent": "#A5562A",
           "accent_ink": "#FFFFFF", "soft": "#F7F4EF", "callbg": "#F6E3D6", "ink": "#1F2433", "muted": "#5F6472"},
    "tb": {"page": "#F7F4EF", "head": "#141A1E", "kicker": "#E39A6E", "headsub": "#B7C0CA", "accent": "#A5562A",
           "accent_ink": "#FFFFFF", "soft": "#F7F4EF", "callbg": "#F6E3D6", "ink": "#1F2433", "muted": "#5F6472"},
    "tc": {"page": "#F7F4EF", "head": "#141A1E", "kicker": "#E39A6E", "headsub": "#B7C0CA", "accent": "#CB7443",
           "accent_ink": "#141A1E", "soft": "#F7F4EF", "callbg": "#F6E3D6", "ink": "#1F2433", "muted": "#5F6472"},
}


def _suite_text(lang: str, key: str, title: str, **kw) -> str:
    from .suite import l10n
    return l10n.bundle(lang)["email"][key].format(title=title, **kw)


def build_ics(s: Settings, *, start_utc: str, attendee_name: str, attendee_email: str, company: str,
              uid: str | None = None, lang: str = "en", title: str | None = None) -> str:
    start = datetime.strptime(start_utc, "%Y-%m-%dT%H:%M:%SZ")
    end = start + timedelta(minutes=s.call_minutes)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    f = "%Y%m%dT%H%M%SZ"
    desc = ((_suite_text(lang, "ics_desc", title, company=company) if title else i18n.tr(lang, "email.ics_desc", company=company))
            + (f"\n{i18n.tr(lang, 'report.join', url=s.meeting_url)}" if s.meeting_url else ""))
    lines = [
        "BEGIN:VCALENDAR", "PRODID:-//DeploySmart AI//Readiness//EN", "VERSION:2.0", "CALSCALE:GREGORIAN",
        "METHOD:REQUEST", "BEGIN:VEVENT", f"UID:{uid or uuid.uuid4().hex}@deploysmart.ai", f"DTSTAMP:{stamp}",
        f"DTSTART:{start.strftime(f)}", f"DTEND:{end.strftime(f)}",
        f"SUMMARY:{_ics_text(_suite_text(lang, 'ics_summary', title, company=company) if title else i18n.tr(lang, 'email.ics_summary', company=company))}",
        f"DESCRIPTION:{_ics_text(desc)}",
        f"LOCATION:{_ics_text(s.meeting_url or i18n.tr(lang, 'email.ics_location'))}",
        f"ORGANIZER;CN={_ics_text(s.organizer_name)}:mailto:{s.organizer_email}",
        f"ATTENDEE;CN={_ics_text(attendee_name or attendee_email)};ROLE=REQ-PARTICIPANT;PARTSTAT=NEEDS-ACTION;RSVP=TRUE:mailto:{attendee_email}",
        "STATUS:CONFIRMED", "SEQUENCE:0", "BEGIN:VALARM", "TRIGGER:-PT15M", "ACTION:DISPLAY",
        "DESCRIPTION:AI Readiness review", "END:VALARM", "END:VEVENT", "END:VCALENDAR",
    ]
    return "\r\n".join(lines) + "\r\n"


# ----------------------------------------------------------------------------------------- message
def build_message(s: Settings, *, to_name: str, to_email: str, company: str, score: float, level: str,
                  pdf_path: Path, call_display: str, ics: str | None, quick_wins: list, report_url: str,
                  lang: str = "en", title: str | None = None, file_stem: str | None = None, lite: bool = False) -> EmailMessage:
    base = lambda k, **kw: i18n.tr(lang, f"email.{k}", **kw)  # noqa: E731
    pal = MAIL_THEMES.get(s.theme, MAIL_THEMES["deploysmart"])

    def T(k, **kw):  # assessment-suite reports carry their own title in every customer-facing string
        if lite and k in ("score_line", "attached"):
            return base(k + "_lite", **kw)
        if title and k in ("subject", "thanks", "attached"):
            return _suite_text(lang, k, title, **kw)
        if title and k == "html_title":
            return title
        if file_stem and k == "file":
            return file_stem
        return base(k, **kw)
    rtl = i18n.norm(lang) in i18n.RTL
    msg = EmailMessage()
    msg["Subject"] = T("subject", company=company)
    msg["From"] = s.mail_from
    msg["To"] = formataddr((to_name, to_email)) if to_name else to_email
    if s.mail_bcc:
        msg["Bcc"] = s.mail_bcc
    msg["Message-ID"] = make_msgid(domain="deploysmart.ai")
    msg["Content-Language"] = i18n.norm(lang)
    first = to_name.split()[0] if to_name else ""
    hi = T("hi", name=first) if first else T("hi_noname")
    wins = "\n".join(f"  - {w}" for w in quick_wins[:3])
    text = (f"{hi}\n\n{T('thanks', company=company)}\n\n{T('score_line', score=f'{score:.0f}', level=level)}\n\n"
            + (f"{T('qw_line')}\n{wins}\n\n" if wins else "")
            + (f"{T('call_line', when=call_display)}\n\n" if call_display else "")
            + f"{T('view_online', url=report_url)}\n\n{T('regards')}\n{s.organizer_name}\n")
    win_html = "".join(f"<li style='margin:4px 0'>{escape(w)}</li>" for w in quick_wins[:3])
    d = "rtl" if rtl else "ltr"
    align = "right" if rtl else "left"
    border = "border-right" if rtl else "border-left"
    html = f"""<!doctype html><html lang="{i18n.norm(lang)}" dir="{d}"><body style="margin:0;background:{pal['page']};font-family:Segoe UI,Helvetica,Arial,'PingFang SC','Microsoft YaHei',Tahoma,sans-serif;color:{pal['ink']};direction:{d};text-align:{align}">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr><td align="center" style="padding:28px 12px">
<table role="presentation" width="600" cellpadding="0" cellspacing="0" style="background:#fff;border-radius:14px;overflow:hidden">
<tr><td style="background:{pal['head']};padding:26px 30px;color:#fff;text-align:{align}">
<div style="color:{pal['kicker']};font-size:12px;font-weight:700;letter-spacing:1.5px">{escape(s.display_brand.upper())}</div>
<div style="font-size:24px;font-weight:700;margin-top:8px">{escape(T('html_title'))}</div>
<div style="color:{pal['headsub']};margin-top:4px">{escape(company)}</div></td></tr>
<tr><td style="padding:26px 30px;text-align:{align}">
<p>{escape(hi)}</p><p>{escape(T('attached'))}</p>
<table role="presentation" cellpadding="0" cellspacing="0" style="margin:18px 0;background:{pal['soft']};border-radius:12px;width:100%">
<tr><td style="padding:18px 22px;font-size:40px;font-weight:800;color:{pal['head']};width:110px">{score:.0f}</td>
<td style="padding:18px 0;color:#6B7280">{escape(T('out_of'))}<br><b style="color:{pal['accent']};font-size:16px">{escape(level)}</b></td></tr></table>
{f"<p style='margin-bottom:4px'><b>{escape(T('qw_html'))}</b></p><ul style='padding-{('right' if rtl else 'left')}:20px;margin-top:4px'>{win_html}</ul>" if win_html else ""}
{f"<div style='{border}:4px solid {pal['accent']};padding:10px 14px;background:{pal['callbg']};border-radius:6px;margin:18px 0'><b>{escape(T('call_html'))}</b><br>{escape(call_display)}<br><span style='color:#6B7280;font-size:13px'>{escape(T('invite_att'))}</span></div>" if call_display else ""}
<p><a href="{escape(report_url)}" style="display:inline-block;background:{pal['accent']};color:{pal['accent_ink']};text-decoration:none;padding:11px 20px;border-radius:9px;font-weight:600">{escape(T('view_btn'))}</a></p>
<p style="color:#6B7280;font-size:13px;margin-top:24px">{escape(T('regards'))}<br>{escape(s.organizer_name)}</p>
</td></tr></table></td></tr></table></body></html>"""
    msg.set_content(text)
    msg.add_alternative(html, subtype="html")
    msg.add_attachment(pdf_path.read_bytes(), maintype="application", subtype="pdf",
                       filename=f"{T('file')}{'-Summary' if lite else ''}-{_safe(company)}.pdf")
    if ics:
        msg.add_attachment(ics.encode("utf-8"), maintype="text", subtype="calendar", filename="review-call.ics",
                           params={"method": "REQUEST"})
    return msg


def _safe(name: str) -> str:
    return "".join(c if c.isalnum() else "-" for c in name).strip("-")[:40] or "report"


def deliver(s: Settings, msg: EmailMessage, ref: str, outbox_msg: EmailMessage | None = None) -> dict:
    """Gate, write to outbox, then send over SMTP when configured. outbox_msg: a redacted copy for the outbox file."""
    to = parseaddr(msg["To"])[1]
    decision = gate(s).evaluate({"action_id": f"email-{ref}-{uuid.uuid4().hex[:8]}", "agent_id": "deploysmart-mailer",
                                 "action_type": "message_send", "target": to})
    outbox = s.data_dir / "outbox" / f"{datetime.now().strftime('%Y%m%d-%H%M%S')}-{ref}.eml"
    outbox.write_bytes(bytes(outbox_msg or msg))
    res = {"gate": {k: decision.get(k) for k in ("decision", "score", "level", "reasons")}, "outbox": str(outbox),
           "smtp": "not configured", "sent": False, "to": to}
    if decision.get("decision") == "block":
        res["smtp"] = "blocked by SmartGate"
        return res
    if decision.get("decision") == "prompt":
        res["smtp"] = "held: SmartGate requires a human approval (approve in admin)"
        return res
    if not s.smtp_enabled:
        return res
    try:
        if s.smtp_security == "ssl":
            srv = smtplib.SMTP_SSL(s.smtp_host, s.smtp_port, context=ssl.create_default_context(), timeout=30)
        else:
            srv = smtplib.SMTP(s.smtp_host, s.smtp_port, timeout=30)
            if s.smtp_security == "starttls":
                srv.starttls(context=ssl.create_default_context())
        with srv:
            if s.smtp_user:
                srv.login(s.smtp_user, s.smtp_password)
            srv.send_message(msg)
        res.update(smtp=f"sent via {s.smtp_host}", sent=True)
    except Exception as e:  # noqa: BLE001
        res["smtp"] = f"failed: {type(e).__name__}: {str(e)[:200]}"
    return res
