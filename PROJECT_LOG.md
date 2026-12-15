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
