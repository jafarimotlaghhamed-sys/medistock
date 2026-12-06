from medical_item import MedicalItem
from inventory import Inventory
from validators import (
    get_non_empty_input,
    get_non_negative_int,
    get_valid_date,
    get_optional_int,
    get_optional_date
)
from storage import save_items, load_items

def save_inventory(inventory):
    try:
        save_items(inventory.items)
        return True

    except OSError as error:
        print(f"Error saving inventory: {error}")
        print("Changes have not been saved.")
        return False
def show_menu():
    print("\n" + "=" * 40)
    print("MEDISTOCK")
    print("Hospital Inventory Management")
    print("=" * 40)

    print("1. Add medical item")
    print("2. Display all items")
    print("3. Search item")
    print("4. Edit item details")
    print("5. Delete item")
    print("6. Low stock alerts")
    print("7. Expiration date alerts")
    print("0. Exit")
 
def main():
    inventory = Inventory()

    try:
        inventory.items = load_items()

    except (OSError, ValueError, KeyError) as error:
        print(f"Error loading inventory: {error}")
        print("Please check the inventory file.")
        return
    while True:
        show_menu()
        choice = input("Enter your choice: ")

        if choice == "0":
            if save_inventory(inventory):
                print("Inventory saved successfully!")
                print("Goodbye!")
                break
            else:
                print("Please resolve the saving error before exiting.")
        
        elif choice == "1":
            item_id = get_non_empty_input("Enter item ID: ")
            name = get_non_empty_input("Enter item name: ")
            category = get_non_empty_input("Enter category: ")
            quantity = get_non_negative_int("Enter quantity: ")
            min_stock = get_non_negative_int("Enter minimum stock: ")
            expiration_date = get_valid_date("Enter expiration date (YYYY-MM-DD): ")
  
            item = MedicalItem(
                item_id,
                name,
                category,
                quantity,
                min_stock,
                expiration_date
            )
            
            if inventory.add_item(item):
               if save_inventory(inventory):
                   print("\nMedical item created successfully!")

               item.display_info()
               
            else:
                print("Error: Item ID already exists.")
            
            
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
            item_id = get_non_empty_input("Enter item ID: ")
            item = inventory.search_item(item_id)

            if item is not None:
                print("\nCurrent item details:")
                item.display_info()

                print("\nPress Enter to keep current values.")

                name = input(
                    f"Name [{item.name}]: "
                ).strip()

                category = input(
                    f"Category [{item.category}]: "
                ).strip()

                quantity = get_optional_int(
                    f"Quantity [{item.quantity}]: ",
                    item.quantity
                )

                min_stock = get_optional_int(
                    f"Minimum stock [{item.min_stock}]: ",
                    item.min_stock
                )

                expiration_date = get_optional_date(
                    f"Expiration date [{item.expiration_date}]: ",
                    item.expiration_date
                )

                inventory.update_item(
                    item_id,
                    name or item.name,
                    category or item.category,
                    quantity,
                    min_stock,
                    expiration_date
                )

                if save_inventory(inventory):
                    print("Item updated successfully!")

            else:
                print("Item not found.")

        elif choice == "5":
            item_id = input("Enter item ID to delete: ")

            if inventory.delete_item(item_id):
                if save_inventory(inventory):
                    print("Item deleted successfully!")
                    
            else:
                print("Item not found.")
        elif choice == "6":
            inventory.display_low_stock_items()
        elif choice == "7":
            inventory.display_expiration_alerts()
            
        


if __name__ == "__main__":
    main()