class Inventory:

    def __init__(self):
        self.items = []

    def add_item(self, item):
        self.items.append(item)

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