"""English command-line interface for migrated batch inventories."""
import sqlite3

from database_inventory import DatabaseInventory


def show_menu():
    print("""
Catalog Management
 1. Add medical item
 2. List medical items
 3. Search medical items
 4. Edit metadata
 5. Delete unused item

Stock Management
 6. View item batches
 7. Receive new batch
 8. Add stock to existing batch
 9. Issue stock from batch
10. Issue stock using FEFO
11. Dispose expired stock

Reports & Alerts
12. Inventory summary
13. Stock movement history
14. Low stock alerts
15. Expiration alerts

 0. Exit""")


def number(label, default=None):
    raw = input(label).strip()
    if not raw and default is not None:
        return default
    if not raw.isdecimal() or len(raw) > 19 or int(raw) > 2**63 - 1:
        raise ValueError("Enter a non-negative integer within SQLite range.")
    return int(raw)


def item_id():
    return input("Item ID: ").strip()


def existing_item(inventory, key):
    item = inventory.get_catalog_item(key)
    if item is None:
        raise ValueError("Item not found.")
    return item


def metadata():
    return (input("Name: ").strip(), input("Category: ").strip(),
            number("Minimum stock: "))


def display_items(items):
    if not items:
        print("No items found.")
    for item in items:
        print(f"{item.item_id} | {item.name} | {item.category} | Minimum: {item.min_stock}")


def catalog(inventory, choice):
    if choice == "1":
        inventory.create_catalog_item(item_id(), *metadata())
        print("Item added.")
    elif choice == "2":
        display_items(inventory.list_catalog_items())
    elif choice == "3":
        query = input("ID, name or category: ").strip()
        display_items(inventory.search_catalog_items(query))
    elif choice == "4":
        key = item_id()
        display_items([existing_item(inventory, key)])
        updated = inventory.update_catalog_item(key, *metadata())
        print("Metadata updated." if updated else "Item not found.")
    else:
        deleted = inventory.delete_catalog_item(item_id())
        print("Item deleted." if deleted else "Item not found.")


def display_summary(rows, empty):
    if not rows:
        print(empty)
    for row in rows:
        print(f"{row.item_id} | {row.name} | Minimum: {row.min_stock} | "
              f"Total: {row.total_stock} | Available: {row.available_stock} | "
              f"Blocked: {row.blocked_stock}")


def display_batch(batch_id, lot, quantity, expiry):
    print(f"Batch ID: {batch_id} | Lot: {lot} | Quantity: {quantity} | Expires: {expiry}")


def movement_details():
    return number("Quantity: "), input("Reason: ").strip()


def stock(inventory, choice):
    if choice in ("6", "7", "10"):
        key = item_id()
        existing_item(inventory, key)
        if choice == "7":
            lot = input("Lot number: ").strip()
            quantity = number("Quantity: ")
            expiry = input("Expiration date (YYYY-MM-DD): ").strip()
            reason = input("Reason: ").strip()
            batch_id = inventory.receive_new_batch(key, lot, quantity, expiry, reason)
            print(f"Batch received. Batch ID: {batch_id}")
            return

        batches = inventory.get_batches_by_item(key)
        if choice == "6":
            summary = inventory.get_stock_summary(key)
            if summary is None:
                raise ValueError("Item not found.")
            display_summary([summary], "")
        if not batches:
            print("No batches for this item.")
        elif choice == "6":
            for batch in batches:
                display_batch(batch.batch_id, batch.lot_number, batch.quantity,
                              batch.expiration_date)
        else:
            allocations = inventory.stock_out_fefo(key, *movement_details())
            print("FEFO allocations:")
            for batch_id, quantity in allocations:
                print(f"Batch ID: {batch_id} | Issued: {quantity}")
        return

    operation, message = {
        "8": (inventory.stock_in, "Stock added."),
        "9": (inventory.stock_out, "Stock issued."),
        "11": (inventory.dispose_expired_batch, "Stock disposed."),
    }[choice]
    changed = operation(number("Batch ID: "), *movement_details())
    print(message if changed else "Operation failed.")


def reports(inventory, choice):
    if choice == "12":
        display_summary(inventory.get_inventory_summary(), "No items found.")
    elif choice == "13":
        key = input("Item ID (blank for all): ").strip()
        if key:
            existing_item(inventory, key)
        rows = inventory.get_stock_movements(key or None)
        if not rows:
            print("No stock movements.")
        for mid, code, name, lot, direction, qty, reason, timestamp, kind in rows:
            print(f"#{mid} | {timestamp} | {code} | {name} | Lot: {lot} | "
                  f"{direction} | {kind} | Quantity: {qty} | {reason}")
    elif choice == "14":
        display_summary(inventory.get_low_stock_alerts(), "No low stock alerts.")
    else:
        days = number("Days ahead [30]: ", default=30)
        alerts = inventory.get_batch_expiration_alerts(days)
        if not alerts:
            print("No expiration alerts.")
        for key, name, batch_id, lot, qty, expiry in alerts:
            print(f"{key} | {name}")
            display_batch(batch_id, lot, qty, expiry)


def main():
    try:
        inventory = DatabaseInventory.for_batches()
    except sqlite3.Error as error:
        print(f"Error connecting to database: {error}")
        print("Check the database path and permissions. A compatible version 1 "
              "database is required. Back up legacy data and verify the schema "
              "upgrade with prepare_migration.py on a copy. See docs/MIGRATION.md.")
        return

    while True:
        try:
            show_menu()
            choice = input("Choose an option: ").strip()
            if choice == "0":
                print("Goodbye!")
                return
            if choice in ("1", "2", "3", "4", "5"):
                catalog(inventory, choice)
            elif choice in ("6", "7", "8", "9", "10", "11"):
                stock(inventory, choice)
            elif choice in ("12", "13", "14", "15"):
                reports(inventory, choice)
            else:
                print("Invalid choice. Choose 0 to 15.")
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            return
        except ValueError as error:
            print(f"Operation failed: {error}")
        except OverflowError:
            print("Operation failed: number or date outside supported range.")
        except sqlite3.IntegrityError as error:
            if error.sqlite_errorname in ("SQLITE_CONSTRAINT_PRIMARYKEY", "SQLITE_CONSTRAINT_UNIQUE"):
                print("Operation failed: duplicate item ID or lot number for this item.")
            else:
                print(f"Operation failed: database constraint error: {error}")
        except sqlite3.Error as error:
            print(f"Database error: {error}. Operation failed.")


if __name__ == "__main__":
    main()
