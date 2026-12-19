# Changelog

## v0.3.0 candidate

Added batch catalog operations, atomic stock movements, deterministic FEFO, disposal, quantity and expiration alerts, and an English CLI. Added offline preparation, backup validation and reconciliation. Test milestones progressed from 113 cases after connection and ledger repairs to 136 after the catalog adapter, 164 after CLI integration and 186 after migration preparation.

## v0.2.0 — 2026-12-14

SQLite replaced CSV as the primary store. Added constraints, SQL alerts, CSV import and integration tests.

## v0.1.0 — 2026-12-06

Introduced the CLI, inventory validation, basic alerts and CSV persistence. Automated testing reached 22 passing cases on December 7. See the [development log](../PROJECT_LOG.md).

## v0.4.0 development-stage release

Added the Django foundation, custom accounts and session authentication with an English, German and Persian interface.

Task 08 adds the Django inventory schema, transactional stock services, FEFO and alerts, a synthetic v1 import rehearsal, file-backed concurrency tests and authentication regressions. The account page title is localized.

D6 adds an authenticated inventory summary, protected actor attribution and SQLite append-only enforcement, a configurable business date, Unicode search and FEFO memory improvements, and stronger synthetic import and concurrency coverage.

D7 adds exact oversized stock summaries, business timezone startup validation, repeated benchmark measurements and a verified SQLite snapshot and restoration procedure. Summary numbers follow locale grouping and the table supports keyboard scrolling on narrow screens. See the [v0.4.0 development release notes](RELEASE_NOTES_0.4.0.md).

## After v0.4.0 · Unreleased development workflow

Task 12A/B added eight project skills and the project evaluation, learning and handoff procedures. C/D validated the definitions, clarified SQLite contention guidance and documented the independent pre-release audit policy. Task 12F consolidated owner-reported acceptance with explicit limits and promoted REV-02 under D20.
