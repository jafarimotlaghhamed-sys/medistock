import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path
from datetime import date, timedelta
from medical_item import MedicalItem
from migration_checks import catalog_snapshot, verify_inventory
from batch import Batch
from catalog import CatalogItem, required_text

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "medistock.db"
MOVEMENT_KINDS_BY_TYPE = {
    "IN": ("RECEIPT", "OPENING_BALANCE", "UNCLASSIFIED"),
    "OUT": ("ISSUE", "DISPOSAL", "UNCLASSIFIED"),
}


def get_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def require_inventory_version(connection, expected):
    version = connection.execute("PRAGMA user_version").fetchone()[0]
    if version != expected:
        raise sqlite3.OperationalError(
            f"Inventory operation requires database version {expected}, found {version}."
        )


@contextmanager
def inventory_transaction(version, *, write=False):
    with closing(get_connection()) as connection, connection:
        connection.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        require_inventory_version(connection, version)
        yield connection


def record_stock_movement(
    connection,
    batch_id,
    movement_type,
    quantity,
    reason,
    movement_kind
):
    if movement_kind not in MOVEMENT_KINDS_BY_TYPE.get(movement_type, ()):
        raise ValueError("Invalid movement type and kind combination.")

    connection.execute("""
        INSERT INTO stock_movements (
            batch_id,
            movement_type,
            quantity,
            reason,
            movement_kind
        )
        VALUES (?, ?, ?, ?, ?)
    """, (
        batch_id,
        movement_type,
        quantity,
        reason,
        movement_kind
    ))


def initialize_database(*, required_version=None):
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    with closing(get_connection()) as connection, connection:
        connection.execute("BEGIN IMMEDIATE")
        if required_version is not None:
            require_inventory_version(connection, required_version)
        _ensure_schema(connection)

    print("Database initialized successfully!")


def _ensure_schema(connection):
    cursor = connection.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS items (
            item_id TEXT PRIMARY KEY NOT NULL,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            quantity INTEGER NOT NULL CHECK (quantity >= 0),
            min_stock INTEGER NOT NULL CHECK (min_stock >= 0),
            expiration_date TEXT NOT NULL
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS batches (
            batch_id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_id TEXT NOT NULL,
            lot_number TEXT NOT NULL,
            quantity INTEGER NOT NULL CHECK (quantity >= 0),
            expiration_date TEXT NOT NULL,

            FOREIGN KEY (item_id) REFERENCES items(item_id),
            UNIQUE (item_id, lot_number)
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS stock_movements (
            movement_id INTEGER PRIMARY KEY AUTOINCREMENT,
            batch_id INTEGER NOT NULL,
            movement_type TEXT NOT NULL
                CHECK (movement_type IN ('IN', 'OUT')),
            quantity INTEGER NOT NULL CHECK (quantity > 0),
            reason TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY (batch_id) REFERENCES batches(batch_id)
        )
    """)
    columns = connection.execute(
        "PRAGMA table_info(stock_movements)"
    ).fetchall()

    column_names = [column[1] for column in columns]

    if "movement_kind" not in column_names:
        connection.execute("""
            ALTER TABLE stock_movements
            ADD COLUMN movement_kind TEXT NOT NULL
            DEFAULT 'UNCLASSIFIED'
            CHECK (movement_kind IN (
                'RECEIPT',
                'ISSUE',
                'DISPOSAL',
                'OPENING_BALANCE',
                'UNCLASSIFIED'
            ))
        """)


def insert_item(item):
    connection = get_connection()
    cursor = connection.cursor()

    try:
        connection.execute("BEGIN IMMEDIATE")
        require_inventory_version(connection, 0)
        cursor.execute("""
            INSERT INTO items (
                item_id,
                name,
                category,
                quantity,
                min_stock,
                expiration_date
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            item.item_id,
            item.name,
            item.category,
            item.quantity,
            item.min_stock,
            item.expiration_date
        ))

        connection.commit()
        return True

    except sqlite3.IntegrityError:
        return False

    finally:
        connection.close()
def get_all_items():
    connection = get_connection()
    cursor = connection.cursor()

    try:
        connection.execute("BEGIN")
        require_inventory_version(connection, 0)
        cursor.execute("SELECT * FROM items")

        rows = cursor.fetchall()
        items = []

        for row in rows:
            item = MedicalItem(*row)
            items.append(item)

        return items

    finally:
        connection.close()

def search_item(item_id):
    connection = get_connection()
    cursor = connection.cursor()

    try:
        connection.execute("BEGIN")
        require_inventory_version(connection, 0)
        cursor.execute(
            "SELECT * FROM items WHERE item_id = ?",
            (item_id,)
        )

        row = cursor.fetchone()

        if row is not None:
            return MedicalItem(*row)

        return None

    finally:
        connection.close()

def update_item(item_id, name, category,
                quantity, min_stock, expiration_date):

    connection = get_connection()
    cursor = connection.cursor()

    try:
        connection.execute("BEGIN IMMEDIATE")
        require_inventory_version(connection, 0)
        cursor.execute("""
            UPDATE items
            SET name = ?,
                category = ?,
                quantity = ?,
                min_stock = ?,
                expiration_date = ?
            WHERE item_id = ?
        """, (
            name,
            category,
            quantity,
            min_stock,
            expiration_date,
            item_id
        ))

        connection.commit()

        return cursor.rowcount > 0

    finally:
        connection.close()

def delete_item(item_id):
    connection = get_connection()
    cursor = connection.cursor()

    try:
        connection.execute("BEGIN IMMEDIATE")
        require_inventory_version(connection, 0)
        cursor.execute(
            "DELETE FROM items WHERE item_id = ?",
            (item_id,)
        )

        connection.commit()

        return cursor.rowcount > 0

    finally:
        connection.close()

def get_low_stock_items():
    connection = get_connection()
    cursor = connection.cursor()

    try:
        connection.execute("BEGIN")
        require_inventory_version(connection, 0)
        cursor.execute("""
            SELECT * FROM items
            WHERE quantity <= min_stock
            ORDER BY quantity ASC
        """)

        rows = cursor.fetchall()

        return [MedicalItem(*row) for row in rows]

    finally:
        connection.close()

def get_expiring_items():
    connection = get_connection()
    cursor = connection.cursor()

    try:
        connection.execute("BEGIN")
        require_inventory_version(connection, 0)
        cutoff_date = (
            date.today() + timedelta(days=30)
        ).isoformat()

        cursor.execute("""
            SELECT * FROM items
            WHERE expiration_date <= ?
            ORDER BY expiration_date ASC
        """, (cutoff_date,))

        rows = cursor.fetchall()

        return [MedicalItem(*row) for row in rows]

    finally:
        connection.close()

def create_catalog_item(item_id, name, category, min_stock):
    item = CatalogItem(item_id, name, category, min_stock)
    item.validate()
    with inventory_transaction(1, write=True) as connection:
        # Version 1 ignores the two required legacy fields. Empty text means
        # no item-level expiration; only batches provide operational dates.
        connection.execute("""
            INSERT INTO items (item_id, name, category, min_stock, quantity, expiration_date)
            VALUES (?, ?, ?, ?, 0, '')
        """, (item.item_id, item.name, item.category, item.min_stock))
    return item


_CATALOG_SELECT = "SELECT item_id, name, category, min_stock FROM items"


def get_catalog_item(item_id):
    item_id = required_text(item_id, "item_id")
    with inventory_transaction(1) as connection:
        row = connection.execute(
            _CATALOG_SELECT + " WHERE item_id = ?", (item_id,)
        ).fetchone()
        return CatalogItem(*row) if row else None


def list_catalog_items():
    with inventory_transaction(1) as connection:
        return [CatalogItem(*row) for row in connection.execute(
            _CATALOG_SELECT + " ORDER BY item_id"
        )]


def search_catalog_items(query):
    query = required_text(query, "query").casefold()
    return [item for item in list_catalog_items() if any(
        query in field.casefold() for field in (item.item_id, item.name, item.category)
    )]


def update_catalog_item(item_id, name, category, min_stock):
    item = CatalogItem(item_id, name, category, min_stock)
    item.validate()
    with inventory_transaction(1, write=True) as connection:
        return connection.execute("""
            UPDATE items SET name = ?, category = ?, min_stock = ? WHERE item_id = ?
        """, (item.name, item.category, item.min_stock, item.item_id)).rowcount > 0


def delete_catalog_item(item_id):
    item_id = required_text(item_id, "item_id")
    with inventory_transaction(1, write=True) as connection:
        if connection.execute(
            "SELECT 1 FROM batches WHERE item_id = ? LIMIT 1", (item_id,)
        ).fetchone():
            raise ValueError("Cannot delete a catalog item with batches.")
        return connection.execute(
            "DELETE FROM items WHERE item_id = ?", (item_id,)
        ).rowcount > 0


def migrate_legacy_batches():
    with closing(get_connection()) as connection:
        return migrate_connection(connection)


def migrate_connection(connection):
    """Upgrade schema, transfer and reconcile under one write lock."""
    with connection:
        connection.execute("BEGIN IMMEDIATE")
        version = connection.execute("PRAGMA user_version").fetchone()[0]
        if version == 1:
            verify_inventory(connection)
            return 0
        if version != 0:
            raise ValueError("Unsupported database version.")

        original = catalog_snapshot(connection)
        _ensure_schema(connection)
        if connection.execute("SELECT 1 FROM batches LIMIT 1").fetchone():
            raise ValueError("Batches table is not empty.")
        if connection.execute("SELECT 1 FROM stock_movements LIMIT 1").fetchone():
            raise ValueError("Unexpected legacy movement history.")

        for item_id, _, _, _, quantity, expiration_date in original:
            normalized_date = date.fromisoformat(expiration_date).isoformat()
            batch = connection.execute("""
                INSERT INTO batches (item_id, lot_number, quantity, expiration_date)
                VALUES (?, 'LEGACY-UNKNOWN', ?, ?)
            """, (item_id, quantity, normalized_date))
            if quantity > 0:
                record_stock_movement(
                    connection, batch.lastrowid, "IN", quantity,
                    "Opening balance from legacy database", "OPENING_BALANCE"
                )
        connection.execute("PRAGMA user_version = 1")
        verify_inventory(connection, original)
        return len(original)


def insert_batch(item_id, lot_number, quantity, expiration_date):
    connection = get_connection()

    try:
        connection.execute("BEGIN IMMEDIATE")
        require_inventory_version(connection, 0)
        cursor = connection.execute("""
            INSERT INTO batches (
                item_id,
                lot_number,
                quantity,
                expiration_date
            )
            VALUES (?, ?, ?, ?)
        """, (
            item_id,
            lot_number,
            quantity,
            expiration_date
        ))

        connection.commit()

        return cursor.lastrowid

    finally:
        connection.close()

def get_batches_by_item(item_id):
    connection = get_connection()

    try:
        cursor = connection.execute("""
            SELECT
                batch_id,
                item_id,
                lot_number,
                quantity,
                expiration_date
            FROM batches
            WHERE item_id = ?
            ORDER BY expiration_date ASC, batch_id ASC
        """, (item_id,))

        rows = cursor.fetchall()

        return [Batch(*row) for row in rows]

    finally:
        connection.close()

def get_total_stock(item_id):
    connection = get_connection()

    try:
        cursor = connection.execute("""
            SELECT COALESCE(SUM(quantity), 0)
            FROM batches
            WHERE item_id = ?
        """, (item_id,))

        return cursor.fetchone()[0]

    finally:
        connection.close()

def get_inventory_summary():
    connection = get_connection()

    try:
        cursor = connection.execute("""
            SELECT
                items.item_id,
                items.name,
                items.category,
                items.min_stock,
                COALESCE(SUM(batches.quantity), 0)
                    AS total_stock

            FROM items

            LEFT JOIN batches
                ON items.item_id = batches.item_id

            GROUP BY
                items.item_id,
                items.name,
                items.category,
                items.min_stock

            ORDER BY items.name ASC
        """)

        return cursor.fetchall()

    finally:
        connection.close()

def stock_in(batch_id, quantity, reason):
    if type(quantity) is not int or quantity <= 0:
        raise ValueError("Quantity must be a positive integer.")

    if not reason.strip():
        raise ValueError("Reason cannot be empty.")

    connection = get_connection()

    try:
        with connection:
            connection.execute("BEGIN IMMEDIATE")

            cursor = connection.execute("""
                UPDATE batches
                SET quantity = quantity + ?
                WHERE batch_id = ?
            """, (quantity, batch_id))

            if cursor.rowcount == 0:
                raise ValueError("Batch not found.")

            record_stock_movement(
                connection,
                batch_id,
                "IN",
                quantity,
                reason.strip(),
                "RECEIPT"
            )

            return True

    finally:
        connection.close()

def receive_new_batch(
    item_id, lot_number, quantity,
    expiration_date, reason
):
    if type(quantity) is not int or quantity <= 0:
        raise ValueError(
            "Quantity must be a positive integer."
        )

    if not lot_number.strip():
        raise ValueError("Lot number cannot be empty.")

    if not reason.strip():
        raise ValueError("Reason cannot be empty.")

    expiration_date = date.fromisoformat(
        expiration_date
    ).isoformat()

    connection = get_connection()

    try:
        with connection:
            connection.execute("BEGIN IMMEDIATE")

            cursor = connection.execute("""
                INSERT INTO batches (
                    item_id,
                    lot_number,
                    quantity,
                    expiration_date
                )
                VALUES (?, ?, ?, ?)
            """, (
                item_id,
                lot_number.strip(),
                quantity,
                expiration_date
            ))

            batch_id = cursor.lastrowid

            record_stock_movement(
                connection, batch_id, "IN", quantity,
                reason.strip(), "RECEIPT"
            )

            return batch_id

    finally:
        connection.close()

def stock_out(batch_id, quantity, reason):
    if type(quantity) is not int or quantity <= 0:
        raise ValueError("Quantity must be a positive integer.")

    if not reason.strip():
        raise ValueError("Reason cannot be empty.")

    connection = get_connection()

    try:
        with connection:
            connection.execute("BEGIN IMMEDIATE")

            batch = connection.execute("""
                SELECT quantity, expiration_date
                FROM batches
                WHERE batch_id = ?
            """, (batch_id,)).fetchone()

            if batch is None:
                raise ValueError("Batch not found.")

            current_quantity, expiration_date = batch

            if date.fromisoformat(expiration_date) <= date.today():
                raise ValueError(
                    "Expired or expiring today. Stock out blocked."
                )

            if quantity > current_quantity:
                raise ValueError("Insufficient stock.")

            connection.execute("""
                UPDATE batches
                SET quantity = quantity - ?
                WHERE batch_id = ?
            """, (quantity, batch_id))

            record_stock_movement(
                connection, batch_id, "OUT", quantity,
                reason.strip(), "ISSUE"
            )

            return True

    finally:
        connection.close()

def stock_out_fefo(item_id, quantity, reason):
    if type(quantity) is not int or quantity <= 0:
        raise ValueError("Quantity must be a positive integer.")

    if not isinstance(reason, str) or not reason.strip():
        raise ValueError("Reason cannot be empty.")

    connection = get_connection()

    try:
        with connection:
            connection.execute("BEGIN IMMEDIATE")

            batches = connection.execute("""
                SELECT batch_id, quantity
                FROM batches
                WHERE item_id = ?
                AND quantity > 0
                AND expiration_date > ?
                ORDER BY expiration_date ASC, batch_id ASC
            """, (
                item_id,
                date.today().isoformat()
            )).fetchall()

            available_stock = sum(
                batch[1] for batch in batches
            )

            if available_stock < quantity:
                raise ValueError("Insufficient valid stock.")

            remaining = quantity
            allocations = []

            for batch_id, batch_quantity in batches:
                if remaining == 0:
                    break

                used_quantity = min(
                    remaining, batch_quantity
                )

                connection.execute("""
                    UPDATE batches
                    SET quantity = quantity - ?
                    WHERE batch_id = ?
                """, (used_quantity, batch_id))

                record_stock_movement(
                    connection, batch_id, "OUT", used_quantity,
                    reason.strip(), "ISSUE"
                )

                allocations.append(
                    (batch_id, used_quantity)
                )

                remaining -= used_quantity

            return allocations

    finally:
        connection.close()

def dispose_expired_batch(batch_id, quantity, reason):
    if type(quantity) is not int or quantity <= 0:
        raise ValueError(
            "Quantity must be a positive integer."
        )

    if not isinstance(reason, str) or not reason.strip():
        raise ValueError("Reason cannot be empty.")

    connection = get_connection()

    try:
        with connection:
            connection.execute("BEGIN IMMEDIATE")

            batch = connection.execute("""
                SELECT quantity, expiration_date
                FROM batches
                WHERE batch_id = ?
            """, (batch_id,)).fetchone()

            if batch is None:
                raise ValueError("Batch not found.")

            current_quantity, expiration_date = batch

            if date.fromisoformat(expiration_date) > date.today():
                raise ValueError(
                    "Batch has not expired yet."
                )

            if quantity > current_quantity:
                raise ValueError("Insufficient stock.")

            connection.execute("""
                UPDATE batches
                SET quantity = quantity - ?
                WHERE batch_id = ?
            """, (quantity, batch_id))

            record_stock_movement(
                connection, batch_id, "OUT", quantity,
                "DISPOSAL: " + reason.strip(), "DISPOSAL"
            )

            return True

    finally:
        connection.close()

def get_stock_movements(item_id=None):
    connection = get_connection()

    try:
        query = """
            SELECT
                stock_movements.movement_id,
                items.item_id,
                items.name,
                batches.lot_number,
                stock_movements.movement_type,
                stock_movements.quantity,
                stock_movements.reason,
                stock_movements.created_at,
                stock_movements.movement_kind
            FROM stock_movements

            JOIN batches
                ON stock_movements.batch_id = batches.batch_id

            JOIN items
                ON batches.item_id = items.item_id
        """

        parameters = ()

        if item_id is not None:
            query += " WHERE items.item_id = ?"
            parameters = (item_id,)

        query += """
            ORDER BY stock_movements.movement_id DESC
        """

        return connection.execute(
            query, parameters
        ).fetchall()

    finally:
        connection.close()

def get_batch_stock_summary(low_stock_only=False, *, item_id=None):
    connection = get_connection()

    try:
        today = date.today().isoformat()

        query = """
            SELECT
                items.item_id,
                items.name,
                items.category,
                items.min_stock,

                COALESCE(SUM(batches.quantity), 0)
                    AS total_stock,

                COALESCE(SUM(
                    CASE
                        WHEN batches.expiration_date > ?
                        THEN batches.quantity
                        ELSE 0
                    END
                ), 0) AS available_stock,

                COALESCE(SUM(
                    CASE
                        WHEN batches.expiration_date <= ?
                        THEN batches.quantity
                        ELSE 0
                    END
                ), 0) AS blocked_stock

            FROM items

            LEFT JOIN batches
                ON items.item_id = batches.item_id
        """

        parameters = [today, today]
        if item_id is not None:
            query += " WHERE items.item_id = ?"
            parameters.append(item_id)

        query += """
            GROUP BY
                items.item_id,
                items.name,
                items.category,
                items.min_stock
        """

        if low_stock_only:
            query += """
                HAVING available_stock <= items.min_stock
            """

        query += " ORDER BY items.name ASC"

        return connection.execute(
            query, parameters
        ).fetchall()

    finally:
        connection.close()

def get_batch_expiration_alerts(days=30):
    if type(days) is not int or days < 0:
        raise ValueError(
            "Days must be a non-negative integer."
        )

    cutoff_date = (
        date.today() + timedelta(days=days)
    ).isoformat()

    connection = get_connection()

    try:
        return connection.execute("""
            SELECT
                items.item_id,
                items.name,
                batches.batch_id,
                batches.lot_number,
                batches.quantity,
                batches.expiration_date

            FROM batches

            JOIN items
                ON batches.item_id = items.item_id

            WHERE batches.expiration_date <= ?
            AND batches.quantity > 0

            ORDER BY
                batches.expiration_date ASC,
                batches.batch_id ASC

        """, (cutoff_date,)).fetchall()

    finally:
        connection.close()

if __name__ == "__main__":
    initialize_database()

    items = get_all_items()

    for item in items:
        item.display_info()
        print("-" * 40)
