from contextlib import closing
import sqlite3

import database
from catalog import StockSummary, required_text
from inventory import Inventory


class DatabaseInventory(Inventory):

    def __init__(self):
        database.initialize_database(required_version=0)

    @staticmethod
    def for_batches():
        """Open an explicitly migrated (version 1) inventory."""
        return BatchInventory()

    @property
    def items(self):
        return database.get_all_items()

    def add_item(self, item):
        return database.insert_item(item)

    def search_item(self, item_id):
        return database.search_item(item_id)

    def update_item(self, item_id, name, category,
                    quantity, min_stock, expiration_date):

        return database.update_item(
            item_id,
            name,
            category,
            quantity,
            min_stock,
            expiration_date
        )

    def delete_item(self, item_id):
        return database.delete_item(item_id)

    def update_stock(self, item_id, new_quantity):
        item = self.search_item(item_id)

        if item is None:
            return False

        return self.update_item(
            item_id,
            item.name,
            item.category,
            new_quantity,
            item.min_stock,
            item.expiration_date
        )
    def get_low_stock_items(self):
        return database.get_low_stock_items()

    def get_expiring_items(self):
        return database.get_expiring_items()


def _batch_id(value):
    if type(value) is not int or not 1 <= value <= 2**63 - 1:
        raise ValueError("batch_id must be a positive SQLite integer.")
    return value


class BatchInventory:
    """Operational interface for a database after migrate_legacy_batches()."""

    def __init__(self):
        # Open an existing file only. Startup must never initialize a database.
        uri = database.DB_PATH.resolve().as_uri() + "?mode=rw"
        with closing(sqlite3.connect(uri, uri=True)) as connection:
            database.require_inventory_version(connection, 1)
            required = {
                "items": "item_id name category min_stock quantity expiration_date",
                "batches": "batch_id item_id lot_number quantity expiration_date",
                "stock_movements": (
                    "movement_id batch_id movement_type quantity reason created_at movement_kind"
                ),
            }
            for table, fields in required.items():
                columns = connection.execute(f"PRAGMA table_info({table})")
                missing = set(fields.split()) - {row[1] for row in columns}
                if "movement_kind" in missing:
                    raise sqlite3.OperationalError(
                        "Batch inventory requires the movement_kind schema upgrade."
                    )
                if missing:
                    raise sqlite3.OperationalError(
                        f"Incompatible schema. Missing {table} columns: {', '.join(sorted(missing))}."
                    )

    def get_inventory_summary(self):
        return [StockSummary(*row) for row in database.get_batch_stock_summary()]

    create_catalog_item = staticmethod(database.create_catalog_item)
    get_catalog_item = staticmethod(database.get_catalog_item)
    list_catalog_items = staticmethod(database.list_catalog_items)
    search_catalog_items = staticmethod(database.search_catalog_items)
    update_catalog_item = staticmethod(database.update_catalog_item)
    delete_catalog_item = staticmethod(database.delete_catalog_item)

    def get_batches_by_item(self, item_id):
        return database.get_batches_by_item(required_text(item_id, "item_id"))

    def receive_new_batch(self, item_id, lot_number, quantity, expiration_date, reason):
        return database.receive_new_batch(
            required_text(item_id, "item_id"), required_text(lot_number, "lot_number"),
            quantity, required_text(expiration_date, "expiration_date"),
            required_text(reason, "reason")
        )

    def stock_in(self, batch_id, quantity, reason):
        return database.stock_in(_batch_id(batch_id), quantity, required_text(reason, "reason"))

    def stock_out(self, batch_id, quantity, reason):
        return database.stock_out(_batch_id(batch_id), quantity, required_text(reason, "reason"))

    def stock_out_fefo(self, item_id, quantity, reason):
        return database.stock_out_fefo(
            required_text(item_id, "item_id"), quantity, required_text(reason, "reason")
        )

    def dispose_expired_batch(self, batch_id, quantity, reason):
        return database.dispose_expired_batch(
            _batch_id(batch_id), quantity, required_text(reason, "reason")
        )

    def get_stock_movements(self, item_id=None):
        if item_id is not None:
            item_id = required_text(item_id, "item_id")
        return database.get_stock_movements(item_id)

    def get_stock_summary(self, item_id):
        rows = database.get_batch_stock_summary(item_id=required_text(item_id, "item_id"))
        return StockSummary(*rows[0]) if rows else None

    def get_low_stock_alerts(self):
        return [StockSummary(*row) for row in database.get_batch_stock_summary(low_stock_only=True)]

    get_batch_expiration_alerts = staticmethod(database.get_batch_expiration_alerts)
