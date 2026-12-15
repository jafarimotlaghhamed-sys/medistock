# Architecture

The English CLI in src/main.py collects input and renders results. DatabaseInventory.for_batches() opens an existing version 1 database and checks the required columns. BatchInventory exposes catalog, stock and report operations. The database module owns SQL and transactions. Legacy Inventory, MedicalItem, storage and CSV import support earlier workflows.

| Table | Responsibility |
|---|---|
| items | Item ID, name, category and minimum. Retained legacy quantity and expiration provide migration evidence. |
| batches | A batch belongs to one item. Lot numbers are unique within the item. Each batch owns its quantity and expiration. |
| stock_movements | A movement references a batch and records direction, positive quantity, kind, reason and timestamp. |

Stock changes take a write lock with BEGIN IMMEDIATE. The quantity update and corresponding movement commit together. FEFO checks available units before allocating by expiration and batch ID. Reports aggregate batch quantities, including blocked stock. Deletion checks batch dependencies in the same transaction.

CSV import targets an empty version 0 catalog. prepare_migration.py copies an offline source, validates the backup, prepares a candidate and verifies the ledger after reopening. See the [migration guide](MIGRATION.md).

## Future localization

The presentation layer will use the eleven approved locales in the [roadmap](../ROADMAP.md), including Russian (ru). It must support right-to-left layout for Persian (fa) and Arabic (ar) while preserving the readability of lot numbers and item identifiers.
