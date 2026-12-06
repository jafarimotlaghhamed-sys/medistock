from datetime import datetime
def get_non_empty_input(prompt):
    while True:
        value = input(prompt).strip()

        if value:
            return value

        print("Error: This field cannot be empty.")
        
        
def get_non_negative_int(prompt):
    while True:
        try:
            value = int(input(prompt))

            if value >= 0:
                return value

            print("Error: Number cannot be negative.")

        except ValueError:
            print("Error: Please enter a valid integer.")
            
def get_valid_date(prompt):
    while True:
        value = input(prompt).strip()

        try:
            date = datetime.strptime(value, "%Y-%m-%d")
            return date.strftime("%Y-%m-%d")

        except ValueError:
            print("Error: Enter date in YYYY-MM-DD format.")
            
            
def get_optional_int(prompt, current_value):
    while True:
        value = input(prompt).strip()

        if not value:
            return current_value

        try:
            number = int(value)

            if number >= 0:
                return number

            print("Error: Number cannot be negative.")

        except ValueError:
            print("Error: Please enter a valid integer.")


def get_optional_date(prompt, current_value):
    while True:
        value = input(prompt).strip()

        if not value:
            return current_value

        try:
            date = datetime.strptime(value, "%Y-%m-%d")
            return date.strftime("%Y-%m-%d")

        except ValueError:
            print("Error: Enter date in YYYY-MM-DD format.")