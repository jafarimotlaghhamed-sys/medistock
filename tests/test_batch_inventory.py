from collections import Counter
from datetime import date, timedelta
import sqlite3

import pytest

import database
import migration
from catalog import CatalogItem
from database_inventory import DatabaseInventory
from medical_item import MedicalItem


def future(days):
    return (date.today() + timedelta(days=days)).isoformat()


@pytest.fixture
def isolated_db(tmp_path, monkeypatch):
    path = tmp_path / "catalog.db"
    monkeypatch.setattr(database, "DB_PATH", path)
    monkeypatch.setattr(migration, "DB_PATH", path)
    database.initialize_database()
    return path


@pytest.fixture
def inventory(isolated_db):
    assert database.migrate_legacy_batches() == 0
    return DatabaseInventory.for_batches()


def test_catalog_queries_and_empty_item(inventory):
    first = inventory.create_catalog_item("A", "Gauze", "Supplies", 0)
    second = inventory.create_catalog_item("B", "Tape", "Supplies", 5)
    assert first == CatalogItem("A", "Gauze", "Supplies", 0)
    assert inventory.get_catalog_item("A") == first
    assert inventory.get_catalog_item("missing") is None
    assert inventory.list_catalog_items() == [first, second]
    assert inventory.search_catalog_items("gAU") == [first]
    assert inventory.search_catalog_items("supplies") == [first, second]
    assert inventory.search_catalog_items("missing") == []
    assert inventory.get_stock_summary("A")[4:] == (0, 0, 0)
    assert inventory.get_stock_summary("missing") is None
    assert inventory.get_batches_by_item("A") == []
    assert inventory.get_batch_expiration_alerts() == []
    assert inventory.get_stock_movements() == []


@pytest.mark.parametrize("values", [
    (" ", "Gauze", "Supplies", 1), (12, "Gauze", "Supplies", 0),
    ("A", None, "Supplies", 1), ("A", "Gauze", "", 0),
    ("A", "Gauze", "Supplies", True), ("A", "Gauze", "Supplies", -1),
    ("A", "Gauze", "Supplies", 1.5),
])
def test_invalid_metadata(inventory, values):
    with pytest.raises(ValueError):
        inventory.create_catalog_item(*values)
    with pytest.raises(ValueError):
        inventory.update_catalog_item(*values)
    assert inventory.list_catalog_items() == []


def test_duplicate_and_safe_deletion(inventory):
    inventory.create_catalog_item("A", "Gauze", "Supplies", 0)
    with pytest.raises(sqlite3.IntegrityError):
        inventory.create_catalog_item("A", "Tape", "Supplies", 5)
    assert inventory.get_catalog_item("A").name == "Gauze"
    assert inventory.delete_catalog_item("A")
    assert not inventory.delete_catalog_item("A")
    assert not inventory.update_catalog_item("A", "Tape", "Supplies", 5)


def test_update_metadata_only(inventory):
    inventory.create_catalog_item("A", "Gauze", "Supplies", 0)
    inventory.receive_new_batch("A", "LOT", 5, future(60), "Received")
    original, = inventory.get_batches_by_item("A")
    history = inventory.get_stock_movements("A")
    with pytest.raises(TypeError):
        inventory.update_catalog_item("A", "New", "Dressings", 2, quantity=99)
    with pytest.raises(TypeError):
        inventory.update_catalog_item("A", "New", "Dressings", 2, expiration_date=future(1))
    assert inventory.update_catalog_item("A", "New", "Dressings", 2)
    assert inventory.get_catalog_item("A") == CatalogItem("A", "New", "Dressings", 2)
    updated, = inventory.get_batches_by_item("A")
    assert vars(updated) == vars(original)
    # History joins the current catalog name; the stored event fields stay stable.
    row, = inventory.get_stock_movements("A")
    assert row == (*history[0][:2], "New", *history[0][3:])


def test_inventory_lifecycle(inventory):
    inventory.create_catalog_item("A", "Gauze", "Supplies", 6)
    early = inventory.receive_new_batch("A", "EARLY", 8, future(5), "Delivery")
    later = inventory.receive_new_batch("A", "LATER", 9, future(60), "Delivery")
    blocked = inventory.receive_new_batch("A", "TODAY", 4, future(0), "Return")
    inventory.stock_in(early, 2, "Additional delivery")
    assert inventory.stock_out(later, 2, "Ward request")
    assert inventory.stock_out_fefo("A", 11, "Ward request") == [(early, 10), (later, 1)]
    with pytest.raises(ValueError):
        inventory.stock_out(blocked, 1, "Request")
    assert inventory.dispose_expired_batch(blocked, 1, "Expired")
    summary = inventory.get_stock_summary("A")
    assert (summary.total_stock, summary.available_stock, summary.blocked_stock) == (9, 6, 3)
    assert inventory.get_low_stock_alerts() == [summary]
    assert [row[3] for row in inventory.get_batch_expiration_alerts()] == ["TODAY"]
    history = inventory.get_stock_movements("A")
    assert [row[8] for row in history] == [
        "DISPOSAL", "ISSUE", "ISSUE", "ISSUE", "RECEIPT", "RECEIPT", "RECEIPT", "RECEIPT"
    ]
    ledger = Counter()
    for row in history:
        ledger[row[3]] += row[5] if row[4] == "IN" else -row[5]
    reopened = DatabaseInventory.for_batches()
    assert reopened.get_stock_summary("A") == summary
    assert reopened.get_stock_movements("A") == history
    quantities = {b.lot_number: b.quantity for b in reopened.get_batches_by_item("A")}
    assert quantities == dict(ledger) == {"EARLY": 0, "LATER": 6, "TODAY": 3}


def test_deletion_preserves_exhausted_batch(inventory):
    inventory.create_catalog_item("A", "Gauze", "Supplies", 0)
    batch = inventory.receive_new_batch("A", "LOT", 3, future(30), "Delivery")
    inventory.stock_out(batch, 3, "Request")
    history = inventory.get_stock_movements()
    with pytest.raises(ValueError, match="with batches"):
        inventory.delete_catalog_item("A")
    assert inventory.get_catalog_item("A") is not None
    assert inventory.get_batches_by_item("A")[0].quantity == 0
    assert inventory.get_stock_movements() == history


def test_legacy_transition(isolated_db):
    legacy = DatabaseInventory()
    with pytest.raises(sqlite3.OperationalError, match="requires database version 1"):
        DatabaseInventory.for_batches()
    assert legacy.add_item(MedicalItem("A", "Gauze", "Supplies", 10, 5, future(30)))
    with pytest.raises(sqlite3.OperationalError):
        DatabaseInventory.for_batches()
    with pytest.raises(sqlite3.OperationalError):
        database.create_catalog_item("B", "Test", "Supplies", 1)
    assert database.migrate_legacy_batches() == 1
    operational = DatabaseInventory.for_batches()
    assert operational.get_stock_summary("A")[4:] == (10, 10, 0)
    batch, = operational.get_batches_by_item("A")
    operational.stock_out(batch.batch_id, 3, "Request")
    assert operational.get_stock_summary("A").total_stock == 7
    assert [row[8] for row in operational.get_stock_movements()] == ["ISSUE", "OPENING_BALANCE"]
    with pytest.raises(sqlite3.OperationalError):
        DatabaseInventory()
    for operation in (lambda: legacy.update_stock("A", 100), lambda: legacy.delete_item("A"),
                      lambda: legacy.update_item("A", "X", "Y", 9, 1, future(10)),
                      lambda: legacy.add_item(MedicalItem("B", "X", "Y", 2, 1, future(3))),
                      legacy.get_low_stock_items, legacy.get_expiring_items, lambda: legacy.items):
        with pytest.raises(sqlite3.OperationalError):
            operation()
    assert operational.get_stock_summary("A").total_stock == 7


def test_csv_blocked_on_empty_operational_database(inventory, monkeypatch, capsys):
    monkeypatch.setattr(migration, "load_items", lambda: pytest.fail("Legacy CSV was read"))
    migration.migrate_csv_to_database()
    assert "requires database version 0" in capsys.readouterr().out
    assert inventory.list_catalog_items() == []


def test_older_version_one_schema_requires_upgrade(isolated_db):
    with sqlite3.connect(isolated_db) as connection:
        connection.execute("ALTER TABLE stock_movements DROP COLUMN movement_kind")
        connection.execute("PRAGMA user_version = 1")
    connection.close()
    with pytest.raises(sqlite3.OperationalError, match="movement_kind schema upgrade"):
        DatabaseInventory.for_batches()


def test_zero_opening_lot_protected_without_history(isolated_db):
    item = MedicalItem("A", "Gauze", "Supplies", 0, 5, future(30))
    assert database.insert_item(item)
    assert database.migrate_legacy_batches() == 1
    operational = DatabaseInventory.for_batches()
    assert operational.get_stock_movements() == []
    with pytest.raises(ValueError, match="with batches"):
        operational.delete_catalog_item("A")
    batch, = operational.get_batches_by_item("A")
    assert (batch.lot_number, batch.quantity) == ("LEGACY-UNKNOWN", 0)


@pytest.mark.parametrize("method,args", [
    ("receive_new_batch", ("A", None, 1, "2030-01-01", "Delivery")),
    ("stock_in", (True, 1, "Delivery")), ("stock_out", (1, 1, None)),
    ("stock_out_fefo", (" ", 1, "Request")), ("dispose_expired_batch", (0, 2, "Expired")),
    ("get_stock_movements", ("",)), ("search_catalog_items", (" ",)),
])
def test_invalid_adapter_inputs(inventory, method, args):
    with pytest.raises(ValueError):
        getattr(inventory, method)(*args)
    assert inventory.get_stock_movements() == []
