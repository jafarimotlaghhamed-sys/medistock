from collections import Counter
from contextlib import closing
from datetime import date, timedelta

import pytest

import database
import main
from database_inventory import DatabaseInventory


def expiry(days):
    return (date.today() + timedelta(days=days)).isoformat()


@pytest.fixture(autouse=True)
def path(tmp_path, monkeypatch):
    file = tmp_path / "cli.db"
    monkeypatch.setattr(database, "DB_PATH", file)
    return file


@pytest.fixture
def run(monkeypatch, capsys):
    def session(*answers):
        inputs = iter((*answers, "0"))
        monkeypatch.setattr("builtins.input", lambda prompt: next(inputs))
        main.main()
        assert list(inputs) == []
        output = capsys.readouterr().out
        assert "Goodbye!" in output
        return output
    return session


@pytest.fixture
def inventory(path):
    database.initialize_database()
    database.migrate_legacy_batches()
    return DatabaseInventory.for_batches()


@pytest.mark.parametrize("state", ["missing", "legacy", "future", "partial", "corrupt"])
def test_safe_startup(state, path, capsys, monkeypatch):
    if state == "corrupt":
        path.write_bytes(b"invalid sqlite file")
    elif state != "missing":
        database.initialize_database()
        with closing(database.get_connection()) as db:
            if state == "future":
                db.execute("PRAGMA user_version = 2")
            if state == "partial":
                db.execute("PRAGMA user_version = 1")
                db.execute("DROP TABLE batches")
    before = path.read_bytes() if path.exists() else None
    monkeypatch.setattr("builtins.input", lambda prompt: pytest.fail("Unexpected menu"))
    main.main()
    output = capsys.readouterr().out
    assert "version 1" in output and "on a copy" in output
    assert "Catalog Management" not in output
    assert (path.read_bytes() if path.exists() else None) == before


def test_catalog(inventory, run):
    output = run("1", "A", "Gauze", "Care", "1", "2")
    for title in ("Catalog Management", "Stock Management", "Reports & Alerts"):
        assert title in output
    assert "A | Gauze | Care | Minimum: 1" in output
    assert "Gauze" in run("3", "GAU")
    assert "No items found" in run("3", "unknown")
    assert "Metadata updated" in run("4", "A", "Pads", "First aid", "2")
    assert "A | Pads | First aid | Minimum: 2" in run("2")
    output = run("6", "A", "10", "A", "13", "A")
    assert output.count("No batches for this item") == 2
    assert "Total: 0 | Available: 0 | Blocked: 0" in output
    assert "No stock movements" in output
    assert "Item deleted" in run("5", "A")
    assert inventory.get_catalog_item("A") is None


def test_complete_workflow(inventory, run):
    output = run(
        "1", "A", "Pads", "Care", "4",
        "7", "A", "late", "7", expiry(40), "delivery",
        "7", "A", "early", "3", expiry(4), "delivery",
        "7", "A", "today", "5", expiry(0), "delivery",
        "8", "2", "2", "top up", "9", "1", "1", "order",
        "10", "A", "7", "ward", "11", "3", "2", "waste",
        "6", "A", "4", "A", "Pads XL", "Care", "4",
    )
    assert "failed" not in output
    assert "Batch received. Batch ID: 3" in output
    assert "Stock added." in output and "Stock issued." in output
    assert "Stock disposed." in output
    assert "FEFO allocations:\nBatch ID: 2 | Issued: 5\nBatch ID: 1 | Issued: 2" in output
    assert f"Lot: today | Quantity: 3 | Expires: {expiry(0)}" in output
    for option in ("12", "14"):
        assert "Pads XL | Minimum: 4 | Total: 7 | Available: 4 | Blocked: 3" in run(option)
    alerts = run("15", "0")
    assert "Lot: today" in alerts and "Lot: late" not in alerts
    assert "Lot: late" in run("15", "40")
    assert "Lot: late" not in run("15", "")
    history = run("13", "A")
    assert "IN | RECEIPT" in history and "OUT | ISSUE" in history
    assert "OUT | DISPOSAL | Quantity: 2 | DISPOSAL: waste" in history

    reopened = DatabaseInventory.for_batches()
    ledger = Counter()
    rows = reopened.get_stock_movements("A")
    assert len(rows) == 8
    for _, _, _, lot, direction, qty, *_ in rows:
        ledger[lot] += qty if direction == "IN" else -qty
    balances = {b.lot_number: b.quantity for b in reopened.get_batches_by_item("A")}
    assert balances == dict(ledger) == {"early": 0, "late": 4, "today": 3}


def test_filter(inventory, run):
    for key in ("A", "B"):
        inventory.create_catalog_item(key, "Pads", "Care", 0)
        inventory.receive_new_batch(key, key, 1, expiry(3), "delivery")
    assert "Lot: B" not in run("13", "A")
    output = run("13", "")
    assert "Lot: A" in output and "Lot: B" in output


@pytest.mark.parametrize("answers, message", [
    (["99"], "Invalid choice"),
    (["1", "A", "Name", "Care", "1"], "duplicate item ID"),
    (["1", "B", "Name", "Care", "-1"], "non-negative integer"),
    (["4", "X"], "Item not found"),
    (["5", "X"], "Item not found"),
    (["5", "A"], "Cannot delete"),
    (["7", "X"], "Item not found"),
    (["7", "A", "old", "1", expiry(1), "delivery"], "duplicate"),
    (["7", "A", "new", "1", "bad", "delivery"], "Invalid isoformat"),
    (["8", "1", "bad"], "integer"),
    (["8", "1", "1", " "], "non-empty"),
    (["8", "999", "1", "add"], "Batch not found"),
    (["9", "1", "1", "issue"], "blocked"),
    (["9", "2", "3", "issue"], "Insufficient stock"),
    (["10", "A", "3", "issue"], "Insufficient valid stock"),
    (["11", "2", "1", "waste"], "not expired"),
    (["13", "X"], "Item not found"),
    (["15", "999999999"], "outside supported range"),
])
def test_failure_returns_to_menu(inventory, run, answers, message):
    inventory.create_catalog_item("A", "Pads", "Care", 0)
    inventory.receive_new_batch("A", "old", 2, expiry(0), "initial")
    inventory.receive_new_batch("A", "newer", 2, expiry(1), "initial")
    before = inventory.get_stock_movements()
    output = run(*answers)
    assert message in output
    for success in ("Item added.", "Metadata updated.", "Item deleted.", "Batch received.",
                    "Stock added.", "Stock issued.", "Stock disposed.", "FEFO allocations:"):
        assert success not in output
    assert inventory.get_stock_movements() == before
    assert inventory.get_stock_summary("A")[4:] == (4, 2, 2)
    assert len(inventory.list_catalog_items()) == 1


def test_failed_update_does_not_claim_success(inventory, run, monkeypatch):
    inventory.create_catalog_item("A", "Pads", "Care", 0)
    monkeypatch.setattr(type(inventory), "update_catalog_item", lambda *args: False)
    output = run("4", "A", "New", "Care", "1")
    assert "Item not found." in output and "Metadata updated." not in output


def test_write_error_recovers(inventory, run, monkeypatch):
    def fail(*args):
        raise database.sqlite3.OperationalError("locked")

    monkeypatch.setattr(type(inventory), "stock_in", fail)
    output = run("8", "1", "3", "delivery", "12")
    assert "Database error: locked" in output and "Stock added." not in output
    assert "No items found." in output
