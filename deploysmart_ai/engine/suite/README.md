# Assessment suite

Four standards-based assessments on one deterministic engine, next to the original AI Readiness assessment:

| id | title | questions | standards (declared = mapped) |
|---|---|---|---|
| security | AI Security Maturity | 17 | OWASP LLM Top 10, MITRE ATLAS, ISO/IEC 27001, 42001, 23894, NIST CSF 2.0, NIST AI RMF, EU AI Act, GDPR, NIS2, DORA |
| sovereignty | Sovereign AI Business Fit | 16 | GDPR, Data Act, Gaia-X, EUCS, DORA, NIS2, ISO/IEC 27001, EU AI Act, Business Model Canvas, OECD |
| governance | AI Governance Maturity | 16 | EU AI Act (AI Omnibus dates), GDPR, ISO/IEC 42001, 23894, 27001, 38507, NIST AI RMF, OECD, NIS2 |
| innovation | Innovation Culture | 15 | ISO 56002, psychological safety, Business Model Canvas, EU AI Act Art. 4, OECD, ISO/IEC 42001 |

## How it adapts (all deterministic)
- **Profile** (once, shared by all assessments): employees -> size band (micro 1-9, small 10-49, medium 50-249,
  large 250-999, enterprise 1000+), industry, region, AI role (none/deployer/provider/both), data residency,
  AI uses (Annex III areas flagged), tools.
- **Plan** (`POST /api/suite/{id}/plan`): which questions show (`show_if`), their wording for the size band
  (`variants.micro`), where "not applicable" is allowed (`na_if`), tool chips per group, up to 3 follow-ups.
  The response carries `plan_hash`; identical inputs give identical plans.
- **Chips**: only tools whose size range includes the company and whose cost tier fits its band. A 5-person
  company is offered DATEV, Lexware, sevDesk, QuickBooks, Odoo..., never SAP S/4HANA. Typing "SAP" still matches
  (alias table) and is flagged "usually used by larger organisations". Unknown text stays a custom entry.
- **Submit**: `POST /api/assessments` with `assessment`, `suite_profile`, `answers`, `followups`; the server
  recomputes the plan and drops hidden, forged or out-of-range answers and non-catalogue tool ids.
- **Report**: scorecard, findings, risks (rules), standards coverage per control, tool landscape with size and
  budget warnings, European/self-hosted alternatives, roadmap, skipped questions, not-legal-advice notice.

## Small model (optional)
`engine/suite/ranker.py` (CPU, onnxruntime) and `engine/static/ranker-worker.js` (browser, transformers.js 3.8.1
vendored, WASM, single thread, in a Web Worker) score chips with one forward pass: the next-token logit of each
option's label letter. Input = enums + catalogue names only; output = a permutation of allowed chips.
Weights live in `engine/static/models/<id>/` with SHA-256 in `manifest.json`, verified before use.

    DS_SUITE_RANKER=off|server|browser|both      (default off)
    python engine/tools/fetch_ranker_model.py smollm2-135m    # ~137 MB q8, browser default
    python engine/tools/fetch_ranker_model.py qwen2.5-0.5b    # ~512 MB q8, CPU default
    python engine/tools/fetch_ranker_model.py llama-3.2-1b    # ~1.24 GB q8, stretch
    python -m engine.suite.ranker [model_dir]                 # re-run the gate

The fetch script runs the gate (NDCG@5 on 32 labelled profiles in `ranker_eval.json`). The model is served only
if it beats the popularity prior (0.7685). The shipped `tiny-qwen2-ranker` is a 1 MB random model for tests; it
scores 0.5189 and therefore stays off.

## Languages (v1.2.0: complete)
Everything a customer sees is translated in en, de, fr, es, vi, zh, ar: chrome, titles, levels, options, questions,
size variants, help, follow-ups, dimension intros, recommendations, risks, KPIs, control titles and clause words,
report labels, e-mails and invites. `/api/suite` reports `content_coverage` and `advice_coverage` per language
(all 1.0); the validator refuses unknown ids and markup in translation files.

## Guidance
Info tooltips on every profile field, a 4-step "how it works" strip, a badge legend, an answer-level explainer,
"Why we ask" on every question (standard, clause and control title in the reader's language), 18 glossary terms
marked in question text (keyboard focusable, Escape closes), time left and an autosave note. All tooltips are
real buttons with role="tooltip" descriptions.

## Corporate identity
`DS_THEME=jv` switches web, PDF and e-mail to the DeploySmart x tok ai joint-venture palette and co-brand lockup;
`DS_LAYOUT_FLOW` (auto = rtl for jv) mirrors the layout - logo right, rail right, scales and chips read from the
right, roadmap and progress run right to left - while text keeps the direction of its language. Text colours are
contrast-checked (WCAG 2.2 AA) in the tests. Replace the wordmark with tok ai's logo once supplied.

## Tests
The Chrome scripts are not collected by pytest (they need Playwright and a running engine).
    python -m pytest engine/tests -q                                      # 301 tests
    BASE=http://127.0.0.1:8097 python engine/tests/browser/run_suite_ui.py   # Chrome journey (engine started with
    BASE=http://127.0.0.1:8097 python engine/tests/browser/run_ranker_worker.py  # DS_SUITE_RANKER=both DS_SUITE_RANKER_FORCE=1)
    BASE=http://127.0.0.1:8097 python engine/tests/browser/run_theme_ui.py       # engine started with DS_THEME=jv

## Translation review
All non-English content is a machine translation (status `machine` in each content file, shown in the admin overview
and in the PDF provenance). `TRANSLATION_REVIEW.md` lists the legally loaded AI Act / GDPR terms side by side for native
and legal reviewers; when a review is done, set `native_review` / `legal_review` (name, date) and `status: reviewed`.
