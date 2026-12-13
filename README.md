# MediStock

Hospital Inventory Management System

## Overview

MediStock is a Python-based inventory management
application designed to manage medical supplies
and hospital inventory.

The project is inspired by real-world challenges
in healthcare inventory management.

## Current Features

- Register medical supplies and medications
- Display and search inventory items
- Edit item details and stock quantities
- Delete inventory items
- Low stock alerts
- Expiration date alerts
- Duplicate ID prevention
- User input validation
- Persistent CSV storage
- Automatic data loading and saving
- Safe file replacement
- Basic file error handling

## Technologies

- Python
- Object-oriented programming
- CSV
- Git
- GitHub
- Markdown

## Getting Started

Clone the repository:

    git clone https://github.com/jafarimotlaghhamed-sys/medistock.git

Navigate to the project:

    cd medistock

Run the application:

    python src/main.py

## Project Structure

    medistock/
    ├── src/
    │   ├── main.py
    │   ├── medical_item.py
    │   ├── inventory.py
    │   ├── validators.py
    │   └── storage.py
    ├── data/
    ├── tests/
    ├── README.md
    ├── PROJECT_LOG.md
    └── ROADMAP.md

## Automated Testing

MediStock includes 22 automated tests covering
inventory operations, input validation, expiration
calculations, CSV storage and file error handling.

Install dependencies:

    python -m pip install -r requirements.txt

Run all tests:

    python -m pytest -v

Current test results: 22 passed.



## Future Development

- SQL and SQLite integration
- Batch management
- FEFO inventory management
- User authentication
- Django web application
- Interactive dashboard

## Current Version

v0.1.0 - Initial CLI version

## Disclaimer

This is an educational portfolio project.
It is not intended for clinical or production use.
Only fictional inventory data should be used.

## License

MIT License
## Version 0.2.0 — SQLite Database Integration

### New Features

- SQLite database integration
- Persistent inventory storage
- CSV to SQLite data migration
- SQL-based CRUD operations
- SQL-based low stock alerts
- SQL-based expiration alerts
- Stock shortage calculation
- Expiring item quantity warnings
- Database error handling
- Automated unit and integration testing

### Technology Stack

- Python
- SQLite
- SQL
- Pytest
- Git and GitHub

### Database Migration

To migrate existing CSV inventory data into SQLite:

```bash
python src/migration.py
```

Migration is intended for an empty database.
The original CSV file is preserved.

### Running the Application

```bash
python src/main.py
```

### Running Automated Tests

```bash
python -m pytest -v
```

The project currently includes 36 automated tests.

### Future Development

- Batch and lot management
- FEFO inventory management
- Stock movement history
- Multi-department inventory
- User authentication
- Web-based interface
- Interactive dashboard
