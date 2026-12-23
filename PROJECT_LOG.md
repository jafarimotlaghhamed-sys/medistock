# MediStock - Development Log

Earlier session entries describe the project at the recorded date. Current plans are in the [roadmap](ROADMAP.md).

## Session 01 - 2026-12-06

### Completed
- Created the GitHub repository.
- Cloned the repository locally.
- Created the initial project structure.
- Created the feature/project-setup branch.
- Implemented and tested the application entry point.
- Created the project documentation.

### Current Technologies
- Python
- Git
- GitHub

### Decisions
- Start with a command-line application.
- Use object-oriented programming.
- Add CSV storage before database integration.
- Develop features in separate Git branches.
- Use fictional medical inventory data only.

### Next Steps
- Implement the main menu.
- Create the MedicalItem class.
- Implement inventory management.
- Add input validation.

### Current Status
Initial project setup completed.


## Session 01 - Inventory Management

### Completed
- Implemented the interactive main menu.
- Created the MedicalItem class.
- Created the Inventory class.
- Implemented item creation.
- Implemented in-memory inventory storage.
- Implemented item listing.
- Successfully tested multiple items.

### Current Limitations
- Items are lost when the application closes.
- Input validation is not implemented yet.
- Duplicate item IDs are not prevented.

### Next Steps
- Search items by ID.
- Update stock quantities.
- Delete items.
- Implement stock alerts.

## Session 01 - Final Progress
Date: 2026-12-06

### Completed
- Implemented the interactive CLI menu.
- Created the MedicalItem class.
- Created the Inventory class.
- Implemented item registration.
- Implemented inventory listing.
- Implemented item search by ID.
- Implemented stock quantity updates.
- Implemented item deletion.
- Manually tested the implemented features.

### Current Project Structure
- src/main.py: User interface and menu.
- src/medical_item.py: Medical item model.
- src/inventory.py: Inventory management logic.

### Concepts Applied
- Python functions
- Classes and objects
- Constructors and self
- Lists and list methods
- Loops and conditions
- Return values
- Module imports
- Git branches and commits
- GitHub pull requests

### Known Limitations
- Inventory data is stored only in memory.
- Duplicate item IDs are allowed.
- Negative quantities are not prevented.
- Invalid numeric input can crash the application.
- Expiration dates are not validated.
- Stock and expiration alerts are not implemented.

### Next Session
- Implement low stock alerts.
- Implement expiration date alerts.
- Add input validation.
- Prevent duplicate item IDs.
- Start CSV-based persistent storage.

### Status
Core CLI inventory operations implemented.

## Session 02 - Inventory Alerts

### Completed
- Implemented low stock detection.
- Implemented expiration date calculation.
- Added alerts for expired items.
- Added alerts for items expiring within 30 days.
- Added expiration alerts to the main menu.
- Tested both alert features.

### Concepts Applied
- Boolean expressions
- Date calculations with datetime
- Exception handling
- Conditional statements

### Next Steps
- Prevent duplicate item IDs.
- Validate user input.
- Implement CSV storage.


## Session 02 - CLI Completion
Date: 2026-12-06

### Completed
- Low stock alerts.
- Expiration date alerts.
- Duplicate ID prevention.
- User input validation.
- Persistent CSV storage.
- Automatic loading and saving.
- Full item editing with optional fields.
- Safe file replacement.
- Basic file error handling.
- Manual testing of CLI features.

### Project Structure
- src/main.py: Application interface.
- src/medical_item.py: Medical item model.
- src/inventory.py: Inventory management.
- src/validators.py: Input validation.
- src/storage.py: CSV storage.

### Current Version
v0.1.0 - Initial CLI version

### Known Limitations
- Single-user application.
- No database integration.
- No authentication.
- No batch management.
- Failed saves do not roll back memory changes.
- Automated testing is pending.

### Next Steps
- Implement automated tests.
- Learn SQL and SQLite.
- Replace CSV storage with a database.
- Implement batch management.
- Implement FEFO stock management.
- Develop a Django web application.


## Session 03 - Automated Testing
Date: 2026-12-07

### Completed
- Created Python virtual environment.
- Installed and configured pytest.
- Implemented 22 automated tests.
- Tested medical item creation.
- Tested stock and expiration calculations.
- Tested inventory CRUD operations.
- Tested duplicate ID prevention.
- Tested CSV saving and loading.
- Tested input validation.
- Tested file error handling.
- Recorded project dependencies.

### Test Results
22 passed, 0 failed.

### Next Steps
- Learn SQL fundamentals.
- Design the MediStock database.
- Integrate SQLite with Python.
- Replace CSV storage with database storage.
- Implement batch management.
- Implement FEFO inventory management.
## 2026-12-14 — SQLite Database Integration (v0.2.0)

### Completed

- Created feature/sqlite-database branch.
- Implemented SQLite database initialization.
- Created inventory table with database constraints.
- Implemented SQL-based CRUD operations.
- Migrated existing CSV inventory data to SQLite.
- Created DatabaseInventory class.
- Connected the CLI to SQLite.
- Optimized low stock and expiration queries.
- Added stock shortage calculations.
- Improved expiration warning messages.
- Implemented database error handling.
- Updated existing automated tests.
- Added database and migration tests.
- Added integration and persistence tests.
- Successfully passed all 36 automated tests.
- Updated .gitignore to protect local inventory data.
- Removed trailing whitespace.
- Updated README.md.

### Test Results

- Total tests: 36
- Passed: 36
- Failed: 0

### Current Status

### Current Status

- SQLite integration completed.
- All 36 local automated tests passed.
- Changes merged into main.
- Release v0.2.0 published successfully.

### Next Development Phase

- Batch and lot management.
- Multiple expiration dates per medical item.
- Stock movement tracking.
- FEFO inventory management.


## 2026-12-15 — v0.3.0 release preparation

The batch API, ledger, CLI and offline migration procedure passed 186 tests. Local cutover preserved catalog metadata, balances and expirations. Read-only reports passed after reopening. See the [release notes](docs/RELEASE_NOTES_0.3.0.md).

## Tasks 07–11 — From CLI inventory to a Django backend

| Package | Implementation and evidence |
|---|---|
| 07 · Web foundation | Django uses a separate SQLite database and a custom user model from its first migration. Session authentication and language selection support English, German and Persian, including RTL layout. Seven Django tests passed alongside the 186 CLI tests. |
| 08 · Inventory transactions | Catalog items, batches and stock movements became ORM models. Atomic services update balances and append history together. A rehearsal checked a synthetic legacy snapshot against the imported rows before recording its digest. The Django suite grew to 22 passing tests. |
| 09 · Ledger and read access | SQLite triggers guard posted movements against update, deletion and identity replacement. Operational writes recheck the actor and permission inside the transaction. FEFO uses ordered pages of 128 and rolls back an unsuccessful allocation. The authorized summary became the first web consumer. The Django suite reached 38 passing tests. |
| 10A · Numerical and date boundaries | Exact aggregation handles multiple valid batches whose combined quantity exceeds the signed 64-bit range. One query preserves a consistent view of available and blocked stock. Django validates the IANA business timezone at startup. UTC remains the default. |
| 10B · Recovery and acceptance | A live-WAL backup rehearsal recovered committed records, permissions and ledger guards. Headless Edge checked synthetic rows and keyboard access in three languages at two viewport sizes. The candidate passed 45 Django and 186 CLI tests. |

Five measured repetitions on 4,000 synthetic items put median Unicode casefold search at 17.8 ms and a 129-batch FEFO withdrawal at 166.2 ms. Exact aggregation took 168.2 ms versus 125.5 ms for native SUM. The exact runs ranged from 132.3 to 367.7 ms. Both queries used one SQL call and peaked at 3.56 MiB of traced Python allocations. These measurements describe the local Windows fixture. See the [benchmark results](docs/RELEASE_NOTES_0.4.0.md).

Task 11 verified that the 88 public files matched the Task 10 checkpoint before release editing and that the four protected database digests still matched. In an isolated release copy, 186 CLI and 45 Django tests passed. An authorized request displayed the exact total of 9,223,372,036,854,777,009 units, including 1,200 blocked units. Both translation catalogs matched their compiled sources. The publication workflow repeats the tests from the committed archive and compares the merged tree with the tested tree before tagging. Production deployment still requires organization-scoped permissions, PostgreSQL validation, secure deployment, monitoring and larger workload tests.

## 2026-12-17 — Task 12A + 12B, project agent skills

The A/B and C/D entries below preserve their original checkpoints. Their pending actions describe those dates. The [current handoff](docs/HANDOFF.md) records the owner review after Task 12F.

The harness branch starts at the published v0.4.0 main commit `520c811`. We inspected ECC 2.2.3 at `212717e508c9a0f30032cda16d192cc5c3fa976b` and adapted its research, verification and evaluation workflows to the existing inventory contracts and Windows test environment. Eight project skills use the existing decision log and handoff for recovery. No runtime package, hook or MCP server was installed. See the [harness guide](docs/AGENT_HARNESS.md) for attribution and invocation examples.

The extension session catalog and the bundled app server listed all eight skills. The isolated application suites passed 186 CLI and 45 Django tests. System, migration and dependency checks passed, and the four protected legacy digests matched Task 11. Independent IDE invocation, behavioral evaluation and owner acceptance remain open for Task 12C. Token usage was unavailable.

## 2026-12-18 — Task 12C/D, harness validation and project learning

Reviewed eight discoverable skill definitions against the v0.4.0 contracts. Corrected the SQLite contention guidance and clarified proportional verification for document edits. The existing lesson index now points to approved decisions, tested behavior and historical observations. Private candidates need independent evidence assessment and explicit owner approval for promotion. D21 schedules comprehensive independent audits before publication while keeping critical checks in daily work.

In an isolated manifest copy, 186 CLI and 45 Django tests passed, including competing withdrawals and failed imports. Django system and migration checks and pip check passed. All four protected legacy digests matched Task 11. The SQLite backend omitted FOR UPDATE from the inspected query. Explicit file-based use and catalog discovery were observed. Fresh IDE selection and owner acceptance remain open. See the [handoff](docs/HANDOFF.md) for reproduction and the Task 14 starting point.

## 2026-12-18 — Task 12F, tooling package prepared for owner review

The owner reported passes for explicit discovery, implicit skill use, a documentation-only control and controlled recovery. The [handoff](docs/HANDOFF.md) records the original criteria and remaining evidence gaps. The owner approved REV-02 as a scoped review practice. All eight definitions validated; the isolated CLI and Django suites passed 186 and 45 tests. Django system and migration checks and dependency checks passed. The owner review precedes any authorization for Task 14 planning.

## 2026-12-18 — Task 12G, owner acceptance

The owner accepted PASS WITH LIMITATIONS and authorized a pull request for the development tooling. The Task 12F evidence and its original scope remain the basis for acceptance.

## 2026-12-19 — Task 12H closure

PR #11 merged into main at `fd033192e070bd2fd3ada46ddc553ec9631512ee` with the reviewed tree. Task 12 closed with the owner's PASS WITH LIMITATIONS verdict. D21's dedicated independent pre-release audit starts with application v0.5.0. The [handoff](docs/HANDOFF.md) preserves the evidence boundaries and the starting point for Task 14 planning.

## 2026-12-19 — Tasks 14A–C, Emerald Nexus frontend foundation

Recovered the original brief, feature checkout, baseline test evidence and protected-file digests. The fourteen-workflow matrix distinguishes existing services, current web access and future integration. The synthetic review server and the Django application share local assets and templates. Resumption connected invalid language submissions to the localized 400 page, added row headers to the live summary and verified focus on a successful receipt preview. The final synthetic suites passed 186 CLI and 54 Django tests. Browser, translation and accessibility evidence is in the [frontend contract](docs/FRONTEND.md). Package 1 is ready for owner review with human screen-reader and device verification outstanding. Package 2 requires the owner's decision.


## 2026-12-19 — Controlled development autonomy

The owner authorized routine reversible operations within explicitly approved tasks. The local project instructions and D23 preserve separate authority for sensitive changes, Git integration and publication. Host approval controls remain independently enforced. Package 1 remains ready for owner review.

## 2026-12-20 — Task 14C.1 visual refinement and acceptance checks

Resumed the dedicated login, brand, dashboard and responsive lot presentation at the interrupted browser check. The final browser run covered 84 locale, theme and width combinations and exited 0 after the German precision, zoom and keyboard checks. The isolated final application passed 186 CLI and 55 Django tests. Both translation catalogs reproduced exactly. The [frontend review](docs/FRONTEND.md#task-14c1-final-review--2026-12-20) records the asset cost, measurements and remaining device and assistive-technology limits. Engineering verdict: **PASS WITH LIMITATIONS**, pending owner visual review before Package 2.

## 2026-12-21 — Package 2, Task 14D and 14E

Recovered the owner brief and the working dashboard, registers, operation forms, shared FEFO planner and session-backed confirmation protocol. Review fixed Unicode search, whitespace-only catalog metadata, changed item identity after preview, multi-page allocation disclosure, command layout and Persian quantity presentation. The final suite passed 186 CLI and 68 Django tests. Chrome completed a genuine two-tab stale issue followed by a fresh multi-lot issue; all seven movements reconciled with exact balances. A matched local measurement put the first catalog, lot and history pages at six SELECTs each. See the [operational review](docs/FRONTEND.md#package-2-operational-review) for timings, sizes, device limitations and evidence. Six protected files matched their starting digests. Engineering verdict **PASS WITH LIMITATIONS**. The next decision belongs to the owner.

## 2026-12-22 — Package 3 and preparation for Package 4

Recovered the accepted Package 2 application and used the owner-approved unified instruction for 14F, 14G and the design and calendar addendum. Refined the workspace and command dialog, activated eleven languages and added bounded dual dates with Gregorian normalization. Cross-source disagreement limited the supported lunar years to 1402–1500 AH. Rechecked login validity inside the transaction and invalidated rejected stale tickets to prevent their reuse after a balance returns to its former value.

The isolated implementation passed 186 CLI and 80 Django tests. Chrome covered 1,309 operational combinations and 77 sign-in checks. Seven movements reconciled and six protected digests matched. The [evidence](docs/FRONTEND.md#package-3-operational-review) includes measurements at 100, 1,000 and 10,000 items. Engineering verdict **PASS WITH LIMITATIONS**, pending owner review of visuals, native language and manual accessibility and device limits. The [draft inventory and review guide](docs/PACKAGE4_READINESS.md) prepare a separate D21 session. No new dependency, permanent lesson, Git integration or release.

## 2026-12-23 — Package 4 / Task 14H

Completed the interrupted independent D21 assessment on the preserved initial source. Corrected ten confirmed findings, including transaction-time session revocation and visually ambiguous identifiers. The final implementation passed 186 CLI and 89 Django tests with synthetic data. Chrome and Edge reconciled all seven movements in separate runs. See the [release decision](docs/PACKAGE4_READINESS.md#release-decision) and [operational evidence](docs/FRONTEND.md#release-verification). Adopted owner-approved lightweight reporting under D26. Owner acceptance of the stated limitations and explicit publication authority remain pending.
