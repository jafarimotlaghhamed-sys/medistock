# Architecture

The English CLI in src/main.py collects input and renders results. DatabaseInventory.for_batches() opens an existing version 1 database and checks the required columns. BatchInventory exposes catalog, stock and report operations. The database module owns SQL and transactions. Legacy Inventory, MedicalItem, storage and CSV import support earlier workflows.

| Table | Responsibility |
|---|---|
| items | Item ID, name, category and minimum. Retained legacy quantity and expiration provide migration evidence. |
| batches | A batch belongs to one item. Lot numbers are unique within the item. Each batch owns its quantity and expiration. |
| stock_movements | A movement references a batch and records direction, positive quantity, kind, reason and timestamp. |

Stock changes take a write lock with BEGIN IMMEDIATE. The quantity update and corresponding movement commit together. FEFO checks available units before allocating by expiration and batch ID. Reports aggregate batch quantities, including blocked stock. Deletion checks batch dependencies in the same transaction.

CSV import targets an empty version 0 catalog. prepare_migration.py copies an offline source, validates the backup, prepares a candidate and verifies the ledger after reopening. See the [migration guide](MIGRATION.md).

## Web localization

The presentation layer uses the eleven approved locales in the [roadmap](../ROADMAP.md), including Russian (ru). It must support right-to-left layout for Persian (fa) and Arabic (ar) while preserving the readability of lot numbers and item identifiers.

## Web foundation

Django 5.2 routes authentication and session requests through its built-in middleware and auth views. The accounts app owns the AbstractUser subclass in its first migration. The web development database is data/django-development.sqlite3. The CLI owns the separate v0.3.0 inventory database.

LocaleMiddleware selects a supported language using the preference cookie or browser preferences. English supplies source messages. Ten compiled catalogs accompany English. Django supplies bidirectional language metadata for Persian and Arabic. Use the technical_value.html partial for SKU, lot, serial and barcode identifiers in mixed-direction text. Preserve leading zeros as text. Use stock_number for exact quantities, with explicit Persian and Arabic digits and grouping. Use stock_date for dates and business-zone timestamps. The [calendar contract](FRONTEND.md#calendar-scope-and-reference-checks) describes bounded local input, display and failure behavior.

Home and the protected summary share the workspace shell. Login uses a dedicated layout in the same base template and shares the local assets and native preference controls. Preview settings load a separate URLconf and the dummy database backend. See the [frontend contract](FRONTEND.md) for component ownership, locale behavior and the Package 2 integration sequence.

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

FEFO reads ordered keyset pages of 128. The issue service consumes each eligible slice with a guarded decrement and corresponding ledger entry. Insufficient stock or failure at any later slice rolls back the complete operation. The transaction holds the SQLite write lock across planning and posting. Nested service calls use savepoints. There is no automatic replay. On InventoryBusy, unwind the entire transaction before a bounded retry. Never retry a transaction with an uncertain commit result without a durable idempotency design. For PostgreSQL, replace SQLite triggers with engine-specific enforcement, lock a scoped item before candidate selection, use consistent row locks for every competing writer, and test deadlocks and serialization failures with bounded whole-transaction retries. PostgreSQL behavior remains unverified.

### Package 2 operational reads and confirmation

The dashboard captures a business date and reads the permitted related totals and up to five recent movements in one SQLite transaction. The configured IMMEDIATE transaction briefly shares the writer contention boundary. Available units have expiry after that date. Blocked units include overdue units and units due today, reported separately. The forward warning window covers days 1–30 inclusive. Expiration alerts include positive overdue and same-day balances through day 30. Tracked lots include depleted lots. A no-batch item has zero available units and contributes to the low-stock count when available is at or below minimum.

Registers apply Unicode casefold substring matching, allowlisted filters and stable SQL ordering before selecting a page of 20. History uses movement ID as posting order and displays timestamps in the business timezone. Catalog thresholds use the exact stock aggregate. Search scans may grow with the dataset; the response and fetched result rows are bounded. The historical D7 measurements below refer to the unpaged web summary then in use.

Each preview creates an expiring confirmation in a separate row of the existing database session table. The server stores cleaned inputs, operation, actor, login-session binding, business date and relevant stock state. The browser submits the ticket and decision. A FEFO preview fingerprints every ordered allocation including its lot, expiry, starting balance and proposed quantity, retains at most 20 display rows, and checks the exact remaining total. A changed day, displayed item identity, balance, allocation or remaining total requires review again.

Confirmation reloads permissions and state within the outer IMMEDIATE transaction, calls the existing actor-checked service, then consumes the ticket in that transaction. Concurrent confirmations of one ticket can post only once. An outer rollback preserves the ticket and reverses the stock and ledger writes. A successful response follows commit. The user reconciles an unknown outcome before initiating another operation. Independent new requests and tickets represent independent intents. The protocol is local to this SQLite database and session backend.

### Package 3 confirmation checks

The request must still have a live database login for its user after acquiring the SQLite write lock. A genuine stale ticket is deleted inside that transaction. The function returns the refusal to the view so an exception cannot undo the deletion. A failure during the stock service still rolls back both posting and consumption. A different actor or session cannot cancel the original ticket. The result shows the just-posted lot balance read under the same lock. Entry-form summaries are informational. Changing the selected key hides the old summary in the browser, and all posting evidence is rebuilt by the server.

Only an explicit input calendar can change the interpretation of a submitted date. NewLotForm normalizes it to a Gregorian date before the confirmation payload is created. The display language, theme, calendar cookie and presentation cache never enter allocation, expiry or disposal calculations. Movement timestamps are localized once in movement_row before the date is selected. No timezone offset is applied to an expiration date.

### Release safeguards

After acquiring the writer lock, the operation reads the unexpired database login, checks the user and configured authentication backend, and compares the stored session authentication hash to the freshly loaded active account using Django's constant-time comparison. It then verifies the grants and any ticket. Revocation before lock acquisition prevents preview and posting. The dashboard keeps its consistent snapshot and returns localized HTTP 503 on SQLite busy or locked errors after the transaction unwinds. Other database errors are kept distinct. No mutation is retried automatically.

Registers apply literal substring search with SQLite INSTR after Unicode case folding. Query parameters carry exact identifiers and the page discloses each effective item or batch scope. Numeric detail keys and preview pages accept positive decimal digits within a signed 64-bit bound. Technical labels escape ambiguous whitespace for display. See the [web guide](WEB_SETUP.md#operational-workspace) and [regressions](../inventory/test_release.py).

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

The D7 baseline retained all matches and rendered all summary rows. The [current web measurements](FRONTEND.md#release-verification) cover paged results and bounded FEFO presentation. Arbitrary substring search still scans the catalog. Establish measured volume limits before larger deployments.

### Exact stock summaries and business date validation

The inventory app registers StockSum on each Django SQLite connection. SQLite groups and filters in one SELECT. The accumulator adds nonnegative quantities as Python integers. In-range results use SQLite INTEGER. Larger results use fixed-width decimal bytes, ordered above any representable integer minimum in SQLite's storage-class ordering. Django converts both representations to Python integers. This supports the available-stock HAVING comparison and an empty catalog item without a second read, exception recovery or additional transaction. Use these annotations for the documented report operations. New SQL arithmetic or comparisons with oversized parameters need their own representation and tests.

At application initialization the inventory app resolves the business timezone with ZoneInfo. Subsequent calls reuse the resolved zone. An unknown identifier fails startup. If even UTC is unavailable, the error points to the IANA data installation. Windows uses the pinned tzdata package. See the [D7 measurements and limitations](RELEASE_NOTES_0.4.0.md).
