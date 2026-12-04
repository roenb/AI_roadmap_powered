"""Build docs/DeploySmart-Launch-Readiness-and-Roadmap.pdf from the verified launch checks below.

    python -m docs.build_platform_report   (from the repo root, with the stack venv)

Every PASS below was demonstrated in this build session (tests, runs, builds); every OPEN item says what closes it.
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.platypus import KeepTogether, NextPageTemplate, PageBreak, Spacer

from engine import report as R

OUT = Path(__file__).resolve().parent / "DeploySmart-Launch-Readiness-and-Roadmap.pdf"

CHECKS = [
    # area, check, status, evidence / what closes it
    ("Customer journey", "Story landing, 24-question wizard, live progress, results page", "PASS",
     "Screens verified in a headless browser in EN, AR (right-to-left), ZH, DE, FR (mobile), ES; no JavaScript errors."),
    ("Customer journey", "Seven languages across UI, questionnaire, live feed, PDF, email, invite", "PASS",
     "en, de, fr, es, vi, zh, ar: 451/451 strings each; placeholder consistency tested; Arabic shaped and set right-to-left in the PDF."),
    ("Analysis", "Deterministic scoring, findings, risks, 18-month roadmap", "PASS",
     "Unit tests for bounds, clamping, sector weighting, residency rules; identical numbers in every language."),
    ("Analysis", "Private LAN model through a governed sprint council", "PASS",
     "Engine routed to an OpenAI-compatible LAN endpoint; council quality full, 18 calls, IAIso governance, hash-chained log verified."),
    ("Analysis", "Customer data-residency gate (on-premises only never goes to cloud)", "PASS",
     "sf-smartroute trust gate; test proves on-prem customers fall back to rule-based analysis, never cloud."),
    ("Analysis", "Cloud fallback and rule-based fallback", "PASS",
     "Routing tests: LAN down -> cloud (if allowed and keyed) -> rule-based; the report always ships."),
    ("Analysis", "Secret and personal-data redaction of uploads", "PASS",
     "atlasforge.scrub on every excerpt before any prompt or file; tested with planted keys and emails."),
    ("Delivery", "Branded PDF report", "PASS", "Rendered and inspected in all seven languages (9-10 pages)."),
    ("Delivery", "Email with PDF + calendar invite (ICS), SmartGate-scored", "PASS",
     "Delivered through a real SMTP session to a local sink in tests; every message also kept in the outbox."),
    ("Delivery", "Review-call slots, no double booking", "PASS", "Taken slots disappear; a second booking of the same slot is refused (409)."),
    ("Security", "Per-report access tokens, admin token, upload limits and type allow-list", "PASS",
     "Tests: wrong token 404, admin 401, executables refused, size and count limits."),
    ("Operations", "Admin console: model health, routing, resend, approve, re-run, cost", "PASS",
     "Cost per report via sf-smartllmcost (local GPU amortised vs cloud tokens)."),
    ("Operations", "Automated test suite", "PASS", "21 tests, all passing, about 4 seconds, no network needed."),
    ("Legacy code", "Non-parsing modules and undefined names repaired", "PASS",
     "STAPP-DS-SYNTAX-001 (21 changes), STAPP-DS-IMPORTS-002 (6); ruff E9/F821 clean."),
    ("Legacy code", "Next.js frontend builds", "PASS", "STAPP-DS-FRONTEND-003; next build generates 130 pages."),
    ("Analysis", "Smoke test against your real gpt-oss-20b on the LAN", "OPEN",
     "Not reachable from the build machine. Close: set DS_LAN_BASE_URL, open /admin (model card turns green), run one assessment."),
    ("Delivery", "Production mailbox (SMTP) with SPF/DKIM on your domain", "OPEN",
     "Close: DS_SMTP_* in engine/.env, then send a test via /admin -> Resend."),
    ("Operations", "HTTPS and a public URL for customers", "OPEN", "Close: put the engine behind Caddy (already in the repo) or your reverse proxy; set DS_PUBLIC_URL."),
    ("Operations", "Backups of the data directory", "OPEN", "Close: nightly copy of DS_DATA_DIR (SQLite + PDFs + audit logs)."),
    ("Compliance", "Privacy notice / data-processing terms (GDPR) linked from the consent box", "OPEN",
     "Close: publish the notice; the consent text already names the purpose."),
    ("Customer journey", "Native-speaker review of the six translations", "OPEN",
     "Translations were written in this session; have one native reader per language check the questionnaire and email."),
    ("Legacy code", "ai_pod / gateway services start cleanly", "OPEN",
     "Not in the launch path. About 40 imports point at modules that do not exist (20 files); ai_pod/app/main.py cannot start."),
]

FINDINGS = [
    ("High", "Credentials in the repository",
     "sonarqube_admin_password.txt is committed; docker-compose.yml sets DATABASE_URL and POSTGRES_PASSWORD with the literal value 'password'.",
     "Remove the file, rotate the SonarQube admin password, move DB credentials to an untracked .env, purge from history."),
    ("High", "Customer databases in source control",
     "ai_pod/sqlite.db and gateway/data/gateway.db are committed, along with compiled __pycache__ files.",
     "Delete from the repo, add to .gitignore, treat any real data in them as exposed."),
    ("High", "Legacy analysis service cannot start",
     "ai_pod/app/main.py imports .database and .services.linkedin_service, which do not exist; about 40 unresolved imports in 20 files.",
     "Keep it out of the launch path (the engine replaces it); decide per module: port into engine/ or delete."),
    ("Medium", "Two parallel frontends",
     "A Next.js app at the repo root (src/, package.json) and another in frontend/ with overlapping components (two ReadinessWizard files).",
     "Pick one for marketing pages; the readiness journey lives in engine/static (no build step)."),
    ("Medium", "Claims in LAUNCH_GUIDE.md are not supported by the code",
     "'100% feature complete', AWS EKS/Athena/KEDA production stack: the services those claims describe do not run as shipped.",
     "Do not show LAUNCH_GUIDE.md to partners; use LAUNCH.md (this release) instead."),
    ("Medium", "Broken frontend test file",
     "frontend/src/hooks/__tests__/useFeatureAccess.test.ts contains JSX in a .ts file (73 TypeScript syntax errors).",
     "Rename to .tsx or rewrite the test; it does not affect the build."),
    ("Low", "Dead imports and backup files",
     "139 unused imports; *.BAK and *-orig files under frontend/src/pages.", "Clean up in one pass with ruff --fix and a file sweep."),
    ("Info", "IAIso escalation does fire",
     "A long governed council on a large brief peaked at pressure 0.94 (threshold 0.85) and was throttled; the runbook listed escalation as never exercised.",
     "Keep DS_COUNCIL_MAX_CALLS; add an escalation drill to the nightly checks."),
]

ROADMAP = [
    ("Tonight - partner demo", "Done", [
        "Readiness engine with LAN/cloud/rule-based routing, governed council, PDF, email + invite, 7 languages",
        "Three governed STAPPs on the legacy code; frontend builds",
        "Demo script and launch guide (LAUNCH.md)"]),
    ("Week 1 - first real customers", "Days 1-7", [
        "Point DS_LAN_BASE_URL at the gpt-oss server; run 5 internal assessments in different languages; check timings",
        "Production SMTP with SPF/DKIM; send mode 'review' for the first 20 reports",
        "HTTPS behind Caddy; DS_PUBLIC_URL; nightly data backups",
        "Remove committed secrets and databases; rotate the SonarQube password",
        "Native-speaker review of de/fr/es/vi/zh/ar; privacy notice linked from the consent box"]),
    ("Weeks 2-4 - pipeline", "Days 8-30", [
        "Calendar integration (Microsoft Bookings / Google Calendar) so slots reflect real availability",
        "CRM sync of each assessment (the legacy SuiteCRM code is a starting point)",
        "Data-pull connectors for customer systems (inventory exports, SharePoint, Jira) into the upload step",
        "Branded PDF variants per partner; reviewer notes added to the PDF before sending"]),
    ("Months 2-3 - consolidate", "Days 31-90", [
        "Retire or port ai_pod and gateway modules into engine/; one frontend",
        "Single sign-on for the admin console; per-partner tenants",
        "Run every model-quality change through the council review tool and the test suite (CI)",
        "Benchmark gpt-oss-20b vs larger LAN models on 30 anonymised assessments; choose by quality and cost"]),
]

DEMO = [
    ("Open the story page", "Show the language switcher (try Arabic: the whole page mirrors) and the private-data chapter."),
    ("Run an assessment live", "About 3 minutes: company profile, choose 'On-premises only', answer a few questions, drop the sample CSV, book a slot."),
    ("Watch the analysis", "The live feed shows redaction, scoring, the trust gate choosing your LAN model, and the council advisers lighting up."),
    ("Results and PDF", "Animated score and radar, quick wins, roadmap; download the PDF in the customer's language."),
    ("The inbox", "Open the email (or the .eml in data/outbox): PDF attached and the calendar invite ready to accept."),
    ("Admin console", "/admin: model health (LAN green), route per customer, cost per report, resend or approve."),
]


def build() -> Path:
    R._set_lang("en")
    base_L = R.L
    R.L = lambda k, **kw: f"Launch readiness and roadmap · {kw.get('company', '')}" if k == "header" else base_L(k, **kw)
    passed = sum(1 for c in CHECKS if c[2] == "PASS")
    score = round(passed / len(CHECKS) * 100)
    meta = {"title": "Launch readiness and roadmap - DeploySmart AI", "brand": "DeploySmart AI", "tagline": "Platform launch readiness",
            "company": "DeploySmart AI platform", "contact": "founders and launch partners",
            "date": datetime.now().strftime("%d %B %Y"), "score": score, "level": f"{passed}/{len(CHECKS)} checks",
            "ref": "LAUNCH-01"}

    class Doc(R._Doc):
        def _cover(self, c, doc):
            super()._cover(c, doc)
            c.saveState()                       # replace the customer-report title with the platform title
            c.setFillColor(R.NAVY)
            c.rect(20 * mm, R.H * 0.62 - 50, R.W * 0.6, 95, fill=1, stroke=0)
            c.setFillColor(colors.white)
            c.setFont(R.FONT_B, 32)
            c.drawString(22 * mm, R.H * 0.62, "Launch readiness")
            c.drawString(22 * mm, R.H * 0.62 - 40, "and roadmap")
            c.restoreState()

    doc = Doc(OUT, meta)
    fw = doc.width
    P, t, S = R.P, R.t, R.S
    story = [NextPageTemplate("body"), PageBreak()]

    story += [P("VERDICT", "kicker"), P("Ready for the partner demo. Seven configuration steps from first customers.", "h1"),
              P(t(f"{passed} of {len(CHECKS)} launch-critical checks pass, each demonstrated in this build (tests, runs, builds). "
                  "The open items are configuration on your side (your LAN model, mailbox, HTTPS, backups, privacy notice, "
                  "translation review) plus one legacy service that is not in the launch path."), "lead"), Spacer(1, 8)]
    open_n = len(CHECKS) - passed
    story += [R.row_of([R.card([P("WHAT CUSTOMERS GET", "kicker"), P(t("Questionnaire in 7 languages -> analysis on your private model -> branded PDF -> email with a booked review call."), "cell")], width=fw / 3 - 6),
                        R.card([P("HOW IT IS GOVERNED", "kicker"), P(t("Every model call runs in a sprint council under IAIso governance with a hash-chained log; email sends are SmartGate-scored; data residency is trust-gated."), "cell")], width=fw / 3 - 6),
                        R.card([P(f"{open_n} OPEN ITEMS", "kicker"), P(t("All have a named fix below; none blocks tomorrow's demo."), "cell")], width=fw / 3 - 6)], fw),
              Spacer(1, 10)]
    story += [P("Launch flow", "h2")]
    story += R.bullets(["Customer completes the assessment (website, any of 7 languages) and optionally uploads documents.",
                        "Uploads are redacted; scores, findings and the roadmap are computed deterministically.",
                        "The trust gate picks your LAN model (or cloud if the customer allowed it); a governed advisory council writes the narrative.",
                        "The PDF is built in the customer's language and emailed with a calendar invite for the review call.",
                        "Your team sees every report, its cost and its audit trail in /admin."])

    story += [PageBreak(), P("LAUNCH CHECKS", "kicker"), P("What is proven, and what closes the rest", "h1")]
    rows = [[P("Area", "th"), P("Check", "th"), P("Status", "th"), P("Evidence / how to close", "th")]]
    for area, chk, st, ev in CHECKS:
        col = "#16A34A" if st == "PASS" else "#D97706"
        rows.append([P(t(area), "cell"), P(t(chk), "cellb"), P(f'<font color="{col}"><b>{st}</b></font>', "cell"), P(t(ev), "cell")])
    story.append(R.grid(rows, [fw * 0.15, fw * 0.3, fw * 0.1, fw * 0.45]))

    story += [PageBreak(), P("FINDINGS", "kicker"), P("The existing codebase", "h1"),
              P(t("From linting (ruff), a secrets scan (atlasforge.scrub), import resolution, a TypeScript check and a full Next.js build."), "body"), Spacer(1, 6)]
    for sev, title, what, fix in FINDINGS:
        col = {"High": R.RED, "Medium": R.AMBER, "Low": R.INDIGO, "Info": R.TEAL}[sev]
        story += [KeepTogether([R.card([P(f'<font color="{col.hexval()}"><b>{sev.upper()}</b></font>  <b>{t(title)}</b>', "body"),
                                        P(t(what), "cell"), P(f"<b>Fix:</b> {t(fix)}", "cell")], border=col)]), Spacer(1, 5)]

    story += [PageBreak(), P("ROADMAP", "kicker"), P("From demo to scale", "h1")]
    for i, (name, window, items) in enumerate(ROADMAP):
        c = R.PHASE_COLORS[i % 4]
        story += [KeepTogether([P(f'<font color="{c.hexval()}">{t(name)}</font> <font color="#6B7280" size="9">{t(window)}</font>', "h2")]
                               + R.bullets(items))]

    story += [PageBreak(), P("TOMORROW", "kicker"), P("Partner demo script (about 12 minutes)", "h1")]
    rows = [[P("#", "th"), P("Step", "th"), P("What to show", "th")]]
    for i, (step, what) in enumerate(DEMO, 1):
        rows.append([P(str(i), "cell"), P(t(step), "cellb"), P(t(what), "cell")])
    story += [R.grid(rows, [fw * 0.06, fw * 0.28, fw * 0.66]), Spacer(1, 10),
              R.card([P("BEFORE THE MEETING (10 MINUTES)", "kicker")] + R.bullets([
                  "Start the engine: ./run_engine.sh (or .\\run_engine.ps1), with DS_LAN_BASE_URL pointing at the gpt-oss server.",
                  "Open /admin with the token from engine/data/admin_token.txt and check the LAN model card is green.",
                  "Run one assessment end to end so the model is warm; keep its PDF open as a fallback.",
                  "If the LAN model is unreachable the demo still works: reports use the rule-based analysis and say so."]), border=R.TEAL)]

    story += [Spacer(1, 12), P("APPENDIX", "kicker"), P("Governance evidence", "h2")]
    story += R.bullets(["STAPP ledger (stapps/ledger.jsonl): 3 entries, hash chain verified by stappkit ledger verify.",
                        "SmartGate audit (stapps/_audit/smartgate_audit.jsonl): one scored decision per file write.",
                        "IAIso audit (stapps/_audit/iaiso_audit.jsonl) for the governed applies.",
                        "Each customer report records model, council run id, IAIso peak pressure, audit-chain status and cost in its appendix."])
    try:
        doc.build(story)
    finally:
        R.L = base_L
    return OUT


if __name__ == "__main__":
    print(build())
