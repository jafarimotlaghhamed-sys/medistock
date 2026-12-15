from contextlib import closing
from datetime import date, timedelta
import sqlite3
import sys

import pytest

import database
from database_inventory import DatabaseInventory
import main
from migration_checks import catalog_snapshot, verify_inventory
import prepare_migration as tool


@pytest.fixture
def paths(tmp_path, monkeypatch):
    source, backup, output = (tmp_path / name for name in ("source.db", "backup.db", "out.db"))
    monkeypatch.setattr(database, "DB_PATH", source)
    database.initialize_database()
    with closing(database.get_connection()) as db, db:
        db.execute("DROP TABLE stock_movements")
        db.execute("DROP TABLE batches")
        db.executemany("INSERT INTO items VALUES (?, 'Pads', 'Care', ?, 1, ?)", [
            ("A", 7, "2035-02-01"), ("B", 0, "2024-02-29"), ("C", 4, "2024-02-28")
        ])
    return source, backup, output


def execute(path, sql):
    with closing(sqlite3.connect(path)) as db, db:
        db.execute(sql)


def test_prepare_restore_repeat_and_cli(paths, tmp_path, monkeypatch, capsys):
    source, backup, output = paths
    before = source.read_bytes()
    monkeypatch.setattr(sys, "argv", ["prepare_migration", str(source), "--backup",
                                     str(backup), "--output", str(output)])
    tool.main()
    assert "Migrated: 3" in capsys.readouterr().out
    assert source.read_bytes() == backup.read_bytes() == before
    with closing(tool.read_only(backup)) as old, closing(tool.read_only(output)) as new:
        assert old.execute("PRAGMA user_version").fetchone() == (0,)
        assert verify_inventory(new, catalog_snapshot(old)) == (3, 3, 2)
        assert new.execute("""
            SELECT item_id, quantity, expiration_date FROM batches ORDER BY item_id
        """).fetchall() == [("A", 7, "2035-02-01"), ("B", 0, "2024-02-29"), ("C", 4, "2024-02-28")]
        assert new.execute("""
            SELECT movement_type, movement_kind, quantity FROM stock_movements ORDER BY movement_id
        """).fetchall() == [("IN", "OPENING_BALANCE", 7), ("IN", "OPENING_BALANCE", 4)]
    assert tool.prepare(backup, tmp_path / "restore.bak", tmp_path / "restored")[1:] == (
        3, (3, 3, 2)
    )
    monkeypatch.setattr(database, "DB_PATH", output)
    expiry = (date.today() + timedelta(days=5)).isoformat()
    answers = iter(["1", "D", "Gauze", "Care", "5", "7", "D", "fresh", "6", expiry,
                    "delivery", "10", "D", "2", "use", "12", "13", "D", "14", "15", "5", "0"])
    monkeypatch.setattr("builtins.input", lambda _: next(answers))
    main.main()
    log = capsys.readouterr().out
    assert log.count("Total: 4 | Available: 4 | Blocked: 0") == 2
    assert "OUT | ISSUE" in log and "Lot: fresh | Quantity: 4" in log
    assert DatabaseInventory.for_batches().get_stock_summary("D").total_stock == 4
    with pytest.raises(sqlite3.OperationalError, match="version 0"):
        database.insert_batch("A", "bypass", 5, expiry)
    assert database.migrate_legacy_batches() == 0
    assert tool.prepare(output, tmp_path / "again.bak", tmp_path / "again")[1:] == (
        0, (4, 4, 2)
    )
    assert source.read_bytes() == backup.read_bytes() == before


def test_empty_catalog(paths):
    execute(paths[0], "DELETE FROM items")
    assert tool.prepare(*paths)[1:] == (0, (0, 0, 0))


@pytest.mark.parametrize("sql, message", [
    ("PRAGMA user_version = 7", "Unsupported"),
    ("UPDATE items SET expiration_date='2023-02-29' WHERE item_id='C'", "range"),
    ("CREATE TABLE batches AS SELECT 1 AS batch_id", "not empty"),
    ("UPDATE items SET quantity=1.5 WHERE item_id='B'", "quantity"),
])
def test_bad_input_keeps_backup_and_no_output(paths, sql, message):
    source, backup, output = paths
    execute(source, sql)
    before = source.read_bytes()
    with pytest.raises(ValueError, match=message):
        tool.prepare(*paths)
    assert backup.read_bytes() == source.read_bytes() == before
    assert not output.exists()


def test_verification_failure_rolls_back_schema_and_data(paths, monkeypatch):
    with closing(database.get_connection()) as db:
        schema = db.execute("SELECT * FROM sqlite_master").fetchall()
    original = database.record_stock_movement

    def wrong_amount(db, bid, direction, qty, reason, kind):
        original(db, bid, direction, qty + 1, reason, kind)

    monkeypatch.setattr(database, "record_stock_movement", wrong_amount)
    with pytest.raises(ValueError, match="Opening balance mismatch"):
        database.migrate_legacy_batches()
    with closing(database.get_connection()) as db:
        assert db.execute("PRAGMA user_version").fetchone() == (0,)
        assert db.execute("SELECT * FROM sqlite_master").fetchall() == schema


@pytest.mark.parametrize("sql, message", [
    ("DELETE FROM stock_movements WHERE batch_id=1", "Opening balance"),
    ("UPDATE batches SET quantity=0 WHERE batch_id=1", "Ledger mismatch"),
    ("UPDATE batches SET expiration_date='2027-01-01' WHERE batch_id=1", "Expiration mismatch"),
    ("UPDATE stock_movements SET movement_kind='UNCLASSIFIED'", "unclassified"),
    ("UPDATE stock_movements SET batch_id=99", "Foreign key"),
    ("DELETE FROM batches WHERE batch_id=2", "Missing legacy"),
])
def test_incomplete_v1_never_repaired(paths, tmp_path, monkeypatch, sql, message):
    tool.prepare(*paths)
    operational = paths[2]
    execute(operational, sql)
    before = operational.read_bytes()
    monkeypatch.setattr(database, "DB_PATH", operational)
    with pytest.raises(ValueError, match=message):
        database.migrate_legacy_batches()
    with pytest.raises(ValueError, match=message):
        tool.prepare(operational, tmp_path / "again.bak", tmp_path / "again")
    assert operational.read_bytes() == before
    assert not (tmp_path / "again").exists()


@pytest.mark.parametrize("case", ["missing", "backup", "output", "alias", "sidecar", "corrupt"])
def test_safety_guards(paths, case):
    source, backup, output = paths
    if case == "missing":
        source = source.with_name("absent")
    elif case == "alias":
        output = source
    elif case == "sidecar":
        source.with_name(source.name + "-wal").write_bytes(b"busy")
    elif case == "corrupt":
        source.write_bytes(b"not a database")
    else:
        (backup if case == "backup" else output).write_bytes(b"keep")
    folder = source.parent
    before = {p.name: p.read_bytes() for p in folder.iterdir()}
    with pytest.raises((ValueError, sqlite3.DatabaseError)):
        tool.prepare(source, backup, output)
    assert {p.name: p.read_bytes() for p in folder.iterdir()} == before


def test_corrupt_backup_stops_before_publication(paths, monkeypatch):
    def bad_copy(source, destination):
        destination.write_bytes(b"partial")

    monkeypatch.setattr(tool.shutil, "copyfile", bad_copy)
    with pytest.raises(ValueError, match="backup verification"):
        tool.prepare(*paths)
    assert not paths[1].exists() and not paths[2].exists()


def test_zero_operational_batch_with_lost_receipt_is_flagged(paths, monkeypatch):
    tool.prepare(*paths)
    monkeypatch.setattr(database, "DB_PATH", paths[2])
    inventory = DatabaseInventory.for_batches()
    inventory.receive_new_batch("A", "other", 2, "2024-01-01", "delivery")
    execute(paths[2], "DELETE FROM stock_movements WHERE batch_id=4")
    execute(paths[2], "UPDATE batches SET quantity=0 WHERE batch_id=4")
    with pytest.raises(ValueError, match="Missing receipt history"):
        database.migrate_legacy_batches()


def test_explicit_command_fails_closed(paths, monkeypatch, capsys):
    source, backup, output = paths
    execute(source, "PRAGMA user_version=9")
    monkeypatch.setattr(sys, "argv", ["prepare_migration", str(source), "--backup",
                                     str(backup), "--output", str(output)])
    with pytest.raises(SystemExit) as failure:
        tool.main()
    assert failure.value.code == 1
    assert "Unsupported database version" in capsys.readouterr().err
    assert not output.exists()
