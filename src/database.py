import sqlite3
from pathlib import Path
from medical_item import MedicalItem

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "medistock.db"
from datetime import date, timedelta

def initialize_database():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(DB_PATH)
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

    connection.commit()
    connection.close()

    print("Database initialized successfully!")

def insert_item(item):
    connection = sqlite3.connect(DB_PATH)
    cursor = connection.cursor()

    try:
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
    connection = sqlite3.connect(DB_PATH)
    cursor = connection.cursor()

    try:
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
    connection = sqlite3.connect(DB_PATH)
    cursor = connection.cursor()

    try:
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

    connection = sqlite3.connect(DB_PATH)
    cursor = connection.cursor()

    try:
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
    connection = sqlite3.connect(DB_PATH)
    cursor = connection.cursor()

    try:
        cursor.execute(
            "DELETE FROM items WHERE item_id = ?",
            (item_id,)
        )

        connection.commit()

        return cursor.rowcount > 0

    finally:
        connection.close()

def get_low_stock_items():
    connection = sqlite3.connect(DB_PATH)
    cursor = connection.cursor()

    try:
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
    connection = sqlite3.connect(DB_PATH)
    cursor = connection.cursor()

    try:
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

if __name__ == "__main__":
    initialize_database()

    items = get_all_items()

    for item in items:
        item.display_info()
        print("-" * 40)