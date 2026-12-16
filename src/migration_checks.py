"""Read-only checks for a legacy snapshot and its operational ledger."""
from contextlib import closing
from datetime import date

if __package__:
    from .catalog import CatalogItem
else:  # Standalone CLI modules
    from catalog import CatalogItem


def check_integrity(db):
    if db.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
        raise ValueError("Database integrity check failed.")
    violation = db.execute("PRAGMA foreign_key_check").fetchone()
    if violation:
        raise ValueError(f"Foreign key violation: {violation}")


def catalog_snapshot(db):
    rows = db.execute("""
        SELECT item_id, name, category, min_stock, quantity, expiration_date
        FROM items ORDER BY item_id
    """).fetchall()
    for key, name, category, minimum, qty, expiry in rows:
        CatalogItem(key, name, category, minimum).validate()
        if type(qty) is not int or qty < 0:
            raise ValueError(f"Invalid legacy quantity for item {key}.")
        if not isinstance(expiry, str):
            raise ValueError(f"Invalid expiration for item {key}.")
    if len({row[0] for row in rows}) != len(rows):
        raise ValueError("Duplicate item identifiers.")
    return rows


def verify_inventory(db, original=None, *, allow_unclassified=False):
    """Compare fresh conversions to the snapshot. Later issues may change balances."""
    if db.execute("PRAGMA user_version").fetchone() != (1,):
        raise ValueError("Expected database version 1.")
    check_integrity(db)
    for table, field, parent in (("batches", "item_id", "items"),
                                 ("stock_movements", "batch_id", "batches")):
        keys = db.execute(f"PRAGMA foreign_key_list({table})").fetchall()
        if not any(row[2:5] == (parent, field, field) for row in keys):
            raise ValueError(f"Missing foreign key on {table}.{field}.")
    items = catalog_snapshot(db)
    if original is not None and items != original:
        raise ValueError("Catalog changed during migration.")
    batches = db.execute("""
        SELECT batch_id, item_id, lot_number, quantity, expiration_date FROM batches
    """).fetchall()
    ledger = {}
    movements = db.execute("""
        SELECT movement_id, batch_id, movement_type, quantity, movement_kind, reason, created_at
        FROM stock_movements ORDER BY movement_id
    """)
    valid_pairs = {("IN", "OPENING_BALANCE"), ("IN", "RECEIPT"), ("OUT", "ISSUE"), ("OUT", "DISPOSAL")}
    if allow_unclassified:
        valid_pairs.update({("IN", "UNCLASSIFIED"), ("OUT", "UNCLASSIFIED")})
    with closing(movements):
        for mid, bid, direction, qty, kind, _, _ in movements:
            if (type(qty) is not int or qty <= 0 or
                    (direction, kind) not in valid_pairs):
                raise ValueError(f"Invalid or unclassified movement {mid} for batch {bid}.")
            ledger.setdefault(bid, []).append((kind, qty if direction == "IN" else -qty))

    legacy = {key: (qty, expiry) for key, _, _, _, qty, expiry in items}
    expected = {key for key, (qty, expiry) in legacy.items()
                if original is not None or expiry or qty}
    openings = 0
    for bid, key, lot, qty, expiry in batches:
        if key not in legacy or type(qty) is not int or qty < 0:
            raise ValueError(f"Invalid batch {bid}.")
        if not isinstance(expiry, str) or date.fromisoformat(expiry).isoformat() != expiry:
            raise ValueError(f"Invalid expiration for batch {bid}.")
        entries = ledger.pop(bid, [])
        opening = [amount for kind, amount in entries if kind == "OPENING_BALANCE"]
        openings += len(opening)
        if lot == "LEGACY-UNKNOWN" and key in expected:
            expected.remove(key)
            initial, old_date = legacy[key]
            if expiry != date.fromisoformat(old_date).isoformat():
                raise ValueError(f"Expiration mismatch for batch {bid}.")
            if opening != ([initial] if initial else []) or (
                    opening and entries[0][0] != "OPENING_BALANCE"):
                raise ValueError(f"Opening balance mismatch for batch {bid}.")
            if original is not None and (qty != initial or len(entries) != len(opening)):
                raise ValueError(f"Migration quantity or history mismatch for batch {bid}.")
        elif original is not None or opening:
            raise ValueError(f"Unexpected batch or opening balance for batch {bid}.")
        elif not entries:
            raise ValueError(f"Missing receipt history for batch {bid}.")
        balance = 0
        for _, change in entries:
            balance += change
            if balance < 0:
                raise ValueError(f"Negative ledger balance for batch {bid}.")
        if balance != qty:
            raise ValueError(f"Ledger mismatch for batch {bid}: stock {qty}, ledger {balance}.")
    if expected or ledger:
        raise ValueError(f"Missing legacy batches for {sorted(expected)} or orphan movements {list(ledger)}.")
    return len(items), len(batches), openings
