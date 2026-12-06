import main
from inventory import Inventory


def test_save_inventory_error(monkeypatch, capsys):

    def fake_save(items):
        raise PermissionError("Access denied")

    monkeypatch.setattr(main, "save_items", fake_save)

    inventory = Inventory()

    assert main.save_inventory(inventory) is False

    output = capsys.readouterr().out

    assert "Error saving inventory" in output
    
def test_load_inventory_error(monkeypatch, capsys):

    def fake_load():
        raise ValueError("Invalid inventory file")

    monkeypatch.setattr(main, "load_items", fake_load)

    main.main()

    output = capsys.readouterr().out

    assert "Error loading inventory" in output