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