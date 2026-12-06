from datetime import date, timedelta
from medical_item import MedicalItem


def test_item_creation():
    item = MedicalItem(
        "101",
        "Gloves",
        "Consumables",
        200,
        30,
        "2028-06-01"
    )

    assert item.item_id == "101"
    assert item.name == "Gloves"
    assert item.quantity == 200
    
def test_low_stock():
    item = MedicalItem(
        "101", "Gloves", "Consumables",
        10, 30, "2028-06-01"
    )

    assert item.is_low_stock() is True


def test_sufficient_stock():
    item = MedicalItem(
        "102", "Masks", "Consumables",
        200, 30, "2028-06-01"
    )

    assert item.is_low_stock() is False
    
    
def test_expired_item():
    expired_date = date.today() - timedelta(days=5)

    item = MedicalItem(
        "103", "Propofol", "Medication",
        100, 10, expired_date.isoformat()
    )

    assert item.days_until_expiration() == -5


def test_future_expiration():
    future_date = date.today() + timedelta(days=20)

    item = MedicalItem(
        "104", "Atropine", "Medication",
        100, 10, future_date.isoformat()
    )

    assert item.days_until_expiration() == 20