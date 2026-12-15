from dataclasses import dataclass
from typing import NamedTuple


def required_text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string.")
    return value


@dataclass(frozen=True)
class CatalogItem:
    item_id: str
    name: str
    category: str
    min_stock: int

    def validate(self):
        required_text(self.item_id, "item_id")
        required_text(self.name, "name")
        required_text(self.category, "category")
        if type(self.min_stock) is not int or not 0 <= self.min_stock <= 2**63 - 1:
            raise ValueError("Minimum stock must be a non-negative SQLite integer.")


class StockSummary(NamedTuple):
    item_id: str
    name: str
    category: str
    min_stock: int
    total_stock: int
    available_stock: int
    blocked_stock: int
