import database
from inventory import Inventory


class DatabaseInventory(Inventory):

    def __init__(self):
        database.initialize_database()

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