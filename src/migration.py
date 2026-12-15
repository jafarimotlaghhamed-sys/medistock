import sqlite3
from database import DB_PATH, initialize_database, require_inventory_version
from storage import load_items


def migrate_csv_to_database():
    try:
        initialize_database(required_version=0)
    except sqlite3.Error as error:
        print(f"Migration failed: {error}")
        return

    connection = sqlite3.connect(DB_PATH)
    try:
        with connection:
            connection.execute("BEGIN IMMEDIATE")
            require_inventory_version(connection, 0)
            items = load_items()
            if not items:
                print("No CSV items to migrate.")
                return

            cursor = connection.cursor()

            cursor.execute("SELECT COUNT(*) FROM items")

            if cursor.fetchone()[0] > 0:
                print("Migration stopped: Database is not empty.")
                return

            for item in items:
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

        print(f"{len(items)} items migrated successfully!")

    except sqlite3.Error as error:
        print(f"Migration failed: {error}")

    finally:
        connection.close()


if __name__ == "__main__":
    migrate_csv_to_database()
