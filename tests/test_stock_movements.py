import sqlite3
import pytest
import database

from medical_item import MedicalItem


@pytest.fixture
def stock_db(tmp_path, monkeypatch):
    db_path = tmp_path / "test_stock.db"

    monkeypatch.setattr(database, "DB_PATH", db_path)

    database.initialize_database()

    item = MedicalItem(
        "1001", "Propofol", "Anesthesia",
        0, 20, "2030-12-31"
    )

    database.insert_item(item)

    batch_id = database.insert_batch(
        "1001", "LOT001", 100, "2030-12-31"
    )

    return batch_id
def test_stock_in_success(stock_db):
    assert database.stock_in(
        stock_db, 30, "Supplier delivery"
    ) is True

    batches = database.get_batches_by_item("1001")

    assert batches[0].quantity == 130

    connection = database.get_connection()

    try:
        result = connection.execute("""
            SELECT batch_id, movement_type,
                   quantity, reason
            FROM stock_movements
        """).fetchone()

        assert result == (
            stock_db,
            "IN",
            30,
            "Supplier delivery"
        )

    finally:
        connection.close()
@pytest.mark.parametrize("quantity", [
    0, -10, 2.5, "20", True
])
def test_invalid_stock_in_quantity(stock_db, quantity):
    with pytest.raises(ValueError):
        database.stock_in(
            stock_db, quantity, "Supplier delivery"
        )

    assert database.get_total_stock("1001") == 100

def test_stock_in_rollback(stock_db):
    connection = database.get_connection()

    try:
        connection.execute("""
            CREATE TRIGGER block_stock_movement
            BEFORE INSERT ON stock_movements
            BEGIN
                SELECT RAISE(
                    ABORT, 'Movement recording failed'
                );
            END;
        """)

        connection.commit()

    finally:
        connection.close()

    with pytest.raises(sqlite3.IntegrityError):
        database.stock_in(
            stock_db, 30, "Supplier delivery"
        )

    assert database.get_total_stock("1001") == 100

    connection = database.get_connection()

    try:
        count = connection.execute(
            "SELECT COUNT(*) FROM stock_movements"
        ).fetchone()[0]

        assert count == 0

    finally:
        connection.close()

def test_receive_new_batch(stock_db):
    batch_id = database.receive_new_batch(
        "1001",
        "LOT002",
        50,
        "2031-12-31",
        "New supplier delivery"
    )

    assert batch_id != stock_db
    assert database.get_total_stock("1001") == 150

    connection = database.get_connection()

    try:
        result = connection.execute("""
            SELECT batch_id, movement_type,
                   quantity, reason
            FROM stock_movements
        """).fetchone()

        assert result == (
            batch_id,
            "IN",
            50,
            "New supplier delivery"
        )

    finally:
        connection.close()


def test_receive_duplicate_batch(stock_db):
    with pytest.raises(sqlite3.IntegrityError):
        database.receive_new_batch(
            "1001",
            "LOT001",
            50,
            "2030-12-31",
            "Supplier delivery"
        )

    assert database.get_total_stock("1001") == 100

    assert len(
        database.get_batches_by_item("1001")
    ) == 1


def test_receive_new_batch_rollback(stock_db):
    connection = database.get_connection()

    try:
        connection.execute("""
            CREATE TRIGGER block_new_movement
            BEFORE INSERT ON stock_movements
            BEGIN
                SELECT RAISE(
                    ABORT, 'Movement recording failed'
                );
            END;
        """)

        connection.commit()

    finally:
        connection.close()

    with pytest.raises(sqlite3.IntegrityError):
        database.receive_new_batch(
            "1001",
            "LOT002",
            50,
            "2031-12-31",
            "Supplier delivery"
        )

    assert database.get_total_stock("1001") == 100

    assert len(
        database.get_batches_by_item("1001")
    ) == 1

@pytest.mark.parametrize("quantity", [30, 100])
def test_stock_out_success(stock_db, quantity):
    assert database.stock_out(
        stock_db, quantity, "Operating room request"
    ) is True

    assert database.get_total_stock("1001") == 100 - quantity

    connection = database.get_connection()

    try:
        result = connection.execute("""
            SELECT batch_id, movement_type, quantity, reason
            FROM stock_movements
        """).fetchone()

        assert result == (
            stock_db,
            "OUT",
            quantity,
            "Operating room request"
        )

    finally:
        connection.close()


@pytest.mark.parametrize("quantity, reason", [
    (0, "Consumption"),
    (-10, "Consumption"),
    (2.5, "Consumption"),
    ("20", "Consumption"),
    (True, "Consumption"),
    (101, "Consumption"),
    (30, "   ")
])
def test_invalid_stock_out(stock_db, quantity, reason):
    with pytest.raises(ValueError):
        database.stock_out(stock_db, quantity, reason)

    assert database.get_total_stock("1001") == 100

    connection = database.get_connection()

    try:
        count = connection.execute(
            "SELECT COUNT(*) FROM stock_movements"
        ).fetchone()[0]

        assert count == 0

    finally:
        connection.close()


def test_stock_out_missing_batch(stock_db):
    with pytest.raises(ValueError, match="Batch not found"):
        database.stock_out(999, 30, "Consumption")

    assert database.get_total_stock("1001") == 100


@pytest.mark.parametrize("days", [-5, 0])
def test_stock_out_expired_batch(stock_db, days):
    from datetime import date, timedelta

    expiration = (
        date.today() + timedelta(days=days)
    ).isoformat()

    connection = database.get_connection()

    try:
        connection.execute("""
            UPDATE batches
            SET expiration_date = ?
            WHERE batch_id = ?
        """, (expiration, stock_db))

        connection.commit()

    finally:
        connection.close()

    with pytest.raises(ValueError, match="Stock out blocked"):
        database.stock_out(stock_db, 30, "Consumption")

    assert database.get_total_stock("1001") == 100


def test_stock_out_rollback(stock_db):
    connection = database.get_connection()

    try:
        connection.execute("""
            CREATE TRIGGER block_stock_out
            BEFORE INSERT ON stock_movements
            BEGIN
                SELECT RAISE(
                    ABORT, 'Movement recording failed'
                );
            END;
        """)

        connection.commit()

    finally:
        connection.close()

    with pytest.raises(sqlite3.IntegrityError):
        database.stock_out(stock_db, 30, "Consumption")

    assert database.get_total_stock("1001") == 100

    connection = database.get_connection()

    try:
        count = connection.execute(
            "SELECT COUNT(*) FROM stock_movements"
        ).fetchone()[0]

        assert count == 0

    finally:
        connection.close()

@pytest.fixture
def fefo_db(stock_db):
    from datetime import date, timedelta

    today = date.today()

    connection = database.get_connection()

    try:
        connection.execute("""
            UPDATE batches
            SET expiration_date = ?
            WHERE batch_id = ?
        """, (
            (today + timedelta(days=10)).isoformat(),
            stock_db
        ))

        connection.commit()

    finally:
        connection.close()

    second_id = database.insert_batch(
        "1001", "LOT002", 50,
        (today + timedelta(days=20)).isoformat()
    )

    third_id = database.insert_batch(
        "1001", "LOT003", 40,
        (today + timedelta(days=30)).isoformat()
    )

    return stock_db, second_id, third_id


def test_fefo_allocation(fefo_db):
    first, second, third = fefo_db

    result = database.stock_out_fefo(
        "1001", 120, "Consumption"
    )

    assert result == [(first, 100), (second, 20)]
    assert database.get_total_stock("1001") == 70

    batches = database.get_batches_by_item("1001")

    assert [b.quantity for b in batches] == [0, 30, 40]


def test_fefo_skips_expired_batches(fefo_db):
    from datetime import date, timedelta

    first, second, third = fefo_db

    connection = database.get_connection()

    try:
        connection.execute("""
            UPDATE batches
            SET expiration_date = ?
            WHERE batch_id = ?
        """, (
            (date.today() - timedelta(days=1)).isoformat(),
            first
        ))

        connection.execute("""
            UPDATE batches
            SET expiration_date = ?
            WHERE batch_id = ?
        """, (date.today().isoformat(), second))

        connection.commit()

    finally:
        connection.close()

    result = database.stock_out_fefo(
        "1001", 30, "Consumption"
    )

    assert result == [(third, 30)]
    assert database.get_total_stock("1001") == 160


def test_fefo_insufficient_valid_stock(fefo_db):
    from datetime import date

    first, second, third = fefo_db

    connection = database.get_connection()

    try:
        connection.execute("""
            UPDATE batches
            SET expiration_date = ?
            WHERE batch_id = ?
        """, (date.today().isoformat(), first))

        connection.commit()

    finally:
        connection.close()

    with pytest.raises(ValueError):
        database.stock_out_fefo(
            "1001", 100, "Consumption"
        )

    assert database.get_total_stock("1001") == 190


def test_fefo_same_expiration(fefo_db):
    first, second, third = fefo_db

    connection = database.get_connection()

    try:
        connection.execute("""
            UPDATE batches
            SET expiration_date = (
                SELECT expiration_date
                FROM batches
                WHERE batch_id = ?
            )
            WHERE batch_id = ?
        """, (first, second))

        connection.commit()

    finally:
        connection.close()

    result = database.stock_out_fefo(
        "1001", 120, "Consumption"
    )

    assert result == [(first, 100), (second, 20)]


def test_fefo_rollback(fefo_db):
    connection = database.get_connection()

    try:
        connection.execute("""
            CREATE TRIGGER block_fefo_movement
            BEFORE INSERT ON stock_movements
            WHEN NEW.quantity = 20
            BEGIN
                SELECT RAISE(
                    ABORT, 'Movement recording failed'
                );
            END;
        """)

        connection.commit()

    finally:
        connection.close()

    with pytest.raises(sqlite3.IntegrityError):
        database.stock_out_fefo(
            "1001", 120, "Consumption"
        )

    assert database.get_total_stock("1001") == 190

    connection = database.get_connection()

    try:
        count = connection.execute(
            "SELECT COUNT(*) FROM stock_movements"
        ).fetchone()[0]

        assert count == 0

    finally:
        connection.close()

def set_batch_expiration(batch_id, days):
    from datetime import date, timedelta

    expiration = (
        date.today() + timedelta(days=days)
    ).isoformat()

    connection = database.get_connection()

    try:
        connection.execute("""
            UPDATE batches
            SET expiration_date = ?
            WHERE batch_id = ?
        """, (expiration, batch_id))

        connection.commit()

    finally:
        connection.close()


@pytest.mark.parametrize("days", [-5, 0])
def test_dispose_expired_batch(stock_db, days):
    set_batch_expiration(stock_db, days)

    assert database.dispose_expired_batch(
        stock_db, 30, "Expired medication"
    ) is True

    assert database.get_total_stock("1001") == 70

    connection = database.get_connection()

    try:
        result = connection.execute("""
            SELECT movement_type, quantity, reason
            FROM stock_movements
        """).fetchone()

        assert result == (
            "OUT",
            30,
            "DISPOSAL: Expired medication"
        )

    finally:
        connection.close()


def test_dispose_valid_batch(stock_db):
    set_batch_expiration(stock_db, 30)

    with pytest.raises(ValueError):
        database.dispose_expired_batch(
            stock_db, 30, "Expired medication"
        )

    assert database.get_total_stock("1001") == 100


def test_dispose_insufficient_stock(stock_db):
    set_batch_expiration(stock_db, -5)

    with pytest.raises(ValueError):
        database.dispose_expired_batch(
            stock_db, 101, "Expired medication"
        )

    assert database.get_total_stock("1001") == 100


def test_disposal_rollback(stock_db):
    set_batch_expiration(stock_db, -5)

    connection = database.get_connection()

    try:
        connection.execute("""
            CREATE TRIGGER block_disposal
            BEFORE INSERT ON stock_movements
            BEGIN
                SELECT RAISE(
                    ABORT, 'Disposal recording failed'
                );
            END;
        """)

        connection.commit()

    finally:
        connection.close()

    with pytest.raises(sqlite3.IntegrityError):
        database.dispose_expired_batch(
            stock_db, 30, "Expired medication"
        )

    assert database.get_total_stock("1001") == 100

def test_get_stock_movements(stock_db):
    set_batch_expiration(stock_db, 30)

    database.stock_in(
        stock_db, 30, "Supplier delivery"
    )

    database.stock_out(
        stock_db, 20, "Consumption"
    )

    movements = database.get_stock_movements()

    assert len(movements) == 2

    assert movements[0][2] == "Propofol"
    assert movements[0][3] == "LOT001"
    assert movements[0][4] == "OUT"
    assert movements[0][5] == 20

    assert movements[1][4] == "IN"
    assert movements[1][5] == 30


def test_filter_stock_movements(stock_db):
    database.stock_in(
        stock_db, 30, "Supplier delivery"
    )

    item = MedicalItem(
        "1002", "Ketamine", "Anesthesia",
        0, 10, "2030-12-31"
    )

    assert database.insert_item(item) is True

    database.receive_new_batch(
        "1002", "LOT002", 50,
        "2030-12-31", "Supplier delivery"
    )

    assert len(database.get_stock_movements()) == 2

    movements = database.get_stock_movements("1001")

    assert len(movements) == 1
    assert movements[0][2] == "Propofol"

    assert database.get_stock_movements("999") == []