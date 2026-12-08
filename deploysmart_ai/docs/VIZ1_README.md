# ds_viz1: summary report, readiness gravity well, incident stress test

## What changes for the visitor
* At the end they download a **summary report** (4 pages: summary, scorecard, three biggest gaps, industry comparison only if real data exists, and a "what the full report adds" card). The full PDF is **held**.
* The results page gets **"Your position"**: a gravity-well animation. Centre = ready. Each coloured dot is one area, distance from the centre = how far it is from ready; the large ring is the visitor. Dashed ring = the 75 "Leading" boundary. A slider shows "what if I lifted my weakest area" (illustrative, moves only that dot). Pause button, still frame under reduced motion, and a table with the same numbers.
* The **Business Risk Starter** result also gets the **incident stress test** (chaos-range style playback): five incidents (leaver keeps access, phishing click, lost laptop, ransomware at 2am, supplier breach) are replayed against the owners the visitor named. Weakest owner decides: nobody/vague = breaks, one person = slow, named + deputy = holds. Play, pause, next incident, start again, click an incident; outcome strip and a table.

## Industry and competition data: nothing is invented
The well draws a peer marker per area, and the PDF prints a comparison table, **only** when `journey_plan.benchmark.available` is true. That needs entries in `engine/rma/data/benchmarks.json` with a named source, a date and n >= 5. Until then both show the existing honest note ("No benchmark for your sector and size yet..."). No competitor data exists in the code base and none was added.

## Releasing the full report
* `DS_FULL_REPORT=held` (default) or `public` (previous behaviour: everyone gets the full PDF).
* Held: `GET /api/assessments/{id}/report.pdf?t=` and the e-mail attachment are the summary. Release one assessment: `POST /api/admin/assessments/{id}/release-full` with `X-Admin-Token` (add `?release=false` to take it back). Then the same button serves the full report, and the admin "send" re-mails with the full PDF.
* `GET /api/assessments/{id}/report-lite.pdf?t=` always returns the summary.
* The **integration API is unchanged** (`/api/integration/assessments/{id}/report.pdf` serves the full PDF), so the Smart Enterprise poller still receives the full report. Decide whether it should keep delivering it automatically (see the hand-over note).
* Assessments created before this pack have no summary PDF and keep serving their full report (they were already e-mailed in full).

## Files
New: `engine/reportgate.py`, `engine/static/viz.js`, `engine/static/viz.css`, `engine/tests/test_viz.py`, `engine/tests/browser/run_viz_ui.py`. Patched (anchored, idempotent): report.py, pipeline.py, mailer.py, config.py, store.py (2 new columns), app.py, index.html, app.js, suite.js, test_engine.py (tests run with `DS_FULL_REPORT=public`). Strings: 65 new keys merged into all 7 `engine/i18n/*.json` (machine translations, needs native review).

## Also fixed
A results link opened directly (e.g. from the e-mail) showed raw keys such as `STD_KICKER` in the standards block, because the suite text had not loaded yet. It now renders after loading.

## Install
`Unblock-File` the script, then `Install-VizPack.ps1 -Target <folder that contains engine\> [-Dry]`. Dry run first. Backups go to `.viz1_backup`. Works on a tree with or without ds_risk1/ds_brand1 (the stress test only appears for the risk assessment).
Tests: `python -m pytest engine/tests/test_viz.py -q`; browser: `BASE=http://127.0.0.1:8097 python engine/tests/browser/run_viz_ui.py` (server started with default settings).
