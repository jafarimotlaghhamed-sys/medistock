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
    print("0. Exit")


def main():
    while True:
        show_menu()
        choice = input("Enter your choice: ")

        if choice == "0":
            print("Goodbye!")
            break

        elif choice == "1":
            print("Add medical item")

        elif choice == "2":
            print("Display all items")

        elif choice == "3":
            print("Search item")

        elif choice == "4":
            print("Update stock")

        elif choice == "5":
            print("Delete item")

        elif choice == "6":
            print("Low stock alerts")

        else:
            print("Invalid choice. Please try again.")


if __name__ == "__main__":
    main()