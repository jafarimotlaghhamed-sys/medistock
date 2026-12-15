# Roadmap

| Milestone | Delivered |
|---|---|
| v0.1.0 | In-memory catalog, English CLI, validation, alerts, CSV loading and safe replacement on save. |
| v0.2.0 | SQLite persistence, constraints, catalog CRUD, CSV import, SQL alerts and integration tests. |
| v0.3.0 candidate | Lot tracking, independent expiration dates, transactional receipts and issues, FEFO, disposal, movement history, batch alerts and verified offline migration. |

## Planned work

Department-level inventory, user accounts and roles, Django, a REST API, web UI, dashboards, deployment and portfolio presentation remain proposals. Timing and acceptance criteria require owner review.

## Technical debt

Measure ledger verification memory use on larger offline copies. Retiring legacy columns requires an approved migration and recovery design. Historical reconciliation can require independent records.

See the [development log](PROJECT_LOG.md) for milestones and the [handoff](docs/HANDOFF.md) for current validation.

## Planned language support

The approved locales are English (en), German (de), Persian (fa), French (fr), Spanish (es), Italian (it), Portuguese (pt), Arabic (ar), Turkish (tr), Simplified Chinese (zh-hans), and Russian (ru). Persian and Arabic require right-to-left layouts.
