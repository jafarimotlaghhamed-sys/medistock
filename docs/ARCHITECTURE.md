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

## Web foundation

Django 5.2 routes authentication and session requests through its built-in middleware and auth views. The accounts app owns the AbstractUser subclass in its first migration. The web development database is data/django-development.sqlite3. The CLI owns the separate v0.3.0 inventory database.

LocaleMiddleware selects a supported language using the preference cookie or browser preferences. English supplies source messages. German and Persian have compiled project catalogs. Templates use Django's bidirectional language metadata, including Arabic when its catalog becomes available. Use the technical_value.html partial for SKU, lot, serial and barcode identifiers in mixed-direction text. Preserve leading zeros as text. Render quantities and other numbers with Django locale formatting.

## Django inventory

The default Django database holds accounts, sessions and inventory. CatalogItem uses the original text item ID and stores the name, category and alert threshold. Batch owns the lot, expiration date and current quantity. The item and lot form a unique pair. StockMovement references a batch and stores a positive integer amount, direction, stable kind, reason and UTC timestamp. Protected foreign keys retain referenced parents, including depleted batches. ORM deletion of movements is blocked. Stock writers must use inventory/services.py so each change has matching history.

Each service write owns an atomic block. On SQLite, Django starts outer atomic blocks with BEGIN IMMEDIATE and allows five seconds to acquire the writer lock. This serializes writers across the database, including writes for unrelated items. A busy or locked result becomes InventoryBusy after unwinding the service block. Retry the whole outer transaction after rollback. Quantity updates use database expressions bounded by available balance or signed integer capacity. Within that SQLite write transaction, FEFO reads eligible batches in expiration and ID order, verifies supply, and writes every allocation and ledger entry together. Reports read batch balances. Stock expiring today counts as blocked, can be disposed of and appears in expiration alerts while its quantity is positive.

For PostgreSQL, remove SQLite-specific options, serialize competing allocations per scoped item, retain guarded updates and acquire row locks in a consistent order. Rehearse imports, sequence resets, competing receipts and withdrawals, deadlock retries and query plans on that engine before rollout.

For v0.6.0, define facility membership, department assignments and explicit role permissions for read, receive, issue, disposal and audit. Scope item/lot uniqueness, queries, reports, FEFO candidates and write authorization to the authorized facility and department. Test cross-boundary denial at each entry point. D6 accepts authenticated actors at service write boundaries within one inventory scope.

## D6 audit and authorization

Pass a persisted user as the keyword argument `actor` to catalog and stock writes. Inside the same write transaction, the service reloads the account and checks its active flag and current Django permission. Catalog operations require add_catalogitem, change_catalogitem or delete_catalogitem. Receipts require receive_stock, issues and FEFO require issue_stock, and disposal requires dispose_stock. All permission names use the inventory app label. The summary view requires view_catalogitem. Internal report functions return data to trusted Python callers. Facility scoping and role assignment across organizations remain v0.6.0 work.

Each operational movement references its actor through a protected foreign key. Migration 0002 marks pre-D6 rows as historical. The explicit import path preserves unknown actors as NULL, opening balances as IN, and unclassified movements with the evidenced direction. Ordinary stock services create receipts, issues and disposals only. To correct a posted movement in a future version, design an authorized compensating entry referencing the original, recording the reason, actor, time and quantity effect in the same stock transaction. The current schema has no correction workflow.

Three SQLite triggers reject UPDATE, DELETE and INSERT with an existing movement identity. The insert guard also covers conflict replacement independently of recursive delete-trigger behavior. These protections apply to model saves, bulk writes and ordinary SQL on the movement table. A process with write access to the database can append invented rows, claim a historical import, modify batches or accounts, change schema, or restore an older file. Restrict file access and take verified backups. Run `inventory.services.reconciliation_errors()` to list batches whose running ledger goes negative or whose ledger differs from stored quantity. This detects balance drift. Attribution and malicious rewrites require independent audit evidence.

A normal flush on a populated ledger fails. Transactional concurrency tests snapshot and restore their disposable SQLite database through the backup API. Other tests roll back. During future schema changes that rebuild the movement table, explicitly recreate and exercise all guards. Verify restored files with SQLite integrity and foreign-key checks, the migration state, trigger definitions and ledger reconciliation. Preserve a forward backup before reversing migrations because pre-D6 schemas cannot represent all D6 history.

The business date comes from the current instant in INVENTORY_TIME_ZONE, configured with MEDISTOCK_INVENTORY_TIME_ZONE (default UTC). Each date-sensitive call resolves the date once, including FEFO across pages. Display language and per-request display timezone do not affect stock eligibility. Confirm the facility's intended timezone before deployment.

FEFO reads ordered keyset pages of 128, stops when enough stock is allocated, then updates guarded balances and appends the corresponding ledger rows. The transaction holds the SQLite write lock across planning and posting. Nested service calls use savepoints. An outer rollback undoes all enclosed writes. There is no automatic replay. On InventoryBusy, unwind the entire transaction before a bounded retry. Never retry a transaction with an uncertain commit result without a durable idempotency design. For PostgreSQL, replace SQLite triggers with engine-specific enforcement, lock a scoped item before candidate selection, use consistent row locks for every competing writer, and test deadlocks and serialization failures with bounded whole-transaction retries. PostgreSQL behavior remains unverified.

### Performance measurements

Run `python -m benchmarks.inventory` in the project environment. It migrates a fresh temporary database and imports a synthetic v1 fixture with 4,000 items, 4,000 batches on one item and 4,000 movements. Half the batches are eligible. One local run measured the following with tracemalloc active. SQL counts come from Django's execute wrapper. Peak MiB covers Python allocations and excludes native SQLite buffers.

| Operation | ms | SQL calls | Peak MiB |
|---|---:|---:|---:|
| Original full-model Unicode substring search, one match | 89.2 | 1 | 1.68 |
| Stream projected fields, hydrate matching models | 17.9 | 1 | 0.24 |
| Read all 2,000 FEFO candidates | 3.7 | 1 | 0.22 |
| Read first 128 candidates | 1.7 | 1 | 0.04 |
| Complete one-unit FEFO with synthetic superuser | 9.0 | 5 | 0.07 |
| Materialize all summary rows | 120.9 | 1 | 3.57 |
| Materialize low-stock rows | 124.7 | 1 | 3.57 |
| Materialize expiration alerts | 92.3 | 1 | 1.95 |
| Import and reconcile | 1224.7 | 161 | 3.69 |

Casefold search still scans the catalog and retains all matches. Arbitrary substrings do not benefit generally from an ordinary B-tree. Evaluate a normalized search representation with a PostgreSQL trigram index against Unicode equivalence fixtures. The summary page renders all catalog rows, and large FEFO issues retain all selected allocations until commit. The D7 aggregate below handles totals above signed 64-bit range. Establish measured volume limits and pagination criteria before larger deployments.

### Exact stock summaries and business date validation

The inventory app registers StockSum on each Django SQLite connection. SQLite groups and filters in one SELECT. The accumulator adds nonnegative quantities as Python integers. In-range results use SQLite INTEGER. Larger results use fixed-width decimal bytes, ordered above any representable integer minimum in SQLite's storage-class ordering. Django converts both representations to Python integers. This supports the available-stock HAVING comparison and an empty catalog item without a second read, exception recovery or additional transaction. Use these annotations for the documented report operations. New SQL arithmetic or comparisons with oversized parameters need their own representation and tests.

At application initialization the inventory app resolves the business timezone with ZoneInfo. Subsequent calls reuse the resolved zone. An unknown identifier fails startup. If even UTC is unavailable, the error points to the IANA data installation. Windows uses the pinned tzdata package. See the [D7 measurements and limitations](RELEASE_NOTES_0.4.0.md).
