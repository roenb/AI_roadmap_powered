# DeploySmart AI — readiness platform launch guide (engine 1.0.0)

The customer journey: **assessment in 7 languages → analysis on your private LAN model (cloud or rule-based
fallback) → branded PDF → email with a calendar invite for the review call.**
It lives in `engine/` and runs on its own; the legacy `ai_pod/`, `gateway/` and `backend/` services are not
in this path (see `docs/DeploySmart-Launch-Readiness-and-Roadmap.pdf`).

Languages: English, Deutsch, Français, Español, Tiếng Việt, 中文（简体）, العربية (right-to-left).

---

## 1. Start it (5 minutes)

**Linux / macOS, with the SmartFamily stack venv already built** (`Create-ENV/setup.sh`):
```bash
STACK_VENV=~/stack/.venv ./run_engine.sh                 # http://localhost:8090
HOST=0.0.0.0 STACK_VENV=~/stack/.venv ./run_engine.sh    # serve your LAN
```

**Windows (PowerShell) or a fresh Linux/macOS machine** — no stack needed:
```powershell
.\run_engine.ps1                    # Windows: creates engine\.venv, installs engine\requirements.txt + vendor\wheels
```
```bash
./run_engine.sh                      # Linux/macOS without STACK_VENV: same, into engine/.venv
```
The four private wheels ship in `vendor/wheels/` and are SHA-256 checked before install.
Private packages (sprintcouncil, atlasforge, gravitywell, stappkit) are installed **only from the local wheels with `--no-deps`**,
never by name from PyPI (runbook rule 4).

First start creates `engine/.env` from `engine/.env.example` and an admin token in `engine/data/admin_token.txt`.

## 2. Point it at your model

Edit `engine/.env`:
```ini
DS_LAN_BASE_URL=http://192.168.1.46:1234/v1     # LM Studio; llama-server :8001/v1, Ollama :11434/v1, vLLM :8000/v1
DS_LAN_MODEL=gpt-oss-20b
DS_MODEL_ROUTE=auto                             # LAN first, cloud only if the customer allowed it, else rule-based
```
Optional cloud fallback: `DS_CLOUD_PROVIDER=openai|anthropic`, `DS_CLOUD_MODEL`, and put the key in the env var
named by `DS_CLOUD_API_KEY_ENV` (e.g. `OPENAI_API_KEY`). Customers who choose **On-premises only** are never
sent to the cloud — the trust gate falls back to rule-based analysis instead.

Check: open `/admin`, paste the token — the **Private LAN model** card must be green.

## 3. Email and the review call

```ini
DS_SMTP_HOST=smtp.office365.com
DS_SMTP_PORT=587
DS_SMTP_SECURITY=starttls
DS_SMTP_USER=readiness@yourdomain.com      # password in $DS_SMTP_PASSWORD
DS_MAIL_FROM=DeploySmart AI <readiness@yourdomain.com>
DS_MAIL_BCC=sales@yourdomain.com
DS_SEND_MODE=review                        # hold reports for approval in /admin for the first customers; 'auto' later
DS_MEETING_URL=https://teams.microsoft.com/l/meetup-join/...
DS_CALL_TZ=Europe/Berlin
DS_CALL_HOURS=09:30,11:00,14:00,16:00
```
Without SMTP every email is still written to `engine/data/outbox/*.eml` — double-click to open it in Outlook/Mail.

## 4. What each report records

Model and route used (and why), council run id, IAIso peak pressure, audit-chain verification, cost
(local GPU amortised or cloud tokens), how many sensitive values were redacted, and the report language.
Every council run keeps its full, hash-chained log in `engine/data/councils/<run>/` (`sprintcouncil verify <dir>`).

## 5. Checks

```bash
python -m pytest engine/tests -q                 # 21 tests, ~4 s, no network
python -m engine.i18n                            # translation coverage per language
python -m engine.tools.council_review --brief docs/platform_brief.json   # governed council on your LAN model
python -m docs.build_platform_report             # rebuild the launch readiness PDF
```

## 6. Production checklist (open items)

- [ ] Smoke test against the real gpt-oss-20b on the LAN (admin card green, one full assessment)
- [ ] Production mailbox with SPF/DKIM; `DS_SEND_MODE=review` for the first 20 reports
- [ ] HTTPS in front of the engine (Caddy is in `caddy/`), `DS_PUBLIC_URL` set
- [ ] Nightly backup of `engine/data/`
- [ ] Privacy notice linked from the consent box
- [ ] Native-speaker review of de / fr / es / vi / zh / ar
- [ ] Remove committed secrets and databases from the legacy tree (see the readiness PDF, Findings)

## 7. What changed in the existing code (governed STAPPs)

| STAPP | Changes | What |
|---|---|---|
| STAPP-DS-SYNTAX-001 | 21 | 4 modules that did not parse (string literals broken by newlines, stray indents) |
| STAPP-DS-IMPORTS-002 | 6 | 10 undefined names (missing imports) that would crash at runtime |
| STAPP-DS-FRONTEND-003 | 3 | Next.js build: wrong import path; JourneyProvider app-wide — `next build` now generates 130 pages |

Applied with `stappkit apply --governed` (SmartGate decision per file write, IAIso step); ledger in
`stapps/ledger.jsonl` (`stappkit ledger verify stapps/ledger.jsonl`).
