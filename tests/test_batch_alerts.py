from datetime import date, timedelta

import pytest
import database

from medical_item import MedicalItem


@pytest.fixture
def alerts_db(tmp_path, monkeypatch):
    monkeypatch.setattr(
        database,
        "DB_PATH",
        tmp_path / "test_alerts.db"
    )

    database.initialize_database()

    today = date.today()

    items = [
        ("101", "Propofol", 20),
        ("102", "Ketamine", 15),
        ("103", "Midazolam", 10),
        ("104", "Gloves", 10)
    ]

    for item_id, name, minimum in items:
        assert database.insert_item(
            MedicalItem(
                item_id,
                name,
                "Medical",
                0,
                minimum,
                today.isoformat()
            )
        ) is True

    batches = [
        ("101", "LOT001", 100, -5),
        ("101", "LOT002", 10, 0),
        ("101", "LOT003", 5, 1),
        ("101", "LOT004", 15, 30),
        ("101", "LOT005", 0, 5),
        ("102", "LOT006", 40, 31),
        ("104", "LOT007", 8, 31)
    ]

    for item_id, lot, quantity, days in batches:
        expiration = (
            today + timedelta(days=days)
        ).isoformat()

        database.insert_batch(
            item_id, lot, quantity, expiration
        )


def test_batch_stock_summary(alerts_db):
    results = database.get_batch_stock_summary()

    summary = {
        row[0]: row for row in results
    }

    assert len(results) == 4

    assert summary["101"][4:] == (130, 20, 110)
    assert summary["102"][4:] == (40, 40, 0)
    assert summary["103"][4:] == (0, 0, 0)
    assert summary["104"][4:] == (8, 8, 0)


def test_batch_low_stock_alerts(alerts_db):
    results = database.get_batch_stock_summary(
        low_stock_only=True
    )

    item_ids = {row[0] for row in results}

    assert item_ids == {"101", "103", "104"}


def test_batch_expiration_alerts(alerts_db):
    results = database.get_batch_expiration_alerts()

    lot_numbers = [
        row[3] for row in results
    ]

    assert lot_numbers == [
        "LOT001",
        "LOT002",
        "LOT003",
        "LOT004"
    ]

    assert sum(row[4] for row in results) == 130


def test_custom_batch_alert_threshold(alerts_db):
    results = database.get_batch_expiration_alerts(0)

    assert [row[3] for row in results] == [
        "LOT001",
        "LOT002"
    ]


@pytest.mark.parametrize("days", [
    -1, 2.5, "30", True
])
def test_invalid_alert_threshold(alerts_db, days):
    with pytest.raises(ValueError):
        database.get_batch_expiration_alerts(days)