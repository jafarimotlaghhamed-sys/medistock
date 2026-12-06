# MediStock - Development Log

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

