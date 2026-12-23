# MediStock

MediStock tracks synthetic medical supplies by lot and expiration date. The [v0.5.0 release candidate](docs/RELEASE_NOTES_0.5.0.md) brings receiving, issuing, disposal and inventory review into the Emerald Nexus web workspace. The English CLI uses its own version 1 SQLite database. This educational project has no clinical certification or hospital deployment approval.

## Run locally

Start with a fresh checkout, Python 3.14 and the pinned packages. The [web setup](docs/WEB_SETUP.md) walks through an isolated local database, sign-in and the first receipt. To explore the interface without an account or database, run the [synthetic prototype](docs/WEB_SETUP.md#isolated-emerald-nexus-prototype). For regression checks run `python -m pytest -q` and `python manage.py test` with the development secret set.

Run `python src/main.py` with a prepared database at `data/medistock.db`. Startup checks the schema before opening the menu. For a fresh checkout, follow the empty database procedure or the offline conversion procedure in the [migration guide](docs/MIGRATION.md).

## Use the CLI

| Menu | Workflow |
|---|---|
| 1 to 5 | Register, list, search and edit catalog metadata. Delete an unused item. |
| 6 to 11 | Inspect lots, receive a batch, add units, issue from a specific lot or by FEFO, and dispose of expired stock. |
| 12 to 15 | Inspect total, available and blocked quantities, movement history, low stock and expiration alerts. |
| 0 | Exit. |

Receive a batch after creating an item to establish its first stock. FEFO selects available batches by earliest expiration, then batch ID. Units expiring today are blocked for issue and eligible for disposal. A low stock alert appears when available stock reaches or falls below the item's minimum.

See the [CLI release notes](docs/RELEASE_NOTES_0.3.0.md), [architecture](docs/ARCHITECTURE.md), [roadmap](ROADMAP.md), [development log](PROJECT_LOG.md) and [MIT license](LICENSE).

## Use the web workspace

Open the catalog, create an item and receive a lot. Review the exact quantity, expiry and reason before confirming. For an issue, inspect the proposed FEFO split. Check the movement history and balance before taking any further action if a result is uncertain.

The [operational guide](docs/WEB_SETUP.md#operational-workspace) lists the read and write permissions for the dashboard, catalog, lots, alerts, operations and immutable history. The [migration rehearsal](docs/MIGRATION.md) covers synthetic import, recovery and reconciliation.

The workspace supports [eleven languages and dual calendars](docs/FRONTEND.md#calendar-scope-and-reference-checks) with light, dark and system themes. Gregorian dates remain authoritative. The [release checklist](docs/PACKAGE4_READINESS.md) maps the candidate to verification results, known limits and publication steps.

D6 also exposes the read-only inventory summary at `/inventory/summary/` for signed-in accounts with the inventory.view_catalogitem permission.

The [v0.4.0 development release notes](docs/RELEASE_NOTES_0.4.0.md) cover setup, upgrade, exact stock totals, measured performance and the verified recovery procedure. The supported use is local education with synthetic data.
