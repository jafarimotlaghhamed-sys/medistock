import storage
from medical_item import MedicalItem
def test_save_and_load_items(tmp_path, monkeypatch):

    test_file = tmp_path / "inventory.csv"

    monkeypatch.setattr(storage, "FILE_PATH", test_file)

    item = MedicalItem(
        "101", "Gloves", "Consumables",
        200, 30, "2028-06-01"
    )

    storage.save_items([item])

    assert test_file.exists()

    loaded_items = storage.load_items()

    assert len(loaded_items) == 1
    assert loaded_items[0].item_id == "101"
    assert loaded_items[0].name == "Gloves"
    assert loaded_items[0].category == "Consumables"
    assert loaded_items[0].quantity == 200
    assert loaded_items[0].min_stock == 30
    assert loaded_items[0].expiration_date == "2028-06-01"
    
    
def test_load_missing_file(tmp_path, monkeypatch):

    test_file = tmp_path / "missing.csv"

    monkeypatch.setattr(storage, "FILE_PATH", test_file)

    items = storage.load_items()

    assert items == []
    
def test_save_updated_items(tmp_path, monkeypatch):

    test_file = tmp_path / "inventory.csv"

    monkeypatch.setattr(storage, "FILE_PATH", test_file)

    item = MedicalItem(
        "101", "Gloves", "Consumables",
        200, 30, "2028-06-01"
    )

    storage.save_items([item])

    item.quantity = 500

    storage.save_items([item])

    loaded_items = storage.load_items()

    assert len(loaded_items) == 1
    assert loaded_items[0].quantity == 500