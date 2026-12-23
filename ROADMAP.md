# Roadmap

| Milestone | Delivered |
|---|---|
| v0.1.0 | In-memory catalog, English CLI, validation, alerts, CSV loading and safe replacement on save. |
| v0.2.0 | SQLite persistence, constraints, catalog CRUD, CSV import, SQL alerts and integration tests. |
| v0.3.0 | Lot tracking, independent expiration dates, transactional receipts and issues, FEFO, disposal, movement history, batch alerts and verified offline migration. |

## v0.4.0 development-stage backend

D1–D3 established the Django foundation, session authentication and language selection for English, German and Persian.

## v0.5.0 release candidate

The [Emerald Nexus candidate](docs/RELEASE_NOTES_0.5.0.md) covers the operational workspace, eleven languages, two local calendars and the independent review. Publication awaits owner acceptance of the [remaining limitations](docs/PACKAGE4_READINESS.md#release-decision) and separate Git and release authorization.

## Planned work

Priorities for further review include native terminology, spoken screen-reader output, physical devices, Firefox and WebKit. Revisit search performance against a defined larger workload before choosing an index or backend.

Department-level inventory, organizational roles, a REST API, deployment and portfolio presentation remain proposals. Timing and acceptance criteria require owner review.

## Technical debt

Measure ledger verification memory use on larger offline copies. Retiring legacy columns requires an approved migration and recovery design. Historical reconciliation can require independent records.

See the [development log](PROJECT_LOG.md) for milestones and the [handoff](docs/HANDOFF.md) for current validation.

## Web language support

The approved locales are English (en), German (de), Persian (fa), French (fr), Spanish (es), Italian (it), Portuguese (pt), Arabic (ar), Turkish (tr), Simplified Chinese (zh-hans), and Russian (ru). Persian and Arabic require right-to-left layouts.

## D4–D5 checkpoint

D4 delivers Django inventory models and D5 delivers transactional services, reports and synthetic legacy import rehearsal. D6 integrates the read-only summary with these services. Facility and department boundaries and role-based permissions belong to v0.6.0.

## D6 checkpoint

The read-only inventory summary connects authenticated, authorized requests to the ORM stock service in English, German and Persian. D7 verified the candidate, synthetic upgrade and restoration, localized summary and basic keyboard access. Production deployment decisions and broader accessibility testing remain open. Full organizational authorization remains scheduled for v0.6.0.
