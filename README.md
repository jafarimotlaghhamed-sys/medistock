# MediStock

MediStock tracks synthetic medical supplies by lot and expiration date. Version 0.4.0 adds a Django backend and an authorized, read-only inventory summary. The English CLI continues to use its separate version 1 SQLite database.

## Run locally

From the repository root, activate a Python environment with the packages listed in requirements.txt. Run the tests with `python -m pytest -q`. Database tests use temporary files.

Run `python src/main.py` with a prepared database at `data/medistock.db`. Startup checks the schema before opening the menu. For a fresh checkout, follow the empty database procedure or the offline conversion procedure in the [migration guide](docs/MIGRATION.md).

## Use the inventory

| Menu | Workflow |
|---|---|
| 1 to 5 | Register, list, search and edit catalog metadata. Delete an unused item. |
| 6 to 11 | Inspect lots, receive a batch, add units, issue from a specific lot or by FEFO, and dispose of expired stock. |
| 12 to 15 | Inspect total, available and blocked quantities, movement history, low stock and expiration alerts. |
| 0 | Exit. |

Receive a batch after creating an item to establish its first stock. FEFO selects available batches by earliest expiration, then batch ID. Units expiring today are blocked for issue and eligible for disposal. A low stock alert appears when available stock reaches or falls below the item's minimum.

See the [release notes](docs/RELEASE_NOTES_0.3.0.md), [architecture](docs/ARCHITECTURE.md), [roadmap](ROADMAP.md), [development log](PROJECT_LOG.md) and [MIT license](LICENSE).

## Web development

The v0.4.0 development-stage release includes Django sign-in, a protected account page and session-based language selection. Follow the [local web setup](docs/WEB_SETUP.md).

The Django inventory app provides stock services and a [synthetic migration rehearsal](docs/MIGRATION.md). Inventory operations are currently available to Python callers.

D6 also exposes the read-only inventory summary at `/inventory/summary/` for signed-in accounts with the inventory.view_catalogitem permission.

The [v0.4.0 development release notes](docs/RELEASE_NOTES_0.4.0.md) cover setup, upgrade, exact stock totals, measured performance and the verified recovery procedure. The supported use is local education with synthetic data.
