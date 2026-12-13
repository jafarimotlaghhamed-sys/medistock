import pytest
import database

from database_inventory import DatabaseInventory
from medical_item import MedicalItem


@pytest.fixture
def inventory(tmp_path, monkeypatch):
    db_path = tmp_path / "test_inventory.db"

    monkeypatch.setattr(database, "DB_PATH", db_path)

    return DatabaseInventory()


def test_inventory_crud(inventory):
    item = MedicalItem(
        "501", "Propofol", "Anesthesia",
        100, 20, "2030-12-31"
    )

    assert inventory.add_item(item) is True

    result = inventory.search_item("501")

    assert result is not None
    assert result.quantity == 100

    assert inventory.update_stock("501", 50) is True

    assert inventory.search_item("501").quantity == 50

    assert inventory.delete_item("501") is True

    assert inventory.search_item("501") is None


def test_inventory_persistence(inventory):
    item = MedicalItem(
        "502", "Ketamine", "Anesthesia",
        100, 20, "2030-12-31"
    )

    assert inventory.add_item(item) is True

    new_inventory = DatabaseInventory()

    result = new_inventory.search_item("502")

    assert result is not None
    assert result.quantity == 100