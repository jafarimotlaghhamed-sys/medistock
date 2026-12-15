from datetime import date


class Batch:

    def __init__(
        self,
        batch_id,
        item_id,
        lot_number,
        quantity,
        expiration_date
    ):
        self.batch_id = batch_id
        self.item_id = item_id
        self.lot_number = lot_number
        self.quantity = quantity
        self.expiration_date = expiration_date

    def days_until_expiration(self):
        expiration = date.fromisoformat(
            self.expiration_date
        )

        return (expiration - date.today()).days

    def is_expired(self):
        return self.days_until_expiration() < 0

    def is_expiring_soon(self, days=30):
        return 0 <= self.days_until_expiration() <= days

    def display_info(self):
        print(f"Batch ID: {self.batch_id}")
        print(f"Item ID: {self.item_id}")
        print(f"Lot number: {self.lot_number}")
        print(f"Quantity: {self.quantity}")
        print(f"Expiration date: {self.expiration_date}")