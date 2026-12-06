from medical_item import MedicalItem
from inventory import Inventory
def show_menu():
    print("\n" + "=" * 40)
    print("MEDISTOCK")
    print("Hospital Inventory Management")
    print("=" * 40)

    print("1. Add medical item")
    print("2. Display all items")
    print("3. Search item")
    print("4. Update stock")
    print("5. Delete item")
    print("6. Low stock alerts")
    print("7. Expiration date alerts")
    print("0. Exit")


def main():
    inventory = Inventory()

    while True:
        show_menu()
        choice = input("Enter your choice: ")

        if choice == "0":
            print("Goodbye!")
            break
        elif choice == "1":
            item_id = input("Enter item ID: ")
            name = input("Enter item name: ")
            category = input("Enter category: ")
            quantity = int(input("Enter quantity: "))
            min_stock = int(input("Enter minimum stock: "))
            expiration_date = input("Enter expiration date: ")

            item = MedicalItem(
                item_id,
                name,
                category,
                quantity,
                min_stock,
                expiration_date
            )
            inventory.add_item(item)
            
            print("\nMedical item created successfully!")
            item.display_info()
        elif choice == "2":
          inventory.display_all_items()

        elif choice == "3":
            item_id = input("Enter item ID to search: ")

            item = inventory.search_item(item_id)

            if item is not None:
                print("\nItem found!")
                item.display_info()

            else:
                print("Item not found.")
        elif choice == "4":
            item_id = input("Enter item ID: ")
            new_quantity = int(input("Enter new quantity: "))

            if inventory.update_stock(item_id, new_quantity):
                print("Stock updated successfully!")

            else:
                print("Item not found.")

        elif choice == "5":
            item_id = input("Enter item ID to delete: ")

            if inventory.delete_item(item_id):
                print("Item deleted successfully!")

            else:
                print("Item not found.")
        elif choice == "6":
            inventory.display_low_stock_items()
        elif choice == "7":
            inventory.display_expiration_alerts()
        else:
            print("Invalid choice. Please try again.")


if __name__ == "__main__":
    main()