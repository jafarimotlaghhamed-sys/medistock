from datetime import date, timedelta
from batch import Batch


def test_batch_creation():
    batch = Batch(
        1, "101", "LOT001",
        100, "2030-12-31"
    )

    assert batch.batch_id == 1
    assert batch.item_id == "101"
    assert batch.lot_number == "LOT001"
    assert batch.quantity == 100
    assert batch.expiration_date == "2030-12-31"


def test_expired_batch():
    expiration = (
        date.today() - timedelta(days=5)
    ).isoformat()

    batch = Batch(
        1, "101", "LOT001", 50, expiration
    )

    assert batch.days_until_expiration() == -5
    assert batch.is_expired() is True
    assert batch.is_expiring_soon() is False


def test_batch_expiring_today():
    batch = Batch(
        1, "101", "LOT001",
        50, date.today().isoformat()
    )

    assert batch.days_until_expiration() == 0
    assert batch.is_expired() is False
    assert batch.is_expiring_soon() is True


def test_expiration_boundary():
    expiration = (
        date.today() + timedelta(days=30)
    ).isoformat()

    batch = Batch(
        1, "101", "LOT001", 50, expiration
    )

    assert batch.is_expiring_soon() is True


def test_custom_expiration_threshold():
    expiration = (
        date.today() + timedelta(days=45)
    ).isoformat()

    batch = Batch(
        1, "101", "LOT001", 50, expiration
    )

    assert batch.is_expiring_soon() is False
    assert batch.is_expiring_soon(60) is True