# CRM hand-off, rep calendars and booking (v1.3.0)

DeploySmart hands every finished assessment to one or more CRMs and lets the customer book a review call with
the right sales rep. Settings: `engine/.env.example`, section "CRM hand-off".

## Targets (`DS_CRM`)
| target | how | what lands in the CRM |
|---|---|---|
| `bridge` (recommended) | signed calls to the SmartTasks bridge (`bridge.py`); the bridge is the only path to SuiteCRM | Lead/Contact with `ds_*` fields, `ds_Assessment` record, Meeting with the rep as invitee, report PDF or evidence zip, journey tasks |
| `hubspot` | CRM objects API 2026-09 | contact, note with the facts, file |
| `salesforce` | REST v67.0, client credentials | Lead, Task, ContentVersion |
| `pipedrive` | v2 persons/activities/orgs, v1 leads/notes/files | person, lead, note, file |
| `zoho` | v8 upsert | Lead, Note, attachment |
| `dynamics` | Web API v9.2 | lead, annotation |
| `webhook` | JSON POST signed with HMAC-SHA256 (`X-DeploySmart-Signature`) | the facts document |

Only facts and pointers are sent (scores, level, top-gap titles from the catalogue, topics, standards coverage,
IAIso 5 status, booking, report link or file). No model text and no text the customer typed.
The vendor connectors are tested against their request shapes; run admin -> CRM -> health against your tenant
before going live.

## Booking (`DS_BOOKING`)
- `bridge`: the bridge merges SuiteCRM, Google and Microsoft 365 free/busy for the reps that cover the
  assessment's topic and language. The browser only sees opaque slot tokens (6 h), never a rep or CRM id.
- `routing`: the same engine runs inside DeploySmart (`local.py`) with reps edited in admin -> CRM -> Routing.
- `fixed`: the old fixed hours (`DS_CALL_HOURS`).
- `auto`: `bridge` if `DS_CRM` contains it, else `routing` if reps are configured, else `fixed`.
A booked slot is protected by a per-slot lock and a unique key: the second request for the same slot gets 409
and the customer picks another. If the bridge is down the form still completes (pending booking, outbox).

## Outbox
`outbox.py` stores each hand-off in SQLite (`data/crm/outbox.db`) and retries with back-off; after the last
attempt a job is "dead" and shown in admin with a retry button. Erasure (admin -> CRM -> erase) removes the
assessment locally and asks every target to erase the person.

## Evidence (`DS_CRM_EVIDENCE`)
`pdf` attaches the report; `zip` builds `evidence-zip/1` (manifest with every fact, its timestamp and source,
plus files with SHA-256); `both`; `none` sends only the link.
