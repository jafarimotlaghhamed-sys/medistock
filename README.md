# MediStock

MediStock is an educational Python CLI for tracking medical supplies by lot and expiration date. Use synthetic data. The v0.3.0 release candidate uses SQLite schema version 1.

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
