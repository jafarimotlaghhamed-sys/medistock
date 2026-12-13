class Inventory:

    def __init__(self):
        self.items = []


    def add_item(self, item):
        if self.search_item(item.item_id) is not None:
            return False

        self.items.append(item)
        return True

    def display_all_items(self):
        if not self.items:
            print("Inventory is empty.")
            return

        for item in self.items:
            item.display_info()
            print("-" * 40)

    def search_item(self, item_id):
        for item in self.items:
            if item.item_id == item_id:
                return item

        return None
    def update_stock(self, item_id, new_quantity):
      item = self.search_item(item_id)

      if item is not None:
          item.quantity = new_quantity
          return True

      return False
    def delete_item(self, item_id):
      item = self.search_item(item_id)

      if item is not None:
          self.items.remove(item)
          return True

      return False

    def get_low_stock_items(self):
        return [
            item for item in self.items
            if item.is_low_stock()
        ]

    def display_low_stock_items(self):
        items = self.get_low_stock_items()

        if not items:
            print("No low stock items found.")
            return

        for item in items:
            item.display_info()

            shortage = item.min_stock - item.quantity

            if item.quantity == 0:
                print("Warning: Out of stock!")

            elif shortage > 0:
                print("Warning: Low stock!")

            else:
                print("Warning: Minimum stock level reached!")

            if shortage > 0:
                print(f"Stock shortage: {shortage} units.")

            print("-" * 40)

    def get_expiring_items(self):
        items = []

        for item in self.items:
            try:
                if item.days_until_expiration() <= 30:
                    items.append(item)

            except ValueError:
                print(f"Invalid expiration date: {item.name}")

        return items

    def display_expiration_alerts(self):
        items = self.get_expiring_items()

        if not items:
            print("No expiration alerts found.")
            return

        for item in items:
            try:
                days = item.days_until_expiration()

                item.display_info()

                if days < 0:
                    print(f"Warning: {item.quantity} units expired {-days} days ago!")

                elif days == 0:
                    print(f"Warning: {item.quantity} units expire today!")

                else:
                    print(f"Warning: {item.quantity} units will expire in {days} days!")

                print("-" * 40)

            except ValueError:
                print(f"Invalid expiration date: {item.name}")

    def update_item(self, item_id, name, category,
                    quantity, min_stock, expiration_date):

        item = self.search_item(item_id)

        if item is not None:
            item.name = name
            item.category = category
            item.quantity = quantity
            item.min_stock = min_stock
            item.expiration_date = expiration_date
            return True

        return False