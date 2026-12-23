# Changelog

## v0.5.0 candidate · 2026-12-23

Completed independent review and resolved ten findings, including transaction-time session revocation and ambiguous identifiers. Added release regressions, explicit register scope, recoverable calendar errors, literal search, localized contention handling and more legible quantities and date hints. See the [release notes](RELEASE_NOTES_0.5.0.md) and [verification record](PACKAGE4_READINESS.md#release-decision). The package entries below preserve the implementation history.

## Unreleased · Emerald Nexus, Package 3

Added eight translated locales and automatic dual dates for Persian and Arabic, explicit local receipt entry and a Gregorian-only preference. Refined the dashboard, grouped navigation, operational forms, responsive records and FEFO review. Stale tickets are invalidated even if stock returns to a former value. Login validity is checked again after acquiring the transaction lock. Added calendar, localization and browser evidence and a [draft readiness guide](PACKAGE4_READINESS.md).

## Unreleased · Emerald Nexus, Package 2

Connected the permission-scoped dashboard, catalog and batch registers, detail pages, alerts and read-only ledger. Receipt, FEFO issue, disposal and catalog metadata changes now use expiring server-side confirmations. Updated operational search for Unicode casefold matches and Persian counts for exact, grouped display. See the [operational review](FRONTEND.md#package-2-operational-review).

## Unreleased · Task 14C.1

Separated sign-in from workspace navigation and refined the local brand, medical illustration and synthetic dashboard. Compact mobile lot rows keep expiry, quantity and status together. The German tablet summary preserves full integer precision. See the [final review](FRONTEND.md#task-14c1-final-review--2026-12-20).

## Unreleased · Emerald Nexus, Package 1

Added the shared light/dark workspace to sign-in, account home and the authorized inventory summary. The isolated synthetic dashboard, paged lot register and receipt preview demonstrate the design in English, German and Persian. Error pages use the same local assets and preserve their HTTP status. See the [frontend contract](FRONTEND.md).

## ۲۰۲۶-۱۲-۱۹ · ابزار توسعه

بستهٔ مهارت‌های عامل در PR #11 ادغام شد. مالک Task 12 را با محدودیت‌های [ثبت‌شده](HANDOFF.md) بست و v0.5.0 را به‌عنوان اولین نسخهٔ کاربردی مشمول ممیزی رسمی مستقل پیش از انتشار تعیین کرد.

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


## Development workflow · 2026-12-19

Recorded standing owner authorization for routine work within an approved engineering task and the decisions reserved for the owner. See [D23](DECISIONS.md).
