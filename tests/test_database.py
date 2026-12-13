import sqlite3
import pytest
import database

from medical_item import MedicalItem


@pytest.fixture
def test_db(tmp_path, monkeypatch):
    db_path = tmp_path / "test_inventory.db"

    monkeypatch.setattr(database, "DB_PATH", db_path)

    database.initialize_database()

    return db_path


def test_initialize_database(test_db):
    assert test_db.exists()

    connection = sqlite3.connect(test_db)

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT name FROM sqlite_master
            WHERE type = 'table' AND name = 'items'
        """)

        result = cursor.fetchone()

        assert result == ("items",)

    finally:
        connection.close()


def test_insert_item(test_db):
    item = MedicalItem(
        "201",
        "Propofol",
        "Anesthesia",
        100,
        20,
        "2030-12-31"
    )

    result = database.insert_item(item)

    assert result is True

    items = database.get_all_items()

    assert len(items) == 1
    assert items[0].item_id == "201"
    assert items[0].name == "Propofol"
    assert items[0].quantity == 100
def test_duplicate_item(test_db):
    item = MedicalItem(
        "201", "Propofol", "Anesthesia",
        100, 20, "2030-12-31"
    )

    assert database.insert_item(item) is True
    assert database.insert_item(item) is False
    assert len(database.get_all_items()) == 1

def test_search_item(test_db):
    item = MedicalItem(
        "202", "Ketamine", "Anesthesia",
        50, 10, "2030-12-31"
    )

    database.insert_item(item)

    result = database.search_item("202")

    assert result is not None
    assert result.name == "Ketamine"
    assert result.quantity == 50


def test_search_nonexistent_item(test_db):
    result = database.search_item("999")

    assert result is None

def test_update_item(test_db):
    item = MedicalItem(
        "203", "Midazolam", "Anesthesia",
        50, 10, "2030-12-31"
    )

    database.insert_item(item)

    result = database.update_item(
        "203",
        "Midazolam",
        "Sedation",
        100,
        20,
        "2031-12-31"
    )

    assert result is True

    updated_item = database.search_item("203")

    assert updated_item.category == "Sedation"
    assert updated_item.quantity == 100
    assert updated_item.min_stock == 20
    assert updated_item.expiration_date == "2031-12-31"
def test_delete_item(test_db):
    item = MedicalItem(
        "204", "Propofol", "Anesthesia",
        100, 20, "2030-12-31"
    )

    database.insert_item(item)

    assert database.delete_item("204") is True
    assert database.search_item("204") is None


def test_delete_nonexistent_item(test_db):
    assert database.delete_item("999") is False

def test_negative_quantity(test_db):
    item = MedicalItem(
        "205", "Ketamine", "Anesthesia",
        -10, 20, "2030-12-31"
    )

    assert database.insert_item(item) is False
    assert len(database.get_all_items()) == 0

def test_low_stock_items(test_db):
    item1 = MedicalItem(
        "206", "Propofol", "Anesthesia",
        5, 20, "2030-12-31"
    )

    item2 = MedicalItem(
        "207", "Ketamine", "Anesthesia",
        100, 20, "2030-12-31"
    )

    item3 = MedicalItem(
        "208", "Midazolam", "Anesthesia",
        20, 20, "2030-12-31"
    )

    database.insert_item(item1)
    database.insert_item(item2)
    database.insert_item(item3)

    results = database.get_low_stock_items()

    assert len(results) == 2
    assert results[0].item_id == "206"
    assert results[1].item_id == "208"

def test_expiring_items(test_db):
    from datetime import date, timedelta

    today = date.today()

    expired = (today - timedelta(days=5)).isoformat()
    expiring_soon = (today + timedelta(days=10)).isoformat()
    boundary = (today + timedelta(days=30)).isoformat()
    valid = (today + timedelta(days=31)).isoformat()

    database.insert_item(MedicalItem(
        "301", "Propofol", "Anesthesia",
        50, 10, expired
    ))

    database.insert_item(MedicalItem(
        "302", "Ketamine", "Anesthesia",
        50, 10, expiring_soon
    ))

    database.insert_item(MedicalItem(
        "303", "Midazolam", "Anesthesia",
        50, 10, boundary
    ))

    database.insert_item(MedicalItem(
        "304", "Fentanyl", "Anesthesia",
        50, 10, valid
    ))

    results = database.get_expiring_items()

    assert len(results) == 3
    assert results[0].item_id == "301"
    assert results[1].item_id == "302"
    assert results[2].item_id == "303"

def test_csv_migration(test_db, tmp_path, monkeypatch):
    import storage
    import migration

    csv_path = tmp_path / "inventory.csv"

    monkeypatch.setattr(storage, "FILE_PATH", csv_path)
    monkeypatch.setattr(migration, "DB_PATH", test_db)

    item = MedicalItem(
        "401", "Propofol", "Anesthesia",
        100, 20, "2030-12-31"
    )

    storage.save_items([item])

    migration.migrate_csv_to_database()

    results = database.get_all_items()

    assert len(results) == 1
    assert results[0].item_id == "401"
    assert results[0].name == "Propofol"
    assert results[0].quantity == 100
    assert results[0].min_stock == 20
    assert results[0].category == "Anesthesia"
    assert results[0].expiration_date == "2030-12-31"
    assert csv_path.exists()

    migration.migrate_csv_to_database()

    assert len(database.get_all_items()) == 1