# MediStock v0.5.0 — Emerald Nexus

This educational release candidate adds a web workspace for synthetic medical supplies. It has no clinical certification or hospital deployment approval.

## What changed

- Sign in to a permission-scoped dashboard. Search the catalog, inspect lots, filter the movement ledger and follow low-stock or expiry alerts. The command dialog and light, dark and system themes work across desktop and narrow layouts.
- Create or edit items, delete unused items, receive stock, review FEFO allocations and dispose of blocked stock. One reviewed ticket can post once within ten minutes. Changed stock, identity or business date can require a new preview. Each successful stock change records the actor and updates the ledger in the same transaction.
- Use eleven languages. Persian pairs Solar Hijri with Gregorian and Arabic pairs Umm al-Qura with Gregorian. Choose the calendar explicitly for local receipt entry. The [supported ranges](FRONTEND.md#calendar-scope-and-reference-checks) are finite. Stored dates remain Gregorian.
- The final review corrected session revocation during lock waits, visually ambiguous identifiers, stale edit context, cross-tab calendar errors, hidden register scope, busy dashboard responses, literal search, numeric route validation, large dashboard values and date-field contrast.

## Install or review an upgrade

Follow [local setup and permissions](WEB_SETUP.md) with Python 3.14 and the pinned requirements. Use a new synthetic database or a disposable verified copy. Compared with v0.4.0, the schema, dependency pins and separate CLI database format are unchanged. Verify the migration state, integrity, reconciliation and permissions on a copy before opening the workspace. A user with only the old summary grant has no new write authority.

For rollback, stop new operations and retain the current database for reconciliation. Restore a verified pre-review snapshot to a fresh destination and run the [recovery checks](MIGRATION.md#django-sqlite-snapshot-and-recovery) with the earlier application. A snapshot omits later writes. Reconcile them before considering any change of active files.

## Limits

SQLite serializes writers. A timed-out dashboard can be reopened. If a submission has an uncertain outcome, check stock and history before creating another request. Separate tickets are independent intents. The business timezone defaults to UTC. Expiry today prevents issue and permits disposal. The CLI and web inventories are separate.

The [verification record](PACKAGE4_READINESS.md#release-decision) covers the independent review, test counts, browser scope and open manual checks. Further translation review, physical-device testing and spoken assistive technology remain important. Facility roles, deployment controls and clinical validation are outside this version.
