# Front door and Business Risk Starter (risk1)

## What changed
* **Front door** (home and the Start chooser): "Where are you today?" with three answers.
  * *We haven't started* -> the **Business Risk Starter** (`#/suite/risk`).
  * *We've started* or *We know what we're doing* -> asks the main concern (governance, security, sovereignty, innovation, AI readiness) -> that focused assessment.
  * The server decides the route (`POST /api/funnel/route`, `engine/funnel.py`); the browser only shows the choices. The choice is stored with the submission as `entry` (enums only).
* **Business Risk Starter** (`engine/suite/assessments/risk.json`): 15 plain questions in the form *"Something goes wrong. Who do you think of?"*, answered on a 5-step scale from "nobody" to "a named person with a deputy". It is a "light" assessment: no tool picker, role, residency or AI-use questions; about 8 minutes.
  Results: ownership map (who-map), 6 risk flags, quick wins, maturity level 0/1/2 (same three levels as TACT 1.0/1.5) and up to three suggested next assessments.
* All 7 languages (en, de, fr, es, vi, zh, ar). Translations are machine quality and flagged for native and legal review.
* The Start-page intro no longer states a number of assessments.

## Integration (Smart Enterprise)
`GET /api/integration/assessments/{id}` now carries `risk_profile` (schema `deploysmart.risk-profile/1`): overall, level, dimension scores, who_map, owner_flags, ai_started, next, entry, size_band, industry. It is `null` for other kinds.

## Proposed thresholds (to confirm)
Level 0 below 40, level 1 from 40, level 2 from 70. Ready for AI from an overall 60. A dimension under 70 earns a follow-on suggestion (`engine/funnel.py`: `LEVELS`, `DIM_NEXT`, `WEAK`, `READY`).

## Install
`Install-RiskPack.ps1 -Target <folder containing engine\>` (add `-Dry` first). Nothing is committed; take a git diff afterwards.

## Tests
`engine/tests/test_funnel.py` (21 tests); browser: `engine/tests/browser/run_funnel_ui.py`. The two existing browser tests count 6 cards instead of 5.
