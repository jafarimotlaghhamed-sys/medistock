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
  
    def display_low_stock_items(self):
      found = False

      for item in self.items:
          if item.is_low_stock():
              item.display_info()
              print("-" * 40)
              found = True

      if not found:
          print("No low stock items found.")
          
    def display_expiration_alerts(self):
        found = False

        for item in self.items:
            try:
                days = item.days_until_expiration()

                if days <= 30:
                    item.display_info()

                    if days < 0:
                        print(f"Expired {-days} days ago!")

                    elif days == 0:
                        print("Expires today!")

                    else:
                        print(f"Expires in {days} days!")

                    print("-" * 40)
                    found = True

            except ValueError:
                print(f"Invalid expiration date for {item.name}")
                found = True

        if not found:
            print("No expiration alerts found.")      
            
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