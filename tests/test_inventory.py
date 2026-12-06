from inventory import Inventory
from medical_item import MedicalItem


def test_add_item():
    inventory = Inventory()

    item = MedicalItem(
        "101", "Gloves", "Consumables",
        200, 30, "2028-06-01"
    )

    assert inventory.add_item(item) is True
    assert len(inventory.items) == 1
    
    
def test_duplicate_item_id():
    inventory = Inventory()

    item1 = MedicalItem(
        "101", "Gloves", "Consumables",
        200, 30, "2028-06-01"
    )

    item2 = MedicalItem(
        "101", "Masks", "Consumables",
        100, 20, "2029-01-01"
    )

    assert inventory.add_item(item1) is True
    assert inventory.add_item(item2) is False
    assert len(inventory.items) == 1
    
def test_search_item():
    inventory = Inventory()

    item = MedicalItem(
        "101", "Gloves", "Consumables",
        200, 30, "2028-06-01"
    )

    inventory.add_item(item)

    result = inventory.search_item("101")

    assert result is item
    
    
def test_update_item():
    inventory = Inventory()

    item = MedicalItem(
        "101", "Gloves", "Consumables",
        200, 30, "2028-06-01"
    )

    inventory.add_item(item)

    result = inventory.update_item(
        "101",
        "Surgical Gloves",
        "Surgical Supplies",
        350,
        50,
        "2029-12-01"
    )

    assert result is True
    assert item.name == "Surgical Gloves"
    assert item.category == "Surgical Supplies"
    assert item.quantity == 350
    assert item.min_stock == 50
    assert item.expiration_date == "2029-12-01"
    assert item.item_id == "101"
    
    
def test_delete_item():
    inventory = Inventory()

    item = MedicalItem(
        "101", "Gloves", "Consumables",
        200, 30, "2028-06-01"
    )

    inventory.add_item(item)

    assert inventory.delete_item("101") is True
    assert len(inventory.items) == 0
    assert inventory.search_item("101") is None
    
def test_delete_missing_item():
    inventory = Inventory()

    assert inventory.delete_item("999") is False
    
def test_search_missing_item():
    inventory = Inventory()

    assert inventory.search_item("999") is None