import csv
from pathlib import Path
from medical_item import MedicalItem
FILE_PATH = Path(__file__).resolve().parent.parent / "data" / "inventory.csv"


def save_items(items):
    FILE_PATH.parent.mkdir(parents=True, exist_ok=True)

    temp_path = FILE_PATH.with_suffix(".tmp")

    with open(temp_path, "w", newline="", encoding="utf-8") as file:

        writer = csv.writer(file)

        writer.writerow([
            "item_id",
            "name",
            "category",
            "quantity",
            "min_stock",
            "expiration_date"
        ])

        for item in items:
            writer.writerow([
                item.item_id,
                item.name,
                item.category,
                item.quantity,
                item.min_stock,
                item.expiration_date
            ])

    temp_path.replace(FILE_PATH)

def load_items():
    items = []

    if not FILE_PATH.exists():
        return items

    with open(FILE_PATH, "r", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)

        for row in reader:
            item = MedicalItem(
                row["item_id"],
                row["name"],
                row["category"],
                int(row["quantity"]),
                int(row["min_stock"]),
                row["expiration_date"]
            )

            items.append(item)

    return items