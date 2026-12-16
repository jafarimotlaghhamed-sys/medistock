# MediStock v0.4.0 development-stage release

This version supports local education and synthetic inventories. Hospital deployment requires further engineering and validation.

## Setup and upgrade

On Windows with Python 3.14, create a virtual environment, install requirements.txt, set a persistent development secret in the current shell and run `python manage.py migrate`. Start the loopback server and sign in with a locally provisioned account. The CLI continues to use its separate version 1 database. The web database also holds accounts and sessions. For an existing Django inventory, take and verify a SQLite snapshot before applying inventory.0002. The upgrade retains timestamps and marks earlier movements as historical with an unknown actor. Never attempt to reconstruct that identity. Follow the [setup](WEB_SETUP.md) and [recovery instructions](MIGRATION.md).

## Inventory and access

Django session authentication and current operation-specific permissions guard stock services. The read-only summary requires inventory.view_catalogitem. English, German and Persian pages support LTR and RTL, locale formatting and isolated technical identifiers. Django ORM services post guarded balances and actor-linked movements atomically. FEFO selects eligible lots by expiration and batch ID in pages of 128. Stock expiring today is blocked. Available units at or below the minimum trigger an alert.

SQLite triggers reject movement updates, deletes and identity replacement. A privileged file writer can fabricate records, alter balances or change schema. Restrict file access and run the documented reconciliation check. The verified snapshot workflow preserves authorization, historical records, import receipts and triggers. Restore a verified backup for recovery from an incompatible schema.

Per-item totals can exceed signed 64-bit capacity while each batch remains within that limit. The SQLite aggregate computes exact integers and preserves report and low-stock semantics in one query. Startup validates the configured IANA business timezone. UTC remains the default. See the [architecture](ARCHITECTURE.md).

## Validation and measured costs

A fresh Windows 10 environment used Python 3.14.6, Django 5.2.20 and SQLite 3.53.2. All 186 CLI and 45 Django tests passed, including an upgrade with existing ledger rows and a WAL recovery with an uncommitted writer. The Django system, migration and dependency checks passed. Headless Edge rendered synthetic rows in all three languages at 375×812 and 1280×800. Keyboard tab order reached the language selector, apply button and scrollable table. Persian screenshots were inspected at both sizes. Screen-reader and high-zoom acceptance remain open.

`python -m benchmarks.inventory` builds a 569,344-byte fixture of 4,000 items, 4,000 one-unit batches on one item (2,000 eligible) and 4,000 movements. The overflow run adds two maximum-sized receipts. Each operation has one warm-up and five measured runs. A SQLite snapshot resets the destination before each write repetition. SQL counts cover calls through the Django connection. Peak memory is the median tracemalloc peak during each operation, excluding native SQLite allocations, other process memory and fixture preparation.

| Operation | Median ms | Min–max ms | SQL calls | Python peak MiB |
|---|---:|---:|---:|---:|
| import and reconcile | 1223.4 | 1219.7–1275.5 | 161 | 3.69 |
| one-batch FEFO | 9.5 | 8.8–9.8 | 5 | 0.06 |
| two-page FEFO | 166.2 | 160.6–168.5 | 262 | 0.14 |
| full-model search reference | 93.6 | 91.2–94.4 | 1 | 1.68 |
| casefold search | 17.8 | 17.7–18.6 | 1 | 0.24 |
| all FEFO candidates | 3.6 | 3.4–3.8 | 1 | 0.22 |
| first FEFO page | 1.6 | 1.5–1.6 | 1 | 0.04 |
| native SUM reference | 125.5 | 125.3–127.7 | 1 | 3.56 |
| summary | 168.2 | 132.3–367.7 | 1 | 3.56 |
| low stock | 138.8 | 135.8–225.1 | 1 | 3.56 |
| expiration | 102.4 | 95.5–132.8 | 1 | 1.94 |
| ledger reconciliation | 11.4 | 10.9–11.7 | 1 | 0.17 |
| overflow summary | 152.3 | 146.6–324.0 | 1 | 3.56 |

On this fixture the ordinary exact summary cost 42.7 ms more at the median than native SUM, with a wide timing range. The earlier local run measured a difference of 11.7 ms. Both used one query and had the same measured Python peak as their native reference. The single-query implementation preserves a consistent read under concurrent writes and avoids exception-driven retries. Substring search still scans the catalog, and the summary renders all items. These local runs establish a comparison workload for future pagination and capacity testing.

## Remaining work

Production requires facility and department authorization, PostgreSQL locking and ledger verification, secure deployment and secret management, operational monitoring, recovery drills and larger-scale capacity testing. Facility timezone and grants need owner confirmation. Future UI and accessibility work continues in v0.5.0. See the [roadmap](../ROADMAP.md) and the [public file manifest](RELEASE_MANIFEST_0.4.0.txt).
