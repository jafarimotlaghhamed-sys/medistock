from datetime import datetime
class MedicalItem:

    def __init__(self, item_id, name, category,
                 quantity, min_stock, expiration_date):

        self.item_id = item_id
        self.name = name
        self.category = category
        self.quantity = quantity
        self.min_stock = min_stock
        self.expiration_date = expiration_date
    def display_info(self):
        print(f"ID: {self.item_id}")
        print(f"Name: {self.name}")
        print(f"Category: {self.category}")
        print(f"Quantity: {self.quantity}")
        print(f"Minimum stock: {self.min_stock}")
        print(f"Expiration date: {self.expiration_date}")
        
    def is_low_stock(self):
        return self.quantity <= self.min_stock
  
    def days_until_expiration(self):
        expiration = datetime.strptime(
        self.expiration_date, "%Y-%m-%d"
        ).date()

        today = datetime.today().date()

        return (expiration - today).days