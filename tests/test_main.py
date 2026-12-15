import sqlite3
import main


def test_database_connection_error(monkeypatch, capsys):

    def fake_inventory():
        raise sqlite3.OperationalError("Unable to open database")

    monkeypatch.setattr(main.DatabaseInventory, "for_batches", fake_inventory)

    main.main()

    captured = capsys.readouterr()

    assert "Error connecting to database" in captured.out


def test_database_operation_error(monkeypatch, capsys):

    class FakeInventory:

        def list_catalog_items(self):
            raise sqlite3.OperationalError("Database is locked")

    monkeypatch.setattr(main.DatabaseInventory, "for_batches", FakeInventory)

    choices = iter(["2", "0"])

    monkeypatch.setattr(
        "builtins.input",
        lambda prompt: next(choices)
    )

    main.main()

    captured = capsys.readouterr()

    assert "Database error" in captured.out
    assert "Operation failed" in captured.out
    assert "Goodbye!" in captured.out