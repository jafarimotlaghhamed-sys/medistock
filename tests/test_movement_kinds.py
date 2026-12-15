from contextlib import closing
from datetime import date, timedelta
import sqlite3

import pytest

import database
from medical_item import MedicalItem


@pytest.fixture
def movement_db(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_PATH", tmp_path / "movements.db")
    database.initialize_database()
    future = (date.today() + timedelta(days=100)).isoformat()
    for item_id, quantity in [("2001", 100), ("2002", 0)]:
        item = MedicalItem(item_id, "Test item", "Supplies", quantity, 10, future)
        assert database.insert_item(item)
    return future


def assert_empty_migration(version=0):
    assert database.get_batches_by_item("2001") == []
    assert database.get_batches_by_item("2002") == []
    assert database.get_stock_movements() == []
    with closing(database.get_connection()) as connection:
        assert connection.execute("PRAGMA user_version").fetchone() == (version,)


def test_database_connection(tmp_path, monkeypatch):
    path = tmp_path / "connection.db"
    monkeypatch.setattr(database, "DB_PATH", path)
    for _ in range(2):
        with closing(database.get_connection()) as connection:
            assert isinstance(connection, sqlite3.Connection)
            assert connection.execute("PRAGMA foreign_keys").fetchone() == (1,)
    assert path.is_file()


def test_movement_kind_classification(movement_db):
    batch = database.receive_new_batch("2001", "A", 100, movement_db, "Delivery")
    assert database.stock_in(batch, 20, "Restock") is True
    assert database.stock_out(batch, 10, "Request") is True
    assert database.stock_out_fefo("2001", 15, "Ward request") == [(batch, 15)]
    expired_date = (date.today() - timedelta(days=1)).isoformat()
    expired = database.receive_new_batch("2001", "B", 30, expired_date, "Returned")
    assert database.dispose_expired_batch(expired, 20, "Expired") is True
    assert database.get_total_stock("2001") == 105

    history = database.get_stock_movements("2001")
    assert [(row[4], row[5], row[8]) for row in history] == [
        ("OUT", 20, "DISPOSAL"),
        ("IN", 30, "RECEIPT"),
        ("OUT", 15, "ISSUE"),
        ("OUT", 10, "ISSUE"),
        ("IN", 20, "RECEIPT"),
        ("IN", 100, "RECEIPT"),
    ]
    assert history[0][6] == "DISPOSAL: Expired"


def test_migration_opening_balance(movement_db):
    with closing(database.get_connection()) as connection, connection:
        connection.execute("UPDATE items SET expiration_date = ? WHERE item_id = ?",
                           (movement_db.replace("-", ""), "2001"))
    assert database.migrate_legacy_batches() == 2
    assert database.migrate_legacy_batches() == 0
    for item_id, quantity in [("2001", 100), ("2002", 0)]:
        batch, = database.get_batches_by_item(item_id)
        assert (batch.quantity, batch.lot_number, batch.expiration_date) == (
            quantity, "LEGACY-UNKNOWN", movement_db
        )
    movement, = database.get_stock_movements()
    assert movement[1] == "2001"
    assert movement[3:7] == (
        "LEGACY-UNKNOWN", "IN", 100, "Opening balance from legacy database"
    )
    assert movement[8] == "OPENING_BALANCE"
    with closing(database.get_connection()) as connection:
        assert connection.execute("PRAGMA user_version").fetchone() == (1,)


def test_migration_rollback(movement_db):
    with closing(database.get_connection()) as connection, connection:
        connection.execute("UPDATE items SET quantity = 50 WHERE item_id = '2002'")
        connection.execute("""
            CREATE TRIGGER reject_second_balance BEFORE INSERT ON stock_movements
            WHEN NEW.movement_kind = 'OPENING_BALANCE' AND NEW.quantity = 50
            BEGIN
                SELECT RAISE(ABORT, 'Second opening balance rejected');
            END
        """)
    with pytest.raises(sqlite3.IntegrityError, match="Second opening balance rejected"):
        database.migrate_legacy_batches()
    assert_empty_migration()


def test_migration_invalid_expiration(movement_db):
    with closing(database.get_connection()) as connection, connection:
        connection.execute("UPDATE items SET expiration_date = 'invalid' WHERE item_id = '2002'")
    with pytest.raises(ValueError):
        database.migrate_legacy_batches()
    assert_empty_migration()


def test_migration_rejects_existing_batches(movement_db):
    batch = database.receive_new_batch("2001", "A", 50, movement_db, "Delivery")
    history = database.get_stock_movements()
    with pytest.raises(ValueError, match="Batches table is not empty"):
        database.migrate_legacy_batches()
    existing, = database.get_batches_by_item("2001")
    assert (existing.batch_id, existing.quantity) == (batch, 50)
    assert database.get_batches_by_item("2002") == []
    assert len(history) == 1
    assert database.get_stock_movements() == history
    with closing(database.get_connection()) as connection:
        assert connection.execute("PRAGMA user_version").fetchone() == (0,)


def test_migration_rejects_unsupported_version(movement_db):
    with closing(database.get_connection()) as connection:
        connection.execute("PRAGMA user_version = 2")
    with pytest.raises(ValueError, match="Unsupported database version"):
        database.migrate_legacy_batches()
    assert_empty_migration(version=2)


def test_movement_schema_upgrade(movement_db):
    batch = database.insert_batch("2001", "OLD", 3, movement_db)
    with closing(database.get_connection()) as connection, connection:
        connection.execute("DROP TABLE stock_movements")
        connection.execute("""
            CREATE TABLE stock_movements (
                movement_id INTEGER PRIMARY KEY AUTOINCREMENT,
                batch_id INTEGER NOT NULL REFERENCES batches(batch_id),
                movement_type TEXT NOT NULL CHECK (movement_type IN ('IN', 'OUT')),
                quantity INTEGER NOT NULL CHECK (quantity > 0),
                reason TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)
        connection.execute("""
            INSERT INTO stock_movements (batch_id, movement_type, quantity, reason)
            VALUES (?, 'OUT', 1, 'DISPOSAL: historical note')
        """, (batch,))
        original = connection.execute("SELECT * FROM stock_movements").fetchone()
    database.initialize_database()
    database.initialize_database()
    with closing(database.get_connection()) as connection:
        assert connection.execute("SELECT * FROM stock_movements").fetchall() == [
            (*original, "UNCLASSIFIED")
        ]
    row, = database.get_stock_movements()
    assert row[7:] == (original[-1], "UNCLASSIFIED")


@pytest.mark.parametrize(("direction", "kind"), [
    ("IN", "RECEIPT"), ("IN", "OPENING_BALANCE"), ("IN", "UNCLASSIFIED"),
    ("OUT", "ISSUE"), ("OUT", "DISPOSAL"), ("OUT", "UNCLASSIFIED"),
])
def test_valid_movement_pair(movement_db, direction, kind):
    batch = database.insert_batch("2001", "A", 0, movement_db)
    with closing(database.get_connection()) as connection, connection:
        database.record_stock_movement(connection, batch, direction, 1, "Test", kind)
    movement, = database.get_stock_movements()
    assert (movement[4], movement[8]) == (direction, kind)


@pytest.mark.parametrize(("direction", "kind"), [
    ("IN", "ISSUE"), ("IN", "DISPOSAL"), ("OUT", "RECEIPT"),
    ("OUT", "OPENING_BALANCE"), ("OTHER", "UNCLASSIFIED"), ("IN", "UNKNOWN"),
])
def test_invalid_movement_pair(movement_db, direction, kind):
    batch = database.insert_batch("2001", "A", 0, movement_db)
    with closing(database.get_connection()) as connection:
        with pytest.raises(ValueError, match="Invalid movement type and kind"):
            database.record_stock_movement(connection, batch, direction, 1, "Test", kind)
        assert connection.execute("SELECT COUNT(*) FROM stock_movements").fetchone() == (0,)
